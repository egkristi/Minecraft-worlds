# SPDX-License-Identifier: Apache-2.0
"""Kontrollen av båtene i rute leser den ferdige datapakken, og må finne det en båt gjør mellom punktene i planen."""

import json
import re
from types import SimpleNamespace

import numpy as np
import pytest
from shapely.geometry import LineString

from minecraft_worlds.kvalitet import avvik, ferdig
from minecraft_worlds.kvalitet.maaling import Punkt
from minecraft_worlds.kvalitet.rapport import _bunnen, _dyr, _kartlagte_bekker, _rutene, _seilas
from minecraft_worlds.liv import datapakke, modeller, rutebat, ruter
from minecraft_worlds.liv.seilas import seilas, skrog
from minecraft_worlds.motor.rutenett import Grid

HAV = 44


@pytest.fixture
def tur(tmp_path):
    """En båt som går fram og tilbake i åpent hav, og planen den følger."""
    g, w = np.full((600, 600), 30, np.int16), np.full((600, 600), HAV, np.int16)
    s = ruter.Sjokart(g, w, HAV)
    plan, T, avganger = ruter.tidsplan([s.seil([(200, 300), (700, 340)]), s.seil([(700, 340), (900, 900)])], 1.9, s)
    stopp = [("Vest", 200, 300), ("Midt", 700, 340), ("Øst", 900, 900)]
    rute = rutebat.Rutebat("Prøvebåten", "hurtigbat", 2, plan, T, stopp, avganger, [(200, 310), None, (900, 890)])
    datapakke.datapack(tmp_path, "prove_liv", "Prøve", [], 71, [rute], HAV + 0.8)
    return tmp_path, plan, T


def test_seilasen_leses_fra_datapakken(tur):
    verden, plan, T = tur
    p = seilas(verden, "prove_liv", 0)
    ventet = np.array([ruter.stilling(plan, t)[:2] for t in range(T)])
    assert len(p) == T
    assert np.hypot(*(p[:, :2] - ventet).T).max() < 0.2, "kommandoene er avrundet, men skal følge planen"


def test_avgangene_er_der_baaten_ligger_ved_stoppet(tur):
    verden, _, T = tur
    p = seilas(verden, "prove_liv", 0)
    mappe = verden / "datapacks/prove_liv/data/prove_liv/function"
    stopp = (mappe / "rute/stopp_1.mcfunction").read_text("utf8")  # det midterste, med avgang i begge retninger
    steg = [int(v) for v in re.findall(r"set #v rs_t (\d+)$", stopp, re.M)]
    assert len(steg) == 4 and len(set(steg)) == 2, "to avganger, og to båter som kan være den neste"
    for t in steg:
        assert np.hypot(*(p[t, :2] - p[t - 1, :2])) < 0.5 < np.hypot(*(p[t + 60, :2] - p[t, :2])), (
            "den ligger stille til da"
        )
    assert "#klokke rs_t 1" in (mappe / "steg.mcfunction").read_text("utf8"), "klokka går sammen med båtene"
    assert "Båtklokka er" in (mappe / "avganger.mcfunction").read_text("utf8")
    assert "Prøvebåten mot Øst" in stopp and "Prøvebåten mot Vest" in stopp
    start = (mappe / "start.mcfunction").read_text("utf8")
    assert f"#b0_1 rs_t {T // 2}" in start and "unless score #b0_1" in start, (
        "klokka begynner ikke på nytt når verdenen åpnes"
    )


def test_skroget_har_baatens_maal():
    p = skrog(np.array([[100.0, 50.0, 0.0], [100.0, 50.0, 90.0]]), 20, 6)
    assert np.ptp(p[0], axis=0) == pytest.approx([6, 20]), "retning 0 er langs z"
    assert np.ptp(p[1], axis=0) == pytest.approx([20, 6]), "retning 90 er langs x"
    assert modeller.storrelse("ferge") == pytest.approx((20, 5.06)), "80 x 20 meter i 1:4"
    assert modeller.storrelse("hurtigbat") == pytest.approx((9.06, 4.1), abs=0.01), "36 x 16 meter"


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


def test_aapent_hav_er_maalt_men_en_fil_som_er_borte_er_ikke(tmp_path):
    """Langt til havs skrives ingen region, for spillet lager havet selv. Åtte oppdrettsanlegg og hvaler står der."""
    (tmp_path / "region").mkdir()
    f = SimpleNamespace(
        verden=tmp_path, G=Grid(0, 0, 1536, 512, 4, "p"), hav=HAV, o=SimpleNamespace(prosesser=1), dyrene=[], deler=[],
        punkter={}, veipunkter=[SimpleNamespace(xz=np.zeros((0, 2), int))], manifest={"regioner": {"r.0.0.mca": "abc"}},
        data={"steder": [["Pollen", 10, 60, 10], ["Til havs", 700, 54, 10], ["I havet", 1200, 40, 10], ["Utenfor", 1600, 60, 10]], "liv": []},
    )  # fmt: skip
    ferdig._skann(f)
    pollen, til_havs, i_havet, utenfor = f.punkter["steder"]
    assert pollen is None and utenfor is None, "filen skulle vært der, og det siste er utenfor kartet"
    assert til_havs == Punkt(fri=True, fast=False, i_vann=False, fall=9, over_vann=True)
    assert i_havet.i_vann and not i_havet.fri
    f.manifest = {}
    ferdig._skann(f)
    assert f.punkter["steder"] == [None] * 4, "en eldre verden sier ikke hvilke regioner den har"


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


def test_en_bekk_over_kanten_av_kartet_er_med_saa_langt_verdenen_rekker():
    bekk, vei = {"waterway": "kartlagt"}, {"highway": "track"}
    linjer = [([(-90, -10), (30, -30), (90, -90)], bekk), ([(-90, 10), (-30, 30)], bekk), ([(10, -10), (90, -10)], vei)]
    kart = SimpleNamespace(line=[(LineString(p), t) for p, t in linjer])
    svar = _kartlagte_bekker(kart, Grid(0, 0, 100, 100, 4, ""))
    assert [p.tolist() for p in svar] == [[[7.5, 7.5], [22.5, 22.5]]]


def test_hoyden_ved_enden_av_en_bekk_er_fra_det_bekken_har_gravd_ut():
    bakke = np.full((40, 40), 80, np.int16)
    bakke[20, 5:18] = 70
    assert _bunnen(bakke, 20, 20) == 70 and _bunnen(bakke, 30, 20) == 80 and _bunnen(bakke, 0, 20) == 80
