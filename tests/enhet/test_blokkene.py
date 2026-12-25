# SPDX-License-Identifier: Apache-2.0
"""Kontrollene som leser de ferdige blokkene. Hver av dem må finne en feil som er lagt inn med vilje."""

from functools import partial

import numpy as np
import pytest
from shapely import affinity
from shapely.geometry import LineString, box

import blokkverden
from blokkverden import HAV, Y, lagene
from minecraft_worlds.kvalitet import bygninger, dekning, dyr, maaling, sjoen, terreng, vannlop, veier
from minecraft_worlds.kvalitet.maaling import BORTE, I_HUS, I_TRE, I_VANN
from minecraft_worlds.liv import modeller
from minecraft_worlds.minecraft import flate
from minecraft_worlds.minecraft.blokker import B
from minecraft_worlds.minecraft.region import write_entities
from minecraft_worlds.motor.landskap import NOWATER
from minecraft_worlds.motor.rutenett import Grid


@pytest.fixture
def skriv(tmp_path):
    return partial(blokkverden.skriv, tmp_path)


def flaten(bakke, vann):
    """En flate uten filer, med bare terreng og vann."""
    tom = np.zeros(bakke.shape, np.uint8)
    return flate.Flate(bakke, tom, vann, tom, np.full(bakke.shape, NOWATER, np.int16))


def bekk(hoyder, z=256, bredde=1):
    """To regioner ved siden av hverandre med en bekk langs x, og havet i øst. hoyder er vannflaten for hver x."""
    b = np.full((512, 1024), 90, np.int16)
    v = np.full((512, 1024), NOWATER, np.int16)
    v[:, 1000:], b[:, 1000:] = HAV, 30
    for x, h in hoyder.items():
        v[z : z + bredde, x], b[z : z + bredde, x] = h, h - 1
    return b, v


def folg(b, v, **valg):
    ruter = {(i, 0): vannlop.flatene(flaten(b[:, i * 512 : i * 512 + 512], v[:, i * 512 : i * 512 + 512]), HAV, i * 512) for i in (0, 1)}  # fmt: skip
    return vannlop.folg(ruter, 2, 1, **valg)


