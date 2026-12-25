# SPDX-License-Identifier: Apache-2.0
"""Regionfilene: 512 × 512 blokker i 1024 chunker."""

import json
import struct
import time
import zlib
from pathlib import Path

import numpy as np

from .. import fasit
from .blokker import BIOMES, BLOCKS, B
from .nbt import I8, I64, IA, nbt, pack_longs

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


def lagre_objekter(tmp: Path, objs: np.ndarray, bredde: int) -> None:
    """Deler enkeltblokkene på regionene, én fil til hver. bredde er i blokker."""
    n = bredde // 512
    rk = (objs[:, 2] >> 9) * n + (objs[:, 0] >> 9)
    o = np.argsort(rk, kind="stable")
    so, rk = objs[o], rk[o]
    for r in np.unique(rk):
        z, x = divmod(int(r), n)
        np.save(tmp / f"obj_{x}_{z}.npy", so[np.searchsorted(rk, r) : np.searchsorted(rk, r, "right")])


def write_region(job) -> tuple[int, int, str]:
    """Skriver én regionfil, og gir (x, z, avtrykket av innholdet). job er (lagene, mappen, x, z, laveste y, høyeste y, dataversjon, forskyvning x, forskyvning z)."""
    tmp, out, rx, rz, miny, maxy, dataversjon, ox, oz = (*job, 0, 0)[:9]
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
    avtrykk = {}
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
        root: dict = {
            "DataVersion": dataversjon,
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
        innhold = nbt(root)
        avtrykk[c] = fasit.chunken(innhold)
        d = zlib.compress(innhold, 5)
        d = struct.pack(">IB", len(d) + 1, 2) + d
        n = -(-len(d) // 4096)
        body.append(d.ljust(n * 4096, b"\0"))
        struct.pack_into(">I", loc, c * 4, sect << 8 | n)
        struct.pack_into(">I", loc, 4096 + c * 4, now)
        sect += n
    Path(f"{out}/r.{rx + ox}.{rz + oz}.mca").write_bytes(bytes(loc) + b"".join(body))
    return rx + ox, rz + oz, fasit.samlet(avtrykk)


def write_entities(world, ents, dataversjon):
    """Skriver entities/r.x.z.mca."""
    d = Path(world) / "entities"
    d.mkdir(exist_ok=True)
    by = {}
    for e in ents:
        x, _, z = e["Pos"]
        by.setdefault((int(x // 16), int(z // 16)), []).append(e)
    reg = {}
    for (cx, cz), v in by.items():
        reg.setdefault((cx >> 5, cz >> 5), []).append((cx, cz, v))
    for (rx, rz), cs in reg.items():
        loc, body, sect = bytearray(8192), [], 2
        for cx, cz, v in cs:
            c = zlib.compress(nbt({"DataVersion": dataversjon, "Position": IA((cx, cz)), "Entities": v}))
            c = struct.pack(">IB", len(c) + 1, 2) + c
            k = -(-len(c) // 4096)
            struct.pack_into(">I", loc, ((cz & 31) * 32 + (cx & 31)) * 4, sect << 8 | k)
            body.append(c.ljust(k * 4096, b"\0"))
            sect += k
        (d / f"r.{rx}.{rz}.mca").write_bytes(bytes(loc) + b"".join(body))
