# SPDX-License-Identifier: Apache-2.0
"""En region med kjente blokker, skrevet som i et vanlig bygg."""

import json
from pathlib import Path

import numpy as np

from minecraft_worlds.minecraft.blokker import B
from minecraft_worlds.minecraft.region import lagre_objekter, write_region
from minecraft_worlds.motor.landskap import NOWATER

HAV, Y = 44, 60  # havflaten, og høyden på gressbakken


def lagene() -> dict[str, np.ndarray]:
    """En region med flat gressbakke."""
    f = lambda v, t=np.int16: np.full((512, 512), v, t)
    return dict(
        ground=f(Y), water=f(NOWATER), surf=f(B["grass_block"], np.uint8), sub=f(B["dirt"], np.uint8),
        skin=f(3, np.uint8), plant=f(0, np.uint8), fall=f(0, np.uint8), biome=f(0, np.uint8),
    )  # fmt: skip


def skriv(mappe: Path, lag: dict[str, np.ndarray], *objekter: tuple[int, int, int, str]) -> Path:
    """Skriver regionen og enkeltblokkene (x, y, z, blokk), og gir filen."""
    (mappe / "region").mkdir(exist_ok=True)
    for k, v in lag.items():
        np.save(mappe / f"{k}.npy", v)
    (mappe / "signs.json").write_text(json.dumps([]))
    lagre_objekter(mappe, np.array([(x, y, z, B[b]) for x, y, z, b in objekter], np.int32).reshape(-1, 4), 512)
    write_region((str(mappe), str(mappe / "region"), 0, 0, -64, 320, 3955))
    return mappe / "region" / "r.0.0.mca"
