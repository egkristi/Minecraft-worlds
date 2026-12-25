# SPDX-License-Identifier: Apache-2.0
"""Kaiene, og stedene båtene i rute legger til."""

from dataclasses import dataclass

import numpy as np

from ..liv import modeller
from ..liv.seilas import skrog
from .bygninger import finn
from .terreng import Kyst


@dataclass
class Kaier:
    xz: np.ndarray
    nr: np.ndarray  # kaia hver kolonne hører til
    fast: np.ndarray  # én verdi for hver kai: om den ligger inntil land
    til_land: np.ndarray  # meter fra den nærmeste enden av kaia til land


def kaiene(kai: np.ndarray, til_land: Kyst) -> Kaier:
    """kai er (x, z, inntil land) for hver kolonne."""
    h = finn(kai[:, :2])
    fast = np.zeros(h.antall, bool)
    np.logical_or.at(fast, h.nr, kai[:, 2] > 0)
    borte = np.full(h.antall, np.inf)
    if len(kai):
        np.minimum.at(borte, h.nr, til_land(kai[:, 0], kai[:, 1]))
    return Kaier(h.xz, h.nr, fast, np.where(fast, 0, borte))


@dataclass
class Stopp:
    navn: str
    x: float
    z: float
    rute: str
    til_kai: float  # meter fra skroget. Uendelig når det ikke er noen kaier
    til_land: float
    kai_til_land: float  # for den nærmeste kaia
    ved: float  # meter fra stoppestedet i planen til der båten ligger stille


def stoppene(rute: dict, modell: str, p: np.ndarray, kaier: Kaier, til_land: Kyst, s: float) -> list[Stopp]:
    """Målene for hvert stopp på en rute. p er (x, z, retning) for hvert steg i seilasen."""
    from scipy.spatial import cKDTree

    stille = np.flatnonzero(np.hypot(*np.diff(p[:, :2], axis=0).T) < 0.01)
    ligger = p[stille] if len(stille) else p
    ut = []
    for navn, x, z in rute["stopp"]:
        d = np.hypot(ligger[:, 0] - x, ligger[:, 1] - z)
        k = int(d.argmin())
        q = skrog(ligger[k : k + 1], *modeller.storrelse(modell))[0]
        kai, kai_land = np.inf, np.inf
        if len(kaier.xz):
            avstand, nr = cKDTree(kaier.xz + 0.5).query(q)
            kai, kai_land = float(avstand.min()) * s, float(kaier.til_land[kaier.nr[nr[avstand.argmin()]]])
        ut.append(
            Stopp(navn, x, z, rute["navn"], kai, float(til_land(q[:, 0], q[:, 1]).min()), kai_land, float(d[k]) * s)
        )
    return ut
