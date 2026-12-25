# SPDX-License-Identifier: Apache-2.0
"""Hus: takflater i laserdata, og husene i verdenen."""

import math

import numpy as np
from scipy import ndimage as ndi

from ..minecraft.blokker import B
from . import bygarder
from .landskap import NOWATER

DEKKET = 0.6  # målte tak må dekke så mye av grunnflaten i kartet. Ellers brukes flaten fra kartet
FLYTT_M = 8  # så langt kan et hus flyttes for ikke å stå på en vei eller i en bekk
I_BYGARD = 0.3  # er så mye av huset en del av en bygård, er det bygget
FLATT_TAK_M2 = 700  # så store bygninger har som regel flatt tak


def plane_rms(z):
    """Avvik fra et plan i 3x3: takflater er glatte, trekroner er det ikke."""
    k = np.outer(np.ones(3), np.arange(-1, 2)) / 6
    m = ndi.uniform_filter(z, 3)
    v = ndi.uniform_filter((z - m) ** 2, 3) - (ndi.convolve(z, k) ** 2 + ndi.convolve(z, k.T) ** 2) * (2 / 3)
    return np.sqrt(np.maximum(v, 0))


def find_roofs(a, chm, tr, crs, proj):
    """Takflater i 1 m data som rektangler i projeksjonen proj. a er terrenget, og chm det som står på det."""
    from pyproj import Transformer
    from shapely.geometry import MultiPoint

    z = (a + chm).astype(np.float64)
    z -= z.mean()
    lab, n = ndi.label((plane_rms(z) < 0.12) & (ndi.minimum_filter(chm, 3) > 1.6), np.ones((3, 3)))
    out = []
    if not n:
        return out
    gy, gx = np.gradient(a)
    st = np.hypot(gx, gy)
    T = Transformer.from_crs(crs, proj, always_xy=True)
    high = chm > 1.2
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        m = lab[sl] == i
        px = m.sum()
        if (
            px < 9
            or px > 2500
            or sl[0].start < 8
            or sl[1].start < 8
            or sl[0].stop > a.shape[0] - 8
            or sl[1].stop > a.shape[1] - 8
        ):
            continue
        r0, r1, c0, c1 = sl[0].start - 6, sl[0].stop + 6, sl[1].start - 6, sl[1].stop + 6
        r0, c0 = max(r0, 0), max(c0, 0)
        me = ndi.binary_dilation(lab[r0:r1, c0:c1] == i, iterations=2)
        ring = ndi.binary_dilation(me, iterations=3) & ~me
        if (
            high[r0:r1, c0:c1][ring].mean() > 0.22
            or np.median(st[r0:r1, c0:c1][ring]) > 0.42
            or np.median(chm[sl][m]) > 14
        ):
            continue
        rr, cc = np.nonzero(m)
        x, y = T.transform(*(tr * (cc + sl[1].start + 0.5, rr + sl[0].start + 0.5)))
        rect = MultiPoint(list(zip(x, y))).minimum_rotated_rectangle.buffer(1.4, join_style=2)
        if rect.area and px / rect.area > 0.28:
            out.append(rect)
    return out


def fra_kartet(tak, flater):
    """(takene som beholdes, flatene som brukes i stedet for de andre).

    Taket på et stort bygg er for stort eller for oppdelt til å bli funnet som ett. Da er grunnflaten i kartet bedre."""
    from shapely import STRtree, area, intersection, unary_union

    if not flater:
        return list(tak), []
    borte, bruk = set(), []
    tre = STRtree(tak)
    for f in flater:
        i = tre.query(f, "intersects")
        inne = i[area(intersection(tre.geometries[i], f)) > 0.5 * area(tre.geometries[i])] if len(i) else i
        if len(inne) and unary_union(tre.geometries[inne]).intersection(f).area >= DEKKET * f.area:
            continue
        borte.update(inne.tolist())
        bruk.append(f)
    return [t for i, t in enumerate(tak) if i not in borte], bruk


