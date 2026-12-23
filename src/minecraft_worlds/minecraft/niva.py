# SPDX-License-Identifier: Apache-2.0
"""level.dat: navnet, startpunktet, reglene og havet utenfor kartet."""

import gzip
import json
import time

from .nbt import F32, I8, I64, nbt
from .versjon import Versjon


def level_dat(world, name, spawn, miny, maxy, edge, W, H, pack, packs=(), *, hav: int, versjon: Versjon):
    """Skriver level.dat, og datapakken som utvider byggehøyden når pack er sann. edge er havdybden utenfor kartet."""
    fy = hav - edge
    layers = [
        {"block": "minecraft:bedrock", "height": 1},
        {"block": "minecraft:stone", "height": fy - miny - 1},
        {"block": "minecraft:gravel", "height": 1},
        {"block": "minecraft:water", "height": hav - fy},
    ]
    dims = {
        "minecraft:overworld": {
            "type": "minecraft:overworld",
            "generator": {
                "type": "minecraft:flat",
                "settings": {
                    "layers": layers,
                    "biome": "minecraft:cold_ocean",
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
        p = world / "datapacks/oy_hoyde"
        (p / "data/minecraft/dimension_type").mkdir(parents=True)
        (p / "pack.mcmeta").write_text(
            json.dumps(
                {"pack": {"pack_format": versjon.datapakke, "description": "Utvidet byggehøyde"}}, ensure_ascii=False
            ),
            encoding="utf8",
        )
        (p / "data/minecraft/dimension_type/overworld.json").write_text(
            json.dumps(
                dict(
                    ultrawarm=False,
                    natural=True,
                    piglin_safe=False,
                    respawn_anchor_works=False,
                    bed_works=True,
                    has_raids=True,
                    has_skylight=True,
                    has_ceiling=False,
                    coordinate_scale=1.0,
                    ambient_light=0.0,
                    logical_height=maxy - miny,
                    effects="minecraft:overworld",
                    infiniburn="#minecraft:infiniburn_overworld",
                    min_y=miny,
                    height=maxy - miny,
                    monster_spawn_light_level={"type": "minecraft:uniform", "min_inclusive": 0, "max_inclusive": 7},
                    monster_spawn_block_light_limit=0,
                ),
                indent=1,
            ),
            encoding="utf8",
        )
