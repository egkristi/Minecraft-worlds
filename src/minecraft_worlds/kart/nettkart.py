# SPDX-License-Identifier: Apache-2.0
"""Lager data til det interaktive kartet i docs/ for en ferdig verden.

minecraft-worlds kart <verden> ut/Verden_1-4_kart.png
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from ..kilder import stedsnavn
from ..kilder.hoyde import Hoyder
from ..kilder.oyeblikksbilde import HELE, apne
from ..kilder.valg import Kildevalg
from ..konfigurasjon import Konfigurasjonsfeil
from ..konfigurasjon.definisjon import omrade
from ..motor.rutenett import Grid, main_island, til_lokal
from ..motor.terreng import overview
from ..utsnitt import les_utsnitt
from ..valg import legg_til, oppsett_fra

VIS = {
    "By": 1,
    "Tettsted": 1,
    "Tettbebyggelse": 1,
    "Bygdelag (bygd)": 2,
    "Grend": 2,
    "Isbre": 2,
    "Fjord": 2,
    "Sund i sjø": 1,
    "Øy i sjø": 2,
    "Fjell": 3,
    "Topp": 3,
    "Kirke": 3,
    "Fyrlykt": 4,
    "Ferjekai": 3,
    "Flyplass": 3,
    "Vann": 4,
    "Vik i sjø": 5,
    "Nes i sjø": 5,
    "Dal": 4,
    "Ås": 5,
    "Tjern": 6,
}


def grid_for(omr, u, finn: Hoyder, s: float):
    """Samme rutenett som steder/utsnittet.py velger for hele øya."""
    r = u.ramme(til_lokal(omr.proj))
    c, margin = 50.0, u.margin_m
    cg = Grid(r[0], r[3], int((r[2] - r[0]) / c), int((r[3] - r[1]) / c), c, omr.proj)
    dem = overview(cg, finn, finn.crs)
    z, x = np.nonzero(main_island(dem > 0.3, cg, u.sentrum))
    b = (
        cg.w + x.min() * c - margin,
        cg.n - (z.max() + 1) * c - margin,
        cg.w + (x.max() + 1) * c + margin,
        cg.n - z.min() * c + margin,
    )
    W, H = (math.ceil((b[2] - b[0]) / s / 512) * 512, math.ceil((b[3] - b[1]) / s / 512) * 512)
    return Grid((b[0] + b[2]) / 2 - W * s / 2, (b[1] + b[3]) / 2 + H * s / 2, W, H, s, omr.proj), cg, dem


def skriv(verden, omr, g, cg, dem, names, bilde, ut, tillegg=None, ruter=None, bakke=None):
    """bakke: høydelagene i halv oppløsning fra bygger.py. Da lander teleporteringen rett over den virkelige bakken."""
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(bilde).convert("RGB")
    im.thumbnail((3600, 3600))
    im.save(ut / f"{verden}.jpg", quality=84)
    navn = []
    for x, y, t in names:
        v = VIS.get(t["kind"])
        cx, cz = (int(q) for q in g.cell(x, y))
        if v is None or not (0 <= cx < g.W and 0 <= cz < g.H):
            continue
        i, j = (int(q) for q in cg.cell(x, y))
        h = float(dem[max(0, j - 2) : j + 3, max(0, i - 2) : i + 3].max())
        ty = min(318, round(omr.hav + h / g.s) + 10)
        if bakke is not None:
            a, b = cz // 2, cx // 2
            ty = min(318, max(int(bakke["ground"][max(0, a - 3) : a + 4, max(0, b - 3) : b + 4].max()), omr.hav) + 7)
        navn.append([t["name"], t["sami"] if t["sami"] != t["name"] else "", t["kind"], cx, ty, cz, v, t.get("id", 0)])
    navn.sort(key=lambda q: (q[6], q[0]))
    d = dict(
        navn=omr.navn,
        bredde=g.W,
        hoyde=g.H,
        nv=[g.w, g.n],
        s=g.s,
        proj=g.proj,
        steder=navn,
        liv=tillegg or [],
        ruter=ruter or [],
    )
    (ut / f"{verden}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(verden, g.W, g.H, len(navn), "steder")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="minecraft-worlds kart", description="Lager data til kartet på nett.")
    ap.add_argument("verden", help="navnet på en øy i verdener")
    ap.add_argument("bilde", type=Path, help="kartbildet som ble laget sammen med verdenen")
    legg_til(ap, "cache")
    a = ap.parse_args(argv)
    o = oppsett_fra(a, a.verden)
    if o["utsnitt.type"] != "oy":
        raise Konfigurasjonsfeil(f"{o['navn']} er ikke en øy. Kartdata for andre utsnitt lages ikke ennå.")
    u = les_utsnitt(o, lambda nr: None)
    omr = omrade(o, u.sentrum)
    kilder = Kildevalg(o, apne(o, HELE, siste=None), u.boks)
    g, cg, dem = grid_for(omr, u, Hoyder(kilder), float(o["bygging.meter_per_blokk"]))
    names = stedsnavn.navn(g, kilder)
    skriv(a.verden, omr, g, cg, dem, names, a.bilde, o.mappe("nettkart"))


if __name__ == "__main__":
    main()
