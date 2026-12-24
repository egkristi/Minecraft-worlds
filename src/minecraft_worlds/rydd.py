# SPDX-License-Identifier: Apache-2.0
"""Finner det i cachen som ingen verden bruker.

uv run minecraft-worlds rydd            viser hva som kan slettes
uv run minecraft-worlds rydd --slett    sletter det

Det som er i bruk, er det nyeste øyeblikksbildet for hvert utsnitt, og det som sist ble bygget.
"""

import argparse
import time
from collections.abc import Iterable
from pathlib import Path

from .kilder import oyeblikksbilde
from .kilder.cache import AVLEDET, BILDER, EGNE
from .kilder.lager import FILER, Lager
from .konfigurasjon import Konfigurasjonsfeil
from .valg import legg_til, oppsett_fra

DOGN = 86400


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="minecraft-worlds rydd", description=__doc__.splitlines()[0])
    legg_til(ap, "cache")
    ap.add_argument("--slett", action="store_true", help="slett det som vises")
    a = ap.parse_args(argv)
    print(rydd(oppsett_fra(a).mappe("cache"), a.slett))


def rydd(cache: Path, slett: bool) -> str:
    """Det som ikke er i bruk, som tekst. Med slett er det borte etterpå."""
    bilder = list(oyeblikksbilde.alle(cache))
    if not bilder:
        raise Konfigurasjonsfeil(
            f"Det finnes ingen øyeblikksbilder i {cache}, så ingenting er i bruk ennå. Kjør hent for verdenene dine først."
        )
    lager = Lager(cache)
    i_bruk = {f.sha256 for b, brukes in bilder if brukes for d in b.deler.values() for f in d.filer.values()}
    forkastet = [cache / BILDER / b.verden / f"{b.id}.json" for b, brukes in bilder if not brukes]
    ledige = {
        d.kilde + "/" + d.navn: d for d in lager.alle() if d.filer and not i_bruk & {f.sha256 for f in d.filer.values()}
    }
    gjeldende = {f.sha256 for d in lager.alle() for f in d.filer.values()}
    filer = [p for p in sorted((cache / FILER).glob("*/*")) if p.stem not in i_bruk]
    halve = [p for p in filer if p.suffix == ".del" and time.time() - p.stat().st_mtime > DOGN]
    filer = [p for p in filer if p.suffix != ".del"]
    gamle, ubrukte = ([p for p in filer if (p.stem in gjeldende) == b] for b in (False, True))
    ut = [
        f"I bruk: {len(i_bruk)} filer i {sum(brukes for _, brukes in bilder)} øyeblikksbilder",
        f"Eldre øyeblikksbilder: {len(forkastet)}",
        f"Eldre utgaver av kartdata: {len(gamle)} filer, {_mb(gamle)}",
        f"Hentet, men ikke brukt av noen verden: {len(ubrukte)} filer, {_mb(ubrukte)}",
    ]
    if slett:
        for d in ledige.values():
            lager.slett(d)
        for p in (*forkastet, *gamle, *ubrukte, *halve):
            p.unlink(missing_ok=True)
        ut.append("Slettet.")
    elif forkastet or gamle or ubrukte or halve:
        ut.append("Slett det med: uv run minecraft-worlds rydd --slett")
    avledet = list((cache / AVLEDET).glob("*"))
    ut.append(f"Mellomresultater i {AVLEDET}/: {_mb(avledet)}. Mappen kan slettes når som helst, og lages på nytt")
    if gammel := sorted(m.name for m in cache.glob("*") if m.is_dir() and m.name not in EGNE):
        ut.append(
            f"Fra den gamle ordningen: {', '.join(gammel)}. Når hent er kjørt for alle verdenene du bruker, kan du slette "
            "mappene. De tar ikke ekstra plass på vanlige filsystemer, for filene er de samme"
        )
    return "\n".join(ut)


def _mb(filer: Iterable[Path]) -> str:
    return f"{sum(p.stat().st_size for p in filer) / 1e6:.0f} MB"
