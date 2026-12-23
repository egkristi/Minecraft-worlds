# SPDX-License-Identifier: Apache-2.0
"""Leser GML-filene fra Geonorge."""

import xml.etree.ElementTree as ET
from collections import Counter

import numpy as np


def objekter(fil, typer, andre: Counter | None = None):
    """(type, egenskaper, geometrier) for objekttypene i en GML-fil. Geometri er ("linje", Nx2/3), ("flate", ytre, [hull]) eller ("punkt", koordinater).

    andre teller objekttypene som ikke er med i typer."""
    kort = lambda e: e.tag.rsplit("}", 1)[-1]
    ko = lambda e, n: np.array(e.text.split(), float).reshape(-1, n)
    dyp, forrige = 0, ""
    for ev, e in ET.iterparse(fil, ("start", "end")):
        k = kort(e)
        if ev == "start":
            if andre is not None and forrige in ("featureMember", "member") and k not in typer:
                andre[k] += 1
            forrige = k
        if k in typer:
            dyp += 1 if ev == "start" else -1
        if ev == "start" or dyp:
            continue
        if k in typer:
            eg: dict = {}
            geo: list = []
            for u in e.iter():
                q = kort(u)
                n = int(u.get("srsDimension", 2))
                if q == "LineString":
                    geo.append(("linje", ko(next(c for c in u if kort(c) == "posList"), n)))
                elif q == "Point":
                    geo.append(("punkt", ko(next(c for c in u if kort(c) == "pos"), n)[0]))
                elif q == "Surface":
                    for pt in (c for c in u.iter() if kort(c) == "PolygonPatch"):
                        r: dict = {"exterior": [], "interior": []}
                        for c in pt:
                            r.setdefault(kort(c), []).extend(ko(x, n)[:, :2] for x in c.iter() if kort(x) == "posList")
                        geo.append(("flate", r["exterior"][0], r["interior"]))
                elif len(u) == 0 and u.text and u.text.strip():
                    eg.setdefault(q, u.text.strip())
            yield k, eg, geo
            e.clear()
        elif k in ("featureMember", "member"):
            e.clear()
