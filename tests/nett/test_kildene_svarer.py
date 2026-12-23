# SPDX-License-Identifier: Apache-2.0
"""Ett lite oppslag hos hver kilde. Kjøres bare når du ber om det: uv run pytest -m nett"""

import pytest

from minecraft_worlds.kilder import bilde, sjo, stedsnavn
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.kilder.hoyde import Hoyder
from minecraft_worlds.kilder.protokoller.overpass import les as les_osm
from minecraft_worlds.kilder.valg import Kildevalg
from minecraft_worlds.motor.rutenett import Grid, til_lokal
from minecraft_worlds.valg import nett
from oppdiktet import STED

pytestmark = pytest.mark.nett


@pytest.fixture
def kilder(tmp_path, oppsett):
    return Kildevalg(oppsett, Cache(tmp_path, nett(oppsett)))


@pytest.fixture
def pollen():
    """Fire kvadratkilometer ved Pollen, 250 x 250 blokker."""
    x, y = til_lokal(STED.proj).transform(22.8356, 70.3415)
    return Grid(x - 500, y + 500, 125, 125, 8.0, STED.proj)


@pytest.mark.parametrize("slag", ["dtm", "dom"])
def test_hoydemodellen(slag, kilder):
    x, y = 792992, 7821992
    assert Hoyder(kilder)(slag, (x, y, x + 500, y + 500), 10.0).stat().st_size > 5000


def test_dybder(pollen, kilder):
    ut = sjo.dybder(pollen, kilder)
    assert ut.shape == pollen.shape and kilder.brukt == {"emodnet": {"sjobunn"}}


@pytest.mark.parametrize("navn", ["satellitt", "satellitt_2024"])
def test_satellittbilde(navn, pollen, tmp_path, oppsett):
    oppsett.data["lag"]["bilde"] = [navn]
    oppsett.data["lisenser"]["tillatt"].append("CC-BY-NC-SA-4.0")
    rgb = bilde.farger(pollen, Kildevalg(oppsett, Cache(tmp_path, nett(oppsett))), lambda b: True)
    assert rgb.shape == (3, *pollen.shape) and rgb.std() > 1


def test_stedsnavn(pollen, kilder):
    assert "Pollen" in {t["name"] for _, _, t in stedsnavn.navn(pollen, kilder)}


@pytest.mark.parametrize("navn", ["n50", "vegnett", "bygningspunkt"])
def test_geonorge_har_alta(navn, kilder):
    assert "5601" in kilder.objekter[navn].omrader


def test_grensene(kilder):
    from shapely.geometry import box

    (grenser,) = kilder.kilder("grenser")
    assert grenser.omrade("kommuner", "5601").area > 0
    assert grenser.kommuner_i(box(8.58, 58.33, 8.60, 58.35)) == ["4202"]


def test_openstreetmap(kilder):
    lag = les_osm(kilder.objekter["osm"].hent((22.80, 70.33, 22.87, 70.35)), STED.proj)
    assert lag.pts or lag.line or lag.poly
