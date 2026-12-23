"""Hvaler, delfiner, båter, ørn og rein til Rognsund-verdenen, uten mods.

Modellene er satt sammen av block_display-enheter. Alle delene i en modell står i samme punkt og er forskjøvet i sin egen
transformasjon, så hele modellen kan svinge og flyttes som én ting. En liten datapakke flytter dem to ganger i sekundet.
Bare det som er lastet inn rundt spillerne, beveger seg. Små deler tegnes på kortere avstand enn store.
"""

import json
from pathlib import Path

DP = "rognsund_liv"
F = lambda *v: tuple(float(x) for x in v)


def box(block, size, at, **props):
    """En boks midtstilt på at=(x, bunn, z). +z er framover."""
    return block, F(*size), F(at[0] - size[0] / 2, at[1], at[2] - size[2] / 2), props


def rot(part, axis, deg):
    """Samme del, vridd om sitt eget hjørne."""
    import math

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


def merd():
    """Oppdrettsmerd: ring, gangbane og not. Ring av korte biter."""
    import math

    p = []
    n = 8
    lengde = 2 * 5.2 * math.tan(math.pi / n) + 0.5
    for i in range(n):  # åtte rette sider, vridd rundt midten: 24 deler i stedet for 60
        a = 2 * math.pi * i / n
        h = a / 2
        q = [0.0, math.sin(h), 0.0, math.cos(h)]
        for bl, (b, hh, d), y in (
            ("black_concrete", (lengde, 0.35, 0.9), 0.0),
            ("light_gray_concrete", (lengde * 0.96, 0.12, 0.12), 1.0),
            ("black_stained_glass", (lengde * 0.96, 6.0, 0.12), -6.0),
        ):
            u, w = -b / 2, 5.2 - d / 2
            p.append(
                (bl, F(b, hh, d), F(u * math.cos(a) + w * math.sin(a), y, -u * math.sin(a) + w * math.cos(a)), {}, q)
            )
    return p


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
    "maake": maake(),
    "sel": sel(),
    "nise": whale("gray_concrete", "white_concrete", 0.3, 0.5),
}

# Hvor langt unna en del tegnes, i enheter à 64 blokker, etter modell og hvor stor delen er
REKKE = {"rein": 2.5, "rein_lys": 2.5, "merd": 4, "maake": 1.5, "sel": 1.5, "nise": 2, "orn": 5, "fyr": 12}


def rekkevidde(kind, size):
    return min(12.0, REKKE.get(kind, 12), max(1.5, 3.2 * max(size) ** 0.8))


def entities(M, kind, pos, yaw, tags, rnd, rot_tags=()):
    """Modellen som liste av block_display-enheter i ett punkt."""
    out = []
    f = lambda v: [M.F32(x) for x in v]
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
                "UUID": M.IA(rnd.randrange(-(2**31), 2**31) for _ in range(4)),
                "Tags": ["rs", "rs_" + kind, *tags] + (["rs_rot", *rot_tags] if i == 0 else []),
                "block_state": st,
                "view_range": M.F32(12 if block == "sea_lantern" else rekkevidde(kind, size)),
                "teleport_duration": 10,
                "shadow_radius": M.F32(0),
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


def animal(M, kind, pos, rnd, name=None, **nbt):
    e = {
        "id": "minecraft:" + kind,
        "Pos": [float(v) for v in pos],
        "Motion": [0.0, 0.0, 0.0],
        "Rotation": [M.F32(rnd.uniform(0, 360)), M.F32(0)],
        "UUID": M.IA(rnd.randrange(-(2**31), 2**31) for _ in range(4)),
        "PersistenceRequired": M.I8(1),
        "Tags": ["rs_dyr"],
        **nbt,
    }
    return e


HVAL = 80  # steg i en pustesyklus, à et halvt sekund