def koble(tak, punkt, flater=()):
    """Kobler tak fra laserdata med registrerte bygninger: (flater, slags hus). punkt er (x, y, slags hus, bredde, dybde).

    flater er grunnflatene kartet har. Tak uten et bygningspunkt innen 45 m er som regel steinblokker og tas bort.
    Bygninger uten målt tak får grunnflaten som er oppgitt."""
    from shapely import STRtree
    from shapely.geometry import Point, box

    tak, store = fra_kartet(tak, flater)
    if not len(punkt):
        return tak + store, ["ukjent"] * len(tak) + ["storbygg"] * len(store)
    P = [Point(x, y) for x, y, *_ in punkt]
    typ = ["ukjent"] * len(tak)
    brukt = np.zeros(len(P), bool)
    if tak:
        nær = STRtree(P)
        behold = []
        for i, p in enumerate(tak):
            c = nær.query(p, predicate="dwithin", distance=6)
            if len(c):
                j = min(c, key=lambda q: P[q].distance(p.centroid))
                typ[i] = punkt[j][2]
                brukt[c] = True
                behold.append(i)
            elif len(nær.query(p, predicate="dwithin", distance=45)):
                behold.append(i)
        tak, typ = [tak[i] for i in behold], [typ[i] for i in behold]
    if store:
        nær = STRtree(P)
        for f in store:
            c = sorted(nær.query(f, predicate="dwithin", distance=5), key=lambda q: P[q].distance(f.centroid))
            brukt[c] = True
            tak.append(f)
            typ.append(next((punkt[q][2] for q in c if punkt[q][2] != "ukjent"), "storbygg"))
    for j in np.flatnonzero(~brukt):
        t, a, b = punkt[j][2:]
        x, y = P[j].x, P[j].y
        if j % 2:
            a, b = b, a
        tak.append(box(x - a / 2, y - b / 2, x + a / 2, y + b / 2))
        typ.append(t)
    return tak, typ


def ledig_plass(fp, z0: int, x0: int, stengt, hus, see, r: int) -> tuple[int, int, np.ndarray]:
    """(z0, x0, cellene) for et hus som ikke står på vei eller i vann.

    Huset flyttes så lite som mulig, og ikke mer enn r blokker. Blir det likevel stående på noe, tas de cellene ut av huset,
    så lenge det er noe igjen av det."""
    h, w = fp.shape
    H, W = stengt.shape
    if not (fp & stengt[z0 : z0 + h, x0 : x0 + w]).any():
        return z0, x0, fp
    best = (float("inf"), z0, x0)
    for dz in range(-r, r + 1):
        for dx in range(-r, r + 1):
            z, x = z0 + dz, x0 + dx
            if z < 1 or x < 1 or z + h >= H or x + w >= W:
                continue
            u = np.s_[z : z + h, x : x + w]
            pris = 100 * (fp & stengt[u]).sum() + 40 * (fp & hus[u]).sum() + 3 * (fp & see[u]).sum()
            best = min(best, (float(pris + math.hypot(dz, dx)), z, x))
    _, z, x = best
    igjen = fp & ~stengt[z : z + h, x : x + w]
    return z, x, igjen if igjen.sum() >= 4 else fp


