# SPDX-License-Identifier: Apache-2.0
"""Det som er felles for alle steder: kartlagene, rutenettene og husene i en del av verdenen."""

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cached_property

import numpy as np
from shapely import STRtree

from ..kilder import bilde, sjo
from ..kilder.hoyde import Hoyder
from ..kilder.kart import Kart
from ..kilder.valg import Kildevalg
from ..konfigurasjon import Oppsett
from ..konfigurasjon.definisjon import VANLIG_HAV
from ..logg import log
from ..motor import terreng
from ..motor.bygg import build
from ..motor.bygninger import koble
from ..motor.kartlag import Kartlag, rettelser
from ..motor.kontrakt import kontroller
from ..motor.landskap import Landskap
from ..motor.omrade import Omrade, Punkt, Valg
from ..motor.rangering import Terskler
from ..motor.rutenett import LAND_M, Grid, naermeste_land, near_grid, til_lokal
from ..motor.ruter import Deling

# Det grove rutenettet jevner ut den høyeste spissen. Med for stor margin får verdenen utvidet byggehøyde uten å trenge det.
# Blir den for liten, stopper byggingen med en forklaring
SPISS_M = 12
PAA_TOPPEN = 16  # blokker det skal være plass til over det høyeste fjellet
UNDER_LAND = 20  # blokker det skal være plass til under det laveste landet, og bunnen i sjøen


@dataclass(frozen=True)
class Naer:
    """Hvor det skal leses data: høyder i 1 m, høyder i 4 m, og bilder."""

    detalj: Callable
    grovt: Callable | None
    bilde: Callable