NED = {x: 80 - (x - 100) // 30 for x in range(100, 1000)}


def test_en_bekk_til_havet_renner_nedover():
    r = folg(*bekk(NED))
    assert (r.celler, r.nedover, r.en_opp, r.mer_opp, r.stopper) == (900, 900, 0, 0, 0)


def test_en_bekk_som_gaar_oppover_blir_funnet():
    r = folg(*bekk(NED | {700: 66, 701: 66}))  # den er på 61 der, fem blokker lavere
    ovenfor = [h for x, h in NED.items() if x < 700]
    assert r.verst[0] == 5 and 512 < r.verst[1] < 700, "det verste er rett ovenfor hinderet"
    assert r.mer_opp == sum(h < 65 for h in ovenfor) and r.en_opp == ovenfor.count(65)
    assert r.nedover == 900 - r.mer_opp - r.en_opp and r.stopper == 0


def test_en_bekk_som_stopper_i_terrenget_blir_funnet():
    r = folg(*bekk({x: h for x, h in NED.items() if not 600 <= x < 620}))
    assert r.stopper == 500 and r.ender == [(500, 580, 256, False)], "den stopper i flaten som begynner i x=580"
    assert r.nedover == 380


def test_en_bekk_ut_av_kartet_har_utlop_og_et_tjern_er_ikke_en_bekk():
    b, v = bekk({x: 70 + x // 100 for x in range(0, 400)})  # renner vestover, ut av verdenen
    v[20:40, 600:640], b[20:40, 600:640] = 88, 85
    r = folg(b, v)
    assert (r.celler, r.nedover, r.stopper) == (400, 400, 0)
    v[30, 640:700], b[30, 640:700] = 89, 88  # en bekk inn i tjernet, som ikke har noe utløp
    assert folg(b, v).ender == [(60, 600, 20, True)]


def test_et_lite_tjern_er_ikke_en_bekk_som_stopper():
    b, v = bekk({x: 70 + x // 100 for x in range(0, 400)})
    v[100:110, 700:702], b[100:110, 700:702] = 90, 89  # to blokker bredt, så ingen celle har vann på alle kanter
    assert (folg(b, v).celler, folg(b, v).stopper) == (400, 0)
    v[200, 700:715], b[200, 700:715] = 90, 89  # en bit av en bekk i én høyde
    assert folg(b, v).ender == [(15, 700, 200, False)]
    v[104, 702:710], b[104, 702:710] = 91, 90  # en bekk inn i tjernet
    assert [e[0] for e in folg(b, v).ender] == [28, 15]


def test_et_vann_over_to_regioner_er_ett_vann():
    b, v = bekk({x: 70 for x in range(0, 100)})
    v[100:140, 511:560], b[100:140, 511:560] = 90, 89  # bare én kolonne av vannet er i den vestre regionen
    assert (folg(b, v).celler, folg(b, v).stopper) == (100, 0)


G = Grid(0, 0, 512, 512, 4, "+proj=tmerc")
ALT = lambda x, z: np.ones(np.shape(x), bool)


def paa_veien(skriv, linjer, lag, *objekter):
    p = veier.punktene(linjer, G, ALT, False)
    d = maaling.maal(maaling.Oppgave(skriv(lag, *objekter), 0, 0, HAV, vei=p.xz))
    return veier.svar(p, d.vei[:, 0], d.vei[:, 1]), p, d


def test_brudd_i_veien_telles_etter_aarsak(skriv):
    g = lagene()
    g["surf"][50, 10:400] = B["gravel"]
    g["surf"][50, 100:103], g["water"][50, 100:103], g["ground"][50, 100:103] = B["stone"], Y, Y - 1  # en bekk
    g["surf"][50, 200] = B["grass_block"]
    linje = LineString([(10.5 * 4, -50.5 * 4), (399.5 * 4, -50.5 * 4)])
    r, p, _ = paa_veien(skriv, [(linje, {"highway": "service"}), (linje, {"highway": "path"})], g,
                        (200, Y + 1, 50, "birch_log"), *((x, Y + 1, 50, "white_concrete") for x in (300, 301)))  # fmt: skip
    assert len(p.bro) == 1, "stien er ikke med"
    assert r.brudd == {I_VANN: 1, I_HUS: 1, I_TRE: 1, BORTE: 0}
    assert r.hull.tolist() == [[3, 100, 50, I_VANN], [1, 200, 50, I_TRE], [2, 300, 50, I_HUS]]
    assert r.verst == (3, 100, 50) and r.hel == pytest.approx(1 - 6 / len(p.xz)) and r.km == pytest.approx(1.556)


def test_en_vei_over_en_bekk_er_hel_og_bekken_renner_videre(skriv):
    g = lagene()
    g["surf"][50] = B["gravel"]
    g["ground"][:, 100:102], g["water"][:, 100:102], g["surf"][:, 100:102] = Y - 1, Y, B["gravel"]
    linje = LineString([(2, -50.5 * 4), (511.5 * 4, -50.5 * 4)])
    dekke = [(x, Y, 50, "grusklopp") for x in (100, 101)]
    r, _, d = paa_veien(skriv, [(linje, {"highway": "service"})], g, *dekke)
    assert (r.hel, r.trinn, sum(r.brudd.values())) == (1, 0, 0)
    assert d.bekker.niva.tolist() == [Y] and d.bekker.celler.tolist() == [2 * 512], "vannet går under dekket"


def test_trinn_og_stigning(skriv):
    g = lagene()
    g["surf"][50] = B["gray_concrete"]
    g["ground"][50, 100:200] = Y + 3  # opp tre blokker på én
    g["ground"][50, 200:] = np.minimum(Y + 3 + np.arange(312) // 3, Y + 40)  # én opp for hver tredje, 33 %
    linje = LineString([(2, -50.5 * 4), (511.5 * 4, -50.5 * 4)])
    r, *_ = paa_veien(skriv, [(linje, {"highway": "tertiary"})], g)
    assert r.trinn == 1 and r.hel == 1
    assert 0.2 < r.bratt < 0.35


def test_en_bro_uten_dekke_blir_funnet(skriv):
    g = lagene()
    g["surf"][50] = B["gravel"]
    g["ground"][:, 200:300], g["water"][:, 200:300], g["surf"][:, 200:300] = 30, HAV, B["sand"]
    q = lambda a, b: LineString([((a + 0.5) * 4, -50.5 * 4), ((b + 0.5) * 4, -50.5 * 4)])
    linjer = [(q(10, 199), {"highway": "service"}), (q(199, 300), {"highway": "service", "bro": [80, 80]})]
    dekke = [(x, Y + 5, 50, "gravel") for x in range(199, 301)]
    r, *_ = paa_veien(skriv, linjer, g, *dekke)
    assert (r.broer, r.hele_broer, r.ende.tolist()) == (1, 1, [5]), "dekket er fem blokker over veien"
    r, *_ = paa_veien(skriv, linjer, g, *(d for d in dekke if d[0] != 250))
    assert (r.broer, r.hele_broer) == (1, 0)


def test_hus_maales_mot_punkter_og_grunnflater():
    skraa = affinity.rotate(box(100, 100, 120, 108), 30)
    x, z = (v.ravel() for v in np.meshgrid(np.arange(80, 140), np.arange(80, 130)))
    from shapely import contains_xy

    inne = contains_xy(skraa, x + 0.5, z + 0.5)
    h = bygninger.finn(np.concatenate([np.stack([x[inne], z[inne]], 1), [[200, 200], [201, 200]]]).astype(np.int32))
    assert h.antall == 2
    d = bygninger.avstander(np.array([[110.0, 104.0], [201.5, 200.5], [205.0, 200.5]]), h, 4)
    assert d.tolist() == [0, 0, 12], "tre blokker fra veggen, og 4 meter per blokk"
    f = bygninger.mot_flater([skraa, affinity.rotate(skraa, 90), box(300, 300, 310, 304)], h, 4)
    assert f.dekket[0] > 0.95 and f.dekket[2] == 0 and np.isnan(f.forhold[2])
    assert f.forhold[0] == pytest.approx(1, abs=0.1) and f.vinkel[0] < 5 and f.vinkel[1] > 85


def test_dyr_leses_og_feilplasserte_blir_funnet(skriv, tmp_path):
    import random

    r = random.Random(1)
    g = lagene()
    g["ground"][0:64, 0:64], g["water"][0:64, 0:64] = 30, HAV
    fil = skriv(g, (100, Y + 1, 100, "birch_leaves"))
    dyrene = {
        "god": modeller.animal("sheep", (200.5, Y + 1.2, 200.5), r),
        "i tre": modeller.animal("sheep", (100.5, Y + 1.2, 100.5), r),
        "i lufta": modeller.animal("rabbit", (210.5, Y + 3, 200.5), r),
        "i sjøen": modeller.animal("sheep", (20.5, HAV - 1, 20.5), r),
        "fisk": modeller.animal("cod", (20.5, HAV - 3, 20.5), r),
        "på land": modeller.animal("cod", (300.5, Y + 1, 20.5), r),
        "gris": modeller.animal("pig", (300.5, Y + 1, 20.5), r),
    }
    rein = modeller.entities("rein", (220.3, Y - 1, 220.7), 10, ["rs_liv", "rs_rein"], r)
    assert len(rein) > 5
    write_entities(tmp_path, [*dyrene.values(), *rein], 3955)
    alle = dyr.les(tmp_path)
    assert sorted(s for s, _ in alle) == ["cod", "cod", "rabbit", "rein", "sheep", "sheep", "sheep"]
    d = maaling.maal(maaling.Oppgave(fil, 0, 0, HAV, punkter=dyr.blokkene(alle)))
    svar = {(s, p[0]): dyr.feilplassert(s, q) for (s, p), q in zip(alle, d.punkter)}
    assert svar == {
        ("sheep", 200): "", ("sheep", 100): "inne i noe", ("sheep", 20): "i vann", ("rabbit", 210): "i løse lufta",
        ("cod", 20): "", ("cod", 300): "ikke i vann", ("rein", 220): "inne i noe",
    }  # fmt: skip


def test_traer_paa_feil_sted_telles(skriv):
    g = lagene()
    g["water"][5, 5], g["ground"][5, 5] = Y, Y - 1
    g["ground"][:, 256:] = Y + 1  # i skråningen havner løvet på nabotreet nede i bakken
    d = maaling.maal(
        maaling.Oppgave(
            skriv(
                g,
                (5, Y + 1, 5, "birch_log"),
                (20, Y + 1, 20, "white_concrete"), (20, Y + 2, 20, "birch_leaves"), (20, Y + 3, 20, "deepslate_tiles"),
                (30, Y + 1, 30, "white_concrete"), (30, Y + 2, 30, "deepslate_tiles"), (30, Y + 3, 30, "birch_leaves"),
                (255, Y + 1, 100, "birch_log"), (256, Y + 1, 100, "birch_leaves"),
            ),
            0, 0, HAV,
        )
    )  # fmt: skip
    assert d.trær == dict(stammer=2, stamme_i_hus=0, stamme_i_vann=1, lov_i_hus=1, lov_i_bakken=1, land=512 * 512 - 1)


def test_hus_med_vann_paa_alle_kanter_blir_funnet(skriv):
    g = lagene()
    g["water"][100:140, 100:140], g["ground"][100:140, 100:140] = Y, Y - 2
    hus = [
        (x + a, Y + 1, z + b, "white_concrete")
        for x, z in ((110, 110), (200, 200), (138, 120))
        for a in (0, 1)
        for b in (0, 1)
    ]
    for x, _, z, _ in hus:
        g["water"][z, x], g["ground"][z, x] = NOWATER, Y
    d = maaling.maal(maaling.Oppgave(skriv(g, *hus), 0, 0, HAV))
    h = bygninger.finn(d.hus[:, :2])
    m = bygninger.i_vann(h, d.hus[:, 2])
    assert [tuple(h.xz[h.nr == i].min(0)) for i in np.flatnonzero(m)] == [(110, 110)], "det tredje huset har land i øst"


def test_skjoter_maales_i_hver_retning():
    b = np.full((400, 400), 50, np.int16)
    b[200:] += 3  # et trinn på skjøten som går øst–vest
    alt = np.ones(b.shape, bool)
    assert terreng.skjoter(b, alt, 200, 0) == terreng.Skjot(1, 3.0, 0.0)
    assert terreng.skjoter(b, alt, 200, 1) == terreng.Skjot(1, 0.0, 0.0)
    assert terreng.skjoter(b, alt, 400, 1).antall == 0


def test_vann_som_ikke_er_i_kartet_blir_funnet():
    v = np.full((300, 300), NOWATER, np.int16)
    v[:, 250:] = HAV
    v[10:30, 10:30] = v[100:120, 100:110] = v[200:203, 200:203] = 70  # 25 600, 12 800 og 576 m²
    v[50, 0:200] = 70  # en bekk
    kart = np.zeros(v.shape, np.uint8)
    kart[12:28, 12:28] = 1
    assert terreng.ukjente_vann(v, kart, HAV, 4) == [(12800, 210, 220)]


def test_kaier_og_stopp_maales():
    sjo = np.zeros((300, 300), bool)
    sjo[:, 100:] = True  # kysten er ved x=200, og havet er østover
    til_land = terreng.Kyst(sjo, 4)
    assert til_land(np.array([200, 202, 100]), np.array([300, 300, 300])).tolist() == [0, 8, 400]
    kai = [(x, 100, x == 201) for x in range(201, 211)] + [(x, 300, False) for x in range(250, 255)]
    k = sjoen.kaiene(np.array(kai, np.int32), til_land)
    assert k.fast.tolist() == [True, False] and k.til_land.tolist() == [0, 25 * 8]
    lengde, bredde = modeller.storrelse("hurtigbat")
    ved_kai = 211 + bredde / 2 + 2  # båten ligger langs z, to blokker fra enden av kaia
    p = np.array(
        [[ved_kai, 100, 0]] * 40
        + [[ved_kai + 5 * i, 100 + 3 * i, 0] for i in range(1, 60)]
        + [[ved_kai + 295, 277, 0]] * 5
    )
    rute = dict(navn="Ruta", stopp=[["Kaia", ved_kai, 100], ["Fjorden", ved_kai + 295, 277]])
    a, b = sjoen.stoppene(rute, "hurtigbat", p, k, til_land, 4)
    assert (a.navn, a.ved, a.kai_til_land) == ("Kaia", 0, 0) and 8 <= a.til_kai <= 14
    assert b.til_kai > 500 and b.til_land > 1000


def test_reserven_faar_bare_det_som_mangler():
    class Kilde:
        def __init__(self, navn, a):
            self.kilde, self.a = type("K", (), {"navn": navn}), a

    hull = np.ones((10, 10))
    hull[:, 6:] = np.nan
    fin = np.ones((10, 10))
    valg = lambda *k: type("V", (), {"kilder": lambda self, lag: list(k)})()
    maske = np.zeros((10, 10), bool)
    maske[:, 5:] = True
    svar = dekning.raster(
        valg(Kilde("a", hull), Kilde("b", fin), Kilde("c", fin)), "bilde", lambda k: np.isfinite(k.a), maske, "landet"
    )
    assert [(q.kilde, q.nr, q.andel) for q in svar] == [("a", 0, 0.2), ("b", 1, 0.8)]
    assert (
        len(
            dekning.raster(
                valg(Kilde("b", fin), Kilde("a", hull)), "bilde", lambda k: np.isfinite(k.a), maske, "landet"
            )
        )
        == 1
    )


def test_en_bekk_som_slutter_i_kartet_er_ikke_en_feil():
    """I en by går bekkene i rør. Kartet viser hvor. En bekk med et brudd midt i er fortsatt en feil."""
    hoyde = lambda x, z: 500 - z
    oppe, nede, brutt = [(100, 100), (100, 300)], [(100, 400), (100, 300)], [(300, 100), (300, 480)]
    slutter = vannlop.ender_i_kartet([np.array(q) for q in (oppe, nede, brutt)], hoyde)
    assert sorted(map(tuple, slutter.tolist())) == [(100, 400), (300, 480)], "den øverste går over i den neste"
    b, v = np.full((512, 512), 60, np.int16), np.full((512, 512), NOWATER, np.int16)
    v[100:401, 100], v[100:240, 300] = 61, 61  # den andre mangler det siste stykket
    ruter = {(0, 0): vannlop.flatene(flaten(b, v), HAV)}
    svar = vannlop.folg(ruter, 1, 1, slutter=slutter)
    assert svar.i_kartet == [(301, 100, 100, False)] and svar.ender == [(140, 300, 100, False)]
    assert (svar.stopper, svar.celler) == (140, 441) and len(vannlop.folg(ruter, 1, 1).ender) == 2