def hus(L):
    """Bygger husene med vegger og saltak. Gir antallet."""
    from rasterio.features import rasterize
    from rasterio.transform import from_origin

    g, s, osm, add, hav = L.g, L.g.s, L.kart, L.legg, L.omr.hav
    land, see, ground, water, fall, surf, occupied = L.land, L.see, L.ground, L.water, L.fall, L.surf, L.occupied
    hw = max(2, round(4 / s))
    walls = [
        B[k] for k in ("white_concrete", "red_terracotta", "white_concrete", "yellow_terracotta", "light_gray_concrete")
    ]
    L.hus = np.zeros(g.shape, bool)
    bygarder.reis(L)
    stengt = L.vei | L.sti | L.lake | L.riv
    hustype = osm.hustype
    for k, p in enumerate(osm.poly.get("building", [])):
        if p.is_empty:
            continue
        b = p.bounds
        (x0, z0), (x1, z1) = g.cell(b[0], b[3]), g.cell(b[2], b[1])
        x0, z0, x1, z1 = round(float(x0)), round(float(z0)), round(float(x1)), round(float(z1))
        x1, z1 = max(x1, x0 + 2), max(z1, z0 + 2)
        if x0 < 1 or z0 < 1 or x1 >= g.W - 1 or z1 >= g.H - 1 or not land[z0:z1, x0:x1].any():
            continue
        fp = rasterize(
            [p], (z1 - z0, x1 - x0), transform=from_origin(g.w + x0 * s, g.n - z0 * s, s, s), dtype="uint8"
        ).astype(bool)
        if fp.sum() < 4:
            fp[:] = True
        if L.bygard[z0:z1, x0:x1][fp].mean() > I_BYGARD:
            L.bygde_hus.append(k)
            continue
        # et stort bygg har flaten fra kartet, og flyttes ikke mer enn det rutenettet kan ha forskjøvet det
        z0, x0, fp = ledig_plass(
            fp, z0, x0, stengt, L.hus, see, 1 if p.area > FLATT_TAK_M2 else max(2, round(FLYTT_M / s))
        )
        z1, x1 = z0 + fp.shape[0], x0 + fp.shape[1]
        L.hus[z0:z1, x0:x1] |= fp
        y = max(hav, int(np.median(ground[z0:z1, x0:x1])))
        inner = ndi.binary_erosion(fp)
        zz, xx = np.nonzero(fp)
        zz += z0
        xx += x0
        ground[zz, xx] = y
        water[zz, xx] = NOWATER
        fall[zz, xx] = 0
        surf[zz, xx] = B["cobblestone"]
        occupied[zz, xx] = True
        wz, wx = np.nonzero(fp & ~inner)
        q = max(1, round(28 / s))
        strand = see[max(0, z0 - q) : z1 + q, max(0, x0 - q) : x1 + q].any()
        slag = hustype[k] if k < len(hustype) else "ukjent"
        tak = B["deepslate_tiles"]
        if slag in ("kirke", "kapell"):
            wl = B["white_concrete"]
        elif slag == "gamme":
            wl, tak = B["spruce_planks"], B["moss_block"]  # gamme og koie, med torvtak
        elif slag == "hytte":
            wl = B["spruce_planks"]
        elif slag in ("naust", "fjos"):
            wl = B["red_terracotta"]
        elif slag == "storbygg":
            wl = B["light_gray_concrete"]  # industri, butikk, skole, offentlig
        elif slag == "bolig":
            wl = walls[int(abs(p.centroid.x) * 7 + abs(p.centroid.y) * 13) % len(walls)]
        elif p.area < 140 and strand:
            wl = B["red_terracotta"]  # naust og sjøhus
        elif p.area > 350:
            wl = B["light_gray_concrete"]  # industri, haller, fjøs
        else:
            wl = walls[
                int(abs(p.centroid.x) * 7 + abs(p.centroid.y) * 13) % len(walls)
            ]  # fargen følger huset, ikke rekkefølgen
        for i in range(1, hw + 1):
            add(wx + x0, y + i, wz + z0, wl)
        if s < 1.6:  # i 1:1 er det plass til vinduer
            m = (wx + wz) % 4 == 1
            add(wx[m] + x0, y + 2, wz[m] + z0, B["glass"])
        lay, i = fp, hw + 1
        flatt = p.area > FLATT_TAK_M2 and slag not in ("kirke", "kapell")
        while lay.any() and i <= hw + (1 if flatt else 4):  # saltak bygget innover, lag for lag
            rz, rx = np.nonzero(lay)
            add(rx + x0, y + i, rz + z0, tak)
            lay = ndi.binary_erosion(lay)
            i += 1
        if slag == "kirke":  # kirketårn i den ene enden
            n_ = max(1, round(5 / s)) + 1
            tz_, tx_ = (v[: n_ * n_] for v in np.mgrid[z0 : z0 + n_, x0 : x0 + n_].reshape(2, -1))
            for i in range(1, hw + 5):
                add(tx_, y + i, tz_, B["white_concrete"])
            for i in range(hw + 5, hw + 7):
                add(tx_, y + i, tz_, B["deepslate_tiles"])
            add(x0, y + hw + 7, z0, B["deepslate_tiles"])
        L.bygde_hus.append(k)

    return len(L.bygde_hus)