class Sted:
    """Ett sted som skal bygges. Kartene over hva som er med, er i rutenettet cg på 50 m."""

    o: Oppsett
    kilder: Kildevalg
    finn: Hoyder
    omr: Omrade
    G: Grid  # hele verdenen
    kommuner: list[str] | None
    navn: list  # stedsnavnene
    start: Punkt  # der spilleren begynner
    valg: Valg
    havbunn: int  # blokker ned til bunnen i havet utenfor kartet

    cg: Grid
    hoyder: np.ndarray  # meter over havet
    med: np.ndarray  # landet som er med
    vekt: np.ndarray  # fra 0 til 1: hvor mye av landet som er igjen
    detalj: np.ndarray  # der høydene leses i 1 m
    havdyp: np.ndarray  # fra 0 til 1: hvor målte dybder gjelder
    oya: np.ndarray | None = None  # øya og naboøyene, når bare øya skal være med
    naboer: np.ndarray | None = None

    lagene: tuple[str, ...]  # kartlagene som brukes
    stort: bool = False  # for stort til å spørre om en hel boks hos OpenStreetMap
    fast_hoyde: bool = False  # verdenen skal få plass i den vanlige byggehøyden

    def plasser(self) -> None:
        """Bestemmer havnivået, og hva som er utenfor kartet, når det ikke står i verden.yaml. G, cg, hoyder og med er kjent."""
        o, s = self.o, self.G.s
        x, z = ((np.arange(n) + 0.5) * self.cg.s for n in (self.cg.W, self.cg.H))
        v, sor, ost, nord = self.G.bounds
        her = np.ix_((self.cg.n - z > sor) & (self.cg.n - z < nord), (self.cg.w + x > v) & (self.cg.w + x < ost))
        h, land = np.nan_to_num(self.hoyder[her]).astype(np.float32), self.med[her]
        if not h.size:
            return
        self._demp(h)
        if o.data.get("minecraft", {}).get("havniva_y") is None and land.any():
            hoyest, lavest = (h[land].max() + SPISS_M) / s, h[land].min() / s if land.all() else 0.0
            hav = min(VANLIG_HAV, math.floor(o.versjon.topp_y - PAA_TOPPEN - hoyest))
            if hav + lavest < o.versjon.bunn_y + UNDER_LAND:  # får ikke plass i vanlig byggehøyde
                hav = VANLIG_HAV if not land.all() else -math.floor(lavest)
            if hav != VANLIG_HAV:
                log(f"  havnivået er lagt på y {hav}, så fjellene får plass")
            self.omr = replace(self.omr, hav=hav)
        kanten = np.concatenate([land[0], land[-1], land[:, 0], land[:, -1]])
        utenfor = o.data.get("landskap", {}).get("utenfor") or ("land" if kanten.all() else "hav")
        self.valg = replace(self.valg, utenfor=utenfor)

    @property
    def deling(self) -> Deling | None:
        """Hvordan verdenen deles i ruter. None når den bygges i ett stykke."""
        return Deling.av(self.G, self.o["bygging"].get("ruter"))

    def naer(self, g: Grid, felles: bool = False) -> Naer:
        """Hvor det leses data i et rutenett. felles er det grove rutenettet for hele verdenen."""
        raise NotImplementedError

    def tilpass(self, g: Grid, D: dict) -> None:
        """Endrer høyder, trær og kystlinje der stedet krever det."""

    def havvekt(self, g: Grid) -> np.ndarray:
        """Hvor målte dybder gjelder, fra 0 til 1. Ellers er det flatt ned mot havbunnen utenfor."""
        raise NotImplementedError

    def tomt(self, g: Grid) -> bool:
        """Er det ikke noe å bygge her? Da lager spillet havet selv."""
        return False

    def skrives(self, vekt: np.ndarray) -> bool:
        """Skal en region skrives? vekt er havvekten der."""
        return True

    def kart(self, bare_hent: bool = False) -> Kart:
        """Kartlagene for hele stedet. Et stort sted stopper når noe mangler, for det ville ellers bare vært borte."""
        log("Veier, bygninger og arealdekke")
        assert self.kilder.sted
        k = Kart(self.kilder, self.kommuner, self.omr.proj, self.kilder.sted, self.lagene, self.stort, bare_hent)
        if k.feilet:
            mangler = ", ".join(sorted(k.feilet))
            if self.stort:
                raise RuntimeError(f"Fikk ikke {mangler}. Prøv igjen senere. Det som er ferdig, brukes da.")
            if not bare_hent:
                log(f"  uten {mangler}")
        return k

    def data(self, g: Grid, felles: bool = False) -> tuple[dict, list]:
        """(rutenettene motoren trenger, takflatene fra laserdataene)."""
        n = self.naer(g, felles)
        dem, chm, frac, flat, tak = terreng.load_terrain(
            g, self.finn, self.finn.crs, n.detalj, use_dom=self.finn.har_overflate, low=n.grovt
        )
        kontroller("terreng", dem, g.shape)
        D = dict(dem=dem, chm=chm, frac=frac, flat=flat)
        self.tilpass(g, D)
        D["sea"] = sjo.dybder(g, self.kilder, self.G).astype(np.float16)
        D["rgb"] = bilde.compact_rgb(bilde.farger(g, self.kilder, n.bilde))
        D["vekt"] = self.havvekt(g)
        return D, tak

    def objekter(self, kart: Kart, g: Grid, tak: list) -> Kartlag:
        """Alt av kartdata, hus, navn og egne rettelser i ett rutenett."""
        w, s, e, n = g.bounds
        lag = Kartlag()
        punkt = lag.bygningspunkt = kart.felt(lag, g)
        tak, slag = koble(tak, punkt, lag.poly.get("grunnflate", []))
        fjern = [p for fil in self.o.data.get("rettelser", []) for p in rettelser(lag, fil, self.omr.proj)]
        kjent = lag.poly.get("building", [])  # egne hus og hus fra OpenStreetMap går foran laserdata
        i_veien = STRtree([*fjern, *kjent])
        nye = [i for i, p in enumerate(tak) if not len(i_veien.query(p, "intersects"))]
        lag.poly["building"] = kjent + [tak[i] for i in nye]
        lag.hustype = ["ukjent"] * len(kjent) + [slag[i] for i in nye]
        lag.pts += [q for q in self.navn if w < q[0] < e and s < q[1] < n]
        self.klipp(lag)
        lag.line = [(l, t) for l, t in lag.line if not ("man_made" in t or "bro" in t) or self.ved_landet(l.coords)]
        return lag

    @cached_property
    def _naermest(self) -> np.ndarray:
        return naermeste_land(self.hoyder > LAND_M)

    def ved_landet(self, punkter) -> bool:
        """Hører en kai, en bro eller et oppdrettsanlegg til land som er med? Ellers ville det stått alene ute i havet."""
        x, z = self.cg.cell(*np.array(punkter)[:, :2].T)
        x, z = (np.clip(v.astype(int), 0, n - 1) for v, n in ((x, self.cg.W), (z, self.cg.H)))
        return bool(self.med[tuple(self._naermest[:, z, x])].any())

    def klipp(self, lag: Kartlag) -> None:
        """Tar bort det som er utenfor grensen til stedet."""

    def bygg(self, g: Grid, lag: Kartlag, D: dict, rng: np.random.Generator, terskler: Terskler | None) -> Landskap:
        """Landskapet i ett rutenett."""
        return build(g, lag, D, self.oya, self.naboer, self.cg, self.G, self.omr, self.valg, rng, terskler)

    def _demp(self, dem: np.ndarray, fastland: np.ndarray | None = None) -> None:
        """Gjør høye topper lavere, så de får plass i byggehøyden."""
        if q := self.o.data.get("landskap", {}).get("demp_topper"):
            grense = q["over_moh"]
            m = dem > grense
            if fastland is not None and q.get("gjelder") == "fastland":
                m &= fastland
            dem[m] = grense + (dem[m] - grense) * q["faktor"]

    def _naer_land(self, g: Grid, meter: float, land: np.ndarray | None = None) -> Callable:
        return near_grid(self.med if land is None else land, g, self.cg, meter)


def kommuner_som_mangler(sted: Sted) -> list[str]:
    """Kommuner som har land i verdenen, men ikke står i verden.yaml. Der ville veier, hus og vann manglet uten at noen så det."""
    from rasterio.features import shapes
    from shapely import make_valid, unary_union
    from shapely.geometry import shape
    from shapely.ops import transform

    valgt = sted.o.data.get("kommuner")
    # oversikten er større enn verdenen
    (w, s, e, n), cg = sted.G.bounds, sted.cg
    x, y = cg.w + (np.arange(cg.W) + 0.5) * cg.s, cg.n - (np.arange(cg.H) + 0.5) * cg.s
    med = sted.med & (w < x) & (x < e) & ((s < y) & (y < n))[:, None]
    if not valgt or not med.any():
        return []
    til_grader = lambda x, y: til_lokal(sted.omr.proj).transform(x, y, direction="INVERSE")
    land = unary_union([shape(g) for g, v in shapes(med.astype(np.uint8), med, transform=cg.tr) if v])
    flate = make_valid(transform(til_grader, land.simplify(sted.cg.s)))
    return sorted({*sted.kilder.krev("grenser", lambda k: k.kommuner_i(flate))} - {*valgt})


def lokaliteter(kilder: Kildevalg) -> list:
    """Midtpunktene til alle registrerte oppdrettsanlegg. Bare kontrollen bruker dem."""
    return kilder.krev("oppdrett", lambda k: k.objekter("lokaliteter", kilder.sted, ("loknr",)))
