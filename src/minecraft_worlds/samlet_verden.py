"""Rognsund: Stjernøya, Seiland og Sørøya i én verden, med Altafjorden, Rognsund, Sørøysundet og Loppa ut til fylkesgrensen mot Troms.

    uv run minecraft-worlds bygg rognsund      bygger hele verdenen (flere timer nedlasting og regning første gang)

De tre øyene bygges av 1 m laserdata. Fastlandet og naboøyene bygges av hvert fjerde målepunkt, og bare i et belte langs fjordene.
Bygder langs fjordene får likevel hus fra 1 m data. Verdenen bygges i ruter med felles terskler, slik at skjøtene ikke synes.

Verdenen bygges i en egen mappe og bytter plass med den forrige når alt er ferdig. Avbrytes byggingen, fortsetter den der den slapp,
så lenge koden og kartutsnittet er de samme.
"""

import argparse, json, shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from . import bygg_oy as M, kartdata, plasser_liv

S, RUTE, PAD = 4.0, 10, 256  # meter per blokk, regioner per byggerute, overlapp i blokker
BELTE, KANT = 4500, 1000  # hvor langt inn på land fastlandet er med, og hvor bred avrundingen er (m)
OYER = ("stjernoya", "seiland", "soroya")
FOKUS = dict(rognsund=(70.316, 22.9926), sorøysund=(70.4441, 22.5032), altafjord=(70.10, 23.10))
VERDEN = dict(
    navn="Rognsund",
    mappe="Rognsund",
    boks=(20.6, 69.70, 25.2, 71.05),
    punkt=(22.95, 70.36),
    areal=(0, 1e9),
    hav=44,
    spawn=("Hakkstabben", 70.27852, 23.1225),
    berg="kvartsitt",
    soner=[
        ([(70.17, 22.20), (70.25, 22.20)], 12000, "gabbro"),
        ([(70.30, 22.50), (70.30, 22.80)], 9500, "gabbro"),
        ([(70.32, 23.10), (70.45, 23.20)], 11500, "gabbro"),
    ]  # Seiland-provinsen
    + [z for o in OYER for z in M.ISLES[o]["soner"]],
    funn=[f for o in OYER for f in M.ISLES[o].get("funn", [])],
)
X0, X1, Y0, Y1 = (
    -72220,
    38372,
    -52844,
    55700,
)  # utstrekning i lokale meter: fra vest for Brynnilen til øst for Seiland, og sør til forbi Kåfjord
KOMMUNER, HELE, FYLKE = (
    ("5601", "5603", "5614", "5616"),
    "5614",
    "55",
)  # Alta, Hammerfest, Loppa, Hasvik. Loppa er med i sin helhet. Troms er utenfor
DETALJ = [(70.3338, 21.4507), (70.3216, 21.7398)]  # øyer som også får 1 m data: Loppa og Silda
TERRENG = ("bygg_oy.py", "samlet_verden.py", "kartdata.py")  # filene som avgjør terrenget


class Finn:
    """Leser kartruter fra alle øyenes cache før noe lastes ned på nytt."""

    def __init__(self, cache):
        self.own, self.dirs = cache / "rognsund", [cache / o for o in OYER]

    def __call__(self, kind, q, res):
        n = f"{kind}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif"
        for d in self.dirs:
            if (d / n).exists():
                return d / n
        return M.wcs_tile(self.own, kind, q, res)


def upsample(a, cg, g):
    """Grov maske (0..1) inn i et fint rutenett, med myk overgang."""
    z = (cg.n - (g.n - (np.arange(g.H) + 0.5) * g.s)) / cg.s - 0.5
    x = ((g.w + (np.arange(g.W) + 0.5) * g.s) - cg.w) / cg.s - 0.5
    z, x = np.clip(z, 0, cg.H - 1.001), np.clip(x, 0, cg.W - 1.001)
    z0, x0 = z.astype(int), x.astype(int)
    fz, fx = (z - z0).astype(np.float32)[:, None], (x - x0).astype(np.float32)[None]
    a = a.astype(np.float32)
    return (a[np.ix_(z0, x0)] * (1 - fz) + a[np.ix_(z0 + 1, x0)] * fz) * (1 - fx) + (
        a[np.ix_(z0, x0 + 1)] * (1 - fz) + a[np.ix_(z0 + 1, x0 + 1)] * fz
    ) * fx


