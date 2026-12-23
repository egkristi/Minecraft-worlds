# SPDX-License-Identifier: Apache-2.0
"""Bildene, kildelisten og kartdataene til den samlede verdenen."""

import json
from pathlib import Path

import numpy as np

from ..minecraft.blokker import CMAP
from ..motor.rutenett import til_lokal
from . import nettkart
from .bilder import panorama


def oversikt(omr, oppsett, tekster, G, cg, dem, ov, names, world, ut, tmp, kartmappe):
    """Kartbilde, panorama, ikon, kildeliste og data til det interaktive kartet. kartmappe er der dataene til kartet på nett havner."""
    kart = oppsett.data.get("kart", {})
    from PIL import Image

    g, w, s = ov["ground"], ov["water"], ov["surf"]
    H, W = g.shape
    st = 2
    img = np.empty((H // st, W // st, 3), np.uint8)
    for z in range(0, H, 1024):
        a, b = max(0, z - st), min(H, z + 1024 + st)
        q = np.asarray(g[a:b:st, ::st]).astype(np.float32)
        v = np.asarray(w[a:b:st, ::st])
        c = CMAP[s[a:b:st, ::st]]
        wet = v > q
        d = np.clip((v - q) / 60, 0, 1)[..., None]
        c = np.where(wet[..., None], np.float32([70, 125, 165]) * (1 - d) + np.float32([18, 38, 80]) * d, c)
        gz, gx = np.gradient(np.where(wet, v, q))
        c = c * np.clip(1 + 0.32 * (gx + gz) / np.sqrt(1 + (gx * gx + gz * gz) / 4), 0.45, 1.45)[..., None]
        n = min(1024, H - z) // st
        img[z // st : z // st + n] = np.clip(c, 0, 255).astype(np.uint8)[(z - a) // st : (z - a) // st + n]
    png = Path(ut) / f"{oppsett.verdensmappe}_kart.png"
    im = Image.fromarray(img)
    im.save(png)
    k = 4
    midt = kart.get("ikon") or {"lat": omr.sentrum[1], "lon": omr.sentrum[0]}
    x, z = (int(v) // (2 * st) for v in G.cell(*til_lokal(omr.proj).transform(midt["lon"], midt["lat"])))
    im.crop((x - 500, z - 500, x + 500, z + 500)).resize((64, 64)).save(Path(world) / "icon.png")
    top = np.maximum(g[::st, ::st], w[::st, ::st]).astype(np.float32) / k
    hav = omr.hav / k - 1 + 1 / k
    P = lambda q: (*(float(v) / k for v in G.cell(*til_lokal(omr.proj).transform(q["lon"], q["lat"]))), q["y"] / k)
    for q in kart.get("panoramaer", []):
        panorama(top, img, Path(ut) / f"{q['fil']}.jpg", P(q["fra"]), P(q["mot"]), hav, far=6000)
    d = json.loads((Path(tmp) / "kart.json").read_text(encoding="utf8"))
    kartmappe.mkdir(parents=True, exist_ok=True)
    nettkart.skriv(
        oppsett.verden,
        omr,
        G,
        cg,
        dem,
        names,
        png,
        ut=kartmappe,
        tillegg=d["liv"],
        ruter=d["ruter"],
        bakke=ov,
    )
    beskrivelse = f"{tekster['beskrivelse']} " if "beskrivelse" in tekster else ""
    oppdiktet = f"{tekster['oppdiktet']}\n" if "oppdiktet" in tekster else ""
    (Path(world) / "KILDER.txt").write_text(
        f"{omr.navn} 1:{G.s:g}. {beskrivelse}Nord er opp (negativ Z).\n\nTerreng, kyst, vann, trær, hus, veier, breer, båtruter, stedsnavn: © Kartverket, CC BY 4.0\nBilde: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017)\nDybder: EMODnet Bathymetry Consortium, CC BY 4.0. Ikke for navigasjon.\n{oppdiktet}Verdener publisert av Minecraft-worlds har lisensen CC BY 4.0. Krediter prosjektet og kildene over: https://github.com/egkristi/Minecraft-worlds\n",
        encoding="utf8",
    )
