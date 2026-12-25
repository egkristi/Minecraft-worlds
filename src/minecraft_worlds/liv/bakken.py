# SPDX-License-Identifier: Apache-2.0
"""Setter dyrene på land der bakken er i de ferdige blokkene.

Høydelagene for hele verdenen er i halv oppløsning. Der et dyr står, kan bakken være høyere, eller det kan stå et tre."""

from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from ..minecraft.flate import KODER, LOFT, Flate, les
from ..motor.landskap import NOWATER

PAA_LAND = ("rein", "rein_lys", "sel", "sheep", "rabbit")  # det de heter i liv.yaml og i modellene
LENGST = 6  # blokker et dyr kan flyttes


def slag(e: dict, blant=PAA_LAND) -> str | None:
    """Hva slags dyr en enhet er, eller er en del av. None når den ikke er blant dem det spørres om."""
    navn = [e["id"].removeprefix("minecraft:"), *(t.removeprefix("rs_") for t in e.get("Tags", []))]
    return next((n for n in navn if n in blant), None)


def _ledig(f: Flate) -> np.ndarray:
    """Kolonnene der det er tørt, og ingenting står på bakken."""
    return (f.bakke != NOWATER) & (f.vann == NOWATER) & (f.over == 0) & (KODER[f.dekke] & LOFT == 0)


def sett_ned(enheter: list[dict], verden: Path) -> tuple[list[dict], Counter]:
    """Enhetene med dyrene på land i riktig høyde, eller på nærmeste ledige sted. Dyr uten noe ledig sted tas bort og telles."""
    dyr: dict[tuple, list[dict]] = defaultdict(list)  # delene av en modell ligger i samme punkt
    for e in enheter:
        if s := slag(e):
            dyr[(s, *e["Pos"])].append(e)
    regioner = defaultdict(list)
    for k in dyr:
        regioner[int(k[1]) >> 9, int(k[3]) >> 9].append(k)
    borte, bort = set(), Counter[str]()
    for (rx, rz), her in regioner.items():
        fil = verden / "region" / f"r.{rx}.{rz}.mca"
        f = les(fil) if fil.exists() else None
        ledig = _ledig(f) if f else np.zeros((512, 512), bool)
        for k in her:
            s, x, y, z = k
            i, j = int(z) - rz * 512, int(x) - rx * 512
            a, b = max(i - LENGST, 0), max(j - LENGST, 0)
            zz, xx = np.nonzero(ledig[a : i + LENGST + 1, b : j + LENGST + 1])
            if f is None or not len(zz):
                borte |= {id(e) for e in dyr[k]}
                bort[s] += 1
                continue
            n = int(((zz + a - i) ** 2 + (xx + b - j) ** 2).argmin())
            ni, nj = int(zz[n]) + a, int(xx[n]) + b
            nx, nz = (x, z) if (ni, nj) == (i, j) else (rx * 512 + nj + 0.5, rz * 512 + ni + 0.5)
            for e in dyr[k]:
                e["Pos"] = [nx, float(f.bakke[ni, nj]) + 1.0, nz]
    return [e for e in enheter if id(e) not in borte], bort
