# SPDX-License-Identifier: Apache-2.0
"""Havdybder fra EMODnet."""

import urllib.parse

import numpy as np
from scipy import ndimage as ndi

from ..motor.rutenett import warp_into
from .cache import is_tiff

WCS_SEA = "https://ows.emodnet-bathymetry.eu/wcs"


def load_sea(g, cache):
    import rasterio
    from rasterio.warp import transform_bounds

    b = transform_bounds(g.proj, "EPSG:4326", *g.bounds, densify_pts=50)
    q = (b[0] - 0.02, b[1] - 0.02, b[2] + 0.02, b[3] + 0.02)
    u = (
        WCS_SEA
        + "?"
        + urllib.parse.urlencode(
            [
                ("service", "WCS"),
                ("version", "2.0.1"),
                ("request", "GetCoverage"),
                ("coverageId", "emodnet__mean"),
                ("format", "image/tiff"),
                ("subset", f"Lat({q[1]:.4f},{q[3]:.4f})"),
                ("subset", f"Long({q[0]:.4f},{q[2]:.4f})"),
            ]
        )
    )
    out = np.full(g.shape, np.nan, np.float32)
    name = "sjo_" + "_".join(f"{v:.3f}" for v in q) + ".tif"
    with rasterio.open(cache.fil(name, lambda: cache.http(u), is_tiff)) as d:
        a = d.read(1).astype(np.float32)
        a[(a < -6000) | (a > 3000) | (a == (d.nodata if d.nodata is not None else 1e9))] = np.nan
        a[a >= 0] = np.nan  # bare ekte sjøbunn; land fylles fra kysten
        if np.isfinite(a).any():
            i = ndi.distance_transform_edt(~np.isfinite(a), return_distances=False, return_indices=True)
            a = a[tuple(i)]
            a = ndi.gaussian_filter(a, 1.2)
            warp_into(out, a, d.transform, d.crs or "EPSG:4326", g, "bilinear")
    return -out