def datapack(world, turns, ruter=(), start=()):
    """turns: hvor mange steg frie båter går før de snur. ruter: tidsplanene fra ruter.py. start: startsteg for båtene i rute."""
    p = Path(world) / "datapacks" / DP
    fn = p / "data" / DP / "function"
    fn.mkdir(parents=True, exist_ok=True)
    tg = p / "data/minecraft/tags/function"
    tg.mkdir(parents=True, exist_ok=True)
    (p / "pack.mcmeta").write_text(
        json.dumps(
            {
                "pack": {
                    "description": "Liv i Rognsund: hvaler, båter og ørn",
                    "pack_format": 48,
                    "supported_formats": {"min_inclusive": 48, "max_inclusive": 9999},
                    "min_format": 48,
                    "max_format": 9999,
                }
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf8",
    )
    (tg / "load.json").write_text(json.dumps({"values": [f"{DP}:start"]}))
    sel = lambda tag, sc="": f"@e[type=minecraft:block_display,tag={tag}{',scores={rs_t=' + sc + '}' if sc else ''}]"
    (fn / "start.mcfunction").write_text(
        f"scoreboard objectives add rs_t dummy\nschedule function {DP}:steg 10t replace\n"
    )
    (fn / "stopp.mcfunction").write_text(f"schedule clear {DP}:steg\n")
    a = [
        f"schedule function {DP}:steg 10t replace",
        "# Reiseboka til nye spillere",
        f"execute as @a[tag=!rs_bok] run function {DP}:bok",
        "tag @a[tag=!rs_bok] add rs_bok",
        "",
        "# Ulik fase, så ikke alle puster samtidig",
    ]
    klar = (
        [
            f"scoreboard players set @e[type=minecraft:block_display,tag=rs_f{f},tag=!rs_klar] rs_t {f}"
            for f in (20, 40, 60)
        ]
        + [
            f"scoreboard players set @e[type=minecraft:block_display,tag=rs_s{t},tag=!rs_klar] rs_t {t}"
            for t in sorted(set(start))
            if t
        ]
        + ["tag @e[type=minecraft:block_display,tag=rs_liv,tag=!rs_klar] add rs_klar"]
    )
    (fn / "klar.mcfunction").write_text("\n".join(klar) + "\n")
    a += [
        f"execute if entity @e[type=minecraft:block_display,tag=rs_liv,tag=!rs_klar,limit=1] run function {DP}:klar",
        "",
        "# Bare det som er lastet inn rundt spillerne beveger seg",
        f"scoreboard players add {sel('rs_liv')} rs_t 1",
        "",
        "# Hvaler i ring: opp for å puste, ned igjen",
    ]
    a += [
        f"execute as {sel('rs_hval')} at @s rotated ~ 0 run tp @s ^ ^ ^1.1 ~2.5 0",
        f"execute as {sel('rs_finn')} at @s rotated ~ 0 run tp @s ^ ^ ^1.4 ~1 0",
        f"execute as {sel('rs_flokk')} at @s rotated ~ 0 run tp @s ^ ^ ^1.7 ~2.5 0",
        f"execute as {sel('rs_nise')} at @s rotated ~ 0 run tp @s ^ ^ ^0.9 ~3 0",
        f"execute as {sel('rs_nise', '0..')} at @s if score @s rs_t matches 10 run tp @s ~ ~0.9 ~ ~ -12",
        f"execute as {sel('rs_nise', '12')} at @s run tp @s ~ ~-0.9 ~ ~ 14",
        f"scoreboard players set {sel('rs_nise', '16..')} rs_t 0",
        f"execute as {sel('rs_dykk', '30..33')} at @s run tp @s ~ ~1 ~ ~ -14",
        f"execute as {sel('rs_dykk', '50..53')} at @s run tp @s ~ ~-1 ~ ~ 16",
        f"execute at {sel('rs_blas', '35..38')} run particle minecraft:cloud ^ ^4 ^4 0.15 1.4 0.15 0.02 25 force",
        f"execute at {sel('rs_blas', '35')} run playsound minecraft:entity.dolphin.blow_hole neutral @a ~ ~ ~ 5 0.5",
        "",
        "# Knølhval og spekkhogger som hopper",
    ]
    for t, (dy, pitch) in enumerate([(3, -50), (3, -40), (2, -15), (-2, 15), (-3, 40), (-3, 50)]):
        a.append(f"execute as {sel('rs_hopp', str(42 + t))} at @s run tp @s ~ ~{dy} ~ ~ {pitch}")
    a += [
        f"execute at {sel('rs_hopprot', '48')} run particle minecraft:splash ~ ~3 ~ 3 0.6 3 0.3 250 force",
        f"execute at {sel('rs_hopprot', '48')} run playsound minecraft:entity.generic.splash neutral @a ~ ~ ~ 6 0.6",
        f"scoreboard players set {sel('rs_dykk', f'{HVAL}..')} rs_t 0",
        "",
        "# Ørn i ring",
        f"execute as {sel('rs_orn')} at @s rotated ~ 0 run tp @s ^ ^ ^1.3 ~4 0",
        f"execute as {sel('rs_maake')} at @s rotated ~ 0 run tp @s ^ ^ ^0.7 ~7 0",
        "",
        "# Rein: går litt, beiter litt, og følger bakken",
        f"execute as {sel('rs_rein', '0..30')} at @s run function {DP}:rein",
        f"scoreboard players set {sel('rs_rein', '80..')} rs_t 0",
        "",
        "# Båter i rute, se ruter.py",
    ]
    (fn / "rein.mcfunction").write_text(
        "\n".join(
            [
                "tp @s ^ ^ ^0.25 ~6 0",
                "# opp og ned med bakken, men ikke opp i trærne",
                "execute at @s unless block ~ ~ ~ #minecraft:replaceable unless block ~ ~ ~ #minecraft:leaves unless block ~ ~ ~ #minecraft:logs unless block ~ ~ ~ #minecraft:all_signs run return run tp @s ~ ~1 ~",
                "execute at @s if block ~ ~-1 ~ #minecraft:replaceable unless block ~ ~-1 ~ minecraft:water run tp @s ~ ~-1 ~",
                "execute at @s if block ~ ~-1 ~ #minecraft:leaves run tp @s ~ ~-1 ~",
            ]
        )
        + "\n"
    )
    for i, (plan, runde) in enumerate(ruter):
        a.append(f"execute as {sel(f'rs_rute{i}')} at @s run function {DP}:rute/{i}")
        d = fn / "rute"
        d.mkdir(exist_ok=True)
        ro = [f"execute if score @s rs_t matches {runde}.. run scoreboard players set @s rs_t 0"]
        for k in range(0, len(plan), 24):
            b = plan[k : k + 24]
            e = plan[k + 24][0] if k + 24 < len(plan) else runde
            ro.append(f"execute if score @s rs_t matches {b[0][0]}..{e - 1} run function {DP}:rute/{i}_{k // 24}")
            de = []
            for q, (t, x, z, yaw, v) in enumerate(b):
                n = b[q + 1][0] if q + 1 < len(b) else e
                de.append(f"execute if score @s rs_t matches {t} run return run tp @s {x:.2f} ~ {z:.2f} {yaw:.1f} 0")
                if n - t > 1 and v > 0.01:
                    de.append(f"execute if score @s rs_t matches {t + 1}..{n - 1} run return run tp @s ^ ^ ^{v:.3f}")
            (d / f"{i}_{k // 24}.mcfunction").write_text("\n".join(de) + "\n")
        (d / f"{i}.mcfunction").write_text("\n".join(ro) + "\n")
    a += ["", "# Andre båter fram og tilbake, med en jevn sving i hver ende"]
    for v, q in ((1, 0.6), (2, 1.1), (3, 1.9)):
        a.append(f"execute as {sel(f'rs_fart{v}')} at @s rotated ~ 0 run tp @s ^ ^ ^{q}")
    for n in sorted(turns):
        a += [
            f"execute as {sel(f'rs_snu{n}', f'{n}..')} at @s run tp @s ~ ~ ~ ~15 0",
            f"scoreboard players set {sel(f'rs_snu{n}', f'{n + 11}..')} rs_t 0",
        ]
    a.append(
        "execute at @e[type=minecraft:block_display,tag=rs_kjolvann] run particle minecraft:splash ^ ^0.5 ^-4 1.2 0.1 1 0.1 12 normal"
    )
    a += [
        "",
        "# Nordlys når det er slått på fra reiseboka",
        f"execute if score nordlys rs_t matches 1.. as @a at @s run function {DP}:nordlys_tegn",
        "execute if score nordlys rs_t matches 1.. run scoreboard players add nordlys rs_t 1",
        "execute if score nordlys rs_t matches 5.. run scoreboard players set nordlys rs_t 1",
    ]
    (fn / "steg.mcfunction").write_text("\n".join(a) + "\n", encoding="utf8")
    lys(fn)


def lys(fn):
    """Årstider og lys som velges i reiseboka. Spillregelen for døgnet byttet navn i 1.21.11, så begge variantene ligger klare."""
    import math

    (fn / "dogn_gammel.mcfunction").write_text("gamerule doDaylightCycle false\n")
    (fn / "dogn_ny.mcfunction").write_text("gamerule advance_time false\n")
    (fn / "gaar_gammel.mcfunction").write_text("gamerule doDaylightCycle true\n")
    (fn / "gaar_ny.mcfunction").write_text("gamerule advance_time true\n")
    stopp = [f"function {DP}:dogn_gammel", f"function {DP}:dogn_ny"]
    for navn, tid, nord, vaer in (
        ("midnattssol", 23200, 0, "clear"),
        ("morketid", 13400, 0, "clear"),
        ("nordlys", 18000, 1, "clear"),
        ("uvaer", 9000, 0, "rain"),
    ):
        (fn / f"{navn}.mcfunction").write_text(
            "\n".join(
                stopp + [f"time set {tid}", f"weather {vaer} 1000000", f"scoreboard players set nordlys rs_t {nord}"]
            )
            + "\n"
        )
    (fn / "vanlig.mcfunction").write_text(
        f"function {DP}:gaar_gammel\nfunction {DP}:gaar_ny\ntime set 5000\nweather clear 1000000\nscoreboard players set nordlys rs_t 0\n"
    )
    t = ["# Bølgende gardiner av lys mot nord, tegnet på nytt hvert halve sekund"]
    for f in range(4):
        for i in range(-9, 10):
            x = i * 5
            z = -38 - 9 * math.sin(i * 0.55 + f * math.pi / 2)
            y = 34 + 4 * math.sin(i * 0.8 + f)
            t.append(
                f"execute if score nordlys rs_t matches {f + 1} positioned ~{x} ~{y:.1f} ~{z:.1f} run particle minecraft:dust{{color:[0.25,1.0,0.55],scale:4.0}} ~ ~ ~ 1.6 3.5 0.6 0 9 force @s"
            )
            if i % 2:
                t.append(
                    f"execute if score nordlys rs_t matches {f + 1} positioned ~{x} ~{y + 9:.1f} ~{z:.1f} run particle minecraft:dust{{color:[0.65,0.3,0.95],scale:4.0}} ~ ~ ~ 1.6 2.5 0.6 0 5 force @s"
                )
    (fn / "nordlys_tegn.mcfunction").write_text("\n".join(t) + "\n")


MENY = [
    ("Vanlig døgn", "vanlig"),
    ("Midnattssol", "midnattssol"),
    ("Mørketid", "morketid"),
    ("Nordlys", "nordlys"),
    ("Uvær", "uvaer"),
    ("Stopp dyr og båter", "stopp"),
    ("Start dyr og båter", "start"),
]


def reisebok(world, steder, sider):
    """Bok i spillet med klikkbar teleportering. Bokformatet ble endret i 1.21.5, så begge variantene ligger klare og spillet laster den som passer."""
    fn = Path(world) / "datapacks" / DP / "data" / DP / "function"
    per = 11
    bolker = [steder[i : i + per] for i in range(0, len(steder), per)]

    def side(ny):
        ut = [[{"text": t, "bold": b, "color": c} for t, b, c in s] for s in sider]
        for b in bolker:
            s = [{"text": "Reis til\n", "bold": True, "color": "dark_aqua"}]
            for navn, x, y, z in b:
                kom = f"/tp @s {x} {y} {z}"
                s.append(
                    {
                        "text": navn + "\n",
                        "color": "blue",
                        "bold": False,
                        **(
                            {"click_event": {"action": "run_command", "command": kom}}
                            if ny
                            else {"clickEvent": {"action": "run_command", "value": kom}}
                        ),
                    }
                )
            ut.append(s)
        s = [{"text": "Lys og vær\n\n", "bold": True, "color": "dark_aqua"}]
        for navn, f in MENY:
            kom = f"/function {DP}:{f}"
            s.append(
                {
                    "text": navn + "\n",
                    "color": "blue",
                    "bold": False,
                    **(
                        {"click_event": {"action": "run_command", "command": kom}}
                        if ny
                        else {"clickEvent": {"action": "run_command", "value": kom}}
                    ),
                }
            )
        return ut + [s]

    js = lambda v: json.dumps(v, ensure_ascii=False)
    esc = lambda s: "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"
    (fn / "bok_ny.mcfunction").write_text(
        f'give @s minecraft:written_book[minecraft:written_book_content={{title:"Reisebok",author:"Rognsund",pages:{js(side(True))}}}]\n',
        encoding="utf8",
    )
    (fn / "bok_gammel.mcfunction").write_text(
        'give @s minecraft:written_book[minecraft:written_book_content={title:"Reisebok",author:"Rognsund",pages:['
        + ",".join(esc(js(s)) for s in side(False))
        + "]}]\n",
        encoding="utf8",
    )
    (fn / "bok.mcfunction").write_text(
        f"function {DP}:bok_ny\nexecute unless items entity @s container.* minecraft:written_book run function {DP}:bok_gammel\n"
    )


def write_entities(M, world, ents):
    """Skriver entities/r.x.z.mca."""
    import struct, zlib

    d = Path(world) / "entities"
    d.mkdir(exist_ok=True)
    by = {}
    for e in ents:
        x, _, z = e["Pos"]
        by.setdefault((int(x // 16), int(z // 16)), []).append(e)
    reg = {}
    for (cx, cz), v in by.items():
        reg.setdefault((cx >> 5, cz >> 5), []).append((cx, cz, v))
    for (rx, rz), cs in reg.items():
        loc, body, sect = bytearray(8192), [], 2
        for cx, cz, v in cs:
            c = zlib.compress(M.nbt({"DataVersion": M.DATAVERSION, "Position": M.IA((cx, cz)), "Entities": v}))
            c = struct.pack(">IB", len(c) + 1, 2) + c
            k = -(-len(c) // 4096)
            struct.pack_into(">I", loc, ((cz & 31) * 32 + (cx & 31)) * 4, sect << 8 | k)
            body.append(c.ljust(k * 4096, b"\0"))
            sect += k
        (d / f"r.{rx}.{rz}.mca").write_bytes(bytes(loc) + b"".join(body))
