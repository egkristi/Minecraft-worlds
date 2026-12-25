# SPDX-License-Identifier: Apache-2.0
"""Fasit: et avtrykk av innholdet i en verden, og hva som er annerledes i en annen.

    minecraft-worlds fasit lag ut/Verden_1-4 fasit.json.gz                   lager fasiten
    minecraft-worlds fasit kontroller ut/Verden_1-4 fasit.json.gz            sier hvilke chunker som er ulike
    minecraft-worlds fasit kontroller ut/ny fasit.json.gz --mot ut/gammel       sier også hvilke blokker
    minecraft-worlds fasit blokker ut/gammel ut/ny                              sammenligner to verdener blokk for blokk

Med `lag --kort` lagres ett avtrykk per regionfil. Fasiten for en stor verden blir liten, men da trengs --mot for å se hvilke chunker det gjelder.

Filene på disken har tidsstempler og er aldri like. Derfor sammenlignes det utpakkede innholdet i hver chunk.
"""

import argparse
import gzip
import hashlib
import json
import struct
import sys
from pathlib import Path

from . import pakking

SKJEMA = 1
TEGN = 6  # heksadesimale tegn per chunk: én av 16 millioner endringer slipper gjennom
UTEN = (
    "bygget",
    "generator",
    "bygget_av",
    "regioner",
)  # felter i verden.json som skal være ulike, eller er avtrykk selv


def _hash(b, n=16):
    return hashlib.sha256(b).hexdigest()[:n]


def chunken(innhold: bytes) -> str:
    """Avtrykket av innholdet i én chunk."""
    return _hash(innhold, TEGN)


def _fil(p):
    """Innholdet i en fil uten det som er ulikt fra gang til gang."""
    b = p.read_bytes()
    if p.name == "level.dat":
        b = gzip.decompress(b)
        i = b.index(b"\x04\x00\x0aLastPlayed") + 13
        return b[:i] + bytes(8) + b[i + 8 :]
    if p.name == "verden.json":
        return json.dumps(
            {k: v for k, v in json.loads(b).items() if k not in UTEN}, sort_keys=True, ensure_ascii=False
        ).encode()
    if p.suffix in (".png", ".jpg"):
        from PIL import Image

        with Image.open(p) as im:
            return repr((im.mode, im.size)).encode() + im.tobytes()
    return b.replace(b"\r\n", b"\n")


def avtrykk(verden):
    """{chunker: {regionfil: {plass: hash}}, filer: {navn: hash}} for en ferdig verden, eller en mappe med en verden og bilder i."""
    verden = Path(verden)
    ut = dict(skjema=SKJEMA, chunker={}, filer={})
    for p in sorted(q for q in verden.rglob("*") if q.is_file() and q.suffix != ".zip"):
        n = p.relative_to(verden).as_posix()
        if n.startswith("_"):
            continue  # arbeidsmapper
        if p.suffix == ".mca":
            ut["chunker"][n] = {i: chunken(d) for i, d in pakking.chunker(p).items()}
        else:
            ut["filer"][n] = _hash(_fil(p))
    if not ut["chunker"]:
        raise ValueError(f"{verden} har ingen regionfiler")
    return ut


def samlet(chunker: dict[int, str]) -> str:
    """Ett avtrykk for en hel regionfil. Det er det samme uansett hvordan chunkene er pakket."""
    return "=" + _hash("".join(f"{i}:{h};" for i, h in sorted(chunker.items())).encode())


def skriv(a, fil, kort=False):
    """Lagrer avtrykket. En hel region er én tekst, så filen blir liten."""
    ch = (
        {n: samlet(c) for n, c in a["chunker"].items()}
        if kort
        else {n: "".join(c.get(i, "-" * TEGN) for i in range(1024)) for n, c in a["chunker"].items()}
    )
    with open(fil, "wb") as f, gzip.GzipFile("", "wb", 9, f, 0) as z:
        z.write(json.dumps({**a, "chunker": ch}, ensure_ascii=False, indent=0, sort_keys=True).encode())


