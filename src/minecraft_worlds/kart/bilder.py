# SPDX-License-Identifier: Apache-2.0
"""Kartbilde og panorama av en ferdig verden."""

import math

import numpy as np

from ..minecraft.blokker import CMAP, B


def preview(L, objs, path):
    from PIL import Image

    H, W = L["ground"].shape
    img = np.empty((H, W, 3), np.uint8)
    o = objs[~np.isin(objs[:, 3], [B["kelp"], B["kelp_plant"]])]
    o = o[np.argsort(o[:, 1], kind="stable")]
    for z in range(0, H, 512):
        a, b = max(0, z - 1), min(H, z + 513)
        g, w = L["ground"][a:b].astype(np.float32), L["water"][a:b]
        c = CMAP[L["surf"][a:b]]
        wet = w > g
        dep = np.clip((w - g) / 60, 0, 1)[..., None]
        c = np.where(wet[..., None], np.float32([70, 125, 165]) * (1 - dep) + np.float32([18, 38, 80]) * dep, c)
        m = (o[:, 2] >= a) & (o[:, 2] < b)
        c[o[m, 2] - a, o[m, 0]] = CMAP[o[m, 3]]
        gz, gx = np.gradient(np.where(wet, w, g))
        sh = np.clip(1 + 0.45 * (gx + gz) / np.sqrt(1 + gx * gx + gz * gz), 0.45, 1.45)
        img[z : min(H, z + 512)] = np.clip(c * sh[..., None], 0, 255).astype(np.uint8)[z - a : z - a + min(512, H - z)]
    full = Image.fromarray(img)
    im = full
    if max(im.size) > 4000:
        im = im.resize([round(v * 4000 / max(im.size)) for v in im.size], Image.LANCZOS)
    im.save(path)
    return full


def panorama(top, img, path, eye, look, hav, up=1.0, W=1920, Hh=900, fov=58, far=9000):
    """Tegner øya i perspektiv fra eye = (x, z, y) mot look = (x, z, y). Søyle for søyle, nærmest først."""
    from PIL import Image

    ex, ez, ey = eye
    yaw = math.atan2(look[1] - ez, look[0] - ex)
    f = W / 2 / math.tan(math.radians(fov / 2))
    hor = Hh * 0.5 + f * (look[2] - ey) / math.hypot(look[0] - ex, look[1] - ez)
    v = np.linspace(0, 1, Hh)[:, None]
    sky = np.float32([120, 165, 220]) * (1 - v) + np.float32([214, 228, 240]) * v
    out = np.repeat(sky[:, None], W, 1).astype(np.float32)
    sea = np.float32([52, 100, 145])
    haze = np.float32([205, 220, 235])
    img = np.where((top <= hav)[..., None], sea.astype(np.uint8), img)
    ybuf = np.full(W, Hh, np.int32)
    rows = np.arange(Hh)[:, None]
    sx = (np.arange(W) - W / 2) / f
    dx, dz = math.cos(yaw) - sx * math.sin(yaw), math.sin(yaw) + sx * math.cos(yaw)
    d = 20.0
    while d < far:
        x, z = (ex + dx * d).astype(int), (ez + dz * d).astype(int)
        ok = (x >= 0) & (z >= 0) & (x < top.shape[1]) & (z < top.shape[0])
        y = np.full(W, hav + 1.0)
        c = np.repeat(sea[None], W, 0)
        y[ok] = top[z[ok], x[ok]]
        c[ok] = img[z[ok], x[ok]]
        k = min(1, d / far) ** 1.4 * 0.75
        c = c * (1 - k) + haze * k
        s = np.clip(hor + (ey - y * up) * f / d, 0, Hh).astype(np.int32)
        q = np.flatnonzero(s < ybuf)
        if q.size:
            lo = s[q].min()
            m = (rows[lo:] >= s[q]) & (rows[lo:] < ybuf[q])
            rr, cc = np.nonzero(m)
            out[rr + lo, q[cc]] = c[q[cc]]
            ybuf[q] = s[q]
        d += max(0.7, d * 0.0016)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(path, quality=90)
