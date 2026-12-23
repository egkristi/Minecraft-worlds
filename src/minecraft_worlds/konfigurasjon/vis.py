# SPDX-License-Identifier: Apache-2.0
"""minecraft-worlds vis: den endelige konfigurasjonen for en verden, og hvor hver verdi kom fra."""

import argparse
import json

from ..valg import FELLES, legg_til, oppsett_fra
from .lag import blader, hent
from .oppsett import Oppsett
from .yamlfil import tekst_av


def _vis(v) -> str:
    """Tekst som den er, og hele tall uten desimaler."""
    if isinstance(v, str):
        return v
    return str(int(v)) if isinstance(v, float) and v.is_integer() else json.dumps(v, ensure_ascii=False)


def tabell(o: Oppsett) -> str:
    """Én linje per verdi: nøkkel, verdi og opphav."""
    rader = []
    sist = (
        "bygging",
        "minecraft",
        "mapper",
        "landprofil",
        "nett",
        "kilder",
    )  # det som er felles, kommer etter verdenen
    nokler = sorted(o.data, key=lambda k: sist.index(k) if k in sist else -1)
    for sti in (s for k in nokler if k != "skjema" for s in blader(o.data[k], (k,))):
        v = hent(o.data, sti)
        rader.append((tekst_av(sti), _vis(v), o.opphav[sti]))
    a, b = (min(max(len(r[i]) for r in rader), maks) for i, maks in ((0, 40), (1, 60)))
    return "\n".join(f"{n:<{a}}  {v:<{b}}  {kilde}" for n, v, kilde in rader)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(
        prog="minecraft-worlds vis", description="Viser konfigurasjonen for en verden, og hvor hver verdi kom fra."
    )
    ap.add_argument("verden", help="navnet på en mappe i verdener, eller stjernoya, seiland, soroya eller rognsund")
    legg_til(ap, *FELLES)
    a = ap.parse_args(argv)
    print(tabell(oppsett_fra(a, a.verden)))
