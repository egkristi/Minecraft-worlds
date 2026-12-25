# SPDX-License-Identifier: Apache-2.0
"""Henting og bygging er to steg: bygg leser bare øyeblikksbildet, og endrer ingen kartdata."""

import hashlib
import json
from datetime import timedelta

import pytest

from minecraft_worlds import alt, bygger, bygging, fasit, kommando, kvalitet
from minecraft_worlds.kart import nettkart
from minecraft_worlds.kilder import oyeblikksbilde, stedsnavn
from minecraft_worlds.kilder.cache import Cache, IkkeHentet
from minecraft_worlds.steder import Rammen
from provested import DAG


def bygg(prosjekt, b, ut="ut"):
    """Bygger av et øyeblikksbilde mens tjeneren er nede. Gir mappen med verdenen."""
    a, o = prosjekt.oppsett("--ut", str(prosjekt.rot / ut))
    prosjekt.tjener.nede = {"/"}
    prosjekt.tjener.telling()
    verden, _ = bygger.bygg(a, o, oyeblikksbilde.Frossen(prosjekt.cache, b))
    assert prosjekt.tjener.telling() == {}, "byggingen brukte nettet"
    prosjekt.tjener.nede = set()
    return verden


def innhold(mappe, unntatt=()):
    """Navn og sjekksum for alle filene i en mappe."""
    return {
        p.relative_to(mappe).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in mappe.rglob("*")
        if p.is_file() and p.relative_to(mappe).parts[0] not in unntatt
    }


# ---------------------------------------------------------------- akseptansekravene i AP-42
def test_to_bygg_av_samme_bilde_er_like_selv_om_cachen_er_oppdatert_imellom(prosjekt, fylt):
    b = fylt[2]
    forst = fasit.avtrykk(bygg(prosjekt, b, "a"))
    prosjekt.tjener.oppdater("0102", DAG + timedelta(days=20))
    prosjekt.tjener.hoyde_m = 3.0
    _, nytt, _ = prosjekt.hent(dag=31, oppdater=["nhm_dtm", "nhm_dom"])
    assert nytt.id != b.id
    assert not fasit.forskjeller(forst, fasit.avtrykk(bygg(prosjekt, b, "b")))
    assert fasit.forskjeller(forst, fasit.avtrykk(bygg(prosjekt, nytt, "c"))), "nye høyder gir en annen verden"


def test_et_avbrutt_bygg_endrer_verken_cachen_eller_den_ferdige_verdenen(prosjekt, fylt, monkeypatch):
    b = fylt[2]
    verden = bygg(prosjekt, b)
    foer = innhold(prosjekt.cache, ["avledet"]), innhold(verden)

    def stopp(*a, **k):
        raise KeyboardInterrupt

    monkeypatch.setattr(bygger, "level_dat", stopp)
    with pytest.raises(KeyboardInterrupt):
        bygg(prosjekt, b)
    assert (innhold(prosjekt.cache, ["avledet"]), innhold(verden)) == foer


# ---------------------------------------------------------------- det som mangler
def test_uten_henting_sier_bygg_hva_som_skal_til(prosjekt, capsys):
    konf = ["--konfigurasjon", str(prosjekt.rot / "configuration.yaml")]
    assert kommando.main(["bygg", "sted", "--utsnitt", "70.26,22.63,100", *konf]) == 2
    feil = capsys.readouterr().err
    assert "Kartdataene for Sted er ikke hentet" in feil
    assert "uv run minecraft-worlds hent sted --utsnitt 70.26,22.63,100" in feil and "Traceback" not in feil
    assert kommando.main(["bygg", "sted", "--siste", *konf]) == 2
    assert "Fant ikke noe tidligere bygg av Sted" in capsys.readouterr().err


@pytest.mark.parametrize("skade", ["borte", "endret"])
def test_en_odelagt_fil_stopper_bygget(prosjekt, fylt, skade):
    b = fylt[2]
    f = next(iter(b.deler["grunnkart", "grunnkart_0101"].filer.values()))
    fil = prosjekt.cache / f"filer/{f.sha256[:2]}/{f.sha256}.gml"
    if skade == "borte":
        fil.unlink()
    else:
        fil.write_bytes(fil.read_bytes().replace(b"Myr", b"Vik"))
    with pytest.raises(IkkeHentet, match="grunnkart_0101 fra grunnkart mangler eller er ødelagt"):
        bygg(prosjekt, b)


def test_det_som_ikke_svarte_ved_hentingen_mangler_ogsaa_i_bygget(prosjekt, capfd):
    """Bygget skal velge de samme kildene som hentingen gjorde, og ikke stoppe."""
    import shutil

    shutil.rmtree(prosjekt.cache)
    prosjekt.tjener.nede = {"wcs-dybder"}
    _, b, _ = prosjekt.hent()
    assert (bygg(prosjekt, b) / "level.dat").exists()
    assert "Bruker avstand fra land" in capfd.readouterr().out


