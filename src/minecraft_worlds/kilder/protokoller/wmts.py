# SPDX-License-Identifier: Apache-2.0
"""Satellittbilder som fliser."""

import io
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from ...logg import log
from ...motor.rutenett import warp_into
from ..cache import Cache


class Wmts:
    """Fliser i Web Mercator."""

    LAG = frozenset(("bilde",))
    FELLES = False

    def __init__(self, kilde, cache: Cache):
        self.kilde, self.cache = kilde, cache

    def bilde(self, g, near) -> np.ndarray:
        """Fargene i rutenettet g, som (3, høyde, bredde). NaN der near sier at det ikke trengs."""
        from PIL import Image
        from rasterio.transform import from_origin
        from rasterio.warp import transform_bounds

        R = 20037508.342789244
        layer, z = self.kilde.lag, self.kilde.zoom
        ts = 2 * R / 2**z
        b = transform_bounds(g.proj, self.kilde.projeksjon, *g.bounds, densify_pts=50)
        x0, x1 = int((b[0] + R) // ts), int((b[2] + R) // ts)
        y0, y1 = int((R - b[3]) // ts), int((R - b[1]) // ts)
        mos = np.zeros((3, (y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.uint8)  # float32 ville tatt fire ganger så mye
        mangler = np.ones((y1 - y0 + 1, x1 - x0 + 1), bool)
        jobs = [
            (x, y)
            for x in range(x0, x1 + 1)
            for y in range(y0, y1 + 1)
            if near(
                transform_bounds(
                    self.kilde.projeksjon, g.proj, x * ts - R, R - (y + 1) * ts, (x + 1) * ts - R, R - y * ts
                )
            )
        ]
        log(f"Satellittbilde ({layer}): {len(jobs)} fliser")

        def one(j):
            x, y = j
            p = self.cache.fil(
                f"{layer}_{z}_{x}_{y}.jpg",
                lambda: self.cache.http(self.kilde.tjener.format(layer=layer, z=z, x=x, y=y)),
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
            warp_into(rgb[i], farge, tr, self.kilde.projeksjon, g, "bilinear")
        del mos, farge
        return rgb
