# SPDX-License-Identifier: Apache-2.0
"""Båtruter og reisemål."""

from types import SimpleNamespace

import numpy as np
import pytest

from minecraft_worlds.liv import plassering, ruter
from minecraft_worlds.motor.landskap import NOWATER


def test_ruter_gaar_utenom_land():
    g, w = np.full((600, 600), 30, np.int16), np.full((600, 600), 44, np.int16)
    g[200:400, 280:320] = 60
    w[200:400, 280:320] = NOWATER
    s = ruter.Sjokart(g, w, 44)
    e = s.seil([(300, 600), (900, 600)])
    plan, T = ruter.tidsplan([e], 1.9, s)
    q = np.array([ruter.stilling(plan, t)[:2] for t in range(T)] * 2)
    assert s.ok(*q.T).all() and np.hypot(*np.diff(q, axis=0).T).max() < 3


def test_reisemaal_bruker_stedsnummer():
    ids = [n for _, n in plassering.STEDER]
    assert len(set(ids)) == len(ids)
    with pytest.raises(RuntimeError, match="Kvalfjord"):
        plassering.reisemaal(SimpleNamespace(G=None, ov=None), [(0, 0, {"id": 1})])
