# SPDX-License-Identifier: Apache-2.0
"""Datapakken som beveger dyrene og båtene, reiseboka, og menyen for lys og vær."""

import json
import math
from pathlib import Path

HVAL = 80  # steg i en pustesyklus, à et halvt sekund


def datapack(world, dp, navn, turns, pack_format, ruter=(), start=()):
    """dp er navnet på datapakken, og navn er navnet på verdenen. turns: hvor mange steg frie båter går før de snur. ruter: tidsplanene fra ruter.py. start: startsteg for båtene i rute."""
    p = Path(world) / "datapacks" / dp
    fn = p / "data" / dp / "function"
    fn.mkdir(parents=True, exist_ok=True)
    tg = p / "data/minecraft/tags/function"
    tg.mkdir(parents=True, exist_ok=True)
    (p / "pack.mcmeta").write_text(
        json.dumps(
            {
                "pack": {
                    "description": f"Liv i {navn}: hvaler, båter og ørn",
                    "pack_format": pack_format,
                    "supported_formats": {"min_inclusive": pack_format, "max_inclusive": 9999},
                    "min_format": pack_format,
                    "max_format": 9999,
                }
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf8",
    )
    (tg / "load.json").write_text(json.dumps({"values": [f"{dp}:start"]}))
    sel = lambda tag, sc="": f"@e[type=minecraft:block_display,tag={tag}{',scores={rs_t=' + sc + '}' if sc else ''}]"
    (fn / "start.mcfunction").write_text(
        f"scoreboard objectives add rs_t dummy\nschedule function {dp}:steg 10t replace\n"
    )
    (fn / "stopp.mcfunction").write_text(f"schedule clear {dp}:steg\n")
    a = [
        f"schedule function {dp}:steg 10t replace",
        "# Reiseboka til nye spillere",
        f"execute as @a[tag=!rs_bok] run function {dp}:bok",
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
        f"execute if entity @e[type=minecraft:block_display,tag=rs_liv,tag=!rs_klar,limit=1] run function {dp}:klar",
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
        f"execute as {sel('rs_rein', '0..30')} at @s run function {dp}:rein",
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
        a.append(f"execute as {sel(f'rs_rute{i}')} at @s run function {dp}:rute/{i}")
        d = fn / "rute"
        d.mkdir(exist_ok=True)
        ro = [f"execute if score @s rs_t matches {runde}.. run scoreboard players set @s rs_t 0"]
        for k in range(0, len(plan), 24):
            b = plan[k : k + 24]
            e = plan[k + 24][0] if k + 24 < len(plan) else runde
            ro.append(f"execute if score @s rs_t matches {b[0][0]}..{e - 1} run function {dp}:rute/{i}_{k // 24}")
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
        f"execute if score nordlys rs_t matches 1.. as @a at @s run function {dp}:nordlys_tegn",
        "execute if score nordlys rs_t matches 1.. run scoreboard players add nordlys rs_t 1",
        "execute if score nordlys rs_t matches 5.. run scoreboard players set nordlys rs_t 1",
    ]
    (fn / "steg.mcfunction").write_text("\n".join(a) + "\n", encoding="utf8")
    lys(fn, dp)


def lys(fn, dp):
    """Årstider og lys som velges i reiseboka. Spillregelen for døgnet byttet navn i 1.21.11, så begge variantene ligger klare."""
    (fn / "dogn_gammel.mcfunction").write_text("gamerule doDaylightCycle false\n")
    (fn / "dogn_ny.mcfunction").write_text("gamerule advance_time false\n")
    (fn / "gaar_gammel.mcfunction").write_text("gamerule doDaylightCycle true\n")
    (fn / "gaar_ny.mcfunction").write_text("gamerule advance_time true\n")
    stopp = [f"function {dp}:dogn_gammel", f"function {dp}:dogn_ny"]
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
        f"function {dp}:gaar_gammel\nfunction {dp}:gaar_ny\ntime set 5000\nweather clear 1000000\nscoreboard players set nordlys rs_t 0\n"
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


def reisebok(world, dp, navn, steder, sider):
    """Bok i spillet med klikkbar teleportering. Bokformatet ble endret i 1.21.5, så begge variantene ligger klare og spillet laster den som passer."""
    fn = Path(world) / "datapacks" / dp / "data" / dp / "function"
    per = 11
    bolker = [steder[i : i + per] for i in range(0, len(steder), per)]

    def side(ny):
        ut = [[{"text": t, "bold": b, "color": c} for t, b, c in s] for s in sider]
        for b in bolker:
            s = [{"text": "Reis til\n", "bold": True, "color": "dark_aqua"}]
            for sted, x, y, z in b:
                kom = f"/tp @s {x} {y} {z}"
                s.append(
                    {
                        "text": sted + "\n",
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
        for valg, f in MENY:
            kom = f"/function {dp}:{f}"
            s.append(
                {
                    "text": valg + "\n",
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
        f'give @s minecraft:written_book[minecraft:written_book_content={{title:"Reisebok",author:{js(navn)},pages:{js(side(True))}}}]\n',
        encoding="utf8",
    )
    (fn / "bok_gammel.mcfunction").write_text(
        f'give @s minecraft:written_book[minecraft:written_book_content={{title:"Reisebok",author:{js(navn)},pages:['
        + ",".join(esc(js(s)) for s in side(False))
        + "]}]\n",
        encoding="utf8",
    )
    (fn / "bok.mcfunction").write_text(
        f"function {dp}:bok_ny\nexecute unless items entity @s container.* minecraft:written_book run function {dp}:bok_gammel\n"
    )
