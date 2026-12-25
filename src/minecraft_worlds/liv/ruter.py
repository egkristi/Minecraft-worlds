# SPDX-License-Identifier: Apache-2.0
"""Båtruter langs rutelinjene i Kartverkets N50.

En rute er en tidsplan: rette biter med start, retning og fart. Båten legger til ved hver kai, svinger gradvis og holder
til høyre, så to båter kan møtes. Hele turen fram og tilbake er én runde. Linjene justeres til dypt vann i verdenen.
"""

import heapq
import math
from collections import defaultdict

import numpy as np

from . import modeller
from .rutebat import Rutebat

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
    if not G:  # ingen rutelinjer i kartet
        return np.array([a, b], float)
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

    def __init__(self, ground, water, sea, q=8, sperret=None):
        """sperret: celler på q blokker der ingen båt skal gå, for eksempel et oppdrettsanlegg."""
        from scipy import ndimage as ndi

        k = q // 2
        H, W = (v // k * k for v in ground.shape)
        ok = (np.asarray(water[:H, :W]) == sea) & (np.asarray(ground[:H, :W]) < sea - 1)
        self.dyp = ok.reshape(H // k, k, W // k, k).all((1, 3))
        if sperret is not None:
            self.dyp &= ~sperret[: self.dyp.shape[0], : self.dyp.shape[1]]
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
            p = np.array([p[0], *(q for i in range(1, len(p) - 1) for q in self._rund(*p[i - 1 : i + 2])), p[-1]])
        return p

    def _rund(self, a, b, c):
        """Hjørnet b kuttet så mye som mulig, eller urørt. Hele kuttet må ha farbart vann rundt seg, ikke bare endene."""
        for f in (0.25, 0.125, 0.0625):
            u, v = a * f + b * (1 - f), b * (1 - f) + c * f
            n = int(np.hypot(*(v - u)) / 2) + 2
            if self.ok(np.linspace(u[0], v[0], n), np.linspace(u[1], v[1], n), 1).all():
                return [u, v]
        return [b]


def langs(p, d):
    """Punkt og retning (grader, Minecraft) i avstand d langs linja p."""
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    f = lambda v: np.array([np.interp(v, u, p[:, 0]), np.interp(v, u, p[:, 1])])
    a, b = f(np.clip(d - 6, 0, u[-1])), f(np.clip(d + 6, 0, u[-1]))
    return f(d), np.degrees(np.arctan2(-(b[0] - a[0]), b[1] - a[1])), u[-1]


INN = 0.6  # blokker per steg det siste stykket inn til kaia, og ut igjen


def tidsplan(etapper, vmax, sjo, hoyre=5.0, anlop=()):
    """Biter (t, x, z, yaw, fart) for turen gjennom alle etappene og tilbake, hvor lang runden er i steg, og avgangene.

    anlop er stedet båten ligger ved hvert stopp, eller None der den blir liggende ute. Ut igjen rygger den, og da er farten
    negativ. En avgang er (steg, nummeret til stoppet båten går fra, nummeret til endestoppet, steget den er framme ved det
    neste stoppet)."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d

    P: list[tuple[float, float, float]] = []  # (x, z, yaw) for hvert steg
    avganger, siste = [], len(etapper)
    ved = list(anlop) or [None] * (siste + 1)

    def snu(yaw):
        x, z, a = P[-1]
        dy = (yaw - a + 180) % 360 - 180
        P.extend((x, z, a + dy * k / SVING) for k in range(1, SVING + 1))

    def rett(fra, til, yaw):
        n = max(1, math.ceil(math.dist(fra, til) / INN))
        P.extend((*(np.array(fra) + (np.array(til) - fra) * k / n), yaw) for k in range(1, n + 1))

    for tur, til in ((etapper, siste), ([e[::-1] for e in etapper[::-1]], 0)):
        for nr, e in enumerate(tur):
            a, b = (nr, nr + 1) if til else (siste - nr, siste - nr - 1)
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
            if k := ved[a]:
                if not P:
                    P.append((k.x, k.z, k.retning))
                fra = len(P) - 1
                rett((k.x, k.z), k.fra, k.retning)
                snu(yaw[0])
            else:
                if P:
                    snu(yaw[0])
                fra = len(P)
            P += list(zip(x, z, yaw))
            if k := ved[b]:
                snu(k.retning)
                rett(k.fra, (k.x, k.z), k.retning)
            avganger.append((fra, a, til, len(P) - 1))
            P += [P[-1]] * STOPP
    if not ved[0]:
        snu(P[0][2])
    P = np.array(P)
    T = len(P)
    stille = np.r_[(np.diff(P, axis=0)[:, :2] == 0).all(1), True]  # en båt ved kai skal ligge helt i ro
    ut, i = [], 0
    while i < T:  # slå sammen steg som ligger på en rett linje med jevn fart
        j = i + 1
        best = (i + 1, 0.0, P[i, 2])
        while j < min(T, i + 60):
            v = (P[j, :2] - P[i, :2]) / (j - i)
            n = np.arange(j - i + 1)[:, None]
            feil = np.hypot(*(P[i, :2] + v * n - P[i : j + 1, :2]).T).max()
            vri = np.abs((P[i : j + 1, 2] - P[i, 2] + 180) % 360 - 180).max()
            if feil > 0.6 or vri > 6 or stille[j - 1] != stille[i]:
                break
            f, retning = float(np.hypot(*v)), math.degrees(math.atan2(-v[0], v[1]))
            if math.cos(math.radians(retning - P[i, 2])) < 0:  # båten rygger
                f, retning = -f, retning + 180
            best = (j, f, retning if abs(f) > 0.05 else P[i, 2])
            j += 1
        ut.append((i, float(P[i, 0]), float(P[i, 1]), float((best[2] + 180) % 360 - 180), best[1]))
        i = best[0]
    return ut, T, avganger


def stilling(plan, t):
    """(x, z, yaw) på steg t."""
    k = max(i for i, b in enumerate(plan) if b[0] <= t)
    t0, x, z, yaw, v = plan[k]
    r = math.radians(yaw)
    return x - math.sin(r) * v * (t - t0), z + math.cos(r) * v * (t - t0), yaw


def lag(ruter, linjer, G, T, sjo, havn=None, logg=print) -> list[Rutebat]:
    """Alle rutene, planlagt i blokker. Med havn legger båtene til ved en kai eller en strand."""
    N, ut = nett(linjer), []  # linjer: punktene i hver rutelinje, fra kart.py
    opptatt: dict[tuple, str] = {}  # stedet en båt ligger, og ruten den går i
    for q in ruter:
        navn, modell, v, n, stopp = q.navn, q.modell, q.fart, q.antall, q.stopp
        try:
            xy = [T.transform(lo, la) for _, la, lo in stopp]
            et: list = []
            anlop = [_anlop(havn, sjo, G, p, modell, opptatt, navn) for p in xy]
            for (a, ka), (b, kb) in zip(zip(xy, anlop), zip(xy[1:], anlop[1:])):
                p = [tuple(float(q) for q in G.cell(*r)) for r in korteste(N, a, b)]
                p[0], p[-1] = ka.fra if ka else p[0], kb.fra if kb else p[-1]
                e = sjo.seil(p)
                if ka:
                    e[0] = ka.fra
                if kb:
                    e[-1] = kb.fra
                if et and not ka:
                    e = np.concatenate([et[-1][-1:], e])
                et.append(e)
            plan, runde, avganger = tidsplan(et, v, sjo, anlop=anlop)
            ved = [(k.x, k.z) if k else tuple(map(float, e)) for k, e in zip(anlop, [et[0][0]] + [e[-1] for e in et])]
            steder = [(q[0], *p) for q, p in zip(stopp, ved)]
            i_land = [k.i_land if k else None for k in anlop]
            ut.append(Rutebat(navn, modell, n, plan, runde, steder, avganger, i_land))
            logg(
                f"  {navn}: {sum(langs(e, 0)[2] for e in et) * G.s / 1000:.0f} km, {len(plan)} biter, runde {runde / 120:.0f} min"
            )
        except RuntimeError as ex:
            logg(f"  {navn} utelatt: {ex}")
    return ut


NAER_M = 600  # så langt fra stoppet i definisjonen kan kaia være


def _anlop(havn, sjo, G, p, modell, opptatt, navn):
    """Der båten legger til, eller None. To ruter ligger ikke på samme sted, for båtene kan være der samtidig."""
    if havn is None:
        return None
    x, z = (float(v) for v in G.cell(*p))
    andre = [sted for sted, rute in opptatt.items() if rute != navn]
    lengde, bredde = modeller.storrelse(modell)
    rom = max(1.5, math.hypot(lengde, bredde) / 2 / sjo.q + 0.7)  # båten snur der det siste stykket begynner
    k = havn.finn(x, z, round(NAER_M / G.s), lengde, bredde, lambda a, b: sjo.ok(a, b, rom), andre)
    if k:
        opptatt[k.x, k.z] = navn
    return k
