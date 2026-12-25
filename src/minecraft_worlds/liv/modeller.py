# SPDX-License-Identifier: Apache-2.0
"""Hvaler, delfiner, båter, ørn og rein, uten mods.

Modellene er satt sammen av block_display-enheter. Alle delene i en modell står i samme punkt og er forskjøvet i sin egen
transformasjon, så hele modellen kan svinge og flyttes som én ting. En liten datapakke flytter dem to ganger i sekundet.
Bare det som er lastet inn rundt spillerne, beveger seg. Små deler tegnes på kortere avstand enn store.
"""

import math

from ..minecraft.nbt import F32, I8, IA

F = lambda *v: tuple(float(x) for x in v)


def box(block, size, at, **props):
    """En boks midtstilt på at=(x, bunn, z). +z er framover."""
    return block, F(*size), F(at[0] - size[0] / 2, at[1], at[2] - size[2] / 2), props


def rot(part, axis, deg):
    """Samme del, vridd om sitt eget hjørne."""
    h = math.radians(deg) / 2
    q = [0.0, 0.0, 0.0, math.cos(h)]
    q["xyz".index(axis)] = math.sin(h)
    return (*part[:4], q)


def whale(back, belly, k, fin):
    """Hval: hode, kropp som smalner av, halefinne, luffer og ryggfinne. k er størrelse, fin er høyden på ryggfinnen."""
    b = lambda bl, s, a: box(bl, [v * k for v in s], [v * k for v in a])
    return [
        b(back, (1.9, 1.2, 2.6), (0, 0.7, 2.6)),
        b(back, (1.5, 0.9, 1.2), (0, 0.7, 4.4)),
        b(belly, (1.7, 0.7, 3.4), (0, 0.15, 2.9)),
        b(back, (2.1, 1.5, 3.2), (0, 0.5, -0.2)),
        b(belly, (1.9, 0.5, 2.8), (0, 0.1, 0)),
        b(back, (1.5, 1.1, 2.2), (0, 0.6, -2.8)),
        b(back, (0.9, 0.7, 1.9), (0, 0.8, -4.7)),
        b(back, (3.6, 0.22, 0.9), (0, 1.0, -5.9)),
        b(back, (1.0, 0.2, 0.7), (-1.6, 1.0, -6.4)),
        b(back, (1.0, 0.2, 0.7), (1.6, 1.0, -6.4)),
        b(belly, (1.9, 0.2, 0.8), (-1.8, 0.5, 1.6)),
        b(belly, (1.9, 0.2, 0.8), (1.8, 0.5, 1.6)),
        b(back, (0.22, fin, 0.8), (0, 1.95, -1.1)),
    ]


def orca():
    p = whale("black_concrete", "white_concrete", 0.75, 1.5)
    return p + [
        box("white_concrete", (0.1, 0.3, 0.6), (-0.75, 1.0, 2.9)),
        box("white_concrete", (0.1, 0.3, 0.6), (0.75, 1.0, 2.9)),
        box("light_gray_concrete", (1.1, 0.12, 0.7), (0, 1.5, -1.3)),
    ]


def ship(L, W, hull, stripe, decks, house, funnel, bow=True, house_at=0.0):
    """Skip med skrog, vannlinje, dekk, overbygg og skorstein. L og W i blokker."""
    p = [
        box("black_concrete", (W, 0.7, L), (0, -0.6, 0)),
        box(hull, (W, 1.5, L), (0, 0.1, 0)),
        box(stripe, (W + 0.06, 0.3, L), (0, 0.9, 0)),
        box("spruce_planks", (W - 0.3, 0.1, L - 0.4), (0, 1.6, 0)),
    ]
    if bow:
        p += [
            box(hull, (W * 0.72, 1.7, L * 0.07), (0, 0.1, L * 0.53)),
            box(hull, (W * 0.4, 1.9, L * 0.06), (0, 0.1, L * 0.59)),
        ]
    y = 1.7
    for i in range(decks):
        l = L * house * (1 - 0.12 * i)
        p += [
            box("white_concrete", (W * (0.92 - 0.06 * i), 1.0, l), (0, y, house_at * L)),
            box("black_stained_glass", (W * (0.92 - 0.06 * i) + 0.06, 0.35, l * 0.94), (0, y + 0.4, house_at * L)),
        ]
        y += 1.0
    return p + [
        box(funnel, (W * 0.3, 1.5, max(0.8, L * 0.06)), (0, y, house_at * L - L * house * 0.22)),
        box("iron_block", (0.12, 2.2, 0.12), (0, y, house_at * L + L * house * 0.3)),
        box("sea_lantern", (0.3, 0.3, 0.3), (0, y + 2.2, house_at * L + L * house * 0.3)),
        box("sea_lantern", (0.2, 0.2, 0.2), (0, 1.8, -L * 0.47)),
    ]  # topplys og akterlys


