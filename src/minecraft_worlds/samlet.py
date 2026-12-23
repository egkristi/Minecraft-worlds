# SPDX-License-Identifier: Apache-2.0
"""Rognsund: Stjernøya, Seiland og Sørøya i én verden, med Altafjorden, Rognsund, Sørøysundet og Loppa ut til fylkesgrensen mot Troms.

    uv run minecraft-worlds bygg rognsund      bygger hele verdenen (flere timer nedlasting og regning første gang)

De tre øyene bygges av 1 m laserdata. Fastlandet og naboøyene bygges av hvert fjerde målepunkt, og bare i et belte langs fjordene.
Bygder langs fjordene får likevel hus fra 1 m data. Verdenen bygges i ruter med felles terskler, slik at skjøtene ikke synes.

Verdenen bygges i en egen mappe og bytter plass med den forrige når alt er ferdig. Avbrytes byggingen, fortsetter den der den slapp,
så lenge koden og kartutsnittet er de samme.
"""

import argparse
import json
import os
import pickle
import shutil
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import ndimage as ndi

from .kart.oversikt import oversikt
from .kilder import bilde, geonorge, hoyde, sjo, stedsnavn
from .kilder.cache import Cache
from .konfigurasjon import Kilde, Oppsett
from .liv import plassering
from .logg import log
from .manifest import kildehash
from .minecraft.blokker import B
from .minecraft.region import lagre_objekter, write_region
from .motor import terreng
from .motor.bygg import build, samle_objekter
from .motor.kartlag import Kartlag, rettelser
from .motor.omrade import Valg
from .motor.rangering import Terskler
from .motor.rutenett import Grid, near_grid, til_lokal, upsample
from .omrader import DETALJ, FASTLAND, HELE, OYER, RAMME, ROGNSUND, RUTER
from .valg import krev_innebygd, legg_til, nett, oppsett_fra

S = 4.0  # meter per blokk
RUTE, PAD = RUTER["regioner"], RUTER["overlapp_blokker"]
X0, X1, Y0, Y1 = (RAMME[k] for k in ("vest", "ost", "sor", "nord"))
TERRENG = ("motor", "minecraft", "kilder", "landprofiler", "omrader.py", "samlet.py")  # koden som avgjør terrenget


class Finn:
    """Leser kartruter fra alle øyenes cache før noe lastes ned på nytt."""

    def __init__(self, cache: Cache, kilder: dict[str, Kilde]):
        self.kilder, self.crs = kilder, kilder["nhm_dtm"].projeksjon
        self.own, self.dirs = cache.under("rognsund"), [cache.mappe / o for o in OYER]

    def __call__(self, kind, q, res):
        n = f"{kind}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif"
        for d in self.dirs:
            if (d / n).exists():
                return d / n
        return hoyde.wcs_tile(self.own, self.kilder[f"nhm_{kind}"], kind, q, res)


def plan(finn, geo):
    """Oversikt på 50 m: hva er land, hvilke øyer er hvilke, og hva skal være med."""
    c, belte, kant = 50.0, FASTLAND["belte_m"], FASTLAND["avrunding_m"]
    (fylke,) = FASTLAND["utelat_fylker"]
    cg = Grid(X0 - 5000, Y1 + 5000, int((X1 - X0 + 10000) / c), int((Y1 - Y0 + 10000) / c), c, ROGNSUND.proj)
    dem = terreng.overview(cg, finn, finn.crs)
    land = dem > 0.3
    lab, n = ndi.label(land, np.ones((3, 3)))
    T = til_lokal(ROGNSUND.proj)
    isl = np.zeros(land.shape, bool)
    for o in OYER.values():
        x, z = (int(v) for v in cg.cell(*T.transform(*o.punkt)))
        m = lab == lab[z, x]
        assert lab[z, x] and o.areal[0] < m.sum() * c * c / 1e6 < o.areal[1], o.navn
        isl |= m
    wl, n = ndi.label(~land)
    size = np.bincount(wl.ravel())
    size[0] = 0
    sea = wl == size.argmax()
    inn = ndi.distance_transform_edt(~sea) * c
    taper = np.clip((belte + kant - inn) / kant, 0, 1)
    taper = taper * taper * (3 - 2 * taper)
    hull = ndi.binary_fill_holes(taper > 0.98) & land
    hl, _ = ndi.label(hull & (taper < 0.98))
    hs = np.bincount(hl.ravel()) * c * c < 1.5e8
    hs[0] = False
    taper[hs[hl]] = 1
    from rasterio.features import rasterize
    from shapely.ops import transform

    flate = lambda slag, nr: rasterize(
        [transform(T.transform, geonorge.omrade(geo, finn.kilder["grenser"], slag, nr))],
        cg.shape,
        transform=cg.tr,
        dtype="uint8",
    ).astype(bool)
    for nr in HELE:
        taper[flate("kommuner", nr)] = 1
    taper *= np.clip(1 - ndi.distance_transform_edt(flate("fylker", fylke)) * c / 1200, 0, 1)
    taper[isl] = 1  # Loppa er med i sin helhet, og landet slutter ved fylkesgrensen
    fin = isl.copy()
    for p in DETALJ:
        x, z = (int(v) for v in cg.cell(*T.transform(p["lon"], p["lat"])))
        l = lab[z - 8 : z + 9, x - 8 : x + 9]
        fin |= lab == np.bincount(l[l > 0]).argmax()
    keep = land & (taper > 0.02)
    ut = ndi.distance_transform_edt(~keep) * c
    fjord = ndi.distance_transform_edt(ut < 9000) * c
    vekt = np.maximum(
        np.clip((4500 - ut) / 1000, 0, 1), np.clip((fjord - 7500) / 1500, 0, 1)
    )  # ekte dybder også midt i fjordene
    log(f"Land i verdenen: {keep.sum() * c * c / 1e6:.0f} km², derav de tre øyene {isl.sum() * c * c / 1e6:.0f} km²")
    return cg, dem, isl, keep, taper, vekt, fin


