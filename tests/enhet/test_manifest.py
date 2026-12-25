# SPDX-License-Identifier: Apache-2.0
"""verden.json viser nøyaktig hva en verden er bygget av, og ingenting om maskinen den ble bygget på."""

import json
from datetime import timedelta
from pathlib import Path

import pytest

from minecraft_worlds import bygger, bygging, henting
from minecraft_worlds.kart.gps import Verden
from minecraft_worlds.kilder import oyeblikksbilde
from minecraft_worlds.konfigurasjon import les_oppsett
from minecraft_worlds.manifest import grunnlag, kildene, manifest, nye_kartdata
from minecraft_worlds.motor.rutenett import Grid
from oppdiktet import STED
from provested import DAG

ROT = Path(__file__).resolve().parents[2]


def test_manifestet_har_parameterne_verdenen_ble_bygget_med(prosjekt, fylt):
    """Akseptansekravet i AP-01."""
    b = fylt[2]
    a, o = prosjekt.oppsett("--ut", str(prosjekt.rot / "ut"), "--spawn", "70.261,22.6315")
    verden, _ = bygger.bygg(a, o, oyeblikksbilde.Frossen(prosjekt.cache, b))
    q = json.loads((verden / "verden.json").read_text("utf8"))["bygget_av"]
    assert q["valg"] == {"spawn": "70.261,22.6315"}
    k = q["konfigurasjon"]
    assert k["utsnitt"] == o["utsnitt"] and k["utsnitt"]["radius_m"] == 200
    assert k["bygging"] == {"meter_per_blokk": 1, "fro": o["bygging.fro"]} and k["minecraft"] == o["minecraft"]
    assert k["lag"] == o["lag"] and k["kilder"]["nhm_dtm"]["tjener"] == o["kilder"]["nhm_dtm"]["tjener"]
    assert "n50" not in k["kilder"], "bare kildene som er i bruk"
    assert q["kartdata"]["id"] == b.id and q["kartdata"]["kilder"] == kildene(b)
    assert (
        q["kartdata"]["kilder"]["grunnkart"]["endret"] == "2026-11-14" and q["kartdata"]["hentet"][:10] == "2026-12-24"
    )
    assert list(q["filer"]) == ["verdener/sted/grunnkart.yaml"]


@pytest.mark.parametrize("navn", ["rognsund", "stjernoya"])
def test_manifestet_roper_ingenting_om_maskinen(navn):
    tekst = json.dumps(grunnlag(les_oppsett(ROT / "configuration.yaml", navn), {}), ensure_ascii=False)
    assert str(ROT) not in tekst and str(Path.home()) not in tekst and "brukeragent" not in tekst
    assert f"verdener/{navn}/rettelser.geojson" in tekst and "landprofiler/norge/n50.yaml" in tekst


def test_en_egen_fil_vises_bare_med_navnet(tmp_path):
    fil = tmp_path / "hemmelig_mappe" / "foto.tif"
    fil.parent.mkdir()
    fil.write_bytes(b"II")
    a = bygging.argumenter().parse_args(["stjernoya", "--ortofoto", str(fil)])
    q = grunnlag(bygging.les_stedet(a), {})
    assert q["konfigurasjon"]["kilder"]["eget_flyfoto"]["filer"] == ["foto.tif"] and "foto.tif" in q["filer"]
    assert "hemmelig_mappe" not in json.dumps(q)


# ---------------------------------------------------------------- versjonen
def versjon(*argumenter, valg=None, bilde=None):
    a = bygging.argumenter().parse_args(["stjernoya", "--konfigurasjon", str(ROT / "configuration.yaml"), *argumenter])
    return grunnlag(bygging.les_stedet(a), valg or {}, bilde)["versjon"]


def test_ulikt_utsnitt_gir_ulik_versjon():
    """Akseptansekravet i AP-01."""
    a, b = {"utsnitt": "70.3415,22.8356,1000"}, {"utsnitt": "70.3415,22.8356,1001"}
    assert versjon(valg=a) == versjon(valg=a)
    assert len({versjon(), versjon(valg=a), versjon(valg=b), versjon("--skala", "2"), versjon("--margin", "5")}) == 5


