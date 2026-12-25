# SPDX-License-Identifier: Apache-2.0
"""Delingen i byggeruter, og at en verden i ruter er den samme som i ett stykke."""

from types import SimpleNamespace

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import LineString

from minecraft_worlds import bygger, kvalitet
from minecraft_worlds.kilder import oyeblikksbilde, sjo
from minecraft_worlds.konfigurasjon import les_oppsett
from minecraft_worlds.minecraft import flate
from minecraft_worlds.motor import ruter, terreng
from minecraft_worlds.motor.rutenett import Grid
from minecraft_worlds.steder import Sted, sted
from minecraft_worlds.steder.ramme import Rammen
from provested import les_enheter


def verden(regioner_x, regioner_z, s=4):
    return Grid(-1000, 2000, regioner_x * 512, regioner_z * 512, s, "+proj=tmerc")


def test_en_verden_deles_bare_naar_den_maa():
    q = {"regioner": 2, "overlapp_blokker": 64}
    assert ruter.Deling.av(verden(27, 27), None) is None, "191 millioner kolonner får plass"
    d = ruter.Deling.av(verden(28, 28), None)
    assert d and (d.regioner, d.overlapp) == (10, 256)
    assert ruter.Deling.av(verden(60, 60, 1), None).overlapp == 1024, "det er meterne som teller"
    assert ruter.Deling.av(verden(2, 2), q) is None, "alt er i én rute"
    assert len(list(ruter.Deling.av(verden(3, 2), q).ruter())) == 2


