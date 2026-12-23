"""Kjører generatoren mot falske karttjenester og kontrollerer den ferdige verdenen.

Øya her er oppdiktet: formen er kjent, så høydene er kjent. Veier, hus, vann og skog er også oppdiktet, i samme form som
OpenStreetMap gir dem. Nettet er sperret.   python tests/test_syntetisk.py
"""

import atexit, sys, io, json, shutil, struct, tempfile, zlib, urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from minecraft_worlds import bygg_oy as M, fasit  # før numpy
import uten_nett
import numpy as np
from pyproj import Transformer
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from PIL import Image

inv = Transformer.from_crs(M.LOCAL, "EPSG:4326", always_xy=True)
fwd = lambda c: Transformer.from_crs(c, M.LOCAL, always_xy=True)


def R(th):
    return 1 + 0.10 * np.sin(3 * th + 1) + 0.06 * np.sin(7 * th)


AX, AY = 12200, 6000


def rr(x, y):
    return np.hypot(x / AX, y / AY) / R(np.arctan2(y / AY, x / AX))


def height(x, y):
    r = rr(x, y)
    return np.where(
        r < 1, np.clip(960 * (1 - r**2.2) * (0.62 + 0.38 * np.cos(x / 900) * np.cos(y / 800)), 1.2, None), 0
    )


def tif(a, tr, crs):
    with MemoryFile() as m:
        with m.open(
            driver="GTiff", height=a.shape[0], width=a.shape[1], count=1, dtype="float32", crs=crs, transform=tr
        ) as d:
            d.write(a.astype("float32"), 1)
        return m.read()


def ll(x, y):
    lo, la = inv.transform(x, y)
    return [dict(lon=float(a), lat=float(b)) for a, b in zip(np.atleast_1d(lo), np.atleast_1d(la))]


calls, HUSK = [], {}


def firkant(x, y, b, h):
    return ll(np.array([x - b, x + b, x + b, x - b, x - b]), np.array([y - h, y - h, y + h, y + h, y - h]))


def navn():
    """Tre oppdiktede stedsnavn, ett av dem med samisk navn."""
    N = lambda nr, kind, x, y, *n: dict(
        stedsnummer=nr,
        stedstatus="aktiv",
        navneobjekttype=kind,
        representasjonspunkt=dict(zip(("øst", "nord"), (float(v) for v in inv.transform(x, y)))),
        stedsnavn=[dict(navnestatus="hovednavn", skrivemåte=s, språk=sp, skrivemåtestatus="godkjent") for s, sp in n],
    )
    v = [
        N(1, "Fjell", 3000, 500, ("Testfjellet", "Norsk")),
        N(2, "Grend", -4100, -1450, ("Testbygda", "Norsk"), ("Geahččalangili", "Nordsamisk")),
        N(3, "Vann", -6500, 300, ("Testvannet", "Norsk")),
    ]
    return json.dumps(dict(metadata=dict(totaltAntallTreff=len(v)), navn=v)).encode()


