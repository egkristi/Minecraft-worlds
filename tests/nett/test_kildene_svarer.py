# SPDX-License-Identifier: Apache-2.0
"""Ett lite oppslag hos hver kilde. Kjøres bare når du ber om det: uv run pytest -m nett"""

import json

import pytest

from minecraft_worlds.kilder import bilde, geonorge, hoyde, osm, sjo, stedsnavn
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.motor.rutenett import Grid, til_lokal
from minecraft_worlds.omrader import STJERNOYA
from minecraft_worlds.valg import nett

pytestmark = pytest.mark.nett


@pytest.fixture
def cache(tmp_path, oppsett):
    return Cache(tmp_path, nett(oppsett))


@pytest.fixture
def kilder(oppsett):
    return oppsett.kilder


@pytest.fixture
def pollen():
    """Fire kvadratkilometer ved Pollen, 250 x 250 blokker."""
    x, y = til_lokal(STJERNOYA.proj).transform(22.8356, 70.3415)
    return Grid(x - 500, y + 500, 125, 125, 8.0, STJERNOYA.proj)


@pytest.mark.parametrize("slag", ["dtm", "dom"])
def test_hoydemodellen(slag, cache, kilder):
    x, y = 792992, 7821992
    f = hoyde.wcs_tile(cache, kilder[f"nhm_{slag}"], slag, (x, y, x + 500, y + 500), 10.0)
    assert f.stat().st_size > 5000


def test_dybder(pollen, cache, kilder):
    assert sjo.load_sea(pollen, cache, kilder["emodnet"]).shape == pollen.shape


def test_satellittbilde(pollen, cache, kilder):
    rgb = bilde.load_rgb(pollen, cache, kilder["satellitt"], None, lambda b: True)
    assert rgb.shape == (3, *pollen.shape) and rgb.std() > 1


def test_stedsnavn(pollen, cache, kilder):
    assert "Pollen" in {t["name"] for _, _, t in stedsnavn.fetch_names(pollen, cache, kilder["stedsnavn"])}


@pytest.mark.parametrize("navn", ["n50", "vegnett", "bygningspunkt"])
def test_geonorge_har_alta(navn, cache, kilder):
    k = kilder[navn]
    assert any(a["code"] == "5601" for a in json.loads(cache.http(f"{k.tjener}/codelists/area/{k.datasett}")))


def test_grensen_for_alta(cache, kilder):
    assert geonorge.omrade(cache, kilder["grenser"], "kommuner", "5601").area > 0


def test_openstreetmap(cache, kilder):
    lag = osm.les(osm.fetch_osm(cache, kilder["osm"], (22.80, 70.33, 22.87, 70.35)), STJERNOYA.proj)
    assert lag.pts or lag.line or lag.poly
