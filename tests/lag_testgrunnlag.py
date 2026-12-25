# SPDX-License-Identifier: Apache-2.0
"""Lager det frosne testgrunnlaget: kartdata for et lite område ved Pollen, klippet ut av en vanlig cache.

    python tests/lag_testgrunnlag.py cache testgrunnlag.zip

Resultatet er bygget opp som den gamle cachen, med én mappe per verden, så testene også viser at den tas inn uten ny nedlasting. Alt utenfor utsnittet er
satt til null eller tatt bort. Lages sjelden: når den endres, må fasiten for Pollen lages på nytt, og endringen forklares.
"""

import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer

from minecraft_worlds import bygger, bygging
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.valg import nett

OY, KOMMUNE, LAT, LON, RADIUS, HALV = (
    "stjernoya",
    "5601",
    70.3415,
    22.8356,
    1000,
    1024,
)  # et utsnitt med radius 1000 m blir 512 blokker, altså 1024 m til hver side
HENTET = "2026-12-23"
KILDER = """Frosset testgrunnlag for Minecraft-worlds, et område på to ganger to kilometer ved Pollen på Stjernøya.
Klippet ut og pakket på nytt. Brukes bare til å kontrollere at koden bygger det samme som før.

Terreng, overflate, arealdekke, veier, bygninger og stedsnavn: © Kartverket, CC BY 4.0
Bilde: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017), CC BY 4.0
Dybder: EMODnet Bathymetry Consortium, CC BY 4.0. Ikke for navigasjon.
"""


def ramme():
    """Utsnittet med marg i EPSG:25833, som alle de norske kildene bruker."""
    x, y = Transformer.from_crs("EPSG:4326", "EPSG:25833", always_xy=True).transform(LON, LAT)
    r = HALV * 1.13 + 100
    return x - r, y - r, x + r, y + r  # 1,13: utsnittet ligger på skrå i denne projeksjonen


def klipp_raster(kilde, ut, r=None):
    """Samme rutenett og samme verdier innenfor r. Resten er null, og pakkes til nesten ingenting.

    Uten r er det oversikten i 25 m. Den brukes bare til å skille land fra sjø ved 0,3 m, så alt over 10 m settes til 10."""
    with rasterio.open(kilde) as d:
        a, prof = d.read(1), d.profile
        tr = d.transform
    if r:
        x = tr.c + (np.arange(a.shape[1]) + 0.5) * tr.a
        y = tr.f + (np.arange(a.shape[0]) + 0.5) * tr.e
        inne = ((y > r[1]) & (y < r[3]))[:, None] & ((x > r[0]) & (x < r[2]))[None]
        if not inne.any():
            return False
        a = np.where(inne, a, 0).astype(a.dtype)
    else:
        a = np.minimum(a, 10).round(2).astype(a.dtype)
    prof = dict(
        driver="GTiff",
        width=a.shape[1],
        height=a.shape[0],
        count=1,
        dtype=a.dtype,
        crs=prof["crs"],
        transform=tr,
        nodata=prof.get("nodata"),
        compress="deflate",
        predictor=3,
        zlevel=9,
        tiled=True,
    )
    ut.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(ut, "w", **prof) as d:
        d.write(a, 1)
    return True


def klipp_gml(kilde, ut, r):
    """Beholder objektene som berører r. Objekter uten geometri tas bort."""
    b = kilde.read_text(encoding="utf8")
    m0 = re.search(r"<((?:gml|wfs):(?:featureMember|member))>", b)[1]
    biter = re.split(f"(?=<{m0}>)", b)
    n = 0
    ut_ = [biter[0]]
    for k in biter[1:]:
        slutt = k.index(f"</{m0}>") + len(m0) + 3
        obj, hale = k[:slutt], k[slutt:]
        xs, ys = [], []
        for m in re.finditer(r"<gml:(posList|pos)([^>]*)>([^<]+)<", obj):
            foran = obj[: m.start()]
            d = re.search(r'srsDimension="(\d)"', m[2]) or list(re.finditer(r'srsDimension="(\d)"', foran))[-1:] or None
            dim = int((d[0] if isinstance(d, list) else d)[1]) if d else 2
            v = [float(q) for q in m[3].split()]
            xs += v[0::dim]
            ys += v[1::dim]
        if xs and min(xs) < r[2] and max(xs) > r[0] and min(ys) < r[3] and max(ys) > r[1]:
            ut_.append(obj)
            n += 1
        if hale.strip():
            ut_.append(hale)
    ut.parent.mkdir(parents=True, exist_ok=True)
    ut.write_text("\n".join(ut_), encoding="utf8")
    return n, len(biter) - 1


def filer_i_bruk(cache, *utsnitt):
    """(kilde, navnet på filen, stien) for alt utsnittene trenger. Henter det som mangler i cachen."""
    ut = {}
    for arg in utsnitt:
        a = bygging.argumenter().parse_args([OY, *arg, "--cache", str(cache)])
        o = bygging.les_stedet(a)
        rot = Cache(cache, nett(o), bare_mangler=True)
        assert not bygger.hent(a, o, rot), "noe kunne ikke hentes"
        ut |= {(d.kilde, d.navn, n): p for d in rot.brukt.values() for n, p in rot.lager.stier(d).items()}
    return ut


def main():
    cache, zipfil = Path(sys.argv[1]), Path(sys.argv[2])
    r = ramme()
    brukt = filer_i_bruk(
        cache, ["--utsnitt", f"{LAT},{LON},{RADIUS}"], ["--skala", "1", "--utsnitt", f"{LAT},{LON},{RADIUS // 2}"]
    )
    with tempfile.TemporaryDirectory() as t:
        ut = Path(t) / "testgrunnlag"
        for (_, del_, navn), p in sorted(brukt.items()):
            kommune = del_.endswith(f"_{KOMMUNE}")
            q = ut / ("geonorge" if kommune else OY) / (f"{del_}/{navn}" if kommune else navn)
            q.parent.mkdir(parents=True, exist_ok=True)
            if navn.startswith(("dtm_1m", "dom_1m")):
                klipp_raster(p, q, r)
            elif navn.startswith("dtm_25m"):
                klipp_raster(p, q)
            elif navn.endswith(".gml"):
                print(navn, *klipp_gml(p, q, r))
            elif not kommune:
                q.write_bytes(p.read_bytes())
            if kommune:
                (q.parent / "ferdig").write_text(json.dumps({"epsg": "25833", "hentet": HENTET, "filer": []}))
        (ut / "KILDER.txt").write_text(KILDER, encoding="utf8")
        with zipfile.ZipFile(zipfil, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for p in sorted(q for q in ut.rglob("*") if q.is_file()):
                z.writestr(
                    zipfile.ZipInfo(p.relative_to(ut).as_posix(), (2026, 12, 23, 12, 0, 0)),
                    p.read_bytes(),
                    zipfile.ZIP_DEFLATED,
                    9,
                )
                print(f"{p.stat().st_size / 1e6:8.2f} MB  {p.relative_to(ut)}")
    b = zipfil.read_bytes()
    print(json.dumps(dict(fil=zipfil.name, byte=len(b), sha256=hashlib.sha256(b).hexdigest()), indent=1))


if __name__ == "__main__":
    main()
