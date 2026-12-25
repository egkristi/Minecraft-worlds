# SPDX-License-Identifier: Apache-2.0
"""Kartdata og egne rettelser."""

import json

from shapely.geometry import LineString, box

from minecraft_worlds.motor.bygninger import koble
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


def test_hus_faar_slag_og_grunnflate():
    punkt = [(5, 5, "kirke", 10, 20), (100, 100, "naust", 6, 9)]
    tak, slag = koble([box(0, 0, 10, 10), box(500, 500, 510, 510)], punkt)
    assert slag == ["kirke", "naust"] and len(tak) == 2  # steinblokka på (500, 500) er borte
    assert sorted((tak[1].bounds[2] - tak[1].bounds[0], tak[1].bounds[3] - tak[1].bounds[1])) == [6, 9]


def test_store_bygninger_faar_grunnflaten_fra_kartet():
    hall, annen = box(0, 0, 40, 60), box(200, 0, 240, 30)
    tak = [
        box(5, 5, 15, 15),
        box(20, 40, 30, 50),
        box(60, 0, 70, 12),
        box(199, -1, 240, 31),
    ]  # to biter av taket på hallen
    punkt = [
        (20, 30, "storbygg", 25, 30),
        (30, 10, "ukjent", 9, 13),
        (65, 6, "bolig", 9, 12),
        (220, 15, "fjos", 12, 20),
    ]
    ut, slag = koble(tak, punkt, [hall, annen])
    assert sorted(zip([p.bounds for p in ut], slag)) == [
        ((0, 0, 40, 60), "storbygg"),  # flaten fra kartet, og verken takbitene eller en egen boks for punktene
        ((60, 0, 70, 12), "bolig"),
        ((199, -1, 240, 31), "fjos"),  # taket er målt i ett stykke, og brukes
    ]
    assert koble([], [], [hall]) == ([hall], ["storbygg"]), "uten bygningspunkter"


def test_klipp_tar_bort_det_som_er_utenfor():
    k = Kartlag()
    k.poly = {"wood": [box(-10, 0, 10, 10), box(50, 50, 60, 60)], "building": [box(1, 1, 3, 3), box(20, 1, 22, 3)]}
    k.hustype = ["bolig", "naust"]
    k.line = [(LineString([(-5, 5), (15, 5), (15, 8), (-5, 8)]), {"highway": "path"})]
    k.pts = [(5, 5, {"name": "inne"}), (11, 5, {"name": "ute"})]
    k.klipp(box(0, 0, 10, 10))
    assert [p.bounds for p in k.poly["wood"]] == [(0, 0, 10, 10)]
    assert len(k.poly["building"]) == 1 and k.hustype == ["bolig"]
    assert sorted(p.length for p, _ in k.line) == [10, 10] and [q[2]["name"] for q in k.pts] == ["inne"]
