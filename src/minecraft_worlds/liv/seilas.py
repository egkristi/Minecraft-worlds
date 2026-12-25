# SPDX-License-Identifier: Apache-2.0
"""Leser hvor båtene i rute faktisk går, fra datapakken i en ferdig verden.

Dette er en kontroll av ruteplanleggeren. Derfor brukes bare kommandoene Minecraft kjører, og ingenting fra ruter.py.
"""

import math
import re
from pathlib import Path

import numpy as np

BIT = re.compile(
    r"matches (\d+)\.\.(\d+) positioned (-?[\d.]+) -?[\d.]+ (-?[\d.]+) rotated (-?[\d.]+) 0 "
    r"run return run function \S+:rute/plass \{t0:(\d+),v:(-?[\d.]+)\}$"
)
DEL = re.compile(r"matches (\d+)\.\.(\d+) run return run function \S+:rute/(\d+_\d+)$")


def seilas(verden: Path, pakke: str, nr: int) -> np.ndarray:
    """(x, z, retning) for hvert steg i én runde. Et steg er et halvt sekund, og nr er rutens nummer."""
    mapper = [m for m in (verden / "datapacks" / pakke / "data" / pakke).glob("function*") if (m / "rute").is_dir()]
    if not mapper:
        raise FileNotFoundError(f"Fant ingen båtruter i {verden.name}.")
    linjer = lambda navn: (mapper[0] / f"rute/{navn}.mcfunction").read_text(encoding="utf8").splitlines()
    steg: list[tuple[float, float, float]] = []

    def krev(ok: bool, navn: str, linje: str) -> None:
        if not ok:
            raise ValueError(f"{navn}.mcfunction har en kommando kontrollen ikke kjenner: {linje[:80]}")

    for linje in linjer(str(nr)):
        d = DEL.search(linje)
        krev(d is not None and int(d[1]) == len(steg), str(nr), linje)
        assert d
        for kommando in linjer(d[3]):
            m = BIT.search(kommando)
            krev(m is not None and int(m[1]) == int(m[6]) == len(steg), d[3], kommando)
            assert m
            x, z, retning, v = (float(m[k]) for k in (3, 4, 5, 7))
            r = math.radians(retning)
            steg += [
                (x - math.sin(r) * v * k, z + math.cos(r) * v * k, retning) for k in range(int(m[2]) - int(m[1]) + 1)
            ]
        krev(len(steg) == int(d[2]) + 1, str(nr), linje)
    return np.array(steg)


def skrog(p: np.ndarray, lengde: float, bredde: float) -> np.ndarray:
    """Punkter over hele skroget på hvert steg, som (steg, punkt, x og z). lengde og bredde er i blokker.

    Det er høyst to blokker mellom punktene, som er en celle i lagene i halv oppløsning."""
    langs, tvers = (np.linspace(-m / 2, m / 2, math.ceil(m / 2) + 1) for m in (lengde, bredde))
    a, b = (q.ravel() for q in np.meshgrid(langs, tvers))
    r = np.radians(p[:, 2])[:, None]
    return np.stack([p[:, :1] - np.sin(r) * a - np.cos(r) * b, p[:, 1:2] + np.cos(r) * a - np.sin(r) * b], axis=2)
