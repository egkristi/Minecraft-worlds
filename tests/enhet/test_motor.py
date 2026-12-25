# SPDX-License-Identifier: Apache-2.0
"""Reglene i motoren, prøvd på små landskap der svaret er kjent."""

from types import SimpleNamespace

import numpy as np
import pytest
from shapely.geometry import LineString, box

from minecraft_worlds.minecraft.blokker import B
from minecraft_worlds.motor import bygninger, overflate, terreng, vann, vegetasjon, veier
from minecraft_worlds.motor.kartlag import Kartlag
from minecraft_worlds.motor.landskap import NOWATER, Landskap
from minecraft_worlds.motor.omrade import Regler
from minecraft_worlds.motor.rangering import Terskler
from minecraft_worlds.motor.rutenett import Grid

G = Grid(0, 0, 200, 200, 4, "+proj=tmerc")


def firkant(x0, z0, x1, z1):
    """En flate i meter fra blokkene (x0, z0) til (x1, z1)."""
    return box(x0 * 4, -z1 * 4, x1 * 4, -z0 * 4)


def felt(*firkanter):
    m = np.zeros(G.shape, bool)
    for x0, z0, x1, z1 in firkanter:
        m[z0:z1, x0:x1] = True
    return m


FINNMARK = Regler(hoyeste_tre_m=16, tregrense_moh=420, fjell_fra_moh=250, sno_fra_moh=200)


def flatt(*veiene, hoyde=60, regler=FINNMARK):
    """Et flatt landskap med en bekk i kolonne 100, som har gravd seg to blokker ned i rad 100 og nedover."""
    kart = Kartlag()
    kart.line = [(LineString([(x * 4 + 2, -z * 4 - 2) for x, z in p]), t) for p, t in veiene]
    omr, valg = SimpleNamespace(hav=44, regler=regler), SimpleNamespace(hoydefaktor=1)
    L = Landskap(G, kart, omr, valg, Terskler(), np.random.default_rng(1))
    L.land, L.lake, L.see = np.ones(G.shape, bool), np.zeros(G.shape, bool), np.zeros(G.shape, bool)
    L.riv = felt((100, 0, 101, 200))
    L.h, L.d = np.full(G.shape, 64.0, np.float32), np.zeros(G.shape, np.float32)
    L.ground, L.water = np.full(G.shape, hoyde, np.int16), np.full(G.shape, NOWATER, np.int16)
    L.over_bekk = np.where(L.riv, L.ground, NOWATER)
    L.water[:100, 100], L.water[100:, 100] = hoyde, hoyde - 2
    L.ground[L.riv] = L.water[L.riv] - 1
    L.surf = np.full(G.shape, B["grass_block"], np.uint8)
    L.fall = np.where(L.riv, 1, 0).astype(np.uint8)
    return L


def blokkene(L):
    navn = {int(v): k for k, v in B.items()}
    return {(int(x), int(y), int(z)): navn[int(b)] for o in L.objekter for x, y, z, b in o}


def test_veien_gaar_over_en_bekk():
    vei = lambda z, slag, **t: ([(50, z), (150, z)], {"highway": slag, **t})
    L = flatt(vei(20, "path"), vei(40, "service"), vei(60, "primary"), vei(120, "service"))
    veier.veier(L)
    ut = blokkene(L)
    assert {k: v for k, v in ut.items() if k[2] in (20, 40, 60, 120)} == {
        (100, 60, 20): "grusklopp",
        (100, 60, 40): "grusklopp",
        (100, 60, 60): "asfaltklopp",
        (100, 60, 120): "gravel",  # bekken har gravd seg ned, og veien fortsetter i samme høyde over den
    }
    assert L.fall[40, 100] == 0 and L.fall[45, 100] == 1, "fossen renner ikke over veien"
    assert (L.water[:, 100] > L.ground[:, 100]).all(), "bekken er hel"
    assert L.vei[40, 50:150].all() and L.sti[20, 50:150].all() and not L.sti[40].any()


