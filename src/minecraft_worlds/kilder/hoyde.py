# SPDX-License-Identifier: Apache-2.0
"""Nasjonal høydemodell fra Kartverket: terreng (DTM) og overflate (DOM)."""

import urllib.parse

import numpy as np

from .cache import is_tiff


def is_dem(d):
    """Tjenesten kan svare med et rutemønster av én og samme høyde. Slike ruter skal ikke lagres."""
    from rasterio.io import MemoryFile

    is_tiff(d)
    with MemoryFile(d) as m, m.open() as r:
        a = r.read(1)[::3, ::3]
    v = a[(a > 0.05) & (a < 3000)]
    if v.size > 2000 and len(np.unique(v)) < min(400, v.size * 0.02):
        raise RuntimeError("Høydetjenesten svarte med en ødelagt rute. Prøv igjen.")


def finner(cache, kilder):
    """En funksjon som gir filen med en rute av terrenget ("dtm") eller overflaten ("dom")."""
    return lambda kind, q, res: wcs_tile(cache, kilder[f"nhm_{kind}"], kind, q, res)


def wcs_tile(cache, kilde, kind, q, res):
    n = round((q[2] - q[0]) / res)
    u = (
        kilde.tjener
        + "?"
        + urllib.parse.urlencode(
            dict(
                service="WCS",
                version="1.0.0",
                request="GetCoverage",
                coverage=kilde.dekning,
                crs=kilde.projeksjon,
                bbox=",".join(f"{v:.0f}" for v in q),
                width=n,
                height=n,
                format="GeoTIFF",
            )
        )
    )
    return cache.fil(f"{kind}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif", lambda: cache.http(u), is_dem)
