# SPDX-License-Identifier: Apache-2.0
"""Landskapet mens det bygges. Hvert steg leser det som er ferdig, og legger til sitt."""

from dataclasses import dataclass, field

import numpy as np

from .kartlag import Kartlag
from .omrade import Omrade, Valg
from .rangering import Terskler
from .rutenett import Grid

NOWATER = -32768  # i vannlaget: ikke vann her


@dataclass
class Landskap:
    """Feltene er rutenett med én verdi per blokk. Et felt som ikke er laget ennå, gir AttributeError."""

    g: Grid
    kart: Kartlag
    omr: Omrade
    valg: Valg
    terskler: Terskler
    rng: np.random.Generator
    chm: np.ndarray | None = None  # høyden på trær og hus over bakken, i meter

    land: np.ndarray = field(init=False)
    h: np.ndarray = field(init=False)  # meter over havet
    d: np.ndarray = field(init=False)  # havdybde i meter
    ground: np.ndarray = field(init=False)  # y for øverste faste blokk
    water: np.ndarray = field(init=False)  # y for vannflaten, eller NOWATER
    lake: np.ndarray = field(init=False)
    riv: np.ndarray = field(init=False)  # elver og bekker
    over_bekk: np.ndarray = field(
        init=False
    )  # y for bakken før en bekk grov seg ned, eller NOWATER der det ikke er bekk
    fall: np.ndarray = field(init=False)  # høyden på fossen oppå vannet
    see: np.ndarray = field(init=False)  # hav

    slope: np.ndarray = field(init=False)  # grader
    lum: np.ndarray = field(init=False)  # lys i bildet, uten fjellskygge
    green: np.ndarray = field(init=False)
    blob: np.ndarray = field(init=False)  # myk støy
    grense: tuple[float, float] = field(init=False)  # hvor grønt som er vegetasjon, og spredningen
    veg: np.ndarray = field(init=False)
    wood: np.ndarray = field(init=False)
    fjell: float = field(init=False)  # meter over havet der fjellet begynner
    over_tregrensen: np.ndarray = field(init=False)
    wet: np.ndarray = field(init=False)
    snow: np.ndarray = field(init=False)
    bre: np.ndarray = field(init=False)
    aker: np.ndarray = field(init=False)
    rock: np.ndarray = field(init=False)
    beach: np.ndarray = field(init=False)

    surf: np.ndarray = field(init=False)  # øverste blokk
    sub: np.ndarray = field(init=False)  # blokkene under
    skin: np.ndarray = field(init=False)  # hvor mange det er av dem
    plant: np.ndarray = field(init=False)
    biome: np.ndarray = field(init=False)
    occupied: np.ndarray = field(init=False)  # vann, bilveier og hus
    vei: np.ndarray = field(init=False)  # bilveier og rullebaner, også over vann
    sti: np.ndarray = field(init=False)
    hus: np.ndarray = field(init=False)
    by: np.ndarray = field(init=False)  # der bygningene står tett, se bygarder.py
    bygard: np.ndarray = field(init=False)
    bygardshoyde: np.ndarray = field(init=False)  # meter over bakken
    taket: np.ndarray = field(init=False)  # blokken på dem
    bygde_hus: list[int] = field(default_factory=list)  # numrene i kart.poly["building"] til husene som fikk plass

    objekter: list = field(default_factory=list)
    skilt: list = field(default_factory=list)

    def legg(self, x, y, z, b):
        """Setter enkeltblokker."""
        x, y, z = np.broadcast_arrays(x, y, z)
        o = np.empty((x.size, 4), np.int32)
        o[:, 0], o[:, 1], o[:, 2], o[:, 3] = x.ravel(), y.ravel(), z.ravel(), b
        self.objekter.append(o)

    def ferdig(self) -> dict[str, np.ndarray]:
        """Lagene som skrives til regionfilene."""
        return {k: getattr(self, k) for k in ("ground", "water", "surf", "sub", "skin", "plant", "fall", "biome")}
