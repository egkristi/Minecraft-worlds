# SPDX-License-Identifier: Apache-2.0
"""Bergarter og mineralfunn.

Bergartssonene er TILNÆRMEDE, lagt etter faglitteraturen og ikke NGUs kartgrenser. En sone er et punkt med radius, eller en
linje med halv bredde.
"""

import numpy as np
from scipy import ndimage as ndi

from ..minecraft.blokker import B
from .rangering import pick, ranked
from .rutenett import stoy, til_lokal

ROCKS = {  # mørk -> lys, andelene summerer til 1
    "gabbro": [
        ("cobbled_deepslate", 0.07),
        ("tuff", 0.17),
        ("andesite", 0.22),
        ("stone", 0.32),
        ("cobblestone", 0.09),
        ("polished_andesite", 0.08),
        ("diorite", 0.05),
    ],
    "pyroksenitt": [
        ("blackstone", 0.12),
        ("cobbled_deepslate", 0.30),
        ("basalt", 0.15),
        ("tuff", 0.28),
        ("andesite", 0.15),
    ],
    "nefelinsyenitt": [
        ("andesite", 0.28),
        ("polished_andesite", 0.20),
        ("stone", 0.22),
        ("diorite", 0.28),
        ("calcite", 0.02),
    ],
    "kvartsitt": [
        ("cobbled_deepslate", 0.05),
        ("tuff", 0.12),
        ("andesite", 0.24),
        ("stone", 0.30),
        ("cobblestone", 0.08),
        ("granite", 0.03),
        ("polished_andesite", 0.08),
        ("diorite", 0.10),
    ],
    "marmor": [("dripstone_block", 0.10), ("stone", 0.22), ("diorite", 0.38), ("calcite", 0.30)],
    "haraldseng": [
        ("blackstone", 0.14),
        ("cobbled_deepslate", 0.20),
        ("andesite", 0.24),
        ("diorite", 0.24),
        ("calcite", 0.18),
    ],
    "karbonatitt": [("dripstone_block", 0.35), ("stone", 0.20), ("diorite", 0.30), ("calcite", 0.15)],
    "peridotitt": [
        ("cobbled_deepslate", 0.12),
        ("brown_terracotta", 0.20),
        ("dripstone_block", 0.38),
        ("granite", 0.30),
    ],
    "ukjent": [  # vanlig grått fjell, der ingen har sagt hva det er
        ("cobbled_deepslate", 0.06),
        ("tuff", 0.14),
        ("andesite", 0.24),
        ("stone", 0.36),
        ("cobblestone", 0.08),
        ("polished_andesite", 0.08),
        ("diorite", 0.04),
    ],
}


def berg(L):
    """Bart berg etter lyset i bildet, med egne bergarter i sonene, og ur under fjellveggene."""
    g, s, shape, rng, h, land, veg, slope, lum, blob = (
        L.g,
        L.g.s,
        L.g.shape,
        L.rng,
        L.h,
        L.land,
        L.veg,
        L.slope,
        L.lum,
        L.blob,
    )
    surf = np.full(shape, B["stone"], np.uint8)
    rock = land & ~veg
    if rock.any():
        felt = stoy(g, 24, 2)  # sammenhengende partier i stedet for prikker
        rk = ranked(lum, rock, 0.03, rng, L.terskler, "berg") + 0.05 * blob[rock] + 0.09 * felt[rock]
        del felt
        hr = h[rock]
        rk = np.clip(
            rk + np.where(slope[rock] > 36, 0.16 * np.sin(hr / 9 + 2 * np.sin(hr / 31)), 0), 0, 0.99999
        ).astype(np.float32)
        del hr  # lagdeling i bratte vegger
        surf[rock] = pick(rk, ROCKS[L.omr.berg])
        full = np.zeros(shape, np.float32)
        full[rock] = rk
        del rk
        for zone in L.omr.soner:
            pt = [tuple(float(v) for v in g.cell(*til_lokal(g.proj).transform(*p))) for p in zone.linje]
            R = zone.radius_m / s
            q = int(R * 1.4) + 4
            z0, z1 = max(0, int(min(p[1] for p in pt)) - q), min(g.H, int(max(p[1] for p in pt)) + q)
            x0, x1 = max(0, int(min(p[0] for p in pt)) - q), min(g.W, int(max(p[0] for p in pt)) + q)
            if z1 <= z0 or x1 <= x0:
                continue
            sl = np.s_[z0:z1, x0:x1]
            wob = ndi.zoom(rng.standard_normal(((z1 - z0) // 60 + 2, (x1 - x0) // 60 + 2)), 60, order=1)[
                : z1 - z0, : x1 - x0
            ]
            Z, X = np.arange(z0, z1)[:, None], np.arange(x0, x1)[None]
            dist = np.full((z1 - z0, x1 - x0), 1e9)
            for (ax, az_), (bx, bz) in zip(pt, pt[1:] or pt):  # avstand til linjestykket
                L2 = (bx - ax) ** 2 + (bz - az_) ** 2
                u = np.clip(((X - ax) * (bx - ax) + (Z - az_) * (bz - az_)) / L2, 0, 1) if L2 else 0
                dist = np.minimum(dist, np.hypot(X - ax - u * (bx - ax), Z - az_ - u * (bz - az_)))
            m = rock[sl] & (dist < R * (1 + 0.16 * wob) + rng.normal(0, min(3, R * 0.1), dist.shape))
            surf[sl][m] = pick(full[sl][m], ROCKS[zone.bergart])
        del full
        scree = (
            rock
            & (slope > 22)
            & (slope < 40)
            & (blob > -0.4)
            & ndi.maximum_filter(slope > 47, max(3, round(36 / s) | 1))
        )  # ur ligger under fjellvegger
        surf[scree] = np.where(rng.random(scree.sum()) < 0.6, B["gravel"], B["cobblestone"])
    L.surf, L.rock = surf, rock


def funn(L):
    """Mineralfunn i strandsonen, med skilt."""
    g, s, osm, land, surf = L.g, L.g.s, L.kart, L.land, L.surf
    for funnet in L.omr.funn:
        cx, cz = (int(v) for v in g.cell(*til_lokal(g.proj).transform(*funnet.punkt)))
        q = int(600 / s)
        if not (q < cx < g.W - q and q < cz < g.H - q):
            continue
        sl = np.s_[cz - q : cz + q, cx - q : cx + q]
        sh = land[sl] & ndi.binary_dilation(~land[sl])
        fz, fx = np.nonzero(sh)
        if not fz.size:
            continue
        i = np.argmin((fz - q) ** 2 + (fx - q) ** 2)
        Z, X = np.indices(sh.shape)
        near_ = land[sl] & (np.hypot(Z - fz[i], X - fx[i]) < max(2.5, 10 / s))
        surf[sl][near_] = B[funnet.blokk]
        osm.pts.append((g.w + (cx - q + fx[i] + 0.5) * s, g.n - (cz - q + fz[i] + 0.5) * s, {"name": funnet.navn}))