def test_rutene_dekker_verdenen_en_gang_og_ligger_riktig():
    G = verden(5, 3)
    talt = np.zeros((G.H // 2, G.W // 2), int)
    for r in ruter.Deling(G, 2, 64).ruter():
        talt[r.halv] += 1
        x, z = G.cell(r.g.w, r.g.n)
        assert (float(x), float(z)) == (r.i * 512 - 64, r.j * 512 - 64) and r.g.shape == (r.h + 128, r.w + 128)
        assert r.inne(64, 64) and not r.inne(63, 64) and not r.inne(64 + r.w, 64)
    assert (talt == 1).all()


def test_det_grove_rutenettet_faar_plass_i_minnet():
    assert ruter.Deling(verden(54, 53), 10, 256).grovt().s == 16
    g = ruter.Deling(verden(150, 150), 10, 256).grovt()
    assert g.s == 32 and g.W * g.H <= ruter.MAKS_GROVT


def test_seilandstuva_faar_plass_i_vanlig_byggehoyde():
    """1076 m i det grove rutenettet er y 313 med havet på 44. Den ble regnet som for høy, og verdenen åpnet ikke i 26.4."""
    o = les_oppsett(verden="seiland")
    y = lambda moh: 44 + round((moh + sted.SPISS_M) / 4)
    assert bygger._byggehoyde(o, -62, y(1076)) == (-64, 320, False)
    assert bygger._byggehoyde(o, -62, y(1100))[2] is True


def test_froet_gjelder_hver_rute():
    a, b, _ = list(ruter.Deling(verden(3, 1), 1, 0).ruter())
    trekk = lambda *q: ruter.tilfeldig(*q).integers(0, 10**9)
    assert len({trekk(0, a), trekk(0, b), trekk(0), trekk(1, a)}) == 4 and trekk(1, a) == trekk(1, a)


def test_en_oy_som_krysser_en_rute_er_ikke_klippet_bort():
    """Naboland som stikker inn fra kanten av verdenen, er ikke med. Kanten av en rute er ikke kanten av verdenen."""
    G = verden(2, 1)
    cg = Grid(G.w, G.n, G.W * 4 // 50 + 1, G.H * 4 // 50 + 1, 50.0, G.proj)
    ingen = np.zeros(cg.shape, bool)
    for g, ventet in (
        (G, True),
        (Grid(G.w, G.n, 512, 512, 4, G.proj), True),
        (Grid(G.w, G.n, 600, 512, 4, G.proj), False),
    ):
        frac = np.zeros(g.shape, bool)
        frac[200:210, 500:512] = True  # et skjær som ender ved x=512
        if not ventet:
            frac[200:210, :12] = True  # og ett ved kanten av verdenen
        L = SimpleNamespace(g=g, valg=SimpleNamespace(naboland=False))
        terreng.kystlinje(L, np.where(frac, 5.0, np.nan), frac, ingen, ingen, cg, G)
        assert L.land[205, 505], "skjæret er med"
        assert not L.land[205, 5]


def test_sjobunnen_er_den_samme_i_to_ruter_ved_siden_av_hverandre(tmp_path):
    """Innlandet er kuttet bort og blitt sjø. I vest er den nærmeste sjøen 40 m dyp, og i øst 200 m."""
    hele = Grid(0, 4096, 2048, 1024, 4, "EPSG:25833")
    a = np.full((90, 170), 50, np.float32)  # 50 m per celle. Dybder er negative
    a[:, :30], a[:, 140:] = -40, -200

    class Kilde:
        def utsnitt(self, g):
            x0, z0 = max(0, int(g.w // 50) - 2), max(0, int((4096 - g.n) // 50) - 2)
            b = a[z0 : z0 + int(g.H * g.s // 50) + 5, x0 : x0 + int(g.W * g.s // 50) + 5]
            fil = tmp_path / f"{g.w:.0f}_{g.W}.tif"
            tr = from_origin(x0 * 50, 4096 - z0 * 50, 50, 50)
            with rasterio.open(fil, "w", driver="GTiff", height=b.shape[0], width=b.shape[1], count=1, dtype="float32", crs=g.proj, transform=tr) as d:  # fmt: skip
                d.write(b, 1)
            return [fil]

    valg = SimpleNamespace(flett=lambda lag, les, form: les(Kilde()))
    vest, ost = (Grid(x * 4, 4096, 1024 + 64, 1024, 4, hele.proj) for x in (0, 1024 - 64))
    skjot = lambda h: (sjo.dybder(vest, valg, h)[:, 1024 - 64 : 1024 + 64], sjo.dybder(ost, valg, h)[:, :128])
    v, o = skjot(hele)
    assert np.allclose(v, o) and np.isfinite(v).all()
    v, o = skjot(None)
    assert np.abs(v - o).max() > 100, "hver for seg finner de hver sin sjø"


# ---------------------------------------------------------------- hele bygg
RUTER = {"regioner": 1, "overlapp_blokker": 256}


def bygg(p, ut, verden, ruter=None):
    a, o = p.oppsett("--ut", str(p.rot / ut), verden=verden)
    o.data["mapper"]["nettkart"] = str(p.rot / ut / "kart")
    if ruter:
        o.data["bygging"]["ruter"] = ruter
    _, b, feil = p.hent(verden=verden, endre=lambda q: q.data["bygging"].update(ruter=ruter) if ruter else None)
    assert not feil
    return bygger.bygg(a, o, oyeblikksbilde.Frossen(p.cache, b))


def test_en_kommune_som_mangler_blir_oppdaget():
    """Stjernøya hadde bare Alta i listen. Vestsiden ligger i Loppa og Hasvik, og var uten veier, hus og vann."""
    s = Sted()
    s.omr = SimpleNamespace(proj="+proj=tmerc +lat_0=70.3 +lon_0=22.6 +ellps=GRS80 +units=m")
    s.cg, s.med = Grid(-1000, 1000, 40, 40, 50.0, s.omr.proj), np.zeros((40, 40), bool)
    s.G = Grid(-1000, 1000, 500, 500, 4.0, s.omr.proj)
    s.med[10:30, 5:35] = True
    ost = lambda f, lon: f.bounds[0] < lon if lon == 22.6 else True
    grenser = SimpleNamespace(kommuner_i=lambda f: ["5601", *(["5614"] if ost(f, 22.6) else [])])
    s.kilder = SimpleNamespace(krev=lambda lag, bruk: bruk(grenser))
    mangler = lambda **data: sted.kommuner_som_mangler(setattr(s, "o", SimpleNamespace(data=data)) or s)
    assert mangler(kommuner=["5601"]) == ["5614"] and mangler(kommuner=["5614", "5601", "5616"]) == []
    assert mangler() == [], "uten en liste slås de opp"
    s.G = Grid(50, 1000, 200, 500, 4.0, s.omr.proj)  # oversikten når lenger vest enn verdenen
    assert mangler(kommuner=["5601"]) == []
    s.G, s.med[:, :21] = s.cg, False  # bare det som er øst for grensen, er med
    assert mangler(kommuner=["5601"]) == []


def test_kaier_ved_land_som_ikke_er_bygget_er_ikke_med():
    """Stjernøya hadde en kai fra Seiland, alene ute i havet. En bro fra øya blir med, selv om den andre enden mangler."""
    s = Sted()
    s.cg, s.hoyder = Grid(0, 1000, 40, 20, 50.0, "p"), np.zeros((20, 40), np.float32)
    s.hoyder[8:12, 4:10] = s.hoyder[8:12, 30:36] = 20
    s.med = s.hoyder > 0
    s.med[:, 20:] = False
    her, der, bro = LineString([(500, 500), (540, 500)]), LineString([(1450, 500), (1480, 500)]), LineString([(480, 500), (1520, 500)])  # fmt: skip
    assert [s.ved_landet(q.coords) for q in (her, der, bro)] == [True, False, True]
    assert s.ved_landet([(700, 480)]) and not s.ved_landet([(1300, 480)]), (
        "et oppdrettsanlegg i sundet hører til det nærmeste"
    )


@pytest.mark.treg
def test_en_oy_i_ruter_er_lik_en_i_ett_stykke(prosjekt):
    (en, G), (delt, H) = bygg(prosjekt, "en", "ved_kysten"), bygg(prosjekt, "delt", "ved_kysten", RUTER)
    assert (G.W, G.H, G.w, G.n) == (H.W, H.H, H.w, H.n) and G.W == 1024
    ulik = kolonner = 0
    for f in sorted((en / "region").glob("*.mca")):
        a, b = flate.les(f), flate.les(delt / "region" / f.name)
        ulik += int((np.maximum(a.bakke, a.vann) != np.maximum(b.bakke, b.vann)).sum())
        kolonner += a.bakke.size
    assert ulik < 0.001 * kolonner, "høydene er de samme. Steinene og plantene trekkes for hver rute"
    for navn in ("level.dat", "KILDER.txt", "icon.png", "verden.json"):
        assert (delt / navn).exists()
    assert not (delt / "datapacks").exists(), "verdenen har ikke dyr eller båter"


@pytest.mark.treg
def test_en_rute_uten_land_bygges_naar_den_har_maalte_dybder():
    """Ellers er havet flatt og 40 blokker dypt på den ene siden av skjøten. I Rognsund var spranget 1,15 blokker i snitt."""
    sted = object.__new__(Rammen)
    sted.cg = Grid(0, 0, 300, 100, 50, "prove")  # 15 x 5 km
    sted.med, sted.havdyp = np.zeros((100, 300), bool), np.zeros((100, 300))
    sted.med[:, :50], sted.havdyp[:, :150] = True, 1
    rute = lambda nr: Grid(nr * 5000, 0, 1250, 1250, 4, "prove")
    assert [sted.tomt(rute(nr)) for nr in range(3)] == [False, False, True]
    assert not sted.skrives(sted.havvekt(rute(2))), "en tom rute har heller ingen regioner å skrive"


def test_dyr_og_baater_i_et_sted_som_ikke_er_en_ramme(prosjekt):
    m = prosjekt.rot / "verdener/ved_kysten"
    y = (m / "verden.yaml").read_text("utf8")
    (m / "verden.yaml").write_text(y + "liv: liv.yaml\nbatruter: ruter.yaml\nreisemal: reisemal.yaml\n", "utf8")
    verden, _ = bygg(prosjekt, "liv", "ved_kysten")
    slag = {t for e in les_enheter(verden) for t in e.get("Tags", [])}
    assert {"rs_hval", "rs_rein"} <= slag and "rs_rute0" not in slag, "rutebåtene settes inn av datapakken"
    assert (verden / "datapacks/ved_kysten_liv/data/ved_kysten_liv/function/rute/modell_hurtigbat.mcfunction").exists()
    assert (verden / "datapacks/ved_kysten_liv/pack.mcmeta").exists()


@pytest.mark.treg
def test_kontrollen_maaler_et_sted_som_ikke_er_en_ramme(prosjekt, monkeypatch):
    bygg(prosjekt, "maalt", "ved_kysten")
    _, o = prosjekt.oppsett("--ut", str(prosjekt.rot / "maalt"), verden="ved_kysten")
    o.data["mapper"]["dokumentasjon"] = str(prosjekt.rot / "docs")
    o.data["mapper"]["nettkart"] = str(prosjekt.rot / "docs/kart")
    _, b, _ = prosjekt.hent(verden="ved_kysten")
    monkeypatch.setattr(oyeblikksbilde, "apne", lambda *a, **k: oyeblikksbilde.Frossen(prosjekt.cache, b))
    assert kvalitet.kontroller(o) == 0
    tekst = (prosjekt.rot / "docs/kvalitet/ved_kysten.md").read_text("utf8")
    assert "# Kvalitetsrapport for Ved kysten" in tekst and "| 4 filer | alle er der, hele og uendret |" in tekst
    assert "0 hus og" in tekst and "Høydene er lest i 1 m for 100,0 % av landet" in tekst
