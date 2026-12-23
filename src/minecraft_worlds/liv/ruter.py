# SPDX-License-Identifier: Apache-2.0
"""Båtruter i Rognsund-verdenen, langs rutelinjene i Kartverkets N50.

En rute er en tidsplan: rette biter med start, retning og fart. Båten legger til ved hver kai, svinger gradvis og holder
til høyre, så to båter kan møtes. Hele turen fram og tilbake er én runde. Linjene justeres til dypt vann i verdenen.
"""

import heapq
import math
from collections import defaultdict

import numpy as np

# navn, modell, største fart (blokker per halve sekund), antall båter, stopp (navn, breddegrad, lengdegrad)
ALTA, KONGSHUS, KORSNES = ("Alta", 69.9786, 23.3289), ("Kongshus", 70.1435, 23.2727), ("Storekorsnes", 70.2153, 23.1923)
ALTNESET, KVALFJORD, POLLEN = (
    ("Altneset", 70.3319, 23.0548),
    ("Kvalfjord", 70.3174, 22.8893),
    ("Pollen", 70.3416, 22.8244),
)
OKSFJORD, HAMMERFEST = ("Øksfjord", 70.2363, 22.3387), ("Hammerfest", 70.6660, 23.6807)
RUTER = [
    ("AltafjordXpressen", "hurtigbat", 1.9, 3, [ALTA, KONGSHUS, KORSNES, ALTNESET, KVALFJORD]),
    ("Skyssbåt Rognsund", "hurtigbat", 1.5, 2, [KVALFJORD, POLLEN, ALTNESET, KORSNES]),
    ("VargsundXpressen", "hurtigbat", 1.9, 2, [ALTA, KORSNES, HAMMERFEST]),
    ("Ferge Øksfjord–Hasvik", "ferge", 1.1, 2, [OKSFJORD, ("Hasvik", 70.4837, 22.1616)]),
    (
        "Hurtigbåt Øksfjord–Bergsfjord",
        "hurtigbat",
        1.9,
        2,
        [OKSFJORD, ("Nuvsvåg", 70.2674, 22.1070), ("Bergsfjord", 70.2519, 21.7844)],
    ),
    (
        "Båt til Loppa",
        "hurtigbat",
        1.5,
        2,
        [("Sør-Tverrfjord", 70.2331, 21.7430), ("Sandland", 70.2668, 21.6062), ("Loppa", 70.3448, 21.4527)],
    ),
    ("Kystskip", "kystskip", 1.1, 2, [OKSFJORD, HAMMERFEST]),
]
STOPP, SVING = 40, 12  # steg ved kai, og steg på å snu


def nett(linjer, slakk=150):
    """Rutelinjene som graf: {node: [(nabo, lengde, punkter)]}."""
    n, G = [], defaultdict(list)

    def node(p):
        for q in n:
            if math.dist(p, q) < slakk:
                return q
        n.append(p)
        return p

    for a in linjer:
        p, q = node(tuple(map(float, a[0]))), node(tuple(map(float, a[-1])))
        l = float(np.hypot(*np.diff(a, axis=0).T).sum())
        if p != q:
            G[p].append((q, l, a))
            G[q].append((p, l, a[::-1]))
    return G


def korteste(G, a, b):
    """Punktene langs korteste vei i nettet mellom nodene nærmest a og b, eller rett linje når de ikke henger sammen."""
    s, t = (min(G, key=lambda q: math.dist(q, p)) for p in (a, b))
    d, fra, ko = {s: 0}, {}, [(0, s)]
    while ko:
        l, u = heapq.heappop(ko)
        if u == t:
            break
        if l > d[u]:
            continue
        for v, w, pts in G[u]:
            if l + w < d.get(v, 1e18):
                d[v] = l + w
                fra[v] = (u, pts)
                heapq.heappush(ko, (l + w, v))
    if t not in d:
        return np.array([a, b], float)
    ut = []
    while t != s:
        t, pts = fra[t][0], fra[t][1]
        ut.append(pts)
    return np.concatenate([np.array([a], float)] + ut[::-1] + [np.array([b], float)])


