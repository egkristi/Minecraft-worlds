# SPDX-License-Identifier: Apache-2.0
"""Satellittbilder fra EOX, og egne flyfoto."""

import io
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from ..logg import log
from ..motor.rutenett import warp_into


def compact_rgb(rgb):
    out = np.empty(rgb.shape, np.uint8)
    for i in range(3):
        v = rgb[i, ::7, ::7]
        fill = float(np.nanmedian(v)) if np.isfinite(v).any() else 90.0
        out[i] = np.nan_to_num(rgb[i], copy=False, nan=fill)
    return out


def load_rgb(g, cache, kilde, ortho, near):
    import rasterio
    from PIL import Image
    from rasterio.transform import from_origin
    from rasterio.warp import transform_bounds

    R = 20037508.342789244
    layer, z = kilde.lag, kilde.zoom
    ts = 2 * R / 2**z
    b = transform_bounds(g.proj, kilde.projeksjon, *g.bounds, densify_pts=50)
    x0, x1 = int((b[0] + R) // ts), int((b[2] + R) // ts)
    y0, y1 = int((R - b[3]) // ts), int((R - b[1]) // ts)
    mos = np.zeros((3, (y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.uint8)  # float32 ville tatt fire ganger så mye
    mangler = np.ones((y1 - y0 + 1, x1 - x0 + 1), bool)
    jobs = [
        (x, y)
        for x in range(x0, x1 + 1)
        for y in range(y0, y1 + 1)
        if near(transform_bounds(kilde.projeksjon, g.proj, x * ts - R, R - (y + 1) * ts, (x + 1) * ts - R, R - y * ts))
    ]
    log(f"Satellittbilde ({layer}): {len(jobs)} fliser")

    def one(j):
        x, y = j
        p = cache.fil(
            f"{layer}_{z}_{x}_{y}.jpg",
            lambda: cache.http(kilde.tjener.format(layer=layer, z=z, x=x, y=y)),
            lambda d: Image.open(io.BytesIO(d)).load(),
        )
        return j, np.asarray(Image.open(p).convert("RGB"))

    with ThreadPoolExecutor(3) as ex:
        for (x, y), im in ex.map(one, jobs):
            mos[:, (y - y0) * 256 : (y - y0 + 1) * 256, (x - x0) * 256 : (x - x0 + 1) * 256] = im.transpose(2, 0, 1)
            mangler[y - y0, x - x0] = False
    rgb = np.full((3,) + g.shape, np.nan, np.float32)
    tr = from_origin(x0 * ts - R, R - y0 * ts, ts / 256, ts / 256)
    for i in range(3):
        farge = mos[i].astype(np.float32)
        for rad, kol in np.argwhere(mangler) * 256:
            farge[rad : rad + 256, kol : kol + 256] = np.nan
        warp_into(rgb[i], farge, tr, kilde.projeksjon, g, "bilinear")
    del mos, farge
    for f in ortho or []:
        with rasterio.open(f) as d:
            if not d.crs:
                raise RuntimeError(f"{f} mangler georeferanse.")
            o = np.full((3,) + g.shape, np.nan, np.float32)
            valid = d.dataset_mask() > 0
            for i in range(3):
                a = d.read(i + 1).astype(np.float32)
                a[~valid] = np.nan
                warp_into(o[i], a, d.transform, d.crs, g, "average" if d.res[0] < g.s else "bilinear")
        both = np.isfinite(o).all(0) & np.isfinite(rgb).all(0)
        for i in range(3):  # samme fargenivå som satellittbildet, detaljene fra flyfotoet
            if both.sum() > 100:
                p, q = o[i][both], rgb[i][both]
                o[i] = (o[i] - p.mean()) / (p.std() + 1e-3) * (q.std() + 1e-3) + q.mean()
            rgb[i] = np.where(np.isfinite(o[i]), o[i], rgb[i])
    return np.clip(rgb, 0, 255, out=rgb)
