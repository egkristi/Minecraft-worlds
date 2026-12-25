# SPDX-License-Identifier: Apache-2.0
"""Bygger ett sted i ett stykke: en øy, en radius, en boks, et polygon eller kommuner.

Kilder: Kartverket (Nasjonal høydemodell DTM/DOM, stedsnavn, CC BY 4.0), Sentinel-2 cloudless by EOX
(Copernicus), EMODnet Bathymetry (CC BY 4.0) og, når tjenesten svarer, OpenStreetMap (ODbL).
"""

import argparse
import json
import math
import os
import shutil
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rasterio.features import rasterize
from scipy import ndimage as ndi
from shapely.geometry import box
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform

from .kart.bilder import panorama, preview
from .kilder import bilde, innhenting, sjo, stedsnavn
from .kilder.cache import Cache, IPlanen
from .kilder.hoyde import Hoyder
from .kilder.kart import LAGENE, Kart
from .kilder.valg import Kildevalg
from .konfigurasjon import Oppsett
from .konfigurasjon.definisjon import omrade
from .kreditering import brukte, kilder_txt
from .logg import log
from .manifest import grunnlag, manifest
from .minecraft.blokker import B
from .minecraft.niva import level_dat
from .minecraft.region import lagre_objekter, write_region
from .motor import terreng
from .motor.bygg import build, samle_objekter
from .motor.bygninger import koble
from .motor.kartlag import Kartlag, rettelser
from .motor.kontrakt import kontroller
from .motor.omrade import Omrade, Valg
from .motor.rutenett import Grid, main_island, near_grid, til_lokal
from .utmappe import bytt_inn
from .utsnitt import les_utsnitt


@dataclass
class Sted:
    """Det som må være kjent før noe hentes eller bygges: hvor stedet er, og hva som er land."""

    kilder: Kildevalg
    finn: Hoyder
    omr: Omrade
    sentrum: tuple[float, float]
    oy: bool
    kommuner: list[str] | None
    grader: tuple[float, float, float, float]
    cg: Grid  # oversikten
    isl: np.ndarray
    other: np.ndarray
    flate: BaseGeometry | None  # grensen rundt det som skal være med, i lokale meter
    naboland: bool
    g: Grid  # verdenen
    near: Callable

    def innenfor(self, g: Grid) -> np.ndarray:
        assert self.flate is not None
        return rasterize([self.flate], g.shape, transform=g.tr, dtype="uint8").astype(bool)

    def kart(self, bare_hent: bool = False) -> Kart:
        lagene = tuple(n for n in LAGENE if n != "batruter")
        return Kart(self.kilder, self.kommuner, self.omr.proj, self.grader, lagene, bare_hent=bare_hent)


