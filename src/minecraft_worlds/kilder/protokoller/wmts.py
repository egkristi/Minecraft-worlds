# SPDX-License-Identifier: Apache-2.0
"""Satellittbilder som fliser."""

import io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from ...logg import log
from ...motor.rutenett import warp_into
from ..cache import Kildecache

FLIS_BYTE = 8_000  # median av 3162 fliser i Vest-Finnmark
R = 20037508.342789244  # halve omkretsen av jorda i Web Mercator


class Wmts:
    """Fliser i Web Mercator."""

    LAG = frozenset(("bilde",))

    def __init__(self, kilde, cache: Kildecache):
        self.kilde, self.cache = kilde, cache

    def _omfang(self, g) -> tuple[float, int, int, int, int]:
        """Størrelsen på en flis i meter, og første og siste flis hver vei."""
        from rasterio.warp import transform_bounds

        ts = 2 * R / 2**self.kilde.zoom
        b = transform_bounds(g.proj, self.kilde.projeksjon, *g.bounds, densify_pts=50)
        return ts, int((b[0] + R) // ts), int((b[2] + R) // ts), int((R - b[3]) // ts), int((R - b[1]) // ts)

    def fliser(self, g, near) -> list[tuple[int, int]]:
        """Flisene som dekker g, der near sier at de trengs."""
        from rasterio.warp import transform_bounds

        ts, x0, x1, y0, y1 = self._omfang(g)
        boks = lambda x, y: (x * ts - R, R - (y + 1) * ts, (x + 1) * ts - R, R - y * ts)
        return [
            (x, y)
            for x in range(x0, x1 + 1)
            for y in range(y0, y1 + 1)
            if near(transform_bounds(self.kilde.projeksjon, g.proj, *boks(x, y)))
        ]

    def flis(self, x: int, y: int) -> Path:
        from PIL import Image

        layer, z = self.kilde.lag, self.kilde.zoom
        return self.cache.adresse(
            f"{layer}_{z}_{x}_{y}.jpg",
            self.kilde.tjener.format(layer=layer, z=z, x=x, y=y),
            lambda d: Image.open(io.BytesIO(d)).load(),
            FLIS_BYTE,
        )

    def bilde(self, g, near) -> np.ndarray:
        """Fargene i rutenettet g, som (3, høyde, bredde). NaN der near sier at det ikke trengs."""
        from PIL import Image
        from rasterio.transform import from_origin

        ts, x0, x1, y0, y1 = self._omfang(g)
        mos = np.zeros((3, (y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.uint8)  # float32 ville tatt fire ganger så mye
        mangler = np.ones((y1 - y0 + 1, x1 - x0 + 1), bool)
        jobs = self.fliser(g, near)
        log(f"Satellittbilde ({self.kilde.lag}): {len(jobs)} fliser")

        def one(j):
            return j, np.asarray(Image.open(self.flis(*j)).convert("RGB"))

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
