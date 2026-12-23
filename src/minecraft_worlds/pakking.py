# SPDX-License-Identifier: Apache-2.0
"""Pakker en ferdig verden, enten som én vanlig zip eller i små deler for tjenester med lav filgrense.

    minecraft-worlds pakk ut/Rognsund_1-4 pakket/ --en      -> pakket/Rognsund_1-4.zip, som alle maskiner kan åpne

Uten --en blir det deler på under 6,9 MB.

Minecraft pakker hver chunk for seg. Her lagres chunkene upakket i regionfilen, slik at zip kan utnytte at
naboer ligner på hverandre. Spillet leser formatet direkte og pakker chunkene igjen når de lagres.

    minecraft-worlds pakk ut/Stjernoya_1-4 pakket/          -> pakket/Stjernoya_1-4_del1av8.zip ...
    minecraft-worlds pakk ut/Rognsund_1-4 pakket/ --7z      -> pakket/Rognsund_1-4_del01.7z ... (mye mindre, trenger 7-Zip eller Windows 11)

Alle delene pakkes ut i samme mappe (saves). Hver del er et gyldig arkiv for seg.
"""

import gzip
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def fra_lz4(b):
    """Leser Minecrafts LZ4-format (LZ4BlockInputStream i lz4-java)."""
    import lz4.block

    ut, p = [], 0
    while p < len(b):
        if b[p : p + 8] != b"LZ4Block":
            raise ValueError("Ødelagt LZ4-blokk")
        m, (c, u) = b[p + 8], struct.unpack("<ii", b[p + 9 : p + 17])
        d = b[p + 21 : p + 21 + c]
        p += 21 + c
        if u:
            ut.append(lz4.block.decompress(d, uncompressed_size=u) if m & 0xF0 == 0x20 else d)
    return b"".join(ut)


AAPNE = {
    1: gzip.decompress,
    2: zlib.decompress,
    3: bytes,
    4: fra_lz4,
}  # Minecrafts chunkformater. Eksterne chunker gir feil i stedet for ødelagt verden


