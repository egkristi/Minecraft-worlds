# SPDX-License-Identifier: Apache-2.0
"""Følger vannet fra hver bekk til havet, i de ferdige blokkene.

Vannet deles i flater: naboceller i samme høyde. En bekk er en trapp av slike flater. Hver flate får høyden vannet må opp i
for å nå havet. Er den større enn flatens egen høyde, renner bekken oppover et sted. Finnes det ingen vei, stopper den.
"""

import heapq
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage as ndi

from ..minecraft.flate import Flate
from ..motor.landskap import NOWATER

LAND, HAV = -1, -2  # i kantene av en region
SLUTT = 20  # blokker. Så nær enden av en bekk i kartet er det den samme enden
TJERN = 40  # et vann alene med færre celler enn dette er et tjern når det er bredere enn én blokk et sted


@dataclass
class Vannflater:
    """Flatene i én region, og hvordan de henger sammen."""

    niva: np.ndarray
    celler: np.ndarray
    vann: np.ndarray  # flaten er så bred at den er et vann og ikke en bekk
    tett: np.ndarray  # flaten er minst to blokker bred et sted
    hav: np.ndarray  # flaten ligger inntil havet
    sted: np.ndarray  # (x, z) for den første cella i hver flate
    bekk: np.ndarray  # (x, z, flate) for hver celle som ikke er i et vann
    kanter: np.ndarray  # par av flater i ulik høyde som ligger inntil hverandre
    sider: dict[str, np.ndarray]  # nr, LAND eller HAV langs kantene: vest, ost, nord og sor


def _par(a: np.ndarray):
    """Hver celle og de fire naboene som gir hvert par én gang: (cella, naboen)."""
    yield a[:, :-1], a[:, 1:]
    yield a[:-1], a[1:]
    yield a[:-1, :-1], a[1:, 1:]
    yield a[:-1, 1:], a[1:, :-1]


