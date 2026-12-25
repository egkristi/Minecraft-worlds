# SPDX-License-Identifier: Apache-2.0
"""Et sted med sin egen grense: en øy, en radius, en boks, et polygon eller kommuner."""

import math
import sys
from functools import cached_property

import numpy as np
from rasterio.features import rasterize
from scipy import ndimage as ndi
from shapely.geometry import box
from shapely.ops import transform

from ..kilder import innhenting, stedsnavn
from ..kilder.cache import Cache, IPlanen
from ..kilder.hoyde import Hoyder
from ..kilder.kart import LAGENE
from ..kilder.valg import Kildevalg
from ..konfigurasjon import Oppsett
from ..konfigurasjon.definisjon import omrade
from ..logg import log
from ..motor import terreng
from ..motor.kartlag import Kartlag
from ..motor.omrade import Valg
from ..motor.rutenett import LAND_M, Grid, main_island, near_grid, til_lokal
from ..motor.ruter import MAKS_KOLONNER
from ..utsnitt import les_utsnitt
from .sted import Naer, Sted

CELLE = 50.0  # meter i oversikten
KANT = 64  # celler ytterst i verdenen, der havbunnen går over i den utenfor


class Utsnittet(Sted):
    """Stedet, eller bare det som er innenfor LAT,LON,RADIUS i bit."""

    def __init__(self, o: Oppsett, rot: Cache, bit: str | None = None, naboland: bool = False):
        s = o["bygging.meter_per_blokk"]
        valget = Kildevalg(o, rot)
        u = les_utsnitt(o, lambda nr: valget.krev("grenser", lambda k: k.omrade("kommuner", nr)))
        self.o, self.omr = o, omrade(o, u.sentrum)
        T = til_lokal(self.omr.proj)
        ramme = u.ramme(T)
        hele = ramme if u.oy else (ramme[0] - 2000, ramme[1] - 2000, ramme[2] + 2000, ramme[3] + 2000)
        grader = u.boks if u.oy and u.boks else T.transform_bounds(*hele, densify_pts=50, direction="INVERSE")
        self.kilder = valget.her(grader)
        self.finn = Hoyder(self.kilder)
        self.kommuner = o.data.get("kommuner") or self.kilder.forste("grenser", lambda k: k.kommuner_i(box(*grader)))
        c = CELLE
        cg = Grid(hele[0], hele[3], int((hele[2] - hele[0]) / c), int((hele[3] - hele[1]) / c), c, self.omr.proj)
        log("Oversikt fra høydemodellen")
        innhenting.oversikt(cg, self.finn)
        kjent, hoyder = True, np.zeros(cg.shape, np.float32)
        try:
            hoyder = terreng.overview(cg, self.finn, self.finn.crs)
            land = hoyder > LAND_M
        except (
            IPlanen
        ):  # planen lages før noe er hentet. Da regnes alt som land, og anslaget blir for høyt og ikke for lavt
            kjent, land = False, np.ones(cg.shape, bool)
        oya, naboer = _finn_oya(land, cg, u.sentrum, o) if u.oy and kjent else (land, np.zeros(land.shape, bool))
        self.flate = transform(T.transform, u.flate) if u.flate is not None else None
        if self.flate is not None:  # det som er utenfor grensen, tas bort
            oya = oya & self._innenfor(cg)
            if not oya.any():
                sys.exit(f"Stopper: det er ikke noe land innenfor grensen til {self.omr.navn}.")
        naboland = naboland or not u.oy
        midt = u.sentrum
        if bit:
            la, lo, r = map(float, bit.split(","))
            x, y = T.transform(lo, la)
            ramme, midt = (x - r, y - r, x + r, y + r), (lo, la)
        elif u.oy:
            z, x = np.nonzero(oya)
            m = u.margin_m
            ramme = (
                cg.w + x.min() * c - m,
                cg.n - (z.max() + 1) * c - m,
                cg.w + (x.max() + 1) * c + m,
                cg.n - z.min() * c + m,
            )
        W, H = (math.ceil((ramme[2] - ramme[0]) / s / 512) * 512, math.ceil((ramme[3] - ramme[1]) / s / 512) * 512)
        x, y = (ramme[0] + ramme[2]) / 2 - W * s / 2, (ramme[1] + ramme[3]) / 2 + H * s / 2
        self.G = Grid(x, y, W, H, s, self.omr.proj)
        self.stort = W * H > MAKS_KOLONNER

        self.cg, self.hoyder, self.oya, self.naboer = cg, hoyder, oya, naboer
        self.med = land if naboland and self.flate is None else oya
        self.vekt = self.med.astype(np.float32)
        self.detalj = self.med
        self.havdyp = np.ones(cg.shape, np.float32)
        q = o.data.get("start")
        self.start = (q["lon"], q["lat"]) if q and not bit else midt
        self.valg = Valg(kantdyp=30 * s if s >= 2 else 60, naboland=naboland, utsnitt=bool(bit) or not u.oy)
        if kjent:
            self.plasser()
        self.havbunn = max(1, min(round(self.valg.kantdyp / s), self.omr.hav - o.versjon.bunn_y - 3))
        self.lagene = LAGENE if "batruter" in o.data else tuple(n for n in LAGENE if n != "batruter")
        log("Stedsnavn")
        innhenting.navn(self.G, self.kilder)

    @cached_property
    def navn(self) -> list:  # type: ignore[override]
        ut = stedsnavn.navn(self.G, self.kilder)
        if not ut:
            log("Uten stedsnavn")
        return ut

    def _innenfor(self, g: Grid) -> np.ndarray:
        assert self.flate is not None
        return rasterize([self.flate], g.shape, transform=g.tr, dtype="uint8").astype(bool)

    def naer(self, g: Grid, felles: bool = False) -> Naer:
        n = near_grid(self.med, g, self.cg, 400)
        return Naer((lambda b: False), n, n) if felles else Naer(n, None, n)

    def tilpass(self, g: Grid, D: dict) -> None:
        self._demp(D["dem"])
        if self.flate is not None:
            D["frac"] &= self._innenfor(g)

    def havvekt(self, g: Grid) -> np.ndarray:
        """Ved kanten av verdenen går havbunnen jevnt over i den som er utenfor."""
        G = self.G if g.s == self.G.s else g
        x0, z0 = round((g.w - G.w) / g.s), round((G.n - g.n) / g.s)
        langs = lambda n, fra, N: np.minimum(np.arange(n) + fra, N - 1 - (np.arange(n) + fra)) / KANT
        x, z = (np.clip(v, 0, 1).astype(np.float32) for v in (langs(g.W, x0, G.W), langs(g.H, z0, G.H)))
        return np.minimum(x[None], z[:, None])

    def klipp(self, lag: Kartlag) -> None:
        if self.flate is not None:
            lag.klipp(self.flate)


def _finn_oya(land: np.ndarray, cg: Grid, punkt, o: Oppsett) -> tuple[np.ndarray, np.ndarray]:
    """Øya punktet ligger på, og de store øyene rundt. Stopper når arealet ikke stemmer."""
    c = cg.s
    oya = main_island(land, cg, punkt)
    km2 = oya.sum() * c * c / 1e6
    log(f"Fant øya: ca. {km2:.0f} km²")
    areal = o.data.get("kontroll", {}).get("areal_km2")
    if areal and not areal["min"] < km2 < areal["maks"]:
        sys.exit(
            f"Stopper: øya skal være {areal['min']} til {areal['maks']} km², men høydemodellen ga {km2:.0f}. "
            f"Se etter ødelagte ruter i cachen med hent --sjekk-filer, og prøv igjen."
        )
    nr, _ = ndi.label(land & ~oya, np.ones((3, 3)))
    store = np.bincount(nr.ravel()) * c * c > 1.5e6
    store[0] = False
    return oya, ndi.binary_dilation(store[nr], iterations=2) & ~oya