def finn_sted(a: argparse.Namespace, o: Oppsett, rot: Cache) -> Sted:
    """Stedet, eller bare det som er innenfor --utsnitt."""
    s = o["bygging.meter_per_blokk"]
    valget = Kildevalg(o, rot)
    u = les_utsnitt(o, lambda nr: valget.krev("grenser", lambda k: k.omrade("kommuner", nr)))
    omr = omrade(o, u.sentrum)
    T = til_lokal(omr.proj)
    ramme = u.ramme(T)
    hele = ramme if u.oy else (ramme[0] - 2000, ramme[1] - 2000, ramme[2] + 2000, ramme[3] + 2000)
    grader = u.boks if u.oy and u.boks else _i_grader(hele, T)
    kilder = valget.her(grader)
    finn = Hoyder(kilder)
    kommuner = o.data.get("kommuner") or kilder.forste("grenser", lambda k: k.kommuner_i(box(*grader)))
    c = 50.0
    cg = Grid(hele[0], hele[3], int((hele[2] - hele[0]) / c), int((hele[3] - hele[1]) / c), c, omr.proj)
    log("Oversikt fra høydemodellen")
    innhenting.oversikt(cg, finn)
    kjent = True
    try:
        cl = terreng.overview(cg, finn, finn.crs) > 0.3
    except (
        IPlanen
    ):  # planen lages før noe er hentet. Da regnes alt som land, og anslaget blir for høyt og ikke for lavt
        kjent, cl = False, np.ones(cg.shape, bool)
    isl, other = _finn_oya(cl, cg, u.sentrum, o) if u.oy and kjent else (cl, np.zeros(cl.shape, bool))
    flate = transform(T.transform, u.flate) if u.flate is not None else None
    if flate is not None:  # det som er utenfor grensen, tas bort
        isl = isl & rasterize([flate], cg.shape, transform=cg.tr, dtype="uint8").astype(bool)
        if not isl.any():
            sys.exit(f"Stopper: det er ikke noe land innenfor grensen til {omr.navn}.")
    naboland = a.naboland or not u.oy
    if a.utsnitt:
        la, lo, r = map(float, a.utsnitt.split(","))
        x, y = T.transform(lo, la)
        ramme = (x - r, y - r, x + r, y + r)
    elif u.oy:
        z, x = np.nonzero(isl)
        m = u.margin_m
        ramme = (
            cg.w + x.min() * c - m,
            cg.n - (z.max() + 1) * c - m,
            cg.w + (x.max() + 1) * c + m,
            cg.n - z.min() * c + m,
        )
    W, H = (math.ceil((ramme[2] - ramme[0]) / s / 512) * 512, math.ceil((ramme[3] - ramme[1]) / s / 512) * 512)
    g = Grid((ramme[0] + ramme[2]) / 2 - W * s / 2, (ramme[1] + ramme[3]) / 2 + H * s / 2, W, H, s, omr.proj)
    log(f"Verden: {W} x {H} blokker, 1:{s:g}")
    if W * H > 2e8:
        sys.exit("For stort for minnet. Bruk et større tall for --skala, eller en del av stedet med --utsnitt.")
    near = near_grid(cl if naboland and flate is None else isl, g, cg, 400)
    return Sted(kilder, finn, omr, u.sentrum, u.oy, kommuner, grader, cg, isl, other, flate, naboland, g, near)


def hent(a: argparse.Namespace, o: Oppsett, rot: Cache) -> list[Exception]:
    """Henter alt bygg trenger. Gir feilene som ville stoppet byggingen."""
    sted = finn_sted(a, o, rot)
    log("Veier, bygninger og arealdekke")
    sted.kart(bare_hent=True)
    log("Høyder, dybder og bilder")
    feil = innhenting.rutenett(sted.g, sted.kilder, sted.finn, sted.near, sted.near)
    log("Stedsnavn")
    innhenting.navn(sted.g, sted.kilder)
    return feil


def verdensnavn(a: argparse.Namespace, o: Oppsett) -> str:
    """Navnet på mappen i ut."""
    return o.verdensmappe + ("_utsnitt" if a.utsnitt else "")


