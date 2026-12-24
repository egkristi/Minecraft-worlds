# SPDX-License-Identifier: Apache-2.0
"""Rutenettet, og omregningen mellom GPS og Minecraft."""

import numpy as np

from minecraft_worlds.kart import gps
from minecraft_worlds.manifest import manifest
from minecraft_worlds.motor.rutenett import Grid, dist_to, stoy
from oppdiktet import STED


def test_numpy_regner_som_naar_en_verden_bygges():
    """Lastes numpy før minecraft_worlds, bruker den prosessorens egne instruksjoner, og noen få blokker blir ulike."""
    from numpy._core._multiarray_umath import __cpu_features__

    assert not [n for n in ("X86_V3", "X86_V4") if __cpu_features__.get(n)]


def test_gps_fram_og_tilbake(tmp_path, oppsett):
    g = Grid(-14336, 10240, 7168, 5120, 4.0, STED.proj)
    d = tmp_path
    manifest(d, STED, g, (0, 0, 0), oppsett, {})
    v = gps.Verden(d)
    lat, lon = v.til_gps(*v.til_blokk(70.3415, 22.8356))
    assert abs(lat - 70.3415) < 5e-5 and abs(lon - 22.8356) < 1.5e-4


def test_stoy_passer_i_skjoten():
    a, b = Grid(0, 0, 300, 300, 4.0, STED.proj), Grid(800, -400, 300, 300, 4.0, STED.proj)
    assert np.array_equal(stoy(a, 24, 2)[100:, 200:], stoy(b, 24, 2)[:200, :100])


def test_avstand_ser_smaa_holmer():
    m = np.zeros((4100, 4100), bool)
    m[2001, 2003] = True
    d = dist_to(m)
    assert d[2001, 2003] == 0 and d[2001, 2013] == 10 and abs(d[2001, 3003] - 1000) < 6
