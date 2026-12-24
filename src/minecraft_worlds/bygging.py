# SPDX-License-Identifier: Apache-2.0
"""Bygger en verden som er definert i verdener/.

uv run minecraft-worlds bygg <verden>                  hele stedet, i målestokken som står i konfigurasjonen
uv run minecraft-worlds bygg <verden> --saves auto     rett inn i Minecraft
uv run minecraft-worlds bygg <verden> --skala 1 --utsnitt 58.3405,8.5934,1000    1:1 rundt et punkt
uv run minecraft-worlds bygg <verden> --ortofoto bilde.tif     eget georeferert flyfoto oppå satellittbildet
"""

import argparse
import glob
from pathlib import Path

from . import enkel, samlet
from .kilder.cache import Cache
from .kilder.valg import EGEN
from .konfigurasjon import Konfigurasjonsfeil, Oppsett
from .valg import legg_til, nett, oppsett_fra

I_ETT = ("skala", "margin", "utsnitt", "dem", "ortofoto", "naboland", "spawn", "saves", "panorama")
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
BARE_RAMME = ("liv", "batruter", "reisemal", "tekster", "kart")  # nøkler som ennå bare brukes for store verdener
I_RUTER = ("bare_terreng", "bare_ruter")


def argumenter() -> argparse.ArgumentParser:
    """Argumentene til minecraft-worlds bygg."""
    ap = argparse.ArgumentParser(
        prog="minecraft-worlds bygg", description="Bygger et norsk sted som Minecraft-verden (Java Edition)."
    )
    en = legg_til_sted(ap, "ut", "prosesser", "overskriv")
    en.add_argument("--spawn", help="lat,lon for startpunktet i stedet for det i definisjonen")
    en.add_argument("--saves", help="kopier ferdig verden hit, eller 'auto' for .minecraft/saves")
    en.add_argument(
        "--panorama",
        help="ekstra perspektivbilde: øye og mål som x,z,y,x,z,y (x og z som andel 0..1 av kartet, y i blokker)",
    )
    fl = ap.add_argument_group("store verdener som bygges i ruter")
    fl.add_argument("--bare-terreng", action="store_true", help="stopp før dyr, båter og kart")
    fl.add_argument(
        "--bare-ruter",
        nargs="+",
        metavar="X_Z",
        help="prøvebygg med bare disse byggerutene, for eksempel 30_20 30_30. Resten blir åpent hav, og navnet slutter på _prove",
    )
    return ap


def legg_til_sted(ap: argparse.ArgumentParser, *andre: str):
    """Legger til verdenen og argumentene som avgjør hvilke kartdata som trengs. Gir gruppen for verdener i ett stykke."""
    ap.add_argument("verden", help="navnet på en mappe i verdener")
    legg_til(ap, "skala", "margin", "cache", *andre)
    ap.add_argument("--bilde", metavar="KILDE", help="en annen kilde til farger, for eksempel satellitt_2024")
    ap.add_argument(
        "--tillat-lisens", nargs="+", metavar="LISENS", help="godta en lisens til, for eksempel CC-BY-NC-SA-4.0"
    )
    en = ap.add_argument_group("verdener som bygges i ett stykke")
    en.add_argument("--utsnitt", help="lat,lon,radius_i_meter for bare en del av stedet")
    en.add_argument("--dem", nargs="+", help="egne høyder (GeoTIFF) der de finnes, og de vanlige kildene ellers")
    en.add_argument("--ortofoto", nargs="+", help="eget georeferert flyfoto (GeoTIFF) oppå satellittbildet")
    en.add_argument("--naboland", action="store_true", help="ta med øyer rundt som havner innenfor kartet")
    return en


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
    ramme = o["utsnitt.type"] == "ramme"
    if not ramme and (uvirksom := [n for n in BARE_RAMME if n in o.data]):
        raise Konfigurasjonsfeil(
            f"{o.opphav[(uvirksom[0],)]}: {uvirksom[0]} virker bare når utsnitt.type er ramme. "
            f"{o['navn']} har {o['utsnitt.type']}."
        )
    galt = [n for n in (I_ETT if ramme else I_RUTER) if getattr(a, n, None)]
    if galt:
        hva = "bygges i ruter" if ramme else "bygges i ett stykke"
        raise Konfigurasjonsfeil(f"--{galt[0].replace('_', '-')} kan ikke brukes for {o['navn']}, som {hva}.")
    return o


def byggeren(o: Oppsett):
    """Modulen som henter og bygger denne typen verden."""
    return samlet if o["utsnitt.type"] == "ramme" else enkel


def main(argv=None) -> None:
    a = argumenter().parse_args(argv)
    o = les_stedet(a)
    byggeren(o).bygg(a, o, Cache(o.mappe("cache"), nett(o), bare_mangler=True))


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
