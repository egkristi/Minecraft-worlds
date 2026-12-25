# SPDX-License-Identifier: Apache-2.0
"""Hva som er med i en verden, regnet om til lokale meter."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .konfigurasjon import Konfigurasjonsfeil, Oppsett
from .motor.omrade import Punkt

Boks = tuple[float, float, float, float]  # vest, sør, øst, nord


@dataclass(frozen=True)
class Utsnitt:
    """Et utsnitt før kartprojeksjonen er valgt. Alt er i lengde- og breddegrad."""

    sentrum: Punkt
    boks: Boks | None = None  # hele utsnittet, eller der øya skal letes opp
    flate: object = None  # bare det som er innenfor, er med
    radius_m: float = 0
    margin_m: float = 0
    oy: bool = False  # bare landet som henger sammen med sentrum

    def ramme(self, til_meter) -> Boks:
        """Boksen rundt utsnittet i lokale meter, med marg. For en øy er det boksen den letes opp i."""
        if self.radius_m:
            x, y = til_meter.transform(*self.sentrum)
            r = self.radius_m
            return x - r, y - r, x + r, y + r
        assert self.boks
        w, s, e, n = self.boks
        xs, ys = til_meter.transform([w, e, w, e], [s, s, n, n])
        m = 0 if self.oy else self.margin_m
        return min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m


def les_utsnitt(o: Oppsett, grense: Callable[[str], object]) -> Utsnitt:
    """Utsnittet i en verden. grense gir flaten til en kommune, og brukes bare når utsnittet er kommuner."""
    u = o["utsnitt"]
    margin = u.get("margin_m", 0)
    punkt = lambda p: (p["lon"], p["lat"])
    boks = lambda b: (b["vest"], b["sor"], b["ost"], b["nord"])
    if u["type"] in ("oy", "boks"):
        b = boks(u["sokeboks"] if u["type"] == "oy" else u["boks"])
        if b[0] >= b[2] or b[1] >= b[3]:
            raise Konfigurasjonsfeil(f"{o['navn']}: boksen må ha vest mindre enn ost, og sor mindre enn nord.")
        if u["type"] == "oy":
            return Utsnitt(punkt(u["punkt"]), b, margin_m=margin, oy=True)
        return Utsnitt(_midt(b), b, margin_m=margin)
    if u["type"] == "radius":
        return Utsnitt(punkt(u["punkt"]), radius_m=u["radius_m"])
    if u["type"] in ("polygon", "kommuner"):
        from shapely.geometry import shape
        from shapely.ops import unary_union

        if u["type"] == "polygon":
            f = json.loads(Path(u["polygon"]).read_text(encoding="utf8"))["features"]
            flate = unary_union([shape(q["geometry"]).buffer(0) for q in f])
        else:
            flate = unary_union([grense(nr) for nr in u["kommuner"]])
        if flate.is_empty:
            raise Konfigurasjonsfeil(f"{o['navn']}: utsnittet er tomt.")
        return Utsnitt(_midt(flate.bounds), flate.bounds, flate, margin_m=margin)
    return Utsnitt(punkt(u["senter"]))  # en ramme leses av steder/ramme.py


def _midt(b) -> Punkt:
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
