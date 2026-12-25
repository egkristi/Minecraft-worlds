# SPDX-License-Identifier: Apache-2.0
"""Leseren av ferdige regionfiler, og dyrene som settes på bakken den finner."""

import random
from functools import partial

import numpy as np
import pytest

import blokkverden
from blokkverden import HAV, Y, lagene
from minecraft_worlds.liv import modeller
from minecraft_worlds.liv.bakken import sett_ned
from minecraft_worlds.minecraft import flate
from minecraft_worlds.minecraft.blokker import B
from minecraft_worlds.motor.landskap import NOWATER


@pytest.fixture
def skriv(tmp_path):
    return partial(blokkverden.skriv, tmp_path)


def test_flaten_leses_fra_regionfilen(skriv):
    g = lagene()
    g["ground"][100:200, 100:200], g["water"][100:200, 100:200] = 20, HAV  # hav, dypere enn seksjonen ved overflaten
    g["surf"][100:200, 100:200] = B["sand"]
    g["plant"][150, 150], g["plant"][10, 11] = B["seagrass"], B["fern"]
    f = flate.les(
        skriv(
            g,
            *((160, y, 160, "kelp_plant") for y in range(21, 30)),
            (160, 30, 160, "kelp"),
            *((300, Y + i, 300, "birch_log") for i in (1, 2)),
            *((300 + a, Y + 3, 300, "birch_leaves") for a in (-1, 0, 1)),
            *((20, Y + i, 20, "white_concrete") for i in (1, 2)),
            (21, Y + 3, 20, "deepslate_tiles"),
            (40, Y + 2, 40, "moss_block"),  # torvtaket på en gamme
            (100, HAV + 1, 150, "oak_planks"),
            *((x, HAV + 6, 180, "gray_concrete") for x in range(100, 200)),
        )
    )
    assert (f.bakke[g["ground"] == Y] == Y).all() and (f.bakke[g["ground"] == 20] == 20).all()
    assert (f.vann == g["water"]).all(), "tang og tare står i vannet"
    assert (f.dekke == g["surf"]).all()
    sted = lambda bit: {(int(x), int(z)) for z, x in zip(*np.nonzero(f.har(bit)))}
    assert sted(flate.HUS) == {(20, 20), (21, 20), (40, 40)}
    assert sted(flate.STAMME) == {(300, 300)} and sted(flate.LOV) == {(299, 300), (300, 300), (301, 300)}
    assert sted(flate.KAI) == {(100, 150)}
    assert (f.bro[180, 100:200] == HAV + 6).all() and (f.bro != NOWATER).sum() == 100
    assert (
        f.blokk(150, 21, 150) == B["seagrass"] and f.blokk(0, -60, 0) == B["stone"] and f.blokk(0, 319, 0) == B["air"]
    )


def test_dyr_paa_land_settes_ned_der_de_faar_plass(skriv, tmp_path):
    """Høydelagene i halv oppløsning vet ikke om bakken er en blokk høyere der dyret står, eller at det står et tre der."""
    r = random.Random(1)
    g = lagene()
    g["ground"][:, 100] = Y + 1
    g["ground"][300:400, 300:400], g["water"][300:400, 300:400] = 30, HAV
    g["ground"][350, 397:400], g["water"][350, 397:400] = HAV + 1, NOWATER  # et skjær
    skriv(
        g,
        (200, Y + 1, 200, "birch_log"),
        *((200 + a, Y + 2, 200 + b, "birch_leaves") for a in (-1, 0, 1) for b in (-1, 0, 1)),
    )
    sau = lambda x, z, y=Y + 1.2: modeller.animal("sheep", (x, y, z), r)
    rein = modeller.entities("rein", (100.3, Y + 1.0, 50.7), 10, ["rs_liv", "rs_rein"], r)
    sel = modeller.entities("sel", (395.9, HAV + 2.0, 350.2), 10, [], r)
    torsk = modeller.animal("cod", (350.0, HAV - 3, 350.0), r)
    alle = [sau(20.5, 20.5), *rein, sau(200.5, 200.5), torsk, *sel, sau(350.5, 350.5)]
    ut, bort = sett_ned(alle, tmp_path)
    assert bort == {"sheep": 1}, "sauen midt i sjøen har ikke noe ledig sted innen rekkevidde"
    assert len(ut) == len(alle) - 1 and ut[-1]["Tags"] == sel[-1]["Tags"], "rekkefølgen er den samme"
    assert ut[0]["Pos"] == [20.5, Y + 1, 20.5]
    assert {tuple(e["Pos"]) for e in rein} == {(100.3, Y + 2.0, 50.7)}, "alle delene følger med"
    x, y, z = ut[1 + len(rein)]["Pos"]
    assert max(abs(x - 200.5), abs(z - 200.5)) == 2 and y == Y + 1, "ut fra under treet"
    assert {tuple(e["Pos"]) for e in sel} == {(397.5, HAV + 2.0, 350.5)}, "opp på skjæret"
    assert torsk["Pos"] == [350.0, HAV - 3, 350.0]
