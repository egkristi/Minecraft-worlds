# SPDX-License-Identifier: Apache-2.0
"""Kommandoen minecraft-worlds.

minecraft-worlds hent <verden>         henter kartdataene
minecraft-worlds bygg <verden>         bygger en verden av det som er hentet
minecraft-worlds alt <verden>          henter, bygger, kontrollerer og pakker
minecraft-worlds kart <verden> …       lager data til kartet på nett
minecraft-worlds gps ut/Verden …       regner mellom GPS og Minecraft
minecraft-worlds pakk ut/Verden …      lager zip-filen
minecraft-worlds kontroller <verden>   måler en ferdig verden mot kartet
minecraft-worlds fasit lag …           lager eller kontrollerer et avtrykk av en verden
minecraft-worlds rydd                  viser hva i cachen som ikke er i bruk
"""

import importlib
import sys

DELER = {
    "hent": ("henting", "henter kartdataene en verden trenger, og ser etter endringer"),
    "bygg": ("bygging", "bygger en verden"),
    "alt": ("alt", "henter, bygger, kontrollerer og pakker"),
    "ny": ("ny", "lager mappen for et nytt sted"),
    "vis": ("konfigurasjon.vis", "viser konfigurasjonen for en verden"),
    "kart": ("kart.nettkart", "lager data til kartet på nett"),
    "gps": ("kart.gps", "regner mellom GPS og Minecraft"),
    "pakk": ("pakking", "lager zip-filen"),
    "kontroller": ("kvalitet", "måler en ferdig verden mot kartet"),
    "fasit": ("fasit", "lager eller kontrollerer et avtrykk av en verden"),
    "rydd": ("rydd", "viser eller sletter det i cachen som ingen verden bruker"),
}


def main(argv: list[str] | None = None) -> int:
    """Kjører delen av programmet som første argument sier. Resten av argumentene går videre."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in DELER:
        hjelp = bool(argv) and argv[0] in ("-h", "--help")
        ut = sys.stdout if hjelp else sys.stderr
        print("Bruk: minecraft-worlds <del> [argumenter]\n", file=ut)
        for navn, (_, tekst) in DELER.items():
            print(f"  {navn:<12}{tekst}", file=ut)
        print("\nLegg til --help etter delen for å se argumentene.", file=ut)
        return 0 if hjelp else 2
    modul = DELER[argv[0]][0]
    from .kilder.cache import IkkeHentet
    from .konfigurasjon import Konfigurasjonsfeil

    try:
        return importlib.import_module(f"minecraft_worlds.{modul}").main(argv[1:]) or 0
    except Konfigurasjonsfeil as e:
        print(f"Feil i konfigurasjonen:\n{e}", file=sys.stderr)
        return 2
    except IkkeHentet as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
