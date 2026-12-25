# SPDX-License-Identifier: Apache-2.0
"""Kartet på nett: delte lenker, og at det folk tegner, kan bygges. Kjører docs/kartlogikk.js i Node."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from minecraft_worlds.kart import nettkart
from minecraft_worlds.konfigurasjon.skjema import validator
from minecraft_worlds.motor.rutenett import Grid

DOCS = Path(__file__).resolve().parents[2] / "docs"
KART = sorted((DOCS / "kart").glob("*.json"))
NODE = shutil.which("node")
GPS = "const gps = (x, z) => [70.3 - z / 1e5, 22.8 + x / 1e5];"


@pytest.fixture(autouse=True)
def node():
    if not NODE:
        assert not os.environ.get("CI"), "Node mangler på GitHub, og da ville disse testene blitt hoppet over"
        pytest.skip("trenger Node")


def js(kode: str):
    """Verdien av funksjonskroppen kode, der K er kartlogikk.js."""
    program = f"const K = require({json.dumps(str(DOCS / 'kartlogikk.js'))}); {GPS}"
    program += f"process.stdout.write(JSON.stringify((() => {{ {kode} }})()))"
    return json.loads(subprocess.run([NODE, "-"], input=program, capture_output=True, text=True, check=True).stdout)


def feilene(samling) -> list[str]:
    return [e.message for e in validator("rettelser").iter_errors(samling)]


# ---------------------------------------------------------------- lenker
@pytest.mark.parametrize("fil", KART, ids=lambda f: f.stem)
def test_delte_lenker_kommer_tilbake_til_samme_sted(fil):
    """Alle stedene og dyrene i kartet, med lenken kartet lager i dag og den gamle med bare koordinater."""
    feil = js(f"""
        const d = JSON.parse(require("fs").readFileSync({json.dumps(str(fil))}));
        const like = (a, b) => JSON.stringify(a) == JSON.stringify(b);
        const alle = [...d.steder.map(K.fraSted), ...d.liv.map(K.fraLiv)];
        return alle.filter(p => !like(K.finnPunkt(d, K.nokkel(p)), p)).map(p => p.navn)
            .concat(alle.filter(p => K.finnPunkt(d, p.x + "," + p.z).y != p.y).map(p => "koordinater: " + p.navn));
    """)
    assert feil == []


@pytest.mark.parametrize("fil", KART, ids=lambda f: f.stem)
def test_alle_steder_har_stedsnummer(fil):
    numre = [q[7] if len(q) > 7 else 0 for q in json.loads(fil.read_text("utf8"))["steder"]]
    assert all(numre) and len(set(numre)) == len(numre)


def test_lenker_til_noe_som_ikke_finnes():
    d = "const d = {bredde: 100, hoyde: 100, steder: [['A', 'Á', 'Grend', 5, 70, 6, 1, 42]], liv: []};"
    assert js(d + "return K.finnPunkt(d, '7,8')") == {"navn": "Valgt punkt", "x": 7, "y": 318, "z": 8}
    assert js(d + "return ['43', '100,5', '5,-6', 'tull', ''].map(t => K.finnPunkt(d, t))") == [None] * 5
    assert js(d + "return K.finnPunkt(d, '42')")["navn"] == "A / Á"
    assert js(d + "return ['7,8,Knølhval', 'anlegg-1'].map(t => K.finnPunkt(d, t))") == [None, None]


def test_baater_ved_samme_kai_har_hver_sin_lenke():
    d = "const d = {bredde: 99, hoyde: 99, steder: [], liv: [['Båt/A', 5, 6, 1, 50, 6], ['Båt B', 5, 6, 1, 51, 6]]};"
    assert js(d + "return d.liv.map(q => K.finnPunkt(d, K.nokkel(K.fraLiv(q))).navn)") == ["Båt/A", "Båt B"]
    assert js(d + "return K.finnPunkt(d, '5,6').til") == [1, 50, 6], "gamle lenker har bare koordinatene"
    assert js(d + "return K.finnPunkt(d, '5,6,%E0%A4%A').navn") == "Båt/A", "en ødelagt lenke skal ikke stoppe kartet"


LIV = """const d = {bredde: 900, hoyde: 900, steder: [['Pollen', '', 'Grend', 500, 70, 500, 2, 7]], ruter: [
    {navn: 'Rutebåt', linje: [[1, 1], [9, 9]], stopp: [['Alta', 1, 1], ['Loppa', 9, 9]]}], liv: [
    ['Sel', 5, 6, 1, 50, 6, 'sel-1'], ['Sel', 50, 60, 46, 50, 60, 'sel-2'], ['Rutebåt', 1, 1, 0, 50, 1, 'rute-rutebat'],
    ['Oppdrettsanlegg Vika', 490, 480, 476, 60, 480, 'anlegg-10275']]};
    const alt = Object.fromEntries(Object.keys(K.GRUPPER).map(g => [g, 1]));"""


def test_gamle_lenker_foelger_det_som_har_flyttet_seg():
    svar = js(LIV + "return ['1,2,Oppdrettsanlegg%20Vika', '1,2,Sel', 'anlegg-10275'].map(t => K.finnPunkt(d, t))")
    assert svar[0] == {**svar[2], "flyttet": True}, "anlegget er det samme, men ligger et annet sted nå"
    assert svar[1] is None, "det er to seler, og ingen vet hvilken lenken gjaldt"
    assert svar[2]["til"] == [476, 60, 480] and js(LIV + "return K.nokkel(K.fraLiv(d.liv[3]))") == "anlegg-10275"


def test_soeket_finner_alt_som_er_synlig():
    sok = lambda tekst, uten="": [
        (q["navn"], q["under"]) for q in js(f"{LIV} delete alt['{uten}']; return K.sok(d, '{tekst}', alt)")
    ]
    anlegget = [("Oppdrettsanlegg Vika", "Lokalitet 10275, Ved Pollen")]
    assert sok("vika") == sok("10275") == anlegget and sok("vika", "oppdrett") == []
    assert sok("rutebåt") == sok("loppa") == [("Rutebåt", "Båtrute: Alta, Loppa")], "ruta og båten er ett treff"
    assert sok("rutebåt", "rute") == [("Rutebåt", "Ved Pollen")], "båten vises når rutene er skjult"
    assert len(sok("SEL")) == 2 and sok("sel", "liv") == []
    assert sok("") == [("Pollen", "Grend"), ("Rutebåt", "Båtrute: Alta, Loppa")]


def test_avvikene_vises_bare_naar_laget_er_paa():
    avvik = "d.avvik = {maalt: '25.12.2026', slag: {bekk: ['Bekk som stopper', 'blokkene']}, avvik: [['bekk', 40, 70, 50, '96 m bekk']]};"
    sok = lambda tekst, paa: js(f"{LIV} {avvik} alt.avvik = {paa}; return K.sok(d, '{tekst}', alt)")
    (treff,) = sok("bekk", 1)
    assert treff["navn"] == "Bekk som stopper" and treff["under"] == "96 m bekk"
    assert treff["punkt"]["under"] == "96 m bekk. Målt mot blokkene, 25.12.2026."
    assert sok("bekk", 0) == [] and sok("", 1)[0]["navn"] == "Bekk som stopper"


def test_alle_navnetypene_hoerer_til_en_gruppe():
    typene = [k for k in nettkart.VIS if k]
    assert js(f"return {json.dumps(typene)}.filter(k => !K.gruppe(k))") == []


# ---------------------------------------------------------------- hvilke steder som er med
def test_bare_steder_ved_land_som_er_bygget_er_med():
    """To øyer i virkeligheten, og bare den vestre i verdenen. Fjorden og kirken på den andre skal ikke være med."""
    G, cg = Grid(0, 4000, 1000, 1000, 4.0, "p"), Grid(-1000, 5000, 120, 120, 50.0, "p")
    hoyder = np.zeros(cg.shape, np.float32)
    oy = lambda x, z: np.s_[z : z + 10, x : x + 10]
    hoyder[oy(30, 40)] = hoyder[oy(80, 40)] = 20
    bakke = {"ground": np.full((500, 500), 40, np.int16), "water": np.full((500, 500), 62, np.int16)}
    bakke["ground"][125:187, 62:125] = 67  # 500 x 500 meter der den vestre øya er
    bakke["water"][125:187, 62:125] = -32768
    her = nettkart.Steder(G, cg, hoyder, bakke)
    assert her.med(750, 2750) and her.med(1400, 2750), "på øya, og i sjøen utenfor"
    assert not her.med(3250, 2750) and not her.med(2800, 2750) and not her.med(9000, 2750)
    assert nettkart.utsikt(bakke, 180, 310, 62) == 74 and nettkart.utsikt(bakke, 800, 310, 62) == 69


# ---------------------------------------------------------------- forslag
@pytest.mark.parametrize("slag", ["skilt", "hus", "fjern_hus", "kai", "veg"])
@pytest.mark.parametrize("sted", ["Pollen", "Valgt punkt"])
def test_rettelser_fra_kartet_er_gyldige(slag, sted):
    samling = js(
        f"const f = K.lagForslag('{slag}', ' Gamlekaia ', '{sted}', [[10, 20], [30, 40]], gps);"
        "return JSON.parse(K.geojson([f]))"
    )
    assert len(samling["features"]) == 1 and feilene(samling) == []
    egenskaper = samling["features"][0]["properties"]
    assert egenskaper["navn"] == "Gamlekaia" and egenskaper.get("sted") == (None if sted == "Valgt punkt" else sted)


def test_en_linje_faar_alle_punktene_med_lengdegrad_foerst():
    f = js("return K.lagForslag('kai', '', 'Pollen', [[0, 0], [0, 0], [100, 0], [100, 100]], gps)")
    assert f["rettelse"]["geometry"]["coordinates"] == [[22.8, 70.3], [22.801, 70.3], [22.801, 70.299]]


@pytest.mark.parametrize(
    ("slag", "tekst", "punkter", "ventet"),
    [
        ("kai", "", [[1, 1]], "Tegn minst to punkter."),
        ("veg", "", [[1, 1], [1, 1]], "Tegn minst to punkter."),
        ("skilt", "  ", [[1, 1]], "Skriv navnet som skal stå på skiltet."),
        ("annet", "", [[1, 1]], "Skriv hva som er galt."),
    ],
)
def test_ufullstendige_forslag_sier_hva_som_mangler(slag, tekst, punkter, ventet):
    kall = f"K.lagForslag('{slag}', '{tekst}', 'Pollen', {punkter}, gps)"
    assert js(f"try {{ {kall}; return '' }} catch (e) {{ return e.message }}") == ventet


def test_observasjoner_holdes_utenfor_geojson():
    svar = js("""
        const f = [K.lagForslag("annet", "Bekken renner feil vei", "Pollen", [[1, 1]], gps),
                   K.lagForslag("hus", "", "Pollen", [[1, 1]], gps)];
        return {samling: JSON.parse(K.geojson(f)), tekst: decodeURIComponent(K.sak(f, "Stjernøya").adresse)};
    """)
    assert [q["properties"]["type"] for q in svar["samling"]["features"]] == ["hus"]
    assert feilene(svar["samling"]) == []
    assert "- Bekken renner feil vei (Pollen, 70.29999, 22.80001)" in svar["tekst"]
    assert "Forslag til Stjernøya" in svar["tekst"] and '"fjern_hus"' not in svar["tekst"]


def test_lange_tegninger_legges_ved_i_stedet_for_i_adressen():
    kort, lang = js("""
        const vei = n => K.lagForslag("veg", "", "Pollen", [...Array(n)].map((_, i) => [i, i % 7]), gps);
        return [K.sak([vei(5)], "Rognsund"), K.sak([vei(400)], "Rognsund")];
    """)
    assert kort["vedlegg"] is False and "LineString" in kort["adresse"]
    assert lang["vedlegg"] is True and len(lang["adresse"]) < 7000 and "LineString" not in lang["adresse"]
