# SPDX-License-Identifier: Apache-2.0
"""Avtrykket av en verden: finner det en endret blokk, og hvor den er?"""

import json

import numpy as np

from minecraft_worlds import fasit
from minecraft_worlds.minecraft.blokker import B
from minecraft_worlds.minecraft.region import write_region
from minecraft_worlds.motor.landskap import NOWATER


def _verden(mappe, endre=None):
    """En verden med én region av flat stein og gress. endre: {(x, y, z): blokk}."""
    tmp, ut = mappe / "_lag", mappe / "region"
    tmp.mkdir(parents=True)
    ut.mkdir()
    lag = dict(ground=(70, np.int16), water=(NOWATER, np.int16), surf=(B["grass_block"], np.uint8))
    lag |= dict(sub=(B["dirt"], np.uint8), skin=(3, np.uint8), plant=(0, np.uint8), fall=(0, np.uint8))
    lag |= dict(biome=(2, np.uint8))
    for k, (v, t) in lag.items():
        np.save(tmp / f"{k}.npy", np.full((512, 512), v, t))
    enkle = [(x, y, z, B[b]) for (x, y, z), b in (endre or {}).items()]
    np.save(tmp / "obj_0_0.npy", np.array(enkle, np.int32).reshape(-1, 4))
    (tmp / "signs.json").write_text(json.dumps([]))
    write_region((str(tmp), str(ut), 0, 0, -64, 320, 3955))
    return mappe


def test_to_like_bygg_er_like(tmp_path):
    a, b = fasit.avtrykk(_verden(tmp_path / "a")), fasit.avtrykk(_verden(tmp_path / "b"))
    assert fasit.forskjeller(a, b) == []


def test_en_endret_blokk_blir_funnet_med_koordinat(tmp_path):
    a, b = _verden(tmp_path / "a"), _verden(tmp_path / "b", {(300, 95, 17): "stone"})
    ulike = fasit.forskjeller(fasit.avtrykk(a), fasit.avtrykk(b))
    assert ulike == [("region/r.0.0.mca", 1 * 32 + 18, "endret")]
    assert fasit.blokkforskjeller(a, b, ulike) == ([(300, 95, 17, "air", "stone")], 1)
    assert "/tp 300 95 17: air → stone" in fasit.rapport(b, ulike, a)


def test_lagres_og_leses(tmp_path):
    a = fasit.avtrykk(_verden(tmp_path / "a"))
    fasit.skriv(a, tmp_path / "f.gz")
    b = fasit.les(tmp_path / "f.gz")
    assert b == a
    del b["chunker"]["region/r.0.0.mca"][5]
    assert fasit.forskjeller(a, b) == [("region/r.0.0.mca", 5, "mangler")]
    assert fasit.forskjeller(b, a) == [("region/r.0.0.mca", 5, "ny")]


def test_kort_fasit_sier_hvilken_region(tmp_path):
    a = fasit.avtrykk(_verden(tmp_path / "a"))
    b = fasit.avtrykk(_verden(tmp_path / "b", {(300, 95, 17): "stone"}))
    fasit.skriv(a, tmp_path / "f.gz", kort=True)
    kort = fasit.les(tmp_path / "f.gz")
    assert fasit.forskjeller(kort, a) == []
    assert fasit.forskjeller(kort, b) == [("region/r.0.0.mca", None, "endret")]