def les(fil):
    a = json.loads(gzip.decompress(Path(fil).read_bytes()))
    if a["skjema"] != SKJEMA:
        raise ValueError(f"{fil} har skjema {a['skjema']}, men dette verktøyet leser {SKJEMA}")
    a["chunker"] = {
        n: s if s[0] == "=" else {i: s[i * TEGN : i * TEGN + TEGN] for i in range(1024) if s[i * TEGN] != "-"}
        for n, s in a["chunker"].items()
    }
    return a


def region(navn):
    """(rx, rz) fra region/r.1.-2.mca."""
    return tuple(int(v) for v in navn.rsplit("/", 1)[1].split(".")[1:3])


def forskjeller(a, b):
    """Det som er ulikt: [(fil, plass eller None, "endret" | "mangler" | "ny")]. a er fasiten."""
    ut = []
    for n in sorted(a["chunker"].keys() | b["chunker"].keys()):
        p, q = a["chunker"].get(n, {}), b["chunker"].get(n, {})
        if isinstance(p, str):  # kort fasit: bare hele regionfilen kan sammenlignes
            if not q or p != samlet(q):
                ut.append((n, None, "endret" if q else "mangler"))
            continue
        ut += [
            (n, i, "ny" if i not in p else "mangler" if i not in q else "endret")
            for i in sorted(p.keys() | q.keys())
            if p.get(i) != q.get(i)
        ]
    for n in sorted(a["filer"].keys() | b["filer"].keys()):
        p, q = a["filer"].get(n), b["filer"].get(n)
        if p != q:
            ut.append((n, None, "ny" if p is None else "mangler" if q is None else "endret"))
    return ut


# ---------------------------------------------------------------- innholdet i en chunk
def les_nbt(b):
    """NBT som vanlige Python-verdier. Egen leser, så fasiten ikke kontrolleres med koden som skrev verdenen."""
    p = 0
    enkle = {1: (">b", 1), 2: (">h", 2), 3: (">i", 4), 4: (">q", 8), 5: (">f", 4), 6: (">d", 8)}

    def tekst():
        nonlocal p
        n = struct.unpack_from(">H", b, p)[0]
        p += 2 + n
        return b[p - n : p].decode("utf8")

    def verdi(t):
        nonlocal p
        if t in enkle:
            f, n = enkle[t]
            p += n
            return struct.unpack_from(f, b, p - n)[0]
        if t == 8:
            return tekst()
        if t == 10:
            d = {}
            while True:
                k = b[p]
                p += 1
                if not k:
                    return d
                n = tekst()
                d[n] = verdi(k)
        if t == 9:
            k, n = struct.unpack_from(">bi", b, p)
            p += 5
            return [verdi(k) for _ in range(n)]
        f, s = {7: ("b", 1), 11: ("i", 4), 12: ("q", 8)}[t]
        n = struct.unpack_from(">i", b, p)[0]
        p += 4 + n * s
        return struct.unpack_from(f">{n}{f}", b, p - n * s)

    t = b[0]
    p = 1
    tekst()
    return verdi(t)


def blokknavn(q):
    e = q.get("Properties")
    return q["Name"].removeprefix("minecraft:") + (
        f"[{','.join(f'{k}={v}' for k, v in sorted(e.items()))}]" if e else ""
    )


def blokker(chunk):
    """{seksjon y: liste med 4096 blokknavn}. Rekkefølgen er y, z, x."""
    ut = {}
    for s in chunk.get("sections", []):
        bs = s.get("block_states")
        if not bs:
            continue
        pal = [blokknavn(q) for q in bs["palette"]]
        d = bs.get("data")
        if not d:
            ut[s["Y"]] = [pal[0]] * 4096
            continue
        bits = max(4, (len(pal) - 1).bit_length())
        per = 64 // bits
        m = (1 << bits) - 1
        ut[s["Y"]] = [pal[(v & 0xFFFFFFFFFFFFFFFF) >> k * bits & m] for v in d for k in range(per)][:4096]
    return ut