class Sjokart:
    """Farbart vann i celler på q blokker. dyp er sann der hele cella er sjø med minst to blokker vann."""

    def __init__(self, ground, water, sea, q=8):
        from scipy import ndimage as ndi

        k = q // 2
        H, W = (v // k * k for v in ground.shape)
        ok = (np.asarray(water[:H, :W]) == sea) & (np.asarray(ground[:H, :W]) < sea - 1)
        self.dyp = ok.reshape(H // k, k, W // k, k).all((1, 3))
        self.q = q
        lab, _ = ndi.label(self.dyp, np.ones((3, 3)))
        n = np.bincount(lab.ravel())
        n[0] = 0
        self.dyp = lab == n.argmax()  # bare havet, ikke stengte havnebasseng
        self.fri = ndi.distance_transform_edt(self.dyp).astype(np.float32)

    def ok(self, x, z, fri=0):
        i, j = np.asarray(z).astype(int) // self.q, np.asarray(x).astype(int) // self.q
        inne = (i >= 0) & (j >= 0) & (i < self.dyp.shape[0]) & (j < self.dyp.shape[1])
        return inne & (self.fri[np.clip(i, 0, self.dyp.shape[0] - 1), np.clip(j, 0, self.dyp.shape[1] - 1)] > fri)

    def naermest(self, x, z, r=60):
        i, j = int(z) // self.q, int(x) // self.q
        i0, j0 = max(0, i - r), max(0, j - r)
        zz, xx = np.nonzero(self.fri[i0 : i + r, j0 : j + r] > 1)
        if not zz.size:
            raise RuntimeError(f"Ikke farbart vann ved {x:.0f}, {z:.0f}")
        k = np.argmin((zz + i0 - i) ** 2 + (xx + j0 - j) ** 2)
        return int(zz[k] + i0), int(xx[k] + j0)

    def seil(self, pts, korridor=40):
        """Vei i farbart vann som følger punktene (x, z), utenom land og helst litt fra stranda."""
        from scipy import ndimage as ndi

        q = self.q
        a, b = self.naermest(*pts[0]), self.naermest(*pts[-1])
        P = np.array(pts) / q
        m = korridor + 2
        i0, j0 = (max(0, int(min(P[:, k].min(), a[1 - k], b[1 - k])) - m) for k in (1, 0))
        i1, j1 = (int(max(P[:, k].max(), a[1 - k], b[1 - k])) + m for k in (1, 0))
        fri = self.fri[i0:i1, j0:j1]
        linje = np.ones(fri.shape, bool)
        for u, v in zip(P, P[1:]):
            n = max(2, int(np.hypot(*(v - u)) * 2))
            x, z = np.linspace(u[0], v[0], n).astype(int) - j0, np.linspace(u[1], v[1], n).astype(int) - i0
            o = (x >= 0) & (z >= 0) & (x < fri.shape[1]) & (z < fri.shape[0])
            linje[z[o], x[o]] = False
        av = ndi.distance_transform_edt(linje)
        kost = np.where(fri > 0, 1 + 0.06 * av + np.clip(5 - fri, 0, 5) * 0.8, np.inf)
        s, t = (a[0] - i0, a[1] - j0), (b[0] - i0, b[1] - j0)
        d = np.full(fri.shape, np.inf)
        d[s] = 0
        fra = {}
        ko = [(0.0, s)]
        H, W = fri.shape
        steg = [(y, x, math.hypot(y, x)) for y in (-1, 0, 1) for x in (-1, 0, 1) if y or x]
        while ko:
            l, u = heapq.heappop(ko)
            if u == t:
                break
            if l > d[u]:
                continue
            for y, x, w in steg:
                v = u[0] + y, u[1] + x
                if 0 <= v[0] < H and 0 <= v[1] < W and l + w * kost[v] < d[v]:
                    d[v] = l + w * kost[v]
                    fra[v] = u
                    heapq.heappush(ko, (d[v], v))
        if not np.isfinite(d[t]):
            raise RuntimeError("Ingen farbar vei mellom stoppene")
        ut = [t]
        while ut[-1] != s:
            ut.append(fra[ut[-1]])
        p = np.array([((j + j0 + 0.5) * q, (i + i0 + 0.5) * q) for i, j in ut[::-1]])
        return self.glatt(p)

    def glatt(self, p):
        """Kutter hjørnene så lenge det er vann der."""
        ut = [p[0]]
        i = 0
        while i < len(p) - 1:  # strekk snora mellom punkter med fri sikt
            j = min(len(p) - 1, i + 60)
            while j > i + 1:
                n = int(np.hypot(*(p[j] - p[i])) / 4) + 2
                if self.ok(np.linspace(p[i][0], p[j][0], n), np.linspace(p[i][1], p[j][1], n), 1.5).all():
                    break
                j -= 1
            ut.append(p[j])
            i = j
        p = np.array(ut)
        for _ in range(4):
            if len(p) < 3:
                break
            a, b = p[:-1] * 0.75 + p[1:] * 0.25, p[:-1] * 0.25 + p[1:] * 0.75
            n = np.concatenate([p[:1], np.stack([a, b], 1).reshape(-1, 2)[1:-1], p[-1:]])
            if not self.ok(*n.T).all():
                break
            p = n
        return p


def langs(p, d):
    """Punkt og retning (grader, Minecraft) i avstand d langs linja p."""
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    f = lambda v: np.array([np.interp(v, u, p[:, 0]), np.interp(v, u, p[:, 1])])
    a, b = f(np.clip(d - 6, 0, u[-1])), f(np.clip(d + 6, 0, u[-1]))
    return f(d), np.degrees(np.arctan2(-(b[0] - a[0]), b[1] - a[1])), u[-1]


def tidsplan(etapper, vmax, sjo, hoyre=5.0):
    """Biter (t, x, z, yaw, fart) for turen gjennom alle etappene og tilbake, og hvor lang runden er i steg."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d

    P = []  # (x, z, yaw) for hvert steg
    for tur in (etapper, [e[::-1] for e in etapper[::-1]]):
        for e in tur:
            L = langs(e, 0)[2]
            d, ds = 0.0, []
            while d < L:
                ds.append(d)
                d += min(vmax, 0.35 + 0.035 * min(d, L - d))
            ds = np.array(ds + [L])
            (x, z), yaw, _ = langs(e, ds)
            r = np.radians(yaw)
            off = hoyre * np.clip(np.minimum(ds, L - ds) / 60, 0, 1)
            hx, hz = x - np.cos(r) * off, z - np.sin(r) * off
            ok = uniform_filter1d(minimum_filter1d(sjo.ok(hx, hz, 1).astype(float), 41), 41)
            x, z = x + (hx - x) * ok, z + (hz - z) * ok  # inn mot midten der det er trangt, uten sprang
            if P:
                a = P[-1][2]
                dy = (yaw[0] - a + 180) % 360 - 180
                P += [(P[-1][0], P[-1][1], a)] * STOPP + [
                    (P[-1][0], P[-1][1], a + dy * k / SVING) for k in range(1, SVING + 1)
                ]
            P += list(zip(x, z, yaw))
    a = P[-1][2]
    dy = (P[0][2] - a + 180) % 360 - 180
    P += [(P[-1][0], P[-1][1], a)] * STOPP + [(P[-1][0], P[-1][1], a + dy * k / SVING) for k in range(1, SVING + 1)]
    P = np.array(P)
    T = len(P)
    ut, i = [], 0
    while i < T:  # slå sammen steg som ligger på en rett linje med jevn fart
        j = i + 1
        best = (i + 1, 0.0, P[i, 2])
        while j < min(T, i + 60):
            v = (P[j, :2] - P[i, :2]) / (j - i)
            n = np.arange(j - i + 1)[:, None]
            feil = np.hypot(*(P[i, :2] + v * n - P[i : j + 1, :2]).T).max()
            vri = np.abs((P[i : j + 1, 2] - P[i, 2] + 180) % 360 - 180).max()
            if feil > 0.6 or vri > 6:
                break
            f = float(np.hypot(*v))
            best = (j, f, math.degrees(math.atan2(-v[0], v[1])) if f > 0.05 else P[i, 2])
            j += 1
        ut.append((i, float(P[i, 0]), float(P[i, 1]), float((best[2] + 180) % 360 - 180), best[1]))
        i = best[0]
    return ut, T


def stilling(plan, t):
    """(x, z, yaw) på steg t."""
    k = max(i for i, b in enumerate(plan) if b[0] <= t)
    t0, x, z, yaw, v = plan[k]
    r = math.radians(yaw)
    return x - math.sin(r) * v * (t - t0), z + math.cos(r) * v * (t - t0), yaw


def lag(linjer, G, T, sjo, logg=print):
    """Alle rutene: (navn, modell, antall båter, plan, runde, stopp i blokker)."""
    N, ut = nett([q[1] for q in linjer]), []  # linjer: (slag, punkter) fra kartdata.py
    for navn, modell, v, n, stopp in RUTER:
        try:
            xy = [T.transform(lo, la) for _, la, lo in stopp]
            et = []
            for a, b in zip(xy, xy[1:]):
                p = korteste(N, a, b)
                e = sjo.seil([tuple(float(q) for q in G.cell(*r)) for r in p])
                if et:
                    e = np.concatenate([et[-1][-1:], e])
                et.append(e)
            plan, runde = tidsplan(et, v, sjo)
            ut.append(
                (
                    navn,
                    modell,
                    n,
                    plan,
                    runde,
                    [(s[0], *(float(q) for q in e)) for s, e in zip(stopp, [et[0][0]] + [e[-1] for e in et])],
                )
            )
            logg(
                f"  {navn}: {sum(langs(e, 0)[2] for e in et) * G.s / 1000:.0f} km, {len(plan)} biter, runde {runde / 120:.0f} min"
            )
        except RuntimeError as ex:
            logg(f"  {navn} utelatt: {ex}")
    return ut
