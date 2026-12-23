# SPDX-License-Identifier: Apache-2.0
"""Grenser og fordelinger: hvor mørkt berg er mørkt, og hvilken blokk det blir."""

import numpy as np

from ..minecraft.blokker import B


class Terskler:
    """Grenser som må være like i hele verdenen. En stor verden bygges i flere deler, og da regnes de ut én gang først."""

    def __init__(self, faste: dict | None = None):
        self.faste = faste or {}
        self.funnet: dict = {}

    def hent(self, navn: str, regn):
        """Den faste grensen, eller den som regnes ut her."""
        if navn in self.faste:
            return self.faste[navn]
        self.funnet[navn] = regn()
        return self.funnet[navn]


def otsu(v):
    if np.ptp(v) < 1e-6:
        return float(v[0])
    h, e = np.histogram(v, 256)
    c = (e[1:] + e[:-1]) / 2
    w = np.cumsum(h)
    m = np.cumsum(h * c)
    with np.errstate(all="ignore"):
        return c[np.nanargmax((m[-1] * w / w[-1] - m) ** 2 / (w * (w[-1] - w)))]


def ranked(v, sel, noise, rng, terskler, key):
    """Rangerer v (0..1) blant de valgte cellene, med litt støy så overgangene ikke blir striper."""
    x = v[sel]
    s = terskler.hent(key, lambda: np.sort(x[rng.integers(0, x.size, min(200000, x.size))]))
    return np.clip(np.searchsorted(s, x) / len(s) + rng.normal(0, noise, x.size), 0, 0.99999)


def pick(rank, table):
    return np.array([B[k] for k, _ in table], np.uint8)[
        np.searchsorted(np.cumsum([p for _, p in table])[:-1], rank, side="right")
    ]
