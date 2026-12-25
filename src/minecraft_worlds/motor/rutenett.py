# SPDX-License-Identifier: Apache-2.0
"""Rutenettet verdenen bygges i, og det som regnes ut fra det."""

import math

import numpy as np
from scipy import ndimage as ndi

LAND_M = 0.3  # høyere enn dette er land i oversikten over høydene


class Grid:
    """x øst, z sør. (w, n) er nordvestre hjørne i lokale meter, s er meter per blokk, og proj er kartprojeksjonen."""

    def __init__(self, w: float, n: float, W: int, H: int, s: float, proj: str):
        from rasterio.transform import from_origin

        self.w, self.n, self.W, self.H, self.s = w, n, W, H, s
        self.proj = proj
        self.shape = (H, W)
        self.tr = from_origin(w, n, s, s)
        self.bounds = (w, n - H * s, w + W * s, n)

    def cell(self, x, y):
        return (np.asarray(x) - self.w) / self.s, (self.n - np.asarray(y)) / self.s


def til_lokal(proj: str):
    """Regner fra GPS (lengde, bredde) til lokale meter."""
    from pyproj import Transformer

    return Transformer.from_crs("EPSG:4326", proj, always_xy=True)


def main_island(land, g, punkt):
    x, y = til_lokal(g.proj).transform(*punkt)
    cx, cz = (int(v) for v in g.cell(x, y))
    lab, n = ndi.label(land, np.ones((3, 3)))
    if not n:
        raise RuntimeError("Fant ikke noe land i høydemodellen.")
    l = lab[cz, cx] if 0 <= cz < g.H and 0 <= cx < g.W else 0
    return lab == (l or np.argmax(np.bincount(lab.ravel())[1:]) + 1)


def naermeste_land(land: np.ndarray) -> np.ndarray:
    """(rad, kolonne) for den nærmeste cellen med land, for hver celle i et rutenett."""
    return ndi.distance_transform_edt(~land, return_distances=False, return_indices=True)


def near_grid(mask, g, cg, pad):
    """Er det land fra oversiktsmasken i nærheten av en boks (lokale meter)?"""
    fat = ndi.binary_dilation(mask, iterations=max(1, int(pad / cg.s)))

    def f(b):
        x0, z0 = cg.cell(b[0], b[3])
        x1, z1 = cg.cell(b[2], b[1])
        return fat[max(0, int(z0)) : max(0, int(z1) + 1), max(0, int(x0)) : max(0, int(x1) + 1)].any()

    return f


def tiles(g, res, near, crs, ov=8):
    """Rutene i en kildes projeksjon som dekker g, med litt overlapp."""
    from rasterio.warp import transform_bounds

    span = 2000 * res
    b = transform_bounds(g.proj, crs, *g.bounds, densify_pts=50)
    q = [
        (i * span - ov * res, j * span - ov * res, (i + 1) * span + ov * res, (j + 1) * span + ov * res)
        for i in range(math.floor(b[0] / span), math.ceil(b[2] / span))
        for j in range(math.floor(b[1] / span), math.ceil(b[3] / span))
    ]
    return [t for t in q if near is None or near(transform_bounds(crs, g.proj, *t))]


def warp_into(dst, src, src_tr, src_crs, g, how, nodata=np.nan):
    """Projiserer ett kildebilde inn i dst, bare i vinduet det dekker."""
    from rasterio.enums import Resampling
    from rasterio.transform import array_bounds, from_origin
    from rasterio.warp import reproject, transform_bounds

    b = transform_bounds(src_crs, g.proj, *array_bounds(src.shape[-2], src.shape[-1], src_tr))
    c0, r0 = max(0, int((b[0] - g.w) / g.s) - 1), max(0, int((g.n - b[3]) / g.s) - 1)
    c1, r1 = min(g.W, int((b[2] - g.w) / g.s) + 2), min(g.H, int((g.n - b[1]) / g.s) + 2)
    if c1 <= c0 or r1 <= r0:
        return
    tmp = np.full((r1 - r0, c1 - c0), np.nan, np.float32)
    reproject(
        src.astype(np.float32, copy=False),
        tmp,
        src_transform=src_tr,
        src_crs=src_crs,
        src_nodata=nodata,
        dst_nodata=np.nan,
        dst_transform=from_origin(g.w + c0 * g.s, g.n - r0 * g.s, g.s, g.s),
        dst_crs=g.proj,
        resampling=getattr(Resampling, how),
    )
    v = dst[r0:r1, c0:c1]
    ok = np.isfinite(tmp)
    v[ok] = tmp[ok]


