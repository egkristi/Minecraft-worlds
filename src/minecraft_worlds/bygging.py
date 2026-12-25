# SPDX-License-Identifier: Apache-2.0
"""Bygger en verden som er definert i verdener/, av kartdataene hent har lagret. Bruker aldri nettet.

uv run minecraft-worlds bygg <verden>                  hele stedet, i målestokken som står i konfigurasjonen
uv run minecraft-worlds bygg <verden> --siste          av de samme kartdataene som forrige gang
uv run minecraft-worlds bygg <verden> --saves auto     rett inn i Minecraft
uv run minecraft-worlds bygg <verden> --skala 1 --utsnitt 58.3405,8.5934,1000    1:1 rundt et punkt
uv run minecraft-worlds bygg <verden> --ortofoto bilde.tif     eget georeferert flyfoto oppå satellittbildet
"""

import argparse
import glob
import re
import shlex
from collections.abc import Sequence
from pathlib import Path

from . import bygger
from .kilder import oyeblikksbilde
from .kilder.cache import IkkeHentet
from .kilder.valg import EGEN
from .konfigurasjon import Konfigurasjonsfeil, Oppsett
from .valg import legg_til, oppsett_fra

IKKE_I_RAMME = ("skala", "margin", "utsnitt", "naboland")
I_RUTER = ("bare_terreng", "bare_ruter")
STED = (
    "skala",
    "margin",
    "utsnitt",
    "dem",
    "ortofoto",
    "naboland",
    "bilde",
    "tillat_lisens",
)  # avgjør hvilke kartdata som trengs


def argumenter(kommando: str = "bygg") -> argparse.ArgumentParser:
    """Argumentene til minecraft-worlds bygg, og til kommandoer som bygger som en del av noe mer."""
    ap = argparse.ArgumentParser(
        prog=f"minecraft-worlds {kommando}",
        description="Bygger et norsk sted som Minecraft-verden (Java Edition).",
        allow_abbrev=False,
    )
    legg_til_sted(ap, "ut", "prosesser", "overskriv")
    ap.add_argument(
        "--siste", action="store_true", help="bruk de samme kartdataene som forrige gang, også etter en ny hent"
    )
    ap.add_argument("--spawn", help="lat,lon for startpunktet i stedet for det i definisjonen")
    ap.add_argument("--saves", help="kopier ferdig verden hit, eller 'auto' for .minecraft/saves")
    ap.add_argument(
        "--panorama",
        help="ekstra perspektivbilde: øye og mål som x,z,y,x,z,y (x og z som andel 0..1 av kartet, y i blokker)",
    )
    fl = ap.add_argument_group("verdener som bygges i ruter")
    fl.add_argument("--bare-terreng", action="store_true", help="stopp før dyr, båter og kart")
    fl.add_argument(
        "--bare-ruter",
        nargs="+",
        metavar="X_Z",
        help="prøvebygg med bare disse byggerutene, for eksempel 30_20 30_30. Resten blir åpent hav, og navnet slutter på _prove",
    )
    return ap


def legg_til_sted(ap: argparse.ArgumentParser, *andre: str) -> None:
    """Legger til verdenen og argumentene som avgjør hvilke kartdata som trengs."""
    ap.add_argument("verden", help="navnet på en mappe i verdener")
    legg_til(ap, "skala", "margin", "cache", *andre)
    ap.add_argument("--bilde", metavar="KILDE", help="en annen kilde til farger, for eksempel satellitt_2024")
    ap.add_argument(
        "--tillat-lisens", nargs="+", metavar="LISENS", help="godta en lisens til, for eksempel CC-BY-NC-SA-4.0"
    )
    ap.add_argument("--dem", nargs="+", help="egne høyder (GeoTIFF) der de finnes, og de vanlige kildene ellers")
    ap.add_argument("--ortofoto", nargs="+", help="eget georeferert flyfoto (GeoTIFF) oppå satellittbildet")
    en = ap.add_argument_group("steder som ikke er en ramme")
    en.add_argument("--utsnitt", help="lat,lon,radius_i_meter for bare en del av stedet")
    en.add_argument("--naboland", action="store_true", help="ta med øyer rundt som havner innenfor kartet")


