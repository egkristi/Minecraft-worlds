# SPDX-License-Identifier: Apache-2.0
"""level.dat: navnet, startpunktet, reglene og havet utenfor kartet."""

import gzip
import json
import time
from pathlib import Path

import numpy as np

from .nbt import F32, I8, I64, nbt
from .versjon import Versjon


def kanthoyde(bakke: np.ndarray) -> int:
    """Høyden på landet utenfor kartet: midt i det som er langs kanten."""
    return int(np.median(np.concatenate([bakke[0], bakke[-1], bakke[:, 0], bakke[:, -1]])))


def level_dat(
    world, name, spawn, miny, maxy, edge, W, H, pack, packs=(), *, hav: int, versjon: Versjon, utenfor=("hav", 0)
):
    """Skriver level.dat, og datapakken som utvider byggehøyden når pack er sann. edge er havdybden utenfor kartet, og utenfor
    er det spillet lager der: hav, tomt, eller land og høyden på det."""
    slag, y = utenfor
    fy = hav - edge
    under = [("bedrock", 1), ("stone", (fy if slag == "hav" else y - 3) - miny - 1)]
    layers = [
        {"block": f"minecraft:{navn}", "height": n}
        for navn, n in {
            "hav": [*under, ("gravel", 1), ("water", hav - fy)],
            "land": [*under, ("dirt", 3), ("grass_block", 1)],
            "tomt": [("air", 1)],
        }[slag]
    ]
    dims = {
        "minecraft:overworld": {
            "type": "minecraft:overworld",
            "generator": {
                "type": "minecraft:flat",
                "settings": {
                    "layers": layers,
                    "biome": {"hav": "minecraft:cold_ocean", "land": "minecraft:taiga", "tomt": "minecraft:the_void"}[
                        slag
                    ],
                    "features": I8(0),
                    "lakes": I8(0),
                    "structure_overrides": [],
                },
            },
        },
        "minecraft:the_nether": {
            "type": "minecraft:the_nether",
            "generator": {
                "type": "minecraft:noise",
                "settings": "minecraft:nether",
                "biome_source": {"type": "minecraft:multi_noise", "preset": "minecraft:nether"},
            },
        },
        "minecraft:the_end": {
            "type": "minecraft:the_end",
            "generator": {
                "type": "minecraft:noise",
                "settings": "minecraft:end",
                "biome_source": {"type": "minecraft:the_end"},
            },
        },
    }
    on = ["vanilla"] + (["file/oy_hoyde"] if pack else []) + [f"file/{q}" for q in packs]
    data = {
        "DataVersion": versjon.data,
        "version": 19133,
        "Version": {"Id": versjon.data, "Name": versjon.navn, "Series": "main", "Snapshot": I8(0)},
        "LevelName": name,
        "GameType": 1,
        "allowCommands": I8(1),
        "Difficulty": I8(0),
        "DifficultyLocked": I8(0),
        "hardcore": I8(0),
        "initialized": I8(1),
        "SpawnX": spawn[0],
        "SpawnY": spawn[1],
        "SpawnZ": spawn[2],
        "SpawnAngle": F32(0),
        "Time": I64(0),
        "DayTime": I64(5000),
        "LastPlayed": I64(int(time.time() * 1000)),
        "raining": I8(0),
        "thundering": I8(0),
        "rainTime": 0,
        "thunderTime": 0,
        "clearWeatherTime": 240000,
        "WasModded": I8(0),
        "BorderCenterX": W / 2,
        "BorderCenterZ": H / 2,
        "BorderSize": 59999968.0,
        "BorderDamagePerBlock": 0.2,
        "BorderSafeZone": 5.0,
        "BorderWarningBlocks": 5.0,
        "BorderWarningTime": 15.0,
        "GameRules": {"doMobSpawning": "false", "spawnRadius": "0", "doWeatherCycle": "false", "randomTickSpeed": "3"},
        "DataPacks": {"Enabled": on, "Disabled": []},
        "WorldGenSettings": {"seed": I64(960), "generate_features": I8(0), "bonus_chest": I8(0), "dimensions": dims},
    }
    (world / "level.dat").write_bytes(gzip.compress(nbt({"Data": data})))
    if pack:
        hoydepakke(world, miny, maxy, versjon)


def hoydepakke(world: Path, miny: int, maxy: int, versjon: Versjon) -> None:
    """Datapakken som gir verdenen utvidet byggehøyde.

    Feltene har byttet navn og plass mellom versjonene. Begge utgavene står i den samme filen, for hver versjon leser bare
    dem den kjenner. Uten feltene i NYE åpnes ikke verdenen i 26.4, eller himmelen blir svart."""
    p = world / "datapacks/oy_hoyde"
    (p / "data/minecraft/dimension_type").mkdir(parents=True)
    fra = versjon.datapakke
    pakke = {
        "description": "Utvidet byggehøyde",
        "pack_format": fra,
        "supported_formats": {"min_inclusive": fra, "max_inclusive": 9999},
        "min_format": fra,
        "max_format": 9999,
    }
    (p / "pack.mcmeta").write_text(json.dumps({"pack": pakke}, ensure_ascii=False), encoding="utf8")
    hoyde = {"min_y": miny, "height": maxy - miny, "logical_height": maxy - miny}
    (p / "data/minecraft/dimension_type/overworld.json").write_text(
        json.dumps(FELLES | GAMLE | NYE | hoyde, indent=1), encoding="utf8"
    )


# Verdiene er de samme som i den vanlige oververdenen
FELLES = {
    "has_skylight": True,
    "has_ceiling": False,
    "coordinate_scale": 1.0,
    "ambient_light": 0.0,
    "infiniburn": "#minecraft:infiniburn_overworld",
    "monster_spawn_light_level": {"type": "minecraft:uniform", "min_inclusive": 0, "max_inclusive": 7},
    "monster_spawn_block_light_limit": 0,
}
GAMLE = {
    "ultrawarm": False,
    "natural": True,
    "piglin_safe": False,
    "respawn_anchor_works": False,
    "bed_works": True,
    "has_raids": True,
    "effects": "minecraft:overworld",
}
NYE = {
    "has_ender_dragon_fight": False,
    "default_clock": "minecraft:overworld",
    "timelines": "#minecraft:in_overworld",
    "attributes": {
        "minecraft:visual/sky_color": "#78a7ff",
        "minecraft:visual/fog_color": "#c0d8ff",
        "minecraft:visual/cloud_color": "#ccffffff",
        "minecraft:visual/cloud_height": 192.33,
    },
}
