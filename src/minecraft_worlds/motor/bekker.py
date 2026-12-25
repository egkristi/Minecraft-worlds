# SPDX-License-Identifier: Apache-2.0
"""Bekker fra kartet, eller beregnet av terrenget. De følger dalbunnen, renner nedover, og ender i en elv, et vann eller havet."""

import heapq
import math

import numpy as np
from scipy import ndimage as ndi

from .rutenett import dist_to

NAER_ELV = 60  # meter. Her er elva i kartet den samme som den beregnede, og bare én av dem tegnes
TIL_VANN = 100  # meter fra der en bekk slutter, til vannet den skal ende i
SOK = 20  # meter fra et punkt i kartet eller det grove nettet til bunnen av dalen
STYKKE_M = 40  # så lange er stykkene en bekk i kartet deles i
HOYEST_M = 2600  # høyere enn alt land
OPPOVER = 20  # så mange blokker lengre går en bekk heller enn å stige én blokk
SKJAER = 6  # meter en bekk kan grave seg ned i en veifylling eller en rygg, men alltid minst to blokker
NABOER = [(a, b, math.hypot(a, b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]

type Celle = tuple[int, int]  # rad og kolonne


def beregn(h, land, g):
    """Bekker der terrenget samler vann: oversvømming fra havet innover gir hver celle ett avløp.

    Hvert stykke er (fra, til, km² som renner av gjennom det), i lokale meter. Arealet øker alltid nedover."""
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


def laveste_vei(z: np.ndarray, fra: Celle, maal: np.ndarray, motstroms: bool = False) -> list[Celle]:
    """Cellene fra fra til den første i maal, der vannet må stige minst. z er høyder i blokker.

    Med motstroms renner vannet andre veien. Cellene kommer uansett i den rekkefølgen vannet renner. Tom når maal ikke nås."""
    H, W = z.shape
    hoyde, slutt = z.tolist(), maal.tolist()
    pris: dict[Celle, float] = {fra: 0.0}
    forrige: dict[Celle, Celle] = {}
    ferdig: set[Celle] = set()
    ko = [(0.0, fra)]
    while ko:
        p, c = heapq.heappop(ko)
        if c in ferdig:
            continue
        ferdig.add(c)
        if slutt[c[0]][c[1]]:
            vei = [c]
            while c != fra:
                vei.append(c := forrige[c])
            return vei if motstroms else vei[::-1]
        her = hoyde[c[0]][c[1]]
        for a, b, lengde in NABOER:
            n = c[0] + a, c[1] + b
            if 0 <= n[0] < H and 0 <= n[1] < W and n not in ferdig:
                stiger = hoyde[n[0]][n[1]] - her
                ny = p + lengde + OPPOVER * max(0.0, -stiger if motstroms else stiger)
                if ny < pris.get(n, math.inf):
                    pris[n], forrige[n] = ny, c
                    heapq.heappush(ko, (ny, n))
    return []


class _Nett:
    """Finner veien for hvert stykke bekk. fast er vannet som ligger der fra før: elver og bekker i kartet, innsjøer og hav."""

    def __init__(self, z, elv, fast, s: float):
        self.z, self.elv, self.fast, self.s = z, elv, fast, s
        self.kant = max(4, round(16 / s))
        self.elv_naer = dist_to(elv) * s < NAER_ELV if elv.any() else None

    def _vindu(self, *celler: Celle, kant: int):
        r, k = zip(*celler)
        r0, k0 = max(0, min(r) - kant), max(0, min(k) - kant)
        return r0, k0, np.s_[r0 : max(r) + kant + 1, k0 : max(k) + kant + 1]

    def _naermeste(self, maske, c: Celle, meter: float) -> Celle | None:
        r0, k0, w = self._vindu(c, kant=math.ceil(meter / self.s))
        r, k = np.nonzero(maske[w])
        if not len(r):
            return None
        d = (r + r0 - c[0]) ** 2 + (k + k0 - c[1]) ** 2
        i = int(d.argmin())
        return (int(r[i]) + r0, int(k[i]) + k0) if d[i] * self.s**2 <= meter**2 else None

    def ved(self, c: Celle) -> tuple[Celle | None, bool]:
        """(vannet denne cella hører til, om den ligger inntil det)."""
        r0, k0, w = self._vindu(c, kant=1)
        r, k = np.nonzero(self.fast[w])
        if len(r):
            i = int(((r + r0 - c[0]) ** 2 + (k + k0 - c[1]) ** 2).argmin())
            return (int(r[i]) + r0, int(k[i]) + k0), True
        if self.elv_naer is not None and self.elv_naer[c]:
            return self._naermeste(self.elv, c, NAER_ELV), False
        return None, False

    def samme(self, a: Celle, b: Celle) -> bool:
        """Henger de to sammen gjennom vann i nærheten? Bare det nærmeste teller, så naboruter i en stor verden er enige."""
        r0, k0, w = self._vindu(a, b, kant=self.kant)
        nr, _ = ndi.label(self.fast[w], np.ones((3, 3)))
        return nr[a[0] - r0, a[1] - k0] == nr[b[0] - r0, b[1] - k0]

    def mellom(self, a: Celle, b: Celle) -> list[Celle]:
        r0, k0, w = self._vindu(a, b, kant=self.kant)
        m = np.zeros(self.z[w].shape, bool)
        m[b[0] - r0, b[1] - k0] = True
        return [(r + r0, k + k0) for r, k in laveste_vei(self.z[w], (a[0] - r0, a[1] - k0), m)]

    def til_vannet(self, c: Celle, vann: Celle, motstroms: bool = False) -> list[Celle]:
        """Fra c til et sted i det vannet vann hører til, eller derfra til c."""
        r0, k0, w = self._vindu(c, vann, kant=self.kant)
        nr, _ = ndi.label(self.fast[w], np.ones((3, 3)))
        m = nr == nr[vann[0] - r0, vann[1] - k0]
        return [(r + r0, k + k0) for r, k in laveste_vei(self.z[w], (c[0] - r0, c[1] - k0), m, motstroms)]

    def stykke(self, p: Celle, q: Celle, siste: bool) -> list[Celle]:
        """Cellene i ett stykke bekk, fra vannet det kommer fra til vannet det når."""
        (a, a_inntil), (b, b_inntil) = self.ved(p), self.ved(q)
        if a and b and self.samme(a, b):
            return []  # vannet i kartet går denne veien
        if a and a_inntil:
            start = [a]
        elif a and b and not b_inntil:
            start = self.til_vannet(p, a, motstroms=True)
        elif a:  # elva i kartet slutter her, og bekken fortsetter
            return self.til_vannet(q, a, motstroms=True) + ([b] if b else self._ut(q, siste))
        else:
            start = []
        if b and not b_inntil:
            return start + self.til_vannet(p, b)
        return start + self.mellom(p, q) + ([b] if b else self._ut(q, siste))

    def _ut(self, c: Celle, siste: bool) -> list[Celle]:
        """Det grove nettet bekkene er regnet ut i, har en litt annen strand. Den siste biten går helt fram."""
        vann = self._naermeste(self.fast, c, TIL_VANN) if siste else None
        return self.til_vannet(c, vann) if vann else []


def fra_kartet(linjer, h, g) -> list:
    """Bekkene i kartet som de samme stykkene beregn gir. Hver bekk renner fra den høyeste enden til den laveste.

    Arealet er ikke kjent. I stedet for det brukes et tall som øker nedover, så stykkene tegnes i riktig rekkefølge."""
    ut = []
    for linje in linjer:
        n = max(1, round(linje.length / STYKKE_M))
        p = [
            linje.coords[0],
            *(linje.interpolate(i / n, normalized=True).coords[0] for i in range(1, n)),
            linje.coords[-1],
        ]
        p = [(q[0], q[1]) for q in p]
        x, z = (np.asarray(v).astype(int) for v in g.cell(*np.array(p).T))
        hoyde = h[z.clip(0, g.H - 1), x.clip(0, g.W - 1)]
        if hoyde[-1] > hoyde[0]:
            p, hoyde = p[::-1], hoyde[::-1]
        lavest = np.minimum.accumulate(hoyde)
        ut += [(a, b, 1 + (HOYEST_M - float(m)) / 1000 + i * 1e-7) for i, (a, b, m) in enumerate(zip(p, p[1:], lavest))]
    return ut


def _bunnen(p, z: np.ndarray, g, r: int) -> Celle:
    """Cella til et punkt, flyttet til det laveste stedet innen r celler."""
    x, y = (int(v) for v in g.cell(*p))
    if not r:
        return y, x
    y0, x0 = max(0, y - r), max(0, x - r)
    w = z[y0 : y + r + 1, x0 : x + r + 1]
    i, j = divmod(int(w.argmin()), w.shape[1])
    return y0 + i, x0 + j


def tegn(L, seg, elv, top, grove: bool = False) -> tuple[np.ndarray, float]:
    """Legger bekkene i landskapet. Gir (cellene de fyller, km bekk). top er høyden på bakken eller vannflaten, og endres der
    bekkene må grave seg ned for å renne nedover.

    elv er elvene i kartet. Med grove er punktene mindre nøyaktige enn rutenettet, og flyttes til bunnen av dalen."""
    from rasterio.features import rasterize
    from shapely.geometry import LineString

    g, s, land = L.g, L.g.s, L.land
    ny = np.zeros(g.shape, bool)
    w, so, o, n = g.bounds
    inne = lambda p: w < p[0] < o and so < p[1] < n
    seg = [q for q in seg if inne(q[0]) and inne(q[1])]
    if s >= 8:  # cellene i det grove nettet ligger inntil hverandre
        if elv.any():
            naer = dist_to(elv) * s < NAER_ELV
            seg = [q for q in seg if not naer[_bunnen(q[0], top, g, 0)]]
        if seg:
            ny |= rasterize([LineString(q[:2]) for q in seg], g.shape, transform=g.tr, dtype="uint8").astype(bool)
        return ny & land & ~L.lake, sum(math.dist(p, q) for p, q, _ in seg) / 1000
    fast = elv | L.lake | ~land
    z = np.where(fast, top, L.omr.hav + L.h * L.valg.hoydefaktor / s).astype(np.float32)
    nett = _Nett(z, elv, fast, s)
    celle: dict = {}
    for p in {p for q in seg for p in q[:2]}:
        celle[p] = _bunnen(p, z, g, round(SOK / s) if grove else 0)
    videre = {p for p, _, _ in seg}
    dypest, lengde = top - max(2, round(SKJAER / s)), 0.0
    for p, q, km2 in sorted(seg, key=lambda t: t[2]):  # ovenfra og ned
        vei = nett.stykke(celle[p], celle[q], q not in videre)
        if not vei:
            continue
        lengde += sum(math.dist(a, b) for a, b in zip(vei, vei[1:])) * s
        niva = int(top[vei[0]])
        for c in vei:
            niva = int(top[c]) if fast[c] else max(min(niva, int(top[c])), int(dypest[c]))
            if not fast[c]:
                top[c] = niva
                ny[c] = True
        if km2 >= 6 and len(vei) > 1:
            _bred(vei, max(0.75, min(6, km2 / 4) / s), top, dypest, fast, ny)
    return ny, lengde / 1000


def _bred(vei: list[Celle], r: float, top, dypest, fast, ny) -> None:
    """En bekk som samler mye vann, fyller også cellene ved siden av."""
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from shapely.geometry import LineString

    v = np.array(vei)
    k = math.ceil(r) + 1
    r0, k0 = np.maximum(v.min(0) - k, 0)
    vindu = np.s_[r0 : v[:, 0].max() + k + 1, k0 : v[:, 1].max() + k + 1]
    form = top[vindu].shape
    linje = LineString([(b - k0 + 0.5, form[0] - (a - r0 + 0.5)) for a, b in vei]).buffer(r)
    m = rasterize([linje], form, transform=from_origin(0, form[0], 1, 1), dtype="uint8").astype(bool) & ~fast[vindu]
    midt = np.ones(form, bool)
    midt[v[:, 0] - r0, v[:, 1] - k0] = False
    i, j = ndi.distance_transform_edt(midt, return_distances=False, return_indices=True)
    niva = np.minimum(top[vindu], top[vindu][i, j])
    m &= niva >= dypest[vindu]
    top[vindu][m] = niva[m]
    ny[vindu][m] = True