def sjark(col):
    return [
        box(col, (1.8, 1.0, 5.4), (0, -0.2, 0)),
        box(col, (1.2, 1.2, 0.8), (0, -0.2, 3.0)),
        box(col, (0.6, 1.3, 0.6), (0, -0.2, 3.6)),
        box("spruce_planks", (1.6, 0.1, 5.2), (0, 0.8, 0)),
        box("white_concrete", (1.4, 1.5, 1.5), (0, 0.85, 0.9)),
        box("black_stained_glass", (1.46, 0.5, 1.56), (0, 1.55, 0.9)),
        box("oak_planks", (0.14, 3.2, 0.14), (0, 0.9, -0.6)),
        box("oak_planks", (0.1, 0.1, 2.4), (0, 2.8, -1.7)),
        box("orange_concrete", (0.8, 0.5, 0.8), (0, 0.9, -1.6)),
        box("sea_lantern", (0.22, 0.22, 0.22), (0, 4.1, -0.6)),
    ]


def seilbat():
    p = [
        box("white_concrete", (1.7, 0.9, 5.6), (0, -0.2, 0)),
        box("white_concrete", (1.0, 1.0, 1.0), (0, -0.2, 3.2)),
        box("oak_planks", (1.4, 0.1, 5.0), (0, 0.7, 0)),
        box("white_concrete", (1.0, 0.5, 2.0), (0, 0.75, 0.4)),
        box("iron_block", (0.14, 9.0, 0.14), (0, 0.7, 0.9)),
    ]
    for i in range(6):
        p.append(box("white_wool", (0.07, 1.2, 3.2 - i * 0.5), (0, 1.8 + i * 1.2, 0.8 - (3.2 - i * 0.5) / 2)))
    return p + [
        box("white_wool", (0.07, 1.1, 2.0 - i * 0.45), (0, 1.6 + i * 1.1, 1.0 + (2.0 - i * 0.45) / 2)) for i in range(4)
    ]


def hurtigbat():
    return [
        box("white_concrete", (1.0, 1.2, 9), (-1.5, -0.2, 0)),
        box("white_concrete", (1.0, 1.2, 9), (1.5, -0.2, 0)),
        box("red_concrete", (4.1, 0.35, 9.05), (0, 0.9, 0)),
        box("white_concrete", (3.8, 1.6, 7.4), (0, 1.2, -0.4)),
        box("black_stained_glass", (3.86, 0.6, 7.0), (0, 1.8, -0.4)),
        box("white_concrete", (2.6, 1.0, 2.4), (0, 2.8, 1.2)),
        box("black_stained_glass", (2.66, 0.5, 2.46), (0, 3.1, 1.2)),
        box("sea_lantern", (0.3, 0.3, 0.3), (0, 3.8, 1.2)),
        box("sea_lantern", (0.2, 0.2, 0.2), (0, 1.3, -4.4)),
    ]


def rein(body):
    legs = [box("brown_terracotta", (0.14, 0.8, 0.14), (x, 0, z)) for x in (-0.2, 0.2) for z in (-0.5, 0.5)]
    horn = [
        rot(box("stripped_oak_log", (0.07, 0.9, 0.07), (x, 1.85, 0.85)), "z", -a) for x, a in ((-0.15, -25), (0.15, 25))
    ] + [box("stripped_oak_log", (0.07, 0.07, 0.45), (x, 2.3, 0.95)) for x in (-0.4, 0.4)]
    return (
        legs
        + horn
        + [
            box(body, (0.55, 0.6, 1.4), (0, 0.75, 0)),
            box("white_wool", (0.5, 0.4, 0.3), (0, 1.1, 0.7)),
            box(body, (0.32, 0.36, 0.6), (0, 1.5, 0.95)),
            box("white_wool", (0.3, 0.3, 0.12), (0, 1.0, -0.72)),
        ]
    )


