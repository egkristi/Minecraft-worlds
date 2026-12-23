"""Norske øyer i Minecraft (Java Edition), bygget av åpne kartdata.

    uv run minecraft-worlds bygg stjernoya                 hele Stjernøya, 1:4 (vanlig byggehøyde)
    uv run minecraft-worlds bygg seiland --saves auto      hele Seiland, rett inn i Minecraft
    uv run minecraft-worlds bygg stjernoya --skala 1 --utsnitt 70.3415,22.8356,1000    1:1 rundt et punkt
    uv run minecraft-worlds bygg seiland --ortofoto bilde.tif    eget georeferert flyfoto oppå satellittbildet

Kilder: Kartverket (Nasjonal høydemodell DTM/DOM, stedsnavn, CC BY 4.0), Sentinel-2 cloudless by EOX
(Copernicus), EMODnet Bathymetry (CC BY 4.0) og, når tjenesten svarer, OpenStreetMap (ODbL).
"""

import argparse, glob, gzip, io, json, math, os, shutil, struct, sys, tempfile, time, urllib.parse, urllib.request, zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

UA = "minecraft-worlds/1.0 (github.com/egkristi/Minecraft-worlds)"
WCS_DTM = "https://wcs.geonorge.no/skwms1/wcs.hoyde-dtm-nhm-25833"
WCS_DTM_COV = "nhm_dtm_topo_25833"
WCS_DOM = "https://wcs.geonorge.no/skwms1/wcs.hoyde-dom-nhm-25833"
WCS_DOM_COV = "nhm_dom_topo_25833"
WCS_SEA = "https://ows.emodnet-bathymetry.eu/wcs"
EOX = "https://tiles.maps.eox.at/wmts/1.0.0/{layer}/default/g/{z}/{y}/{x}.jpg"
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
NAVN = "https://ws.geonorge.no/stedsnavn/v1/punkt"
DATAVERSION, MCNAME = 3955, "1.21.1"  # nyere versjoner oppgraderer verdenen selv
NOWATER = -32768

# Bergartssoner er TILNÆRMEDE, lagt etter faglitteraturen og ikke NGUs kartgrenser: (lat, lon, radius i m, palett) er en sirkel,
# ([(lat, lon), ...], halv bredde i m, palett) et bånd. "funn" er mineralfunn ved nærmeste strand: (navn, lat, lon, blokk).
ISLES = {
    "stjernoya": dict(
        navn="Stjernøya",
        mappe="Stjernoya",
        kommuner=("5601",),
        boks=(21.9, 70.08, 23.35, 70.52),
        punkt=(22.66, 70.30),
        areal=(190, 280),
        hav=62,
        spawn=("Pollen", 70.3414893, 22.8356359),
        berg="gabbro",
        soner=[
            (70.268, 22.612, 2050, "pyroksenitt"),
            (70.2700, 22.6000, 1000, "nefelinsyenitt"),
            (70.2790, 22.6300, 600, "karbonatitt"),
        ],
    ),
    "seiland": dict(
        navn="Seiland",
        mappe="Seiland",
        kommuner=("5601", "5603"),
        boks=(22.5, 70.15, 24.0, 70.72),
        punkt=(23.15, 70.40),
        areal=(500, 640),
        hav=44,
        spawn=("Hakkstabben", 70.27852, 23.1225),
        berg="gabbro",
        soner=[(70.474, 22.985, 1900, "peridotitt")],
    ),
    "soroya": dict(
        navn="Sørøya",
        mappe="Soroya",
        kommuner=("5616", "5603"),
        boks=(21.5, 70.30, 24.0, 70.98),
        punkt=(22.75, 70.60),
        areal=(740, 880),
        hav=62,
        spawn=("Hasvik", 70.4864, 22.1611),
        berg="kvartsitt",
        soner=[
            ([(70.4830, 22.1700), (70.5120, 22.1750)], 1500, "gabbro"),  # Hasvikgabbroen
            ([(70.5300, 22.2950), (70.5888, 22.2950), (70.6357, 22.5500)], 1300, "gabbro"),  # Breivikbotngabbroen
            ([(70.5760, 22.9000), (70.5812, 22.9612)], 2300, "gabbro"),  # Husfjordgabbroen
            (
                [(70.5421, 22.2150), (70.5687, 22.2396), (70.6000, 22.2500)],
                125,
                "haraldseng",
            ),  # Haraldsengkarbonatitten
            (70.6352, 22.5065, 450, "nefelinsyenitt"),  # Brennhaugen
            ([(70.6050, 22.1300), (70.6200, 22.1500), (70.6359, 22.1655)], 350, "marmor"),
        ],  # Falkenesmarmoren
        funn=[("Ametysthula", 70.5128, 22.1250, "amethyst_block")],
    ),
}
SEARCH = ISLAND = LOCAL = SPAWN = ISLE = None
SEA = 62  # øverste vannblokk i havet, settes per øy


def use(key):
    """Velger øy. Kartprojeksjonen sentreres på øya, så nord er rett opp og 1 m er 1 m."""
    global SEARCH, ISLAND, LOCAL, SPAWN, ISLE, SEA
    ISLE = ISLES[key]
    SEARCH, ISLAND, SPAWN, SEA = ISLE["boks"], ISLE["punkt"], ISLE["spawn"], ISLE["hav"]
    LOCAL = f"+proj=tmerc +lat_0={ISLAND[1]} +lon_0={ISLAND[0]} +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs"


use("stjernoya")
FLAT = 0.03  # vannflater er flate innenfor dette i laserdata

# ---------------------------------------------------------------- blokker
BLOCKS, COLORS, BID = [], [], {}


def blk(key, name, color, **props):
    BID[key] = np.uint8(len(BLOCKS))
    BLOCKS.append(("minecraft:" + name, props))
    COLORS.append(color)


for k, c in dict(
    air=(0, 0, 0),
    stone=(126, 126, 126),
    deepslate=(80, 80, 83),
    bedrock=(60, 60, 60),
    dirt=(134, 96, 67),
    coarse_dirt=(119, 86, 60),
    moss_block=(89, 110, 45),
    gravel=(131, 127, 127),
    sand=(219, 207, 163),
    andesite=(136, 136, 137),
    tuff=(108, 109, 103),
    cobblestone=(128, 127, 128),
    cobbled_deepslate=(77, 77, 81),
    diorite=(189, 188, 189),
    snow_block=(249, 254, 254),
    mud=(60, 57, 61),
    oak_planks=(162, 131, 79),
    polished_andesite=(132, 135, 134),
    blackstone=(42, 36, 41),
    basalt=(80, 81, 86),
    granite=(149, 103, 86),
    dripstone_block=(134, 107, 92),
    brown_terracotta=(77, 51, 36),
    calcite=(223, 224, 220),
    packed_ice=(141, 180, 250),
    blue_ice=(116, 167, 253),
    amethyst_block=(133, 97, 191),
    iron_ore=(136, 129, 122),
    gray_concrete=(55, 58, 62),
    black_concrete=(8, 10, 15),
    red_concrete=(142, 33, 33),
    sea_lantern=(172, 199, 190),
    oak_fence=(162, 131, 79),
    spruce_planks=(114, 84, 48),
    glass=(190, 215, 225),
    white_concrete=(207, 213, 214),
    red_terracotta=(143, 61, 47),
    yellow_terracotta=(186, 133, 35),
    light_gray_concrete=(125, 125, 115),
    deepslate_tiles=(54, 54, 55),
    short_grass=(110, 140, 80),
    fern=(100, 130, 75),
    seagrass=(50, 110, 40),
).items():
    blk(k, k, c)
blk("grass_block", "grass_block", (124, 152, 92), snowy="false")
blk("podzol", "podzol", (92, 63, 24), snowy="false")
blk("water", "water", (48, 84, 150), level="0")
blk("water_fall", "water", (90, 125, 185), level="8")
blk("birch_log", "birch_log", (216, 215, 210), axis="y")
blk("birch_leaves", "birch_leaves", (104, 134, 70), distance="7", persistent="true", waterlogged="false")
blk("kelp_plant", "kelp_plant", (87, 130, 43))
blk("kelp", "kelp", (87, 130, 43), age="25")
blk("sign", "oak_sign", (162, 131, 79), rotation="8", waterlogged="false")
B = BID
ROCKS = {  # mørk -> lys, andelene summerer til 1
    "gabbro": [
        ("cobbled_deepslate", 0.07),
        ("tuff", 0.17),
        ("andesite", 0.22),
        ("stone", 0.32),
        ("cobblestone", 0.09),
        ("polished_andesite", 0.08),
        ("diorite", 0.05),
    ],
    "pyroksenitt": [
        ("blackstone", 0.12),
        ("cobbled_deepslate", 0.30),
        ("basalt", 0.15),
        ("tuff", 0.28),
        ("andesite", 0.15),
    ],
    "nefelinsyenitt": [
        ("andesite", 0.28),
        ("polished_andesite", 0.20),
        ("stone", 0.22),
        ("diorite", 0.28),
        ("calcite", 0.02),
    ],
    "kvartsitt": [
        ("cobbled_deepslate", 0.05),
        ("tuff", 0.12),
        ("andesite", 0.24),
        ("stone", 0.30),
        ("cobblestone", 0.08),
        ("granite", 0.03),
        ("polished_andesite", 0.08),
        ("diorite", 0.10),
    ],
    "marmor": [("dripstone_block", 0.10), ("stone", 0.22), ("diorite", 0.38), ("calcite", 0.30)],
    "haraldseng": [
        ("blackstone", 0.14),
        ("cobbled_deepslate", 0.20),
        ("andesite", 0.24),
        ("diorite", 0.24),
        ("calcite", 0.18),
    ],
    "karbonatitt": [("dripstone_block", 0.35), ("stone", 0.20), ("diorite", 0.30), ("calcite", 0.15)],
    "peridotitt": [
        ("cobbled_deepslate", 0.12),
        ("brown_terracotta", 0.20),
        ("dripstone_block", 0.38),
        ("granite", 0.30),
    ],
}
CMAP = np.array(COLORS, np.float32)
BIOMES = [
    "minecraft:cold_ocean",
    "minecraft:deep_cold_ocean",
    "minecraft:taiga",
    "minecraft:windswept_hills",
    "minecraft:snowy_slopes",
    "minecraft:stony_shore",
]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- nedlasting
def http(url, data=None, timeout=300, tries=4):
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            err = e
            if getattr(e, "code", 0) in (400, 401, 403, 404):
                break
            time.sleep(2 + 4 * i)
    raise RuntimeError(f"Fikk ikke hentet {url[:140]}: {err}")


def cached(path, fn, check=None):
    path = Path(path)
    if path.exists() and path.stat().st_size:
        return path
    d = fn()
    if check:
        check(d)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".del")
    tmp.write_bytes(d)
    tmp.replace(path)
    return path


def is_tiff(d):
    if d[:2] not in (b"II", b"MM"):
        raise RuntimeError("Tjenesten svarte ikke med GeoTIFF: " + d[:300].decode("utf8", "replace"))


def is_dem(d):
    """Tjenesten kan svare med et rutemønster av én og samme høyde. Slike ruter skal ikke lagres."""
    from rasterio.io import MemoryFile

    is_tiff(d)
    with MemoryFile(d) as m, m.open() as r:
        a = r.read(1)[::3, ::3]
    v = a[(a > 0.05) & (a < 3000)]
    if v.size > 2000 and len(np.unique(v)) < min(400, v.size * 0.02):
        raise RuntimeError("Høydetjenesten svarte med en ødelagt rute. Prøv igjen.")


def is_osm(d):
    j = json.loads(d)
    if "timed out" in j.get("remark", "") or not j.get("elements"):
        raise RuntimeError("Overpass ga ufullstendig svar: " + j.get("remark", "tomt"))


def fetch_osm(cache):
    w, s, e, n = SEARCH
    q = f"""[out:json][timeout:240][bbox:{s},{w},{n},{e}];
(way["natural"~"^(water|wood|wetland|scrub|bare_rock|scree|glacier)$"];
relation["natural"~"^(water|wood|wetland|scrub|bare_rock|scree|glacier)$"];
way["landuse"="forest"];relation["landuse"="forest"];
way["waterway"~"^(river|stream)$"];way["building"];way["highway"];way["man_made"~"^(pier|breakwater|quay)$"];
node["place"];node["natural"="peak"];);out geom;"""

    def go():
        err = None
        for u in OVERPASS:
            try:
                d = http(u, urllib.parse.urlencode({"data": q}).encode(), 300, 2)
                is_osm(d)
                return d
            except Exception as ex:
                err = ex
        raise RuntimeError(f"Overpass svarte ikke: {err}")

    return json.loads(cached(cache / "osm.json", go, is_osm).read_bytes())