def bygg(a: argparse.Namespace, o: Oppsett, rot: Cache) -> tuple[Path, Grid]:
    """Bygger stedet, eller bare det som er innenfor --utsnitt. Gir mappen med verdenen, og rutenettet den ligger i."""
    s, ut = o["bygging.meter_per_blokk"], o.mappe("ut")
    sted = finn_sted(a, o, rot)
    kilder, finn, omr, g, cg, near = sted.kilder, sted.finn, sted.omr, sted.g, sted.cg, sted.near
    T, W, H = til_lokal(omr.proj), g.W, g.H
    log("Veier, bygninger og arealdekke")
    kart = sted.kart()
    if kart.feilet:
        log(f"  uten {', '.join(sorted(kart.feilet))}")
    dem, chm, frac, flat, roofs = terreng.load_terrain(g, finn, finn.crs, near, use_dom=finn.har_overflate)
    kontroller("terreng", dem, g.shape)
    if sted.flate is not None:
        frac = (frac >= 0.5) & sted.innenfor(g)
    lag = Kartlag()
    punkt = kart.felt(lag, g)
    roofs, hustype = koble(roofs, punkt, lag.poly.get("grunnflate", []))
    fjern = [p for fil in o.data.get("rettelser", []) for p in rettelser(lag, fil, omr.proj)]
    behold = [i for i, p in enumerate(roofs) if not any(q.intersects(p) for q in fjern)]
    roofs, hustype = [roofs[i] for i in behold], [hustype[i] for i in behold]
    if roofs:  # registrerte hus beholdes, laserdata fyller på med resten
        from shapely.strtree import STRtree

        kjent = lag.poly.get("building", [])
        tre = STRtree(kjent) if kjent else None
        ny = [i for i, p in enumerate(roofs) if tre is None or not len(tre.query(p, "intersects"))]
        lag.poly["building"] = kjent + [roofs[i] for i in ny]
        lag.hustype = ["ukjent"] * len(kjent) + [hustype[i] for i in ny]
    sea = sjo.dybder(g, kilder)
    rgb = bilde.farger(g, kilder, near)
    D = dict(dem=dem, chm=chm, frac=frac, flat=flat, sea=sea.astype(np.float16), rgb=bilde.compact_rgb(rgb))
    del dem, chm, frac, flat, sea, rgb
    if not (navn := stedsnavn.navn(g, kilder)):
        log("Uten stedsnavn")
    lag.pts += navn
    if sted.flate is not None:
        lag.klipp(sted.flate)
    valg = Valg(kantdyp=30 * s if s >= 2 else 60, naboland=sted.naboland, utsnitt=bool(a.utsnitt) or not sted.oy)
    L = build(g, lag, D, sted.isl, sted.other, cg, omr, valg, np.random.default_rng(o["bygging.fro"]))
    if not L.land.any():
        sys.exit(f"Stopper: det er ikke noe land i utsnittet for {omr.navn}.")
    objs = samle_objekter(L)

    ylo, hi = int(L.ground.min()), max(int(L.ground.max()), int(objs[:, 1].max()) if len(objs) else 0)
    miny, maxy = o.versjon.bunn_y, o.versjon.topp_y
    pack = ylo < miny + 2 or hi > maxy - 4
    if pack:
        miny, maxy = min(miny, (ylo - 4) // 16 * 16), min(2032, max(maxy, (hi + 48) // 16 * 16 + 16))
    log(
        f"Høyder i spillet: y {ylo} til {hi}"
        + (f", utvidet byggehøyde {miny}..{maxy} (spill i {o.versjon.navn})" if pack else ", vanlig byggehøyde")
    )

    folder = verdensnavn(a, o)
    world = ut / folder
    ferdig = world
    ut.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="_bygg_", dir=ut))
    world = tmp / folder
    (world / "region").mkdir(parents=True)  # egen mappe per bygg
    for k, v in L.ferdig().items():
        np.save(tmp / f"{k}.npy", v)
    json.dump(L.skilt, open(tmp / "signs.json", "w", encoding="utf8"))
    objs = objs[(objs[:, 0] >= 0) & (objs[:, 2] >= 0) & (objs[:, 0] < W) & (objs[:, 2] < H)]
    lagre_objekter(tmp, objs, W)
    jobs = [
        (str(tmp), str(world / "region"), x, z, miny, maxy, o.versjon.data)
        for z in range(H // 512)
        for x in range(W // 512)
    ]
    log(f"Skriver {len(jobs)} regioner med {o.prosesser} prosesser")
    with ProcessPoolExecutor(o.prosesser) as pool:
        for i, _ in enumerate(pool.map(write_region, jobs), 1):
            if i % 10 == 0 or i == len(jobs):
                log(f"  {i}/{len(jobs)}")

    if a.spawn:
        la, lo = map(float, a.spawn.split(","))
    elif a.utsnitt:  # midt i utsnittet
        la, lo = map(float, a.utsnitt.split(",")[:2])
    else:
        la, lo = (o["start"][k] for k in ("lat", "lon")) if "start" in o.data else sted.sentrum[::-1]
    cx, cz = (int(v) for v in g.cell(*T.transform(lo, la)))
    ok = L.land & (L.water <= L.ground) & (L.surf != B["cobblestone"])
    z, x = np.nonzero(ok)
    nr = np.argmin((z - cz) ** 2 + (x - cx) ** 2)
    sx, sz = int(x[nr]), int(z[nr])
    col = objs[(objs[:, 0] == sx) & (objs[:, 2] == sz), 1]
    sy = max(int(L.ground[sz, sx]), int(col.max()) if len(col) else -999) + 1
    level_dat(
        world,
        f"{omr.navn} 1:{s:g}",
        (sx, sy, sz),
        miny,
        maxy,
        min(round(valg.kantdyp / s), omr.hav - miny - 3),
        W,
        H,
        pack,
        hav=omr.hav,
        versjon=o.versjon,
    )
    fra_linjen = {"utsnitt": a.utsnitt, "naboland": a.naboland, "spawn": a.spawn}
    av = grunnlag(o, {k: v for k, v in fra_linjen.items() if v}, rot.bilde)
    manifest(world, omr, g, (sx, sy, sz), o, brukte(kilder), bygget_av=av)
    full = preview(L.ferdig(), objs, ut / f"{folder}_kart.png")
    q = min(full.size)
    full.crop(((full.width - q) // 2, (full.height - q) // 2, (full.width + q) // 2, (full.height + q) // 2)).resize(
        (64, 64)
    ).save(world / "icon.png")
    if a.panorama:
        ox, oz, oy, lx, lz, ly = map(float, a.panorama.split(","))
        arr = np.asarray(full)
        tt = np.maximum(L.ground, L.water)
        panorama(tt, arr, ut / f"{folder}_panorama.jpg", (ox * W, oz * H, oy), (lx * W, lz * H, ly), omr.hav)
    ingress = f"{omr.navn} 1:{s:g}. {W} x {H} blokker. Nord er opp (negativ Z)."
    (world / "KILDER.txt").write_text(kilder_txt(ingress, kilder), encoding="utf8")
    bytt_inn(world, ferdig, o["bygging.overskriv"])
    world = ferdig
    shutil.rmtree(tmp, ignore_errors=True)
    zf = shutil.make_archive(str(ut / folder), "zip", ut, folder)
    if a.saves:
        d = Path(os.environ.get("APPDATA", Path.home())) / ".minecraft/saves" if a.saves == "auto" else Path(a.saves)
        if sys.platform == "darwin" and a.saves == "auto":
            d = Path.home() / "Library/Application Support/minecraft/saves"
        t = d / folder
        if t.exists():
            log(f"{t} finnes fra før og blir ikke overskrevet.")
        elif not d.exists():
            log(f"Fant ikke {d}.")
        else:
            shutil.copytree(world, t)
            log(f"Lagt i {t}")
    log(f"Ferdig: {world}  ({os.path.getsize(zf) / 1e6:.0f} MB zip). Du starter ved x={sx} y={sy} z={sz}.")
    return world, g


def _i_grader(b, T):
    """En boks i lokale meter som (vest, sør, øst, nord) i grader, stor nok til å dekke hele."""
    return T.transform_bounds(*b, densify_pts=50, direction="INVERSE")


def _finn_oya(land, cg, punkt, o: Oppsett):
    """Øya punktet ligger på, og de store øyene rundt. Stopper når arealet ikke stemmer."""
    c = cg.s
    isl = main_island(land, cg, punkt)
    km2 = isl.sum() * c * c / 1e6
    log(f"Fant øya: ca. {km2:.0f} km²")
    areal = o.data.get("kontroll", {}).get("areal_km2")
    if areal and not areal["min"] < km2 < areal["maks"]:
        sys.exit(
            f"Stopper: øya skal være {areal['min']} til {areal['maks']} km², men høydemodellen ga {km2:.0f}. "
            f"Se etter ødelagte ruter i cachen med hent --sjekk-filer, og prøv igjen."
        )
    lb, nb = ndi.label(land & ~isl, np.ones((3, 3)))
    big = np.bincount(lb.ravel()) * c * c > 1.5e6
    big[0] = False
    return isl, ndi.binary_dilation(big[lb], iterations=2) & ~isl
