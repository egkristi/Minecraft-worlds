# SPDX-License-Identifier: Apache-2.0
"""Bygger en oppdiktet øy og kontrollerer høydene og hele innholdet. Tar rundt fem minutter."""

import io
import struct
import zlib
from pathlib import Path

import nbtlib
import numpy as np
import pytest

import oppdiktet
from minecraft_worlds import fasit, oy
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.valg import oppsett_fra

FASIT = Path(__file__).parent / "syntetisk.json.gz"


def solid(region, x, z):
    """Høyeste terrengblokk i en søyle, pakket ut uavhengig av skrivekoden."""
    b = region.read_bytes()
    i = ((z >> 4 & 31) * 32 + (x >> 4 & 31)) * 4
    p = (struct.unpack(">I", b[i : i + 4])[0] >> 8) * 4096
    n = struct.unpack(">I", b[p : p + 4])[0]
    c = nbtlib.File.parse(io.BytesIO(zlib.decompress(b[p + 5 : p + 4 + n])))
    best = -999
    skip = {"air", "water", "short_grass", "fern", "birch_leaves", "birch_log", "oak_sign"}
    for s in c["sections"]:
        P = [str(q["Name"])[10:] for q in s["block_states"]["palette"]]
        bits = max(4, (len(P) - 1).bit_length())
        per = 64 // bits
        D = s["block_states"].get("data")
        for y in range(16):
            k = y * 256 + (z & 15) * 16 + (x & 15)
            v = P[0] if D is None else P[int(D[k // per]) % (1 << 64) >> k % per * bits & (1 << bits) - 1]
            if v not in skip:
                best = max(best, int(s["Y"]) * 16 + y)
    return best


@pytest.mark.treg
def test_oppdiktet_oy(tmp_path, ny_fasit):
    a = oy.argumenter().parse_args(["stjernoya", "--ut", str(tmp_path / "ut"), "--prosesser", "2"])
    verden, g = oy.bygg(a, oppsett_fra(a, "stjernoya"), Cache(tmp_path / "cache", oppdiktet.http))
    rng, avvik = np.random.default_rng(1), []
    while len(avvik) < 150:
        x, z = int(rng.integers(g.W)), int(rng.integers(g.H))
        h = float(oppdiktet.height(g.w + (x + 0.5) * g.s, g.n - (z + 0.5) * g.s))
        if h > 5:
            avvik.append(solid(verden / f"region/r.{x >> 9}.{z >> 9}.mca", x, z) - oy.OYER["stjernoya"].hav - h / g.s)
    e = np.abs(avvik)
    print(f"høydeavvik i blokker: median {np.median(e):.2f}, 95 % {np.percentile(e, 95):.2f}, maks {e.max():.2f}")
    assert np.percentile(e, 95) <= 1.0, "terrenget treffer ikke den kjente formen"
    if ny_fasit:
        fasit.skriv(fasit.avtrykk(verden), FASIT)
        pytest.skip(f"ny fasit: {FASIT}")
    ulike = fasit.forskjeller(fasit.les(FASIT), fasit.avtrykk(verden))
    assert not ulike, fasit.rapport(verden, ulike)
