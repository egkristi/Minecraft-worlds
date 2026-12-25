# SPDX-License-Identifier: Apache-2.0
"""Fra kartdata til blokker. Rekkefølgen er en del av resultatet: alle stegene trekker tilfeldige tall fra samme rekke."""

import numpy as np

from ..logg import log
from . import bygarder, bygninger, geologi, overflate, skilt, terreng, vann, vegetasjon, veier
from .kartlag import Kartlag
from .landskap import NOWATER, Landskap
from .omrade import Omrade, Valg
from .rangering import Terskler
from .rutenett import Grid


def build(
    g: Grid,
    kart: Kartlag,
    D: dict,
    main_c,
    other_c,
    cg: Grid,
    G: Grid,
    omr: Omrade,
    valg: Valg,
    rng: np.random.Generator,
    terskler: Terskler | None = None,
) -> Landskap:
    """Bygger landskapet i rutenettet g, som er hele eller en del av verdenen G.

    D er rutenettene fra kildene: dem, chm, frac, flat, sea og rgb, og vekt, som sier hvor sea gjelder. De tas ut av D etter hvert, så minnet
    kan brukes om igjen. main_c og other_c er øya og naboene i det grove rutenettet cg.
    """
    s = g.s
    L = Landskap(g, kart, omr, valg, terskler or Terskler(), rng, D.pop("chm"))
    terreng.kystlinje(L, D.pop("dem"), D.pop("frac"), main_c, other_c, cg, G)
    terreng.sjobunn(L, D.pop("sea"), D.pop("vekt"))
    L.ground = np.where(
        L.land,
        omr.hav + np.round(L.h * valg.hoydefaktor / s),
        omr.hav - np.maximum(1, np.round(L.d * valg.hoydefaktor / s)),
    ).astype(np.int16)
    L.water = np.where(L.land, NOWATER, omr.hav).astype(np.int16)

    bygarder.finn(L, D["rgb"])
    antall_innsjoer = vann.innsjoer(L, D.pop("flat"), D["rgb"][1])
    vann.elver(L, antall_innsjoer)
    skog = overflate.dekke(L, D.pop("rgb"))
    geologi.berg(L)
    overflate.mark(L)
    geologi.funn(L)
    overflate.bunn(L)

    log("Veier, kaier, hus, trær")
    veier.veier(L)
    antall_hus = bygninger.hus(L)
    antall_traer = vegetasjon.vegetasjon(L)
    overflate.undergrunn(L)
    skilt.skilt(L)
    log(f"  {antall_traer} trær, {antall_hus} hus, {len(L.skilt)} stedsskilt, skog kartlagt på {skog:.1%} av landet")
    return L


def samle_objekter(L: Landskap) -> np.ndarray:
    """Enkeltblokkene som rader av (x, y, z, blokk)."""
    return np.concatenate(L.objekter) if L.objekter else np.zeros((0, 4), np.int32)
