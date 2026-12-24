# SPDX-License-Identifier: Apache-2.0
"""Hele hentingen mot en lokal prøvetjener: hva kildene blir spurt om, og når."""

import re
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

import karttjener
from minecraft_worlds import bygging, henting, kommando
from minecraft_worlds.kilder import oyeblikksbilde
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.kilder.protokoller.wcs import mest_land
from minecraft_worlds.konfigurasjon import Konfigurasjonsfeil
from minecraft_worlds.rydd import rydd
from minecraft_worlds.valg import nett

ROT = Path(__file__).resolve().parents[2]
DAG = datetime(2026, 12, 24, 12, tzinfo=UTC)
VERDEN = f"""skjema: 1
navn: Sted
kommuner: ["0101", "0102"]
utsnitt: {{type: radius, punkt: {{lat: 70.260976, lon: 22.631469}}, radius_m: 200}}
bygging: {{meter_per_blokk: 1}}
kilder:
  grunnkart:
    beskrivelse: Et oppdiktet datasett
    protokoll: geonorge_nedlasting
    tjener: https://a.invalid/api
    datasett: {karttjener.DATASETT}
    projeksjon: "EPSG:25833"
    oversettelse: grunnkart.yaml
    hovedfeed: https://a.invalid/feed.xml
    kontroller_etter_dager: 30
    lisens: NLOD-2.0
    kreditering: © Oppdiktet kartverk
lag: {{arealdekke: [grunnkart], veier: [], stier: [], kaier: [], batruter: [], bygninger: []}}
"""
REGLER = "skjema: 1\nfiler:\n  - regler:\n      - {type: Myr, lag: arealdekke, flate: wetland}\n"
FORST = {
    "api": 1, "area": 1, "order": 2, "fil 0101": 1, "fil 0102": 1,
    "høyderute": 3, "dybder": 1, "stedsnavn": 1,
}  # fmt: skip


@pytest.fixture(scope="module")
def fylt(tmp_path_factory):
    """Et prosjekt der alt er hentet én gang."""
    import uten_nett

    aapne = uten_nett.sperr()
    rot = tmp_path_factory.mktemp("fylt")
    (rot / "configuration.yaml").write_text((ROT / "configuration.yaml").read_text("utf8"), encoding="utf8")
    m = rot / "verdener/sted"
    m.mkdir(parents=True)
    (m / "verden.yaml").write_text(VERDEN, encoding="utf8")
    (m / "grunnkart.yaml").write_text(REGLER, encoding="utf8")
    with karttjener.kjor(DAG - timedelta(days=40)) as t:
        c, b, _ = Prosjekt(rot, t).hent()
        telling = t.telling()
    aapne()
    return rot, telling, b, c


class Prosjekt:
    def __init__(self, rot: Path, tjener):
        self.rot, self.tjener, self.cache = rot, tjener, rot / "cache"

    def oppsett(self, *argumenter):
        ap = bygging.argumenter()
        a = ap.parse_args(["sted", "--konfigurasjon", str(self.rot / "configuration.yaml"), *argumenter])
        o = bygging.les_stedet(a)
        t, k = self.tjener.adresse, o.data["kilder"]
        for navn, sti in {
            "nhm_dtm": "wcs-hoyde-dtm-geonorge", "nhm_dom": "wcs-hoyde-dom-geonorge", "emodnet": "wcs-dybder",
            "satellitt": "eox/{layer}/{z}/{y}/{x}.jpg", "stedsnavn": "stedsnavn", "grunnkart": "api",
        }.items():  # fmt: skip
            k[navn]["tjener"] = f"{t}/{sti}"
        k["grunnkart"]["hovedfeed"] = f"{t}/feed.xml"
        return a, o

    def hent(self, *argumenter, dag=0, **valg):
        """(cachen, øyeblikksbildet, feilene) etter en henting dag dager etter den første."""
        a, o = self.oppsett(*argumenter)
        n = nett(o)
        n.forsok = 1
        c = Cache(self.cache, n, klokke=lambda: DAG + timedelta(days=dag), **valg)
        feil = bygging.byggeren(o).hent(a, o, c)
        b = oyeblikksbilde.ta(c, "sted", "utsnitt", [])
        oyeblikksbilde.lagre(self.cache, b)
        return c, b, feil


@pytest.fixture
def prosjekt(fylt, tmp_path, monkeypatch):
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    shutil.copytree(fylt[0], tmp_path / "p")
    with karttjener.kjor(DAG - timedelta(days=40)) as t:
        yield Prosjekt(tmp_path / "p", t)


# ---------------------------------------------------------------- akseptansekravene i AP-41
def test_forste_gang_hentes_alt_en_gang(fylt):
    _, telling, b, c = fylt
    assert not b.feilet and {k: telling[k] for k in FORST} == FORST and set(telling) == {*FORST, "eox"}
    assert {k: len(v) for k, v in c.hva.items()} == {"hentet": len(b.deler)}


