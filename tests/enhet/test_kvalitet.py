# SPDX-License-Identifier: Apache-2.0
"""Kontrollen av båtene i rute leser den ferdige datapakken, og må finne det en båt gjør mellom punktene i planen."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from minecraft_worlds.kvalitet import avvik
from minecraft_worlds.kvalitet.maaling import Punkt
from minecraft_worlds.kvalitet.rapport import _dyr, _rutene, _seilas
from minecraft_worlds.liv import datapakke, modeller, ruter
from minecraft_worlds.liv.seilas import seilas, skrog
from minecraft_worlds.motor.rutenett import Grid

HAV = 44


@pytest.fixture
def tur(tmp_path):
    """En båt som går fram og tilbake i åpent hav, og planen den følger."""
    g, w = np.full((600, 600), 30, np.int16), np.full((600, 600), HAV, np.int16)
    s = ruter.Sjokart(g, w, HAV)
    plan, T = ruter.tidsplan([s.seil([(200, 300), (700, 340)]), s.seil([(700, 340), (900, 900)])], 1.9, s)
    datapakke.datapack(tmp_path, "prove_liv", "Prøve", [], 71, [(plan, T)], [0])
    return tmp_path, plan, T


def test_seilasen_leses_fra_datapakken(tur):
    verden, plan, T = tur
    p = seilas(verden, "prove_liv", 0)
    ventet = np.array([ruter.stilling(plan, t)[:2] for t in range(T)])
    assert len(p) == T
    assert np.hypot(*(p[:, :2] - ventet).T).max() < 0.2, "kommandoene er avrundet, men skal følge planen"


def test_skroget_har_baatens_maal():
    p = skrog(np.array([[100.0, 50.0, 0.0], [100.0, 50.0, 90.0]]), 20, 6)
    assert np.ptp(p[0], axis=0) == pytest.approx([6, 20]), "retning 0 er langs z"
    assert np.ptp(p[1], axis=0) == pytest.approx([20, 6]), "retning 90 er langs x"
    assert modeller.storrelse("ferge") == pytest.approx((40, 10.12))


def test_smalt_skjaer_midt_i_ruta_blir_funnet(tur):
    verden, *_ = tur
    p = seilas(verden, "prove_liv", 0)
    g, w = np.full((600, 600), 30, np.int16), np.full((600, 600), HAV, np.int16)
    til_land = lambda x, z: np.full(len(x), 80.0)
    svar = lambda: _seilas(p, "hurtigbat", w == HAV, g, w, til_land, 4.0)
    assert svar()[2] is False and "minst 14 blokker vann og 80 m til land" in svar()[1]
    x, z = (int(v) // 2 for v in p[len(p) // 5, :2])
    w[z, x] = -32768  # to ganger to blokker
    _, tekst, over_land = svar()
    assert over_land and tekst.startswith("over land i ")


def test_et_reisemaal_som_ikke_er_maalt_har_ikke_fri_plass():
    """Mangler regionfilen, vet ingen hva som er der. Rapporten sa før at alle hadde fri plass."""
    fri = Punkt(fri=True, fast=True, i_vann=False, fall=4, over_vann=False)
    data = {"steder": [["Pollen", 1, 2, 3], ["Loppa", 600, 2, 3]], "liv": []}
    f = SimpleNamespace(dyrene=[], data=data, punkter={"dyr": [], "steder": [fri, None], "liv": []})
    (rad,) = _dyr(f)
    assert rad.feil == ["Loppa kunne ikke måles"]
    assert rad.resultat.startswith("alle som er målt, har fri plass. Ikke målt, for regionfilen finnes ikke: Loppa.")
    f.punkter["steder"] = [fri, fri]
    assert _dyr(f)[0].feil == [] and _dyr(f)[0].resultat.startswith("alle har fri plass.")


def test_en_rute_som_ble_utelatt_i_bygget_blir_funnet():
    assert _rutene(["A", "B"], ["B", "A"]) == []
    (rad,) = _rutene(["A", "B"], ["B"])
    assert rad.feil == ["A mangler"]


def test_avvikene_faar_hoyde_og_omraadene_blir_til_blokker(tmp_path):
    G = Grid(0, 400, 200, 200, 4.0, "+proj=tmerc +lat_0=70 +lon_0=23 +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs")
    ring = [[23.0, 70.0], [23.01, 70.0], [23.01, 70.001], [23.0, 70.0]]
    (tmp_path / "k.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [{
        "type": "Feature", "properties": {"dato": "2026-12-25", "merknad": "Husene"},
        "geometry": {"type": "Polygon", "coordinates": [ring]}}]}))  # fmt: skip
    o = SimpleNamespace(data={"kontrollert": [str(tmp_path / "k.geojson")]})
    bakke = {"ground": np.full((100, 100), 30, np.int16), "water": np.full((100, 100), HAV, np.int16)}
    bakke["ground"][25, 10] = 90
    alle = [avvik.Avvik("vei", 20.4, 50.9, "3 m uten vei"), avvik.Avvik("kai", 150, 150, "80 m til land")]
    avvik.skriv(tmp_path / "ut/a.json", alle, o, G, bakke, HAV, "25.12.2026")
    d = json.loads((tmp_path / "ut/a.json").read_text("utf8"))
    assert d["avvik"] == [["vei", 20, 97, 50, "3 m uten vei"], ["kai", 150, HAV + 7, 150, "80 m til land"]]
    assert list(d["slag"]) == ["vei", "kai"], "bare slagene som finnes"
    (omr,) = d["omrader"]
    assert omr["merknad"] == "Husene" and omr["flate"][0] == [0, 100] and omr["flate"][2] == [95, 72]
    assert "| Brudd på bilvei | Vegnett | 1 |" in avvik.tabell(alle) and avvik.tabell([]) == "Ingen avvik.\n"
