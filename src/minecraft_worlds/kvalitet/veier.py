# SPDX-License-Identifier: Apache-2.0
"""Følger de kartlagte veiene gjennom den ferdige verdenen: brudd, stigning og broer."""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from .maaling import BORTE, BRO, I_HUS, I_TRE, I_VANN, VEIEN

STIER = ("path", "footway", "steps", "bridleway")
STIGNING_M = 100  # stigningen måles over så mange meter, for én blokk er mye på kort avstand
BRATT = 0.20


@dataclass
class Veipunkter:
    """Et punkt for hver blokk langs linjene. fra[i]:fra[i + 1] er linje i."""

    xz: np.ndarray
    meter: np.ndarray  # avstanden fra begynnelsen av linja
    fra: np.ndarray
    bro: np.ndarray  # én verdi per linje
    ender: list[tuple]  # (start, slutt) for hver linje, som avrundede koordinater


def punktene(linjer, G, med, stier: bool) -> Veipunkter:
    """linjer er (linje, egenskaper) i meter. med(x, z) sier hvilke punkter som er i den delen av verdenen som er bygd."""
    xz, meter, fra, bro, ender = [], [], [0], [], []
    for l, t in linjer:
        if "highway" not in t or (t["highway"] in STIER) != stier:
            continue
        p = np.asarray(l.coords)[:, :2]
        u = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        q = np.linspace(0, u[-1], max(2, int(u[-1] / G.s) + 1))
        x, z = (np.floor(v).astype(np.int64) for v in G.cell(np.interp(q, u, p[:, 0]), np.interp(q, u, p[:, 1])))
        inne = (x >= 0) & (z >= 0) & (x < G.W) & (z < G.H)
        if not inne.all() or not med(x, z).all():
            continue
        xz.append(np.stack([x, z], 1))
        meter.append(q)
        fra.append(fra[-1] + len(q))
        bro.append("bro" in t)
        ender.append(tuple(tuple(np.round(p[i]).astype(int).tolist()) for i in (0, -1)))
    if not xz:
        return Veipunkter(np.zeros((0, 2), np.int32), np.zeros(0), np.array(fra), np.zeros(0, bool), [])
    return Veipunkter(np.concatenate(xz).astype(np.int32), np.concatenate(meter), np.array(fra), np.array(bro), ender)


@dataclass
class Veisvar:
    """Hvordan linjene ble i verdenen. Lengdene er i kilometer."""

    km: float
    hel: float  # andelen av punktene der det er vei
    brudd: dict[int, int]  # antall sammenhengende hull, etter hva som er der i stedet
    verst: tuple[int, int, int]  # det lengste hullet: punkter, x og z
    hull: np.ndarray  # (punkter, x, z, hva som er der) for hvert hull
    brohull: np.ndarray  # (x, z) for det første punktet uten dekke på hver bro som ikke er hel
    trinn: int  # steder der veien går mer enn én blokk opp eller ned på én blokk
    bratt: float  # andelen som stiger mer enn BRATT over STIGNING_M
    broer: int
    hele_broer: int  # broer som har dekke over alt vannet de krysser
    ende: np.ndarray  # høydeforskjellen i blokker mellom en bro og veien den møter


def svar(p: Veipunkter, y: np.ndarray, hva: np.ndarray) -> Veisvar:
    """y og hva er det maaling fant i hvert punkt."""
    n = len(p.fra) - 1
    linje = np.repeat(np.arange(n), np.diff(p.fra))
    vei, paa_bro = ~p.bro[linje], p.bro[linje]
    ok = (hva == VEIEN) | (hva == BRO)
    # hull: sammenhengende punkter uten vei på samme linje
    hull = ~ok & vei
    start = hull & ~np.r_[False, hull[:-1] & (linje[1:] == linje[:-1])]
    nr = np.cumsum(start)[hull] - 1
    lengde = np.bincount(nr) if hull.any() else np.zeros(0, int)
    grunn = hva[start]
    alle = np.column_stack([lengde, p.xz[start], grunn]).astype(int)
    l, x, z = alle[lengde.argmax(), :3].tolist() if len(alle) else (0, 0, 0)
    samme = (linje[1:] == linje[:-1]) & ok[1:] & ok[:-1]
    trinn = int((samme & (np.abs(np.diff(y)) > 1)).sum())
    bratte, malte = _bratt(p, y, ok & vei)
    # en bro er hel når ingen av punktene er vann
    hele = np.ones(n, bool)
    vaatt = np.flatnonzero(paa_bro & (hva == I_VANN))
    hele[linje[vaatt]] = False
    _, forste = np.unique(linje[vaatt], return_index=True)
    return Veisvar(
        km=sum(float(p.meter[p.fra[i + 1] - 1]) for i in range(n)) / 1000,
        hel=float(ok[vei].mean()) if vei.any() else 1.0,
        brudd={k: int((grunn == k).sum()) for k in (I_VANN, I_HUS, I_TRE, BORTE)},
        verst=(l, x, z),
        hull=alle,
        brohull=p.xz[vaatt[forste]],
        trinn=trinn,
        bratt=bratte / malte if malte else 0.0,
        broer=int(p.bro.sum()),
        hele_broer=int((hele & p.bro).sum()),
        ende=_broender(p, y, hva),
    )


def _bratt(p: Veipunkter, y: np.ndarray, ok: np.ndarray) -> tuple[int, int]:
    """Hvor mange punkter som er brattere enn BRATT, og hvor mange som er målt. y er i blokker."""
    bratte = malte = 0
    for a, b in zip(p.fra, p.fra[1:]):
        if b - a < 3 or p.meter[b - 1] < STIGNING_M:
            continue
        s = p.meter[a + 1] - p.meter[a]
        k = max(1, round(STIGNING_M / s))
        m = ok[a : b - k] & ok[a + k : b]
        blokk = p.meter[b - 1] / (b - a - 1)  # meter per punkt er meter per blokk, for det er ett punkt per blokk
        bratte += int((np.abs(y[a + k : b] - y[a : b - k])[m] * blokk / (k * s) > BRATT).sum())
        malte += int(m.sum())
    return bratte, malte


def _broender(p: Veipunkter, y: np.ndarray, hva: np.ndarray, langt: int = 5) -> np.ndarray:
    """Høydeforskjellen der en bro møter en vei: fra enden av dekket til den første ruta der veien ligger på bakken.

    Veien går inn under dekket, så det er noen ruter imellom. Er det flere enn langt, måles møtet ikke."""
    broer: dict[tuple, list[int]] = defaultdict(list)
    veier: dict[tuple, list[int]] = defaultdict(list)
    for i, (a, b) in enumerate(p.ender):
        fra, til = int(p.fra[i]), int(p.fra[i + 1])
        for punkt, k in ((a, range(fra, til)[:langt]), (b, range(til - 1, fra - 1, -1)[:langt])):
            if p.bro[i]:
                broer[punkt].append(int(y[k[0]]))
            elif (n := next((q for q in k if hva[q] == VEIEN), None)) is not None:
                veier[punkt].append(int(y[n]))
    return np.array([min(abs(h - v) for v in veier[q]) for q, b in broer.items() if q in veier for h in b], int)
