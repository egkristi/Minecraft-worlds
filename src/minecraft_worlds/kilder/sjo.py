# SPDX-License-Identifier: Apache-2.0
"""Havdybder i rutenettet til motoren."""

import numpy as np
from scipy import ndimage as ndi

from ..logg import log
from ..motor.rutenett import warp_into
from .valg import Kildevalg


def dybder(g, valg: Kildevalg, hele=None) -> np.ndarray:
    """Meter under havflaten. Der ingen kilde har data er den NaN, og motoren regner dybden av avstanden fra land.

    Der det er land i virkeligheten, men sjø i verdenen, gjelder dybden i den nærmeste sjøen. hele er rutenettet til hele
    verdenen når g er en byggerute. Uten det finner to ruter hver sin nærmeste sjø, og bunnen får et trinn mellom dem."""
    try:
        ut = valg.flett("sjobunn", lambda k: _fra(k, g, hele or g), g.shape)
    except RuntimeError as ex:
        log(f"Uten dybdedata ({ex}). Bruker avstand fra land.")
        ut = None
    return np.full(g.shape, np.nan, np.float32) if ut is None else ut


def _fra(k, g, hele) -> np.ndarray:
    import rasterio

    out = np.full(g.shape, np.nan, np.float32)
    for fil in k.utsnitt(hele):
        with rasterio.open(fil) as d:
            a = d.read(1).astype(np.float32)
            a[(a < -6000) | (a > 3000) | (a == (d.nodata if d.nodata is not None else 1e9))] = np.nan
            a[a >= 0] = np.nan  # bare ekte sjøbunn; land fylles fra kysten
            if np.isfinite(a).any():
                i = ndi.distance_transform_edt(~np.isfinite(a), return_distances=False, return_indices=True)
                a = a[tuple(i)]
                a = ndi.gaussian_filter(a, 1.2)
                warp_into(out, a, d.transform, d.crs or k.kilde.projeksjon, g, "bilinear")
    return -out