def som_argumenter(a: argparse.Namespace) -> list[str]:
    """Argumentene om stedet slik de skrives på kommandolinjen, så noen kan kopiere dem."""
    ut = []
    for n in STED:
        v = getattr(a, n, None)
        if v:
            verdier = [] if v is True else v if isinstance(v, list) else [f"{v:g}" if isinstance(v, float) else str(v)]
            ut += [f"--{n.replace('_', '-')}", *verdier]
    return ut


def les_stedet(a: argparse.Namespace) -> Oppsett:
    """Konfigurasjonen for verdenen. Stopper når argumentene ikke passer til den."""
    o = oppsett_fra(a, a.verden, lambda o: _egne_kilder(a, o))
    if a.utsnitt and not re.fullmatch(r"-?[\d.]+,-?[\d.]+,[\d.]+", a.utsnitt):
        raise Konfigurasjonsfeil(
            f"--utsnitt er «{a.utsnitt}», men skal være LAT,LON,RADIUS, for eksempel 58.3405,8.5934,1000."
        )
    ramme = o["utsnitt.type"] == "ramme"
    if ramme and (galt := [n for n in IKKE_I_RAMME if getattr(a, n, None)]):
        raise Konfigurasjonsfeil(f"--{galt[0]} kan ikke brukes for {o['navn']}, som er en ramme.")
    if "ruter" not in o["bygging"] and (galt := [n for n in I_RUTER if getattr(a, n, None)]):
        raise Konfigurasjonsfeil(
            f"--{galt[0].replace('_', '-')} kan ikke brukes for {o['navn']}, som ikke har bygging.ruter i verden.yaml."
        )
    if getattr(a, "panorama", None) and (ramme or bygger.har_liv(o)) and not a.utsnitt:
        raise Konfigurasjonsfeil(f"--panorama kan ikke brukes for {o['navn']}. Bildene står i kart.panoramaer.")
    return o


def stedet(a: argparse.Namespace) -> tuple:
    """Argumentene som flytter eller endrer kartet, uten å stå i konfigurasjonen."""
    return a.utsnitt, bool(a.naboland)


def kjor(a: argparse.Namespace, o: Oppsett) -> Path:
    """Bygger verdenen av øyeblikksbildet for stedet, og husker hvilket det var. Gir mappen den ligger i."""
    try:
        cache = oyeblikksbilde.apne(o, stedet(a), a.siste)
        verden, _ = bygger.bygg(a, o, cache)
    except IkkeHentet as ex:
        raise IkkeHentet(f"{ex}\n{slik_hentes(o, som_argumenter(a))}") from None
    oyeblikksbilde.bygget(cache.mappe, cache.bilde)
    return verden


def slik_hentes(o: Oppsett, valg: Sequence[str] = ()) -> str:
    return f"Hent dem først:\n  uv run minecraft-worlds {' '.join(['hent', o.verden, *map(shlex.quote, valg)])}"


def main(argv=None) -> None:
    a = argumenter().parse_args(argv)
    kjor(a, les_stedet(a))


def _egne_kilder(a: argparse.Namespace, o: Oppsett) -> dict:
    """Kildene som er valgt på kommandolinjen, på samme form som i verden.yaml."""
    kilder: dict = {}
    lag: dict = {}
    over: dict = {}
    for navn, filer, laget, hva in (
        ("egne_hoyder", a.dem, "terreng", "Egne høyder"),
        ("eget_flyfoto", a.ortofoto, "bilde", "Eget flyfoto"),
    ):
        if filer:
            stier = [Path(f).resolve().as_posix() for m in filer for f in (sorted(glob.glob(m)) or [m])]
            for f in stier:
                if not Path(f).is_file():
                    raise Konfigurasjonsfeil(f"Fant ikke filen {f}.")
            kilder[navn] = {
                "beskrivelse": hva,
                "protokoll": "lokal_fil",
                "filer": stier,
                "lisens": EGEN,
                "kreditering": f"{hva} ({', '.join(Path(f).name for f in stier)})",
            }
            lag[laget] = [navn, *o["lag"][laget]]
    if a.bilde:
        lag["bilde"] = [*(["eget_flyfoto"] if a.ortofoto else []), a.bilde]
    if kilder:
        over["kilder"] = kilder
    if lag:
        over["lag"] = lag
    if a.tillat_lisens:
        over["lisenser"] = {"tillatt": [*o["lisenser.tillatt"], *a.tillat_lisens]}
    return over
