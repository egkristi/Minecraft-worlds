# SPDX-License-Identifier: Apache-2.0
"""Rutenett fra WCS-tjenester, versjon 1.0 og 2.0."""

import urllib.parse
from pathlib import Path

import numpy as np

from ..cache import Cache, is_tiff

Boks = tuple[float, float, float, float]  # vest, sør, øst, nord


def _adresse(tjener: str, sporring) -> str:
    return tjener + "?" + urllib.parse.urlencode(sporring)


def er_hoyder(d: bytes) -> None:
    """Høydetjenesten kan svare med et rutemønster av én og samme høyde. Slike ruter skal ikke lagres."""
    from rasterio.io import MemoryFile

    is_tiff(d)
    with MemoryFile(d) as m, m.open() as r:
        a = r.read(1)[::3, ::3]
    v = a[(a > 0.05) & (a < 3000)]
    if v.size > 2000 and len(np.unique(v)) < min(400, v.size * 0.02):
        raise RuntimeError("Høydetjenesten svarte med en ødelagt rute. Prøv igjen.")


class Wcs10:
    """WCS 1.0. Gir høyder i den oppløsningen det bes om."""

    LAG = frozenset(("terreng", "overflate"))
    FELLES = False

    def __init__(self, kilde, cache: Cache):
        self.kilde, self.cache = kilde, cache

    def rute(self, q: Boks, res: float, crs: str) -> Path:
        """En rute som GeoTIFF. q er i kartprojeksjonen crs, og res er meter per punkt."""
        n = round((q[2] - q[0]) / res)
        u = _adresse(
            self.kilde.tjener,
            dict(
                service="WCS",
                version="1.0.0",
                request="GetCoverage",
                coverage=self.kilde.dekning,
                crs=crs,
                bbox=",".join(f"{v:.0f}" for v in q),
                width=n,
                height=n,
                format="GeoTIFF",
            ),
        )
        navn = self.kilde.cachenavn or self.kilde.navn
        return self.cache.fil(f"{navn}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif", lambda: self.cache.http(u), er_hoyder)


class Wcs20:
    """WCS 2.0. Gir et utsnitt i oppløsningen tjenesten har."""

    LAG = frozenset(("sjobunn",))
    FELLES = False

    def __init__(self, kilde, cache: Cache):
        self.kilde, self.cache = kilde, cache

    def utsnitt(self, g) -> list[Path]:
        """Området rundt rutenettet g som GeoTIFF, i kildens egen projeksjon."""
        from rasterio.warp import transform_bounds

        b = transform_bounds(g.proj, self.kilde.projeksjon, *g.bounds, densify_pts=50)
        m = 0.02 if self.kilde.projeksjon == "EPSG:4326" else 2000  # litt utenfor, så kanten blir jevn
        q = (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
        x, y = self.kilde.akser
        u = _adresse(
            self.kilde.tjener,
            [
                ("service", "WCS"),
                ("version", "2.0.1"),
                ("request", "GetCoverage"),
                ("coverageId", self.kilde.dekning),
                ("format", "image/tiff"),
                ("subset", f"{y}({q[1]:.4f},{q[3]:.4f})"),
                ("subset", f"{x}({q[0]:.4f},{q[2]:.4f})"),
            ],
        )
        navn = f"{self.kilde.cachenavn or self.kilde.navn}_" + "_".join(f"{v:.3f}" for v in q) + ".tif"
        return [self.cache.fil(navn, lambda: self.cache.http(u), is_tiff)]
