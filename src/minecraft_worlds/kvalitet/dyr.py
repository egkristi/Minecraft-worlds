# SPDX-License-Identifier: Apache-2.0
"""Leser dyrene i den ferdige verdenen, slik Minecraft laster dem."""

import math
from pathlib import Path

import numpy as np

from .. import fasit, pakking
from ..liv.bakken import slag
from .maaling import Punkt

PAA_LAND = {"rein": "rein", "rein_lys": "rein", "sel": "sel", "sheep": "sau", "rabbit": "kanin"}
I_SJOEN = {"salmon": "laks", "cod": "torsk", "dolphin": "delfin"}


def les(verden: Path) -> list[tuple[str, tuple[int, int, int]]]:
    """(slag, blokken dyret står i) for hvert dyr på land og hver fisk. En modell av flere deler er ett dyr."""
    ut = {}
    for fil in sorted((verden / "entities").glob("r.*.mca")):
        for chunk in pakking.chunker(fil).values():
            for e in fasit.les_nbt(chunk)["Entities"]:
                if s := slag(e, PAA_LAND | I_SJOEN):
                    x, y, z = e["Pos"]
                    ut[s, round(x, 3), round(y, 3), round(z, 3)] = tuple(math.floor(v) for v in (x, y, z))
    return [(k[0], v) for k, v in sorted(ut.items())]


def blokkene(dyr: list) -> np.ndarray:
    return np.array([p for _, p in dyr], np.int32).reshape(-1, 3)


def feilplassert(slag: str, p: Punkt) -> str:
    """Hva som er galt med stedet dyret står, eller en tom tekst."""
    if slag in I_SJOEN:
        return "" if p.i_vann else "ikke i vann"
    if p.i_vann:
        return "i vann"
    if not p.fri:
        return "inne i noe"
    return "" if p.fast else "over vann" if p.over_vann else "i løse lufta"