def inputs(g, cache, finn, P, detail, low):
    cg, _, isl, keep, taper, vekt, _f = P
    near = near_grid(keep, g, cg, 300)
    dem, chm, frac, flat, roofs = terreng.load_terrain(g, finn, finn.crs, detail, low=low)
    t = upsample(taper, cg, g)
    top = upsample(isl, cg, g) < 0.5
    dem *= t
    hi = top & (dem > 1000)
    dem[hi] = 1000 + (dem[hi] - 1000) * 0.36  # fastlandstopper over 1000 m dempes for å få plass
    frac &= t > 0.02
    if t.min() < 0.98:
        chm[t < 0.5] = 0
        flat &= t > 0.98
    try:
        sea = sjo.load_sea(g, cache, finn.kilder["emodnet"])
    except Exception as ex:
        log(f"  uten dybder: {str(ex)[:100]}")
        sea = np.full(g.shape, np.nan, np.float32)
    rgb = bilde.load_rgb(g, cache, finn.kilder["satellitt"], None, near)
    return dict(
        dem=dem,
        chm=chm,
        frac=frac,
        flat=flat,
        sea=sea.astype(np.float16),
        rgb=bilde.compact_rgb(rgb),
        vekt=upsample(vekt, cg, g).astype(np.float32),
    ), roofs


