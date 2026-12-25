# SPDX-License-Identifier: Apache-2.0
"""Kommandoene for båtene i rute.

Alle båtene følger én klokke som går så lenge datapakken går. Hver båt har et steg i ruteplanen, og det telles videre også
når ingen er i nærheten. Modellen settes inn der planen sier når en spiller kommer nær, og tas bort når alle har dratt. Slik
er båten på riktig sted når du kommer, uansett hvor lenge siden det er noen var der sist.
"""

import random
from dataclasses import dataclass
from pathlib import Path

from ..minecraft.nbt import snbt
from . import modeller

SE, BORT = 224, 288  # blokker til nærmeste spiller når båten settes inn, og når den tas bort
BOLK = 24  # biter av planen i hver fil, så det går fort å finne den rette
VED_STOPPET = 250  # blokker fra et stopp der avgangene vises
MINUTT = 120  # steg
VED_BAATEN = 20  # blokker fra setet der du kan gå om bord. Det lengste skipet er 40
LANGT = 24  # et sete så langt fra båten sin er igjen fra en tidligere tur


@dataclass(frozen=True)
class Rutebat:
    """En rute slik ruter.py har planlagt den, og modellen som går der."""

    navn: str
    modell: str
    antall: int
    plan: list  # (steg, x, z, retning, fart)
    runde: int  # steg
    stopp: list  # (navn, x, z)
    avganger: (
        list  # (steg, nummeret til stoppet den går fra, nummeret til endestoppet, steget den er framme ved neste stopp)
    )
    i_land: list  # (x, z) på kaia ved hvert stopp, eller None der båten ikke legger til

    def forste(self, k: int) -> int:
        """Steget båt nummer k begynner på. De er jevnt fordelt."""
        return self.runde * k // self.antall