def test_en_ny_kilde_i_konfigurasjonen_krever_ny_henting(prosjekt):
    a, o = prosjekt.oppsett()
    avtrykk = oyeblikksbilde.utsnitt(o, bygging.stedet(a))
    o.data["kilder"]["n50"]["kontroller_etter_dager"] = 3
    assert oyeblikksbilde.utsnitt(o, bygging.stedet(a)) == avtrykk, "fristen endrer ikke dataene"
    o.data["lag"]["sjobunn"] = []
    assert oyeblikksbilde.utsnitt(o, bygging.stedet(a)) != avtrykk


# ---------------------------------------------------------------- kommandoene
def test_siste_bruker_de_samme_kartdataene_etter_en_ny_henting(prosjekt, monkeypatch):
    a, o = prosjekt.oppsett()
    lest = []
    monkeypatch.setattr(bygger, "bygg", lambda a, o, cache: lest.append(cache.bilde.id) or (prosjekt.rot, None))

    def hent(dag):
        c = Cache(prosjekt.cache, prosjekt.nett(o), klokke=lambda: DAG + timedelta(days=dag))
        bygger.hent(a, o, c)
        b = oyeblikksbilde.ta(c, "sted", oyeblikksbilde.utsnitt(o, bygging.stedet(a)), [])
        oyeblikksbilde.lagre(prosjekt.cache, b)
        return b.id

    en = hent(1)
    bygging.kjor(a, o)
    prosjekt.tjener.oppdater("0102", DAG + timedelta(days=20))
    to = hent(31)
    a.siste = True
    bygging.kjor(a, o)
    a.siste = False
    bygging.kjor(a, o)
    assert lest == [en, en, to] and en != to


def test_alt_tar_stegene_i_rekkefolge_og_stopper_naar_noe_ikke_gaar(prosjekt, monkeypatch):
    a, o = prosjekt.oppsett()
    steg = []
    monkeypatch.setattr(bygging, "les_stedet", lambda a: o)
    monkeypatch.setattr(alt.henting, "kjor", lambda a, o: steg.append("hent") or kode)
    monkeypatch.setattr(alt.bygging, "kjor", lambda a, o: steg.append("bygg") or prosjekt.rot / "ut/sted_1-1")
    monkeypatch.setattr(alt.kvalitet, "kontroller", lambda o: steg.append("kontroller") or 0)
    monkeypatch.setattr(alt.pakking, "main", lambda argv: steg.append("pakk"))
    kode = 0
    assert kommando.main(["alt", "sted"]) == 0 and steg == ["hent", "bygg", "kontroller", "pakk"]
    kode = 1
    steg.clear()
    assert kommando.main(["alt", "sted"]) == 1 and steg == ["hent"]


# ---------------------------------------------------------------- en verden i ruter
@pytest.fixture(scope="module")
def i_ruter(tmp_path_factory):
    """(prosjektet, øyeblikksbildet) for et sted i fire byggeruter, der alt er hentet og kildene er nede etterpå."""
    import karttjener
    import provested

    rot = tmp_path_factory.mktemp("i_ruter")
    provested.lag(rot)
    with pytest.MonkeyPatch.context() as m, karttjener.kjor(DAG - timedelta(days=40)) as t:
        m.setenv("no_proxy", "127.0.0.1")
        p = provested.Prosjekt(rot, t)
        _, b, feil = p.hent(verden="i_ruter")
        assert not feil and not b.feilet
        t.telling()
        t.nede = {"/"}
        yield p, b


def bygg_ruter(p, b, ut):
    a, o = p.oppsett("--ut", str(p.rot / ut), verden="i_ruter")
    o.data["mapper"]["nettkart"] = str(p.rot / ut / "kart")
    return bygger.bygg(a, o, oyeblikksbilde.Frossen(p.cache, b))[0]


@pytest.mark.treg
def test_en_verden_i_ruter_bygges_uten_nett(i_ruter):
    p, b = i_ruter
    verden = bygg_ruter(p, b, "a")
    assert p.tjener.telling() == {}
    assert sorted(q.name for q in (verden / "region").iterdir()) == [f"r.{x}.{z}.mca" for x in (0, 1) for z in (0, 1)]