# ---------------------------------------------------------------- rutenett og OSM
class Grid:
    """x øst, z sør. (w, n) er nordvestre hjørne i lokale meter, s er meter per blokk."""

    def __init__(self, w, n, W, H, s):
        from rasterio.transform import from_origin

        self.w, self.n, self.W, self.H, self.s = w, n, W, H, s
        self.shape = (H, W)
        self.tr = from_origin(w, n, s, s)
        self.bounds = (w, n - H * s, w + W * s, n)

    def cell(self, x, y):
        return (np.asarray(x) - self.w) / self.s, (self.n - np.asarray(y)) / self.s


def to_local():
    from pyproj import Transformer

    return Transformer.from_crs("EPSG:4326", LOCAL, always_xy=True)


class Osm:
    def __init__(self, js):
        from shapely.geometry import LineString, Polygon
        from shapely.ops import polygonize, unary_union

        T = to_local()
        self.poly, self.line, self.pts = {}, [], []

        def xy(g):
            g = [p for p in g if p]
            return np.column_stack(T.transform([p["lon"] for p in g], [p["lat"] for p in g]))

        def kind(t):
            if "building" in t:
                return "building"
            if t.get("landuse") == "forest":
                return "wood"
            return t.get("natural")

        for el in js["elements"]:
            t = el.get("tags", {})
            if el["type"] == "node":
                x, y = T.transform(el["lon"], el["lat"])
                self.pts.append((x, y, t))
                continue
            if el["type"] == "way":
                if len(el.get("geometry") or []) < 2:
                    continue
                c = xy(el["geometry"])
                if "waterway" in t or "highway" in t or "man_made" in t:
                    self.line.append((LineString(c), t))
                    continue
                k = kind(t)
                if k and len(c) >= 4:
                    p = Polygon(c)
                    self.poly.setdefault(k, []).append(p if p.is_valid else p.buffer(0))
            elif el["type"] == "relation":
                k = kind(t)
                parts = {"outer": [], "inner": []}
                for m in el.get("members", []):
                    if m["type"] == "way" and len(m.get("geometry") or []) > 1:
                        parts["inner" if m.get("role") == "inner" else "outer"].append(LineString(xy(m["geometry"])))
                if not k or not parts["outer"]:
                    continue
                p = unary_union(list(polygonize(unary_union(parts["outer"]))))
                if parts["inner"]:
                    p = p.difference(unary_union(list(polygonize(unary_union(parts["inner"])))))
                if not p.is_empty:
                    self.poly.setdefault(k, []).append(p)

    def mask(self, kinds, g, touched=False):
        from rasterio.features import rasterize

        sh = [p for k in kinds for p in self.poly.get(k, []) if not p.is_empty]
        return (
            rasterize(sh, g.shape, transform=g.tr, all_touched=touched, dtype="uint8").astype(bool)
            if sh
            else np.zeros(g.shape, bool)
        )


def main_island(land, g):
    x, y = to_local().transform(*ISLAND)
    cx, cz = (int(v) for v in g.cell(x, y))
    lab, n = ndi.label(land, np.ones((3, 3)))
    if not n:
        raise RuntimeError("Fant ikke noe land i høydemodellen.")
    l = lab[cz, cx] if 0 <= cz < g.H and 0 <= cx < g.W else 0
    return lab == (l or np.argmax(np.bincount(lab.ravel())[1:]) + 1)


def overrides(osm, path):
    """Egne rettelser fra GeoJSON (lengde/breddegrad). egenskapen "type" styrer: hus, fjern_hus, vann, skog, myr, berg, veg, sti, bekk, kai, skilt."""
    from shapely.geometry import shape
    from shapely.ops import transform

    if not Path(path).exists():
        return []
    T = to_local()
    fjern = []
    n = 0
    flate = dict(hus="building", vann="water", skog="wood", myr="wetland", berg="bare_rock")
    linje = dict(
        veg={"highway": "tertiary"}, sti={"highway": "path"}, bekk={"waterway": "stream"}, kai={"man_made": "pier"}
    )
    for f in json.loads(Path(path).read_text(encoding="utf8"))["features"]:
        t = f["properties"].get("type")
        p = transform(T.transform, shape(f["geometry"]))
        n += 1
        if t in flate:
            osm.poly.setdefault(flate[t], []).append(p)
        elif t in linje:
            osm.line.append((p, linje[t]))
        elif t == "fjern_hus":
            fjern.append(p)
        elif t == "skilt":
            osm.pts.append((p.x, p.y, {"name": f["properties"]["navn"], "sami": f["properties"].get("samisk", "")}))
        else:
            raise ValueError(f"Ukjent type i {path}: {t}")
    log(f"{n} egne rettelser fra {path}")
    return fjern


# ---------------------------------------------------------------- raster inn i rutenettet
def warp_into(dst, src, src_tr, src_crs, g, how, nodata=np.nan):
    """Projiserer ett kildebilde inn i dst, bare i vinduet det dekker."""
    from rasterio.enums import Resampling
    from rasterio.transform import array_bounds, from_origin
    from rasterio.warp import reproject, transform_bounds

    b = transform_bounds(src_crs, LOCAL, *array_bounds(src.shape[-2], src.shape[-1], src_tr))
    c0, r0 = max(0, int((b[0] - g.w) / g.s) - 1), max(0, int((g.n - b[3]) / g.s) - 1)
    c1, r1 = min(g.W, int((b[2] - g.w) / g.s) + 2), min(g.H, int((g.n - b[1]) / g.s) + 2)
    if c1 <= c0 or r1 <= r0:
        return
    tmp = np.full((r1 - r0, c1 - c0), np.nan, np.float32)
    reproject(
        src.astype(np.float32),
        tmp,
        src_transform=src_tr,
        src_crs=src_crs,
        src_nodata=nodata,
        dst_nodata=np.nan,
        dst_transform=from_origin(g.w + c0 * g.s, g.n - r0 * g.s, g.s, g.s),
        dst_crs=LOCAL,
        resampling=getattr(Resampling, how),
    )
    v = dst[r0:r1, c0:c1]
    ok = np.isfinite(tmp)
    v[ok] = tmp[ok]


def clean_dem(a, nd):
    a = a.astype(np.float32)
    if nd is not None:
        a[a == np.float32(nd)] = np.nan
    a[(a < -60) | (a > 2600)] = np.nan
    return a


def near_grid(mask, g, cg, pad):
    """Er det land fra oversiktsmasken i nærheten av en boks (lokale meter)?"""
    fat = ndi.binary_dilation(mask, iterations=max(1, int(pad / cg.s)))

    def f(b):
        x0, z0 = cg.cell(b[0], b[3])
        x1, z1 = cg.cell(b[2], b[1])
        return fat[max(0, int(z0)) : max(0, int(z1) + 1), max(0, int(x0)) : max(0, int(x1) + 1)].any()

    return f


def wcs_tile(cache, kind, q, res):
    url, cov = (WCS_DTM, WCS_DTM_COV) if kind == "dtm" else (WCS_DOM, WCS_DOM_COV)
    n = round((q[2] - q[0]) / res)
    u = (
        url
        + "?"
        + urllib.parse.urlencode(
            dict(
                service="WCS",
                version="1.0.0",
                request="GetCoverage",
                coverage=cov,
                crs="EPSG:25833",
                bbox=",".join(f"{v:.0f}" for v in q),
                width=n,
                height=n,
                format="GeoTIFF",
            )
        )
    )
    return cached(cache / f"{kind}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif", lambda: http(u), is_dem)


def tiles(g, res, near, ov=8):
    from rasterio.warp import transform_bounds

    span = 2000 * res
    b = transform_bounds(LOCAL, "EPSG:25833", *g.bounds, densify_pts=50)
    q = [
        (i * span - ov * res, j * span - ov * res, (i + 1) * span + ov * res, (j + 1) * span + ov * res)
        for i in range(math.floor(b[0] / span), math.ceil(b[2] / span))
        for j in range(math.floor(b[1] / span), math.ceil(b[3] / span))
    ]
    return [t for t in q if near is None or near(transform_bounds("EPSG:25833", LOCAL, *t))]


def overview(g, cache):
    import rasterio

    dem = np.full(g.shape, np.nan, np.float32)
    for q in tiles(g, 25.0, None):
        with rasterio.open(wcs_tile(cache, "dtm", q, 25.0)) as d:
            warp_into(dem, clean_dem(d.read(1), d.nodata), d.transform, d.crs, g, "average")
    return np.nan_to_num(dem)


def plane_rms(z):
    """Avvik fra et plan i 3x3: takflater er glatte, trekroner er det ikke."""
    k = np.outer(np.ones(3), np.arange(-1, 2)) / 6
    m = ndi.uniform_filter(z, 3)
    v = ndi.uniform_filter((z - m) ** 2, 3) - (ndi.convolve(z, k) ** 2 + ndi.convolve(z, k.T) ** 2) * (2 / 3)
    return np.sqrt(np.maximum(v, 0))


def find_roofs(a, chm, tr):
    from pyproj import Transformer
    from shapely.geometry import MultiPoint

    z = (a + chm).astype(np.float64)
    z -= z.mean()
    lab, n = ndi.label((plane_rms(z) < 0.12) & (ndi.minimum_filter(chm, 3) > 1.6), np.ones((3, 3)))
    out = []
    if not n:
        return out
    gy, gx = np.gradient(a)
    st = np.hypot(gx, gy)
    T = Transformer.from_crs("EPSG:25833", LOCAL, always_xy=True)
    high = chm > 1.2
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        m = lab[sl] == i
        px = m.sum()
        if (
            px < 9
            or px > 2500
            or sl[0].start < 8
            or sl[1].start < 8
            or sl[0].stop > a.shape[0] - 8
            or sl[1].stop > a.shape[1] - 8
        ):
            continue
        r0, r1, c0, c1 = sl[0].start - 6, sl[0].stop + 6, sl[1].start - 6, sl[1].stop + 6
        r0, c0 = max(r0, 0), max(c0, 0)
        me = ndi.binary_dilation(lab[r0:r1, c0:c1] == i, iterations=2)
        ring = ndi.binary_dilation(me, iterations=3) & ~me
        if (
            high[r0:r1, c0:c1][ring].mean() > 0.22
            or np.median(st[r0:r1, c0:c1][ring]) > 0.42
            or np.median(chm[sl][m]) > 14
        ):
            continue
        rr, cc = np.nonzero(m)
        x, y = T.transform(*(tr * (cc + sl[1].start + 0.5, rr + sl[0].start + 0.5)))
        rect = MultiPoint(list(zip(x, y))).minimum_rotated_rectangle.buffer(1.4, join_style=2)
        if rect.area and px / rect.area > 0.28:
            out.append(rect)
    return out