def orn():
    return [
        box("brown_terracotta", (0.7, 0.5, 1.9), (0, 0, 0)),
        box("white_wool", (0.45, 0.45, 0.5), (0, 0.1, 1.15)),
        box("yellow_terracotta", (0.2, 0.2, 0.35), (0, 0.15, 1.5)),
        box("white_wool", (0.9, 0.12, 0.7), (0, 0.1, -1.2)),
        rot(box("dark_oak_planks", (2.6, 0.12, 1.0), (1.6, 0.3, 0.1)), "z", 9),
        rot(box("dark_oak_planks", (2.6, 0.12, 1.0), (-1.6, 0.7, 0.1)), "z", -9),
    ]


def merd(radius=5.2):
    """Oppdrettsmerd: ring, gangbane og not. Ring av korte biter. radius er i blokker."""
    p = []
    n = 8
    lengde = 2 * radius * math.tan(math.pi / n) + 0.5
    for i in range(n):  # åtte rette sider, vridd rundt midten: 24 deler i stedet for 60
        a = 2 * math.pi * i / n
        h = a / 2
        q = [0.0, math.sin(h), 0.0, math.cos(h)]
        for bl, (b, hh, d), y in (
            ("black_concrete", (lengde, 0.35, 0.9), 0.0),
            ("light_gray_concrete", (lengde * 0.96, 0.12, 0.12), 1.0),
            ("black_stained_glass", (lengde * 0.96, 6.0, 0.12), -6.0),
        ):
            u, w = -b / 2, radius - d / 2
            p.append(
                (bl, F(b, hh, d), F(u * math.cos(a) + w * math.sin(a), y, -u * math.sin(a) + w * math.cos(a)), {}, q)
            )
    return p


def forflate():
    """Fôrflåte på omtrent 36 x 18 meter, med siloer foran og styrhus bak."""
    return [
        box("gray_concrete", (4.4, 1.5, 9.0), (0, -0.6, 0)),
        box("light_gray_concrete", (4.5, 0.2, 9.1), (0, 0.9, 0)),
        box("white_concrete", (3.6, 1.5, 3.4), (0, 1.1, -2.4)),
        box("black_stained_glass", (3.66, 0.5, 3.46), (0, 1.8, -2.4)),
        box("white_concrete", (2.4, 0.9, 1.8), (0, 2.6, -2.2)),
        box("black_stained_glass", (2.46, 0.45, 1.86), (0, 2.9, -2.2)),
        box("light_blue_concrete", (3.4, 1.0, 3.6), (0, 1.1, 2.0)),
        box("iron_block", (0.12, 1.8, 0.12), (0, 3.5, -2.2)),
        box("sea_lantern", (0.3, 0.3, 0.3), (0, 5.3, -2.2)),
    ]


def maake():
    return [
        box("white_concrete", (0.22, 0.18, 0.6), (0, 0, 0)),
        box("light_gray_concrete", (1.5, 0.05, 0.28), (0, 0.12, 0.02)),
        box("yellow_terracotta", (0.06, 0.06, 0.14), (0, 0.05, 0.36)),
        box("black_concrete", (0.16, 0.06, 0.1), (0.8, 0.115, 0.02)),
        box("black_concrete", (0.16, 0.06, 0.1), (-0.8, 0.115, 0.02)),
    ]


def sel():
    return [
        box("gray_concrete", (0.6, 0.45, 1.2), (0, 0, 0)),
        box("gray_concrete", (0.45, 0.4, 0.5), (0, 0.25, 0.75)),
        box("light_gray_concrete", (0.4, 0.3, 0.7), (0, 0, -0.9)),
        box("gray_concrete", (0.8, 0.08, 0.3), (0, 0, -1.35)),
        box("black_concrete", (0.08, 0.08, 0.04), (0, 0.42, 1.0)),
    ]


def fyr():
    return [
        box("white_concrete", (1.3, 2.6, 1.3), (0, 0, 0)),
        box("red_concrete", (1.36, 0.7, 1.36), (0, 1.0, 0)),
        box("sea_lantern", (0.8, 0.8, 0.8), (0, 2.6, 0)),
        box("red_concrete", (1.2, 0.35, 1.2), (0, 3.4, 0)),
    ]


