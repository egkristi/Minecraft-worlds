# SPDX-License-Identifier: Apache-2.0
"""Deler en stor verden i byggeruter som passer sammen.

Hver rute bygges med overlapp, så trær, hus og vann ved kanten blir likt fra begge sider. Grensene som må være like overalt,
regnes ut én gang av hele verdenen i et grovere rutenett.
"""

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

from .kartlag import Kartlag
from .landskap import Landskap
from .rangering import Terskler
from .rutenett import Grid

MAKS_KOLONNER = 200_000_000  # større enn dette får ikke plass i minnet på en vanlig maskin, og må bygges i ruter
MAKS_GROVT = 100_000_000
REGIONER = 10  # så stor er hver rute når verdenen ikke sier noe annet
OVERLAPP_M = 1024
FRO_AVSTAND = 1_000_000  # mellom rekkene til to verdener med hvert sitt frø


@dataclass(frozen=True)
class Rute:
    """En byggerute. i og j er regionen i nordvest, og g er rutenettet med overlapp."""

    i: int
    j: int
    w: int  # blokker uten overlapp
    h: int
    overlapp: int
    g: Grid

    @property
    def navn(self) -> str:
        return f"{self.i}_{self.j}"

    @property
    def kjerne(self) -> tuple[slice, slice]:
        """Delen av rutenettet som er uten overlapp."""
        p = self.overlapp
        return np.s_[p : p + self.h, p : p + self.w]

    def inne(self, x, z):
        """Hvilke punkter i rutenettet som er i kjernen."""
        p = self.overlapp
        return (x >= p) & (z >= p) & (x < p + self.w) & (z < p + self.h)

    @property
    def halv(self) -> tuple[slice, slice]:
        """Plassen til kjernen i lagene for hele verdenen, som er i halv oppløsning."""
        z, x = self.j * 256, self.i * 256
        return np.s_[z : z + self.h // 2, x : x + self.w // 2]


@dataclass(frozen=True)
class Deling:
    """Hvordan verdenen G deles. Ruter og overlapp er i regioner og blokker."""

    G: Grid
    regioner: int
    overlapp: int

    @classmethod
    def av(cls, G: Grid, ruter: dict | None) -> "Deling | None":
        """Delingen som er bestemt, eller en som passer når G er for stort. None når alt kan bygges i ett stykke."""
        if ruter:
            d = cls(G, ruter["regioner"], ruter["overlapp_blokker"])
        elif G.W * G.H > MAKS_KOLONNER:
            d = cls(G, REGIONER, max(256, round(OVERLAPP_M / G.s)))
        else:
            return None
        return d if max(G.W, G.H) > d.regioner * 512 else None

    def ruter(self) -> Iterator[Rute]:
        G, p = self.G, self.overlapp
        nx, nz = G.W // 512, G.H // 512
        for j in range(0, nz, self.regioner):
            for i in range(0, nx, self.regioner):
                w, h = min(self.regioner, nx - i) * 512, min(self.regioner, nz - j) * 512
                x, y = G.w + (i * 512 - p) * G.s, G.n - (j * 512 - p) * G.s
                yield Rute(i, j, w, h, p, Grid(x, y, w + 2 * p, h + 2 * p, G.s, G.proj))

    def grovt(self) -> Grid:
        """Hele verdenen, minst fire ganger så grovt. Brukes til det som må være felles."""
        G, f = self.G, 4
        while G.W * G.H / f**2 > MAKS_GROVT:
            f *= 2
        return Grid(G.w, G.n, G.W // f, G.H // f, f * G.s, G.proj)


def tilfeldig(fro: int, r: Rute | None = None) -> np.random.Generator:
    """Den tilfeldige rekken til en rute, eller til det grove rutenettet. Hver rute har sin egen, så de kan bygges hver for seg."""
    return np.random.default_rng(fro * FRO_AVSTAND + (1000 + r.i * 100 + r.j if r else 1))


def felles(bygg, g: Grid, D: dict, fro: int) -> dict:
    """Tersklene og bekkene for hele verdenen, og høyeste punkt i meter. bygg(g, kart, D, rng, terskler) bygger landskapet."""
    t = Terskler()
    L: Landskap = bygg(g, Kartlag(), D, tilfeldig(fro), t)
    return {**t.funnet, "hoyest_m": float(L.h.max())}


def klipp(L: Landskap, r: Rute, objekter: np.ndarray) -> tuple[dict, np.ndarray, list]:
    """(lagene, enkeltblokkene, skiltene) i kjernen av en rute, regnet fra hjørnet av den."""
    p = r.overlapp
    lagene = {k: v[r.kjerne] for k, v in L.ferdig().items()}
    o = objekter[r.inne(objekter[:, 0], objekter[:, 2])]
    o[:, 0] -= p
    o[:, 2] -= p
    return lagene, o, [(q[0] - p, q[1], q[2] - p, *q[3:]) for q in L.skilt if r.inne(q[0], q[2])]
