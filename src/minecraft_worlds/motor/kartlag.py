# SPDX-License-Identifier: Apache-2.0
"""Kartdata på motorens form, uansett hvor de kommer fra."""

import json
from pathlib import Path

import numpy as np

from ..logg import log
from .rutenett import til_lokal


class Kartlag:
    """Flater, linjer og punkter i lokale meter, med egenskaper på samme form som i OpenStreetMap."""

    def __init__(self):
        self.poly: dict = {}  # slag -> flater
        self.line: list = []  # (linje, egenskaper)
        self.pts: list = []  # (x, y, egenskaper)
        self.hustype: list = []  # bygningstype for hver flate i poly["building"], 0 er ukjent

    def mask(self, kinds, g, touched=False):
        from rasterio.features import rasterize

        sh = [p for k in kinds for p in self.poly.get(k, []) if not p.is_empty]
        return (
            rasterize(sh, g.shape, transform=g.tr, all_touched=touched, dtype="uint8").astype(bool)
            if sh
            else np.zeros(g.shape, bool)
        )


def rettelser(kart, path, proj):
    """Egne rettelser fra GeoJSON (lengde/breddegrad). egenskapen "type" styrer: hus, fjern_hus, vann, skog, myr, berg, veg, sti, bekk, kai, skilt."""
    from shapely.geometry import shape
    from shapely.ops import transform

    if not Path(path).exists():
        return []
    T = til_lokal(proj)
    fjern = []
    n = 0
    flate = dict(hus="building", vann="water", skog="wood", myr="wetland", berg="bare_rock")
    linje = dict(
        veg={"highway": "tertiary"}, sti={"highway": "path"}, bekk={"waterway": "stream"}, kai={"man_made": "pier"}
    )
    for f in json.loads(Path(path).read_text(encoding="utf8"))["features"]:
        t = f["properties"].get("type")
        p = transform(T.transform, shape(f["geometry"]))
        n += 1
        if t in flate:
            kart.poly.setdefault(flate[t], []).append(p)
        elif t in linje:
            kart.line.append((p, linje[t]))
        elif t == "fjern_hus":
            fjern.append(p)
        elif t == "skilt":
            kart.pts.append((p.x, p.y, {"name": f["properties"]["navn"], "sami": f["properties"].get("samisk", "")}))
        else:
            raise ValueError(f"Ukjent type i {path}: {t}")
    log(f"{n} egne rettelser fra {path}")
    return fjern
