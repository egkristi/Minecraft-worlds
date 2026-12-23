# SPDX-License-Identifier: Apache-2.0
"""Norske øyer i Minecraft (Java Edition), bygget av åpne kartdata.

    uv run minecraft-worlds bygg stjernoya                 hele Stjernøya, 1:4 (vanlig byggehøyde)
    uv run minecraft-worlds bygg seiland --saves auto      hele Seiland, rett inn i Minecraft
    uv run minecraft-worlds bygg stjernoya --skala 1 --utsnitt 70.3415,22.8356,1000    1:1 rundt et punkt
    uv run minecraft-worlds bygg seiland --ortofoto bilde.tif    eget georeferert flyfoto oppå satellittbildet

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
from scipy import ndimage as ndi

from .kart.bilder import panorama, preview
from .kilder import bilde, geonorge, hoyde, osm, sjo, stedsnavn
from .kilder.cache import Cache
from .logg import log
from .manifest import manifest
from .minecraft.blokker import B
from .minecraft.niva import level_dat
from .minecraft.region import lagre_objekter, write_region
from .minecraft.versjon import MCNAME
from .motor import terreng
from .motor.bygg import build, samle_objekter
from .motor.kartlag import Kartlag, rettelser
from .motor.omrade import Valg
from .motor.rutenett import Grid, main_island, near_grid, til_lokal
from .omrader import OYER

RETTELSER = Path(__file__).parents[2] / "rettelser"


def argumenter() -> argparse.ArgumentParser:
    """Argumentene til minecraft-worlds bygg for én øy."""
    ap = argparse.ArgumentParser(
        prog="minecraft-worlds bygg", description="Bygger en norsk øy som Minecraft-verden (Java Edition)."
    )
    ap.add_argument("oy", choices=sorted(OYER), help="hvilken øy")
    ap.add_argument("--skala", type=float, default=4, help="meter per blokk: 4 (standard), 2 eller 1")
    ap.add_argument("--utsnitt", help="lat,lon,radius_i_meter for bare en del av øya")
    ap.add_argument("--dem", nargs="*", help="egne høyde-GeoTIFF-er (f.eks. fra hoydedata.no) i stedet for nedlasting")
    ap.add_argument("--ortofoto", nargs="*", help="georeferert flyfoto (GeoTIFF) som legges over satellittbildet")
    ap.add_argument(
        "--bildelag", default="s2cloudless_3857", help="EOX-lag, f.eks. s2cloudless-2024_3857 (ikke-kommersiell lisens)"
    )
    ap.add_argument("--naboland", action="store_true", help="ta med Seiland, Altneset osv. som havner innenfor kartet")
    ap.add_argument("--spawn", help="lat,lon for startpunktet (standard: en bygd på øya, eller midt i utsnittet)")
    ap.add_argument("--margin", type=float, default=1200, help="meter sjø rundt øya")
    ap.add_argument("--ut", default="ut")
    ap.add_argument("--cache", default="cache")
    ap.add_argument("--saves", help="kopier ferdig verden hit, eller 'auto' for .minecraft/saves")
    ap.add_argument(
        "--panorama",
        help="ekstra perspektivbilde: øye og mål som x,z,y,x,z,y (x og z som andel 0..1 av kartet, y i blokker)",
    )
    ap.add_argument("--prosesser", type=int, default=max(1, min(12, (os.cpu_count() or 2) - 1)))
    return ap


def main(argv=None) -> None:
    a = argumenter().parse_args(argv)
    bygg(a, Cache(a.cache))


def bygg(a: argparse.Namespace, rot: Cache) -> tuple[Path, Grid]:
    """Bygger en øy, eller et utsnitt av den. Gir mappen med verdenen, og rutenettet den ligger i."""
    omr, s = OYER[a.oy], a.skala
    if s < 1:
        sys.exit("Skala under 1 m per blokk gir ikke mer detalj enn høydemodellen har.")
    cache = rot.under(a.oy)
    finn = lambda kind, q, res: hoyde.wcs_tile(cache, kind, q, res)

    log("Veier, bygninger og arealdekke fra Kartverket")
    kart, lag = None, Kartlag()
    try:
        kart = geonorge.Kart(rot.under("geonorge"), omr.kommuner, omr.proj)
    except Exception as ex:
        log(f"  uten Geonorge ({str(ex)[:120]}), prøver OpenStreetMap")
        try:
            lag = osm.les(osm.fetch_osm(cache, omr.boks), omr.proj)
        except Exception as ex:
            log(f"  uten OpenStreetMap: {str(ex)[:160]}")
    T = til_lokal(omr.proj)
    w, s_, e, n = omr.boks
    xs, ys = T.transform([w, e, w, e], [s_, s_, n, n])
    c = 50.0
    cg = Grid(min(xs), max(ys), int((max(xs) - min(xs)) / c), int((max(ys) - min(ys)) / c), c, omr.proj)
    log("Oversikt fra høydemodellen")
    cl = terreng.overview(cg, finn, hoyde.CRS) > 0.3
    isl = main_island(cl, cg, omr.punkt)
    km2 = isl.sum() * c * c / 1e6
    log(f"Fant øya: ca. {km2:.0f} km²")
    if not omr.areal[0] < km2 < omr.areal[1]:
        sys.exit(
            f"Stopper: øya skal være {omr.areal} km², men høydemodellen ga {km2:.0f}. Slett cache-mappen og prøv igjen."
        )
    lb, nb = ndi.label(cl & ~isl, np.ones((3, 3)))
    big = np.bincount(lb.ravel()) * c * c > 1.5e6
    big[0] = False
    other = ndi.binary_dilation(big[lb], iterations=2) & ~isl
    if a.utsnitt:
        la, lo, r = map(float, a.utsnitt.split(","))
        x, y = T.transform(lo, la)
        box = (x - r, y - r, x + r, y + r)
    else:
        z, x = np.nonzero(isl)
        m = a.margin
        box = (
            cg.w + x.min() * c - m,
            cg.n - (z.max() + 1) * c - m,
            cg.w + (x.max() + 1) * c + m,
            cg.n - z.min() * c + m,
        )
    W, H = (math.ceil((box[2] - box[0]) / s / 512) * 512, math.ceil((box[3] - box[1]) / s / 512) * 512)
    g = Grid((box[0] + box[2]) / 2 - W * s / 2, (box[1] + box[3]) / 2 + H * s / 2, W, H, s, omr.proj)
    log(f"Verden: {W} x {H} blokker, 1:{s:g}")
    if W * H > 2e8:
        sys.exit("For stort for minnet. Bruk --skala 2 for hele øya, eller 1:1 med --utsnitt.")
    near = near_grid(cl if a.naboland else isl, g, cg, 400)
    dem, chm, frac, flat, roofs = terreng.load_terrain(
        g, finn, hoyde.CRS, near, [f for p in a.dem for f in (glob.glob(p) or [p])] if a.dem else None
    )
    if kart:
        roofs, lag.hustype = geonorge.bygninger(roofs, kart.felt(lag, g))
    fjern = rettelser(lag, RETTELSER / f"{a.oy}.geojson", omr.proj)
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
        sea = sjo.load_sea(g, cache)
    except Exception as ex:
        log(f"Uten dybdedata ({ex}); bruker avstand fra land.")
        sea = np.full(g.shape, np.nan, np.float32)
    rgb = bilde.load_rgb(g, cache, a.bildelag, a.ortofoto, near)
    D = dict(dem=dem, chm=chm, frac=frac, flat=flat, sea=sea.astype(np.float16), rgb=bilde.compact_rgb(rgb))
    del dem, chm, frac, flat, sea, rgb
    try:
        lag.pts += stedsnavn.fetch_names(g, cache)
    except Exception as ex:
        log(f"Uten stedsnavn: {ex}")
    valg = Valg(kantdyp=30 * s if s >= 2 else 60, naboland=a.naboland, utsnitt=bool(a.utsnitt))
    L = build(g, lag, D, isl, other, cg, omr, valg, np.random.default_rng(960))
    objs = samle_objekter(L)

    ylo, hi = int(L.ground.min()), max(int(L.ground.max()), int(objs[:, 1].max()) if len(objs) else 0)
    pack = ylo < -62 or hi > 316
    miny, maxy = (
        (min(-64, (ylo - 4) // 16 * 16), min(2032, max(320, (hi + 48) // 16 * 16 + 16))) if pack else (-64, 320)
    )
    log(
        f"Høyder i spillet: y {ylo} til {hi}"
        + (f", utvidet byggehøyde {miny}..{maxy} (spill i {MCNAME})" if pack else ", vanlig byggehøyde")
    )

    folder = f"{omr.mappe}_1-{s:g}" + ("_utsnitt" if a.utsnitt else "")
    world = Path(a.ut) / folder
    ferdig = world
    Path(a.ut).mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="_bygg_", dir=a.ut))
    world = tmp / folder
    (world / "region").mkdir(parents=True)  # egen mappe per bygg
    for k, v in L.ferdig().items():
        np.save(tmp / f"{k}.npy", v)
    json.dump(L.skilt, open(tmp / "signs.json", "w", encoding="utf8"))
    objs = objs[(objs[:, 0] >= 0) & (objs[:, 2] >= 0) & (objs[:, 0] < W) & (objs[:, 2] < H)]
    lagre_objekter(tmp, objs, W)
    jobs = [(str(tmp), str(world / "region"), x, z, miny, maxy) for z in range(H // 512) for x in range(W // 512)]
    log(f"Skriver {len(jobs)} regioner med {a.prosesser} prosesser")
    with ProcessPoolExecutor(a.prosesser) as pool:
        for i, _ in enumerate(pool.map(write_region, jobs), 1):
            if i % 10 == 0 or i == len(jobs):
                log(f"  {i}/{len(jobs)}")

    la, lo_ = map(float, a.spawn.split(",")) if a.spawn else (la, lo) if a.utsnitt else omr.spawn[1:]
    cx, cz = (int(v) for v in g.cell(*T.transform(lo_, la)))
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
    )
    manifest(world, omr, g, (sx, sy, sz))
    full = preview(L.ferdig(), objs, Path(a.ut) / f"{folder}_kart.png")
    q = min(full.size)
    full.crop(((full.width - q) // 2, (full.height - q) // 2, (full.width + q) // 2, (full.height + q) // 2)).resize(
        (64, 64)
    ).save(world / "icon.png")
    if a.panorama:
        ox, oz, oy, lx, lz, ly = map(float, a.panorama.split(","))
        arr = np.asarray(full)
        tt = np.maximum(L.ground, L.water)
        panorama(tt, arr, Path(a.ut) / f"{folder}_panorama.jpg", (ox * W, oz * H, oy), (lx * W, lz * H, ly), omr.hav)
    (world / "KILDER.txt").write_text(
        f"{omr.navn} 1:{s:g}. {W} x {H} blokker. Nord er opp (negativ Z).\n\nTerreng, kyst, vann, trær, hus, {'veier, ' if kart else ''}stedsnavn: © Kartverket, CC BY 4.0\nBilde: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data), lag {a.bildelag}\n"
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
    zf = shutil.make_archive(str(Path(a.ut) / folder), "zip", a.ut, folder)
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