def test_hus_flyttes_av_veien_og_ut_av_bekken():
    L = flatt(([(20, 80), (180, 80)], {"highway": "service"}))
    L.kart.poly["building"] = [
        firkant(30, 79, 33, 82),  # på veien
        firkant(99, 20, 102, 23),  # i bekken
        firkant(60, 60, 63, 63),  # står fritt
        firkant(120, 65, 135, 95),  # 7200 m², med veien tvers gjennom
    ]
    L.kart.hustype = ["bolig", "hytte", "bolig", "storbygg"]
    veier.veier(L)
    L.kart.poly["building"].insert(0, firkant(-60, 20, -57, 23))  # utenfor rutenettet
    L.kart.hustype.insert(0, "bolig")
    assert bygninger.hus(L) == 4 and L.bygde_hus == [1, 2, 3, 4], "bare hus som er bygget, telles"
    assert not (L.hus & (L.vei | L.riv)).any()
    assert L.hus[60:63, 60:63].all(), "det som står fritt, flyttes ikke"
    fra, bekk = L.hus[70:90, 25:40], L.hus[15:28, 95:107]
    assert fra.sum() == 9 and bekk.sum() == 9, "husene er like store"
    r, k = np.nonzero(bekk)
    assert abs(k.mean() + 95 - 100) <= 2 and r.mean() + 15 == 21, "bare så langt som det må"
    assert L.hus[65:95, 120:135].sum() == 30 * 15 - 15, "veien går gjennom det store bygget"
    assert (L.water[:, 100] > L.ground[:, 100]).all()


def test_et_hus_uten_ledig_plass_blir_staaende():
    fp = np.ones((2, 2), bool)
    tomt, stengt = np.zeros((20, 20), bool), np.ones((20, 20), bool)
    z, x, igjen = bygninger.ledig_plass(fp, 9, 9, stengt, tomt, tomt, 2)
    assert (z, x) == (9, 9) and igjen.all()


def skog(L, hoyder, skogen):
    """Gjør landskapet til bart land med trær der hoyder er over null. skogen er der kartet eller laserdataene har skog."""
    L.riv[:], L.water[:] = False, NOWATER
    for k in ("veg", "beach", "aker"):
        setattr(L, k, np.zeros(G.shape, bool))
    L.wood = skogen
    L.slope, L.green, L.blob, L.grense = *(np.zeros(G.shape, np.float32) for _ in range(3)), (0.0, 1.0)
    L.chm = hoyder.astype(np.float32)
    L.hus, L.sti, L.vei, L.occupied = (np.zeros(G.shape, bool) for _ in range(4))
    L.objekter.clear()
    vegetasjon.vegetasjon(L)
    x, y, z, b = np.concatenate(L.objekter or [np.zeros((0, 4), int)]).T
    navn = {int(v): k for k, v in B.items()}
    ut = {}
    for a, c, d, e in zip(x, y, z, b):
        ut.setdefault((int(a), int(d)), []).append((int(c) - 60, navn[int(e)]))
    return ut


@pytest.mark.parametrize(("regler", "ventet"), [(FINNMARK, {10}), (Regler(), {10, 50})])
def test_hoye_traer_staar_i_skogen_men_en_mast_er_ikke_et_tre(regler, ventet):
    """I Nordmarka er 39,7 % av tretoppene over 16 m. Grensen fra Finnmark tok dem bort."""
    L = flatt(regler=regler)
    L.over_tregrensen = np.zeros(G.shape, bool)
    h = np.zeros(G.shape)
    h[50, [10, 50, 90, 130]] = (
        12,
        28,
        60,
        30,
    )  # et vanlig tre, en høy gran, en målefeil i skogen, og en mast på et jorde
    ut = skog(L, h, felt((0, 0, 110, 200)))
    assert {x for (x, _), q in ut.items() if (1, "birch_log") in q} == ventet


