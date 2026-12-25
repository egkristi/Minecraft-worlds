# SPDX-License-Identifier: Apache-2.0
"""Trær, gress, tang og tare."""

import numpy as np
from scipy import ndimage as ndi

from ..minecraft.blokker import B

SIKKER_HOYDE_M = 16  # høyere topper kan være master, spir og kraner, og må stå i skog
STOR_M = 13  # høyere trær har krone nedover stammen, og ikke bare i toppen
FRI_HOYDE = 2  # blokker under løvet over en sti eller vei, så det er plass til en spiller


SLAG = {"bjork": ("birch_log", "birch_leaves"), "gran": ("spruce_log", "spruce_leaves")}


def krone(q: int, s: float, slag: str) -> list[tuple[int, int, int, float]]:
    """(dx, dy, dz, andelen av trærne som har løv der) for et tre med q blokker stamme. dy regnes fra toppen av stammen."""
    stor = s < 1.5
    ut = []
    if q * s <= STOR_M:  # fjellbjørk: lav og buskete
        for dy in (-1, 0, 1) if stor else (0, 1):
            for dx in (-2, -1, 0, 1, 2) if stor else (-1, 0, 1):
                for dz in (-2, -1, 0, 1, 2) if stor else (-1, 0, 1):
                    r2 = dx * dx + dz * dz + dy * dy
                    if r2 <= (5 if stor else 1):
                        ut.append((dx, dy, dz, 0.95 if r2 < 2 else 0.7))
        return ut
    bredest = max(1, round((3 if slag == "gran" else 2.5) / s))
    ned = -(q * 4 // 5) if slag == "gran" else -(q // 2)  # grana har greiner nesten ned til bakken
    for dy in range(ned, 2):
        r = min(bredest, max(0, 1 - dy) / 3 * bredest) if slag == "gran" else bredest * (dy < 1)
        for dx in range(-bredest, bredest + 1):
            for dz in range(-bredest, bredest + 1):
                if (r2 := dx * dx + dz * dz) <= r * r + (0.5 if r else 0):
                    ut.append((dx, dy, dz, 0.95 if r2 < 2 else 0.8))
    return ut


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
    R = L.omr.regler
    stamme, lov = (B[k] for k in SLAG[R.treslag])
    if chm is not None:  # ekte trær: topper i overflatemodellen
        c = np.where(ndi.binary_dilation(occupied, iterations=1) | (slope > 48) | L.over_tregrensen, 0, chm).astype(np.float32)  # fmt: skip
        c[(c > R.hoyeste_tre_m) | ((c > SIKKER_HOYDE_M) & ~wood)] = 0
        tz, tx = np.nonzero((c > 1.9) & (c >= ndi.maximum_filter(c, 3)))
        busk = (c > 1.0) & (c <= 1.9) & (veg | wood) & (rng.random(shape, np.float32) < 0.35)
        bz, bx = np.nonzero(busk & ~L.sti)
        add(bx, ground[bz, bx].astype(int) + 1, bz, lov)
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
    ok &= ~L.over_tregrensen[tz, tx]
    tz, tx = tz[ok], tx[ok]
    ty = ground[tz, tx].astype(int)
    surf[tz, tx] = B["grass_block"]
    hi = {1: 5, 2: 3}.get(round(s), 2)
    th_ = np.maximum(1, hi - 1 + rng.integers(0, 2, tz.size))
    if chm is not None:
        hoyest = 9 + round(max(0, R.hoyeste_tre_m - SIKKER_HOYDE_M) * 0.8 / s)
        th_ = np.clip(np.round(chm[tz, tx] / s * 0.8), 1, hoyest).astype(int)
    # løv settes bare over bakken og vannet, og aldri der det er hus
    fritt = np.where(L.hus, np.iinfo(np.int16).max, np.maximum(ground, water) + (L.vei | L.sti) * np.int16(FRI_HOYDE))
    for q in np.unique(th_):  # fjellbjørk: lav og buskete
        m = th_ == q
        X, Y, Z = tx[m], ty[m], tz[m]
        for dx, dy, dz, tett in krone(int(q), s, R.treslag):
            u = rng.random(X.size) < tett
            lx, ly, lz = X[u] + dx, (Y + q + dy)[u], Z[u] + dz
            over = ly > fritt[lz, lx]
            add(lx[over], ly[over], lz[over], lov)
        for i in range(1, q + 1):
            add(X, Y + i, Z, stamme)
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
