# SPDX-License-Identifier: Apache-2.0
"""Høyder, kystlinje, vannflater og skjøter, målt i halv oppløsning."""

from dataclasses import dataclass

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from ..motor.landskap import NOWATER

VANN_M2 = 5000  # mindre vann enn dette kan mangle i kartet


@dataclass
class Skjot:
    """Høydespranget over skjøtene i én retning, og over naboceller like ved."""

    antall: int
    paa: float
    ved: float


class Kyst:
    """Meter til kystlinja fra et punkt på land eller i sjøen.

    Kystlinja er de ytterste sjøcellene. En stor verden har nesten 200 millioner celler, og bare noen få av dem det spørres om."""

    def __init__(self, sjo: np.ndarray, s: float):
        """sjo er i halv oppløsning, og s er meter per blokk."""
        self.s, self.form = s, sjo.shape
        self.tre = cKDTree(np.argwhere(sjo ^ ndi.binary_erosion(sjo, border_value=1)))  # kartkanten er ikke land

    def __call__(self, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        """x og z er blokker."""
        celler = [np.clip((np.asarray(v) // 2).astype(int), 0, n - 1) for v, n in zip((z, x), self.form)]
        return self.tre.query(np.stack(celler, -1))[0] * 2 * self.s


def hoydeavvik(bakke: np.ndarray, punkter: np.ndarray, hav: int, s: float) -> np.ndarray:
    """Meter fra hvert høydepunkt (x, z, moh.) til det høyeste av de ni nærmeste cellene."""
    i, j = (punkter[:, 1] // 2).astype(int), (punkter[:, 0] // 2).astype(int)
    hoy = np.max([bakke[i + a, j + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)
    return np.abs((hoy - hav) * s - punkter[:, 2])


def skjoter(bakke: np.ndarray, med: np.ndarray, rute: int, akse: int) -> Skjot:
    """rute er bredden på en byggerute i celler. akse 1 er skjøter som går nord–sør, og 0 er de som går øst–vest."""
    if akse == 0:
        bakke, med = bakke.T, med.T
    s = np.arange(rute, bakke.shape[1], rute) - 1
    if not len(s):
        return Skjot(0, 0.0, 0.0)

    def sprang(k: np.ndarray) -> float:
        a, b = bakke[::4, k].astype(np.int32), bakke[::4, k + 1].astype(np.int32)
        m = med[::4, k] & med[::4, k + 1]
        return float(np.abs(a - b)[m].mean()) if m.any() else 0.0

    ved = np.r_[s - 9, s + 9]
    return Skjot(len(s), sprang(s), sprang(ved[ved + 1 < bakke.shape[1]]))


def ukjente_vann(vann: np.ndarray, kartlagt: np.ndarray, hav: int, s: float) -> list[tuple[int, int, int]]:
    """(m², x, z) for vannene over VANN_M2 som ikke finnes i kartet, de største først. s er meter per blokk."""
    brede = ndi.binary_opening((vann != NOWATER) & (vann != hav), np.ones((3, 3)))  # uten bekker
    nr, n = ndi.label(brede)
    if not n:
        return []
    i_vann = nr[brede]
    celler = np.bincount(i_vann, minlength=n + 1)
    kjent = np.bincount(i_vann, kartlagt[brede], n + 1) / np.maximum(celler, 1)
    m2 = celler * (2 * s) ** 2
    ut = np.flatnonzero((m2 >= VANN_M2) & (kjent < 0.05))
    steder = ndi.find_objects(nr)
    midt = lambda i: [q.start + q.stop for q in steder[i - 1]]
    return sorted(((round(float(m2[i])), midt(i)[1], midt(i)[0]) for i in ut), reverse=True)
