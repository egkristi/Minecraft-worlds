"""Pakker en ferdig verden i små, vanlige zip-filer (standard under 6,9 MB) for tjenester med lav filgrense.

Minecraft pakker hver chunk for seg. Her lagres chunkene upakket i regionfilen, slik at zip kan utnytte at
naboer ligner på hverandre. Spillet leser formatet direkte og pakker chunkene igjen når de lagres.

    python pakk_smaa.py ut/Stjernoya_1-4 pakket/          -> pakket/Stjernoya_1-4_del1av8.zip ...
    python pakk_smaa.py ut/Rognsund_1-4 pakket/ --7z      -> pakket/Rognsund_1-4_del01.7z ... (mye mindre, trenger 7-Zip eller Windows 11)

Alle delene pakkes ut i samme mappe (saves). Hver del er et gyldig arkiv for seg.
"""
import gzip, struct, subprocess, sys, tempfile, zlib, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


AAPNE = {1: gzip.decompress, 2: zlib.decompress, 3: bytes}                         # Minecrafts chunkformater. LZ4 (4) og eksterne chunker gir feil i stedet for ødelagt verden


def unpacked(path):
    b = Path(path).read_bytes(); loc, body, sect = bytearray(b[:8192]), [], 2
    for i in range(0, 4096, 4):
        v = struct.unpack(">I", b[i:i + 4])[0]
        if not v: continue
        p = (v >> 8) * 4096; n, kind = struct.unpack(">IB", b[p:p + 5]); d = b[p + 5:p + 4 + n]; d = AAPNE[kind](d)
        d = struct.pack(">IB", len(d) + 1, 3) + d; k = -(-len(d) // 4096); assert k < 256
        body.append(d.ljust(k * 4096, b"\0")); struct.pack_into(">I", loc, i, sect << 8 | k); sect += k
    return bytes(loc) + b"".join(body)


def deflated(job):
    root, f = job; raw = unpacked(f) if f.endswith(".mca") else Path(f).read_bytes(); c = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    return str(Path(f).relative_to(Path(root).parent)).replace("\\", "/"), f, len(c.compress(raw) + c.flush())


def write_part(job):
    out, items = job
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, f, _ in items: z.writestr(zipfile.ZipInfo(name, (2026, 12, 22, 12, 0, 0)), unpacked(f) if f.endswith(".mca") else Path(f).read_bytes(), zipfile.ZIP_DEFLATED, 9)
    return out, Path(out).stat().st_size


def seven(world, dst, limit):
    """Hver del er et eget 7z-arkiv med et sammenhengende stykke av verdenen. For store deler deles videre."""
    files = sorted((p for p in world.rglob("*") if p.is_file()), key=lambda p: (p.suffix == ".mca", [int(v) for v in p.stem.split(".")[1:]] if p.suffix == ".mca" else [], str(p)))
    igjen, tett = files, 1 / 25                                                   # tett: pakket størrelse per byte regionfil, læres underveis
    ko = []
    ut = []
    while ko or igjen:
        if not ko:
            g, n = [], 0
            while igjen and (not g or (n + igjen[0].stat().st_size) * tett < limit * .86): n += igjen[0].stat().st_size; g.append(igjen[0]); igjen = igjen[1:]
            ko.append(g)
        g = ko.pop(0)
        with tempfile.TemporaryDirectory(dir=dst) as t:
            for p in g:
                q = Path(t) / p.relative_to(world.parent); q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(unpacked(p) if p.suffix == ".mca" else p.read_bytes())
            a = Path(t) / "x.7z"; subprocess.run(["7z", "a", "-bd", "-bso0", "-mx=5", "-md=128m", "-mmt=2", str(a.resolve()), world.name], cwd=t, check=True)
            tett = a.stat().st_size / sum(p.stat().st_size for p in g)
            if a.stat().st_size > limit:
                assert len(g) > 1, g; ko[:0] = [g[:len(g) // 2], g[len(g) // 2:]]; continue
            f = dst / f"_{world.name}_{len(ut)}.7z"; a.rename(f); ut.append(f); print(len(ut), len(g), "filer", round(f.stat().st_size / 1e6, 2), "MB", flush=True)
    for i, f in enumerate(ut, 1): f.rename(dst / f"{world.name}_del{i:0{len(str(len(ut)))}d}av{len(ut)}.7z")


def main():
    if "--7z" in sys.argv: sys.argv.remove("--7z"); dst = Path(sys.argv[2]); dst.mkdir(parents=True, exist_ok=True); return seven(Path(sys.argv[1]), dst, 6.9e6)
    world, dst = Path(sys.argv[1]), Path(sys.argv[2]); limit = float(sys.argv[3] if len(sys.argv) > 3 else 6.9) * 1e6; dst.mkdir(parents=True, exist_ok=True)
    files = sorted(str(p) for p in world.rglob("*") if p.is_file())
    with ProcessPoolExecutor() as ex:
        sizes = list(ex.map(deflated, [(str(world), f) for f in files], chunksize=4)); parts, cur = [[]], 0
        for it in sorted(sizes, key=lambda q: q[1].endswith(".mca")):             # level.dat og ikon i første del
            if cur + it[2] + 200 > limit * .985: parts.append([]); cur = 0
            parts[-1].append(it); cur += it[2] + 200
        jobs = [(str(dst / (f"{world.name}_del{i:0{len(str(len(parts)))}d}av{len(parts)}.zip" if len(parts) > 1 else f"{world.name}.zip")), p) for i, p in enumerate(parts, 1)]
        for out, n in ex.map(write_part, jobs): print(f"{out}  {n / 1e6:.2f} MB")


if __name__ == "__main__": main()
