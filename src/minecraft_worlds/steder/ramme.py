# SPDX-License-Identifier: Apache-2.0
"""En ramme rundt flere øyer, med fjordene mellom dem og fastlandet i et belte langs kysten.

Øyene bygges av 1 m laserdata. Fastlandet og naboøyene bygges av hvert fjerde målepunkt. Bygder langs fjordene får likevel
hus fra 1 m data.
"""

import math
import sys

import numpy as np
from rasterio.features import rasterize
from scipy import ndimage as ndi
from shapely.geometry import box
from shapely.ops import transform

from ..kilder import innhenting, stedsnavn
from ..kilder.cache import Cache
from ..kilder.hoyde import Hoyder
from ..kilder.kart import LAGENE
from ..kilder.valg import Kildevalg
from ..konfigurasjon import Konfigurasjonsfeil, Oppsett
from ..konfigurasjon.definisjon import omrade
from ..logg import log
from ..motor import terreng
from ..motor.omrade import Valg
from ..motor.rutenett import LAND_M, Grid, til_lokal, upsample
from .sted import Naer, Sted

CELLE = 50.0  # meter i oversikten
HAVBUNN = 40  # blokker ned til bunnen i åpent hav, der ingen region er skrevet
BYGD_M = {"By": 2600, "Tettsted": 1500, "Tettbebyggelse": 900, "Bygdelag (bygd)": 600, "Grend": 600}