def load_terrain(g, cache, files, near, use_dom=True, low=None, low_res=4.0, find=None):
    """Terreng, trehøyde, landandel og vannflate i rutenettet, og takflater som polygoner. Alt fra 1 m laserdata."""
    import rasterio

    dem, chm, frac, flat = (np.full(g.shape, np.nan, np.float32) for _ in range(4))
    roofs = []
    if files:
        for f in files:
            with rasterio.open(f) as d:
                a = clean_dem(d.read(1), d.nodata)
                warp_into(dem, a, d.transform, d.crs, g, "average" if g.s > d.res[0] * 1.2 else "bilinear")
        return dem, None, (dem > 0.15).astype(np.float32), None, []
    find = find or (lambda kind, q, res: wcs_tile(cache, kind, q, res))
    if low is not None:  # omgivelser med færre målepunkter, øyene legges oppå
        lj = tiles(g, low_res, low)
        log(f"Omgivelser: {len(lj)} ruter à {low_res:g} m")
        with ThreadPoolExecutor(3) as ex:
            for pa, pb in ex.map(lambda q: (find("dtm", q, low_res), find("dom", q, low_res)), lj):
                with rasterio.open(pa) as d:
                    a, tr, crs = clean_dem(d.read(1), d.nodata), d.transform, d.crs
                with rasterio.open(pb) as d:
                    b = clean_dem(d.read(1), d.nodata)
                a0 = np.nan_to_num(a)
                how = "average" if g.s > low_res * 1.2 else "bilinear"
                warp_into(dem, a, tr, crs, g, how)
                warp_into(frac, (a0 > 0.05).astype(np.float32), tr, crs, g, how)
                fl = (ndi.maximum_filter(a0, 3) - ndi.minimum_filter(a0, 3) < 0.06) & (a0 > 0.5)
                warp_into(flat, ndi.binary_dilation(fl, np.ones((3, 3))).astype(np.float32), tr, crs, g, how)
                warp_into(
                    chm,
                    np.where(a0 > 0.05, np.clip(np.nan_to_num(b - a), 0, 40), 0).astype(np.float32),
                    tr,
                    crs,
                    g,
                    "nearest",
                )
    jobs = tiles(g, 1.0, near)
    log(f"Høydedata: {len(jobs)} ruter à 2 x 2 km, 1 m, terreng{' og overflate' if use_dom else ''}")

    def get(q):
        return [find(k, q, 1.0) for k in (("dtm", "dom") if use_dom else ("dtm",))]

    with ThreadPoolExecutor(3) as ex:
        for k, ps in enumerate(ex.map(get, jobs), 1):
            with rasterio.open(ps[0]) as d:
                a, tr, crs = clean_dem(d.read(1), d.nodata), d.transform, d.crs
            a0 = np.nan_to_num(a)
            how = "average" if g.s > 1 else "bilinear"
            warp_into(dem, a, tr, crs, g, how)
            warp_into(frac, (a0 > 0.05).astype(np.float32), tr, crs, g, how)
            fl = (ndi.maximum_filter(a0, 5) - ndi.minimum_filter(a0, 5) < FLAT) & (a0 > 0.5)
            warp_into(flat, ndi.binary_dilation(fl, np.ones((5, 5))).astype(np.float32), tr, crs, g, how)
            if use_dom:
                with rasterio.open(ps[1]) as d:
                    c = np.where(
                        a0 > 0.05, np.clip(np.nan_to_num(clean_dem(d.read(1), d.nodata) - a), 0, 40), 0
                    ).astype(np.float32)
                roofs += find_roofs(a0, c, tr)
                warp_into(chm, c, tr, crs, g, "max" if g.s > 1 else "bilinear")
            if k % 10 == 0 or k == len(jobs):
                log(f"  {k}/{len(jobs)}")
    keep = []  # rutene overlapper litt
    for p in roofs:
        if not any(p.centroid.distance(q.centroid) < 4 for q in keep):
            keep.append(p)
    frac = np.nan_to_num(frac, copy=False) >= 0.5
    flat = np.nan_to_num(flat, copy=False) > 0.5
    return dem, (np.nan_to_num(chm, copy=False).astype(np.float16) if use_dom else None), frac, flat, keep


def compact_rgb(rgb):
    out = np.empty(rgb.shape, np.uint8)
    for i in range(3):
        v = rgb[i, ::7, ::7]
        fill = float(np.nanmedian(v)) if np.isfinite(v).any() else 90.0
        out[i] = np.nan_to_num(rgb[i], copy=False, nan=fill)
    return out


