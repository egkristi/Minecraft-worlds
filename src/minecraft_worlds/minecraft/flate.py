# SPDX-License-Identifier: Apache-2.0
"""Leser blokkene i en ferdig region: hvor bakken er, og hva som står oppå den.

Dette er det Minecraft leser, og ikke lagene byggingen gikk ut fra. Lagene hele verdenen har etterpå, er i halv oppløsning.
"""

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .. import fasit, pakking
from ..motor.landskap import NOWATER
from .blokker import BLOCKS, B

UKJENT = 255  # en blokk generatoren ikke bruker
NUMMER = {fasit.blokknavn({"Name": n, "Properties": p}): i for i, (n, p) in enumerate(BLOCKS)}

# det en kolonne har over bakken, som ett bit for hver
LOFT, VANN, HUS, STAMME, LOV, KAI, KLOPP = 1, 2, 4, 8, 16, 32, 64
SLAG = {
    VANN: ("water", "seagrass", "kelp", "kelp_plant", "grusklopp", "asfaltklopp"),
    HUS: (
        "white_concrete", "red_terracotta", "yellow_terracotta", "light_gray_concrete", "spruce_planks", "glass",
        "deepslate_tiles",
    ),
    STAMME: ("birch_log", "spruce_log"),
    LOV: ("birch_leaves", "spruce_leaves"),
    KAI: ("oak_planks",),
    KLOPP: ("grusklopp", "asfaltklopp"),
}  # fmt: skip
LUFTIG = ("air", "water_fall", "short_grass", "fern", "sign")  # står oppå bakken, og er ikke noe av det over
VEIDEKKE = ("coarse_dirt", "gravel", "gray_concrete")


def _koder() -> np.ndarray:
    """Bitene til hvert blokknummer. LOFT er satt for alt som ikke er terreng."""
    ut = np.zeros(256, np.uint8)
    for bit, navn in SLAG.items():
        for n in navn:
            ut[B[n]] |= LOFT | bit
    for n in LUFTIG:
        ut[B[n]] = LOFT
    ut[UKJENT] = LOFT | HUS
    return ut


KODER = _koder()
FRI = np.isin(np.arange(256), [B[n] for n in LUFTIG if n != "water_fall"])  # en spiller eller et dyr får plass her
VEI = np.isin(np.arange(256), [B[n] for n in VEIDEKKE])


@dataclass
class Flate:
    """512 × 512 kolonner. Rekkefølgen i hvert felt er z, x."""

    bakke: np.ndarray  # y for den øverste blokken i sammenhengende terreng
    dekke: np.ndarray  # blokken som ligger der
    vann: np.ndarray  # y for vannflaten, eller NOWATER
    over: np.ndarray  # bitene for det som står over bakken
    bro: np.ndarray  # y for veidekke som henger fritt over bakken, eller NOWATER
    chunker: dict[tuple[int, int], tuple[int, np.ndarray]] = field(default_factory=dict)  # (cz, cx) -> (y, blokkene)
    avtrykk: str = ""  # av innholdet i alle chunkene, se fasit.py

    def har(self, bit: int) -> np.ndarray:
        return (self.over & bit) > 0

    def blokk(self, x: int, y: int, z: int) -> int:
        """Nummeret til én blokk. x og z er innenfor regionen."""
        y0, v = self.chunker[z >> 4, x >> 4]
        if y < y0:
            return int(B["stone"])
        return int(v[y - y0, z & 15, x & 15]) if y - y0 < len(v) else int(B["air"])


def _nummer(q: dict) -> int:
    return NUMMER.get(fasit.blokknavn(q), UKJENT)


def _pakk_ut(pal: np.ndarray, data) -> np.ndarray:
    """De 4096 blokkene i en seksjon."""
    if data is None:
        return np.full(4096, pal[0], np.uint8)
    bits = max(4, (len(pal) - 1).bit_length())
    skift = np.arange(64 // bits, dtype=np.uint64) * np.uint64(bits)
    a = np.array(data, np.int64).view(np.uint64)[:, None] >> skift & np.uint64((1 << bits) - 1)
    return pal[a.ravel()[:4096].astype(np.intp)]


def _blokkene(chunk: dict) -> tuple[int, np.ndarray]:
    """(laveste y, blokkene) fra laget under det nederste som ikke er terreng, til det øverste som ikke er luft."""
    sek = {}
    for s in chunk["sections"]:
        if bs := s.get("block_states"):
            sek[s["Y"]] = np.array([_nummer(q) for q in bs["palette"]], np.uint8), bs.get("data")
    luft = int(B["air"])
    apne = [y for y, (pal, _) in sek.items() if (KODER[pal] & LOFT).any()]
    fulle = [y for y, (pal, _) in sek.items() if (pal != luft).any()]
    if not apne or not fulle:
        raise ValueError(f"Chunk {chunk.get('xPos')}, {chunk.get('zPos')} har ikke noen overflate")
    nede, oppe = max(min(apne) - 1, min(sek)), max(fulle)
    tom = np.array([luft], np.uint8), None
    lag = [_pakk_ut(*sek.get(y, tom)).reshape(16, 16, 16) for y in range(nede, max(oppe, nede) + 1)]
    lag.append(np.full((1, 16, 16), luft, np.uint8))  # så det alltid er luft øverst
    return nede * 16, np.concatenate(lag)


def tom() -> Flate:
    """En region uten chunker. Det som ikke er skrevet, er hav Minecraft lager selv, og har NOWATER overalt."""
    tomt = lambda t, v: np.full((512, 512), v, t)
    return Flate(
        bakke=tomt(np.int16, NOWATER),
        dekke=tomt(np.uint8, B["air"]),
        vann=tomt(np.int16, NOWATER),
        over=tomt(np.uint8, 0),
        bro=tomt(np.int16, NOWATER),
    )


def les(fil: Path) -> Flate:
    """Flaten av en regionfil."""
    f, avtrykk = tom(), {}
    ii, jj = np.ogrid[:16, :16]
    for plass, data in pakking.chunker(fil).items():
        cz, cx = divmod(plass, 32)
        avtrykk[plass] = fasit.chunken(data)
        y0, v = _blokkene(fasit.les_nbt(data))
        f.chunker[cz, cx] = y0, v
        kode = KODER[v]
        loft = (kode & LOFT) > 0
        n = loft.argmax(0)  # den nederste blokken som ikke er terreng
        sl = np.s_[cz * 16 : cz * 16 + 16, cx * 16 : cx * 16 + 16]
        f.bakke[sl] = y0 + n - 1
        f.dekke[sl] = v[np.maximum(n - 1, 0), ii, jj]
        over = np.bitwise_or.reduce(kode, axis=0) & ~np.uint8(LOFT)
        vann = ((kode & VANN) > 0).sum(0)
        f.vann[sl] = np.where(vann > 0, y0 + n - 1 + vann, NOWATER)
        if (loft.sum(0) != len(v) - n).any():  # noe av terrengets blokker henger over bakken
            hoyt = np.arange(len(v))[:, None, None] >= n
            vei = VEI[v] & hoyt
            over |= np.where(((v == B["moss_block"]) & hoyt).any(0), np.uint8(HUS), np.uint8(0))  # torvtak
            topp = len(v) - 1 - vei[::-1].argmax(0)
            f.bro[sl] = np.where(vei.any(0), y0 + topp, NOWATER)
        f.over[sl] = over
    f.avtrykk = fasit.samlet(avtrykk)
    return f