def byggeversjon(oppsett: Oppsett) -> str:
    """Alt som avgjør terrenget. Ferdige ruter og felles terskler brukes bare om igjen når dette er likt."""
    egne = [p.read_text(encoding="utf8") for p in sorted(oppsett.mappe("rettelser").glob("*.geojson"))]
    regnemaate = np.__version__, os.environ.get("NPY_DISABLE_CPU_FEATURES")
    return kildehash(TERRENG, (X0, X1, Y0, Y1, egne, oppsett.kilder, oppsett.versjon, regnemaate))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="minecraft-worlds bygg rognsund")
    ap.set_defaults(oy="rognsund")
    legg_til(ap, "ut", "cache", "prosesser")
    ap.add_argument("--bare-terreng", action="store_true", help="stopp før dyr, båter og kart")
    ap.add_argument(
        "--bare-ruter",
        nargs="+",
        metavar="X_Z",
        help="prøvebygg med bare disse byggerutene, for eksempel 30_20 30_30. Resten blir åpent hav, og resultatet får navnet Rognsund_1-4_prove",
    )
    a = ap.parse_args(argv)
    oppsett = oppsett_fra(a, a.oy)
    krev_innebygd(oppsett, a.oy, ("rognsund",))
    kilder, ut, prosesser = oppsett.kilder, oppsett.mappe("ut"), oppsett.prosesser
    valg = Valg(kantdyp=160.0, naboland=True, utsnitt=True)
    omr = ROGNSUND
    root = Cache(oppsett.mappe("cache"), nett(oppsett))
    cache = root.under("rognsund")
    cache.mappe.mkdir(parents=True, exist_ok=True)
    finn = Finn(root, kilder)
    W, H = round((X1 - X0) / S / 512) * 512, round((Y1 - Y0) / S / 512) * 512
    G = Grid(X0, Y1, W, H, S, omr.proj)
    log(f"Verden: {W} x {H} blokker, {W // 512} x {H // 512} regioner")
    geo = root.under("geonorge")
    P = cg, dem50, isl, keep, taper, vekt, fin = plan(finn, geo)
    navn, tmp = ("Rognsund_1-4_prove", "_samlet_prove") if a.bare_ruter else ("Rognsund_1-4", "_samlet")
    ferdig = ut / navn
    world = ut / f"{navn}.bygges"
    tmp = ut / tmp
    versjon = byggeversjon(oppsett)
    st = json.loads((tmp / "stat.json").read_text()) if (tmp / "stat.json").exists() else {}
    if st.get("versjon") != versjon:  # annen kode eller annet utsnitt: begynn på nytt
        shutil.rmtree(world, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
        st = {"versjon": versjon, "ruter": {}}
    (world / "region").mkdir(parents=True, exist_ok=True)
    tmp.mkdir(exist_ok=True)
    stat = st["ruter"]
    log(f"Versjon {versjon}, {len(stat)} ruter ferdige fra før")

    log("Stedsnavn")
    names = stedsnavn.fetch_names(G, cache, kilder["stedsnavn"])
    bygd = np.zeros(cg.shape, bool)
    rad = {"By": 2600, "Tettsted": 1500, "Tettbebyggelse": 900, "Bygdelag (bygd)": 600, "Grend": 600}
    for x, y, t in names:
        r = rad.get(t["kind"])
        cx, cz = (int(v) for v in cg.cell(x, y))
        if r and 0 <= cx < cg.W and 0 <= cz < cg.H:
            q = int(r / cg.s)
            zz, xx = np.ogrid[-q : q + 1, -q : q + 1]
            z0, x0 = max(0, cz - q), max(0, cx - q)
            d = (zz * zz + xx * xx <= q * q)[z0 - cz + q :, x0 - cx + q :]
            sl = bygd[z0 : cz + q + 1, x0 : cx + q + 1]
            sl |= d[: sl.shape[0], : sl.shape[1]]
    bygd &= keep & ~fin
    detalj = fin | bygd
    log(f"  {len(names)} navn, bygder på fastlandet med full detalj: {bygd.sum() * cg.s**2 / 1e6:.0f} km²")

    log("Veier, bygninger, breer og kaier fra Kartverket")
    kart = geonorge.Kart(geo, kilder, omr.kommuner, omr.proj)

    def objekter(g, tak):
        """Alt av kartdata, hus, navn og egne rettelser i ett rutenett."""
        w, s, e, n = g.bounds
        o = Kartlag()
        o.pts = [q for q in names if w < q[0] < e and s < q[1] < n]
        tak, typ = geonorge.bygninger(tak, kart.felt(o, g))
        fjern = []
        for oy in (*OYER, "rognsund"):
            fjern += rettelser(o, oppsett.mappe("rettelser") / f"{oy}.geojson", omr.proj)
        egne = o.poly.get("building", [])
        ok = [
            i
            for i, p in enumerate(tak)
            if not any(q.intersects(p) for q in fjern) and not any(q.intersects(p) for q in egne)
        ]
        o.poly["building"], o.hustype = egne + [tak[i] for i in ok], [0] * len(egne) + [typ[i] for i in ok]
        o.poly.setdefault("bre", [])
        return o

    ref = cache.mappe / f"felles_{versjon}.pkl"
    if not ref.exists():  # felles terskler og bekker fra hele området på 16 m
        log("Felles terskler på 16 m")
        g = Grid(X0, Y1, W // 4, H // 4, 16.0, omr.proj)
        D, _r = inputs(g, cache, finn, P, lambda b: False, near_grid(keep, g, cg, 400))
        felles = Terskler()
        build(g, Kartlag(), D, None, None, cg, omr, valg, np.random.default_rng(1), felles)
        ref.write_bytes(pickle.dumps(felles.funnet))
        del D, felles
    terskler = Terskler(pickle.loads(ref.read_bytes()))

    nx, nz = W // 512, H // 512
    tb = dict(ground=np.int16, water=np.int16, surf=np.uint8)
    ov = {
        k: np.lib.format.open_memmap(
            tmp / f"o_{k}.npy", mode="r+" if (tmp / f"o_{k}.npy").exists() else "w+", dtype=v, shape=(H // 2, W // 2)
        )
        for k, v in tb.items()
    }  # halv oppløsning til kart og liv
    blocks = [(i, j) for j in range(0, nz, RUTE) for i in range(0, nx, RUTE)]
    for i, j in blocks:
        key = f"{i}_{j}"
        w, h = min(RUTE, nx - i) * 512, min(RUTE, nz - j) * 512
        if key in stat and all(
            (world / "region" / f"r.{x}.{z}.mca").exists() and (world / "region" / f"r.{x}.{z}.mca").stat().st_size == n
            for x, z, n in stat[key]["filer"]
        ):
            continue
        g = Grid(X0 + (i * 512 - PAD) * S, Y1 - (j * 512 - PAD) * S, w + 2 * PAD, h + 2 * PAD, S, omr.proj)
        mk = upsample(keep, cg, g) > 0.01
        va = upsample(vekt, cg, g)
        core = np.s_[PAD : PAD + h, PAD : PAD + w]
        utelatt = a.bare_ruter and key not in a.bare_ruter
        if utelatt or not mk.any():
            for k, v in (("ground", omr.hav - 40), ("water", omr.hav), ("surf", B["gravel"])):
                ov[k][j * 256 : j * 256 + h // 2, i * 256 : i * 256 + w // 2] = v
            if not utelatt:
                stat[key] = dict(antall=[0, 0, 0], filer=[])
            continue
        log(f"=== Rute {key} ({blocks.index((i, j)) + 1}/{len(blocks)})")
        D, roofs = inputs(g, cache, finn, P, near_grid(detalj, g, cg, 150), near_grid(keep, g, cg, 300))
        o = objekter(g, roofs)
        L = build(g, o, D, None, None, cg, omr, valg, np.random.default_rng(1000 + i * 100 + j), terskler)
        objs, signs, L = samle_objekter(L), L.skilt, L.ferdig()
        for k in L:
            np.save(tmp / f"{k}.npy", L[k][core])
        for k in tb:
            ov[k][j * 256 : j * 256 + h // 2, i * 256 : i * 256 + w // 2] = L[k][core][::2, ::2]
        objs[:, 0] -= PAD
        objs[:, 2] -= PAD
        objs = objs[(objs[:, 0] >= 0) & (objs[:, 2] >= 0) & (objs[:, 0] < w) & (objs[:, 2] < h)]
        json.dump(
            [(q[0] - PAD, q[1], q[2] - PAD, *q[3:]) for q in signs if PAD <= q[0] < PAD + w and PAD <= q[2] < PAD + h],
            open(tmp / "signs.json", "w", encoding="utf8"),
        )
        ny, xx = w // 512, h // 512
        for f in tmp.glob("obj_*.npy"):
            f.unlink()
        lagre_objekter(tmp, objs, w)
        vc = va[core]
        jobs = [
            (str(tmp), str(world / "region"), x, z, -64, 320, oppsett.versjon.data, i, j)
            for z in range(xx)
            for x in range(ny)
            if vc[z * 512 : z * 512 + 512 : 8, x * 512 : x * 512 + 512 : 8].max() > 0.02
        ]  # åpent hav lages av spillet
        lo, hi = int(L["ground"].min()), int(max(L["ground"].max(), objs[:, 1].max() if len(objs) else 0))
        assert lo > -64 and hi < 320, (lo, hi)
        m = objs[:, 3] == B["birch_log"]
        ntre = len(np.unique(objs[m, 0].astype(np.int64) << 20 | objs[m, 2]))
        hx = [
            g.cell(p.centroid.x, p.centroid.y) for p in o.poly["building"]
        ]  # én stamme per tre, og hus uten overlappen
        nhus = int(sum(PAD <= x < PAD + w and PAD <= z < PAD + h for x, z in hx))
        del L, objs, D
        with ProcessPoolExecutor(prosesser) as ex:
            list(ex.map(write_region, jobs))
        stat[key] = dict(
            antall=[ntre, nhus, len(json.load(open(tmp / "signs.json", encoding="utf8")))],
            filer=[
                (i + q[2], j + q[3], (world / "region" / f"r.{i + q[2]}.{j + q[3]}.mca").stat().st_size) for q in jobs
            ],
        )
        (tmp / "stat.json").write_text(json.dumps(st))
        log(f"    {len(jobs)} regioner skrevet, y {lo}..{hi}")
        for v in ov.values():
            v.flush()
    (tmp / "stat.json").write_text(json.dumps(st))
    tall = [int(v) for v in np.sum([v["antall"] for v in stat.values()], axis=0)]
    log(f"Terrenget er ferdig: {tall[0]} trær, {tall[1]} hus, {tall[2]} skilt")
    if a.bare_terreng:
        return
    ov["vekt"] = upsample(vekt, cg, Grid(X0, Y1, W // 2, H // 2, 2 * S, omr.proj)) > 0.02
    sp = plassering.fullfor(omr, oppsett, G, ov, names, world, tmp, tall, kart.ruter)
    oversikt(omr, G, cg, dem50, ov, names, world, ut, tmp, ut / "kart" if a.bare_ruter else oppsett.mappe("nettkart"))
    gammel = ut / f"{navn}.forrige"
    shutil.rmtree(gammel, ignore_errors=True)
    if ferdig.exists():
        ferdig.rename(gammel)
    world.rename(ferdig)
    shutil.rmtree(gammel, ignore_errors=True)
    stat.clear()
    (tmp / "stat.json").unlink()
    log(f"Ferdig: {ferdig}. Du starter ved {sp}")


if __name__ == "__main__":
    main()
