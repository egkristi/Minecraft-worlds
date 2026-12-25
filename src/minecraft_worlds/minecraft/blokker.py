# SPDX-License-Identifier: Apache-2.0
"""Blokkene verdenen er laget av. Et tall per blokk, så et kart kan lagres som bytes."""

import numpy as np

# navn i Minecraft og farge på kartet. Rekkefølgen er tallet blokken får
VANLIGE = dict(
    air=(0, 0, 0),
    stone=(126, 126, 126),
    deepslate=(80, 80, 83),
    bedrock=(60, 60, 60),
    dirt=(134, 96, 67),
    coarse_dirt=(119, 86, 60),
    moss_block=(89, 110, 45),
    gravel=(131, 127, 127),
    sand=(219, 207, 163),
    andesite=(136, 136, 137),
    tuff=(108, 109, 103),
    cobblestone=(128, 127, 128),
    cobbled_deepslate=(77, 77, 81),
    diorite=(189, 188, 189),
    snow_block=(249, 254, 254),
    mud=(60, 57, 61),
    oak_planks=(162, 131, 79),
    polished_andesite=(132, 135, 134),
    blackstone=(42, 36, 41),
    basalt=(80, 81, 86),
    granite=(149, 103, 86),
    dripstone_block=(134, 107, 92),
    brown_terracotta=(77, 51, 36),
    calcite=(223, 224, 220),
    packed_ice=(141, 180, 250),
    blue_ice=(116, 167, 253),
    amethyst_block=(133, 97, 191),
    iron_ore=(136, 129, 122),
    gray_concrete=(55, 58, 62),
    black_concrete=(8, 10, 15),
    red_concrete=(142, 33, 33),
    sea_lantern=(172, 199, 190),
    oak_fence=(162, 131, 79),
    spruce_planks=(114, 84, 48),
    glass=(190, 215, 225),
    white_concrete=(207, 213, 214),
    red_terracotta=(143, 61, 47),
    yellow_terracotta=(186, 133, 35),
    light_gray_concrete=(125, 125, 115),
    deepslate_tiles=(54, 54, 55),
    short_grass=(110, 140, 80),
    fern=(100, 130, 75),
    seagrass=(50, 110, 40),
)
# (nøkkel, navn i Minecraft, farge, egenskaper)
MED_EGENSKAPER = [
    ("grass_block", "grass_block", (124, 152, 92), dict(snowy="false")),
    ("podzol", "podzol", (92, 63, 24), dict(snowy="false")),
    ("water", "water", (48, 84, 150), dict(level="0")),
    ("water_fall", "water", (90, 125, 185), dict(level="8")),
    ("birch_log", "birch_log", (216, 215, 210), dict(axis="y")),
    ("birch_leaves", "birch_leaves", (104, 134, 70), dict(distance="7", persistent="true", waterlogged="false")),
    ("kelp_plant", "kelp_plant", (87, 130, 43), {}),
    ("kelp", "kelp", (87, 130, 43), dict(age="25")),
    ("sign", "oak_sign", (162, 131, 79), dict(rotation="8", waterlogged="false")),
    # dekket der en vei går over en bekk: den øvre halvdelen er stein, og vannet renner i resten
    ("grusklopp", "cobblestone_slab", (128, 127, 128), dict(type="top", waterlogged="true")),
    ("asfaltklopp", "deepslate_tile_slab", (54, 54, 55), dict(type="top", waterlogged="true")),
    ("spruce_log", "spruce_log", (58, 37, 16), dict(axis="y")),
    ("spruce_leaves", "spruce_leaves", (62, 92, 60), dict(distance="7", persistent="true", waterlogged="false")),
]
ALLE: list[tuple[str, str, tuple[int, int, int], dict[str, str]]] = [
    (k, k, farge, {}) for k, farge in VANLIGE.items()
] + MED_EGENSKAPER

BLOCKS = [("minecraft:" + navn, egenskaper) for _, navn, _, egenskaper in ALLE]
B = {k: np.uint8(i) for i, (k, *_) in enumerate(ALLE)}
CMAP = np.array([farge for _, _, farge, _ in ALLE], np.float32)
BIOMES = [
    "minecraft:cold_ocean",
    "minecraft:deep_cold_ocean",
    "minecraft:taiga",
    "minecraft:windswept_hills",
    "minecraft:snowy_slopes",
    "minecraft:stony_shore",
]