def test_en_hoy_gran_har_krone_nedover_stammen():
    L = flatt(regler=Regler(treslag="gran"))
    L.over_tregrensen = np.zeros(G.shape, bool)
    h = np.zeros(G.shape)
    h[50, 50] = 30
    ut = skog(L, h, felt((0, 0, 200, 200)))
    stamme, ved = ut[50, 50], [q for d in ((49, 50), (51, 50), (50, 49), (50, 51)) for q in ut.get(d, [])]
    assert [y for y, navn in stamme if navn == "spruce_log"] == [1, 2, 3, 4, 5, 6], "30 m i 1:4, der laseren ser toppen"
    assert {navn for _, navn in ved} == {"spruce_leaves"} and min(y for y, _ in ved) <= 3 < max(y for y, _ in ved)


def fargene(L, gront, hvitt):
    """Et satellittbilde der noe er grønt, noe hvitt og resten grått."""
    bilde = np.full((3, *G.shape), 110, np.uint8)
    bilde += L.rng.integers(0, 6, bilde.shape, np.uint8)
    bilde[:, gront] = np.array([60, 120, 50], np.uint8)[:, None] + L.rng.integers(0, 6, (3, int(gront.sum())), np.uint8)
    bilde[:, hvitt] = 240
    return bilde


@pytest.mark.parametrize(("regler", "fjell"), [(Regler(), 1000), (FINNMARK, 250)])
def test_fjellet_begynner_der_det_slutter_aa_vaere_gront(regler, fjell):
    """Bøverdalen i Lom har skog til rundt 1000 m. Med grensene fra Finnmark ble det 0 trær, og hvite tak ble snø."""
    L = flatt(regler=regler)
    L.lake, L.h = np.zeros(G.shape, bool), np.repeat(np.linspace(600, 1200, 200, dtype=np.float32)[:, None], 200, 1)
    L.chm = np.zeros(G.shape, np.float32)
    L.chm[50:130, 20:120:2] = 8  # skog fra 750 til 1000 m
    L.chm[[180, 20], 180] = 3  # en stein i fjellet, og et enslig tre i dalen
    tak = felt((160, 40, 164, 44))
    fonn = felt((40, 170, 60, 190))
    overflate.dekke(L, fargene(L, L.h < 1000, tak | fonn))
    assert L.fjell == pytest.approx(fjell, abs=50)
    norge = regler == Regler()
    assert L.snow[fonn].all() and bool(L.snow[tak].any()) != norge, "hvitt i dalen er et tak"
    ut = skog(L, L.chm, L.wood)
    stammer = {z for (_, z), q in ut.items() if (1, "birch_log") in q}
    assert (stammer >= {20, 80} and 180 not in stammer) if norge else not stammer


def test_fjellgrensen_lavt_i_nord_og_uten_fjell():
    h = np.repeat(np.arange(0, 600, dtype=np.float32), 50)
    assert overflate.fjellgrensen(h < 320, h) == 300, "halve båndet fra 300 til 350 er ikke grønt nok"
    assert overflate.fjellgrensen(h < 0, h) == overflate.LAVEST_FJELL_M, "et bart skjær er ikke fjell"
    assert overflate.fjellgrensen(h < 900, h) == 600 and overflate.fjellgrensen(h[:0] > 0, h[:0]) == 200


def test_traer_staar_ikke_paa_stien_og_loev_ikke_i_bakken():
    L = flatt(([(20, 40), (90, 40)], {"highway": "path"}))
    L.ground[:, 50:] += 4  # en skrent, 16 m
    L.ground[:, 100], L.riv[:] = L.ground[:, 99], False
    L.water[:] = NOWATER
    veier.veier(L)
    L.hus = felt((30, 60, 34, 64))
    for k in ("veg", "wood"):
        setattr(L, k, np.ones(G.shape, bool))
    L.beach, L.aker, L.over_tregrensen = (np.zeros(G.shape, bool) for _ in range(3))
    L.slope, L.green, L.blob, L.grense = *(np.zeros(G.shape, np.float32) for _ in range(3)), (0.0, 1.0)
    L.occupied |= L.hus
    L.chm = np.where(np.add.outer(np.arange(200), 2 * np.arange(200)) % 5 == 0, 14, 1.5).astype(np.float32)  # tett skog
    L.objekter.clear()
    assert vegetasjon.vegetasjon(L) > 2000
    x, y, z, b = np.concatenate(L.objekter).T
    lov, stamme = b == B["birch_leaves"], b == B["birch_log"]
    assert not (stamme & L.sti[z, x]).any() and (lov & L.sti[z, x]).sum() > 0, "løvet får henge over stien"
    assert (y[lov & L.sti[z, x]] > L.ground[z, x][lov & L.sti[z, x]] + 2).all(), "det er plass til å gå under det"
    assert (y[lov] > L.ground[z, x][lov]).all(), "skrenten er hel"
    assert not (lov & L.hus[z, x]).any()


