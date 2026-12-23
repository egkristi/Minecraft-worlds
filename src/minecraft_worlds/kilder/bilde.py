# SPDX-License-Identifier: Apache-2.0
"""Farger fra satellittbilder og egne flyfoto."""

import numpy as np

from .protokoller import LokalFil
from .valg import Kildevalg


def compact_rgb(rgb):
    out = np.empty(rgb.shape, np.uint8)
    for i in range(3):
        v = rgb[i, ::7, ::7]
        fill = float(np.nanmedian(v)) if np.isfinite(v).any() else 90.0
        out[i] = np.nan_to_num(rgb[i], copy=False, nan=fill)
    return out


def farger(g, valg: Kildevalg, near) -> np.ndarray:
    """Rødt, grønt og blått fra 0 til 255 i rutenettet g. Egne bilder legges oppå de andre, med samme fargenivå."""
    form = (3, *g.shape)
    alle = valg.kilder("bilde")
    egne = [k for k in alle if isinstance(k, LokalFil)]
    rgb = valg.flett("bilde", lambda k: k.bilde(g, near), form, [k for k in alle if k not in egne])
    if rgb is None:
        rgb = np.full(form, np.nan, np.float32)
    for k in reversed(egne):  # den første i listen ligger øverst
        o = k.bilde(g, near)
        valg.noter(k, "bilde")
        both = np.isfinite(o).all(0) & np.isfinite(rgb).all(0)
        for i in range(3):  # samme fargenivå som satellittbildet, detaljene fra flyfotoet
            if both.sum() > 100:
                p, q = o[i][both], rgb[i][both]
                o[i] = (o[i] - p.mean()) / (p.std() + 1e-3) * (q.std() + 1e-3) + q.mean()
            rgb[i] = np.where(np.isfinite(o[i]), o[i], rgb[i])
    return np.clip(rgb, 0, 255, out=rgb)
