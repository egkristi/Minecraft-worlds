# SPDX-License-Identifier: Apache-2.0
"""Leser hvor båtene i rute faktisk går, fra datapakken i en ferdig verden.

Dette er en kontroll av ruteplanleggeren. Derfor brukes bare kommandoene Minecraft kjører, og ingenting fra ruter.py.
"""

import math
import re
from pathlib import Path

import numpy as np

DEL = re.compile(r"matches (\d+)\.\.(\d+) run function \S+:rute/(\d+_\d+)$")
STED = re.compile(r"matches (\d+) run return run tp @s (-?[\d.]+) ~ (-?[\d.]+) (-?[\d.]+) 0$")
FRAM = re.compile(r"matches (\d+)\.\.(\d+) run return run tp @s \^ \^ \^(-?[\d.]+)$")


def seilas(verden: Path, pakke: str, nr: int) -> np.ndarray:
    """(x, z, retning) for hvert steg i én runde. Et steg er et halvt sekund, og nr er rutens nummer."""
    mapper = [m for m in (verden / "datapacks" / pakke / "data" / pakke).glob("function*") if (m / "rute").is_dir()]
    if not mapper:
        raise FileNotFoundError(f"Fant ingen båtruter i {verden.name}.")
    rute = mapper[0] / "rute"
    steg: list[tuple[float, float, float]] = []
    for linje in (rute / f"{nr}.mcfunction").read_text(encoding="utf8").splitlines():
        if not (d := DEL.search(linje)):
            continue
        for kommando in (rute / f"{d[3]}.mcfunction").read_text(encoding="utf8").splitlines():
            if m := STED.search(kommando):
                nytt = [(int(m[1]), float(m[2]), float(m[3]), float(m[4]))]
            elif m := FRAM.search(kommando):
                x, z, retning = steg[-1]
                r, v = math.radians(retning), float(m[3])
                nytt = [
                    (t, x - math.sin(r) * v * k, z + math.cos(r) * v * k, retning)
                    for k, t in enumerate(range(int(m[1]), int(m[2]) + 1), 1)
                ]
            else:
                raise ValueError(f"{d[3]}.mcfunction har en kommando kontrollen ikke kjenner: {kommando[:80]}")
            for t, *stilling in nytt:
                while len(steg) < t:  # steg uten kommando: båten ligger stille
                    steg.append(steg[-1])
                steg.append((stilling[0], stilling[1], stilling[2]))
        while len(steg) <= int(d[2]):
            steg.append(steg[-1])
    return np.array(steg)


def skrog(p: np.ndarray, lengde: float, bredde: float) -> np.ndarray:
    """Punkter over hele skroget på hvert steg, som (steg, punkt, x og z). lengde og bredde er i blokker.

    Det er høyst to blokker mellom punktene, som er en celle i lagene i halv oppløsning."""
    langs, tvers = (np.linspace(-m / 2, m / 2, math.ceil(m / 2) + 1) for m in (lengde, bredde))
    a, b = (q.ravel() for q in np.meshgrid(langs, tvers))
    r = np.radians(p[:, 2])[:, None]
    return np.stack([p[:, :1] - np.sin(r) * a - np.cos(r) * b, p[:, 1:2] + np.cos(r) * a - np.sin(r) * b], axis=2)
