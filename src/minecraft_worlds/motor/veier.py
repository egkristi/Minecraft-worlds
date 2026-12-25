# SPDX-License-Identifier: Apache-2.0
"""Veier, broer, rullebaner, moloer og kaier."""

import numpy as np

from ..minecraft.blokker import B
from .landskap import NOWATER

STIER = ("path", "footway", "steps", "bridleway")
GRUSVEIER = ("track", "service", "unclassified")
ASFALTERTE = ("residential", "tertiary", "secondary", "primary")


def veier(L):
    """Tegner veiene på bakken, og broene i kartlagt høyde."""
    from rasterio.features import rasterize

    g, s, shape, osm, add = L.g, L.g.s, L.g.shape, L.kart, L.legg
    land, lake, riv, see, ground, water, surf, d = L.land, L.lake, L.riv, L.see, L.ground, L.water, L.surf, L.d
    hav = L.omr.hav
    occupied = lake | riv | see
    bekk = L.over_bekk != NOWATER
    klopp = np.zeros(shape, np.uint8)  # veidekket over bekkene
    bane = osm.mask(["rullebane"], g) & land
    surf[bane] = B["gray_concrete"]
    occupied |= bane
    L.vei, L.sti = bane.copy(), np.zeros(shape, bool)
    broer = []
    for kinds, wd, b in (
        (STIER, 1.5, "coarse_dirt"),
        (GRUSVEIER, 4, "gravel"),
        (ASFALTERTE, 6, "gray_concrete"),
    ):
        ls = [l.buffer(wd / 2) if wd > s else l for l, t in osm.line if t.get("highway") in kinds and "bro" not in t]
        broer += [(l, t["bro"], wd, b) for l, t in osm.line if t.get("highway") in kinds and "bro" in t]
        if ls:
            alt = rasterize(ls, shape, transform=g.tr, all_touched=wd <= s, dtype="uint8").astype(bool)
            m = alt & ~occupied
            surf[m] = B[b]
            over = alt & bekk & ~L.vei
            klopp[over] = B[b]
            if wd > 2:
                occupied |= m
                L.vei |= m | over
            else:
                L.sti |= m | over
    _klopper(L, klopp)
    for l, z_, wd, b in broer:  # bro: dekke i kartlagt høyde der den går over sjø, elv eller dal
        p_ = np.array(l.coords)[:, :2]
        u = np.r_[0, np.cumsum(np.hypot(*np.diff(p_, axis=0).T))]
        q = np.linspace(0, u[-1], max(2, int(u[-1] / s * 2)))
        X, Z = g.cell(np.interp(q, u, p_[:, 0]), np.interp(q, u, p_[:, 1]))
        Y = hav + np.round(np.interp(q, u, z_) / s).astype(int)
        w_ = max(1, round(wd / s))
        X, Z, Y = (
            np.concatenate(v)
            for v in zip(*[(X.astype(int) + i, Z.astype(int) + j, Y) for i in range(w_) for j in range(w_)])
        )
        m = (X >= 0) & (Z >= 0) & (X < g.W) & (Z < g.H)
        X, Z, Y = X[m], Z[m], Y[m]
        (L.vei if wd > 2 else L.sti)[Z, X] = True
        t_ = np.where(water[Z, X] > ground[Z, X], water[Z, X], ground[Z, X])
        m = Y <= t_
        surf[Z[m & ~occupied[Z, X]], X[m & ~occupied[Z, X]]] = B[b]
        m |= occupied[Z, X] & (Y <= t_)
        Y = np.where(occupied[Z, X], np.maximum(Y, t_ + 1), Y)
        m = Y > t_
        if m.any():
            k_ = np.unique(np.stack([X[m], Y[m], Z[m]], 1), axis=0)
            add(k_[:, 0], k_[:, 1], k_[:, 2], B[b])
    molo = [l.buffer(max(3, s)) for l, t in osm.line if t.get("man_made") == "breakwater"]
    if molo:
        m = rasterize(molo, shape, transform=g.tr, dtype="uint8").astype(bool) & see
        ground[m], water[m], surf[m], d[m] = hav + 1, NOWATER, B["cobblestone"], 0
    piers = [l.buffer(max(1.5, s / 2)) for l, t in osm.line if t.get("man_made") == "pier"]
    if piers:
        z, x = np.nonzero(rasterize(piers, shape, transform=g.tr, dtype="uint8").astype(bool) & see)
        add(x, hav + 1, z, B["oak_planks"])
    L.sti &= ~L.vei
    L.occupied = occupied


def _klopper(L, dekke):
    """Veien der den går over en bekk. Vannet renner videre under dekket, som i en stikkrenne."""
    z, x = np.nonzero(dekke)
    y, vann, b = L.over_bekk[z, x], L.water[z, x], dekke[z, x]
    L.fall[z, x] = 0
    i_vannet = y <= vann  # veien ligger i samme høyde som vannflaten
    for v, k in (("gray_concrete", "asfaltklopp"), ("gravel", "grusklopp"), ("coarse_dirt", "grusklopp")):
        m = i_vannet & (b == B[v])
        L.legg(x[m], vann[m], z[m], B[k])
        m = ~i_vannet & (b == B[v])
        L.legg(x[m], y[m], z[m], B[v])
