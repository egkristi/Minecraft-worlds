# SPDX-License-Identifier: Apache-2.0
"""Nasjonal høydemodell fra Kartverket: terreng (DTM) og overflate (DOM)."""

import urllib.parse

import numpy as np

from .cache import is_tiff

CRS = "EPSG:25833"
WCS_DTM = "https://wcs.geonorge.no/skwms1/wcs.hoyde-dtm-nhm-25833"
WCS_DTM_COV = "nhm_dtm_topo_25833"
WCS_DOM = "https://wcs.geonorge.no/skwms1/wcs.hoyde-dom-nhm-25833"
WCS_DOM_COV = "nhm_dom_topo_25833"


def is_dem(d):
    """Tjenesten kan svare med et rutemønster av én og samme høyde. Slike ruter skal ikke lagres."""
    from rasterio.io import MemoryFile

    is_tiff(d)
    with MemoryFile(d) as m, m.open() as r:
        a = r.read(1)[::3, ::3]
    v = a[(a > 0.05) & (a < 3000)]
    if v.size > 2000 and len(np.unique(v)) < min(400, v.size * 0.02):
        raise RuntimeError("Høydetjenesten svarte med en ødelagt rute. Prøv igjen.")


def wcs_tile(cache, kind, q, res):
    url, cov = (WCS_DTM, WCS_DTM_COV) if kind == "dtm" else (WCS_DOM, WCS_DOM_COV)
    n = round((q[2] - q[0]) / res)
    u = (
        url
        + "?"
        + urllib.parse.urlencode(
            dict(
                service="WCS",
                version="1.0.0",
                request="GetCoverage",
                coverage=cov,
                crs=CRS,
                bbox=",".join(f"{v:.0f}" for v in q),
                width=n,
                height=n,
                format="GeoTIFF",
            )
        )
    )
    return cache.fil(f"{kind}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif", lambda: cache.http(u), is_dem)
