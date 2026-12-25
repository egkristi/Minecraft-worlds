# SPDX-License-Identifier: Apache-2.0
"""Dyr, båter, ruter og reisemål."""

from pathlib import Path

import numpy as np
import pytest

from minecraft_worlds.konfigurasjon import Konfigurasjonsfeil, les_oppsett
from minecraft_worlds.konfigurasjon.skjema import validator
from minecraft_worlds.liv import anlop, modeller, plassering, ruter
from minecraft_worlds.liv.definisjon import Innhold
from minecraft_worlds.liv.seilas import skrog
from minecraft_worlds.minecraft.blokker import B
from minecraft_worlds.motor.landskap import NOWATER
from minecraft_worlds.motor.rutenett import Grid, til_lokal
from oppdiktet import STED

ROT = Path(__file__).resolve().parents[2]


def test_en_rute_uten_linjer_i_kartet_gaar_rett():
    assert ruter.korteste(ruter.nett([]), (0, 0), (900, 300)).tolist() == [[0, 0], [900, 300]]


def test_ruter_gaar_utenom_land():
    g, w = np.full((600, 600), 30, np.int16), np.full((600, 600), 44, np.int16)
    g[200:400, 280:320] = 60
    w[200:400, 280:320] = NOWATER
    s = ruter.Sjokart(g, w, 44)
    e = s.seil([(300, 600), (900, 600)])
    plan, T, _ = ruter.tidsplan([e], 1.9, s)
    q = np.array([ruter.stilling(plan, t)[:2] for t in range(T)] * 2)
    assert s.ok(*q.T).all() and np.hypot(*np.diff(q, axis=0).T).max() < 3


def test_hjoerner_kuttes_ikke_over_et_nes():
    """Endene av et kutt kan ligge i vann på hver sin side av et smalt nes. Da må hele kuttet kontrolleres."""
    g, w = np.full((300, 300), 30, np.int16), np.full((300, 300), 44, np.int16)
    g[:136, 146:154], w[:136, 146:154] = 60, NOWATER
    s = ruter.Sjokart(g, w, 44)
    p = s.glatt(np.array([(100.0, 100.0), (300.0, 300.0), (500.0, 100.0)]))
    n = np.linspace(0, 1, 400)[:, None]
    linje = np.concatenate([a + (b - a) * n for a, b in zip(p, p[1:])])
    assert s.ok(*linje.T).all(), "linja går over neset"
    assert len(p) > 3, "hjørnet skal fortsatt rundes av"


def havn(med_kai: bool):
    """En rett strand i øst med langgrunt vann, og kanskje en kai som stikker ut. Gir lagene, kaia og sjøkartet."""
    g, w = np.full((600, 600), 30, np.int16), np.full((600, 600), 44, np.int16)
    g[:, 480:500] = 43  # for grunt for ruteplanleggeren, men ikke for båten
    g[:, 500:], w[:, 500:] = 45, NOWATER
    kai = np.zeros((600, 600), bool)
    kai[300:302, 490 if med_kai else 600 : 500] = True
    kai[320, 300:310] = True  # en flytebrygge ute i havet, som ingen kommer i land fra
    stengt = kai.reshape(150, 4, 150, 4).any((1, 3))
    return anlop.Havn(g, w, 44, kai), ruter.Sjokart(g, w, 44, 8, stengt)


