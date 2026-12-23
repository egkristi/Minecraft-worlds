# SPDX-License-Identifier: Apache-2.0
"""Argumentene kommandoene har felles, og veien fra dem til konfigurasjonen."""

import argparse
from pathlib import Path

from .kilder.cache import Nett
from .konfigurasjon import Konfigurasjonsfeil, Oppsett, les_oppsett
from .omrader import KODE, innebygd

# argument -> (nøkkel i konfigurasjonen, type, hjelp)
FELLES: dict[str, tuple[str, type, str]] = {
    "skala": ("bygging.meter_per_blokk", float, "meter per blokk: 4, 2 eller 1"),
    "margin": ("utsnitt.margin_m", float, "meter sjø rundt øya"),
    "bildelag": ("kilder.satellitt.lag", str, "lag hos EOX, f.eks. s2cloudless-2024_3857 (ikke-kommersiell lisens)"),
    "ut": ("mapper.ut", Path, "mappen for ferdige verdener"),
    "cache": ("mapper.cache", Path, "mappen for det som er lastet ned"),
    "prosesser": ("bygging.prosesser", int, "hvor mange prosesser som skriver filer"),
}


def legg_til(ap: argparse.ArgumentParser, *navn: str) -> None:
    """Legger til --konfigurasjon og argumentene som er nevnt. Uten verdi gjelder det som står i konfigurasjonen."""
    ap.add_argument("--konfigurasjon", type=Path, help="en annen fil enn configuration.yaml i denne mappen eller over")
    for n in navn:
        nokkel, typ, hjelp = FELLES[n]
        ap.add_argument(f"--{n}", type=typ, help=f"{hjelp} ({nokkel})")


def oppsett_fra(a: argparse.Namespace, verden: str | None = None) -> Oppsett:
    """Konfigurasjonen for en verden, med det som er gitt på kommandolinjen øverst."""
    over: dict = {}
    for n, (nokkel, _, _) in FELLES.items():
        v = getattr(a, n, None)
        if v is not None:
            *foran, siste = nokkel.split(".")
            d = over
            for k in foran:
                d = d.setdefault(k, {})
            d[siste] = v.resolve().as_posix() if isinstance(v, Path) else v
    return les_oppsett(a.konfigurasjon, verden, over, innebygd())


def nett(o: Oppsett) -> Nett:
    n = o["nett"]
    return Nett(n["brukeragent"], n["samtidige_per_tjener"], n["forsok"], n["tidsgrense_s"])


def krev_innebygd(o: Oppsett, navn: str, kjente) -> None:
    """Stopper for det som kan vises, men ikke bygges ennå."""
    if o.opphav[("navn",)] != KODE:
        raise Konfigurasjonsfeil(
            f"{o.opphav[('navn',)]}: verdener i verden.yaml kan vises med «vis», men ikke bygges ennå. Det kommer i AP-39."
        )
    if navn not in kjente:
        raise Konfigurasjonsfeil(f"«{navn}» må stå rett etter bygg: minecraft-worlds bygg {navn} …")
