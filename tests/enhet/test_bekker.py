# SPDX-License-Identifier: Apache-2.0
"""Bekkene som beregnes: laveste vei, elvene i kartet, og at vannet aldri må oppover."""

from types import SimpleNamespace

import numpy as np
import pytest
from scipy import ndimage as ndi

from minecraft_worlds.motor import bekker
from minecraft_worlds.motor.rutenett import Grid

HAV = 44
G = Grid(0, 0, 120, 80, 4, "+proj=tmerc")
RUNDT = np.ones((3, 3))


def dal():
    """En dal langs rad 40 som faller 20 m mot havet i øst. Havet begynner i kolonne 100."""
    r, k = np.mgrid[:80, :120]
    h = (100 - k) * 0.2 + np.abs(r - 40) * 2.0 + 1
    h[:, 100:] = 0
    return h.astype(np.float32)


def midt(k, r=40):
    return (k + 0.5) * G.s, -(r + 0.5) * G.s


def linje(*kolonner, r=40, km2=1.0):
    p = [midt(k, r) for k in kolonner]
    return [(a, b, km2 + i * 0.01) for i, (a, b) in enumerate(zip(p, p[1:]))]


def tegn(h, seg, elv=None):
    land = np.ones(G.shape, bool)
    land[:, 100:] = False
    L = SimpleNamespace(
        g=G,
        h=h,
        land=land,
        lake=np.zeros(G.shape, bool),
        omr=SimpleNamespace(hav=HAV),
        valg=SimpleNamespace(hoydefaktor=1),
    )
    top = np.where(land, HAV + np.round(h / G.s), HAV).astype(np.int16)
    for_ = top.copy()
    elv = np.zeros(G.shape, bool) if elv is None else elv
    ny, km = bekker.tegn(L, seg, elv, top)
    return SimpleNamespace(ny=ny, km=km, top=top, for_=for_, vann=ny | elv | ~land, land=land)


def naar_havet(u):
    """Bekkecellene der vannet kan renne til havet uten å stige."""
    naadd = ~u.land
    while True:
        lavest = ndi.minimum_filter(np.where(naadd, u.top, 9999), footprint=RUNDT)
        flere = u.vann & ~naadd & (lavest <= u.top)
        if not flere.any():
            return naadd
        naadd = naadd | flere


def test_laveste_vei_gaar_rundt_en_rygg():
    z = np.zeros((9, 9))
    z[:7, 4] = 3
    maal = np.zeros(z.shape, bool)
    maal[2, 8] = True
    vei = bekker.laveste_vei(z, (2, 0), maal)
    assert vei[0] == (2, 0) and vei[-1] == (2, 8) and max(z[c] for c in vei) == 0
    z = np.linspace(0, 8, 9)[None].repeat(9, 0)  # stiger mot øst
    maal[:] = False
    maal[4, 8] = True
    mot = bekker.laveste_vei(z, (4, 0), maal, motstroms=True)
    assert mot[0] == (4, 8) and mot[-1] == (4, 0), "i den rekkefølgen vannet renner"
    assert bekker.laveste_vei(z, (4, 0), np.zeros(z.shape, bool)) == []


def test_en_bekk_graver_seg_gjennom_en_fylling():
    h = dal()
    h[:, 50:52] += 8  # en vei på tvers av dalen, to blokker høy
    u = tegn(h, linje(20, 35, 48, 60, 80, 99, 101))
    assert (naar_havet(u) & u.ny).sum() == u.ny.sum() and u.ny[39:42, 20:100].any(0).all()
    assert (u.for_ - u.top).max() == 2 and not (u.top > u.for_).any(), "vannet heves aldri over bakken"
    assert u.km == pytest.approx(0.32, abs=0.02)
    h[:, 50:52] += 32
    u = tegn(h, linje(20, 35, 48, 60, 80, 99, 101))
    assert (u.for_ - u.top).max() == 2, "gjennom et fjell graver den seg ikke"


def test_en_beregnet_bekk_henger_sammen_med_elva_i_kartet():
    elv = np.zeros(G.shape, bool)
    elv[39:42, 40:70] = True
    u = tegn(dal(), linje(10, 20, 30, 42, 54, 66, 78, 90, 101), elv)
    assert (naar_havet(u) & u.ny).sum() == u.ny.sum() and u.ny.sum() > 50
    assert not (u.ny & elv).any() and not u.ny[:, 45:65].any(), "langs elva tegnes ingen bekk nummer to"
    side = tegn(dal(), linje(10, 20, 30, 42, 54, 66, r=36) + linje(78, 90, 101, km2=2), elv)
    assert ndi.label(side.vann, RUNDT)[1] == 1, "den øvre bekken når elva, og elva når den nedre"


def test_en_bekk_naar_havet_og_ikke_bare_stranda():
    u = tegn(dal(), linje(20, 40, 60, 84))  # det grove nettet hadde stranda 15 blokker lenger inne
    assert (naar_havet(u) & u.ny).sum() == u.ny.sum() and u.ny[40, 99]
    u = tegn(dal(), linje(20, 40, 60))
    assert not u.ny[:, 61:].any(), "det er for langt til havet til å gjette"


def test_en_stor_bekk_er_bredere():
    smal, bred = (tegn(dal(), linje(20, 60, 101, km2=a)) for a in (1, 30))
    assert smal.ny.sum() * 1.8 < bred.ny.sum()
    assert (naar_havet(bred) & bred.ny).sum() == bred.ny.sum()