MODELS = {
    "fyr": fyr(),
    "knolhval": whale("gray_concrete", "light_gray_concrete", 1.25, 0.5),
    "finnhval": whale("deepslate", "white_concrete", 1.7, 0.6),
    "spekkhogger": orca(),
    "ferge": ship(20, 5, "white_concrete", "blue_concrete", 2, 0.55, "blue_concrete", bow=False),
    "kystskip": ship(32, 6, "black_concrete", "red_concrete", 4, 0.72, "red_concrete"),
    "frakteskip": ship(24, 5, "blue_concrete", "white_concrete", 3, 0.18, "orange_concrete", house_at=-0.36)
    + [
        box(c, (3.8, 1.5, 3.2), (0, 1.7, z))
        for c, z in (
            ("red_terracotta", -2),
            ("green_concrete", 1.5),
            ("orange_concrete", 5),
            ("light_gray_concrete", 8.5),
        )
    ],
    "bronnbat": ship(18, 5, "red_concrete", "white_concrete", 2, 0.3, "white_concrete", house_at=0.28),
    "hurtigbat": hurtigbat(),
    "seilbat": seilbat(),
    "sjark_bla": sjark("blue_concrete"),
    "sjark_hvit": sjark("white_concrete"),
    "sjark_rod": sjark("red_concrete"),
    "rein": rein("brown_wool"),
    "rein_lys": rein("light_gray_wool"),
    "orn": orn(),
    "merd": merd(),
    "merd_liten": merd(2.6),
    "forflate": forflate(),
    "maake": maake(),
    "sel": sel(),
    "nise": whale("gray_concrete", "white_concrete", 0.3, 0.5),
}

# Hvor langt unna en del tegnes, i enheter à 64 blokker, etter modell og hvor stor delen er
REKKE = {
    "rein": 2.5,
    "rein_lys": 2.5,
    "merd": 4,
    "merd_liten": 3,
    "maake": 1.5,
    "sel": 1.5,
    "nise": 2,
    "orn": 5,
    "fyr": 12,
}


def storrelse(kind: str) -> tuple[float, float]:
    """Lengde og bredde av en båt, i blokker. Hver del har størrelsen sin og hjørnet den begynner i."""
    ytterst = lambda k: 2 * max(max(-fra[k], fra[k] + maal[k]) for _, maal, fra, *_ in MODELS[kind])
    return ytterst(2), ytterst(0)


# Plassene på dekket foran overbygget: (til siden, opp, fram) fra midten av båten. Det er én på hver side
SETER = {"hurtigbat": (0.8, 1.25, 3.9), "ferge": (1.2, 1.7, 7.5), "kystskip": (1.4, 1.7, 13.5)}


def rekkevidde(kind, size):
    return min(12.0, REKKE.get(kind, 12), max(1.5, 3.2 * max(size) ** 0.8))


def entities(kind, pos, yaw, tags, rnd, rot_tags=()):
    """Modellen som liste av block_display-enheter i ett punkt."""
    out = []
    f = lambda v: [F32(x) for x in v]
    for i, part in enumerate(MODELS[kind]):
        block, size, at, props = part[:4]
        q = part[4] if len(part) > 4 else [0, 0, 0, 1]
        st = {"Name": "minecraft:" + block}
        if block in ("stripped_oak_log",):
            props = {"axis": "y"}
        if props:
            st["Properties"] = props
        out.append(
            {
                "id": "minecraft:block_display",
                "Pos": [float(v) for v in pos],
                "Motion": [0.0, 0.0, 0.0],
                "Rotation": f((yaw, 0)),
                "UUID": IA(rnd.randrange(-(2**31), 2**31) for _ in range(4)),
                "Tags": ["rs", "rs_" + kind, *tags] + (["rs_rot", *rot_tags] if i == 0 else []),
                "block_state": st,
                "view_range": F32(12 if block == "sea_lantern" else rekkevidde(kind, size)),
                "teleport_duration": 10,
                "shadow_radius": F32(0),
                **({"brightness": {"sky": 15, "block": 15}} if block == "sea_lantern" else {}),
                "transformation": {
                    "left_rotation": f(q),
                    "right_rotation": f((0, 0, 0, 1)),
                    "translation": f(at),
                    "scale": f(size),
                },
            }
        )
    return out


def animal(kind, pos, rnd, name=None, **nbt):
    e = {
        "id": "minecraft:" + kind,
        "Pos": [float(v) for v in pos],
        "Motion": [0.0, 0.0, 0.0],
        "Rotation": [F32(rnd.uniform(0, 360)), F32(0)],
        "UUID": IA(rnd.randrange(-(2**31), 2**31) for _ in range(4)),
        "PersistenceRequired": I8(1),
        "Tags": ["rs_dyr"],
        **nbt,
    }
    return e
