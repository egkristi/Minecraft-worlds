# SPDX-License-Identifier: Apache-2.0
"""Oppdrettsanlegg: fra registeret til merder i sjøen."""

import json
import math

import numpy as np
import pytest

from minecraft_worlds.kilder import oppdrett
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.kilder.protokoller.arcgis import PER_SIDE, Arcgis
from minecraft_worlds.konfigurasjon.oppsett import Kilde
from minecraft_worlds.liv import plassering, ruter
from minecraft_worlds.motor.landskap import NOWATER
from minecraft_worlds.motor.rutenett import Grid, til_lokal
from oppdiktet import STED

DAG = 86400e3
NYEST = 20000 * DAG


class Register:
    """Fiskeridirektoratets tjeneste med ett anlegg. Rammen er lengde x bredde meter rundt origo, vridd 30 grader."""

    def __init__(self, lengde, bredde, kolonner=0, rader=0, **valg):
        self.v = dict(plassering="SJØ", rapport=NYEST, til=None, flate=None, flytt=0, flaate=(), tunge=None) | valg
        self.lengde, self.bredde, self.kolonner, self.rader = lengde, bredde, kolonner, rader

    @staticmethod
    def grader(x, y):
        a = math.radians(30)
        return til_lokal(STED.proj).transform(
            x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), direction="INVERSE"
        )

    def firkant(self, l, b, x=0.0, y=0.0):
        k = [(-l, -b), (l, -b), (l, b), (-l, b), (-l, -b)]
        return {"type": "Polygon", "coordinates": [[self.grader(x + u / 2, y + v / 2) for u, v in k]]}

    def objekter(self, del_, boks, felter):
        v, L, B = self.v, self.lengde, self.bredde
        nr = {"loknr": 7}
        if del_ == "lokaliteter":
            p = nr | {"navn": "STORE FJORD Ø", "status_lokalitet": "AKTIV", "plassering": v["plassering"]}
            return [(p, {"type": "Point", "coordinates": self.grader(0, 0)})]
        if del_ == "drift":
            siste = [({"loknr": 1, "siste_rapport": NYEST}, None)]
            return [*siste, (nr | {"siste_rapport": v["rapport"]}, None)]
        if del_ == "tillatt":
            f = self.firkant(L + 20, B + 20)
            if v["tunge"]:
                f["coordinates"][0][2:2] = [self.grader(L / 2 + d, y) for d, y in ((10, -8), (v["tunge"], -8))]
                f["coordinates"][0][4:4] = [self.grader(L / 2 + d, y) for d, y in ((v["tunge"], 8), (10, 8))]
            return [(nr, f)]
        if del_ == "anlegg":
            ut = [(nr | {"areatype": None, "sertif_til_dato": v["til"]}, self.firkant(L, B, v["flytt"]))]
            if v["flate"]:
                ut.append((nr | {"areatype": "RAFT", "sertif_til_dato": v["til"]}, self.firkant(36, 18, *v["flate"])))
            return ut
        linje = lambda slag, x, y: (
            nr | {"moring_mooredunittype": slag, "koord_besk": None},
            {"type": "LineString", "coordinates": [self.grader(x, y), self.grader(3 * x, 3 * y)]},
        )
        ut = [linje("RAFT", x, y) for x, y in v["flaate"]]
        for i in range(self.kolonner + 1 if self.kolonner else 0):
            for j in range(self.rader + 1):
                if i in (0, self.kolonner) or j in (0, self.rader):
                    x, y = (i / self.kolonner - 0.5) * L, (j / self.rader - 0.5) * B
                    ut.append(linje("PRODUCTION_UNIT", x, y))
        return ut


def les(*a, **k):
    return oppdrett.fra_registeret(Register(*a, **k), None, STED.proj)


@pytest.mark.parametrize(
    ("lengde", "bredde", "kolonner", "rader"),
    [(500, 200, 5, 2), (600, 240, 5, 2), (420, 210, 6, 3), (250, 62, 4, 1), (166, 56, 6, 2), (450, 180, 5, 2)],
)
def test_antall_merder_leses_av_fortoeyningene(lengde, bredde, kolonner, rader):
    (a,) = les(lengde, bredde, kolonner, rader)
    assert len(a.merder) == kolonner * rader
    assert a.rute_m == pytest.approx(min(lengde / kolonner, bredde / rader), rel=0.02)
    avstand = sorted(math.dist(a.merder[0], m) for m in a.merder)[1]
    assert avstand == pytest.approx(a.rute_m, rel=0.02) and np.hypot(*np.mean(a.merder, 0)) < 1


@pytest.mark.parametrize(
    ("lengde", "bredde", "merder"), [(540, 180, 12), (355, 145, 10), (369, 155, 10), (270, 270, 9)]
)
def test_uten_nok_fortoeyninger_brukes_kvadratiske_ruter(lengde, bredde, merder):
    assert len(les(lengde, bredde)[0].merder) == merder


