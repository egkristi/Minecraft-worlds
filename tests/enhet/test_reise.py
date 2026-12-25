# SPDX-License-Identifier: Apache-2.0
"""Reiseplanleggeren i nettkartet: at tidene er de båtene i datapakken følger. Kjører docs/kart/kartlogikk.js i Node."""

import json
from itertools import permutations

import numpy as np
import pytest

from kartjs import DOCS, js
from minecraft_worlds.kart import nettkart
from minecraft_worlds.konfigurasjon import les_oppsett
from minecraft_worlds.liv import datapakke, rutebat, ruter
from minecraft_worlds.liv.seilas import seilas

HAV, N = 44, 1280  # blokker på hver side av kartet
STEDER = {"Vest": (200, 300), "Midt": (700, 340), "Øst": (900, 900), "Sør": (240, 1000), "Alene": (1100, 200), "Ensom": (1200, 600)}  # fmt: skip
LINJER = [("Første", 2, ["Vest", "Midt", "Øst"]), ("Andre", 1, ["Sør", "Midt"]), ("Tredje", 1, ["Alene", "Ensom"])]


@pytest.fixture(scope="module")
def nettet(tmp_path_factory):
    """Tre ruter i åpent hav, der to møtes. Gir kartdataene, og hvor hver båt er på hvert steg, lest fra datapakken."""
    mappe = tmp_path_factory.mktemp("reise")
    g, w = np.full((N // 2, N // 2), 30, np.int16), np.full((N // 2, N // 2), HAV, np.int16)
    s, ut = ruter.Sjokart(g, w, HAV), []
    for navn, antall, stopp in LINJER:
        etapper = [s.seil([STEDER[a], STEDER[b]]) for a, b in zip(stopp, stopp[1:])]
        plan, T, avganger = ruter.tidsplan(etapper, 1.9, s)
        ut.append(rutebat.Rutebat(navn, "hurtigbat", antall, plan, T, [(q, *STEDER[q]) for q in stopp], avganger, [STEDER[q] for q in stopp]))  # fmt: skip
    datapakke.datapack(mappe, "prove_liv", "Prøve", [], 71, ut, HAV + 0.8)
    for x, z in STEDER.values():
        i, j = z // 64 * 32, x // 64 * 32
        g[i : i + 32, j : j + 32], w[i : i + 32, j : j + 32] = 50, -32768
    g[64:96, 384:640], w[64:96, 384:640] = 50, -32768  # fast land fra x=768 til kanten
    g[64:192, 544:576], w[64:192, 544:576] = 50, -32768  # og ned til Alene
    bakke = {"ground": g, "water": w}
    r = [dict(navn=q.navn, linje=[(round(b[1]), round(b[2])) for b in q.plan[::4]], stopp=q.stopp, kai=q.i_land,
              runde=q.runde, antall=q.antall, avganger=q.avganger) for q in ut]  # fmt: skip
    d = dict(navn="Prøve", bredde=N, hoyde=N, steder=[], liv=[], ruter=nettkart.rutene(r, bakke, HAV), land=nettkart.landkart(bakke))  # fmt: skip
    return d, bakke, [seilas(mappe, "prove_liv", nr) for nr in range(len(ut))]


def ligger(p, sted) -> np.ndarray:
    """Stegene i runden der båten ligger stille ved et stopp."""
    stille = np.hypot(*(np.roll(p[:, :2], -1, axis=0) - p[:, :2]).T) < 0.01
    return (stille | np.roll(stille, 1)) & (np.hypot(*(p[:, :2] - STEDER[sted]).T) < 10)


def med(d) -> str:
    return f"const d = {json.dumps(d)};"


FRA_STOPP = "const ved = navn => (r, i) => r.stopp[i][0] == navn ? 0 : Infinity;"


def test_landet_er_det_samme_som_i_verdenen(nettet):
    d, bakke, _ = nettet
    land = js(med(d) + "const l = K.landet(d); return [l.W, l.H, [...l.land]]")
    ventet = (bakke["ground"] >= bakke["water"]).reshape(20, 32, 20, 32).mean((1, 3)) >= 0.5
    assert land[:2] == [20, 20] and land[2] == ventet.ravel().astype(int).tolist() and ventet.sum() > 6
    assert d["ruter"][0]["kai"][0] == [200, nettkart.utsikt(bakke, 200, 300, HAV), 300]


def test_kartkanten_som_ikke_fyller_en_celle_er_med():
    bakke = {"ground": np.full((40, 50), 50, np.int16), "water": np.full((40, 50), HAV, np.int16)}
    d = nettkart.landkart(bakke)
    assert (d["bredde"], d["hoyde"]) == (2, 2)
    assert js(f"return [...K.landet({{land: {json.dumps(d)}}}).land]") == [1, 1, 0, 0], (
        "resten av cellen er utenfor kartet"
    )


@pytest.mark.parametrize("klokke", [0, 777, 5000, 123456])
def test_reisen_er_den_raskeste_som_finnes(nettet, klokke):
    """Følger alle båtene steg for steg, og ser når hvert stopp kan nås. Planleggeren skal gi det samme."""
    d, _, seilaser = nettet
    baater = []  # (hvor båten ligger på hvert steg i runden, runden, steget den er på når reisen starter)
    for q, p in zip(d["ruter"], seilaser):
        ved = np.full(len(p), -1)
        for navn, *_ in q["stopp"]:
            ved[ligger(p, navn)] = list(STEDER).index(navn)
        baater += [(ved, len(p), klokke + q["runde"] * k // q["antall"]) for k in range(q["antall"])]
    for fra in ("Vest", "Sør", "Øst"):
        framme, om_bord = {list(STEDER).index(fra): 0}, [False] * len(baater)
        for t in range(4 * max(b[1] for b in baater)):
            for nr, (ved, runde, start) in enumerate(baater):
                sted = int(ved[(start + t) % runde])
                if sted >= 0 and om_bord[nr]:
                    framme.setdefault(sted, t)
                om_bord[nr] |= sted in framme
        for til in (q for q in STEDER if q != fra):
            svar = js(f"{med(d)}{FRA_STOPP} return K.finnBaater(d, ved('{fra}'), ved('{til}'), {klokke})")
            nr = list(STEDER).index(til)
            assert (svar is None) == (nr not in framme), f"{fra} til {til}"
            if svar:
                assert abs(svar["steg"] - framme[nr]) <= 2, f"{fra} til {til}: {svar}, ventet {framme[nr]}"


def test_avgangen_er_den_baaten_faktisk_har(nettet):
    d, _, seilaser = nettet
    klokke = 4321
    svar = js(f"{med(d)}{FRA_STOPP} return K.finnBaater(d, ved('Sør'), ved('Øst'), {klokke})")
    assert [(q["rute"], q["fra"], q["til"], q["mot"]) for q in svar["deler"]] == [("Andre", "Sør", "Midt", "Midt"), ("Første", "Midt", "Øst", "Øst")]  # fmt: skip
    for q in svar["deler"]:
        r, p = d["ruter"][q["nr"]], seilaser[q["nr"]]
        steg = [[(klokke + q[naar] + r["runde"] * k // r["antall"]) % r["runde"] for k in range(r["antall"])] for naar in ("gaar", "framme")]  # fmt: skip
        ved = lambda t, sted: ligger(p, sted)[t]
        assert any(
            ved(a, q["fra"]) and not ved((a + 40) % r["runde"], q["fra"]) and ved(b, q["til"]) for a, b in zip(*steg)
        )
        assert q["paa_kaia"] <= q["gaar"] < q["framme"] and q["hvert"] == r["runde"] / r["antall"]


def test_uten_klokke_regnes_det_med_halve_ventetiden(nettet):
    d, *_ = nettet
    svar = js(f"{med(d)}{FRA_STOPP} return K.finnBaater(d, ved('Vest'), ved('Midt'))")
    r = d["ruter"][0]
    assert svar["steg"] == pytest.approx(r["runde"] / 4 + r["avganger"][0][3] - r["avganger"][0][0])


def test_gange_robaat_og_steder_uten_baat(nettet):
    d, *_ = nettet
    reise = lambda fra, til: js(
        f"{med(d)} const p = ([x, z]) => ({{x, z}}); return K.reise(d, p({list(fra)}), p({list(til)}))"
    )
    svar = reise(STEDER["Vest"], STEDER["Alene"])
    assert svar["baat"] is None and svar["gaa"] is None, "Vest og Alene er på hver sin øy, og i hvert sitt nett"
    assert 900 < svar["ro"] < 1300
    svar = reise((800, 150), STEDER["Ensom"])
    assert [q["rute"] for q in svar["baat"]["deler"]] == ["Tredje"], "til fots over land til Alene, og båt videre"
    assert 250 < svar["til_kai"] < 450 and svar["gaa"] is None
    svar = reise((800, 150), STEDER["Alene"])
    assert 250 < svar["gaa"] < 450 and svar["baat"] is None
    svar = reise((20, 640), STEDER["Vest"])
    assert svar["gaa"] is None and svar["baat"] is None, "midt i sjøen er det ingen steder å gå"


def test_de_66_reisene_uten_baat_i_rognsund():
    """Alle reisene mellom de 14 stoppene, etter rutene i oppsettet. Tidene er oppdiktet."""
    q = les_oppsett(verden="rognsund").innhold("batruter")
    r = []
    for rute in q["ruter"]:
        n, hver = len(rute["stopp"]), 100
        etapper = [(a, n - 1) for a in range(n - 1)] + [(a, 0) for a in range(n - 1, 0, -1)]
        r.append(dict(navn=rute["navn"], stopp=[[q["stopp"][s]["navn"], 0, 0] for s in rute["stopp"]], kai=[[0, 60, 0]] * n, linje=[],
                      runde=len(etapper) * hver, antall=rute["antall"], avganger=[[i * hver, a, b, i * hver + 80] for i, (a, b) in enumerate(etapper)]))  # fmt: skip
    navn = sorted({s[0] for q in r for s in q["stopp"]})
    par = list(permutations(navn, 2))
    d = json.dumps({"ruter": r})
    svar = js(f"const d = {d}; {FRA_STOPP} return {json.dumps(par)}.map(([a, b]) => K.finnBaater(d, ved(a), ved(b)))")
    assert (len(navn), len(par), sum(s is None for s in svar)) == (14, 182, 66)
    turen = svar[par.index(("Alta", "Pollen"))]["deler"]
    assert len(turen) == 2 and turen[1]["rute"] == "Skyssbåt Rognsund", "bare den går til Pollen"
    assert turen[0]["fra"] == "Alta" and turen[0]["til"] == turen[1]["fra"] and turen[1]["til"] == "Pollen"


@pytest.mark.parametrize(("tekst", "minutter"), [("3 t 25 min", 205), ("3:25", 205), ("205 min", 205), ("7", 7), ("3 t", 180), ("", None), ("tull", None)])  # fmt: skip
def test_baatklokka_leses_slik_den_staar_i_reiseboka(tekst, minutter):
    assert js(f"return K.lesKlokke({json.dumps(tekst)})") == (None if minutter is None else minutter * rutebat.MINUTT)


def test_fra_alta_til_pollen_i_det_publiserte_kartet():
    """To båter med bytte underveis. Båtene heter det samme som i ruteplanen, og turen tar rundt to timer i spillet."""
    fil = DOCS / "kart/rognsund.json"
    svar = js(
        f"const d = JSON.parse(require('fs').readFileSync({json.dumps(str(fil))}, 'utf8'));"
        "const sted = n => { const q = d.steder.find(q => q[0] == n); return {x: q[3], z: q[5]}; };"
        "const tur = (a, b) => K.reise(d, sted(a), sted(b));"
        "return [tur('Alta', 'Pollen'), tur('Pollen', 'Alta')]"
    )
    for tur in svar:
        assert "Skyssbåt Rognsund" in [q["rute"] for q in tur["baat"]["deler"]]
        assert 60 < tur["baat"]["steg"] / 120 < 180, "minutter. Ett steg er et halvt sekund"