def upsample(a, cg, g):
    """Grov maske (0..1) inn i et fint rutenett, med myk overgang."""
    z = (cg.n - (g.n - (np.arange(g.H) + 0.5) * g.s)) / cg.s - 0.5
    x = ((g.w + (np.arange(g.W) + 0.5) * g.s) - cg.w) / cg.s - 0.5
    z, x = np.clip(z, 0, cg.H - 1.001), np.clip(x, 0, cg.W - 1.001)
    z0, x0 = z.astype(int), x.astype(int)
    fz, fx = (z - z0).astype(np.float32)[:, None], (x - x0).astype(np.float32)[None]
    a = a.astype(np.float32)
    return (a[np.ix_(z0, x0)] * (1 - fz) + a[np.ix_(z0 + 1, x0)] * fz) * (1 - fx) + (
        a[np.ix_(z0, x0 + 1)] * (1 - fz) + a[np.ix_(z0 + 1, x0 + 1)] * fz
    ) * fx


def dist_to(mask):
    """Avstand i celler til nærmeste True. Nøyaktig nær kanten, grovere langt unna, så store øyer får plass i minnet."""
    if not mask.any():
        return np.full(mask.shape, 1e6, np.float32)
    if mask.size <= 1.5e7:
        return ndi.distance_transform_edt(~mask).astype(np.float32)
    f = math.ceil(math.sqrt(mask.size / 1.5e7))
    H, W = mask.shape
    pad, st = 64, 2048
    h, w = -(-H // f), -(-W // f)
    grov = np.zeros((h, w), bool)
    zz, xx = np.nonzero(mask)
    grov[zz // f, xx // f] = True
    del zz, xx  # også én enkelt celle teller
    far = ndi.distance_transform_edt(~grov).astype(np.float32) * f
    out = np.repeat(np.repeat(far, f, 0), f, 1)[:H, :W]
    del far
    for z in range(0, H, st):
        for x in range(0, W, st):
            a, c = max(0, z - pad), max(0, x - pad)
            m = mask[a : z + st + pad, c : x + st + pad]
            if not m.any():
                continue
            v = ndi.distance_transform_edt(~m)[z - a : z - a + st, x - c : x - c + st]
            o = out[z : z + st, x : x + st]
            n = v < pad
            o[n] = v[n]
    return out


def stoy(g, celle, nr):
    """Myk støy som er bundet til stedet, slik at naboruter i en stor verden passer sammen."""
    c = celle * g.s
    x = (g.w + (np.arange(g.W) + 0.5) * g.s) / c
    z = -(g.n - (np.arange(g.H) + 0.5) * g.s) / c
    ix, iz = math.floor(x[0]), math.floor(z[0])
    X, Z = np.arange(ix, math.floor(x[-1]) + 2), np.arange(iz, math.floor(z[-1]) + 2)
    k = (X[None].astype(np.int64) * 73856093 ^ Z[:, None].astype(np.int64) * 19349663 ^ nr * 83492791).astype(np.uint64)

    def u(k, m):
        k = (k ^ (k >> np.uint64(30))) * np.uint64(m)
        k = (k ^ (k >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return ((k ^ (k >> np.uint64(31))) >> np.uint64(11)).astype(np.float64) / 2**53

    a = (
        np.sqrt(-2 * np.log(u(k, 0xBF58476D1CE4E5B9) + 1e-12))
        * np.cos(2 * np.pi * u(k + np.uint64(7919), 0xD6E8FEB86659FD93))
    ).astype(np.float32)
    xi, zi = np.floor(x).astype(int), np.floor(z).astype(int)
    fx, fz = (x - xi).astype(np.float32)[None], (z - zi).astype(np.float32)[:, None]
    xi -= ix
    zi -= iz
    top = a[zi] * (1 - fz) + a[zi + 1] * fz
    return top[:, xi] * (1 - fx) + top[:, xi + 1] * fx
