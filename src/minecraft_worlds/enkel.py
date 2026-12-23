# SPDX-License-Identifier: Apache-2.0
"""Bygger ett sted i ett stykke: en øy, en radius, en boks, et polygon eller kommuner.

Kilder: Kartverket (Nasjonal høydemodell DTM/DOM, stedsnavn, CC BY 4.0), Sentinel-2 cloudless by EOX
(Copernicus), EMODnet Bathymetry (CC BY 4.0) og, når tjenesten svarer, OpenStreetMap (ODbL).
"""

import argparse
import glob
import json
import math
import os
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from rasterio.features import rasterize
from scipy import ndimage as ndi
from shapely.geometry import box
from shapely.ops import transform

from .kart.bilder import panorama, preview
from .kilder import bilde, geonorge, hoyde, osm, sjo, stedsnavn
from .kilder.cache import Cache
from .konfigurasjon import Oppsett
from .konfigurasjon.definisjon import omrade
from .logg import log
from .manifest import manifest
from .minecraft.blokker import B
from .minecraft.niva import level_dat
from .minecraft.region import lagre_objekter, write_region
from .motor import terreng
from .motor.bygg import build, samle_objekter
from .motor.kartlag import Kartlag, rettelser
from .motor.omrade import Valg
from .motor.rutenett import Grid, main_island, near_grid, til_lokal
from .utsnitt import les_utsnitt


