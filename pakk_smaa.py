"""Pakker en ferdig verden i små, vanlige zip-filer (standard under 6,9 MB) for tjenester med lav filgrense.

Minecraft pakker hver chunk for seg. Her lagres chunkene upakket i regionfilen, slik at zip kan utnytte at
naboer ligner på hverandre. Spillet leser formatet direkte og pakker chunkene igjen når de lagres.

    python pakk_smaa.py ut/Stjernoya_1-4 pakket/      -> pakket/Stjernoya_1-4_del1av3.zip ...

Alle delene pakkes ut i samme mappe (saves). Hver del er en gyldig zip.
"""
import gzip, struct, sys, zlib, zipfile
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


def main():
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