def blokkforskjeller(verden_a, verden_b, hvor=None, maks=20):
    """[(x, y, z, før, nå)] for blokkene som er ulike, og hvor mange det er i alt. hvor: utvalget fra forskjeller()."""
    A, B = Path(verden_a), Path(verden_b)
    hvor = [
        q
        for q in (hvor if hvor is not None else forskjeller(avtrykk(A), avtrykk(B)))
        if q[1] is not None and "region/" in q[0]
    ]
    ut, n, filer = [], 0, {}

    def hent(v, f):
        if (v, f) not in filer:
            filer.clear() if len(filer) > 3 else None
            filer[v, f] = pakking.chunker(v / f) if (v / f).exists() else {}
        return filer[v, f]

    for f, i, _ in hvor:
        a, b = (blokker(les_nbt(c[i])) if (c := hent(v, f)).get(i) else {} for v in (A, B))
        rx, rz = region(f)
        cx, cz = rx * 32 + i % 32, rz * 32 + i // 32
        for y in sorted(a.keys() | b.keys()):
            p, q = a.get(y, ["air"] * 4096), b.get(y, ["air"] * 4096)
            if p == q:
                continue
            for k in range(4096):
                if p[k] != q[k]:
                    n += 1
                    if len(ut) < maks:
                        ut.append((cx * 16 + (k & 15), y * 16 + (k >> 8), cz * 16 + (k >> 4 & 15), p[k], q[k]))
    return ut, n


def rapport(verden, ulike, mot=None, maks=10):
    """Teksten som skrives ut når noe er annerledes."""
    if not ulike:
        return "Lik fasiten."
    from .kart import gps

    v = Path(verden)
    G = gps.Verden(v) if (v / "verden.json").exists() else None
    ch = [q for q in ulike if q[1] is not None]
    fi = [q for q in ulike if q[1] is None]
    L = [f"Ulik fasiten: {len(ch)} chunker og {len(fi)} andre filer."]
    for f, i, hva in ch[:maks]:
        rx, rz = region(f)
        x, z = (rx * 32 + i % 32) * 16, (rz * 32 + i // 32) * 16
        g = "{:.5f}, {:.5f}".format(*G.til_gps(x + 8, z + 8)) if G else ""
        L.append(f"  {hva}: {f}, x {x}..{x + 15}, z {z}..{z + 15}" + (f" (ved {g})" if g else ""))
    if len(ch) > maks:
        L.append(f"  … og {len(ch) - maks} chunker til")
    L += [f"  {hva}: {f}" for f, _, hva in fi[:maks]]
    if mot and ch:
        b, n = blokkforskjeller(mot, v, ch, maks)
        L.append(f"{n} blokker er ulike:")
        L += [f"  /tp {x} {y} {z}: {p} → {q}" for x, y, z, p, q in b]
        if n > len(b):
            L.append(f"  … og {n - len(b)} til")
        if not n:
            L.append("  Blokkene er like. Forskjellen er i skilt, biomer eller annet innhold.")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="minecraft-worlds fasit", description="Lager og kontrollerer fasiten for en verden."
    )
    u = ap.add_subparsers(dest="hva", required=True)
    p = u.add_parser("lag")
    p.add_argument("verden")
    p.add_argument("fasit")
    p.add_argument("--kort", action="store_true", help="ett avtrykk per regionfil")
    p = u.add_parser("kontroller")
    p.add_argument("verden")
    p.add_argument("fasit")
    p.add_argument("--mot", help="en verden som er lik fasiten")
    p = u.add_parser("blokker")
    p.add_argument("gammel")
    p.add_argument("ny")
    a = ap.parse_args(argv)
    if a.hva == "lag":
        f = avtrykk(a.verden)
        skriv(f, a.fasit, a.kort)
        print(f"{a.fasit}: {sum(len(c) for c in f['chunker'].values())} chunker og {len(f['filer'])} andre filer")
        return 0
    if a.hva == "blokker":
        d = forskjeller(avtrykk(a.gammel), avtrykk(a.ny))
        print(rapport(a.ny, d, a.gammel))
        return int(bool(d))
    ny = avtrykk(a.verden)
    d = forskjeller(les(a.fasit), ny)
    if a.mot and d:
        d = forskjeller(avtrykk(a.mot), ny) or d  # sier hvilke chunker det gjelder, også når fasiten er kort
    print(rapport(a.verden, d, a.mot))
    return int(bool(d))


if __name__ == "__main__":
    sys.exit(main())
