# SPDX-License-Identifier: Apache-2.0
"""Bygger en verden som er definert i verdener/.

uv run minecraft-worlds bygg <verden>                  hele stedet, i målestokken som står i konfigurasjonen
uv run minecraft-worlds bygg <verden> --saves auto     rett inn i Minecraft
uv run minecraft-worlds bygg <verden> --skala 1 --utsnitt 58.3405,8.5934,1000    1:1 rundt et punkt
uv run minecraft-worlds bygg <verden> --ortofoto bilde.tif     eget georeferert flyfoto oppå satellittbildet
"""

import argparse

from . import enkel, samlet
from .kilder.cache import Cache
from .konfigurasjon import Konfigurasjonsfeil
from .valg import FELLES, legg_til, nett, oppsett_fra

I_ETT = ("skala", "margin", "bildelag", "utsnitt", "dem", "ortofoto", "naboland", "spawn", "saves", "panorama")
BARE_RAMME = ("liv", "batruter", "reisemal", "tekster", "kart")  # nøkler som ennå bare brukes for store verdener
I_RUTER = ("bare_terreng", "bare_ruter")


def argumenter() -> argparse.ArgumentParser:
    """Argumentene til minecraft-worlds bygg."""
    ap = argparse.ArgumentParser(
        prog="minecraft-worlds bygg", description="Bygger et norsk sted som Minecraft-verden (Java Edition)."
    )
    ap.add_argument("verden", help="navnet på en mappe i verdener")
    legg_til(ap, *FELLES)
    en = ap.add_argument_group("verdener som bygges i ett stykke")
    en.add_argument("--utsnitt", help="lat,lon,radius_i_meter for bare en del av stedet")
    en.add_argument("--dem", nargs="*", help="egne høyde-GeoTIFF-er (f.eks. fra hoydedata.no) i stedet for nedlasting")
    en.add_argument("--ortofoto", nargs="*", help="georeferert flyfoto (GeoTIFF) som legges over satellittbildet")
    en.add_argument("--naboland", action="store_true", help="ta med øyer rundt som havner innenfor kartet")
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


def main(argv=None) -> None:
    a = argumenter().parse_args(argv)
    o = oppsett_fra(a, a.verden)
    ramme = o["utsnitt.type"] == "ramme"
    if not ramme and (uvirksom := [n for n in BARE_RAMME if n in o.data]):
        raise Konfigurasjonsfeil(
            f"{o.opphav[(uvirksom[0],)]}: {uvirksom[0]} virker bare når utsnitt.type er ramme. "
            f"{o['navn']} har {o['utsnitt.type']}."
        )
    galt = [n for n in (I_ETT if ramme else I_RUTER) if getattr(a, n)]
    if galt:
        hva = "bygges i ruter" if ramme else "bygges i ett stykke"
        raise Konfigurasjonsfeil(f"--{galt[0].replace('_', '-')} kan ikke brukes for {o['navn']}, som {hva}.")
    (samlet if ramme else enkel).bygg(a, o, Cache(o.mappe("cache"), nett(o)))