def bygg(a: argparse.Namespace, o: Oppsett, rot: Cache) -> tuple[Path, Grid]:
    """Bygger stedet, eller bare det som er innenfor --utsnitt. Gir mappen med verdenen, og rutenettet den ligger i."""
    s, kilder, ut = o["bygging.meter_per_blokk"], o.kilder, o.mappe("ut")
    cache, geo = rot.under(o.verden), rot.under("geonorge")
    u = les_utsnitt(o, lambda nr: geonorge.omrade(geo, kilder["grenser"], "kommuner", nr))
    omr = omrade(o, u.sentrum)
    T = til_lokal(omr.proj)
    ramme = u.ramme(T)
    hele = ramme if u.oy else (ramme[0] - 2000, ramme[1] - 2000, ramme[2] + 2000, ramme[3] + 2000)
    grader = u.boks if u.oy and u.boks else _i_grader(hele, T)
    finn, crs = hoyde.finner(cache, kilder), kilder["nhm_dtm"].projeksjon

    log("Veier, bygninger og arealdekke fra Kartverket")
    kart, lag = None, Kartlag()
    try:
        kommuner = o.data.get("kommuner") or geonorge.kommuner_i(geo, kilder["grenser"], box(*grader))
        kart = geonorge.Kart(geo, kilder, kommuner, omr.proj)
    except Exception as ex:
        log(f"  uten Geonorge ({str(ex)[:120]}), prøver OpenStreetMap")
        try:
            lag = osm.les(osm.fetch_osm(cache, kilder["osm"], grader), omr.proj)
        except Exception as ex:
            log(f"  uten OpenStreetMap: {str(ex)[:160]}")
    c = 50.0
    cg = Grid(hele[0], hele[3], int((hele[2] - hele[0]) / c), int((hele[3] - hele[1]) / c), c, omr.proj)
    log("Oversikt fra høydemodellen")
    cl = terreng.overview(cg, finn, crs) > 0.3
    isl, other = _finn_oya(cl, cg, u.sentrum, o) if u.oy else (cl, np.zeros(cl.shape, bool))
    innenfor = flate = None
    if u.flate is not None:  # det som er utenfor grensen, tas bort
        flate = transform(T.transform, u.flate)
        innenfor = lambda g: rasterize([flate], g.shape, transform=g.tr, dtype="uint8").astype(bool)
        isl = isl & innenfor(cg)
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
    near = near_grid(cl if naboland and innenfor is None else isl, g, cg, 400)
    dem, chm, frac, flat, roofs = terreng.load_terrain(
        g, finn, crs, near, [f for p in a.dem for f in (glob.glob(p) or [p])] if a.dem else None
    )
    if innenfor is not None:
        frac = (frac >= 0.5) & innenfor(g)
    if kart:
        roofs, lag.hustype = geonorge.bygninger(roofs, kart.felt(lag, g))
    fjern = [p for fil in o.data.get("rettelser", []) for p in rettelser(lag, fil, omr.proj)]
    hustype = lag.hustype or [0] * len(roofs)
    behold = [i for i, p in enumerate(roofs) if not any(q.intersects(p) for q in fjern)]
    roofs, hustype = [roofs[i] for i in behold], [hustype[i] for i in behold]
    if roofs:  # registrerte hus beholdes, laserdata fyller på med resten
        from shapely.strtree import STRtree

        kjent = lag.poly.get("building", [])
        tre = STRtree(kjent) if kjent else None
        ny = [i for i, p in enumerate(roofs) if tre is None or not len(tre.query(p, "intersects"))]
        lag.poly["building"] = kjent + [roofs[i] for i in ny]
        lag.hustype = [0] * len(kjent) + [hustype[i] for i in ny]
    try:
        sea = sjo.load_sea(g, cache, kilder["emodnet"])
    except Exception as ex:
        log(f"Uten dybdedata ({ex}); bruker avstand fra land.")
        sea = np.full(g.shape, np.nan, np.float32)
    rgb = bilde.load_rgb(g, cache, kilder["satellitt"], a.ortofoto, near)
    D = dict(dem=dem, chm=chm, frac=frac, flat=flat, sea=sea.astype(np.float16), rgb=bilde.compact_rgb(rgb))
    del dem, chm, frac, flat, sea, rgb
    try:
        lag.pts += stedsnavn.fetch_names(g, cache, kilder["stedsnavn"])
    except Exception as ex:
        log(f"Uten stedsnavn: {ex}")
    if flate is not None:
        lag.klipp(flate)
    valg = Valg(kantdyp=30 * s if s >= 2 else 60, naboland=naboland, utsnitt=bool(a.utsnitt) or not u.oy)
    L = build(g, lag, D, isl, other, cg, omr, valg, np.random.default_rng(o["bygging.fro"]))
    if not L.land.any():
        sys.exit(f"Stopper: det er ikke noe land i utsnittet for {omr.navn}.")
    objs = samle_objekter(L)

    ylo, hi = int(L.ground.min()), max(int(L.ground.max()), int(objs[:, 1].max()) if len(objs) else 0)
    pack = ylo < -62 or hi > 316
    miny, maxy = (
        (min(-64, (ylo - 4) // 16 * 16), min(2032, max(320, (hi + 48) // 16 * 16 + 16))) if pack else (-64, 320)
    )
    log(
        f"Høyder i spillet: y {ylo} til {hi}"
        + (f", utvidet byggehøyde {miny}..{maxy} (spill i {o.versjon.navn})" if pack else ", vanlig byggehøyde")
    )

    folder = o.verdensmappe + ("_utsnitt" if a.utsnitt else "")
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
    elif not a.utsnitt:  # ellers starter spilleren midt i utsnittet
        la, lo = (o["start"][k] for k in ("lat", "lon")) if "start" in o.data else u.sentrum[::-1]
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
    manifest(world, omr, g, (sx, sy, sz), o)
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
    (world / "KILDER.txt").write_text(
        f"{omr.navn} 1:{s:g}. {W} x {H} blokker. Nord er opp (negativ Z).\n\nTerreng, kyst, vann, trær, hus, {'veier, ' if kart else ''}stedsnavn: © Kartverket, CC BY 4.0\nBilde: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data), lag {kilder['satellitt'].lag}\n"
        "Dybder: EMODnet Bathymetry Consortium, CC BY 4.0. Ikke for navigasjon.\n"
        + ("Veier, navn m.m.: © OpenStreetMap-bidragsytere, ODbL\n" if lag.line and not kart else "")
        + "Verdener publisert av Minecraft-worlds har lisensen CC BY 4.0. Krediter prosjektet og kildene over: https://github.com/egkristi/Minecraft-worlds\n",
        encoding="utf8",
    )
    if ferdig.exists():  # først nå byttes en eldre verden ut, og den blir liggende
        kopi = ferdig.with_name(f"{folder}_gammel_{time.strftime('%Y%m%d-%H%M%S')}")
        ferdig.rename(kopi)
        log(f"Forrige bygg er flyttet til {kopi}")
    world.rename(ferdig)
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
            f"Se etter ødelagte ruter i cachen ({o.mappe('cache') / o.verden}), og prøv igjen."
        )
    lb, nb = ndi.label(land & ~isl, np.ones((3, 3)))
    big = np.bincount(lb.ravel()) * c * c > 1.5e6
    big[0] = False
    return isl, ndi.binary_dilation(big[lb], iterations=2) & ~isl
