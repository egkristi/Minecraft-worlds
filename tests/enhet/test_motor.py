# SPDX-License-Identifier: Apache-2.0
"""Reglene i motoren, prøvd på små landskap der svaret er kjent."""

import numpy as np
import pytest
from shapely.geometry import LineString, box

from minecraft_worlds.motor import terreng, vann
from minecraft_worlds.motor.kartlag import Kartlag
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
    tort = vann.bygd(kart, G)
    assert tort[40, 35] and tort[80, 100], "hus og bilvei"
    assert not tort[150, 100] and not tort[180, 100], "under en bro og på en sti kan det være vann"
    tomt, kjent, tjern = (40, 28, 60, 52), (50, 82, 90, 100), (100, 140, 150, 190)
    kartlagt = felt((60, 90, 70, 95))
    ut = vann.uten_tomter(felt(tomt, kjent, tjern) & ~tort, kartlagt, tort)
    assert not ut[28:52, 40:60].any(), "ligger inntil huset"
    assert ut[90, 60], "vannet er i kartet, selv om veien går langs det"
    assert ut[160, 120], "ingen hus eller veier i nærheten"


@pytest.mark.parametrize("lengde, igjen", [(4, True), (30, False)])
def test_et_tjern_ved_en_hytte_beholdes(lengde, igjen):
    tjern = felt((50, 50, 80, 80))
    ut = vann.uten_tomter(tjern, felt(), felt((40, 50, 50, 50 + lengde)))
    assert ut.any() == igjen