def streams(h, land, lake, g):
    """Bekker der terrenget samler vann: oversvømming fra havet innover gir hver celle ett avløp."""
    import heapq

    f = max(1, round((16 if g.s < 16 else 32) / g.s))
    H, W = g.H // f, g.W // f

    def blocks(a):
        return a[: H * f, : W * f].reshape(H, f, W, f).transpose(0, 2, 1, 3).reshape(H, W, f * f)

    hb = blocks(np.where(land, h, 0))
    arg = hb.argmin(2)
    z = hb.min(2)
    z[~blocks(land).all(2)] = 0
    del hb
    dry = (z > 0).ravel().tolist()
    z = z.ravel().tolist()
    n = W * H
    down = [-1] * n
    seen = bytearray(n)
    order = []
    hp = []
    for i in range(n):
        if not dry[i] or i % W in (0, W - 1) or i < W or i >= n - W:
            seen[i] = 1
            hp.append((z[i], i))
    heapq.heapify(hp)
    nb = (-W - 1, -W, -W + 1, -1, 1, W - 1, W, W + 1)
    while hp:
        v, i = heapq.heappop(hp)
        order.append(i)
        if i % W in (0, W - 1) and dry[i]:
            pass
        for d in nb:
            j = i + d
            if 0 <= j < n and not seen[j] and abs(j % W - i % W) <= 1:
                seen[j] = 1
                down[j] = i
                heapq.heappush(hp, (max(v, z[j]), j))
    acc = [(f * g.s) ** 2 / 1e6] * n
    for i in reversed(order):
        if down[i] >= 0:
            acc[down[i]] += acc[i]
    a = arg.ravel()
    out = []

    def pt(i):
        return g.w + ((i % W) * f + a[i] % f + 0.5) * g.s, g.n - ((i // W) * f + a[i] // f + 0.5) * g.s

    for i in range(n):
        if dry[i] and acc[i] > 0.22 and down[i] >= 0:
            out.append((pt(i), pt(down[i]), acc[i]))
    return out


def load_sea(g, cache):
    import rasterio
    from rasterio.warp import transform_bounds

    b = transform_bounds(LOCAL, "EPSG:4326", *g.bounds, densify_pts=50)
    q = (b[0] - 0.02, b[1] - 0.02, b[2] + 0.02, b[3] + 0.02)
    u = (
        WCS_SEA
        + "?"
        + urllib.parse.urlencode(
            [
                ("service", "WCS"),
                ("version", "2.0.1"),
                ("request", "GetCoverage"),
                ("coverageId", "emodnet__mean"),
                ("format", "image/tiff"),
                ("subset", f"Lat({q[1]:.4f},{q[3]:.4f})"),
                ("subset", f"Long({q[0]:.4f},{q[2]:.4f})"),
            ]
        )
    )
    out = np.full(g.shape, np.nan, np.float32)
    name = "sjo_" + "_".join(f"{v:.3f}" for v in q) + ".tif"
    with rasterio.open(cached(cache / name, lambda: http(u), is_tiff)) as d:
        a = d.read(1).astype(np.float32)
        a[(a < -6000) | (a > 3000) | (a == (d.nodata if d.nodata is not None else 1e9))] = np.nan
        a[a >= 0] = np.nan  # bare ekte sjøbunn; land fylles fra kysten
        if np.isfinite(a).any():
            i = ndi.distance_transform_edt(~np.isfinite(a), return_distances=False, return_indices=True)
            a = a[tuple(i)]
            a = ndi.gaussian_filter(a, 1.2)
            warp_into(out, a, d.transform, d.crs or "EPSG:4326", g, "bilinear")
    return -out


def load_rgb(g, cache, layer, ortho, near):
    import rasterio
    from PIL import Image
    from rasterio.transform import from_origin
    from rasterio.warp import transform_bounds

    R = 20037508.342789244
    z = 13
    ts = 2 * R / 2**z
    b = transform_bounds(LOCAL, "EPSG:3857", *g.bounds, densify_pts=50)
    x0, x1 = int((b[0] + R) // ts), int((b[2] + R) // ts)
    y0, y1 = int((R - b[3]) // ts), int((R - b[1]) // ts)
    mos = np.zeros((3, (y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32) * np.nan
    jobs = [
        (x, y)
        for x in range(x0, x1 + 1)
        for y in range(y0, y1 + 1)
        if near(transform_bounds("EPSG:3857", LOCAL, x * ts - R, R - (y + 1) * ts, (x + 1) * ts - R, R - y * ts))
    ]
    log(f"Satellittbilde ({layer}): {len(jobs)} fliser")

    def one(j):
        x, y = j
        p = cached(
            cache / f"{layer}_{z}_{x}_{y}.jpg",
            lambda: http(EOX.format(layer=layer, z=z, x=x, y=y)),
            lambda d: Image.open(io.BytesIO(d)).load(),
        )
        return j, np.asarray(Image.open(p).convert("RGB"))

    with ThreadPoolExecutor(4) as ex:
        for (x, y), im in ex.map(one, jobs):
            mos[:, (y - y0) * 256 : (y - y0 + 1) * 256, (x - x0) * 256 : (x - x0 + 1) * 256] = im.transpose(2, 0, 1)
    rgb = np.full((3,) + g.shape, np.nan, np.float32)
    tr = from_origin(x0 * ts - R, R - y0 * ts, ts / 256, ts / 256)
    for i in range(3):
        warp_into(rgb[i], mos[i], tr, "EPSG:3857", g, "bilinear")
    for f in ortho or []:
        with rasterio.open(f) as d:
            if not d.crs:
                raise RuntimeError(f"{f} mangler georeferanse.")
            o = np.full((3,) + g.shape, np.nan, np.float32)
            valid = d.dataset_mask() > 0
            for i in range(3):
                a = d.read(i + 1).astype(np.float32)
                a[~valid] = np.nan
                warp_into(o[i], a, d.transform, d.crs, g, "average" if d.res[0] < g.s else "bilinear")
        both = np.isfinite(o).all(0) & np.isfinite(rgb).all(0)
        for i in range(3):  # samme fargenivå som satellittbildet, detaljene fra flyfotoet
            if both.sum() > 100:
                p, q = o[i][both], rgb[i][both]
                o[i] = (o[i] - p.mean()) / (p.std() + 1e-3) * (q.std() + 1e-3) + q.mean()
            rgb[i] = np.where(np.isfinite(o[i]), o[i], rgb[i])
    return np.clip(rgb, 0, 255, out=rgb)


def fetch_names(g, cache):
    """Offisielle stedsnavn fra Kartverket. Gir (x, y, {name, sami, kind, id}), der id er Kartverkets stedsnummer."""
    from pyproj import Transformer

    T = to_local()
    inv = Transformer.from_crs(LOCAL, "EPSG:4326", always_xy=True)
    w, s, e, n = g.bounds
    got = {}
    st = 6500

    def one(q):
        la, lo = q
        ut, side = [], 1
        while True:
            u = f"{NAVN}?nord={la:.4f}&ost={lo:.4f}&koordsys=4258&utkoordsys=4258&radius=5000&treffPerSide=500" + (
                f"&side={side}" if side > 1 else ""
            )
            d = json.loads(
                cached(
                    cache / f"navn_{la:.4f}_{lo:.4f}{f'_{side}' if side > 1 else ''}.json",
                    lambda: http(u),
                    lambda d: json.loads(d),
                ).read_bytes()
            )
            ut += d["navn"]
            if not d["navn"] or len(ut) >= d["metadata"]["totaltAntallTreff"]:
                return ut
            side += 1

    pts = [
        inv.transform(x, y)[::-1]
        for x in np.arange(w + st / 2, e + st / 2, st)
        for y in np.arange(s + st / 2, n + st / 2, st)
    ]
    with ThreadPoolExecutor(3) as ex:
        for ns in ex.map(one, pts):
            for v in ns:
                got[v["stedsnummer"]] = v
    out = []
    for v in got.values():
        if v.get("stedstatus") != "aktiv":
            continue
        ok = [
            q
            for q in v["stedsnavn"]
            if q.get("navnestatus") == "hovednavn"
            and not q.get("skrivemåtestatus", "").startswith(("historisk", "avslått", "foreslått"))
        ]
        no = [q["skrivemåte"] for q in ok if q["språk"] == "Norsk"]
        sa = [q["skrivemåte"] for q in ok if "amisk" in q["språk"]]
        if no or sa:
            p = v["representasjonspunkt"]
            x, y = T.transform(p["øst"], p["nord"])
            out.append(
                (
                    x,
                    y,
                    {
                        "name": (no or sa)[0],
                        "sami": (sa or [""])[0],
                        "kind": v["navneobjekttype"].strip(),
                        "id": int(v["stedsnummer"]),
                    },
                )
            )
    return out


# ---------------------------------------------------------------- terreng -> blokker
def dist_to(mask):
    """Avstand i celler til nærmeste True. Nøyaktig nær kanten, grovere langt unna, så store øyer får plass i minnet."""
    if not mask.any():
        return np.full(mask.shape, 1e6, np.float32)
    if mask.size <= 1.5e7:
        return ndi.distance_transform_edt(~mask).astype(np.float32)
    f = math.ceil(math.sqrt(mask.size / 1.5e7))
    H, W = mask.shape
    pad, st = 64, 2048
    h, w = -(-H // f), -(-W // f)
    grov = np.zeros((h, w), bool)
    zz, xx = np.nonzero(mask)
    grov[zz // f, xx // f] = True
    del zz, xx  # også én enkelt celle teller
    far = ndi.distance_transform_edt(~grov).astype(np.float32) * f
    out = np.repeat(np.repeat(far, f, 0), f, 1)[:H, :W]
    del far
    for z in range(0, H, st):
        for x in range(0, W, st):
            a, c = max(0, z - pad), max(0, x - pad)
            m = mask[a : z + st + pad, c : x + st + pad]
            if not m.any():
                continue
            v = ndi.distance_transform_edt(~m)[z - a : z - a + st, x - c : x - c + st]
            o = out[z : z + st, x : x + st]
            n = v < pad
            o[n] = v[n]
    return out


def stoy(g, celle, nr):
    """Myk støy som er bundet til stedet, slik at naboruter i en stor verden passer sammen."""
    c = celle * g.s
    x = (g.w + (np.arange(g.W) + 0.5) * g.s) / c
    z = -(g.n - (np.arange(g.H) + 0.5) * g.s) / c
    ix, iz = math.floor(x[0]), math.floor(z[0])
    X, Z = np.arange(ix, math.floor(x[-1]) + 2), np.arange(iz, math.floor(z[-1]) + 2)
    k = (X[None].astype(np.int64) * 73856093 ^ Z[:, None].astype(np.int64) * 19349663 ^ nr * 83492791).astype(np.uint64)

    def u(k, m):
        k = (k ^ (k >> np.uint64(30))) * np.uint64(m)
        k = (k ^ (k >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return ((k ^ (k >> np.uint64(31))) >> np.uint64(11)).astype(np.float64) / 2**53

    a = (
        np.sqrt(-2 * np.log(u(k, 0xBF58476D1CE4E5B9) + 1e-12))
        * np.cos(2 * np.pi * u(k + np.uint64(7919), 0xD6E8FEB86659FD93))
    ).astype(np.float32)
    xi, zi = np.floor(x).astype(int), np.floor(z).astype(int)
    fx, fz = (x - xi).astype(np.float32)[None], (z - zi).astype(np.float32)[:, None]
    xi -= ix
    zi -= iz
    top = a[zi] * (1 - fz) + a[zi + 1] * fz
    return top[:, xi] * (1 - fx) + top[:, xi + 1] * fx


def otsu(v):
    if np.ptp(v) < 1e-6:
        return float(v[0])
    h, e = np.histogram(v, 256)
    c = (e[1:] + e[:-1]) / 2
    w = np.cumsum(h)
    m = np.cumsum(h * c)
    with np.errstate(all="ignore"):
        return c[np.nanargmax((m[-1] * w / w[-1] - m) ** 2 / (w * (w[-1] - w)))]


REF = {}  # felles terskler når en stor verden bygges i flere deler
SAMLE = None  # settes til {} for å samle dem inn


def felles(key, fn):
    if key in REF:
        return REF[key]
    v = fn()
    if SAMLE is not None:
        SAMLE[key] = v
    return v


def ranked(v, sel, noise, rng, key=None):
    """Rangerer v (0..1) blant de valgte cellene, med litt støy så overgangene ikke blir striper."""
    x = v[sel]
    s = felles(key, lambda: np.sort(x[rng.integers(0, x.size, min(200000, x.size))]))
    return np.clip(np.searchsorted(s, x) / len(s) + rng.normal(0, noise, x.size), 0, 0.99999)


def pick(rank, table):
    return np.array([B[k] for k, _ in table], np.uint8)[
        np.searchsorted(np.cumsum([p for _, p in table])[:-1], rank, side="right")
    ]


def snap(seg, h, g, r=5):
    """Flytter bekkepunkter fra et grovt nett til bunnen av dalen i det fine."""
    seen, out = {}, []
    w, s, e, n = g.bounds

    def low(p):
        if p not in seen:
            x, z = (int(v) for v in g.cell(*p))
            z0, x0 = max(0, z - r), max(0, x - r)
            win = h[z0 : z + r + 1, x0 : x + r + 1]
            if not win.size:
                seen[p] = p
                return p
            i = divmod(int(win.argmin()), win.shape[1])
            seen[p] = (g.w + (x0 + i[1] + 0.5) * g.s, g.n - (z0 + i[0] + 0.5) * g.s)
        return seen[p]

    for p, q, a in seg:
        if w < p[0] < e and s < p[1] < n and w < q[0] < e and s < q[1] < n:
            out.append((low(p), low(q), a))
    return out


def grow_water(seed, h, ok, s):
    """Vann måles med noen cm bølgestøy. Fra de helt flate delene vokser vannet til alt sammenhengende på samme nivå."""
    lab, n = ndi.label(seed & ok)
    size = np.bincount(lab.ravel())
    size[0] = 0
    seed = (size * s * s >= 150)[lab]
    del lab
    lab, n = ndi.label(((ndi.maximum_filter(h, 3) - ndi.minimum_filter(h, 3)) < 0.06 * s) & ok | seed)
    out = np.zeros(h.shape, bool)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        sd = seed[sl] & (lab[sl] == i)
        if not sd.any():
            continue
        j = ndi.distance_transform_edt(~sd, return_distances=False, return_indices=True)
        z = h[sl]
        base = ndi.median_filter(np.where(sd, z, z[tuple(j)]), 3)
        out[sl] |= (lab[sl] == i) & (np.abs(z - base[tuple(j)]) < 0.3)
    return ndi.binary_closing(out, iterations=1) & ok | out


def build(g, osm, D, main_c, other_c, cg, a, rng):
    dem, chm, frac, flat, sea_d, rgb = (D.pop(k) for k in ("dem", "chm", "frac", "flat", "sea", "rgb"))
    vekt = D.pop("vekt", None)
    extra = D.pop("ekstra", None)
    from rasterio.features import rasterize

    s = g.s
    shape = g.shape
    log("Kystlinje og øyer")
    cz = np.clip(((cg.n - (g.n - (np.arange(g.H) + 0.5) * s)) / cg.s).astype(int), 0, cg.H - 1)
    cx = np.clip((((g.w + (np.arange(g.W) + 0.5) * s) - cg.w) / cg.s).astype(int), 0, cg.W - 1)
    land = frac >= 0.5
    if not a.naboland:
        lab, n = ndi.label(land, np.ones((3, 3)))
        area = np.bincount(lab.ravel(), minlength=n + 1) * s * s
        hit = np.bincount(lab[main_c[np.ix_(cz, cx)]], minlength=n + 1) * s * s
        edge = np.zeros(n + 1, bool)
        edge[np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))] = True
        far = np.bincount(lab[other_c[np.ix_(cz, cx)]], minlength=n + 1) * s * s
        keep = (hit > 0.3 * area) | ((area < 1.5e6) & ~edge & (far < 0.3 * area))
        keep[0] = False
        land = keep[lab]
        del lab
    h = np.where(land, np.maximum(np.nan_to_num(dem), 0.0), 0).astype(np.float32)
    miss = land & ~np.isfinite(dem)
    if miss.any():
        log(f"  mangler høyde for {miss.sum() / land.sum():.2%} av landet, fyller fra naboene")
        i = ndi.distance_transform_edt(miss, return_distances=False, return_indices=True)
        h[miss] = h[tuple(k[miss] for k in i)]
    if not land.any():
        raise RuntimeError("Det er ikke noe av øya i dette området.")
    del dem, miss, frac
    log(f"  land {land.sum() * s * s / 1e6:.1f} km², høyeste punkt {h.max():.0f} m")

    log("Sjøbunn")
    dl = dist_to(land) * s
    d = np.where(np.isfinite(sea_d), sea_d, np.minimum(dl * 0.25, 150)).astype(np.float32)
    d = np.clip(d, np.minimum(1.5 + dl * 0.10, 12), 1.5 + dl * 1.1)
    ex, ez = (np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 64, 0, 1).astype(np.float32) for n in (g.W, g.H))
    t = np.minimum(ex[None], ez[:, None]) if vekt is None else vekt
    d = np.minimum(d * t + a.kantdyp * (1 - t), (SEA + 58) * s)
    del dl, sea_d, t, vekt

    ground = np.where(
        land, SEA + np.round(h * a.hoydefaktor / s), SEA - np.maximum(1, np.round(d * a.hoydefaktor / s))
    ).astype(np.int16)
    water = np.where(land, NOWATER, SEA).astype(np.int16)

    log("Innsjøer og elver")
    lake = np.zeros(shape, bool)
    wm = osm.mask(["water"], g) | (False if flat is None else grow_water(flat > 0.5, h, land & (rgb[1] < 170), s))
    n50 = osm.mask(["innsjo"], g) & land
    if n50.any():  # kartlagte vann som laserdataene ikke fant. Ellers er laserdataene mest nøyaktige
        lb, k = ndi.label(n50)
        a_ = np.bincount(lb.ravel(), minlength=k + 1)
        ny = np.bincount(lb.ravel(), wm.ravel(), k + 1) < 0.1 * a_
        ny[0] = False
        wm = wm | ndi.binary_erosion(ny[lb])
        del lb
    del n50
    lab, npond = ndi.label(wm & land)
    if npond:
        idx = np.flatnonzero(np.bincount(lab.ravel())[1:] * s * s >= max(150, 3 * s * s)) + 1
        ok = np.zeros(npond + 1, bool)
        ok[idx] = True
        lab[~ok[lab]] = 0
        if len(idx):
            lvl = np.full(npond + 1, NOWATER, np.int16)
            sl = ndi.find_objects(lab)
            for i in idx:
                sub = lab[sl[i - 1]] == i
                v = ground[sl[i - 1]][sub]
                q = np.percentile(v, (15, 90))
                lvl[i] = round(float(q[0]))
                if q[1] - q[0] > max(1.5, 4 / s):
                    lvl[i] = NOWATER
                    lab[sl[i - 1]][sub] = 0  # henger over flere nivåer: ikke én vannflate
            idx = idx[lvl[idx] > NOWATER]
            lvl[idx] = np.maximum(lvl[idx], SEA)
            lake = lab > 0
            L = lvl[lab]
            dd = dist_to(~lake) * s
            ring = ndi.maximum_filter(L, 3)
            r = land & ~lake & (ring > NOWATER)
            ground[r] = np.maximum(ground[r], ring[r])
            water[lake] = L[lake]
            del ring, r
            ground[lake] = (L - np.maximum(1, np.round(np.minimum(dd * 0.18, 25) / s)).astype(np.int16))[lake]
    top = np.where(water > ground, water, ground)
    riv = np.zeros(shape, bool)
    for k, wd in (("stream", 2), ("river", 9)):
        ls = [
            l.buffer(wd / 2) if wd > s else l for l, t in osm.line if t.get("waterway") == k and t.get("tunnel") is None
        ]
        if ls:
            riv |= rasterize(ls, shape, transform=g.tr, all_touched=wd <= s, dtype="uint8").astype(bool)
    riv |= osm.mask(["elv"], g) & land & ~lake  # store elver har kartlagt bredde
    if land.any():
        from shapely.geometry import LineString

        seg = felles("bekker", lambda: streams(h, land, lake, g))
        if "bekker" in REF:
            seg = snap(seg, h, g)
        if riv.any():  # beregnede bekker bare der ingen kartlagt bekk går i nærheten
            nær = dist_to(riv) * s < 60
            ij = lambda p: tuple(int(np.clip(v, 0, m - 1)) for v, m in zip(g.cell(*p)[::-1], shape))
            seg = [q for q in seg if not nær[ij(q[0])]]
        ls = [
            LineString((p, q)) if ac < 6 or s >= 8 else LineString((p, q)).buffer(max(s * 0.75, min(6, ac / 4)))
            for p, q, ac in seg
        ]
        if ls:
            riv |= rasterize(ls, shape, transform=g.tr, dtype="uint8").astype(bool)
        log(
            f"  {len(idx) if npond else 0} innsjøer og tjern, {sum(math.dist(p, q) for p, q, _ in seg) / 1000:.0f} km bekker beregnet fra terrenget"
        )
    riv &= land & ~lake
    up = ndi.maximum_filter(np.where(riv | lake, top, NOWATER), 3)
    fall = np.where(riv, np.clip(up - top - 1, 0, 40), 0).astype(np.uint8)
    water[riv] = ground[riv]
    ground[riv] -= 1

    del up, wm, lab, flat
    log("Overflate fra flyfoto/satellitt")
    gy, gx = np.gradient(h, s)
    slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)
    n = np.sqrt(1 + gx * gx + gy * gy)
    se, az = math.radians(40), math.radians(170)
    ill = (math.sin(se) - gx * math.sin(az) * math.cos(se) + gy * math.cos(az) * math.cos(se)) / n
    del gx, gy, n
    R_, G_, B_ = (rgb[i].astype(np.float32) for i in range(3))
    del rgb
    lum0 = 0.3 * R_ + 0.59 * G_ + 0.11 * B_
    lum = lum0 / np.clip(ill / math.sin(se), 0.25, 1.6) ** 0.6  # fjellskygge regnes ut av bildet
    green = (G_ - (R_ + B_) / 2) / (R_ + G_ + B_ + 1)
    sat = np.maximum(np.maximum(R_, G_), B_) - np.minimum(np.minimum(R_, G_), B_)
    del R_, G_, B_, ill
    blob = stoy(g, 6, 1)
    dry = land & ~lake

    def split():
        v = green[dry]
        v = v[rng.integers(0, v.size, min(300000, v.size))]
        return otsu(v), v.std() + 1e-6

    th, sd = felles("skille", split)
    veg = green + 0.12 * sd * blob > th + sd * np.clip((h - 350) / 400, 0, 1.5)
    veg &= slope < 42 + 3 * blob
    snow = (
        land
        & (lum0 > felles("sno", lambda: min(215, max(195, np.percentile(lum0[dry], 97) * 1.15))))
        & (sat < 28)
        & (h > 200)
        & (slope < 50)
    )
    del lum0, sat, dry
    wood = osm.mask(["wood"], g) & land
    wet = osm.mask(["wetland"], g) & land
    bare = osm.mask(["bare_rock", "scree"], g) & land
    veg = (veg & ~bare) | wood | wet
    if chm is not None:
        wood |= (
            (ndi.uniform_filter((chm > 1.8).astype(np.float32), max(3, round(28 / s) | 1)) > 0.22) & land & (slope < 48)
        )
    share = wood.sum() / land.sum()
    if chm is None and share < 0.003:  # skog ikke kartlagt: grønneste, lune lier
        dry = land & ~lake
        q = np.quantile(green[dry & veg], 0.85) if (dry & veg).any() else 9
        wood = land & veg & (green > q) & (h < 130) & (slope < 32)

    surf = np.full(shape, B["stone"], np.uint8)
    rock = land & ~veg
    if rock.any():
        felt = stoy(g, 24, 2)  # sammenhengende partier i stedet for prikker
        rk = ranked(lum, rock, 0.03, rng, "berg") + 0.05 * blob[rock] + 0.09 * felt[rock]
        del felt
        hr = h[rock]
        rk = np.clip(
            rk + np.where(slope[rock] > 36, 0.16 * np.sin(hr / 9 + 2 * np.sin(hr / 31)), 0), 0, 0.99999
        ).astype(np.float32)
        del hr  # lagdeling i bratte vegger
        surf[rock] = pick(rk, ROCKS[ISLE["berg"]])
        full = np.zeros(shape, np.float32)
        full[rock] = rk
        del rk
        for zone in ISLE["soner"]:
            line, rad, pal = zone if len(zone) == 3 else ([zone[:2]], zone[2], zone[3])
            pt = [tuple(float(v) for v in g.cell(*to_local().transform(lo, la))) for la, lo in line]
            R = rad / s
            q = int(R * 1.4) + 4
            z0, z1 = max(0, int(min(p[1] for p in pt)) - q), min(g.H, int(max(p[1] for p in pt)) + q)
            x0, x1 = max(0, int(min(p[0] for p in pt)) - q), min(g.W, int(max(p[0] for p in pt)) + q)
            if z1 <= z0 or x1 <= x0:
                continue
            sl = np.s_[z0:z1, x0:x1]
            wob = ndi.zoom(rng.standard_normal(((z1 - z0) // 60 + 2, (x1 - x0) // 60 + 2)), 60, order=1)[
                : z1 - z0, : x1 - x0
            ]
            Z, X = np.arange(z0, z1)[:, None], np.arange(x0, x1)[None]
            dist = np.full((z1 - z0, x1 - x0), 1e9)
            for (ax, az_), (bx, bz) in zip(pt, pt[1:] or pt):  # avstand til linjestykket
                L2 = (bx - ax) ** 2 + (bz - az_) ** 2
                u = np.clip(((X - ax) * (bx - ax) + (Z - az_) * (bz - az_)) / L2, 0, 1) if L2 else 0
                dist = np.minimum(dist, np.hypot(X - ax - u * (bx - ax), Z - az_ - u * (bz - az_)))
            m = rock[sl] & (dist < R * (1 + 0.16 * wob) + rng.normal(0, min(3, R * 0.1), dist.shape))
            surf[sl][m] = pick(full[sl][m], ROCKS[pal])
        del full
        scree = (
            rock
            & (slope > 22)
            & (slope < 40)
            & (blob > -0.4)
            & ndi.maximum_filter(slope > 47, max(3, round(36 / s) | 1))
        )  # ur ligger under fjellvegger
        surf[scree] = np.where(rng.random(scree.sum()) < 0.6, B["gravel"], B["cobblestone"])
    vv = land & veg
    if vv.any():
        surf[vv] = pick(
            ranked(green, vv, 0.09, rng, "gront"),
            [("gravel", 0.03), ("coarse_dirt", 0.09), ("podzol", 0.09), ("moss_block", 0.11), ("grass_block", 0.68)],
        )
    f = wood & (surf != B["grass_block"])
    surf[f] = pick(rng.random(int(f.sum())), [("grass_block", 0.72), ("podzol", 0.14), ("moss_block", 0.14)])
    f = wet & (rng.random(shape, np.float32) < 0.45)
    surf[f] = np.where(rng.random(f.sum()) < 0.3, B["mud"], B["moss_block"])
    aker = osm.mask(["dyrket"], g) & land & ~lake
    surf[aker] = B["grass_block"]
    surf[snow & ~aker] = B["snow_block"]
    bre = ndi.binary_closing(snow & (slope < 25), iterations=3) & land
    lb, nb = ndi.label(bre)
    big = np.bincount(lb.ravel(), minlength=nb + 1) * s * s > 4e5
    big[0] = False
    bre = big[lb] & ~lake if "bre" not in osm.poly else osm.mask(["bre"], g) & land & ~lake & (slope < 55)
    del lb
    snow |= bre
    surf[bre] = np.where(blob > 1.1, B["packed_ice"], B["snow_block"])[bre]  # bre: is under snøen
    if bre.any():
        log(f"  bre og store snøfonner: {bre.sum() * s * s / 1e6:.1f} km²")
    beach = (
        land & ndi.binary_dilation(~land, np.ones((3, 3)), iterations=max(1, round(12 / s))) & (h < 3.5) & (slope < 14)
    )
    surf[beach] = (
        pick(ranked(lum, beach, 0.15, rng, "strand"), [("cobblestone", 0.15), ("gravel", 0.55), ("sand", 0.30)])
        if beach.any()
        else 0
    )
    for nm, la, lo, bl in ISLE.get("funn", []):  # mineralfunn i strandsonen
        cx, cz = (int(v) for v in g.cell(*to_local().transform(lo, la)))
        q = int(600 / s)
        if not (q < cx < g.W - q and q < cz < g.H - q):
            continue
        sl = np.s_[cz - q : cz + q, cx - q : cx + q]
        sh = land[sl] & ndi.binary_dilation(~land[sl])
        fz, fx = np.nonzero(sh)
        if not fz.size:
            continue
        i = np.argmin((fz - q) ** 2 + (fx - q) ** 2)
        Z, X = np.indices(sh.shape)
        near_ = land[sl] & (np.hypot(Z - fz[i], X - fx[i]) < max(2.5, 10 / s))
        surf[sl][near_] = B[bl]
        osm.pts.append((g.w + (cx - q + fx[i] + 0.5) * s, g.n - (cz - q + fz[i] + 0.5) * s, {"name": nm}))
    r = rng.random(shape, np.float32)
    see = ~land
    surf[see] = np.where(
        d < 25,
        np.where(blob > 0.5, B["sand"], np.where(r < 0.35, B["stone"], B["gravel"])),
        np.where(r < 0.3, B["sand"], B["gravel"]),
    )[see]
    surf[lake | riv] = np.where(r < 0.7, B["gravel"], B["stone"])[lake | riv]

    log("Veier, kaier, hus, trær")
    objs = []

    def add(x, y, z, b):
        x, y, z = np.broadcast_arrays(x, y, z)
        o = np.empty((x.size, 4), np.int32)
        o[:, 0], o[:, 1], o[:, 2], o[:, 3] = x.ravel(), y.ravel(), z.ravel(), b
        objs.append(o)

    occupied = lake | riv | see
    bane = osm.mask(["rullebane"], g) & land
    surf[bane] = B["gray_concrete"]
    occupied |= bane
    broer = []
    for kinds, wd, b in (
        (("path", "footway", "steps", "bridleway"), 1.5, "coarse_dirt"),
        (("track", "service", "unclassified"), 4, "gravel"),
        (("residential", "tertiary", "secondary", "primary"), 6, "gray_concrete"),
    ):
        ls = [l.buffer(wd / 2) if wd > s else l for l, t in osm.line if t.get("highway") in kinds and "bro" not in t]
        broer += [(l, t["bro"], wd, b) for l, t in osm.line if t.get("highway") in kinds and "bro" in t]
        if ls:
            m = rasterize(ls, shape, transform=g.tr, all_touched=wd <= s, dtype="uint8").astype(bool) & ~occupied
            surf[m] = B[b]
            if wd > 2:
                occupied |= m
    for l, z_, wd, b in broer:  # bro: dekke i kartlagt høyde der den går over sjø, elv eller dal
        p_ = np.array(l.coords)[:, :2]
        u = np.r_[0, np.cumsum(np.hypot(*np.diff(p_, axis=0).T))]
        q = np.linspace(0, u[-1], max(2, int(u[-1] / s * 2)))
        X, Z = g.cell(np.interp(q, u, p_[:, 0]), np.interp(q, u, p_[:, 1]))
        Y = SEA + np.round(np.interp(q, u, z_) / s).astype(int)
        w_ = max(1, round(wd / s))
        X, Z, Y = (
            np.concatenate(v)
            for v in zip(*[(X.astype(int) + i, Z.astype(int) + j, Y) for i in range(w_) for j in range(w_)])
        )
        m = (X >= 0) & (Z >= 0) & (X < g.W) & (Z < g.H)
        X, Z, Y = X[m], Z[m], Y[m]
        t_ = np.where(water[Z, X] > ground[Z, X], water[Z, X], ground[Z, X])
        m = Y <= t_
        surf[Z[m & ~occupied[Z, X]], X[m & ~occupied[Z, X]]] = B[b]
        m |= occupied[Z, X] & (Y <= t_)
        Y = np.where(occupied[Z, X], np.maximum(Y, t_ + 1), Y)
        m = Y > t_
        if m.any():
            k_ = np.unique(np.stack([X[m], Y[m], Z[m]], 1), axis=0)
            add(k_[:, 0], k_[:, 1], k_[:, 2], B[b])
    molo = [l.buffer(max(3, s)) for l, t in osm.line if t.get("man_made") == "breakwater"]
    if molo:
        m = rasterize(molo, shape, transform=g.tr, dtype="uint8").astype(bool) & see
        ground[m], water[m], surf[m], d[m] = SEA + 1, NOWATER, B["cobblestone"], 0
    piers = [l.buffer(max(1.5, s / 2)) for l, t in osm.line if t.get("man_made") == "pier"]
    if piers:
        z, x = np.nonzero(rasterize(piers, shape, transform=g.tr, dtype="uint8").astype(bool) & see)
        add(x, SEA + 1, z, B["oak_planks"])
    hw = max(2, round(4 / s))
    walls = [
        B[k] for k in ("white_concrete", "red_terracotta", "white_concrete", "yellow_terracotta", "light_gray_concrete")
    ]
    nh = 0
    hustype = getattr(osm, "hustype", None) or []
    for k, p in enumerate(osm.poly.get("building", [])):
        if p.is_empty:
            continue
        b = p.bounds
        (x0, z0), (x1, z1) = g.cell(b[0], b[3]), g.cell(b[2], b[1])
        x0, z0, x1, z1 = round(float(x0)), round(float(z0)), round(float(x1)), round(float(z1))
        x1, z1 = max(x1, x0 + 2), max(z1, z0 + 2)
        if x0 < 1 or z0 < 1 or x1 >= g.W - 1 or z1 >= g.H - 1 or not land[z0:z1, x0:x1].any():
            continue
        from rasterio.transform import from_origin

        fp = rasterize(
            [p], (z1 - z0, x1 - x0), transform=from_origin(g.w + x0 * s, g.n - z0 * s, s, s), dtype="uint8"
        ).astype(bool)
        if fp.sum() < 4:
            fp[:] = True
        y = max(SEA, int(np.median(ground[z0:z1, x0:x1])))
        inner = ndi.binary_erosion(fp)
        zz, xx = np.nonzero(fp)
        zz += z0
        xx += x0
        ground[zz, xx] = y
        water[zz, xx] = NOWATER
        fall[zz, xx] = 0
        surf[zz, xx] = B["cobblestone"]
        occupied[zz, xx] = True
        wz, wx = np.nonzero(fp & ~inner)
        q = max(1, round(28 / s))
        strand = see[max(0, z0 - q) : z1 + q, max(0, x0 - q) : x1 + q].any()
        ty_ = hustype[k] if k < len(hustype) else 0
        tak = B["deepslate_tiles"]  # bygningstype fra Matrikkelen
        if ty_ in (671, 672):
            wl = B["white_concrete"]  # kirke, kapell
        elif ty_ == 172:
            wl, tak = B["spruce_planks"], B["moss_block"]  # gamme og koie, med torvtak
        elif 160 < ty_ < 172:
            wl = B["spruce_planks"]  # hytte
        elif ty_ == 183 or 240 < ty_ < 250:
            wl = B["red_terracotta"]  # naust, sjøhus, fjøs
        elif ty_ >= 200:
            wl = B["light_gray_concrete"]  # industri, butikk, skole, offentlig
        elif 100 < ty_ < 160:
            wl = walls[int(abs(p.centroid.x) * 7 + abs(p.centroid.y) * 13) % len(walls)]
        elif p.area < 140 and strand:
            wl = B["red_terracotta"]  # naust og sjøhus
        elif p.area > 350:
            wl = B["light_gray_concrete"]  # industri, haller, fjøs
        else:
            wl = walls[
                int(abs(p.centroid.x) * 7 + abs(p.centroid.y) * 13) % len(walls)
            ]  # fargen følger huset, ikke rekkefølgen
        for i in range(1, hw + 1):
            add(wx + x0, y + i, wz + z0, wl)
        if s < 1.6:  # i 1:1 er det plass til vinduer
            m = (wx + wz) % 4 == 1
            add(wx[m] + x0, y + 2, wz[m] + z0, B["glass"])
        lay, i = fp, hw + 1
        while lay.any() and i <= hw + 4:  # saltak bygget innover, lag for lag
            rz, rx = np.nonzero(lay)
            add(rx + x0, y + i, rz + z0, tak)
            lay = ndi.binary_erosion(lay)
            i += 1
        if ty_ == 671:  # kirketårn i den ene enden
            n_ = max(1, round(5 / s)) + 1
            tz_, tx_ = (v[: n_ * n_] for v in np.mgrid[z0 : z0 + n_, x0 : x0 + n_].reshape(2, -1))
            for i in range(1, hw + 5):
                add(tx_, y + i, tz_, B["white_concrete"])
            for i in range(hw + 5, hw + 7):
                add(tx_, y + i, tz_, B["deepslate_tiles"])
            add(x0, y + hw + 7, z0, B["deepslate_tiles"])
        nh += 1

    top = np.where(water > ground, water, ground)
    k = 3 if s >= 3 else 4 if s >= 2 else 5
    ch, cw = g.H // k, g.W // k
    tz = (np.arange(ch)[:, None] * k + rng.integers(0, k, (ch, cw))).ravel()
    tx = (np.arange(cw)[None] * k + rng.integers(0, k, (ch, cw))).ravel()
    prob = (
        1
        if chm is not None
        else np.where(
            wood[tz, tx],
            0.55,
            np.where(veg[tz, tx] & (h[tz, tx] < 110) & (slope[tz, tx] < 30) & (green[tz, tx] > th + sd), 0.02, 0),
        )
    )
    if chm is not None:  # ekte trær: topper i overflatemodellen
        c = np.where(ndi.binary_dilation(occupied, iterations=1) | (slope > 48) | (h > 420), 0, chm).astype(np.float32)
        c[c > 16] = 0
        tz, tx = np.nonzero((c > 1.9) & (c >= ndi.maximum_filter(c, 3)))
        bz, bx = np.nonzero((c > 1.0) & (c <= 1.9) & (veg | wood) & (rng.random(shape, np.float32) < 0.35))
        add(bx, ground[bz, bx].astype(int) + 1, bz, B["birch_leaves"])
    ok = (
        (rng.random(tz.size) < prob)
        & ~occupied[tz, tx]
        & ~beach[tz, tx]
        & (tz > 2)
        & (tx > 2)
        & (tz < g.H - 3)
        & (tx < g.W - 3)
    )
    ok &= ~aker[tz, tx]
    ok &= h[tz, tx] < 420
    tz, tx = tz[ok], tx[ok]
    ty = ground[tz, tx].astype(int)
    surf[tz, tx] = B["grass_block"]
    hi = {1: 5, 2: 3}.get(round(s), 2)
    th_ = np.maximum(1, hi - 1 + rng.integers(0, 2, tz.size))
    if chm is not None:
        th_ = np.clip(np.round(chm[tz, tx] / s * 0.8), 1, 9).astype(int)
    for q in np.unique(th_):  # fjellbjørk: lav og buskete
        m = th_ == q
        X, Y, Z = tx[m], ty[m], tz[m]
        big = s < 1.5
        for dy in (-1, 0, 1) if big else (0, 1):
            for dx in (-2, -1, 0, 1, 2) if big else (-1, 0, 1):
                for dz in (-2, -1, 0, 1, 2) if big else (-1, 0, 1):
                    r2 = dx * dx + dz * dz + dy * dy
                    if r2 > (5 if big else 1):
                        continue
                    u = rng.random(X.size) < (0.95 if r2 < 2 else 0.7)
                    add(X[u] + dx, (Y + q + dy)[u], Z[u] + dz, B["birch_leaves"])
        for i in range(1, q + 1):
            add(X, Y + i, Z, B["birch_log"])
    plant = np.zeros(shape, np.uint8)
    r = rng.random(shape, np.float32)
    gr = land & (surf == B["grass_block"]) & (water <= ground)
    plant[gr & (r < 0.16)] = B["short_grass"]
    plant[gr & (r > 0.975)] = B["fern"]
    plant[tz, tx] = 0
    shallow = see & (d > 3) & (d < 18) & (blob > 0.2)
    plant[shallow & (r < 0.06)] = B["seagrass"]
    kz, kx = np.nonzero(shallow & (r > 0.93))
    base = ground[kz, kx].astype(int)
    ln = np.maximum(1, ((SEA - base) * rng.uniform(0.4, 0.95, kz.size)).astype(int))
    for i in range(1, (ln.max() if ln.size else 0) + 1):
        m = ln >= i
        add(kx[m & (ln > i)], (base + i)[m & (ln > i)], kz[m & (ln > i)], B["kelp_plant"])
        e = ln == i
        add(kx[e], (base + i)[e], kz[e], B["kelp"])

    skin = np.clip(ground - ndi.minimum_filter(ground, 3) + 1, 1, 60).astype(np.uint8)
    soft = np.isin(surf, [B[k] for k in ("grass_block", "podzol", "moss_block", "coarse_dirt", "mud")])
    sub = np.where(soft, B["dirt"], surf).astype(np.uint8)
    skin[soft] = np.maximum(skin[soft], 2)
    sub[soft & (skin > 3)] = B["stone"]
    sub[snow] = B["stone"]
    if bre.any():
        bd = np.clip(dist_to(~bre) * s * 0.12 / s, 2, 14)
        sub[bre] = B["blue_ice"]
        skin[bre] = np.maximum(skin, bd.astype(np.uint8))[bre]

    biome = np.full(shape, 2, np.uint8)
    biome[(h > 250) | rock] = 3
    biome[beach] = 5
    biome[snow] = 4
    biome[see] = 0
    biome[see & (d > 60)] = 1

    signs = []
    zt, xt = np.unravel_index(np.argmax(h), shape)
    taken = set()
    if not a.utsnitt:
        osm.pts.insert(
            0,
            (g.w + (xt + 0.5) * s, g.n - (zt + 0.5) * s, {"name": ISLE["navn"] + "s høyeste punkt", "natural": "peak"}),
        )
    order = [
        "",
        "By",
        "Tettsted",
        "Tettbebyggelse",
        "Bygdelag (bygd)",
        "Grend",
        "Kirke",
        "Flyplass",
        "Isbre",
        "Fjell",
        "Topp",
        "Ferjekai",
        "Havn",
        "Vann",
        "Tjern",
        "Ås",
        "Haug",
        "Vik i sjø",
        "Nes i sjø",
        "Dal",
        "Gammel bosettingsplass",
        "Slette",
        "Elv",
        "Fjord",
    ]
    for x, y, tg in sorted(
        (q for q in osm.pts if q[2].get("kind", "") in order), key=lambda q: order.index(q[2].get("kind", ""))
    ):
        nm = tg.get("name:no") or tg.get("name", "")
        nm = nm.split(" - ")[0].split("/")[0].strip() or nm
        cx, cz = (int(v) for v in g.cell(x, y))
        if not nm or not (3 < cx < g.W - 3 and 3 < cz < g.H - 3):
            continue
        if any(q in taken for q in ((cx // 25 + i, cz // 25 + j) for i in (0,) for j in (0,))):
            continue
        taken.add((cx // 25, cz // 25))
        rr = max(3, int((900 if tg.get("kind") == "Fjord" else 200) / s))
        z0, x0 = max(0, cz - rr), max(0, cx - rr)
        free = land[z0 : cz + rr, x0 : cx + rr] & ~occupied[z0 : cz + rr, x0 : cx + rr]
        if not free.any():
            continue
        fz, fx = np.nonzero(free)
        i = np.argmin((fz + z0 - cz) ** 2 + (fx + x0 - cx) ** 2)
        cz, cx = int(fz[i] + z0), int(fx[i] + x0)
        signs.append(
            (
                cx,
                int(ground[cz, cx]) + 1,
                cz,
                nm,
                f"{round(float(h[cz, cx]))} moh."
                if tg.get("natural") == "peak" or tg.get("kind") in ("Fjell", "Topp")
                else "",
                tg.get("sami", ""),
            )
        )
        plant[cz, cx] = 0
    if signs:
        add(
            np.array([q[0] for q in signs]), np.array([q[1] for q in signs]), np.array([q[2] for q in signs]), B["sign"]
        )
    signs = list({q[:3]: q for q in signs}.values())
    if extra is not None and len(extra):
        objs.append(extra)
    objs = np.concatenate(objs) if objs else np.zeros((0, 4), np.int32)
    log(f"  {len(tz)} trær, {nh} hus, {len(signs)} stedsskilt, skog kartlagt på {share:.1%} av landet")
    return (
        dict(ground=ground, water=water, surf=surf, sub=sub, skin=skin, plant=plant, fall=fall, biome=biome),
        objs,
        signs,
        land,
        h,
    )


# ---------------------------------------------------------------- NBT
class I8(int):
    pass


class I16(int):
    pass


class I64(int):
    pass


class F32(float):
    pass


class LA(bytes):
    pass  # long-array, big endian


class IA(tuple):
    pass  # int-array


def tag(v):
    if isinstance(v, (bool, I8)):
        return 1, struct.pack(">b", v)
    if isinstance(v, I16):
        return 2, struct.pack(">h", v)
    if isinstance(v, I64):
        return 4, struct.pack(">q", v)
    if isinstance(v, int):
        return 3, struct.pack(">i", v)
    if isinstance(v, F32):
        return 5, struct.pack(">f", v)
    if isinstance(v, float):
        return 6, struct.pack(">d", v)
    if isinstance(v, str):
        e = v.encode("utf8")
        return 8, struct.pack(">H", len(e)) + e
    if isinstance(v, IA):
        return 11, struct.pack(f">i{len(v)}i", len(v), *v)
    if isinstance(v, LA):
        return 12, struct.pack(">i", len(v) // 8) + v
    if isinstance(v, dict):
        return 10, b"".join(named(k, x) for k, x in v.items()) + b"\0"
    if isinstance(v, (list, tuple)):
        t = [tag(x) for x in v]
        return 9, struct.pack(">bi", t[0][0] if t else 0, len(t)) + b"".join(x[1] for x in t)
    raise TypeError(type(v))


def named(k, v):
    t, d = tag(v)
    e = k.encode("utf8")
    return bytes([t]) + struct.pack(">H", len(e)) + e + d


def nbt(root):
    return b"\x0a\0\0" + tag(root)[1]


def pack_longs(idx, bits):
    per = 64 // bits
    n = -(-idx.size // per)
    a = np.zeros(n * per, np.uint64)
    a[: idx.size] = idx
    return LA(
        (a.reshape(n, per) << (np.arange(per, dtype=np.uint64) * np.uint64(bits)))
        .sum(1, dtype=np.uint64)
        .astype(">u8")
        .tobytes()
    )


PAL = [dict(Name=n, **({"Properties": p} if p else {})) for n, p in BLOCKS]


def states(sec):
    u = np.flatnonzero(np.bincount(sec, minlength=len(BLOCKS)))
    pal = {"palette": [PAL[i] for i in u]}
    if len(u) > 1:
        lut = np.zeros(len(BLOCKS), np.uint64)
        lut[u] = np.arange(len(u))
        pal["data"] = pack_longs(lut[sec], max(4, (len(u) - 1).bit_length()))
    return pal


def biomes(b4):
    u = np.unique(b4)
    pal = {"palette": [BIOMES[i] for i in u]}
    if len(u) > 1:
        pal["data"] = pack_longs(np.tile(np.searchsorted(u, b4).ravel(), 4), (len(u) - 1).bit_length())
    return pal


def write_region(job):
    tmp, out, rx, rz, miny, maxy, ox, oz = (*job, 0, 0)[:8]
    A = {
        k: np.load(f"{tmp}/{k}.npy", mmap_mode="r")[rz * 512 : rz * 512 + 512, rx * 512 : rx * 512 + 512]
        for k in ("ground", "water", "surf", "sub", "skin", "plant", "fall", "biome")
    }
    try:
        ob = np.load(f"{tmp}/obj_{rx}_{rz}.npy")
    except FileNotFoundError:
        ob = np.zeros((0, 4), np.int32)
    signs = [q for q in json.load(open(f"{tmp}/signs.json", encoding="utf8")) if q[0] >> 9 == rx and q[2] >> 9 == rz]
    ck = (ob[:, 2] >> 4 & 31) * 32 + (ob[:, 0] >> 4 & 31)
    o = np.argsort(ck, kind="stable")
    ob, ck = ob[o], ck[o]
    cut = np.searchsorted(ck, np.arange(1025))
    body, loc, sect = [], bytearray(8192), 2
    solid = [
        {"Y": I8(y), "block_states": states(np.full(4096, B["deepslate"] if y < 0 else B["stone"]))}
        for y in range(miny >> 4, maxy >> 4)
    ]
    now = int(time.time())
    for c in range(1024):
        cz, cx = divmod(c, 32)
        sl = np.s_[cz * 16 : cz * 16 + 16, cx * 16 : cx * 16 + 16]
        C = {k: v[sl].astype(np.int32) for k, v in A.items()}
        G, Wt = C["ground"], C["water"]
        O = ob[cut[c] : cut[c + 1]]
        O = O[(O[:, 1] > miny) & (O[:, 1] < maxy)]
        s0 = max(miny >> 4, int((G - C["skin"]).min()) - 1 >> 4)
        hi = max(G.max() + 1, (Wt + C["fall"]).max(), O[:, 1].max() if len(O) else -9999)
        s1 = min((maxy >> 4) - 1, int(hi) >> 4)
        Y = np.arange(s0 * 16, s1 * 16 + 16)[:, None, None]
        v = np.where(
            Y > G,
            0,
            np.where(
                Y == G, C["surf"], np.where(Y > G - C["skin"], C["sub"], np.where(Y < 0, B["deepslate"], B["stone"]))
            ),
        )
        v = np.where((Y > G) & (Y <= Wt), B["water"], v)
        v = np.where((Y > Wt) & (Y <= Wt + C["fall"]) & (C["fall"] > 0), B["water_fall"], v)
        pl = C["plant"]
        v = np.where((Y == G + 1) & (pl > 0) & ((v == 0) | (pl == B["seagrass"])), pl, v)
        if len(O):
            v[O[:, 1] - s0 * 16, O[:, 2] & 15, O[:, 0] & 15] = O[:, 3]
        secs = []
        bi = biomes(A["biome"][sl][2::4, 2::4])
        for sy in range(miny >> 4, maxy >> 4):
            if sy < s0:
                st = solid[sy - (miny >> 4)]["block_states"]
            elif sy <= s1:
                st = states(v[(sy - s0) * 16 : (sy - s0) * 16 + 16].ravel())
            else:
                st = {"palette": [PAL[0]]}
            if sy == miny >> 4:
                q = np.full(4096, B["deepslate"] if sy < 0 else B["stone"]) if sy < s0 else v[:16].ravel().copy()
                q[:256] = B["bedrock"]
                st = states(q)
            secs.append({"Y": I8(sy), "block_states": st, "biomes": bi})
        ents = []
        for x, y, z, nm, ex, sami in signs:
            if x >> 4 & 31 == cx and z >> 4 & 31 == cz:

                def side(nm):
                    L = [""]
                    for w in nm.split():
                        if L[-1] and len(L[-1]) + len(w) > 14:
                            L.append(w)
                        else:
                            L[-1] = (L[-1] + " " + w).strip()
                    return {
                        "messages": [json.dumps(t, ensure_ascii=False) for t in (L[:3] + [ex] + ["", "", ""])[:4]],
                        "color": "black",
                        "has_glowing_text": I8(0),
                    }

                ents.append(
                    {
                        "id": "minecraft:sign",
                        "x": x + ox * 512,
                        "y": y,
                        "z": z + oz * 512,
                        "keepPacked": I8(0),
                        "is_waxed": I8(1),
                        "front_text": side(nm),
                        "back_text": side(sami or nm),
                    }
                )
        root = {
            "DataVersion": DATAVERSION,
            "xPos": (rx + ox) * 32 + cx,
            "yPos": miny >> 4,
            "zPos": (rz + oz) * 32 + cz,
            "Status": "minecraft:full",
            "LastUpdate": I64(0),
            "InhabitedTime": I64(0),
            "sections": secs,
            "block_entities": ents,
            "block_ticks": [],
            "fluid_ticks": [],
            "PostProcessing": [[] for _ in range((maxy - miny) >> 4)],
            "Heightmaps": {},
            "structures": {"References": {}, "starts": {}},
        }
        d = zlib.compress(nbt(root), 5)
        d = struct.pack(">IB", len(d) + 1, 2) + d
        n = -(-len(d) // 4096)
        body.append(d.ljust(n * 4096, b"\0"))
        struct.pack_into(">I", loc, c * 4, sect << 8 | n)
        struct.pack_into(">I", loc, 4096 + c * 4, now)
        sect += n
    Path(f"{out}/r.{rx + ox}.{rz + oz}.mca").write_bytes(bytes(loc) + b"".join(body))
    return rx, rz


def level_dat(world, name, spawn, miny, maxy, edge, W, H, pack, packs=()):
    fy = SEA - edge
    layers = [
        {"block": "minecraft:bedrock", "height": 1},
        {"block": "minecraft:stone", "height": fy - miny - 1},
        {"block": "minecraft:gravel", "height": 1},
        {"block": "minecraft:water", "height": SEA - fy},
    ]
    dims = {
        "minecraft:overworld": {
            "type": "minecraft:overworld",
            "generator": {
                "type": "minecraft:flat",
                "settings": {
                    "layers": layers,
                    "biome": "minecraft:cold_ocean",
                    "features": I8(0),
                    "lakes": I8(0),
                    "structure_overrides": [],
                },
            },
        },
        "minecraft:the_nether": {
            "type": "minecraft:the_nether",
            "generator": {
                "type": "minecraft:noise",
                "settings": "minecraft:nether",
                "biome_source": {"type": "minecraft:multi_noise", "preset": "minecraft:nether"},
            },
        },
        "minecraft:the_end": {
            "type": "minecraft:the_end",
            "generator": {
                "type": "minecraft:noise",
                "settings": "minecraft:end",
                "biome_source": {"type": "minecraft:the_end"},
            },
        },
    }
    on = ["vanilla"] + (["file/oy_hoyde"] if pack else []) + [f"file/{q}" for q in packs]
    data = {
        "DataVersion": DATAVERSION,
        "version": 19133,
        "Version": {"Id": DATAVERSION, "Name": MCNAME, "Series": "main", "Snapshot": I8(0)},
        "LevelName": name,
        "GameType": 1,
        "allowCommands": I8(1),
        "Difficulty": I8(0),
        "DifficultyLocked": I8(0),
        "hardcore": I8(0),
        "initialized": I8(1),
        "SpawnX": spawn[0],
        "SpawnY": spawn[1],
        "SpawnZ": spawn[2],
        "SpawnAngle": F32(0),
        "Time": I64(0),
        "DayTime": I64(5000),
        "LastPlayed": I64(int(time.time() * 1000)),
        "raining": I8(0),
        "thundering": I8(0),
        "rainTime": 0,
        "thunderTime": 0,
        "clearWeatherTime": 240000,
        "WasModded": I8(0),
        "BorderCenterX": W / 2,
        "BorderCenterZ": H / 2,
        "BorderSize": 59999968.0,
        "BorderDamagePerBlock": 0.2,
        "BorderSafeZone": 5.0,
        "BorderWarningBlocks": 5.0,
        "BorderWarningTime": 15.0,
        "GameRules": {"doMobSpawning": "false", "spawnRadius": "0", "doWeatherCycle": "false", "randomTickSpeed": "3"},
        "DataPacks": {"Enabled": on, "Disabled": []},
        "WorldGenSettings": {"seed": I64(960), "generate_features": I8(0), "bonus_chest": I8(0), "dimensions": dims},
    }
    (world / "level.dat").write_bytes(gzip.compress(nbt({"Data": data})))
    if pack:
        p = world / "datapacks/oy_hoyde"
        (p / "data/minecraft/dimension_type").mkdir(parents=True)
        (p / "pack.mcmeta").write_text(
            json.dumps({"pack": {"pack_format": 48, "description": "Utvidet byggehøyde"}}, ensure_ascii=False),
            encoding="utf8",
        )
        (p / "data/minecraft/dimension_type/overworld.json").write_text(
            json.dumps(
                dict(
                    ultrawarm=False,
                    natural=True,
                    piglin_safe=False,
                    respawn_anchor_works=False,
                    bed_works=True,
                    has_raids=True,
                    has_skylight=True,
                    has_ceiling=False,
                    coordinate_scale=1.0,
                    ambient_light=0.0,
                    logical_height=maxy - miny,
                    effects="minecraft:overworld",
                    infiniburn="#minecraft:infiniburn_overworld",
                    min_y=miny,
                    height=maxy - miny,
                    monster_spawn_light_level={"type": "minecraft:uniform", "min_inclusive": 0, "max_inclusive": 7},
                    monster_spawn_block_light_limit=0,
                ),
                indent=1,
            ),
            encoding="utf8",
        )


def kildehash(filer=None, param=None):
    """Kort hash av kildefilene og parameterne. Samme hash gir samme verden."""
    import hashlib

    h = hashlib.sha256()
    rot = Path(__file__).parent
    for f in sorted(filer or [p.name for p in rot.glob("*.py")]):
        h.update(f.encode() + (rot / f).read_bytes())
    h.update(repr(param).encode())
    return h.hexdigest()[:12]


def manifest(world, g, spawn, extra=None):
    """verden.json: hvor verdenen ligger på kloden, og hva den er bygget av. Brukes av gps.py og kartet."""
    kode = kildehash()
    d = dict(
        navn=ISLE["navn"],
        meter_per_blokk=g.s,
        projeksjon=LOCAL,
        nordvest=[g.w, g.n],
        storrelse=[g.W, g.H],
        havnivaa_y=SEA,
        start=list(spawn),
        minecraft=MCNAME,
        bygget=time.strftime("%Y-%m-%d"),
        generator=kode,
        kilder={"terreng og overflate": WCS_DTM, "dybder": WCS_SEA, "bilde": EOX, "stedsnavn": NAVN},
        **(extra or {}),
    )
    (Path(world) / "verden.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf8")


def preview(L, objs, path):
    from PIL import Image

    H, W = L["ground"].shape
    img = np.empty((H, W, 3), np.uint8)
    o = objs[~np.isin(objs[:, 3], [B["kelp"], B["kelp_plant"]])]
    o = o[np.argsort(o[:, 1], kind="stable")]
    for z in range(0, H, 512):
        a, b = max(0, z - 1), min(H, z + 513)
        g, w = L["ground"][a:b].astype(np.float32), L["water"][a:b]
        c = CMAP[L["surf"][a:b]]
        wet = w > g
        dep = np.clip((w - g) / 60, 0, 1)[..., None]
        c = np.where(wet[..., None], np.float32([70, 125, 165]) * (1 - dep) + np.float32([18, 38, 80]) * dep, c)
        m = (o[:, 2] >= a) & (o[:, 2] < b)
        c[o[m, 2] - a, o[m, 0]] = CMAP[o[m, 3]]
        gz, gx = np.gradient(np.where(wet, w, g))
        sh = np.clip(1 + 0.45 * (gx + gz) / np.sqrt(1 + gx * gx + gz * gz), 0.45, 1.45)
        img[z : min(H, z + 512)] = np.clip(c * sh[..., None], 0, 255).astype(np.uint8)[z - a : z - a + min(512, H - z)]
    full = Image.fromarray(img)
    im = full
    if max(im.size) > 4000:
        im = im.resize([round(v * 4000 / max(im.size)) for v in im.size], Image.LANCZOS)
    im.save(path)
    return full


def panorama(top, img, path, eye, look, up=1.0, W=1920, Hh=900, fov=58, far=9000):
    """Tegner øya i perspektiv fra eye = (x, z, y) mot look = (x, z, y). Søyle for søyle, nærmest først."""
    from PIL import Image

    ex, ez, ey = eye
    yaw = math.atan2(look[1] - ez, look[0] - ex)
    f = W / 2 / math.tan(math.radians(fov / 2))
    hor = Hh * 0.5 + f * (look[2] - ey) / math.hypot(look[0] - ex, look[1] - ez)
    v = np.linspace(0, 1, Hh)[:, None]
    sky = np.float32([120, 165, 220]) * (1 - v) + np.float32([214, 228, 240]) * v
    out = np.repeat(sky[:, None], W, 1).astype(np.float32)
    sea = np.float32([52, 100, 145])
    haze = np.float32([205, 220, 235])
    img = np.where((top <= SEA)[..., None], sea.astype(np.uint8), img)
    ybuf = np.full(W, Hh, np.int32)
    rows = np.arange(Hh)[:, None]
    sx = (np.arange(W) - W / 2) / f
    dx, dz = math.cos(yaw) - sx * math.sin(yaw), math.sin(yaw) + sx * math.cos(yaw)
    d = 20.0
    while d < far:
        x, z = (ex + dx * d).astype(int), (ez + dz * d).astype(int)
        ok = (x >= 0) & (z >= 0) & (x < top.shape[1]) & (z < top.shape[0])
        y = np.full(W, SEA + 1.0)
        c = np.repeat(sea[None], W, 0)
        y[ok] = top[z[ok], x[ok]]
        c[ok] = img[z[ok], x[ok]]
        k = min(1, d / far) ** 1.4 * 0.75
        c = c * (1 - k) + haze * k
        s = np.clip(hor + (ey - y * up) * f / d, 0, Hh).astype(np.int32)
        q = np.flatnonzero(s < ybuf)
        if q.size:
            lo = s[q].min()
            m = (rows[lo:] >= s[q]) & (rows[lo:] < ybuf[q])
            rr, cc = np.nonzero(m)
            out[rr + lo, q[cc]] = c[q[cc]]
            ybuf[q] = s[q]
        d += max(0.7, d * 0.0016)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(path, quality=90)


# ---------------------------------------------------------------- hovedløp
def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="minecraft-worlds bygg", description="Bygger en norsk øy som Minecraft-verden (Java Edition)."
    )
    ap.add_argument("oy", choices=sorted(ISLES), help="hvilken øy")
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
    a = ap.parse_args(argv)
    use(a.oy)
    a.hoydefaktor = 1.0
    s = a.skala
    cache = Path(a.cache) / a.oy
    cache.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(960)
    if s < 1:
        sys.exit("Skala under 1 m per blokk gir ikke mer detalj enn høydemodellen har.")

    log("Veier, bygninger og arealdekke fra Kartverket")
    kart = None
    try:
        from . import kartdata

        kart = kartdata.Kart(cache.parent / "geonorge", ISLE["kommuner"], LOCAL)
        osm = Osm({"elements": []})
    except Exception as ex:
        log(f"  uten Geonorge ({str(ex)[:120]}), prøver OpenStreetMap")
        try:
            osm = Osm(fetch_osm(cache))
        except Exception as ex:
            log(f"  uten OpenStreetMap: {str(ex)[:160]}")
            osm = Osm({"elements": []})
    T = to_local()
    w, s_, e, n = SEARCH
    xs, ys = T.transform([w, e, w, e], [s_, s_, n, n])
    c = 50.0
    cg = Grid(min(xs), max(ys), int((max(xs) - min(xs)) / c), int((max(ys) - min(ys)) / c), c)
    log("Oversikt fra høydemodellen")
    cl = overview(cg, cache) > 0.3
    isl = main_island(cl, cg)
    km2 = isl.sum() * c * c / 1e6
    log(f"Fant øya: ca. {km2:.0f} km²")
    if not ISLE["areal"][0] < km2 < ISLE["areal"][1]:
        sys.exit(
            f"Stopper: øya skal være {ISLE['areal']} km², men høydemodellen ga {km2:.0f}. Slett cache-mappen og prøv igjen."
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
    g = Grid((box[0] + box[2]) / 2 - W * s / 2, (box[1] + box[3]) / 2 + H * s / 2, W, H, s)
    log(f"Verden: {W} x {H} blokker, 1:{s:g}")
    if W * H > 2e8:
        sys.exit("For stort for minnet. Bruk --skala 2 for hele øya, eller 1:1 med --utsnitt.")
    near = near_grid(cl if a.naboland else isl, g, cg, 400)
    dem, chm, frac, flat, roofs = load_terrain(
        g, cache, [f for p in a.dem for f in (glob.glob(p) or [p])] if a.dem else None, near
    )
    if kart:
        roofs, osm.hustype = kartdata.bygninger(roofs, kart.felt(osm, g))
    fjern = overrides(osm, Path(__file__).parents[2] / "rettelser" / f"{a.oy}.geojson")
    hustype = getattr(osm, "hustype", [0] * len(roofs))
    behold = [i for i, p in enumerate(roofs) if not any(q.intersects(p) for q in fjern)]
    roofs, hustype = [roofs[i] for i in behold], [hustype[i] for i in behold]
    if roofs:  # registrerte hus beholdes, laserdata fyller på med resten
        from shapely.strtree import STRtree

        kjent = osm.poly.get("building", [])
        tre = STRtree(kjent) if kjent else None
        ny = [i for i, p in enumerate(roofs) if tre is None or not len(tre.query(p, "intersects"))]
        osm.poly["building"] = kjent + [roofs[i] for i in ny]
        osm.hustype = [0] * len(kjent) + [hustype[i] for i in ny]
    try:
        sea = load_sea(g, cache)
    except Exception as ex:
        log(f"Uten dybdedata ({ex}); bruker avstand fra land.")
        sea = np.full(g.shape, np.nan, np.float32)
    rgb = load_rgb(g, cache, a.bildelag, a.ortofoto, near)
    D = dict(dem=dem, chm=chm, frac=frac, flat=flat, sea=sea.astype(np.float16), rgb=compact_rgb(rgb))
    del dem, chm, frac, flat, sea, rgb
    try:
        osm.pts += fetch_names(g, cache)
    except Exception as ex:
        log(f"Uten stedsnavn: {ex}")
    a.kantdyp = 30 * s if s >= 2 else 60
    L, objs, signs, land, h = build(g, osm, D, isl, other, cg, a, rng)

    ylo, hi = int(L["ground"].min()), max(int(L["ground"].max()), int(objs[:, 1].max()) if len(objs) else 0)
    pack = ylo < -62 or hi > 316
    miny, maxy = (
        (min(-64, (ylo - 4) // 16 * 16), min(2032, max(320, (hi + 48) // 16 * 16 + 16))) if pack else (-64, 320)
    )
    log(
        f"Høyder i spillet: y {ylo} til {hi}"
        + (f", utvidet byggehøyde {miny}..{maxy} (spill i {MCNAME})" if pack else ", vanlig byggehøyde")
    )

    folder = f"{ISLE['mappe']}_1-{s:g}" + ("_utsnitt" if a.utsnitt else "")
    world = Path(a.ut) / folder
    ferdig = world
    Path(a.ut).mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="_bygg_", dir=a.ut))
    world = tmp / folder
    (world / "region").mkdir(parents=True)  # egen mappe per bygg
    for k, v in L.items():
        np.save(tmp / f"{k}.npy", v)
    json.dump(signs, open(tmp / "signs.json", "w", encoding="utf8"))
    objs = objs[(objs[:, 0] >= 0) & (objs[:, 2] >= 0) & (objs[:, 0] < W) & (objs[:, 2] < H)]
    rk = (objs[:, 2] >> 9) * (W // 512) + (objs[:, 0] >> 9)
    o = np.argsort(rk, kind="stable")
    so, rk = objs[o], rk[o]
    for r in np.unique(rk):
        z, x = divmod(int(r), W // 512)
        np.save(tmp / f"obj_{x}_{z}.npy", so[np.searchsorted(rk, r) : np.searchsorted(rk, r, "right")])
    jobs = [(str(tmp), str(world / "region"), x, z, miny, maxy) for z in range(H // 512) for x in range(W // 512)]
    log(f"Skriver {len(jobs)} regioner med {a.prosesser} prosesser")
    with ProcessPoolExecutor(a.prosesser) as ex:
        for i, _ in enumerate(ex.map(write_region, jobs), 1):
            if i % 10 == 0 or i == len(jobs):
                log(f"  {i}/{len(jobs)}")

    la, lo_ = map(float, a.spawn.split(",")) if a.spawn else (la, lo) if a.utsnitt else SPAWN[1:]
    cx, cz = (int(v) for v in g.cell(*T.transform(lo_, la)))
    ok = land & (L["water"] <= L["ground"]) & (L["surf"] != B["cobblestone"])
    z, x = np.nonzero(ok)
    i = np.argmin((z - cz) ** 2 + (x - cx) ** 2)
    sx, sz = int(x[i]), int(z[i])
    col = objs[(objs[:, 0] == sx) & (objs[:, 2] == sz), 1]
    sy = max(int(L["ground"][sz, sx]), int(col.max()) if len(col) else -999) + 1
    level_dat(
        world,
        f"{ISLE['navn']} 1:{s:g}",
        (sx, sy, sz),
        miny,
        maxy,
        min(round(a.kantdyp / s), SEA - miny - 3),
        W,
        H,
        pack,
    )
    manifest(world, g, (sx, sy, sz))
    full = preview(L, objs, Path(a.ut) / f"{folder}_kart.png")
    q = min(full.size)
    full.crop(((full.width - q) // 2, (full.height - q) // 2, (full.width + q) // 2, (full.height + q) // 2)).resize(
        (64, 64)
    ).save(world / "icon.png")
    if a.panorama:
        ex, ez, ey, lx, lz, ly = map(float, a.panorama.split(","))
        arr = np.asarray(full)
        tt = np.maximum(L["ground"], L["water"])
        panorama(tt, arr, Path(a.ut) / f"{folder}_panorama.jpg", (ex * W, ez * H, ey), (lx * W, lz * H, ly))
    (world / "KILDER.txt").write_text(
        f"{ISLE['navn']} 1:{s:g}. {W} x {H} blokker. Nord er opp (negativ Z).\n\nTerreng, kyst, vann, trær, hus, {'veier, ' if kart else ''}stedsnavn: © Kartverket, CC BY 4.0\nBilde: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data), lag {a.bildelag}\n"
        "Dybder: EMODnet Bathymetry Consortium, CC BY 4.0. Ikke for navigasjon.\n"
        + ("Veier, navn m.m.: © OpenStreetMap-bidragsytere, ODbL\n" if osm.line and not kart else "")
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


if __name__ == "__main__":
    main()
