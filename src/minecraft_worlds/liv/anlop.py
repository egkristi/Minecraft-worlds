# SPDX-License-Identifier: Apache-2.0
"""Finner stedet en rutebåt kan ligge når den skal ta folk om bord: inntil en kai, eller med baugen mot stranda.

Ruteplanleggeren holder båtene på dypt vann et stykke fra land. Det siste stykket går rett fram, og båten rygger ut igjen.
Skroget må ha vann under seg hele veien. Målene er i blokker, og lagene er i halv oppløsning som ellers i liv/.
"""

import math
from dataclasses import dataclass

import numpy as np

from .seilas import skrog

RETNINGER = 24  # hvor mange retninger båten prøves i
INNTIL = 1.5  # blokker fra skroget til kaia eller stranda. Kortere enn et hopp
LENGST = 220  # blokker fra dypt vann og inn


@dataclass(frozen=True)
class Anlop:
    x: float  # der midten av båten ligger
    z: float
    retning: float  # den samme på vei inn, ved kaia og på vei ut
    fra: tuple[float, float]  # der det siste stykket begynner, på dypt vann
    kai: bool  # ellers er det en strand
    i_land: tuple[float, float]  # det nærmeste stedet på kaia eller stranda. Der går folk i land


class Havn:
    """Vannet rundt et stopp, og det båten kan legge til ved."""

    def __init__(self, ground, water, hav: int, kai: np.ndarray, sperret=None):
        """kai er cellene med kai, moloer regnes som land. sperret er celler på 8 blokker der ingen båt skal være."""
        self.ground, self.water, self.hav, self.kai, self.sperret = ground, water, hav, kai, sperret

    def finn(self, x: float, z: float, rekkevidde: int, lengde: float, bredde: float, dypt, opptatt=()) -> Anlop | None:
        """Det beste stedet innen rekkevidde blokker fra (x, z), helst ved en kai. dypt(x, z) sier om ruta kan begynne der."""
        r = (rekkevidde + LENGST) // 2 + 2
        i0, j0 = max(0, int(z) // 2 - r), max(0, int(x) // 2 - r)
        q = np.s_[i0 : int(z) // 2 + r, j0 : int(x) // 2 + r]
        g, w, kai = np.asarray(self.ground[q]), np.asarray(self.water[q]), self.kai[q]
        sjo = (w == self.hav) & (g < self.hav)
        flyt = sjo & ~kai
        if self.sperret is not None:
            i, j = np.minimum(np.indices(flyt.shape) // 4 + np.array([i0 // 4, j0 // 4])[:, None, None], np.array(self.sperret.shape)[:, None, None] - 1)  # fmt: skip
            flyt &= ~self.sperret[i, j]
        strand = ~sjo & (np.maximum(g, w) <= self.hav + 2) & ~kai  # lavt nok til å gå opp på
        for mal, er_kai in ((kai & _naer(~sjo, kai), True), (strand, False)):
            if (a := self._beste(flyt, mal, x - 2 * j0, z - 2 * i0, rekkevidde, lengde, bredde, dypt, (2 * j0, 2 * i0), opptatt, er_kai)):  # fmt: skip
                return a
        return None

    def _beste(self, flyt, mal, x, z, rekkevidde, lengde, bredde, dypt, hjorne, opptatt, er_kai) -> Anlop | None:
        from scipy import ndimage as ndi

        if not mal.any():
            return None
        til_mal, naermest = ndi.distance_transform_edt(~mal, return_indices=True)
        til_mal *= 2  # blokker fra midten av en celle til midten av den nærmeste med mål
        ii, jj = np.nonzero(flyt & (til_mal <= math.hypot(lengde, bredde) / 2 + INNTIL + 2))
        px, pz = 2 * jj + 1.0, 2 * ii + 1.0
        d = np.hypot(px - x, pz - z)
        naer = d <= rekkevidde
        px, pz, d = px[naer], pz[naer], d[naer]
        ledig = np.ones(len(px), bool)
        for a, b in opptatt:
            ledig &= np.hypot(px + hjorne[0] - a, pz + hjorne[1] - b) > 1.1 * lengde
        px, pz, d = px[ledig], pz[ledig], d[ledig]
        valg: list[tuple[float, float, float, float]] = []
        for k in range(RETNINGER):
            yaw = 360 * k / RETNINGER - 180
            p = skrog(np.stack([px, pz, np.full(len(px), yaw)], 1), lengde, bredde)
            klar = _alle(flyt, p)
            avstand = _verdi(til_mal, p).min(1)
            ok = klar & (avstand <= INNTIL + 2)
            valg += [(float(c), float(a), float(b), yaw) for c, a, b in zip(d[ok] + 4 * avstand[ok], px[ok], pz[ok])]
        for _, a, b, yaw in sorted(valg)[:4000]:
            if n := self._innseiling(flyt, a, b, yaw, lengde, bredde, dypt, hjorne):
                f = math.radians(yaw)
                fra = (a + hjorne[0] + math.sin(f) * n, b + hjorne[1] - math.cos(f) * n)
                p = skrog(np.array([[a, b, yaw]]), lengde, bredde)
                i, j, _ = _celler(flyt.shape, p[0, _verdi(til_mal, p)[0].argmin()])
                li, lj = naermest[:, i, j]
                i_land = (float(2 * lj + 1 + hjorne[0]), float(2 * li + 1 + hjorne[1]))
                return Anlop(a + hjorne[0], b + hjorne[1], yaw, fra, er_kai, i_land)
        return None

    def _innseiling(self, flyt, x, z, yaw, lengde, bredde, dypt, hjorne) -> int:
        """Hvor mange blokker båten må gå rett fram for å komme hit fra dypt vann, eller 0 når det ikke går."""
        n = np.arange(LENGST + 1)
        f = math.radians(yaw)
        p = np.stack([x + math.sin(f) * n, z - math.cos(f) * n, np.full(len(n), yaw)], 1)
        fri = _alle(flyt, skrog(p, lengde, bredde))
        slutt = int(np.argmin(fri)) if not fri.all() else len(n)
        framme = np.flatnonzero(dypt(p[:slutt, 0] + hjorne[0], p[:slutt, 1] + hjorne[1]))
        return max(1, int(framme[0])) if len(framme) else 0


def _celler(form, p):
    j, i = (p[..., 0] // 2).astype(int), (p[..., 1] // 2).astype(int)
    inne = (i >= 0) & (j >= 0) & (i < form[0]) & (j < form[1])
    return np.clip(i, 0, form[0] - 1), np.clip(j, 0, form[1] - 1), inne


def _alle(m, p) -> np.ndarray:
    """Er m sann under hele skroget? p er (stilling, punkt, x og z)."""
    i, j, inne = _celler(m.shape, p)
    return (m[i, j] & inne).all(1)


def _verdi(m, p) -> np.ndarray:
    i, j, _ = _celler(m.shape, p)
    return m[i, j]


def _naer(land: np.ndarray, kai: np.ndarray) -> np.ndarray:
    """Kaiene som henger sammen med land. De andre kan ingen gå i land fra."""
    from scipy import ndimage as ndi

    nr, n = ndi.label(kai, np.ones((3, 3)))
    ved = np.zeros(n + 1, bool)
    ved[np.unique(nr[ndi.binary_dilation(land, np.ones((3, 3)))])] = True
    ved[0] = False
    return ved[nr]
