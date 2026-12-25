# SPDX-License-Identifier: Apache-2.0
"""Hvor høyt landet ligger i spillet, og hva spillet lager utenfor kartet."""

import gzip
from types import SimpleNamespace

import numpy as np
import pytest

from minecraft_worlds import bygger, fasit
from minecraft_worlds.konfigurasjon import les_oppsett
from minecraft_worlds.minecraft.niva import kanthoyde, level_dat
from minecraft_worlds.motor.omrade import Omrade, Valg
from minecraft_worlds.motor.rutenett import Grid
from minecraft_worlds.steder.sted import SPISS_M, Sted

V = les_oppsett().versjon


def sted(hoyder, s=4.0, **data) -> Sted:
    """Et sted på 2 x 2 km med høydene i en oversikt på 50 m, som går 500 m lenger enn verdenen."""
    q = Sted()
    q.o = SimpleNamespace(data=data, versjon=V)
    q.G, q.cg = Grid(500, 2500, int(2000 / s), int(2000 / s), s, "p"), Grid(0, 3000, 60, 60, 50.0, "p")
    q.omr, q.valg = (
        Omrade("Prøve", (8.0, 61.0), data.get("minecraft", {}).get("havniva_y", 62), "ukjent"),
        Valg(kantdyp=120),
    )
    q.hoyder, q.med = hoyder.astype(np.float32), hoyder > 0
    q.plasser()
    return q


def skraa(fra, til):
    return np.repeat(np.linspace(fra, til, 60)[:, None], 60, 1)


def fordi(q, hoyest):
    return q.omr.hav + round((hoyest + SPISS_M) / q.G.s)


def test_lave_steder_har_havet_der_det_pleier_aa_vaere():
    q = sted(skraa(-120, 300))
    assert q.omr.hav == 62 and q.valg.utenfor == "hav"


def test_havet_senkes_saa_fjellene_faar_plass():
    """En øy med en topp på 1077 m, som Seiland. Med havet på 62 ville den trengt utvidet byggehøyde."""
    h = skraa(-60, 100)
    h[30, 30] = 1077
    q = sted(h)
    assert 30 < q.omr.hav < 62 and fordi(q, 1077) < V.topp_y - 4 <= 62 + round((1077 + SPISS_M) / 4)
    assert q.valg.utenfor == "hav"
    assert sted(h, minecraft={"havniva_y": 44}).omr.hav == 44, "det som er bestemt, gjelder"


def test_en_dal_i_innlandet_faar_plass_uten_hav():
    """Bøverdalen i Lom ligger mellom 500 og 1450 m. Havnivået kan ligge under bunnen, for det er ikke noe hav der."""
    q = sted(skraa(500, 1450))
    assert q.valg.utenfor == "land" and q.omr.hav < 0
    lavest = q.hoyder[10:50].min() / 4 + q.omr.hav
    assert lavest > V.bunn_y + 10 and fordi(q, q.hoyder[10:50].max()) < V.topp_y - 4
    assert sted(skraa(500, 1450), landskap={"utenfor": "tomt"}).valg.utenfor == "tomt"


def test_galdhopiggen_i_1_1_faar_plass_i_spillet():
    """Minecraft tillater y opp til 2031. Fra 1000 til 2469 m er det plass når det laveste landet ligger nær y 0."""
    h = skraa(1000, 2469)
    q = sted(h, s=1.0)
    lav, hoy = (round(float(v)) + q.omr.hav for v in (h[10:50].min(), h[10:50].max()))
    bunn, topp, utvidet = bygger._byggehoyde(SimpleNamespace(versjon=V), lav, hoy + 20)
    assert utvidet and -20 < lav < 20 and hoy + 20 < topp <= 2032 and bunn < lav


@pytest.mark.parametrize(("slag", "overst", "hoyden"), [("hav", "water", 62), ("land", "grass_block", 100), ("tomt", "air", -64)])  # fmt: skip
def test_utenfor_kartet(tmp_path, slag, overst, hoyden):
    level_dat(tmp_path, "Prøve", (0, 70, 0), -64, 320, 30, 512, 512, False, hav=62, versjon=V, utenfor=(slag, 100))
    d = fasit.les_nbt(gzip.decompress((tmp_path / "level.dat").read_bytes()))
    lag = d["Data"]["WorldGenSettings"]["dimensions"]["minecraft:overworld"]["generator"]["settings"]["layers"]
    assert lag[-1]["block"] == f"minecraft:{overst}"
    assert -64 + sum(q["height"] for q in lag) - 1 == hoyden, "den øverste blokken"


def test_landet_utenfor_er_i_hoyde_med_kanten():
    g = np.full((50, 50), 200, np.int16)
    g[0], g[-1], g[:, 0], g[:, -1] = 100, 100, 100, 100
    assert kanthoyde(g) == 100
