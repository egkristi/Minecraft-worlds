# SPDX-License-Identifier: Apache-2.0
"""Sammenligner husene i den ferdige verdenen med registrerte bygninger, og med grunnflatene i N50."""

import math
from dataclasses import dataclass

import numpy as np

from .maaling import INNTIL_VANN

BY_M, BY = 100, 0.3  # målt: 0,65 til 0,77 i tre bysentre, og 0,22 i et villastrøk
TREFF_M = 10  # et bygningspunkt har et hus når det er så nær


@dataclass
class Hus:
    """Husene i verdenen, funnet i blokkene. En kolonne er med når den har vegg eller tak."""

    xz: np.ndarray  # alle kolonnene
    nr: np.ndarray  # huset hver av dem hører til
    antall: int


def finn(xz: np.ndarray) -> Hus:
    """Kolonner som ligger inntil hverandre, er samme hus. Hus som står vegg i vegg, blir ett."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    if not len(xz):
        return Hus(xz, np.zeros(0, int), 0)
    par = cKDTree(xz).query_pairs(1.5, output_type="ndarray")
    n, nr = connected_components(
        coo_matrix((np.ones(len(par), bool), (par[:, 0], par[:, 1])), (len(xz), len(xz))), directed=False
    )
    return Hus(xz, nr, int(n))


def i_by(punkter: np.ndarray, xz: np.ndarray, s: float) -> np.ndarray:
    """Om hvert punkt (x, z) er i tett by: Bygninger dekker mer enn BY av området rundt. xz er alle kolonnene med hus."""
    from scipy.spatial import cKDTree

    if not len(xz):
        return np.zeros(len(punkter), bool)
    r = BY_M / s
    return cKDTree(xz).query_ball_point(punkter, r, return_length=True) > BY * np.pi * r * r


def i_vann(hus: Hus, inntil: np.ndarray) -> np.ndarray:
    """Husene som har ferskvann på alle kanter. inntil er det maaling fant ved siden av hver kolonne."""
    ved = np.zeros(hus.antall, np.int32)
    np.bitwise_or.at(ved, hus.nr, inntil)
    return ved == INNTIL_VANN


def avstander(punkter: np.ndarray, hus: Hus, s: float) -> np.ndarray:
    """Meter fra hvert bygningspunkt (x, z i blokker) til nærmeste vegg eller tak. 0 når det er inne i huset."""
    from scipy.spatial import cKDTree

    if not hus.antall:
        return np.full(len(punkter), np.inf)
    _, i = cKDTree(hus.xz + 0.5).query(punkter)
    return np.hypot(*np.maximum(np.abs(hus.xz[i] + 0.5 - punkter) - 0.5, 0).T) * s


def _retning(p: np.ndarray) -> tuple[float, float]:
    """(grader fra 0 til 180, hvor avlang den er) for den lengste aksen i en sky av punkter."""
    v, a = np.linalg.eigh(np.cov(p.T) + np.eye(2) / 12)  # hver kolonne er en hel blokk
    return math.degrees(math.atan2(a[1, 1], a[0, 1])) % 180, math.sqrt(v[1] / v[0])


@dataclass
class Grunnflater:
    """Hus målt mot grunnflatene. En flate uten hus har NaN."""

    dekket: np.ndarray  # andelen av flaten som har hus
    forhold: np.ndarray  # arealet av huset delt på arealet av flaten
    vinkel: np.ndarray  # grader mellom lengderetningene. Bare for avlange flater


def mot_flater(flater: list, hus: Hus, s: float, avlang: float = 1.3) -> Grunnflater:
    """flater er polygoner i blokker, med x mot øst og z mot sør."""
    from scipy.spatial import cKDTree
    from shapely import contains_xy

    ut = np.full((3, len(flater)), np.nan)
    if not hus.antall:
        ut[0] = 0
        return Grunnflater(*ut)
    tre = cKDTree(hus.xz + 0.5)
    kolonner = np.bincount(hus.nr)
    i_hus = np.argsort(hus.nr, kind="stable")
    fra = np.r_[0, np.cumsum(kolonner)]
    for k, f in enumerate(flater):
        w, n, e, so = f.bounds
        x, z = np.meshgrid(np.arange(math.floor(w), math.ceil(e)) + 0.5, np.arange(math.floor(n), math.ceil(so)) + 0.5)
        inne = contains_xy(f, x.ravel(), z.ravel())
        celler = np.stack([x.ravel(), z.ravel()], 1)[inne]
        if not len(celler):
            celler = np.array([[f.centroid.x, f.centroid.y]])
        d, i = tre.query(celler)
        treff = d < 0.75
        ut[0, k] = treff.mean()
        if not treff.any():
            continue
        nr = np.bincount(hus.nr[i[treff]]).argmax()
        ut[1, k] = kolonner[nr] / f.area
        q = np.asarray(f.minimum_rotated_rectangle.exterior.coords)
        a, b = q[1] - q[0], q[2] - q[1]
        lang = a if np.hypot(*a) > np.hypot(*b) else b
        egen = hus.xz[i_hus[fra[nr] : fra[nr + 1]]] + 0.5
        if max(np.hypot(*a), np.hypot(*b)) < avlang * min(np.hypot(*a), np.hypot(*b)) or len(egen) < 4:
            continue
        grader, forhold = _retning(egen)
        if forhold > 1.1:
            v = abs(grader - math.degrees(math.atan2(lang[1], lang[0]))) % 180
            ut[2, k] = min(v, 180 - v)
    return Grunnflater(*ut)
