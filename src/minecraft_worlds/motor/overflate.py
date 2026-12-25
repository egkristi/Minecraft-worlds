# SPDX-License-Identifier: Apache-2.0
"""Hva bakken er dekket av: vegetasjon, snø, bre, myr, åker og strand."""

import math

import numpy as np
from scipy import ndimage as ndi

from ..logg import log
from ..minecraft.blokker import B
from .rangering import otsu, pick, ranked
from .rutenett import dist_to, stoy

BAND_M = 50  # høydene fjellgrensen leses i
LAVEST_FJELL_M = 200  # under dette er det ikke fjell, uansett hvor bart det er
SKOG_NAER_M = 100  # i fjellet er en topp i laserdataene et tre bare så nær skogen. Ellers er den en stein


def fjellgrensen(gront, h):
    """Høyden der mindre enn halvparten av landet er grønt, der og i alle høyder over. gront og h er land uten vann."""
    if not h.size:
        return float(LAVEST_FJELL_M)
    band = (h // BAND_M).astype(int)
    alle, gronne = np.bincount(band), np.bincount(band, gront)
    nok = alle > 0.002 * h.size  # noen få celler på toppen avgjør ikke
    skog = np.flatnonzero(nok & (gronne >= 0.5 * alle))
    return float(max(LAVEST_FJELL_M, (skog[-1] + 1) * BAND_M if len(skog) else 0))


def gronnhet(r, g, b):
    """Hvor mye grønnere enn rødt og blått en farge er, uansett hvor lys den er."""
    return (g - (r + b) / 2) / (r + g + b + 1)


def dekke(L, rgb):
    """Skiller vegetasjon, skog, myr og snø fra bart berg i bildet og kartet. Gir andelen skog."""
    g, s, osm, rng, chm, h, land, lake = L.g, L.g.s, L.kart, L.rng, L.chm, L.h, L.land, L.lake
    log("Overflate fra flyfoto/satellitt")
    gy, gx = np.gradient(h, s)
    slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)
    n = np.sqrt(1 + gx * gx + gy * gy)
    se, az = math.radians(40), math.radians(170)
    ill = (math.sin(se) - gx * math.sin(az) * math.cos(se) + gy * math.cos(az) * math.cos(se)) / n
    del gx, gy, n
    R_, G_, B_ = (rgb[i].astype(np.float32) for i in range(3))
    lum0 = 0.3 * R_ + 0.59 * G_ + 0.11 * B_
    lum = lum0 / np.clip(ill / math.sin(se), 0.25, 1.6) ** 0.6  # fjellskygge regnes ut av bildet
    green = gronnhet(R_, G_, B_)
    sat = np.maximum(np.maximum(R_, G_), B_) - np.minimum(np.minimum(R_, G_), B_)
    del R_, G_, B_, ill
    blob = stoy(g, 6, 1)
    dry = land & ~lake

    def split():
        v = green[dry]
        v = v[rng.integers(0, v.size, min(300000, v.size))]
        return otsu(v), v.std() + 1e-6

    th, sd = L.terskler.hent("skille", split)
    R = L.omr.regler
    fjell = R.fjell_fra_moh
    if fjell is None:
        fjell = L.terskler.hent("fjell", lambda: fjellgrensen(green[dry] > th, h[dry]))
        log(f"  fjellet begynner {fjell:.0f} moh.")
    veg = green + 0.12 * sd * blob > th + sd * np.clip((h - fjell - 100) / 400, 0, 1.5)
    veg &= slope < 42 + 3 * blob
    snow = (
        land
        & (lum0 > L.terskler.hent("sno", lambda: min(215, max(195, np.percentile(lum0[dry], 97) * 1.15))))
        & (sat < 28)
        & (h > (fjell if R.sno_fra_moh is None else R.sno_fra_moh))
        & (slope < 50)
    )
    del sat, dry
    wood = osm.mask(["wood"], g) & land
    wet = osm.mask(["wetland"], g) & land
    bare = osm.mask(["bare_rock", "scree"], g) & land
    veg = (veg & ~bare) | wood | wet
    if chm is not None:
        wood |= (
            (ndi.uniform_filter((chm > 1.8).astype(np.float32), max(3, round(28 / s) | 1)) > 0.22) & land & (slope < 48)
        )
    share = wood.sum() / max(1, land.sum())
    if chm is None and share < 0.003:  # skog ikke kartlagt: grønneste, lune lier
        dry = land & ~lake
        q = np.quantile(green[dry & veg], 0.85) if (dry & veg).any() else 9
        wood = land & veg & (green > q) & (h < 130) & (slope < 32)

    L.over_tregrensen = h > R.tregrense_moh if R.tregrense_moh is not None else (h > fjell) & ~ndi.maximum_filter(wood, 2 * round(SKOG_NAER_M / s) + 1)  # fmt: skip
    L.fjell = fjell
    L.slope, L.lum, L.green, L.blob, L.grense = slope, lum, green, blob, (th, sd)
    L.veg, L.wood, L.wet, L.snow = veg, wood, wet, snow
    return share


