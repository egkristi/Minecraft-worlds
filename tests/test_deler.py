"""Raske tester av enkeltdeler, uten nett.   python tests/test_deler.py"""

import gzip, json, struct, sys, tempfile, zlib
from pathlib import Path
from minecraft_worlds import bygg_oy as M, gps, kartdata, pakk_smaa, plasser_liv, ruter  # før numpy
import numpy as np


def test_gps_fram_og_tilbake():
    g = M.Grid(-14336, 10240, 7168, 5120, 4.0)
    d = Path(tempfile.mkdtemp())
    M.manifest(d, g, (0, 0, 0))
    v = gps.Verden(d)
    lat, lon = v.til_gps(*v.til_blokk(70.3415, 22.8356))
    assert abs(lat - 70.3415) < 5e-5 and abs(lon - 22.8356) < 1.5e-4


def test_stoy_passer_i_skjoten():
    a, b = M.Grid(0, 0, 300, 300, 4.0), M.Grid(800, -400, 300, 300, 4.0)
    assert np.array_equal(M.stoy(a, 24, 2)[100:, 200:], M.stoy(b, 24, 2)[:200, :100])


def test_avstand_ser_smaa_holmer():
    m = np.zeros((4100, 4100), bool)
    m[2001, 2003] = True
    d = M.dist_to(m)
    assert d[2001, 2003] == 0 and d[2001, 2013] == 10 and abs(d[2001, 3003] - 1000) < 6


def test_pakking_leser_alle_formater():
    for kind, fn in ((1, gzip.compress), (2, zlib.compress), (3, bytes)):
        c = fn(b"chunk" * 50)
        c = struct.pack(">IB", len(c) + 1, kind) + c
        h = bytearray(8192)
        struct.pack_into(">I", h, 0, 2 << 8 | 1)
        f = Path(tempfile.mkdtemp()) / "r.mca"
        f.write_bytes(bytes(h) + c.ljust(4096, b"\0"))
        b = pakk_smaa.unpacked(f)
        n, k = struct.unpack(">IB", b[8192:8197])
        assert k == 3 and b[8197 : 8196 + n] == b"chunk" * 50


def test_rettelser():
    f = Path(tempfile.mkdtemp()) / "x.geojson"
    ring = [[22.8, 70.3], [22.81, 70.3], [22.81, 70.31], [22.8, 70.3]]
    F = lambda t, g, c, **p: {
        "type": "Feature",
        "properties": {"type": t, **p},
        "geometry": {"type": g, "coordinates": c},
    }
    f.write_text(
        json.dumps(
            {
                "features": [
                    F("hus", "Polygon", [ring]),
                    F("fjern_hus", "Polygon", [ring]),
                    F("veg", "LineString", ring[:2]),
                    F("skilt", "Point", ring[0], navn="Prøve"),
                ]
            }
        )
    )
    o = M.Osm({"elements": []})
    assert (
        len(M.overrides(o, f)) == 1
        and len(o.poly["building"]) == 1
        and len(o.line) == 1
        and o.pts[0][2]["name"] == "Prøve"
    )


def _verden(d, k=2):
    """En liten verden med én region og litt annet."""
    w = d / "Prove"
    (w / "region").mkdir(parents=True)
    h = bytearray(8192)
    body = b""
    for i in range(3):
        c = zlib.compress(bytes([i]) * 9000 + b"chunk" * 40)
        c = struct.pack(">IB", len(c) + 1, 2) + c
        struct.pack_into(">I", h, i * 4, (2 + i) << 8 | 1)
        body += c.ljust(4096, b"\0")
    (w / "region/r.0.0.mca").write_bytes(bytes(h) + body)
    (w / "level.dat").write_bytes(b"abc")
    return w


def test_en_zip_leses_tilbake():
    d = Path(tempfile.mkdtemp())
    w = _verden(d)
    z = pakk_smaa.en_zip(w, d / "p.zip")
    pakk_smaa.kontroller(w, z)


def test_7z_leses_tilbake():
    import shutil, subprocess

    if not shutil.which("7z"):
        return print("     (7z er ikke installert, hoppet over)")
    d = Path(tempfile.mkdtemp())
    w = _verden(d)
    ut = d / "ut"
    ut.mkdir()
    pakk_smaa.seven(w, ut, 1e6)
    inn = d / "inn"
    inn.mkdir()
    for f in ut.glob("*.7z"):
        subprocess.run(["7z", "x", "-y", "-bso0", f"-o{inn}", str(f)], check=True)
    assert (
        pakk_smaa.chunker(inn / "Prove/region/r.0.0.mca") == pakk_smaa.chunker(w / "region/r.0.0.mca")
        and (inn / "Prove/level.dat").read_bytes() == b"abc"
    )


def test_ruter_gaar_utenom_land():
    g, w = np.full((600, 600), 30, np.int16), np.full((600, 600), 44, np.int16)
    g[200:400, 280:320] = 60
    w[200:400, 280:320] = M.NOWATER
    s = ruter.Sjokart(g, w, 44)
    e = s.seil([(300, 600), (900, 600)])
    plan, T = ruter.tidsplan([e], 1.9, s)
    q = np.array([ruter.stilling(plan, t)[:2] for t in range(T)] * 2)
    assert s.ok(*q.T).all() and np.hypot(*np.diff(q, axis=0).T).max() < 3


def test_reisemaal_bruker_stedsnummer():
    ids = [n for _, n in plasser_liv.STEDER]
    assert len(set(ids)) == len(ids)
    try:
        plasser_liv.reisemaal(None and 0 or type("P", (), dict(G=None, ov=None))(), [(0, 0, {"id": 1})])
        assert False
    except RuntimeError as e:
        assert "Kvalfjord" in str(e)


def test_bygninger_faar_type():
    from shapely.geometry import box

    tak, typ = kartdata.bygninger(
        [box(0, 0, 10, 10), box(500, 500, 510, 510)], np.array([[5, 5, 671], [100, 100, 183]], float)
    )
    assert typ == [671, 183] and len(tak) == 2  # steinblokka på (500, 500) er borte


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok ", k)