@pytest.mark.parametrize("med_kai", [True, False])
def test_baaten_legger_til_der_du_kommer_i_land(med_kai):
    h, s = havn(med_kai)
    mal = modeller.storrelse("hurtigbat")
    k = h.finn(990, 610, 150, *mal, lambda x, z: s.ok(x, z, 1.8))
    assert k is not None and k.kai is med_kai
    ende = (200.0, 300.0)
    e = s.seil([ende, k.fra])
    e[-1] = k.fra
    plan, T, avganger = ruter.tidsplan([e], 1.9, s, anlop=[None, k])
    q = np.array([ruter.stilling(plan, t) for t in range(T)])
    skroget = skrog(q, *mal)
    i, j = (skroget[..., 1] // 2).astype(int), (skroget[..., 0] // 2).astype(int)
    assert (h.water[i, j] == 44).all() and not h.kai[i, j].any(), "skroget er over sjø hele veien"
    ved = np.flatnonzero(np.hypot(q[:, 0] - k.x, q[:, 1] - k.z) < 0.1)
    assert ruter.STOPP <= len(ved) == ved[-1] - ved[0] + 1, "den ligger stille ved kaia"
    t = ved[len(ved) // 2]
    land = np.argwhere(h.kai[:, 480:] if med_kai else h.water[:, 480:] == NOWATER) * 2 + (1, 961)
    assert min(np.hypot(*(land - p[::-1]).T).min() for p in skroget[t]) < 4, "du kan gå om bord"
    i_land = (int(k.i_land[1] // 2), int(k.i_land[0] // 2))
    assert (h.kai if med_kai else h.water == NOWATER)[i_land], "der du går i land, er det kai eller strand"
    assert np.hypot(*(skroget[t] - k.i_land).T).min() < 4
    assert [q[1:3] for q in avganger] == [(0, 1), (1, 0)] and avganger[0][3] == ved[0], (
        "den er framme når den ligger stille"
    )
    ut = [b for b in plan if b[4] < 0]
    assert ut and avganger[1][0] <= ut[0][0] <= avganger[1][0] + 1, "den rygger ut igjen"
    assert np.hypot(*np.diff(q[:, :2], axis=0).T).max() < 3


def test_to_ruter_ligger_ikke_oppaa_hverandre():
    h, s = havn(True)
    finn = lambda opptatt: h.finn(
        990, 610, 150, *modeller.storrelse("hurtigbat"), lambda x, z: s.ok(x, z, 1.8), opptatt
    )
    a = finn([])
    b = finn([(a.x, a.z)])
    assert np.hypot(a.x - b.x, a.z - b.z) > modeller.storrelse("hurtigbat")[0]


def test_reisemaal_finnes_paa_stedsnummeret():
    """Flere steder kan ha samme navn, så nummeret avgjør. Et sted som ikke finnes, stopper byggingen."""
    P = plassering.Plass(*verden())
    names = [(400.0, -400.0, {"id": 1, "kind": "Grend"}), (800.0, -400.0, {"id": 2, "kind": "Grend"})]
    steder = [{"navn": "Bygda", "stedsnummer": 2}]
    assert [q[:2] for q in plassering.reisemal(P, names, steder, [])] == [("Bygda", 200)]
    with pytest.raises(RuntimeError, match="stedsnavnregisteret: Kaien"):
        plassering.reisemal(P, names, [{"navn": "Kaien", "stedsnummer": 3}], [])


def verden():
    """En øy midt i 4 x 4 km dyp sjø, i halv oppløsning som i en ferdig verden."""
    g = Grid(0, 0, 1024, 1024, 4.0, STED.proj)
    ground, water = np.full((512, 512), 10, np.int16), np.full((512, 512), 62, np.int16)
    ground[230:280, 230:280], water[230:280, 230:280] = 100, NOWATER
    surf = np.full((512, 512), B["grass_block"], np.uint8)
    return g, {"ground": ground, "water": water, "surf": surf, "vekt": np.ones((512, 512), bool)}, 62


def innhold(**liv):
    lon, lat = til_lokal(STED.proj).transform(2048, -2048, direction="INVERSE")
    return Innhold({"midten": [(lat, lon, 1900)]}, liv, (), {}, {})


def test_livet_kommer_fra_definisjonen():
    g, ov, hav = verden()
    uten = plassering.befolk(g, ov, hav, [], [], innhold())
    assert uten[0] == [] and uten[1] == {}, "uten definisjon skal ingenting settes ut"
    inn = innhold(
        hvaler=[{"art": "knolhval", "omrade": "midten", "antall": 2}],
        bater=[
            {"modell": "seilbat", "omrade": "midten", "antall": 1}
            | {"klaring_blokker": 16, "fart": 1.1, "strekning_blokker": 200}
        ],
    )
    E, antall, kart, *_ = plassering.befolk(g, ov, hav, [], [], inn)
    assert antall == {"knolhval": 2, "seilbat": 1} and [q[0] for q in kart] == ["Knølhval", "Knølhval", "Seilbåt"]
    assert any("rs_fart2" in e.get("Tags", []) for e in E)
    assert plassering.befolk(g, ov, hav, [], [], inn)[0] == E, "samme definisjon skal gi samme liv"


# ---------------------------------------------------------------- filene
@pytest.fixture
def prosjekt(tmp_path):
    (tmp_path / "configuration.yaml").write_text((ROT / "configuration.yaml").read_text("utf8"), encoding="utf8")
    m = tmp_path / "verdener/a"
    m.mkdir(parents=True)

    def lag(nokkel, innhold):
        (m / "f.yaml").write_text("skjema: 1\n" + innhold, encoding="utf8")
        (m / "verden.yaml").write_text(
            f"skjema: 1\nnavn: A\n{nokkel}: f.yaml\n"
            "utsnitt: {type: ramme, senter: {lat: 58, lon: 8}, ramme_m: {vest: -9, ost: 9, sor: -9, nord: 9}}\n",
            encoding="utf8",
        )
        return Innhold.fra(les_oppsett(tmp_path / "configuration.yaml", "a"))

    return lag


@pytest.mark.parametrize(
    ("nokkel", "innhold", "ventet"),
    [
        ("liv", "niser: [{omrade: fjorden, grupper: 2}]\n", "niser[0].omrade er «fjorden», som ikke er definert"),
        ("liv", "niser: [{omrade: fjorden}]\n", "verdener/a/f.yaml, linje 2: «niser[0].grupper» mangler"),
        ("liv", "hvalar: []\n", "ukjent nøkkel «hvalar». Mente du «hvaler»?"),
        ("batruter", "stopp: {}\nruter: []\nfart: 2\n", "linje 4: ukjent nøkkel «fart»"),
        (
            "batruter",
            "stopp:\n  a: {navn: A, lat: 58, lon: 8}\n"
            "ruter: [{navn: R, modell: ferge, fart: 1, antall: 1, stopp: [a, b]}]\n",
            "ruter[0].stopp er «b», som ikke er definert. Du kan bruke a.",
        ),
        ("reisemal", "steder: [{navn: A}]\n", "«steder[0].stedsnummer» mangler"),
        ("tekster", "reisebok: [{overskrift: A}]\n", "«reisebok[0].tekst» mangler"),
    ],
)
def test_feil_stopper_foer_byggingen(prosjekt, nokkel, innhold, ventet):
    with pytest.raises(Konfigurasjonsfeil) as e:
        prosjekt(nokkel, innhold)
    assert ventet in str(e.value)


def test_modellene_i_skjemaene_finnes():
    liv, rute = (validator(n).schema["properties"] for n in ("liv", "ruter"))
    navn = [
        *liv["hvaler"]["items"]["properties"]["art"]["enum"],
        *liv["bater"]["items"]["properties"]["modell"]["enum"],
        *rute["ruter"]["items"]["properties"]["modell"]["enum"],
    ]
    assert set(navn) <= set(modeller.MODELS)
    assert liv["bater"]["items"]["properties"]["fart"]["enum"] == list(plassering.FARTSKLASSE)


@pytest.mark.parametrize("navn", sorted(p.parent.name for p in (ROT / "verdener").glob("*/verden.yaml")))
def test_innholdet_i_repoet_er_gyldig(navn):
    inn = Innhold.fra(les_oppsett(ROT / "configuration.yaml", navn))
    numre = [q["stedsnummer"] for q in inn.reisemal.get("steder", [])]
    assert len(set(numre)) == len(numre)
    kjente = {*plassering.NAVN.values(), "Spekkhoggere", "Niser", "Reinflokk", "Sel"}
    merker = {
        q for q in inn.reisemal.get("liv", []) if not (inn.liv.get("oppdrett") and q.startswith("Oppdrettsanlegg "))
    }
    assert merker <= kjente | {q.navn for q in inn.ruter}