def over(X, Y, h):
    """Det laseren treffer over bakken: skog, og noen flate tak som ikke står i kartet."""
    # Kronene er flate med mye støy. Hellende flater blir tatt for tak selv om de er ujevne (se plane_rms), og da får skogen tusenvis av hus
    r = np.hypot((X % 16) - 8, (Y % 16) - 8)
    stoy = np.modf(np.abs(np.sin(np.floor(X) * 12.9898 + np.floor(Y) * 78.233)) * 437.5)[0] - 0.5
    a = np.where(
        (np.abs(X - 4200) < 900) & (np.abs(Y + 2400) < 500) & (r < 5.5),
        5 + 4 * np.abs(np.sin(X // 16 * 7 + Y // 16 * 13)) + 3 * stoy,
        0,
    )
    for i in range(6):
        a = np.where((np.abs(X + 3900 - i * 80) < 7) & (np.abs(Y + 1750) < 5), 5, a)
    return np.where(h > 0, a, 0)


def osm():
    """Oppdiktede kartdata, ett eller flere av hvert slag koden kan lese."""
    W = lambda t, g: dict(type="way", tags=t, geometry=g)
    L = lambda *p: ll(np.array([q[0] for q in p], float), np.array([q[1] for q in p], float))
    E = [
        W({"highway": "primary"}, L((-7000, -900), (-4000, -1500), (-1500, -1300), (2500, -2200))),
        W({"highway": "track"}, L((-4000, -1500), (-4200, 900))),
        W({"highway": "path"}, L((2500, -2200), (3500, 900), (5200, 1800))),
        W({"waterway": "stream"}, L((3000, 1500), (3400, 3600))),
        W({"waterway": "river"}, L((-3000, 800), (-3600, 4200))),
        W({"natural": "water"}, firkant(-6500, 300, 160, 90)),
        W({"natural": "wetland"}, firkant(-5200, -2300, 300, 200)),
        W({"landuse": "forest"}, firkant(4200, -2400, 900, 500)),
        W({"natural": "bare_rock"}, firkant(800, 2600, 300, 300)),
        W({"man_made": "pier"}, L((-9500, -3300), (-10400, -4300))),
        W({"man_made": "breakwater"}, L((9200, -3300), (10300, -4200))),
    ]
    E += [W({"building": "yes"}, firkant(-4000 + i * 60, -1580, 6, 5)) for i in range(12)] + [
        W({"building": "yes"}, firkant(2550, -2300, 22, 14))
    ]
    E += [
        dict(
            type="relation",
            tags={"natural": "wood"},
            members=[
                dict(type="way", role="outer", geometry=firkant(-1500, -3000, 900, 600)),
                dict(type="way", role="inner", geometry=firkant(-1500, -3000, 250, 200)),
            ],
        ),
        dict(type="node", tags={"place": "hamlet", "name": "Prøvebygda"}, **ll(-4000, -1500)[0]),
        dict(type="node", tags={"natural": "peak", "name": "Prøvetinden"}, **ll(500, 400)[0]),
    ]
    return json.dumps(dict(elements=E)).encode()


def http(u, data=None, *a, **k):
    calls.append(u)
    if "interpreter" in u:
        return osm()
    if "stedsnavn" in u:
        return navn()
    if "eox" in u:
        z, y, x = [int(v) for v in u[:-4].split("/")[-3:]]
        S = 20037508.342789244
        ts = 2 * S / 2**z
        c = (np.arange(256) + 0.5) * ts / 256
        X, Y = fwd("EPSG:3857").transform(*np.meshgrid(x * ts - S + c, S - y * ts - c))
        h = height(X, Y)
        v = np.clip(1 - h / 450 + 0.2 * np.sin(X / 170) * np.sin(Y / 210), 0, 1)[..., None]
        im = np.array([70, 95, 45]) * v + np.array([118, 112, 108]) * (1 - v)
        im[h <= 0] = [12, 28, 48]
        im[h > 850] = [245, 246, 250]
        b = io.BytesIO()
        Image.fromarray(im.astype("uint8")).save(b, "JPEG", quality=92)
        return b.getvalue()
    p = urllib.parse.parse_qsl(u.split("?")[1])
    q = dict(p)
    if "geonorge" in u:
        b = [float(v) for v in q["bbox"].split(",")]
    else:
        s = {v.split("(")[0]: [float(n) for n in v.split("(")[1][:-1].split(",")] for k, v in p if k == "subset"}
        b = [s["Long"][0], s["Lat"][0], s["Long"][1], s["Lat"][1]]
        q["crs"] = "EPSG:4326"
    if "geonorge" in u:
        w, h = int(q["width"]), int(q["height"])
        assert w <= 2160 and h <= 2160
        rx, ry = (b[2] - b[0]) / w, (b[3] - b[1]) / h
    else:
        rx = ry = 1 / 960
        w, h = int((b[2] - b[0]) / rx), int((b[3] - b[1]) / ry)
    k = (tuple(b), w)
    X, Y, a = HUSK.pop(k, (None,) * 3)  # samme rute spørres det etter to ganger, først terrenget og så overflaten
    if a is None:
        X, Y = fwd(q["crs"]).transform(*np.meshgrid(b[0] + (np.arange(w) + 0.5) * rx, b[3] - (np.arange(h) + 0.5) * ry))
        a = height(X, Y) if "geonorge" in u else np.where(rr(X, Y) < 1, 50, -np.clip((rr(X, Y) - 1) * 2500, 5, 460))
    if "dom" in u:
        a = a + over(X, Y, a)
    elif "geonorge" in u and rx < 2:
        HUSK[k] = (X, Y, a)
    return tif(a, from_origin(b[0], b[3], rx, ry), q["crs"])


M.http = http


def solid(region, x, z):
    """Høyeste terrengblokk i en søyle, pakket ut uavhengig av skrivekoden."""
    import nbtlib

    b = region.read_bytes()
    i = ((z >> 4 & 31) * 32 + (x >> 4 & 31)) * 4
    p = (struct.unpack(">I", b[i : i + 4])[0] >> 8) * 4096
    n = struct.unpack(">I", b[p : p + 4])[0]
    c = nbtlib.File.parse(io.BytesIO(zlib.decompress(b[p + 5 : p + 4 + n])))
    best = -999
    skip = {"air", "water", "short_grass", "fern", "birch_leaves", "birch_log", "oak_sign"}
    for s in c["sections"]:
        P = [str(q["Name"])[10:] for q in s["block_states"]["palette"]]
        bits = max(4, (len(P) - 1).bit_length())
        per = 64 // bits
        D = s["block_states"].get("data")
        for y in range(16):
            k = y * 256 + (z & 15) * 16 + (x & 15)
            v = P[0] if D is None else P[int(D[k // per]) % (1 << 64) >> k % per * bits & (1 << bits) - 1]
            if v not in skip:
                best = max(best, int(s["Y"]) * 16 + y)
    return best


NY = "--ny-fasit" in sys.argv


def main():
    aapne = uten_nett.sperr()
    tmp = Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, tmp, ignore_errors=True)
    G = []
    init = M.Grid.__init__  # uten nett svarer ikke Geonorge, og koden bruker OpenStreetMap
    M.Grid.__init__ = lambda self, *a: (init(self, *a), G.append(self))[0]
    M.main(["stjernoya", "--ut", str(tmp / "ut"), "--cache", str(tmp / "cache"), "--prosesser", "2"])
    g = G[-1]
    aapne()
    rng = np.random.default_rng(1)
    err = []
    while len(err) < 150:
        x, z = int(rng.integers(g.W)), int(rng.integers(g.H))
        h = float(height(g.w + (x + 0.5) * g.s, g.n - (z + 0.5) * g.s))
        if h > 5:
            err.append(solid(tmp / f"ut/Stjernoya_1-4/region/r.{x >> 9}.{z >> 9}.mca", x, z) - M.SEA - h / g.s)
    e = np.abs(err)
    print(f"høydeavvik i blokker: median {np.median(e):.2f}, 95 % {np.percentile(e, 95):.2f}, maks {e.max():.2f}")
    assert np.percentile(e, 95) <= 1.0, "terrenget treffer ikke fasiten"
    verden, f = tmp / "ut/Stjernoya_1-4", Path(__file__).parent / "fasit/syntetisk.json.gz"
    if NY:
        fasit.skriv(fasit.avtrykk(verden), f)
        print("Ny fasit:", f)
        return
    ulike = fasit.forskjeller(fasit.les(f), fasit.avtrykk(verden))
    print(fasit.rapport(verden, ulike))
    assert not ulike


if __name__ == "__main__":
    main()
