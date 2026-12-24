# SPDX-License-Identifier: Apache-2.0
"""Bygger et lite utsnitt av den oppdiktede øya med hver av typene, uten nett. Et nytt sted skal ikke kreve kode."""

import json
from pathlib import Path

import numpy as np
import pytest
from shapely import contains_xy
from shapely.geometry import Point, Polygon, mapping
from shapely.ops import transform

import oppdiktet
from minecraft_worlds import bygging, enkel
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.motor.rutenett import til_lokal
from minecraft_worlds.valg import oppsett_fra

ROT = Path(__file__).resolve().parents[2]
LON, LAT = (float(v) for v in oppdiktet.inv.transform(3000, 500))  # inne på øya
BOKS = {"vest": LON - 0.012, "ost": LON + 0.012, "sor": LAT - 0.004, "nord": LAT + 0.004}
TREKANT = Polygon([(LON - 0.012, LAT - 0.004), (LON + 0.012, LAT - 0.004), (LON, LAT + 0.004)])
TYPER = {
    "radius": {"type": "radius", "punkt": {"lat": LAT, "lon": LON}, "radius_m": 450},
    "boks": {"type": "boks", "boks": BOKS, "margin_m": 0},
    "polygon": {"type": "polygon", "polygon": "omriss.geojson", "margin_m": 100},
    "kommuner": {"type": "kommuner", "kommuner": ["0101"], "margin_m": 100},
}


def http(u, *a, **k):
    if "kommuneinfo" in u:
        return json.dumps({"omrade": mapping(TREKANT)}).encode()
    return oppdiktet.http(u, *a, **k)


@pytest.mark.parametrize("navn", TYPER)
def test_utsnitt_bygges(navn, tmp_path):
    (tmp_path / "configuration.yaml").write_text((ROT / "configuration.yaml").read_text("utf8"), encoding="utf8")
    m = tmp_path / "verdener/sted"
    m.mkdir(parents=True)
    utsnitt = json.dumps(TYPER[navn])
    (m / "verden.yaml").write_text(
        f'skjema: 1\nnavn: Sted\nkommuner: ["0101"]\nutsnitt: {utsnitt}\nbygging: {{fro: 3}}\n', encoding="utf8"
    )
    f = {"type": "Feature", "properties": {}, "geometry": mapping(TREKANT)}
    (m / "omriss.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [f]}), encoding="utf8")
    a = bygging.argumenter().parse_args(["sted", "--konfigurasjon", str(tmp_path / "configuration.yaml")])
    verden, g = enkel.bygg(a, oppsett_fra(a, "sted"), Cache(tmp_path / "cache", http))
    assert verden == tmp_path / "ut/sted_1-4" and (g.W, g.H) == (512, 512)

    trekant = transform(til_lokal(g.proj).transform, TREKANT) if navn in ("polygon", "kommuner") else None
    rng, inne, ute = np.random.default_rng(1), [], []
    while len(inne) < 40 or (trekant is not None and len(ute) < 40):
        x, z = (int(v) for v in rng.integers(10, 502, 2))
        lx, ly = g.w + (x + 0.5) * g.s, g.n - (z + 0.5) * g.s
        if trekant is not None and trekant.exterior.distance(Point(lx, ly)) < 30:
            continue
        h = float(oppdiktet.height(*til_lokal(oppdiktet.STED.proj).transform(*_grader(g, lx, ly))))
        y = oppdiktet.solid(verden / "region/r.0.0.mca", x, z) - 62
        if trekant is None or contains_xy(trekant, lx, ly):
            inne.append(y - h / g.s)
        else:
            ute.append(y)
    assert np.percentile(np.abs(inne), 95) <= 1.5, "terrenget treffer ikke den kjente formen"
    assert all(y < 0 for y in ute), "land utenfor grensen er med"


def test_utsnitt_fra_kommandolinjen_starter_midt_i(tmp_path):
    """--utsnitt gir en liten bit av en øy, og spilleren starter der."""
    punkt = f"{LAT},{LON},400"
    a = bygging.argumenter().parse_args(["stjernoya", "--utsnitt", punkt, "--ut", str(tmp_path / "ut")])
    verden, g = enkel.bygg(a, oppsett_fra(a, "stjernoya"), Cache(tmp_path / "cache", http))
    m = json.loads((verden / "verden.json").read_text("utf8"))
    x, _, z = m["start"]
    assert (g.W, g.H) == (512, 512) and abs(x - 256) < 20 and abs(z - 256) < 20


def _grader(g, x, y):
    return til_lokal(g.proj).transform(x, y, direction="INVERSE")
