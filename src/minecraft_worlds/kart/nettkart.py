# SPDX-License-Identifier: Apache-2.0
"""Lager data til det interaktive kartet i docs/ for en ferdig verden.

minecraft-worlds kart stjernoya ut/Stjernoya_1-4_kart.png
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from ..kilder import hoyde, stedsnavn
from ..kilder.cache import Cache
from ..motor.rutenett import Grid, main_island, til_lokal
from ..motor.terreng import overview
from ..omrader import OYER
from ..valg import legg_til, nett, oppsett_fra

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


def grid_for(omr, cache, kilder, s=4.0, margin=1200):
    """Samme rutenett som oy.py velger for hele øya."""
    T = til_lokal(omr.proj)
    w, s_, e, n = omr.boks
    xs, ys = T.transform([w, e, w, e], [s_, s_, n, n])
    c = 50.0
    cg = Grid(min(xs), max(ys), int((max(xs) - min(xs)) / c), int((max(ys) - min(ys)) / c), c, omr.proj)
    dem = overview(cg, hoyde.finner(cache, kilder), kilder["nhm_dtm"].projeksjon)
    z, x = np.nonzero(main_island(dem > 0.3, cg, omr.punkt))
    b = (
        cg.w + x.min() * c - margin,
        cg.n - (z.max() + 1) * c - margin,
        cg.w + (x.max() + 1) * c + margin,
        cg.n - z.min() * c + margin,
    )
    W, H = (math.ceil((b[2] - b[0]) / s / 512) * 512, math.ceil((b[3] - b[1]) / s / 512) * 512)
    return Grid((b[0] + b[2]) / 2 - W * s / 2, (b[1] + b[3]) / 2 + H * s / 2, W, H, s, omr.proj), cg, dem


def skriv(oy, omr, g, cg, dem, names, bilde, ut, tillegg=None, ruter=None, bakke=None):
    """bakke: høydelagene i halv oppløsning fra samlet.py. Da lander teleporteringen rett over den virkelige bakken."""
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(bilde).convert("RGB")
    im.thumbnail((3600, 3600))
    im.save(ut / f"{oy}.jpg", quality=84)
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
    (ut / f"{oy}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(oy, g.W, g.H, len(navn), "steder")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="minecraft-worlds kart", description="Lager data til kartet på nett.")
    ap.add_argument("oy", choices=sorted(OYER), help="hvilken øy")
    ap.add_argument("bilde", type=Path, help="kartbildet som ble laget sammen med verdenen")
    legg_til(ap, "cache")
    a = ap.parse_args(argv)
    omr, o = OYER[a.oy], oppsett_fra(a, a.oy)
    cache = Cache(o.mappe("cache"), nett(o)).under(a.oy)
    g, cg, dem = grid_for(omr, cache, o.kilder)
    names = stedsnavn.fetch_names(g, cache, o.kilder["stedsnavn"])
    skriv(a.oy, omr, g, cg, dem, names, a.bilde, o.mappe("nettkart"))


if __name__ == "__main__":
    main()
