# SPDX-License-Identifier: Apache-2.0
"""Skilt med stedsnavn."""

import numpy as np

from ..minecraft.blokker import B

# Navnetypene som får skilt, de viktigste først. Bare ett skilt per 25 blokker
REKKEFOLGE = [
    "",
    "By",
    "Tettsted",
    "Tettbebyggelse",
    "Bygdelag (bygd)",
    "Grend",
    "Kirke",
    "Flyplass",
    "Isbre",
    "Fjell",
    "Topp",
    "Ferjekai",
    "Havn",
    "Vann",
    "Tjern",
    "Ås",
    "Haug",
    "Vik i sjø",
    "Nes i sjø",
    "Dal",
    "Gammel bosettingsplass",
    "Slette",
    "Elv",
    "Fjord",
]


def skilt(L):
    """Setter ett skilt per sted, på nærmeste ledige landblokk."""
    g, s, shape, osm, add = L.g, L.g.s, L.g.shape, L.kart, L.legg
    h, land, ground, plant, occupied = L.h, L.land, L.ground, L.plant, L.occupied
    signs = []
    zt, xt = np.unravel_index(np.argmax(h), shape)
    taken = set()
    if not L.valg.utsnitt:
        osm.pts.insert(
            0,
            (g.w + (xt + 0.5) * s, g.n - (zt + 0.5) * s, {"name": L.omr.navn + "s høyeste punkt", "natural": "peak"}),
        )
    for x, y, tg in sorted(
        (q for q in osm.pts if q[2].get("kind", "") in REKKEFOLGE), key=lambda q: REKKEFOLGE.index(q[2].get("kind", ""))
    ):
        nm = tg.get("name:no") or tg.get("name", "")
        nm = nm.split(" - ")[0].split("/")[0].strip() or nm
        cx, cz = (int(v) for v in g.cell(x, y))
        if not nm or not (3 < cx < g.W - 3 and 3 < cz < g.H - 3):
            continue
        if any(q in taken for q in ((cx // 25 + i, cz // 25 + j) for i in (0,) for j in (0,))):
            continue
        taken.add((cx // 25, cz // 25))
        rr = max(3, int((900 if tg.get("kind") == "Fjord" else 200) / s))
        z0, x0 = max(0, cz - rr), max(0, cx - rr)
        free = land[z0 : cz + rr, x0 : cx + rr] & ~occupied[z0 : cz + rr, x0 : cx + rr]
        if not free.any():
            continue
        fz, fx = np.nonzero(free)
        i = np.argmin((fz + z0 - cz) ** 2 + (fx + x0 - cx) ** 2)
        cz, cx = int(fz[i] + z0), int(fx[i] + x0)
        signs.append(
            (
                cx,
                int(ground[cz, cx]) + 1,
                cz,
                nm,
                f"{round(float(h[cz, cx]))} moh."
                if tg.get("natural") == "peak" or tg.get("kind") in ("Fjell", "Topp")
                else "",
                tg.get("sami", ""),
            )
        )
        plant[cz, cx] = 0
    if signs:
        add(
            np.array([q[0] for q in signs]), np.array([q[1] for q in signs]), np.array([q[2] for q in signs]), B["sign"]
        )
    signs = list({q[:3]: q for q in signs}.values())
    L.skilt = signs