def test_to_ganger_paa_rad_gir_ingen_sporringer(prosjekt, fylt):
    c, b, feil = prosjekt.hent(dag=1)
    assert prosjekt.tjener.telling() == {} and c.http.sporringer == 0 and not feil
    assert b.id == fylt[2].id


def test_uendret_etter_fristen_laster_ingen_datafil(prosjekt, fylt):
    """Datasettet er ikke oppdatert, og da holder det med feeden."""
    c, b, _ = prosjekt.hent(dag=31)
    assert prosjekt.tjener.telling() == {"feed.xml": 1} and len(c.hva["uendret"]) == 2
    prosjekt.hent(dag=70)
    assert prosjekt.tjener.telling() == {"304": 1}, "den samme feeden koster ingenting å spørre om igjen"
    assert b.id == fylt[2].id


def test_bare_kommunen_som_er_endret_hentes(prosjekt, fylt):
    prosjekt.tjener.oppdater("0102", DAG + timedelta(days=20))
    c, b, _ = prosjekt.hent(dag=31)
    assert prosjekt.tjener.telling() == {
        "feed.xml": 1, "api": 1, "area": 1, "order": 3, "én byte": 2, "fil 0102": 1,
    }  # fmt: skip
    assert c.hva["endret"] == ["grunnkart/grunnkart_0102"] and c.hva["uendret"] == ["grunnkart/grunnkart_0101"]
    assert {n for n in b.deler if _sha(b, n) != _sha(fylt[2], n)} == {("grunnkart", "grunnkart_0102")}


def _sha(b, n):
    return [f.sha256 for f in b.deler[n].filer.values()]


def test_en_odelagt_fil_oppdages_og_hentes(prosjekt, fylt):
    d = fylt[2].deler["grunnkart", "grunnkart_0101"]
    ((navn, f),) = d.filer.items()
    fil = prosjekt.cache / f"filer/{f.sha256[:2]}/{f.sha256}.gml"
    fil.write_bytes(fil.read_bytes()[:-20])
    c, b, _ = prosjekt.hent(dag=1)
    assert prosjekt.tjener.telling()["fil 0101"] == 1 and c.hva["hentet"] == ["grunnkart/grunnkart_0101"]
    assert b.id == fylt[2].id


# ---------------------------------------------------------------- høydene, som ikke har dato
def test_hoydene_kontrolleres_med_et_lite_vindu(prosjekt, fylt):
    _, b, _ = prosjekt.hent(dag=1, oppdater=["nhm_dtm", "nhm_dom"])
    assert prosjekt.tjener.telling() == {"vindu": 3} and b.id == fylt[2].id
    prosjekt.tjener.hoyde_m = 0.02  # en ny laserskanning
    c, _, _ = prosjekt.hent(dag=2, oppdater=["nhm_dtm"])
    assert prosjekt.tjener.telling() == {"vindu": 2, "høyderute": 2}
    assert len(c.hva["endret"]) == 2


def test_vinduet_ligger_paa_land():
    a = np.zeros((2016, 2016), np.float32)
    assert mest_land(a, 128) == (7 * 128, 7 * 128), "bare sjø: midt i ruten"
    a[300:500, 1500:1900] = 5
    rad, kol = mest_land(a, 128)
    assert (a[rad : rad + 128, kol : kol + 128] > 0).mean() > 0.9
    a[:] = 5
    assert mest_land(a, 128) == (7 * 128, 7 * 128)
    assert mest_land(a[:100, :90], 128) == (0, 0), "en liten rute er sitt eget vindu"


# ---------------------------------------------------------------- når noe er nede
def test_en_feed_som_er_nede_gir_bare_flere_sporringer(prosjekt, fylt):
    prosjekt.tjener.nede = {"feed"}
    _, b, _ = prosjekt.hent(dag=31)
    t = prosjekt.tjener.telling()
    assert t["én byte"] == 2 and not any(k.startswith("fil") for k in t) and b.id == fylt[2].id


def test_alt_nede_beholder_det_som_er_hentet(prosjekt, fylt):
    prosjekt.tjener.nede = {"/"}
    c, b, feil = prosjekt.hent(dag=400)
    assert not feil and not b.feilet and b.id == fylt[2].id and "endret" not in c.hva


def test_uten_dybder_kan_det_bygges_men_ikke_uten_hoyder(prosjekt):
    shutil.rmtree(prosjekt.cache)
    prosjekt.tjener.nede = {"wcs-dybder"}
    _, b, feil = prosjekt.hent()
    assert not feil and [k for k, _ in b.feilet] == ["emodnet"]
    shutil.rmtree(prosjekt.cache)
    prosjekt.tjener.nede = {"hoyde-dom"}
    _, b, feil = prosjekt.hent()
    assert len(feil) == 1 and [k for k, _ in b.feilet] == ["nhm_dom"]


