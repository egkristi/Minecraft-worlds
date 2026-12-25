# SPDX-License-Identifier: Apache-2.0
"""Trær, gress, tang og tare."""

import numpy as np
from scipy import ndimage as ndi

from ..minecraft.blokker import B

FRI_HOYDE = 2  # blokker under løvet over en sti eller vei, så det er plass til en spiller


def vegetasjon(L):
    """Trær der laseren traff dem, og lav vegetasjon på land og i sjøen. Gir antallet trær."""
    g, s, shape, rng, chm, add = L.g, L.g.s, L.g.shape, L.rng, L.chm, L.legg
    h, d, land, see, ground, water, surf, occupied = L.h, L.d, L.land, L.see, L.ground, L.water, L.surf, L.occupied
    veg, wood, slope, green, beach, aker, blob = L.veg, L.wood, L.slope, L.green, L.beach, L.aker, L.blob
    th, sd = L.grense
    hav = L.omr.hav
    k = 3 if s >= 3 else 4 if s >= 2 else 5
    ch, cw = g.H // k, g.W // k
    tz = (np.arange(ch)[:, None] * k + rng.integers(0, k, (ch, cw))).ravel()
    tx = (np.arange(cw)[None] * k + rng.integers(0, k, (ch, cw))).ravel()
    prob = (
        1
        if chm is not None
        else np.where(
            wood[tz, tx],
            0.55,
            np.where(veg[tz, tx] & (h[tz, tx] < 110) & (slope[tz, tx] < 30) & (green[tz, tx] > th + sd), 0.02, 0),
        )
    )
    if chm is not None:  # ekte trær: topper i overflatemodellen
        c = np.where(ndi.binary_dilation(occupied, iterations=1) | (slope > 48) | (h > 420), 0, chm).astype(np.float32)
        c[c > 16] = 0
        tz, tx = np.nonzero((c > 1.9) & (c >= ndi.maximum_filter(c, 3)))
        busk = (c > 1.0) & (c <= 1.9) & (veg | wood) & (rng.random(shape, np.float32) < 0.35)
        bz, bx = np.nonzero(busk & ~L.sti)
        add(bx, ground[bz, bx].astype(int) + 1, bz, B["birch_leaves"])
    ok = (
        (rng.random(tz.size) < prob)
        & ~occupied[tz, tx]
        & ~L.sti[tz, tx]
        & ~beach[tz, tx]
        & (tz > 2)
        & (tx > 2)
        & (tz < g.H - 3)
        & (tx < g.W - 3)
    )
    ok &= ~aker[tz, tx]
    ok &= h[tz, tx] < 420
    tz, tx = tz[ok], tx[ok]
    ty = ground[tz, tx].astype(int)
    surf[tz, tx] = B["grass_block"]
    hi = {1: 5, 2: 3}.get(round(s), 2)
    th_ = np.maximum(1, hi - 1 + rng.integers(0, 2, tz.size))
    if chm is not None:
        th_ = np.clip(np.round(chm[tz, tx] / s * 0.8), 1, 9).astype(int)
    # løv settes bare over bakken og vannet, og aldri der det er hus
    fritt = np.where(L.hus, np.iinfo(np.int16).max, np.maximum(ground, water) + (L.vei | L.sti) * np.int16(FRI_HOYDE))
    for q in np.unique(th_):  # fjellbjørk: lav og buskete
        m = th_ == q
        X, Y, Z = tx[m], ty[m], tz[m]
        big = s < 1.5
        for dy in (-1, 0, 1) if big else (0, 1):
            for dx in (-2, -1, 0, 1, 2) if big else (-1, 0, 1):
                for dz in (-2, -1, 0, 1, 2) if big else (-1, 0, 1):
                    r2 = dx * dx + dz * dz + dy * dy
                    if r2 > (5 if big else 1):
                        continue
                    u = rng.random(X.size) < (0.95 if r2 < 2 else 0.7)
                    lx, ly, lz = X[u] + dx, (Y + q + dy)[u], Z[u] + dz
                    over = ly > fritt[lz, lx]
                    add(lx[over], ly[over], lz[over], B["birch_leaves"])
        for i in range(1, q + 1):
            add(X, Y + i, Z, B["birch_log"])
    plant = np.zeros(shape, np.uint8)
    r = rng.random(shape, np.float32)
    gr = land & (surf == B["grass_block"]) & (water <= ground)
    plant[gr & (r < 0.16)] = B["short_grass"]
    plant[gr & (r > 0.975)] = B["fern"]
    plant[tz, tx] = 0
    shallow = see & (d > 3) & (d < 18) & (blob > 0.2)
    plant[shallow & (r < 0.06)] = B["seagrass"]
    kz, kx = np.nonzero(shallow & (r > 0.93))
    base = ground[kz, kx].astype(int)
    ln = np.maximum(1, ((hav - base) * rng.uniform(0.4, 0.95, kz.size)).astype(int))
    for i in range(1, (ln.max() if ln.size else 0) + 1):
        m = ln >= i
        add(kx[m & (ln > i)], (base + i)[m & (ln > i)], kz[m & (ln > i)], B["kelp_plant"])
        e = ln == i
        add(kx[e], (base + i)[e], kz[e], B["kelp"])
    L.plant = plant
    return len(tz)