def mark(L):
    """Øverste blokk der det ikke er bart berg."""
    g, s, shape, osm, rng, h, land, lake, slope, blob = (
        L.g,
        L.g.s,
        L.g.shape,
        L.kart,
        L.rng,
        L.h,
        L.land,
        L.lake,
        L.slope,
        L.blob,
    )
    surf, veg, wood, wet, snow, lum, green = L.surf, L.veg, L.wood, L.wet, L.snow, L.lum, L.green
    vv = land & veg
    if vv.any():
        surf[vv] = pick(
            ranked(green, vv, 0.09, rng, L.terskler, "gront"),
            [("gravel", 0.03), ("coarse_dirt", 0.09), ("podzol", 0.09), ("moss_block", 0.11), ("grass_block", 0.68)],
        )
    f = wood & (surf != B["grass_block"])
    surf[f] = pick(rng.random(int(f.sum())), [("grass_block", 0.72), ("podzol", 0.14), ("moss_block", 0.14)])
    f = wet & (rng.random(shape, np.float32) < 0.45)
    surf[f] = np.where(rng.random(f.sum()) < 0.3, B["mud"], B["moss_block"])
    aker = osm.mask(["dyrket"], g) & land & ~lake
    surf[aker] = B["grass_block"]
    surf[snow & ~aker] = B["snow_block"]
    bre = ndi.binary_closing(snow & (slope < 25), iterations=3) & land
    lb, nb = ndi.label(bre)
    big = np.bincount(lb.ravel(), minlength=nb + 1) * s * s > 4e5
    big[0] = False
    bre = big[lb] & ~lake if "bre" not in osm.poly else osm.mask(["bre"], g) & land & ~lake & (slope < 55)
    del lb
    snow |= bre
    surf[bre] = np.where(blob > 1.1, B["packed_ice"], B["snow_block"])[bre]  # bre: is under snøen
    if bre.any():
        log(f"  bre og store snøfonner: {bre.sum() * s * s / 1e6:.1f} km²")
    beach = (
        land & ndi.binary_dilation(~land, np.ones((3, 3)), iterations=max(1, round(12 / s))) & (h < 3.5) & (slope < 14)
    )
    surf[beach] = (
        pick(
            ranked(lum, beach, 0.15, rng, L.terskler, "strand"),
            [("cobblestone", 0.15), ("gravel", 0.55), ("sand", 0.30)],
        )
        if beach.any()
        else 0
    )
    L.aker, L.bre, L.beach = aker, bre, beach


def bunn(L):
    """Sjøbunnen og bunnen i vann og elver."""
    shape, rng, surf, blob, d, land, lake, riv = L.g.shape, L.rng, L.surf, L.blob, L.d, L.land, L.lake, L.riv
    r = rng.random(shape, np.float32)
    see = ~land
    surf[see] = np.where(
        d < 25,
        np.where(blob > 0.5, B["sand"], np.where(r < 0.35, B["stone"], B["gravel"])),
        np.where(r < 0.3, B["sand"], B["gravel"]),
    )[see]
    surf[lake | riv] = np.where(r < 0.7, B["gravel"], B["stone"])[lake | riv]

    L.see = see


def undergrunn(L):
    """Blokkene under overflaten, og biomene."""
    s, shape, ground, surf, snow, bre, h, rock, beach, see, d = (
        L.g.s,
        L.g.shape,
        L.ground,
        L.surf,
        L.snow,
        L.bre,
        L.h,
        L.rock,
        L.beach,
        L.see,
        L.d,
    )
    skin = np.clip(ground - ndi.minimum_filter(ground, 3) + 1, 1, 60).astype(np.uint8)
    soft = np.isin(surf, [B[k] for k in ("grass_block", "podzol", "moss_block", "coarse_dirt", "mud")])
    sub = np.where(soft, B["dirt"], surf).astype(np.uint8)
    skin[soft] = np.maximum(skin[soft], 2)
    sub[soft & (skin > 3)] = B["stone"]
    sub[snow] = B["stone"]
    if bre.any():
        bd = np.clip(dist_to(~bre) * s * 0.12 / s, 2, 14)
        sub[bre] = B["blue_ice"]
        skin[bre] = np.maximum(skin, bd.astype(np.uint8))[bre]

    biome = np.full(shape, 2, np.uint8)
    biome[(h > L.fjell) | rock] = 3
    biome[beach] = 5
    biome[snow] = 4
    biome[see] = 0
    biome[see & (d > 60)] = 1

    L.skin, L.sub, L.biome = skin, sub, biome
