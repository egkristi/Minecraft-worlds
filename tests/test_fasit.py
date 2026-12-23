"""Kontrollerer at koden bygger det samme som før, uten nett.

python tests/test_fasit.py                  alt
python tests/test_fasit.py --ny-fasit       lager fasiten for Pollen på nytt. Forklar i commiten hva som er annerledes, og hvorfor
"""

import atexit, json, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from minecraft_worlds import bygg_oy as M, fasit  # før numpy
import numpy as np
import testgrunnlag, uten_nett

FASIT = Path(__file__).parent / "fasit"
POLLEN = {
    "pollen-1-4": ["--utsnitt", "70.3415,22.8356,1000"],
    "pollen-1-1": ["--skala", "1", "--utsnitt", "70.3415,22.8356,500"],
}


def _mappe():
    """En midlertidig mappe som blir borte når testene er ferdige. Et utsnitt i 1:1 er flere hundre megabyte."""
    d = Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, d, ignore_errors=True)
    return d


def _region(mappe, endre=None):
    """En verden med én region av flat stein og gress. endre: {(x, y, z): blokk}."""
    tmp, ut = mappe / "_lag", mappe / "region"
    tmp.mkdir(parents=True)
    ut.mkdir()
    f = lambda v, t: np.full((512, 512), v, t)
    for k, v in dict(
        ground=f(70, np.int16),
        water=f(M.NOWATER, np.int16),
        surf=f(M.B["grass_block"], np.uint8),
        sub=f(M.B["dirt"], np.uint8),
        skin=f(3, np.uint8),
        plant=f(0, np.uint8),
        fall=f(0, np.uint8),
        biome=f(2, np.uint8),
    ).items():
        np.save(tmp / f"{k}.npy", v)
    np.save(
        tmp / "obj_0_0.npy",
        np.array([(x, y, z, M.B[b]) for (x, y, z), b in (endre or {}).items()], np.int32).reshape(-1, 4),
    )
    (tmp / "signs.json").write_text("[]")
    M.write_region((str(tmp), str(ut), 0, 0, -64, 320))
    return mappe


def test_en_endret_blokk_blir_funnet():
    d = _mappe()
    a, b, c = _region(d / "a"), _region(d / "b", {(300, 95, 17): "stone"}), _region(d / "c")
    A = fasit.avtrykk(a)
    assert fasit.forskjeller(A, fasit.avtrykk(c)) == []  # to like bygg er like, selv om filene har ulike tidsstempler
    u = fasit.forskjeller(A, fasit.avtrykk(b))
    assert u == [("region/r.0.0.mca", 1 * 32 + 18, "endret")], u
    assert fasit.blokkforskjeller(a, b, u) == ([(300, 95, 17, "air", "stone")], 1)
    assert "/tp 300 95 17: air → stone" in fasit.rapport(b, u, a)


def test_fasit_paa_disk():
    d = _mappe()
    a = fasit.avtrykk(_region(d / "a"))
    fasit.skriv(a, d / "f.gz")
    b = fasit.les(d / "f.gz")
    assert b == a
    del b["chunker"]["region/r.0.0.mca"][5]
    assert fasit.forskjeller(a, b) == [("region/r.0.0.mca", 5, "mangler")] and fasit.forskjeller(b, a) == [
        ("region/r.0.0.mca", 5, "ny")
    ]


def test_kort_fasit():
    d = _mappe()
    a, b = fasit.avtrykk(_region(d / "a")), fasit.avtrykk(_region(d / "b", {(300, 95, 17): "stone"}))
    fasit.skriv(a, d / "f.gz", kort=True)
    k = fasit.les(d / "f.gz")
    assert fasit.forskjeller(k, a) == [] and fasit.forskjeller(k, b) == [("region/r.0.0.mca", None, "endret")]


def test_nettet_er_sperret():
    import urllib.request

    aapne = uten_nett.sperr()
    try:
        urllib.request.urlopen("http://192.0.2.1/", timeout=2)
        assert False, "kom ut på nettet"
    except (uten_nett.Sperret, OSError) as e:
        assert "Testen prøvde" in str(e), e
    finally:
        aapne()


def bygg_pollen(navn, ut):
    """Bygger ett av utsnittene ved Pollen av det frosne testgrunnlaget, med nettet sperret."""
    data = testgrunnlag.hent("data")
    cache = _mappe() / "cache"
    shutil.copytree(data, cache)
    aapne = uten_nett.sperr()
    try:
        M.main(["stjernoya", *POLLEN[navn], "--cache", str(cache), "--ut", str(ut)])
    finally:
        aapne()
    return next(p for p in Path(ut).iterdir() if (p / "region").is_dir())


def _pollen(navn):
    ny = "--ny-fasit" in sys.argv
    v = bygg_pollen(navn, Path(tempfile.mkdtemp()) if ny else _mappe())
    f = FASIT / f"{navn}.json.gz"
    if ny:
        fasit.skriv(fasit.avtrykk(v), f)
        return print("     ny fasit:", f, "bygget i", v)
    u = fasit.forskjeller(fasit.les(f), fasit.avtrykk(v))
    assert not u, fasit.rapport(v, u, testgrunnlag.hent("verdener") / navn)


def test_pollen_1_4():
    _pollen("pollen-1-4")


def test_pollen_1_1():
    _pollen("pollen-1-1")


if __name__ == "__main__":
    feil = 0
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            try:
                v()
                print("ok  ", k, flush=True)
            except testgrunnlag.Mangler as e:
                print("HOPPET OVER", k, "\n", e, flush=True)
            except AssertionError as e:
                feil += 1
                print("FEIL", k, "\n", e, flush=True)
    sys.exit(bool(feil))