class Rammen(Sted):
    stort = True
    fast_hoyde = True
    lagene = LAGENE

    def __init__(self, o: Oppsett, rot: Cache):
        u, s = o["utsnitt"], float(o["bygging.meter_per_blokk"])
        x0, x1, y0, y1 = self.kanter = tuple(u["ramme_m"][k] for k in ("vest", "ost", "sor", "nord"))
        if x0 >= x1 or y0 >= y1:
            raise Konfigurasjonsfeil(f"{o['navn']}: rammen må ha vest mindre enn ost, og sor mindre enn nord.")
        self.o, self.omr = o, omrade(o, (u["senter"]["lon"], u["senter"]["lat"]))
        W, H = (max(1, round(m / s / 512)) * 512 for m in (x1 - x0, y1 - y0))
        self.G = Grid(x0, y1, W, H, s, self.omr.proj)
        grader = til_lokal(self.omr.proj).transform_bounds(*self.G.bounds, 50, direction="INVERSE")
        self.kilder = Kildevalg(o, rot, grader)
        self.finn = Hoyder(self.kilder)
        self._plan()
        log("Stedsnavn")
        innhenting.navn(self.G, self.kilder)
        self.navn = stedsnavn.navn(self.G, self.kilder)
        bygd = self._bygder() & self.med & ~self.hele_oyer
        log(f"  {len(self.navn)} navn, bygder på fastlandet med full detalj: {bygd.sum() * CELLE**2 / 1e6:.0f} km²")
        self.detalj = self.hele_oyer | bygd
        self.kommuner = o.data.get("kommuner") or self.kilder.krev("grenser", lambda k: k.kommuner_i(box(*grader)))
        q = o.data.get("start") or u["senter"]
        self.start = q["lon"], q["lat"]
        self.valg = Valg(kantdyp=HAVBUNN * s, naboland=True, utsnitt=True)
        self.havbunn = HAVBUNN
        self.plasser()

    def _plan(self) -> None:
        """Oversikt på 50 m: hva er land, hvilke øyer er hvilke, og hva skal være med."""
        o, kilder, finn = self.o, self.kilder, self.finn
        detaljer, fastland = o["utsnitt"].get("full_detalj", {}), o["utsnitt"].get("fastland", {})
        x0, x1, y0, y1 = self.kanter
        c, belte, kant = CELLE, fastland.get("belte_m", math.inf), max(fastland.get("avrunding_m", 1000), 1)
        cg = Grid(x0 - 5000, y1 + 5000, int((x1 - x0 + 10000) / c), int((y1 - y0 + 10000) / c), c, self.omr.proj)
        innhenting.oversikt(cg, finn)
        dem = terreng.overview(cg, finn, finn.crs)
        land = dem > LAND_M
        lab, _ = ndi.label(land, np.ones((3, 3)))
        T = til_lokal(self.omr.proj)
        celle = lambda q: tuple(int(v) for v in cg.cell(*T.transform(q["lon"], q["lat"])))
        oyer = np.zeros(land.shape, bool)
        for navn in detaljer.get("oyer", []):
            oy = o.andre(navn)
            if oy["utsnitt.type"] != "oy":
                raise Konfigurasjonsfeil(f"{o['navn']}: {navn} i full_detalj.oyer må ha utsnitt av typen oy.")
            x, z = celle(oy["utsnitt.punkt"])
            m = lab == lab[z, x]
            km2 = m.sum() * c * c / 1e6
            areal = oy.data.get("kontroll", {}).get("areal_km2", {"min": 0, "maks": math.inf})
            if not lab[z, x] or not areal["min"] < km2 < areal["maks"]:
                sys.exit(
                    f"Stopper: {oy['navn']} skal være {areal['min']} til {areal['maks']} km², men høydemodellen ga "
                    f"{km2 if lab[z, x] else 0:.0f}. Se etter ødelagte ruter i cachen med hent --sjekk-filer, og prøv igjen."
                )
            oyer |= m
        wl, _ = ndi.label(~land)
        size = np.bincount(wl.ravel())
        size[0] = 0
        inn = ndi.distance_transform_edt(wl != size.argmax()) * c
        vekt = np.clip((belte + kant - inn) / kant, 0, 1)
        vekt = vekt * vekt * (3 - 2 * vekt)
        hull = ndi.binary_fill_holes(vekt > 0.98) & land
        hl, _ = ndi.label(hull & (vekt < 0.98))
        hs = np.bincount(hl.ravel()) * c * c < 1.5e8
        hs[0] = False
        vekt[hs[hl]] = 1

        def flate(slag, nr):
            grense = kilder.krev("grenser", lambda k: k.omrade(slag, nr))
            return rasterize([transform(T.transform, grense)], cg.shape, transform=cg.tr, dtype="uint8").astype(bool)

        for nr in detaljer.get("kommuner", []):
            vekt[flate("kommuner", nr)] = 1
        for nr in fastland.get("utelat_fylker", []):  # landet slutter ved fylkesgrensen
            vekt *= np.clip(1 - ndi.distance_transform_edt(flate("fylker", nr)) * c / 1200, 0, 1)
        vekt[oyer] = 1
        hele = oyer.copy()
        for p in detaljer.get("punkter", []):
            x, z = celle(p)
            l = lab[z - 8 : z + 9, x - 8 : x + 9]
            hele |= lab == np.bincount(l[l > 0]).argmax()
        med = land & (vekt > 0.02)
        ut = ndi.distance_transform_edt(~med) * c
        fjord = ndi.distance_transform_edt(ut < 9000) * c
        self.havdyp = np.maximum(
            np.clip((4500 - ut) / 1000, 0, 1), np.clip((fjord - 7500) / 1500, 0, 1)
        )  # ekte dybder også midt i fjordene
        log(
            f"Land i verdenen: {med.sum() * c * c / 1e6:.0f} km², derav øyene med full detalj {oyer.sum() * c * c / 1e6:.0f} km²"
        )
        self.cg, self.hoyder, self.med, self.vekt = cg, dem, med, vekt
        self.oyene = oyer  # i full_detalj.oyer
        self.hele_oyer = hele  # også øyene med et punkt i full_detalj.punkter

    def _bygder(self) -> np.ndarray:
        """Der det bor folk, i rutenettet til oversikten."""
        cg = self.cg
        bygd = np.zeros(cg.shape, bool)
        for x, y, t in self.navn:
            r = BYGD_M.get(t["kind"])
            cx, cz = (int(v) for v in cg.cell(x, y))
            if r and 0 <= cx < cg.W and 0 <= cz < cg.H:
                q = int(r / cg.s)
                zz, xx = np.ogrid[-q : q + 1, -q : q + 1]
                z0, x0 = max(0, cz - q), max(0, cx - q)
                d = (zz * zz + xx * xx <= q * q)[z0 - cz + q :, x0 - cx + q :]
                sl = bygd[z0 : cz + q + 1, x0 : cx + q + 1]
                sl |= d[: sl.shape[0], : sl.shape[1]]
        return bygd

    def naer(self, g: Grid, felles: bool = False) -> Naer:
        bilde = self._naer_land(g, 300)
        if felles:
            return Naer((lambda b: False), self._naer_land(g, 400), bilde)
        return Naer(self._naer_land(g, 150, self.detalj), self._naer_land(g, 300), bilde)

    def tilpass(self, g: Grid, D: dict) -> None:
        t = upsample(self.vekt, self.cg, g)
        D["dem"] *= t
        self._demp(D["dem"], upsample(self.oyene, self.cg, g) < 0.5)
        D["frac"] &= t > 0.02
        if t.min() < 0.98:
            if D["chm"] is not None:
                D["chm"][t < 0.5] = 0
            D["flat"] &= t > 0.98

    def havvekt(self, g: Grid) -> np.ndarray:
        return upsample(self.havdyp, self.cg, g).astype(np.float32)

    def tomt(self, g: Grid) -> bool:
        # også en rute uten land skal bygges når den har målte dybder. Ellers får sjøbunnen et trinn i skjøten
        return not (upsample(self.med, self.cg, g) > 0.01).any() and not self.skrives(self.havvekt(g))

    def skrives(self, vekt: np.ndarray) -> bool:
        return vekt[::8, ::8].max() > 0.02
