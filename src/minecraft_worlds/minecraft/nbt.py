# SPDX-License-Identifier: Apache-2.0
"""NBT, formatet Minecraft lagrer alt i."""

import json
import struct

import numpy as np


class I8(int):
    pass


class I16(int):
    pass


class I64(int):
    pass


class F32(float):
    pass


class LA(bytes):
    pass  # long-array, big endian


class IA(tuple):
    pass  # int-array


def tag(v):
    if isinstance(v, (bool, I8)):
        return 1, struct.pack(">b", v)
    if isinstance(v, I16):
        return 2, struct.pack(">h", v)
    if isinstance(v, I64):
        return 4, struct.pack(">q", v)
    if isinstance(v, int):
        return 3, struct.pack(">i", v)
    if isinstance(v, F32):
        return 5, struct.pack(">f", v)
    if isinstance(v, float):
        return 6, struct.pack(">d", v)
    if isinstance(v, str):
        e = v.encode("utf8")
        return 8, struct.pack(">H", len(e)) + e
    if isinstance(v, IA):
        return 11, struct.pack(f">i{len(v)}i", len(v), *v)
    if isinstance(v, LA):
        return 12, struct.pack(">i", len(v) // 8) + v
    if isinstance(v, dict):
        return 10, b"".join(named(k, x) for k, x in v.items()) + b"\0"
    if isinstance(v, (list, tuple)):
        t = [tag(x) for x in v]
        return 9, struct.pack(">bi", t[0][0] if t else 0, len(t)) + b"".join(x[1] for x in t)
    raise TypeError(type(v))


def named(k, v):
    t, d = tag(v)
    e = k.encode("utf8")
    return bytes([t]) + struct.pack(">H", len(e)) + e + d


def nbt(root):
    return b"\x0a\0\0" + tag(root)[1]


def snbt(v) -> str:
    """Verdien slik den skrives i en kommando."""
    if isinstance(v, dict):
        return "{" + ",".join(f"{k}:{snbt(q)}" for k, q in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ",".join(map(snbt, v)) + "]"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, (bool, I8)):
        return f"{int(v)}b"
    if isinstance(v, F32):
        return f"{round(float(v), 5)}f"
    if isinstance(v, (int, float)):
        return repr(v)
    raise TypeError(f"Kan ikke skrive {type(v).__name__} i en kommando")


def pack_longs(idx, bits):
    per = 64 // bits
    n = -(-idx.size // per)
    a = np.zeros(n * per, np.uint64)
    a[: idx.size] = idx
    return LA(
        (a.reshape(n, per) << (np.arange(per, dtype=np.uint64) * np.uint64(bits)))
        .sum(1, dtype=np.uint64)
        .astype(">u8")
        .tobytes()
    )