def skriv(fn: Path, dp: str, ruter: list[Rutebat], y: float) -> tuple[list[str], list[str]]:
    """Skriver funksjonene. Gir linjene som skal stå i start og steg. y er høyden modellene står i."""
    if not ruter:
        return [], []
    mappe = fn / "rute"
    mappe.mkdir(exist_ok=True)
    start = [
        f"scoreboard players set #minutt rs_t {MINUTT}",
        "scoreboard players set #seksti rs_t 60",
        "# Klokka båtene følger. Den og båtene starter samtidig, og stopper samtidig",
        "execute unless score #klokke rs_t matches 0.. run scoreboard players set #klokke rs_t 0",
    ]
    steg = ["", "# Båter i rute, se rutebat.py", "scoreboard players add #klokke rs_t 1"]
    deler = {q.modell: _modell(mappe, q.modell) for q in ruter}
    lager = f"storage {dp}:rute b"
    for i, q in enumerate(ruter):
        plass = ",".join(f"{a}:{v}" for a, v in zip(("side", "opp", "fram"), modeller.SETER[q.modell]))
        for k in range(q.antall):
            klokke = f"#b{i}_{k} rs_t"
            start.append(f"execute unless score {klokke} matches 0.. run scoreboard players set {klokke} {q.forste(k)}")
            steg += [
                f"scoreboard players add {klokke} 1",
                f"execute if score {klokke} matches {q.runde}.. run scoreboard players set {klokke} 0",
                f"scoreboard players operation #t rs_t = {klokke}",
                f'data modify {lager} set value {{tag:"rs_b{i}_{k}",rute:"rs_rute{i}",modell:"{q.modell}",deler:{deler[q.modell]},{plass}}}',
                f"function {dp}:rute/{i}",
            ]
        hoved = []
        for a in range(0, len(q.plan), BOLK):
            slutt = [b[0] for b in q.plan[a + 1 : a + BOLK + 1]] + [q.runde] * (a + BOLK >= len(q.plan))
            navn = f"{i}_{a // BOLK}"
            hoved.append(f"execute if score #t rs_t matches {q.plan[a][0]}..{slutt[-1] - 1} run return run function {dp}:rute/{navn}")  # fmt: skip
            linjer = [
                f"execute if score #t rs_t matches {t}..{til - 1} positioned {x:.2f} {y:.2f} {z:.2f} rotated {retning:.2f} 0 "
                f"run return run function {dp}:rute/plass {{t0:{t},v:{v:.4f}}}"
                for (t, x, z, retning, v), til in zip(q.plan[a : a + BOLK], slutt)
            ]
            _fil(mappe / f"{navn}.mcfunction", linjer)
        _fil(mappe / f"{i}.mcfunction", hoved)
    _fil(
        mappe / "plass.mcfunction",
        [
            "# Så langt har båten kommet på denne biten av planen",
            "$scoreboard players remove #t rs_t $(t0)",
            f"$execute store result {lager}.d double $(v) run scoreboard players get #t rs_t",
            f"function {dp}:rute/fram with {lager}",
        ],
    )
    _fil(mappe / "fram.mcfunction", [f"$execute positioned ^ ^ ^$(d) run function {dp}:rute/her with {lager}"])
    alle = "@e[type=minecraft:block_display,tag=$(tag)]"
    sete = lambda nr, mer="": f"@e[type=minecraft:block_display,tag=$(tag)_s{nr}{mer}]"
    _fil(
        mappe / "her.mcfunction",
        [
            f"$execute unless entity @a[distance=..{BORT}] run kill {alle}",
            *(f"$execute unless entity @a[distance=..{BORT}] run kill {sete(nr)}" for nr in (0, 1)),
            "# Deler fra forrige gang noen var her, kan ha ligget igjen i en chunk som ikke var lastet",
            f"$execute store result score #n rs_t if entity {alle}",
            f"$execute unless score #n rs_t matches 0 unless score #n rs_t matches $(deler) run kill {alle}",
            f"$execute unless entity {alle} if loaded ~ ~ ~ if entity @a[distance=..{SE}] run function {dp}:rute/modell_$(modell) with {lager}",
            f"$tp {alle} ~ ~ ~ ~ 0",
            *(f"$kill {sete(nr, f',distance={LANGT}..')}" for nr in (0, 1)),
            f"$tp {sete(0)} ^$(side) ^$(opp) ^$(fram) ~ 0",
            f"$tp {sete(1)} ^-$(side) ^$(opp) ^$(fram) ~ 0",
        ],
    )
    ledig = f"@e[type=minecraft:block_display,tag=rs_ledig,distance=..{VED_BAATEN},sort=nearest,limit=1]"
    _fil(
        fn / "ombord.mcfunction",
        [
            f"execute at @s run tag @e[type=minecraft:block_display,tag=rs_sete,distance=..{VED_BAATEN}] add rs_ledig",
            "execute as @e[type=minecraft:block_display,tag=rs_ledig] on passengers on vehicle run tag @s remove rs_ledig",
            f"execute store success score #funnet rs_t at @s run ride @s mount {ledig}",
            "tag @e[type=minecraft:block_display,tag=rs_ledig] remove rs_ledig",
            'execute if score #funnet rs_t matches 1 run title @s actionbar {"text":"Velkommen om bord. Trykk Shift for å gå av."}',
            'execute if score #funnet rs_t matches 0 run tellraw @s {"text":"Det er ingen ledig plass på en rutebåt her. Stå ved kaia når båten ligger der."}',
        ],
    )
    _avganger(fn, dp, ruter, y)
    return start, steg


def _fil(fil: Path, linjer: list[str]) -> None:
    fil.write_text("\n".join(linjer) + "\n", encoding="utf8")


