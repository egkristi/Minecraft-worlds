"""Raske tester av enkeltdeler, uten nett.   python tests/test_deler.py"""
import gzip, json, struct, sys, tempfile, zlib
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bygg_oy as M
import gps, pakk_smaa


def test_gps_fram_og_tilbake():
    g = M.Grid(-14336, 10240, 7168, 5120, 4.0); d = Path(tempfile.mkdtemp()); M.manifest(d, g, (0, 0, 0)); v = gps.Verden(d); lat, lon = v.til_gps(*v.til_blokk(70.3415, 22.8356)); assert abs(lat - 70.3415) < 5e-5 and abs(lon - 22.8356) < 1.5e-4


def test_stoy_passer_i_skjoten():
    a, b = M.Grid(0, 0, 300, 300, 4.0), M.Grid(800, -400, 300, 300, 4.0); assert np.array_equal(M.stoy(a, 24, 2)[100:, 200:], M.stoy(b, 24, 2)[:200, :100])


def test_avstand_ser_smaa_holmer():
    m = np.zeros((4100, 4100), bool); m[2001, 2003] = True; d = M.dist_to(m); assert d[2001, 2003] == 0 and d[2001, 2013] == 10 and abs(d[2001, 3003] - 1000) < 6


def test_pakking_leser_alle_formater():
    for kind, fn in ((1, gzip.compress), (2, zlib.compress), (3, bytes)):
        c = fn(b"chunk" * 50); c = struct.pack(">IB", len(c) + 1, kind) + c; h = bytearray(8192); struct.pack_into(">I", h, 0, 2 << 8 | 1); f = Path(tempfile.mkdtemp()) / "r.mca"; f.write_bytes(bytes(h) + c.ljust(4096, b"\0"))
        b = pakk_smaa.unpacked(f); n, k = struct.unpack(">IB", b[8192:8197]); assert k == 3 and b[8197:8196 + n] == b"chunk" * 50


def test_rettelser():
    f = Path(tempfile.mkdtemp()) / "x.geojson"; ring = [[22.8, 70.3], [22.81, 70.3], [22.81, 70.31], [22.8, 70.3]]; F = lambda t, g, c, **p: {"type": "Feature", "properties": {"type": t, **p}, "geometry": {"type": g, "coordinates": c}}
    f.write_text(json.dumps({"features": [F("hus", "Polygon", [ring]), F("fjern_hus", "Polygon", [ring]), F("veg", "LineString", ring[:2]), F("skilt", "Point", ring[0], navn="Prøve")]})); o = M.Osm({"elements": []})
    assert len(M.overrides(o, f)) == 1 and len(o.poly["building"]) == 1 and len(o.line) == 1 and o.pts[0][2]["name"] == "Prøve"


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"): v(); print("ok ", k)
