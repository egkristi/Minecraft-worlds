# SPDX-License-Identifier: Apache-2.0
"""Ett lite oppslag hos hver kilde. Kjøres bare når du ber om det: uv run pytest -m nett"""

import json

import pytest

from minecraft_worlds.kilder import bilde, geonorge, hoyde, osm, sjo, stedsnavn
from minecraft_worlds.kilder.cache import Cache, http
from minecraft_worlds.motor.rutenett import Grid, til_lokal
from minecraft_worlds.omrader import STJERNOYA

pytestmark = pytest.mark.nett


@pytest.fixture
def pollen():
    """Fire kvadratkilometer ved Pollen, 250 x 250 blokker."""
    x, y = til_lokal(STJERNOYA.proj).transform(22.8356, 70.3415)
    return Grid(x - 500, y + 500, 125, 125, 8.0, STJERNOYA.proj)


@pytest.mark.parametrize("slag", ["dtm", "dom"])
def test_hoydemodellen(slag, tmp_path):
    x, y = 792992, 7821992
    f = hoyde.wcs_tile(Cache(tmp_path), slag, (x, y, x + 500, y + 500), 10.0)
    assert f.stat().st_size > 5000


def test_dybder(pollen, tmp_path):
    assert sjo.load_sea(pollen, Cache(tmp_path)).shape == pollen.shape


def test_satellittbilde(pollen, tmp_path):
    rgb = bilde.load_rgb(pollen, Cache(tmp_path), "s2cloudless_3857", None, lambda b: True)
    assert rgb.shape == (3, *pollen.shape) and rgb.std() > 1


def test_stedsnavn(pollen, tmp_path):
    assert "Pollen" in {t["name"] for _, _, t in stedsnavn.fetch_names(pollen, Cache(tmp_path))}


@pytest.mark.parametrize("sett", geonorge.SETT)
def test_geonorge_har_alta(sett):
    omr = json.loads(http(f"{geonorge.API}/codelists/area/{geonorge.SETT[sett]}"))
    assert any(a["code"] == "5601" for a in omr)


def test_openstreetmap(tmp_path):
    lag = osm.les(osm.fetch_osm(Cache(tmp_path), (22.80, 70.33, 22.87, 70.35)), STJERNOYA.proj)
    assert lag.pts or lag.line or lag.poly