def _modell(mappe: Path, slag: str) -> int:
    """Funksjonen som setter inn modellen. Gir antall deler."""
    deler = modeller.entities(slag, (0, 0, 0), 0, ["$(rute)", "$(tag)"], random.Random(0), ["rs_kjolvann"])
    uten = ("id", "Pos", "Motion", "Rotation", "UUID")
    for d in deler:  # 26.4 leser id og properties, og 1.21 leser Name og Properties. Ingen av dem bryr seg om resten
        b = d["block_state"]
        d["block_state"] = {**b, "id": b["Name"]} | ({"properties": b["Properties"]} if "Properties" in b else {})
    _fil(
        mappe / f"modell_{slag}.mcfunction",
        [
            *(f"$summon {d['id']} ~ ~ ~ {snbt({k: v for k, v in d.items() if k not in uten})}" for d in deler),
            "# Usynlige seter. Et sete der noen sitter, blir ikke byttet ut",
            *(
                f'$execute unless entity @e[tag=$(tag)_s{nr}] run summon minecraft:block_display ~ ~ ~ {{Tags:["rs","rs_sete","$(tag)_s{nr}"],teleport_duration:10}}'
                for nr in (0, 1)
            ),
        ],
    )
    return len(deler)


def _avganger(fn: Path, dp: str, ruter: list[Rutebat], y: float) -> None:
    """Viser den som kjører funksjonen, hvor mange minutter det er til neste båt fra stoppet der han står."""
    stopp: dict[str, tuple[float, float]] = {}
    for q in ruter:
        for navn, x, z in q.stopp:
            stopp.setdefault(navn, (x, z))
    hoved = ["scoreboard players set #funnet rs_t 0"]
    for nr, (navn, (x, z)) in enumerate(stopp.items()):
        hoved.append(f"execute positioned {x:.1f} {y:.1f} {z:.1f} if entity @s[distance=..{VED_STOPPET}] run function {dp}:rute/stopp_{nr}")  # fmt: skip
        ut = [
            "scoreboard players set #funnet rs_t 1",
            f'tellraw @s {{"text":"Båter fra {navn}","color":"aqua","bold":true}}',
        ]
        for i, q in enumerate(ruter):
            for steg, fra, til, _ in q.avganger:
                if q.stopp[fra][0] != navn:
                    continue
                ut.append(f"scoreboard players set #min rs_t {q.runde}")
                for k in range(q.antall):
                    ut += [
                        f"scoreboard players set #v rs_t {steg}",
                        f"scoreboard players operation #v rs_t -= #b{i}_{k} rs_t",
                        f"execute if score #v rs_t matches ..-1 run scoreboard players add #v rs_t {q.runde}",
                        "scoreboard players operation #min rs_t < #v rs_t",
                    ]
                ut.append("scoreboard players operation #min rs_t /= #minutt rs_t")
                ut.append(f'tellraw @s [{{"text":"{q.navn} mot {q.stopp[til][0]}: "}},{{"score":{{"name":"#min","objective":"rs_t"}},"color":"yellow"}},{{"text":" min"}}]')  # fmt: skip
        _fil(fn / "rute" / f"stopp_{nr}.mcfunction", ut)
    hoved += [
        "scoreboard players operation #klmin rs_t = #klokke rs_t",
        "scoreboard players operation #klmin rs_t /= #minutt rs_t",
        "scoreboard players operation #timer rs_t = #klmin rs_t",
        "scoreboard players operation #timer rs_t /= #seksti rs_t",
        "scoreboard players operation #klmin rs_t %= #seksti rs_t",
        'tellraw @s ["",{"text":"Båtklokka er ","color":"gray"},{"score":{"name":"#timer","objective":"rs_t"},"color":"yellow"},{"text":" t ","color":"gray"},{"score":{"name":"#klmin","objective":"rs_t"},"color":"yellow"},{"text":" min. Skriv den i reiseplanleggeren på nettkartet, så ser du når båtene går.","color":"gray"}]',
    ]
    hoved.append('execute if score #funnet rs_t matches 0 run tellraw @s {"text":"Det er ingen rutebåter her. Reis til et stopp og prøv igjen."}')  # fmt: skip
    _fil(fn / "avganger.mcfunction", hoved)