def plan(cache, geo):
    """Oversikt på 50 m: hva er land, hvilke øyer er hvilke, og hva skal være med."""
    c = 50.0
    cg = M.Grid(X0 - 5000, Y1 + 5000, int((X1 - X0 + 10000) / c), int((Y1 - Y0 + 10000) / c), c)
    dem = M.overview(cg, cache)
    land = dem > 0.3
    lab, n = ndi.label(land, np.ones((3, 3)))
    T = M.to_local()
    isl = np.zeros(land.shape, bool)
    for o in OYER:
        x, z = (int(v) for v in cg.cell(*T.transform(*M.ISLES[o]["punkt"])))
        m = lab == lab[z, x]
        assert lab[z, x] and M.ISLES[o]["areal"][0] < m.sum() * c * c / 1e6 < M.ISLES[o]["areal"][1], o
        isl |= m
    wl, n = ndi.label(~land)
    size = np.bincount(wl.ravel())
    size[0] = 0
    sea = wl == size.argmax()
    inn = ndi.distance_transform_edt(~sea) * c
    taper = np.clip((BELTE + KANT - inn) / KANT, 0, 1)
    taper = taper * taper * (3 - 2 * taper)
    hull = ndi.binary_fill_holes(taper > 0.98) & land
    hl, _ = ndi.label(hull & (taper < 0.98))
    hs = np.bincount(hl.ravel()) * c * c < 1.5e8
    hs[0] = False
    taper[hs[hl]] = 1
    from rasterio.features import rasterize
    from shapely.ops import transform

    flate = lambda slag, nr: rasterize(
        [transform(T.transform, kartdata.omrade(geo, slag, nr))], cg.shape, transform=cg.tr, dtype="uint8"
    ).astype(bool)
    taper[flate("kommuner", HELE)] = 1
    taper *= np.clip(1 - ndi.distance_transform_edt(flate("fylker", FYLKE)) * c / 1200, 0, 1)
    taper[isl] = 1  # Loppa er med i sin helhet, og landet slutter ved fylkesgrensen
    fin = isl.copy()
    for la, lo in DETALJ:
        x, z = (int(v) for v in cg.cell(*T.transform(lo, la)))
        l = lab[z - 8 : z + 9, x - 8 : x + 9]
        fin |= lab == np.bincount(l[l > 0]).argmax()
    keep = land & (taper > 0.02)
    ut = ndi.distance_transform_edt(~keep) * c
    fjord = ndi.distance_transform_edt(ut < 9000) * c
    vekt = np.maximum(
        np.clip((4500 - ut) / 1000, 0, 1), np.clip((fjord - 7500) / 1500, 0, 1)
    )  # ekte dybder også midt i fjordene
    M.log(f"Land i verdenen: {keep.sum() * c * c / 1e6:.0f} km², derav de tre øyene {isl.sum() * c * c / 1e6:.0f} km²")
    return cg, dem, isl, keep, taper, vekt, fin


def inputs(g, cache, finn, P, detail, low):
    cg, _, isl, keep, taper, vekt, _f = P
    near = M.near_grid(keep, g, cg, 300)
    dem, chm, frac, flat, roofs = M.load_terrain(g, cache, None, detail, low=low, find=finn)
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
        sea = M.load_sea(g, cache)
    except Exception as ex:
        M.log(f"  uten dybder: {str(ex)[:100]}")
        sea = np.full(g.shape, np.nan, np.float32)
    rgb = M.load_rgb(g, cache, "s2cloudless_3857", None, near)
    return dict(
        dem=dem,
        chm=chm,
        frac=frac,
        flat=flat,
        sea=sea.astype(np.float16),
        rgb=M.compact_rgb(rgb),
        vekt=upsample(vekt, cg, g).astype(np.float32),
    ), roofs