@pytest.mark.treg
def test_kontrollen_maaler_en_verden_i_ruter(i_ruter, monkeypatch):
    p, b = i_ruter
    fjell = lambda g, valg: [(g.w + g.W * g.s / 2, g.n - g.H * g.s / 2, {"name": "Midtfjell", "sami": "", "kind": "Fjell", "id": 1})]  # fmt: skip
    monkeypatch.setattr(stedsnavn, "navn", fjell)
    verden = bygg_ruter(p, b, "a")
    _, o = p.oppsett("--ut", str(p.rot / "a"), verden="i_ruter")
    o.data["mapper"]["dokumentasjon"], o.data["mapper"]["nettkart"] = str(p.rot / "a"), str(p.rot / "a/kart")
    monkeypatch.setattr(oyeblikksbilde, "apne", lambda o, sted, siste=False: oyeblikksbilde.Frossen(p.cache, b))
    spurt = p.tjener.telling()
    assert kvalitet.kontroller(o) == 0 and p.tjener.telling() == spurt
    tekst = (p.rot / "a" / "kvalitet" / "i_ruter.md").read_text("utf8")
    for rad in ("| Regionfiler | 4 filer | alle er der, hele og uendret |", "| Skjøter som går nord–sør, på land | 1 skjøter |",
                "| Skjøter som går øst–vest, i sjøbunnen | 1 skjøter |", "| Terreng, kyst | nhm_dtm | 100,0 % av landet |",
                "| Dybder | emodnet |", "Ingen reserver ble brukt.", "Ingenting i kontrollen hindrer en publisering."):  # fmt: skip
        assert rad in tekst, tekst
    avvik = json.loads((p.rot / "a/kart/avvik/i_ruter.json").read_text("utf8"))
    for slag, (navn, mot) in avvik["slag"].items():
        n = sum(q[0] == slag for q in avvik["avvik"])
        assert f"| {navn} | {mot} | {n} |" in tekst, "kartet og rapporten har like mange"
    fra_bygget = json.loads((p.rot / "a" / "kart" / "i_ruter.json").read_text("utf8"))
    o.data["mapper"]["nettkart"] = str(p.rot / "a" / "kart2")
    assert nettkart.lag(o) == 1 and fra_bygget["steder"][0][0] == "Midtfjell"
    assert json.loads((p.rot / "a" / "kart2" / "i_ruter.json").read_text("utf8")) == fra_bygget
    maal = lambda: (kvalitet.kontroller(o), (p.rot / "a" / "kvalitet" / "i_ruter.md").read_text("utf8"))
    r = verden / "region"
    (r / "r.1.1.mca").rename(r / "r.7.7.mca")  # en som mangler, og en som ikke skulle vært der
    kode, tekst = maal()
    assert kode == 1 and "r.1.1.mca mangler, r.7.7.mca skulle ikke vært der" in tekst
    (r / "r.7.7.mca").rename(r / "r.1.1.mca")
    hel = (r / "r.1.0.mca").read_bytes()
    (r / "r.1.0.mca").write_bytes((r / "r.1.1.mca").read_bytes())  # en hel fil med annet innhold
    kode, tekst = maal()
    assert kode == 1 and "r.1.0.mca er endret" in tekst
    (r / "r.1.0.mca").write_bytes(hel)
    q = verden / "region" / "r.0.0.mca"
    q.write_bytes(q.read_bytes()[:200_000])  # en fil som ble kuttet da den ble kopiert
    assert kvalitet.kontroller(o) == 1
    assert "r.0.0.mca kan ikke leses" in (p.rot / "a" / "kvalitet" / "i_ruter.md").read_text("utf8")


@pytest.mark.treg
def test_et_avbrutt_bygg_fortsetter_og_gir_den_samme_verdenen(i_ruter, monkeypatch, capfd):
    """Akseptansekravet i AP-02: gjenopptatt og uavbrutt bygging gir de samme chunkene."""
    p, b = i_ruter
    hel = fasit.avtrykk(bygg_ruter(p, b, "hel"))
    ekte, bygd = Rammen.bygg, []

    def stopp(*a, **k):
        if len(bygd) == 2:
            raise KeyboardInterrupt
        bygd.append(1)
        return ekte(*a, **k)

    with monkeypatch.context() as m, pytest.raises(KeyboardInterrupt):
        m.setattr(Rammen, "bygg", stopp)
        bygg_ruter(p, b, "avbrutt")
    capfd.readouterr()
    assert not fasit.forskjeller(hel, fasit.avtrykk(bygg_ruter(p, b, "avbrutt")))
    assert ", 2 ruter ferdige fra før" in capfd.readouterr().out


@pytest.mark.treg
def test_et_gjenopptatt_bygg_krediterer_kildene_til_de_ferdige_rutene(i_ruter, monkeypatch):
    """Når alle rutene er ferdige fra før, leses verken høyder, dybder eller bilder på nytt."""
    p, b = i_ruter

    def stopp(*a, **k):
        raise KeyboardInterrupt

    with monkeypatch.context() as m, pytest.raises(KeyboardInterrupt):
        m.setattr(bygger.plassering, "fullfor", stopp)
        bygg_ruter(p, b, "kreditert")
    ny = bygg_ruter(p, b, "kreditert")
    kilder = json.loads((ny / "verden.json").read_text("utf8"))["kilder"]
    assert kilder["satellitt"]["lag"] == ["bilde"] and kilder["emodnet"]["lag"] == ["sjobunn"]
    tekst = (ny / "KILDER.txt").read_text("utf8")
    assert "Sentinel-2" in tekst and "EMODnet" in tekst