def chunker(path_eller_data):
    """{plass: innhold} for alle chunkene i en regionfil."""
    b = path_eller_data if isinstance(path_eller_data, bytes) else Path(path_eller_data).read_bytes()
    ut = {}
    for i in range(0, 4096, 4):
        v = struct.unpack(">I", b[i : i + 4])[0]
        if v:
            p = (v >> 8) * 4096
            n, k = struct.unpack(">IB", b[p : p + 5])
            ut[i // 4] = AAPNE[k](b[p + 5 : p + 4 + n])
    return ut


LUFT = b"\x0a\x00\x0cblock_states\x09\x00\x07palette\x0a\x00\x00\x00\x01\x08\x00\x04Name\x00\x0dminecraft:air\x00\x00"


def slank(d):
    """Fjerner alle luftseksjoner over den nederste. Spillet fyller dem inn selv. Gjelder chunker skrevet av bygg_oy.py."""
    a = d.find(LUFT)
    if a < 0:
        return d
    st = a - 5
    slutt = d.find(b"\x09\x00\x0eblock_entities", a)
    h = d.find(b"\x09\x00\x08sections\x0a") + 12
    n = struct.unpack(">i", d[h : h + 4])[0]
    k = d.count(LUFT, a, slutt)
    if k < 2 or d[st : st + 4] != b"\x01\x00\x01Y" or (slutt - st) % k:
        return d
    return d[:h] + struct.pack(">i", n - k + 1) + d[h + 4 : st + (slutt - st) // k] + d[slutt:]


def lz4blokk(d):
    """Samme rammeformat som Minecraft bruker (LZ4BlockOutputStream i lz4-java)."""
    import lz4.block
    import xxhash

    ut = b""
    for i in range(0, len(d), 65536):
        b = d[i : i + 65536]
        c = lz4.block.compress(b, mode="high_compression", compression=12, store_size=False)
        m = 0x26
        if len(c) >= len(b):
            c, m = b, 0x16
        ut += (
            b"LZ4Block"
            + bytes([m])
            + struct.pack("<iiI", len(c), len(b), xxhash.xxh32(b, seed=0x9747B28C).intdigest() & 0xFFFFFFF)
            + c
        )
    return ut + b"LZ4Block" + bytes([0x16]) + struct.pack("<iiI", 0, 0, 0)


def unpacked(path, ny=3):
    """Regionfilen med chunkene lagret upakket (ny=3) eller som LZ4 (ny=4)."""
    b = Path(path).read_bytes()
    loc, body, sect = bytearray(b[:8192]), [], 2
    for i in range(0, 4096, 4):
        v = struct.unpack(">I", b[i : i + 4])[0]
        if not v:
            continue
        p = (v >> 8) * 4096
        n, kind = struct.unpack(">IB", b[p : p + 5])
        d = b[p + 5 : p + 4 + n]
        d = AAPNE[kind](d)
        d = lz4blokk(slank(d)) if ny == 4 else d
        d = struct.pack(">IB", len(d) + 1, ny) + d
        k = -(-len(d) // 4096)
        assert k < 256
        body.append(d.ljust(k * 4096, b"\0"))
        struct.pack_into(">I", loc, i, sect << 8 | k)
        sect += k
    return bytes(loc) + b"".join(body)


def deflated(job):
    root, f = job
    raw = unpacked(f) if f.endswith(".mca") else Path(f).read_bytes()
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    return str(Path(f).relative_to(Path(root).parent)).replace("\\", "/"), f, len(c.compress(raw) + c.flush())


def write_part(job):
    out, items = job
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, f, _ in items:
            z.writestr(
                zipfile.ZipInfo(name, (2026, 12, 22, 12, 0, 0)),
                unpacked(f) if f.endswith(".mca") else Path(f).read_bytes(),
                zipfile.ZIP_DEFLATED,
                9,
            )
    return out, Path(out).stat().st_size


def til_lz4(p, q):
    q.write_bytes(unpacked(p, 4) if p.suffix == ".mca" and p.parent.name == "region" else p.read_bytes())


def en_zip(world, ut):
    """Hele verdenen som én vanlig zip. Chunkene lagres som LZ4 (Minecraft 1.20.5 og nyere), som gir halv nedlasting uten mer plass på disken."""
    files = sorted((p for p in world.rglob("*") if p.is_file()), key=lambda p: (p.suffix == ".mca", str(p)))
    with zipfile.ZipFile(ut, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            z.writestr(
                zipfile.ZipInfo(str(p.relative_to(world.parent)).replace("\\", "/"), (2026, 12, 23, 12, 0, 0)),
                unpacked(p, 4) if p.suffix == ".mca" and p.parent.name == "region" else p.read_bytes(),
                zipfile.ZIP_DEFLATED,
                9,
            )
    return ut


def kontroller(world, arkiv):
    """Leser zipen tilbake og sammenligner hver chunk med originalen."""
    with zipfile.ZipFile(arkiv) as z:
        navn = {p.relative_to(world.parent).as_posix(): p for p in world.rglob("*") if p.is_file()}
        assert set(z.namelist()) == set(navn), "Filene stemmer ikke"
        for n, p in navn.items():
            if "/region/" in n:
                a, b = chunker(z.read(n)), chunker(p)
                assert a.keys() == b.keys() and all(a[i] == slank(b[i]) for i in b), n
            else:
                assert z.read(n) == p.read_bytes(), n


def seven(world, dst, limit):
    """Hver del er et eget 7z-arkiv med et sammenhengende stykke av verdenen. For store deler deles videre.

    Chunkene lagres som LZ4 (Minecraft 1.20.5 og nyere): nesten like godt å pakke som upakkede, men en tredel av plassen på disken.
    Krever 7z og Python-pakkene lz4 og xxhash."""
    files = sorted(
        (p for p in world.rglob("*") if p.is_file()),
        key=lambda p: (
            p.suffix == ".mca",
            [int(v) for v in p.stem.split(".")[1:]] if p.suffix == ".mca" else [],
            str(p),
        ),
    )
    igjen, tett = files, 1 / 14  # tett: pakket størrelse per byte regionfil, læres underveis
    ut = []
    with ProcessPoolExecutor() as ex:
        while igjen:
            g, n = [], 0
            while len(g) < len(igjen) and (not g or (n + igjen[len(g)].stat().st_size) * tett < limit * 0.93):
                n += igjen[len(g)].stat().st_size
                g.append(igjen[len(g)])
            with tempfile.TemporaryDirectory(dir=dst) as t:
                maal = [Path(t) / p.relative_to(world.parent) for p in g]
                for q in maal:
                    q.parent.mkdir(parents=True, exist_ok=True)
                list(ex.map(til_lz4, g, maal))
                a = Path(t) / "x.7z"
                subprocess.run(
                    ["7z", "a", "-bd", "-bso0", "-mx=5", "-md=128m", "-mmt=2", str(a.resolve()), world.name],
                    cwd=t,
                    check=True,
                )
                tett = a.stat().st_size / sum(p.stat().st_size for p in g)
                if a.stat().st_size > limit:
                    assert len(g) > 1, g
                    continue  # prøv igjen med færre filer, nå som tettheten er kjent
                igjen = igjen[len(g) :]
                f = dst / f"_{world.name}_{len(ut)}.7z"
                a.rename(f)
                ut.append(f)
                print(len(ut), len(g), "filer", round(f.stat().st_size / 1e6, 2), "MB", flush=True)
    for i, f in enumerate(ut, 1):
        f.rename(dst / f"{world.name}_del{i:0{len(str(len(ut)))}d}av{len(ut)}.7z")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--en" in argv:
        argv.remove("--en")
        w, dst = Path(argv[0]), Path(argv[1])
        dst.mkdir(parents=True, exist_ok=True)
        f = en_zip(w, dst / f"{w.name}.zip")
        kontroller(w, f)
        print(f"{f}  {f.stat().st_size / 1e6:.0f} MB, lest tilbake uten avvik")
        return
    if "--7z" in argv:
        argv.remove("--7z")
        dst = Path(argv[1])
        dst.mkdir(parents=True, exist_ok=True)
        return seven(Path(argv[0]), dst, 6.9e6)
    world, dst = Path(argv[0]), Path(argv[1])
    limit = float(argv[2] if len(argv) > 2 else 6.9) * 1e6
    dst.mkdir(parents=True, exist_ok=True)
    files = sorted(str(p) for p in world.rglob("*") if p.is_file())
    with ProcessPoolExecutor() as ex:
        sizes = list(ex.map(deflated, [(str(world), f) for f in files], chunksize=4))
        parts, cur = [[]], 0
        for it in sorted(sizes, key=lambda q: q[1].endswith(".mca")):  # level.dat og ikon i første del
            if cur + it[2] + 200 > limit * 0.985:
                parts.append([])
                cur = 0
            parts[-1].append(it)
            cur += it[2] + 200
        jobs = [
            (
                str(
                    dst
                    / (
                        f"{world.name}_del{i:0{len(str(len(parts)))}d}av{len(parts)}.zip"
                        if len(parts) > 1
                        else f"{world.name}.zip"
                    )
                ),
                p,
            )
            for i, p in enumerate(parts, 1)
        ]
        for out, n in ex.map(write_part, jobs):
            print(f"{out}  {n / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