def test_en_flat_tomt_under_et_hoyt_bygg_er_ikke_vann():
    a = 20 + np.add.outer(np.arange(60), np.arange(60)) * 0.05
    a[10:25, 10:25] = a[35:50, 35:50] = 22  # helt flatt under bygget og på vannet
    c = np.zeros(a.shape)
    c[10:25, 10:25] = 9
    fl = terreng._flatt(a, c, 5, terreng.FLAT) > 0
    assert fl[42, 42] and not fl[8:27, 8:27].any()
    assert (terreng._flatt(a, None, 5, terreng.FLAT) > 0)[17, 17], "uten overflatemodell vet vi det ikke"


def test_flate_tomter_i_byer_er_ikke_vann():
    kart = Kartlag()
    kart.poly["building"] = [firkant(30, 30, 40, 50)]
    kart.line = [
        (LineString([(0, -80 * 4), (800, -80 * 4)]), {"highway": "service"}),
        (LineString([(0, -150 * 4), (800, -150 * 4)]), {"highway": "primary", "bro": [5, 5]}),
        (LineString([(0, -180 * 4), (800, -180 * 4)]), {"highway": "path"}),
    ]
    kart.poly["idrettsplass"] = [firkant(170, 20, 190, 45)]
    tort = vann.bygd(kart, G)
    assert tort[30, 180], "en fotballbane er like flat som et vann"
    assert tort[40, 35] and tort[80, 100], "hus og bilvei"
    assert not tort[150, 100] and not tort[180, 100], "under en bro og på en sti kan det være vann"
    tomt, kjent, tjern = (40, 28, 60, 52), (50, 82, 90, 100), (100, 140, 150, 190)
    kartlagt = felt((60, 90, 70, 95))
    ut = vann.uten_tomter(felt(tomt, kjent, tjern) & ~tort, kartlagt, tort)
    assert not ut[28:52, 40:60].any(), "ligger inntil huset"
    assert ut[90, 60], "vannet er i kartet, selv om veien går langs det"
    assert ut[160, 120], "ingen hus eller veier i nærheten"


def test_flate_jorder_er_ikke_vann():
    """Ved Alta ble 18 hektar jorde til et vann, med en sti under. N50 har alle vann over 5000 m²."""
    steder = {
        "jorde": (10, 10, 60, 40), "lite jorde": (70, 10, 80, 20), "myr": (10, 60, 40, 80), "tjern i myra": (60, 60, 70, 70),
        "kjent": (100, 10, 130, 30), "mørkt og ukjent": (100, 60, 120, 80), "grus": (150, 60, 170, 80),
    }  # fmt: skip
    f = {navn: felt(q) for navn, q in steder.items()}
    lys = np.where(f["mørkt og ukjent"] | f["kjent"], 37, 90).astype(np.float32)
    dyrket, myr = felt((5, 5, 90, 45)), felt((5, 55, 90, 90))
    ut = vann.uten_jorder(np.any(list(f.values()), 0), felt((110, 15, 120, 20)), dyrket, myr, lys, 4)
    assert {navn for navn, m in f.items() if ut[m].all()} == {"tjern i myra", "kjent", "mørkt og ukjent"}
    assert not any(ut[f[navn]].any() for navn in ("jorde", "lite jorde", "myr", "grus"))


@pytest.mark.parametrize("lengde, igjen", [(4, True), (30, False)])
def test_et_tjern_ved_en_hytte_beholdes(lengde, igjen):
    tjern = felt((50, 50, 80, 80))
    ut = vann.uten_tomter(tjern, felt(), felt((40, 50, 50, 50 + lengde)))
    assert ut.any() == igjen