def main(argv=None):
    ap = argparse.ArgumentParser(prog="minecraft-worlds bygg rognsund")
    ap.add_argument("--ut", default="ut")
    ap.add_argument("--cache", default="cache")
    ap.add_argument("--prosesser", type=int, default=2)
    ap.add_argument("--bare-terreng", action="store_true", help="stopp før dyr, båter og kart")
    ap.add_argument(
        "--bare-ruter",
        nargs="+",
        metavar="X_Z",
        help="prøvebygg med bare disse byggerutene, for eksempel 30_20 30_30. Resten blir åpent hav, og resultatet får navnet Rognsund_1-4_prove",
    )
    a = ap.parse_args(argv)
    a.hoydefaktor, a.naboland, a.utsnitt, a.kantdyp = 1.0, True, True, 160.0
    M.ISLES["rognsund"] = VERDEN
    M.use("rognsund")
    root = Path(a.cache)
    cache = root / "rognsund"
    cache.mkdir(parents=True, exist_ok=True)
    finn = Finn(root)
    W, H = round((X1 - X0) / S / 512) * 512, round((Y1 - Y0) / S / 512) * 512
    G = M.Grid(X0, Y1, W, H, S)
    M.log(f"Verden: {W} x {H} blokker, {W // 512} x {H // 512} regioner")
    geo = root / "geonorge"
    P = cg, dem50, isl, keep, taper, vekt, fin = plan(cache, geo)
    navn, tmp = ("Rognsund_1-4_prove", "_samlet_prove") if a.bare_ruter else ("Rognsund_1-4", "_samlet")
    ferdig = Path(a.ut) / navn
    world = Path(a.ut) / f"{navn}.bygges"
    tmp = Path(a.ut) / tmp
    versjon = M.kildehash(
        TERRENG,
        (
            X0,
            X1,
            Y0,
            Y1,
            [p.read_text(encoding="utf8") for p in sorted((Path(__file__).parents[2] / "rettelser").glob("*.geojson"))],
        ),
    )
    st = json.loads((tmp / "stat.json").read_text()) if (tmp / "stat.json").exists() else {}
    if st.get("versjon") != versjon:  # annen kode eller annet utsnitt: begynn på nytt
        shutil.rmtree(world, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
        st = {"versjon": versjon, "ruter": {}}
    (world / "region").mkdir(parents=True, exist_ok=True)
    tmp.mkdir(exist_ok=True)
    stat = st["ruter"]
    M.log(f"Versjon {versjon}, {len(stat)} ruter ferdige fra før")

    M.log("Stedsnavn")
    names = M.fetch_names(G, cache)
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
    M.log(f"  {len(names)} navn, bygder på fastlandet med full detalj: {bygd.sum() * cg.s**2 / 1e6:.0f} km²")

    M.log("Veier, bygninger, breer og kaier fra Kartverket")
    kart = kartdata.Kart(geo, KOMMUNER, M.LOCAL)

    def objekter(g, tak):
        """Alt av kartdata, hus, navn og egne rettelser i ett rutenett."""
        w, s, e, n = g.bounds
        o = M.Osm({"elements": []})
        o.pts = [q for q in names if w < q[0] < e and s < q[1] < n]
        tak, typ = kartdata.bygninger(tak, kart.felt(o, g))
        fjern = []
        for oy in (*OYER, "rognsund"):
            fjern += M.overrides(o, Path(__file__).parents[2] / "rettelser" / f"{oy}.geojson")
        egne = o.poly.get("building", [])
        ok = [
            i
            for i, p in enumerate(tak)
            if not any(q.intersects(p) for q in fjern) and not any(q.intersects(p) for q in egne)
        ]
        o.poly["building"], o.hustype = egne + [tak[i] for i in ok], [0] * len(egne) + [typ[i] for i in ok]
        o.poly.setdefault("bre", [])
        return o

    ref = cache / f"felles_{versjon}.pkl"
    if not ref.exists():  # felles terskler og bekker fra hele området på 16 m
        import pickle

        M.log("Felles terskler på 16 m")
        g = M.Grid(X0, Y1, W // 4, H // 4, 16.0)
        D, _r = inputs(g, cache, finn, P, lambda b: False, M.near_grid(keep, g, cg, 400))
        M.SAMLE = {}
        b = argparse.Namespace(**{**vars(a)})
        M.build(g, M.Osm({"elements": []}), D, None, None, cg, b, np.random.default_rng(1))
        ref.write_bytes(pickle.dumps(M.SAMLE))
        M.SAMLE = None
        del D
    import pickle

    M.REF.update(pickle.loads(ref.read_bytes()))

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
        g = M.Grid(X0 + (i * 512 - PAD) * S, Y1 - (j * 512 - PAD) * S, w + 2 * PAD, h + 2 * PAD, S)
        mk = upsample(keep, cg, g) > 0.01
        va = upsample(vekt, cg, g)
        core = np.s_[PAD : PAD + h, PAD : PAD + w]
        utelatt = a.bare_ruter and key not in a.bare_ruter
        if utelatt or not mk.any():
            for k, v in (("ground", M.SEA - 40), ("water", M.SEA), ("surf", M.B["gravel"])):
                ov[k][j * 256 : j * 256 + h // 2, i * 256 : i * 256 + w // 2] = v
            if not utelatt:
                stat[key] = dict(antall=[0, 0, 0], filer=[])
            continue
        M.log(f"=== Rute {key} ({blocks.index((i, j)) + 1}/{len(blocks)})")
        D, roofs = inputs(g, cache, finn, P, M.near_grid(detalj, g, cg, 150), M.near_grid(keep, g, cg, 300))
        o = objekter(g, roofs)
        L, objs, signs, land, hh = M.build(g, o, D, None, None, cg, a, np.random.default_rng(1000 + i * 100 + j))
        del land, hh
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
        rk = (objs[:, 2] >> 9) * ny + (objs[:, 0] >> 9)
        od = np.argsort(rk, kind="stable")
        so, rk = objs[od], rk[od]
        for f in tmp.glob("obj_*.npy"):
            f.unlink()
        for r in np.unique(rk):
            z, x = divmod(int(r), ny)
            np.save(tmp / f"obj_{x}_{z}.npy", so[np.searchsorted(rk, r) : np.searchsorted(rk, r, "right")])
        vc = va[core]
        jobs = [
            (str(tmp), str(world / "region"), x, z, -64, 320, i, j)
            for z in range(xx)
            for x in range(ny)
            if vc[z * 512 : z * 512 + 512 : 8, x * 512 : x * 512 + 512 : 8].max() > 0.02
        ]  # åpent hav lages av spillet
        lo, hi = int(L["ground"].min()), int(max(L["ground"].max(), objs[:, 1].max() if len(objs) else 0))
        assert lo > -64 and hi < 320, (lo, hi)
        m = objs[:, 3] == M.B["birch_log"]
        ntre = len(np.unique(objs[m, 0].astype(np.int64) << 20 | objs[m, 2]))
        hx = [
            g.cell(p.centroid.x, p.centroid.y) for p in o.poly["building"]
        ]  # én stamme per tre, og hus uten overlappen
        nhus = int(sum(PAD <= x < PAD + w and PAD <= z < PAD + h for x, z in hx))
        del L, objs, so, D
        with ProcessPoolExecutor(a.prosesser) as ex:
            list(ex.map(M.write_region, jobs))
        stat[key] = dict(
            antall=[ntre, nhus, len(json.load(open(tmp / "signs.json", encoding="utf8")))],
            filer=[
                (i + q[2], j + q[3], (world / "region" / f"r.{i + q[2]}.{j + q[3]}.mca").stat().st_size) for q in jobs
            ],
        )
        (tmp / "stat.json").write_text(json.dumps(st))
        M.log(f"    {len(jobs)} regioner skrevet, y {lo}..{hi}")
        for v in ov.values():
            v.flush()
    (tmp / "stat.json").write_text(json.dumps(st))
    tall = [int(v) for v in np.sum([v["antall"] for v in stat.values()], axis=0)]
    M.log(f"Terrenget er ferdig: {tall[0]} trær, {tall[1]} hus, {tall[2]} skilt")
    if a.bare_terreng:
        return
    ov["vekt"] = upsample(vekt, cg, M.Grid(X0, Y1, W // 2, H // 2, 2 * S)) > 0.02
    sp = plasser_liv.fullfor(M, G, ov, names, world, tmp, tall, kart.ruter)
    plasser_liv.oversikt(M, G, cg, dem50, ov, names, world, a.ut, tmp, Path(a.ut) / "kart" if a.bare_ruter else None)
    gammel = Path(a.ut) / f"{navn}.forrige"
    shutil.rmtree(gammel, ignore_errors=True)
    if ferdig.exists():
        ferdig.rename(gammel)
    world.rename(ferdig)
    shutil.rmtree(gammel, ignore_errors=True)
    stat.clear()
    (tmp / "stat.json").unlink()
    M.log(f"Ferdig: {ferdig}. Du starter ved {sp}")


if __name__ == "__main__":
    main()
