# SPDX-License-Identifier: Apache-2.0
"""Innsjøer, elver og bekker."""

import math

import numpy as np
from scipy import ndimage as ndi

from ..logg import log
from .landskap import NOWATER
from .rutenett import dist_to
from .veier import ASFALTERTE, GRUSVEIER

INNTIL_BYGD = 0.1  # et vann som ikke er i kartet, og har mer av kanten sin enn dette mot hus og vei, er en flat tomt


def streams(h, land, lake, g):
    """Bekker der terrenget samler vann: oversvømming fra havet innover gir hver celle ett avløp."""
    import heapq

    f = max(1, round((16 if g.s < 16 else 32) / g.s))
    H, W = g.H // f, g.W // f

    def blocks(a):
        return a[: H * f, : W * f].reshape(H, f, W, f).transpose(0, 2, 1, 3).reshape(H, W, f * f)

    hb = blocks(np.where(land, h, 0))
    arg = hb.argmin(2)
    z = hb.min(2)
    z[~blocks(land).all(2)] = 0
    del hb
    dry = (z > 0).ravel().tolist()
    z = z.ravel().tolist()
    n = W * H
    down = [-1] * n
    seen = bytearray(n)
    order = []
    hp = []
    for i in range(n):
        if not dry[i] or i % W in (0, W - 1) or i < W or i >= n - W:
            seen[i] = 1
            hp.append((z[i], i))
    heapq.heapify(hp)
    nb = (-W - 1, -W, -W + 1, -1, 1, W - 1, W, W + 1)
    while hp:
        v, i = heapq.heappop(hp)
        order.append(i)
        if i % W in (0, W - 1) and dry[i]:
            pass
        for d in nb:
            j = i + d
            if 0 <= j < n and not seen[j] and abs(j % W - i % W) <= 1:
                seen[j] = 1
                down[j] = i
                heapq.heappush(hp, (max(v, z[j]), j))
    acc = [(f * g.s) ** 2 / 1e6] * n
    for i in reversed(order):
        if down[i] >= 0:
            acc[down[i]] += acc[i]
    a = arg.ravel()
    out = []

    def pt(i):
        return g.w + ((i % W) * f + a[i] % f + 0.5) * g.s, g.n - ((i // W) * f + a[i] // f + 0.5) * g.s

    for i in range(n):
        if dry[i] and acc[i] > 0.22 and down[i] >= 0:
            out.append((pt(i), pt(down[i]), acc[i]))
    return out


def snap(seg, h, g, r=5):
    """Flytter bekkepunkter fra et grovt nett til bunnen av dalen i det fine."""
    seen, out = {}, []
    w, s, e, n = g.bounds

    def low(p):
        if p not in seen:
            x, z = (int(v) for v in g.cell(*p))
            z0, x0 = max(0, z - r), max(0, x - r)
            win = h[z0 : z + r + 1, x0 : x + r + 1]
            if not win.size:
                seen[p] = p
                return p
            i = divmod(int(win.argmin()), win.shape[1])
            seen[p] = (g.w + (x0 + i[1] + 0.5) * g.s, g.n - (z0 + i[0] + 0.5) * g.s)
        return seen[p]

    for p, q, a in seg:
        if w < p[0] < e and s < p[1] < n and w < q[0] < e and s < q[1] < n:
            out.append((low(p), low(q), a))
    return out


def grow_water(seed, h, ok, s):
    """Vann måles med noen cm bølgestøy. Fra de helt flate delene vokser vannet til alt sammenhengende på samme nivå."""
    lab, n = ndi.label(seed & ok)
    size = np.bincount(lab.ravel())
    size[0] = 0
    seed = (size * s * s >= 150)[lab]
    del lab
    lab, n = ndi.label(((ndi.maximum_filter(h, 3) - ndi.minimum_filter(h, 3)) < 0.06 * s) & ok | seed)
    out = np.zeros(h.shape, bool)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        sd = seed[sl] & (lab[sl] == i)
        if not sd.any():
            continue
        j = ndi.distance_transform_edt(~sd, return_distances=False, return_indices=True)
        z = h[sl]
        base = ndi.median_filter(np.where(sd, z, z[tuple(j)]), 3)
        out[sl] |= (lab[sl] == i) & (np.abs(z - base[tuple(j)]) < 0.3)
    return ndi.binary_closing(out, iterations=1) & ok | out


def bygd(kart, g):
    """Der kartet har hus, bilvei eller rullebane. Det er tørt der, uansett hvor flatt det er. Broer er ikke med."""
    from rasterio.features import rasterize

    m = kart.mask(["building", "rullebane"], g, touched=True)
    vei = [l.buffer(3) for l, t in kart.line if t.get("highway") in GRUSVEIER + ASFALTERTE and "bro" not in t]
    if vei:
        m |= rasterize(vei, g.shape, transform=g.tr, all_touched=True, dtype="uint8").astype(bool)
    return m


def uten_tomter(vann, kartlagt, tort):
    """Vannet uten de flate tomtene i byer og havner. Vann som finnes i kartet, beholdes alltid."""
    nr, n = ndi.label(vann)
    if not n:
        return vann
    tell = lambda m: np.bincount(nr[m], minlength=n + 1)
    kors = ndi.generate_binary_structure(2, 1)
    kant = tell(vann & ~ndi.binary_erosion(vann, kors, border_value=1))
    tomt = (tell(vann & ndi.binary_dilation(tort, kors)) > INNTIL_BYGD * kant) & (tell(vann & kartlagt) == 0)
    return vann & ~tomt[nr]


def innsjoer(L, flat, rod):
    """Vannflater fra laserdata og kart. flat er flate områder, og rod er det røde i bildet eller den kanalen som skiller vann fra snø. Gir antallet."""
    g, s, shape, osm, h, land, ground, water = L.g, L.g.s, L.g.shape, L.kart, L.h, L.land, L.ground, L.water
    log("Innsjøer og elver")
    lake = np.zeros(shape, bool)
    wm = osm.mask(["water"], g)
    if flat is not None:
        tort = bygd(osm, g)
        malt = grow_water(flat > 0.5, h, land & (rod < 170) & ~tort, s)
        wm |= uten_tomter(malt, osm.mask(["water", "innsjo", "elv"], g, touched=True), tort)
    n50 = osm.mask(["innsjo"], g) & land
    if n50.any():  # kartlagte vann som laserdataene ikke fant. Ellers er laserdataene mest nøyaktige
        lb, k = ndi.label(n50)
        a_ = np.bincount(lb.ravel(), minlength=k + 1)
        ny = np.bincount(lb.ravel(), wm.ravel(), k + 1) < 0.1 * a_
        ny[0] = False
        wm = wm | ndi.binary_erosion(ny[lb])
        del lb
    del n50
    lab, npond = ndi.label(wm & land)
    if npond:
        idx = np.flatnonzero(np.bincount(lab.ravel())[1:] * s * s >= max(150, 3 * s * s)) + 1
        ok = np.zeros(npond + 1, bool)
        ok[idx] = True
        lab[~ok[lab]] = 0
        if len(idx):
            lvl = np.full(npond + 1, NOWATER, np.int16)
            sl = ndi.find_objects(lab)
            for i in idx:
                sub = lab[sl[i - 1]] == i
                v = ground[sl[i - 1]][sub]
                q = np.percentile(v, (15, 90))
                lvl[i] = round(float(q[0]))
                if q[1] - q[0] > max(1.5, 4 / s):
                    lvl[i] = NOWATER
                    lab[sl[i - 1]][sub] = 0  # henger over flere nivåer: ikke én vannflate
            idx = idx[lvl[idx] > NOWATER]
            lvl[idx] = np.maximum(lvl[idx], L.omr.hav)
            lake = lab > 0
            flate = lvl[lab]
            dd = dist_to(~lake) * s
            ring = ndi.maximum_filter(flate, 3)
            r = land & ~lake & (ring > NOWATER)
            ground[r] = np.maximum(ground[r], ring[r])
            water[lake] = flate[lake]
            ground[lake] = (flate - np.maximum(1, np.round(np.minimum(dd * 0.18, 25) / s)).astype(np.int16))[lake]
    L.lake = lake
    return len(idx) if npond else 0


def elver(L, antall_innsjoer):
    """Kartlagte elver og bekker, og beregnede bekker der ingen er kartlagt."""
    from rasterio.features import rasterize

    g, s, shape, osm, h, land, lake, ground, water = (
        L.g,
        L.g.s,
        L.g.shape,
        L.kart,
        L.h,
        L.land,
        L.lake,
        L.ground,
        L.water,
    )
    top = np.where(water > ground, water, ground)
    riv = np.zeros(shape, bool)
    for k, wd in (("stream", 2), ("river", 9)):
        ls = [
            l.buffer(wd / 2) if wd > s else l for l, t in osm.line if t.get("waterway") == k and t.get("tunnel") is None
        ]
        if ls:
            riv |= rasterize(ls, shape, transform=g.tr, all_touched=wd <= s, dtype="uint8").astype(bool)
    riv |= osm.mask(["elv"], g) & land & ~lake  # store elver har kartlagt bredde
    if land.any():
        from shapely.geometry import LineString

        seg = L.terskler.hent("bekker", lambda: streams(h, land, lake, g))
        if "bekker" in L.terskler.faste:
            seg = snap(seg, h, g)
        if riv.any():  # beregnede bekker bare der ingen kartlagt bekk går i nærheten
            nær = dist_to(riv) * s < 60
            ij = lambda p: tuple(int(np.clip(v, 0, m - 1)) for v, m in zip(g.cell(*p)[::-1], shape))
            seg = [q for q in seg if not nær[ij(q[0])]]
        ls = [
            LineString((p, q)) if ac < 6 or s >= 8 else LineString((p, q)).buffer(max(s * 0.75, min(6, ac / 4)))
            for p, q, ac in seg
        ]
        if ls:
            riv |= rasterize(ls, shape, transform=g.tr, dtype="uint8").astype(bool)
        log(
            f"  {antall_innsjoer} innsjøer og tjern, {sum(math.dist(p, q) for p, q, _ in seg) / 1000:.0f} km bekker beregnet fra terrenget"
        )
    riv &= land & ~lake
    up = ndi.maximum_filter(np.where(riv | lake, top, NOWATER), 3)
    fall = np.where(riv, np.clip(up - top - 1, 0, 40), 0).astype(np.uint8)
    water[riv] = ground[riv]
    ground[riv] -= 1
    L.riv, L.fall = riv, fall
