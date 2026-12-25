# SPDX-License-Identifier: Apache-2.0
"""Høydedata, kystlinje og sjøbunn."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage as ndi

from ..logg import log
from .bygninger import find_roofs
from .rutenett import dist_to, tiles, warp_into

FLAT = 0.03  # vannflater er flate innenfor dette i laserdata
HOYT_M = 2.0  # står det noe høyere enn dette der, er det ikke vann. Under store bygninger er terrengmodellen helt flat
OVERSIKT_M, GROVT_M = 25.0, 4.0  # meter per punkt i oversikten, og i omgivelsene til det som er med i full detalj


def clean_dem(a, nd):
    a = a.astype(np.float32)
    if nd is not None:
        a[a == np.float32(nd)] = np.nan
    a[(a < -60) | (a > 2600)] = np.nan
    return a


def overview(g, find, crs):
    """Terrenget i 25 m, for å skille land fra sjø."""
    import rasterio

    dem = np.full(g.shape, np.nan, np.float32)
    for q in tiles(g, OVERSIKT_M, None, crs):
        with rasterio.open(find("dtm", q, OVERSIKT_M)) as d:
            warp_into(dem, clean_dem(d.read(1), d.nodata), d.transform, d.crs, g, "average")
    return np.nan_to_num(dem)


def rutene(g, crs, near, use_dom=True, low=None, low_res=GROVT_M) -> list[tuple[str, tuple, float]]:
    """Alle rutene load_terrain spør find om, når den får de samme argumentene."""
    grove = tiles(g, low_res, low, crs) if low is not None else []
    slag = ("dtm", "dom") if use_dom else ("dtm",)
    return [(k, q, low_res) for q in grove for k in ("dtm", "dom")] + [
        (k, q, 1.0) for q in tiles(g, 1.0, near, crs) for k in slag
    ]


def _over_bakken(a, a0, b):
    """Høyden på det som står på bakken: trær og hus. a0 er terrenget a med 0 der målingen mangler."""
    return np.where(a0 > 0.05, np.clip(np.nan_to_num(b - a), 0, 40), 0).astype(np.float32)


def _flatt(a0, c, n, innenfor):
    """Der terrenget er flatt i n × n punkter, og ikke noe høyt står på det. c er None når det ikke er målt."""
    fl = (ndi.maximum_filter(a0, n) - ndi.minimum_filter(a0, n) < innenfor) & (a0 > 0.5)
    if c is not None:
        fl &= ndi.maximum_filter(c, n) < HOYT_M
    return ndi.binary_dilation(fl, np.ones((n, n))).astype(np.float32)


def load_terrain(g, find, crs, near, use_dom=True, low=None, low_res=GROVT_M):
    """Terreng, trehøyde, landandel og vannflate i rutenettet, og takflater som polygoner. Alt fra 1 m laserdata.

    find(slag, rute, oppløsning) gir filen med terreng ("dtm") eller overflate ("dom") i projeksjonen crs."""
    import rasterio

    dem, chm, frac, flat = (np.full(g.shape, np.nan, np.float32) for _ in range(4))
    roofs = []
    if low is not None:  # omgivelser med færre målepunkter, øyene legges oppå
        lj = tiles(g, low_res, low, crs)
        log(f"Omgivelser: {len(lj)} ruter à {low_res:g} m")
        with ThreadPoolExecutor(3) as ex:
            for pa, pb in ex.map(lambda q: (find("dtm", q, low_res), find("dom", q, low_res)), lj):
                with rasterio.open(pa) as d:
                    a, tr, crs = clean_dem(d.read(1), d.nodata), d.transform, d.crs
                with rasterio.open(pb) as d:
                    b = clean_dem(d.read(1), d.nodata)
                a0 = np.nan_to_num(a)
                how = "average" if g.s > low_res * 1.2 else "bilinear"
                warp_into(dem, a, tr, crs, g, how)
                warp_into(frac, (a0 > 0.05).astype(np.float32), tr, crs, g, how)
                c = _over_bakken(a, a0, b)
                warp_into(flat, _flatt(a0, c, 3, 0.06), tr, crs, g, how)
                warp_into(chm, c, tr, crs, g, "nearest")
    jobs = tiles(g, 1.0, near, crs)
    log(f"Høydedata: {len(jobs)} ruter à 2 x 2 km, 1 m, terreng{' og overflate' if use_dom else ''}")

    def get(q):
        return [find(k, q, 1.0) for k in (("dtm", "dom") if use_dom else ("dtm",))]

    with ThreadPoolExecutor(3) as ex:
        for k, ps in enumerate(ex.map(get, jobs), 1):
            with rasterio.open(ps[0]) as d:
                a, tr, crs = clean_dem(d.read(1), d.nodata), d.transform, d.crs
            a0 = np.nan_to_num(a)
            how = "average" if g.s > 1 else "bilinear"
            warp_into(dem, a, tr, crs, g, how)
            warp_into(frac, (a0 > 0.05).astype(np.float32), tr, crs, g, how)
            c = None
            if use_dom:
                with rasterio.open(ps[1]) as d:
                    c = _over_bakken(a, a0, clean_dem(d.read(1), d.nodata))
            warp_into(flat, _flatt(a0, c, 5, FLAT), tr, crs, g, how)
            if c is not None:
                roofs += find_roofs(a0, c, tr, crs, g.proj)
                warp_into(chm, c, tr, crs, g, "max" if g.s > 1 else "bilinear")
            if k % 10 == 0 or k == len(jobs):
                log(f"  {k}/{len(jobs)}")
    keep = []  # rutene overlapper litt
    for p in roofs:
        if not any(p.centroid.distance(q.centroid) < 4 for q in keep):
            keep.append(p)
    frac = np.nan_to_num(frac, copy=False) >= 0.5
    flat = np.nan_to_num(flat, copy=False) > 0.5
    return dem, (np.nan_to_num(chm, copy=False).astype(np.float16) if use_dom else None), frac, flat, keep


def kystlinje(L, dem, frac, main_c, other_c, cg):
    """Hva som er land, og hvor høyt det er. main_c og other_c er øya og naboene i det grove rutenettet cg."""
    g, s = L.g, L.g.s
    log("Kystlinje og øyer")
    cz = np.clip(((cg.n - (g.n - (np.arange(g.H) + 0.5) * s)) / cg.s).astype(int), 0, cg.H - 1)
    cx = np.clip((((g.w + (np.arange(g.W) + 0.5) * s) - cg.w) / cg.s).astype(int), 0, cg.W - 1)
    land = frac >= 0.5
    if not L.valg.naboland:
        lab, n = ndi.label(land, np.ones((3, 3)))
        area = np.bincount(lab.ravel(), minlength=n + 1) * s * s
        hit = np.bincount(lab[main_c[np.ix_(cz, cx)]], minlength=n + 1) * s * s
        edge = np.zeros(n + 1, bool)
        edge[np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))] = True
        far = np.bincount(lab[other_c[np.ix_(cz, cx)]], minlength=n + 1) * s * s
        keep = (hit > 0.3 * area) | ((area < 1.5e6) & ~edge & (far < 0.3 * area))
        keep[0] = False
        land = keep[lab]
        del lab
    h = np.where(land, np.maximum(np.nan_to_num(dem), 0.0), 0).astype(np.float32)
    miss = land & ~np.isfinite(dem)
    if miss.any():
        log(f"  mangler høyde for {miss.sum() / land.sum():.2%} av landet, fyller fra naboene")
        i = ndi.distance_transform_edt(miss, return_distances=False, return_indices=True)
        h[miss] = h[tuple(k[miss] for k in i)]
    if not land.any():
        raise RuntimeError("Det er ikke noe av øya i dette området.")
    log(f"  land {land.sum() * s * s / 1e6:.1f} km², høyeste punkt {h.max():.0f} m")

    L.land, L.h = land, h


def sjobunn(L, sea_d, vekt):
    """Havdybder. vekt sier hvor målte dybder gjelder. Utenfor er det flatt ned mot kanten."""
    g, s, land = L.g, L.g.s, L.land
    log("Sjøbunn")
    dl = dist_to(land) * s
    d = np.where(np.isfinite(sea_d), sea_d, np.minimum(dl * 0.25, 150)).astype(np.float32)
    d = np.clip(d, np.minimum(1.5 + dl * 0.10, 12), 1.5 + dl * 1.1)
    ex, ez = (np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 64, 0, 1).astype(np.float32) for n in (g.W, g.H))
    t = np.minimum(ex[None], ez[:, None]) if vekt is None else vekt
    d = np.minimum(d * t + L.valg.kantdyp * (1 - t), (L.omr.hav + 58) * s)

    L.d = d