def test_navnene_skrives_vanlig():
    assert les(500, 200)[0].navn == "Store Fjord Ø"
    assert oppdrett.navn("ELVA I ÅRØYSUNDET") == "Elva i Årøysundet" and oppdrett.navn("Grøtnes N") == "Grøtnes N"


def test_bare_anlegg_i_bruk_tas_med():
    gammel = NYEST - 40 * 30 * DAG
    assert les(500, 200, rapport=gammel) == [], "godkjent, men ikke rapportert på over tre år"
    assert len(les(500, 200, rapport=gammel, til="2031-01-01")) == 1, "sertifikat etter de nye reglene"
    assert les(500, 200, plassering="LAND") == []


def test_et_omriss_langt_fra_lokaliteten_brukes_ikke():
    assert les(500, 200, flytt=7000) == [] and len(les(500, 200, flytt=300)) == 1


def test_forflaaten_finnes_paa_tre_maater():
    ventet = np.array(til_lokal(STED.proj).transform(*Register.grader(350, 0)))
    rundt = [(350 + 25 * math.cos(a), 25 * math.sin(a)) for a in np.arange(8) * math.pi / 4]
    for valg in ({"flate": (350, 0)}, {"flaate": rundt}, {"tunge": 100}):
        ((x, y, _),) = les(500, 200, **valg)[0].flaater
        assert math.dist((x, y), ventet) < 1, valg
    assert les(500, 200)[0].flaater == (), "ingen gjetning når ingenting peker på den"


# ---------------------------------------------------------------- i verdenen
def sjo():
    g = Grid(-2048, 2048, 1024, 1024, 4.0, STED.proj)
    ground, water = np.full((512, 512), 10, np.int16), np.full((512, 512), 62, np.int16)
    return g, {"ground": ground, "water": water, "surf": np.zeros((512, 512), np.uint8)}


def test_merder_paa_land_utelates():
    g, ov = sjo()
    a = les(500, 200, 5, 2, flate=(350, 0))
    (q,) = plassering.anleggene(g, ov, 62, a)
    assert len(q["merder"]) == 10 and len(q["flaater"]) == 1
    x, z = (int(v) // 2 for v in q["merder"][0])
    ov["ground"][z, x], ov["water"][z, x] = 70, NOWATER
    (q,) = plassering.anleggene(g, ov, 62, a)
    assert len(q["merder"]) == 9 and q["antall"] == 10
    ov["water"][:] = NOWATER
    assert plassering.anleggene(g, ov, 62, a) == []


def test_baater_gaar_utenom_anleggene():
    g, ov = sjo()
    q = plassering.anleggene(g, ov, 62, les(500, 200, 5, 2))
    fri, stengt = (ruter.Sjokart(ov["ground"], ov["water"], 62, 8, s) for s in (None, plassering.sperret_av(q, g)))
    naermest = lambda p: min(
        math.dist(m, a + (b - a) * t) for m in q[0]["merder"] for a, b in zip(p, p[1:]) for t in np.linspace(0, 1, 50)
    )
    assert naermest(fri.seil([(200, 512), (824, 512)])) < 10
    assert naermest(stengt.seil([(200, 512), (824, 512)])) > 16


# ---------------------------------------------------------------- tjenesten
def test_lange_svar_hentes_side_for_side(tmp_path):
    alle = [{"properties": {"loknr": i}, "geometry": {"type": "Point", "coordinates": [0, 0]}} for i in range(2100)]
    spurt = []

    def http(u):
        spurt.append(u)
        n = int(u.split("resultOffset=")[1].split("&")[0])
        return json.dumps({"features": alle[n : n + PER_SIDE]}).encode()

    kilde = Kilde("akvakultur", "arcgis", "", "NLOD-1.0", "", tjener="https://tjener", deler={"drift": 6})
    k = Arcgis(kilde, Cache(tmp_path, http).for_kilde(kilde))
    assert [p["loknr"] for p, _ in k.objekter("drift", (20, 69, 24, 71), ("loknr",))] == list(range(2100))
    assert len(spurt) == 3 and all(u.startswith("https://tjener/6/query?") for u in spurt)
    k.objekter("drift", (20, 69, 24, 71), ("loknr",))
    assert len(spurt) == 3, "andre gang leses alt fra cachen"


def test_en_feil_lagres_ikke_som_et_tomt_svar(tmp_path):
    kilde = Kilde("akvakultur", "arcgis", "", "NLOD-1.0", "", tjener="https://tjener", deler={"drift": 6})
    k = Arcgis(
        kilde, Cache(tmp_path, lambda u: b'{"error": {"code": 499, "message": "Token Required"}}').for_kilde(kilde)
    )
    with pytest.raises(RuntimeError, match="Token Required"):
        k.objekter("drift", (20, 69, 24, 71), ("loknr",))
    assert not list(tmp_path.iterdir())