def test_det_som_ikke_endrer_verdenen_endrer_ikke_versjonen(tmp_path):
    assert versjon() == versjon("--prosesser", "3", "--overskriv", "--ut", str(tmp_path), "--cache", str(tmp_path))


def test_andre_kartdata_eller_rettelser_gir_en_annen_versjon(prosjekt, fylt):
    prosjekt.tjener.oppdater("0102", DAG + timedelta(days=20))
    _, nytt, _ = prosjekt.hent(dag=31)
    _, o = prosjekt.oppsett()
    foer = grunnlag(o, {}, fylt[2])["versjon"]
    assert grunnlag(o, {}, nytt)["versjon"] != foer
    (prosjekt.rot / "verdener/sted/grunnkart.yaml").write_text("skjema: 1\nfiler: []\n", encoding="utf8")
    assert grunnlag(o, {}, fylt[2])["versjon"] != foer


# ---------------------------------------------------------------- ville en ny henting gitt en annen verden?
def test_manifestet_viser_hvilke_kilder_som_er_endret(prosjekt, fylt, tmp_path):
    """Akseptansekravet i AP-01. Bare verden.json og det nye øyeblikksbildet trengs."""
    _, o = prosjekt.oppsett()
    g = Grid(0, 0, 512, 512, 4.0, STED.proj)
    manifest(tmp_path, STED, g, (0, 0, 0), o, {}, bygget_av=grunnlag(o, {}, fylt[2]))
    assert nye_kartdata(tmp_path, fylt[2]) == []
    _, samme, _ = prosjekt.hent(dag=31)
    assert nye_kartdata(tmp_path, samme) == [], "kontrollert, men uendret"
    prosjekt.tjener.oppdater("0102", DAG + timedelta(days=40))
    _, nytt, _ = prosjekt.hent(dag=62)
    assert nye_kartdata(tmp_path, nytt) == ["grunnkart"]


def test_hent_sier_fra_naar_verdenen_er_bygget_av_eldre_data(prosjekt, capsys):
    a, o = prosjekt.oppsett("--ut", str(prosjekt.rot / "ut"))
    a.oppdater, a.bare_mangler, a.sjekk_filer = [], False, False
    henting.kjor(a, o)
    assert "er bygget av" not in capsys.readouterr().out, "ingen verden er bygget ennå"
    bygging.kjor(a, o)
    henting.kjor(a, o)
    assert "sted_1-1 er bygget av de samme kartdataene." in capsys.readouterr().out
    prosjekt.tjener.oppdater("0102", DAG)
    a.oppdater = ["grunnkart"]
    henting.kjor(a, o)
    assert "sted_1-1 er bygget av andre kartdata fra grunnkart." in capsys.readouterr().out


# ---------------------------------------------------------------- eldre verdener
def test_gps_leser_baade_gammelt_og_nytt_format(tmp_path, oppsett):
    g = Grid(-1024, 1024, 512, 512, 4.0, STED.proj)
    for navn, av in (("gammel", None), ("ny", {"skjema": 1})):
        (tmp_path / navn).mkdir()
        manifest(tmp_path / navn, STED, g, (0, 0, 0), oppsett, {}, bygget_av=av)
    gammel, ny = Verden(tmp_path / "gammel"), Verden(tmp_path / "ny")
    assert "bygget_av" not in gammel.d and "bygget_av" in ny.d
    assert gammel.til_blokk(70.3, 22.66) == ny.til_blokk(70.3, 22.66) == (256, 256)


def test_en_verden_uten_opplysningene_sammenlignes_ikke(tmp_path, fylt):
    (tmp_path / "verden.json").write_text('{"navn": "Gammel"}', encoding="utf8")
    assert nye_kartdata(tmp_path, fylt[2]) is None and nye_kartdata(tmp_path / "finnes_ikke", fylt[2]) is None