# ---------------------------------------------------------------- planen
def test_planen_laster_ikke_ned_noe(prosjekt):
    shutil.rmtree(prosjekt.cache)
    a, o = prosjekt.oppsett()
    c = henting.Planlegger(prosjekt.cache, nett(o))
    assert henting._plan(a, o, c) == 0
    t = prosjekt.tjener.telling()
    assert t == {"api": 1, "area": 1, "order": 2, "én byte": 2} and not (prosjekt.cache / "filer").exists()
    assert re.search(r"^grunnkart +2 +0\.0 MB +0$", c.vis(), re.M) and re.search(r"^nhm_dom +1 +", c.vis(), re.M)


def test_planen_sier_hva_som_skal_kontrolleres(prosjekt, capsys):
    a, o = prosjekt.oppsett()
    c = henting.Planlegger(prosjekt.cache, nett(o), klokke=lambda: DAG + timedelta(days=31))
    henting._plan(a, o, c)
    assert dict(c.gamle) == {"grunnkart": 2} and not c.mangler and prosjekt.tjener.telling() == {}
    c = henting.Planlegger(prosjekt.cache, nett(o), klokke=lambda: DAG)
    henting._plan(a, o, c)
    assert "Alt er hentet, og ingenting er eldre enn fristen." in capsys.readouterr().out


# ---------------------------------------------------------------- kommandoen
def test_kommandoen_lagrer_et_oyeblikksbilde(prosjekt, monkeypatch, capsys):
    a, o = prosjekt.oppsett()
    monkeypatch.setattr(henting, "les_stedet", lambda a: o)
    assert kommando.main(["hent", "sted"]) == 0
    ut = capsys.readouterr().out
    assert "0 spørringer" in ut and "Dette er nye kartdata." in ut
    assert kommando.main(["hent", "sted"]) == 0
    assert "Kartdataene er de samme som sist." in capsys.readouterr().out
    assert oyeblikksbilde.finn(prosjekt.cache, "sted", oyeblikksbilde.utsnitt(o, henting.stedet(a)))


def test_kommandoen_lagrer_ingenting_naar_noe_viktig_mangler(prosjekt, monkeypatch, capsys):
    a, o = prosjekt.oppsett()
    o.data["nett"]["forsok"] = 1
    shutil.rmtree(prosjekt.cache)
    prosjekt.tjener.nede = {"eox"}
    monkeypatch.setattr(henting, "les_stedet", lambda a: o)
    assert kommando.main(["hent", "sted"]) == 1
    assert "Sted kan ikke bygges ennå" in capsys.readouterr().err
    assert not (prosjekt.cache / "oyeblikksbilder").exists()


def test_kildene_i_oppdater(oppsett):
    assert henting._kilder(["nhm", "n50"], oppsett) == {"nhm_dtm", "nhm_dom", "n50"}
    assert henting._kilder(["alt"], oppsett) == set(oppsett.kilder)
    with pytest.raises(Konfigurasjonsfeil, match="«n51» i --oppdater finnes ikke"):
        henting._kilder(["n51"], oppsett)


# ---------------------------------------------------------------- rydding
def test_rydd_sletter_bare_det_ingen_bruker(prosjekt, fylt):
    prosjekt.tjener.oppdater("0102", DAG + timedelta(days=20))
    _, b, _ = prosjekt.hent(dag=31)
    ut = rydd(prosjekt.cache, slett=False)
    assert "Eldre øyeblikksbilder: 1" in ut and "Eldre utgaver av kartdata: 1 filer" in ut
    assert len(list((prosjekt.cache / "oyeblikksbilder/sted").glob("*.json"))) == 3, "ingenting er slettet ennå"
    rydd(prosjekt.cache, slett=True)
    prosjekt.tjener.telling()
    _, etter, _ = prosjekt.hent(dag=32)
    assert etter.id == b.id and prosjekt.tjener.telling() == {}, "alt som er i bruk, ligger der ennå"
    assert "Eldre utgaver av kartdata: 0 filer" in rydd(prosjekt.cache, slett=False)


def test_rydd_beholder_det_som_er_bygget(prosjekt, fylt):
    oyeblikksbilde.bygget(prosjekt.cache, fylt[2])
    prosjekt.tjener.oppdater("0102", DAG + timedelta(days=20))
    prosjekt.hent(dag=31)
    rydd(prosjekt.cache, slett=True)
    gammelt = oyeblikksbilde.finn(prosjekt.cache, "sted", "utsnitt", siste=True)
    assert gammelt and gammelt.id == fylt[2].id
    f = next(iter(gammelt.deler["grunnkart", "grunnkart_0102"].filer.values()))
    assert (prosjekt.cache / f"filer/{f.sha256[:2]}/{f.sha256}.gml").exists()


def test_rydd_nekter_uten_oyeblikksbilder(prosjekt):
    shutil.rmtree(prosjekt.cache / "oyeblikksbilder")
    with pytest.raises(Konfigurasjonsfeil, match="Kjør hent for verdenene dine først"):
        rydd(prosjekt.cache, slett=True)
