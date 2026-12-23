# SPDX-License-Identifier: Apache-2.0
"""Kartdata og egne rettelser."""

import json

import numpy as np
from shapely.geometry import LineString, box

from minecraft_worlds.kilder import geonorge
from minecraft_worlds.motor.kartlag import Kartlag, rettelser
from oppdiktet import STED


def test_rettelser(tmp_path):
    f = tmp_path / "x.geojson"
    ring = [[22.8, 70.3], [22.81, 70.3], [22.81, 70.31], [22.8, 70.3]]
    F = lambda t, g, c, **p: {
        "type": "Feature",
        "properties": {"type": t, **p},
        "geometry": {"type": g, "coordinates": c},
    }
    f.write_text(
        json.dumps(
            {
                "features": [
                    F("hus", "Polygon", [ring]),
                    F("fjern_hus", "Polygon", [ring]),
                    F("veg", "LineString", ring[:2]),
                    F("skilt", "Point", ring[0], navn="Prøve"),
                ]
            }
        )
    )
    o = Kartlag()
    assert (
        len(rettelser(o, f, STED.proj)) == 1
        and len(o.poly["building"]) == 1
        and len(o.line) == 1
        and o.pts[0][2]["name"] == "Prøve"
    )


def test_bygninger_faar_type():
    from shapely.geometry import box

    tak, typ = geonorge.bygninger(
        [box(0, 0, 10, 10), box(500, 500, 510, 510)], np.array([[5, 5, 671], [100, 100, 183]], float)
    )
    assert typ == [671, 183] and len(tak) == 2  # steinblokka på (500, 500) er borte


def test_klipp_tar_bort_det_som_er_utenfor():
    k = Kartlag()
    k.poly = {"wood": [box(-10, 0, 10, 10), box(50, 50, 60, 60)], "building": [box(1, 1, 3, 3), box(20, 1, 22, 3)]}
    k.hustype = [111, 222]
    k.line = [(LineString([(-5, 5), (15, 5), (15, 8), (-5, 8)]), {"highway": "path"})]
    k.pts = [(5, 5, {"name": "inne"}), (11, 5, {"name": "ute"})]
    k.klipp(box(0, 0, 10, 10))
    assert [p.bounds for p in k.poly["wood"]] == [(0, 0, 10, 10)]
    assert len(k.poly["building"]) == 1 and k.hustype == [111]
    assert sorted(p.length for p, _ in k.line) == [10, 10] and [q[2]["name"] for q in k.pts] == ["inne"]