def flatene(f: Flate, hav: int, x0: int = 0, z0: int = 0) -> Vannflater:
    """Vannflatene i en region som begynner i (x0, z0)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    ferskt = (f.vann != NOWATER) & (f.vann != hav)
    sjo = ((f.vann == hav) | (f.bakke == NOWATER)).astype(bool)
    nr = np.full(ferskt.shape, LAND, np.int32)
    n = int(ferskt.sum())
    nr[ferskt] = np.arange(n)
    niva = f.vann[ferskt].astype(np.int32)
    a, b = (np.concatenate(v) for v in zip(*[(p[m], q[m]) for p, q in _par(nr) for m in [(p >= 0) & (q >= 0)]]))
    like = niva[a] == niva[b]
    _, flate = connected_components(coo_matrix((np.ones(like.sum(), bool), (a[like], b[like])), (n, n)), directed=False)
    m = int(flate.max()) + 1 if n else 0
    kanter = np.sort(np.stack([flate[a[~like]], flate[b[~like]]], 1), axis=1)
    nr[ferskt] = flate
    nr[sjo] = HAV
    z, x = np.nonzero(ferskt)
    forste = np.full(m, n, np.int64)
    np.minimum.at(forste, flate, np.arange(n))
    midt = np.zeros(m, bool)  # en celle med samme flate hele veien rundt
    indre = (ndi.minimum_filter(nr, 3, mode="nearest") == ndi.maximum_filter(nr, 3, mode="nearest")) & ferskt
    midt[nr[indre]] = True
    tett = np.zeros(m, bool)
    fire = (nr[1:, 1:] == nr[1:, :-1]) & (nr[1:, 1:] == nr[:-1, 1:]) & (nr[1:, 1:] == nr[:-1, :-1])
    tett[nr[1:, 1:][fire & ferskt[1:, 1:]]] = True
    ved = np.zeros(m, bool)
    ved[nr[ndi.binary_dilation(sjo, np.ones((3, 3))) & ferskt]] = True
    return Vannflater(
        niva=niva[forste] if m else np.zeros(0, np.int32),
        celler=np.bincount(flate, minlength=m),
        vann=midt,
        tett=tett,
        hav=ved,
        sted=np.stack([x[forste] + x0, z[forste] + z0], 1) if m else np.zeros((0, 2), np.int64),
        bekk=np.stack([x + x0, z + z0, flate], 1)[~midt[flate]] if m else np.zeros((0, 3), np.int64),
        kanter=np.unique(kanter, axis=0).reshape(-1, 2),
        sider=dict(vest=nr[:, 0].copy(), ost=nr[:, -1].copy(), nord=nr[0].copy(), sor=nr[-1].copy()),
    )


@dataclass
class Vannlop:
    """Alle bekkene i en verden, målt i celler."""

    celler: int  # bekker, uten vannene de går gjennom
    nedover: int  # når havet uten å gå oppover
    en_opp: int  # må opp én blokk
    mer_opp: int  # må opp to blokker eller mer
    verst: tuple[int, int, int]  # blokker opp, x og z
    stopper: int  # celler i bekker som aldri når havet
    ender: list[tuple[int, int, int, bool]]  # (celler, x, z, ender i et vann) for hver av dem, den lengste først
    i_kartet: list[tuple[int, int, int, bool]] = field(
        default_factory=list
    )  # de som slutter der bekken gjør det i kartet


def folg(
    ruter: dict[tuple[int, int], Vannflater], nx: int, nz: int, minst: int = 3, slutter: np.ndarray | None = None
) -> Vannlop:
    """Setter regionene sammen og følger vannet. Kanten av verdenen regnes som utløp. ruter er {(rx, rz): flatene}.

    Vannløp med færre bekkeceller enn minst telles ikke. slutter er (x, z) der bekkene slutter i kartet, i blokker. Et vannløp som
    når fram dit, stopper ikke."""
    start, n = {}, 0
    for k, r in ruter.items():
        start[k] = n
        n += len(r.niva)
    if not n:
        return Vannlop(0, 0, 0, 0, (0, 0, 0), 0, [])
    slaa = lambda navn: np.concatenate([getattr(r, navn) for r in ruter.values()])
    niva, celler, vann, tett, ut, sted = (slaa(q) for q in ("niva", "celler", "vann", "tett", "hav", "sted"))
    kanter = [r.kanter + start[k] for k, r in ruter.items()]

    def langs(side: str, faste: int, lengde: int, loddrett: bool) -> np.ndarray:
        """Flatene langs en hel skjøt. En region som ikke er skrevet, er hav."""
        q = np.full(lengde * 512, HAV, np.int64)
        for i in range(lengde):
            k = (faste, i) if loddrett else (i, faste)
            if k in ruter:
                s = ruter[k].sider[side].astype(np.int64)
                q[i * 512 : i * 512 + 512] = np.where(s >= 0, s + start[k], s)
        return q

    def skjot(p: np.ndarray, q: np.ndarray) -> None:
        for d in (-1, 0, 1):
            a, b = (p[max(d, 0) : len(p) + min(d, 0)], q[max(-d, 0) : len(q) + min(-d, 0)])
            m = (a >= 0) & (b >= 0)
            kanter.append(np.stack([a[m], b[m]], 1))
            ut[a[(a >= 0) & (b == HAV)]] = True
            ut[b[(b >= 0) & (a == HAV)]] = True

    for i in range(1, nx):
        skjot(langs("ost", i - 1, nz, True), langs("vest", i, nz, True))
    for j in range(1, nz):
        skjot(langs("sor", j - 1, nx, False), langs("nord", j, nx, False))
    for kant in (langs("vest", 0, nz, True), langs("ost", nx - 1, nz, True), langs("nord", 0, nx, False), langs("sor", nz - 1, nx, False)):  # fmt: skip
        ut[kant[kant >= 0]] = True

    par = np.unique(np.sort(np.concatenate(kanter), axis=1), axis=0)
    par = par[par[:, 0] != par[:, 1]]
    like = par[niva[par[:, 0]] == niva[par[:, 1]]]  # samme vann på begge sider av en skjøt
    while (ulike := vann[like[:, 0]] != vann[like[:, 1]]).any():
        vann[like[ulike]] = True
    opp = _hoyest_paa_veien(niva, ut, par) - niva
    bekk = ~vann
    naar = opp >= 0
    tell = lambda m: int(celler[m & bekk].sum())
    i = int(np.where(naar & bekk, opp, -1).argmax())
    ved = _flatene_ved(slutter, np.concatenate([r.bekk + (0, 0, start[k]) for k, r in ruter.items()]))
    ender, i_kartet = _uten_utlop(naar, par, celler, vann, tett, niva, sted, minst, ved)
    return Vannlop(
        celler=tell(naar) + sum(e[0] for e in ender + i_kartet),
        nedover=tell(opp == 0),
        en_opp=tell(opp == 1),
        mer_opp=tell(opp > 1),
        verst=(max(int(opp[i]), 0), int(sted[i, 0]), int(sted[i, 1])),
        stopper=sum(e[0] for e in ender),
        ender=ender,
        i_kartet=i_kartet,
    )


def _flatene_ved(slutter: np.ndarray | None, bekk: np.ndarray) -> np.ndarray:
    """Flatene med vann nær et av stedene. bekk er (x, z, flate)."""
    from scipy.spatial import cKDTree

    if slutter is None or not len(slutter) or not len(bekk):
        return np.zeros(0, int)
    treff = cKDTree(bekk[:, :2]).query_ball_point(slutter, SLUTT)
    return np.unique(bekk[[i for q in treff for i in q], 2]).astype(int)


def _naboer(n: int, kanter: np.ndarray) -> tuple[list[int], list[int]]:
    """Naboene til flate i er nabo[fra[i]:fra[i + 1]]."""
    a = np.concatenate([kanter, kanter[:, ::-1]])
    a = a[np.argsort(a[:, 0], kind="stable")]
    return np.searchsorted(a[:, 0], np.arange(n + 1)).tolist(), a[:, 1].tolist()


def _hoyest_paa_veien(niva: np.ndarray, ut: np.ndarray, kanter: np.ndarray) -> np.ndarray:
    """Det høyeste punktet på den laveste veien fra hver flate til et utløp. Uten utløp er det lavere enn alt annet."""
    fra, nabo = _naboer(len(niva), kanter)
    h = niva.tolist()
    svar = [-(10**6)] * len(h)
    ko = [(h[i], i) for i in np.flatnonzero(ut).tolist()]
    for v, i in ko:
        svar[i] = v
    heapq.heapify(ko)
    ferdig = bytearray(len(h))
    for _, i in ko:
        ferdig[i] = 1
    while ko:
        v, i = heapq.heappop(ko)
        for j in nabo[fra[i] : fra[i + 1]]:
            if not ferdig[j]:
                ferdig[j] = 1
                svar[j] = max(v, h[j])
                heapq.heappush(ko, (svar[j], j))
    return np.array(svar)


def _uten_utlop(naar, kanter, celler, vann, tett, niva, sted, minst: int, ved: np.ndarray) -> tuple[list, list]:
    """Vannløpene som ikke når havet: (bekkeceller, x, z, om det ender i et vann). x og z er der det laveste vannet ligger.

    Et tjern uten bekk inn eller ut er ikke et vannløp. Den andre lista er de som har en av flatene i ved."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    n = len(niva)
    k = kanter[~naar[kanter[:, 0]]]
    _, lop = connected_components(coo_matrix((np.ones(len(k), bool), (k[:, 0], k[:, 1])), (n, n)), directed=False)
    i = np.flatnonzero(~naar)
    i = i[np.lexsort((niva[i], lop[i]))]  # det laveste først i hvert vannløp
    lengde = np.bincount(lop[i], np.where(vann[i], 0, celler[i]), n).astype(int)
    _, forste = np.unique(lop[i], return_index=True)
    siste = np.r_[forste[1:], len(i)][: len(forste)] - 1
    i_lopet = np.bincount(lop[i], tett[i], n) > 0
    tjern = (niva[i[forste]] == niva[i[siste]]) & i_lopet[lop[i[forste]]] & (lengde[lop[i[forste]]] < TJERN)
    forste = forste[~tjern]
    i_kartet = np.zeros(n, bool)
    i_kartet[lop[ved]] = True
    delt: tuple[list, list] = [], []
    for q in i[forste]:
        if lengde[lop[q]] >= minst:
            delt[int(i_kartet[lop[q]])].append((int(lengde[lop[q]]), int(sted[q, 0]), int(sted[q, 1]), bool(vann[q])))
    return sorted(delt[0], reverse=True), sorted(delt[1], reverse=True)


def ender_i_kartet(linjer, hoyde) -> np.ndarray:
    """(x, z) der en bekk i kartet slutter uten at en annen tar over. linjer er (x, z) langs hver bekk, og hoyde(x, z) er terrenget."""
    begynner, slutter = set(), []
    for p in linjer:
        a, b = tuple(p[0]), tuple(p[-1])
        ha, hb = hoyde(*a), hoyde(*b)
        begynner |= {a} if ha > hb else {b} if hb > ha else set()
        slutter += [b] if ha > hb else [a] if hb > ha else [a, b]
    return np.array([q for q in slutter if q not in begynner]).reshape(-1, 2)
