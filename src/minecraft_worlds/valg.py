# SPDX-License-Identifier: Apache-2.0
"""Argumentene kommandoene har felles, og veien fra dem til konfigurasjonen."""

import argparse
from collections.abc import Callable
from pathlib import Path

from .kilder.cache import Nett
from .konfigurasjon import Oppsett, les_oppsett

# argument -> (nøkkel i konfigurasjonen, type, hjelp)
FELLES: dict[str, tuple[str, type, str]] = {
    "skala": ("bygging.meter_per_blokk", float, "meter per blokk: 4, 2 eller 1"),
    "margin": ("utsnitt.margin_m", float, "meter rundt det som er med"),
    "ut": ("mapper.ut", Path, "mappen for ferdige verdener"),
    "cache": ("mapper.cache", Path, "mappen for det som er lastet ned"),
    "prosesser": ("bygging.prosesser", int, "hvor mange prosesser som skriver filer"),
    "overskriv": ("bygging.overskriv", bool, "erstatt forrige bygg av samme verden i stedet for å beholde det"),
}


def legg_til(ap: argparse.ArgumentParser, *navn: str) -> None:
    """Legger til --konfigurasjon og argumentene som er nevnt. Uten verdi gjelder det som står i konfigurasjonen."""
    ap.add_argument("--konfigurasjon", type=Path, help="en annen fil enn configuration.yaml i denne mappen eller over")
    for n in navn:
        nokkel, typ, hjelp = FELLES[n]
        hjelp = f"{hjelp} ({nokkel})"
        if typ is bool:
            ap.add_argument(f"--{n}", action="store_true", default=None, help=hjelp)
        else:
            ap.add_argument(f"--{n}", type=typ, help=hjelp)


def oppsett_fra(
    a: argparse.Namespace, verden: str | None = None, mer: Callable[[Oppsett], dict] | None = None
) -> Oppsett:
    """Konfigurasjonen for en verden, med det som er gitt på kommandolinjen øverst.

    mer gir flere verdier, når de avhenger av hva som står i filene."""
    over: dict = {}
    for n, (nokkel, _, _) in FELLES.items():
        v = getattr(a, n, None)
        if v is not None:
            *foran, siste = nokkel.split(".")
            d = over
            for k in foran:
                d = d.setdefault(k, {})
            d[siste] = v.resolve().as_posix() if isinstance(v, Path) else v
    o = les_oppsett(a.konfigurasjon, verden, over)
    if mer and (ekstra := mer(o)):
        o = les_oppsett(a.konfigurasjon, verden, over | ekstra)
    return o


def nett(o: Oppsett) -> Nett:
    n = o["nett"]
    return Nett(n["brukeragent"], n["samtidige_per_tjener"], n["forsok"], n["tidsgrense_s"])
