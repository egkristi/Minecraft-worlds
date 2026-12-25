# SPDX-License-Identifier: Apache-2.0
"""Bygårder og andre høye bygninger i tett by, med form og høyde fra laserdataene.

I en by henger bygningene sammen kvartal for kvartal. De er for store og for høye til å bli funnet som hus, og ble til skog.
"""

import numpy as np
from scipy import ndimage as ndi

from ..minecraft.blokker import B
from .landskap import NOWATER
from .overflate import gronnhet

HOYT_M = 2.5  # lavere enn dette er biler, gjerder og busker
# Hvor grønt noe er i satellittbildet når det er et tre. Målt i Oslo sentrum: 91 % av trekronene i parkene er grønnere, og 95 % av
# takene i N50s bymessige bebyggelse er mindre grønne. Ruheten i laserdataene skiller dem ikke.
GRONT = 0.03
TETT_M, TETT = (
    100,
    0.25,
)  # så mye av området rundt må være høyt og ikke grønt. Der husene står hver for seg, er det mindre
MINST_M2 = 200
LYST, RODT = 95, 0.01  # takene i Oslo sentrum: 20 % er lysere, og 12 % er rødere
FASADE_M = 20  # så bred er en gård før veggen skifter farge
VEGGER = ("white_concrete", "yellow_terracotta", "light_gray_concrete", "red_terracotta", "yellow_terracotta")


def taket(r, g, b) -> np.ndarray:
    """Blokken på taket, etter fargen i satellittbildet. Tegltak er røde, og store flate tak er ofte lyse."""
    r, g, b = (ndi.uniform_filter(q.astype(np.float32), 3) for q in (r, g, b))
    lys, rod = 0.3 * r + 0.59 * g + 0.11 * b, (r - b) / (r + g + b + 1)
    return np.select([lys > LYST, rod > RODT], [B["light_gray_concrete"], B["red_terracotta"]], B["deepslate_tiles"])


def _tett(chm, green, skog, kjent, punkt, g) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(byen, bygårdene, det som er høyt i byen uten å være trær). punkt er (x, y, ...) for registrerte bygninger.

    skog er skogen i kartet. Mørk granskog er ikke alltid grønn i bildet: 15 % av den i Nordmarka er like grå som et tak.
    kjent er grunnflatene kartet har. Oslo rådhus er grønt i bildet, men er et hus."""
    s, ingen = g.s, np.zeros(g.shape, bool)
    x, z = (np.asarray(v).astype(int) for v in g.cell(*np.array([q[:2] for q in punkt], float).T))
    inne = (x >= 0) & (z >= 0) & (x < g.W) & (z < g.H)
    hoyt = chm > HOYT_M
    graatt = hoyt & ((green <= GRONT) & ~skog | kjent)
    by = ndi.uniform_filter(graatt.astype(np.float32), 2 * round(TETT_M / s) + 1, mode="constant") > TETT
    if not inne.any() or not by.any():
        return ingen, ingen, ingen
    hus = ingen.copy()
    hus[z[inne], x[inne]] = True
    by &= ndi.distance_transform_edt(~hus) * s <= TETT_M
    m = graatt | (ndi.binary_closing(graatt, np.ones((3, 3))) & hoyt & ~skog)
    nr, n = ndi.label(m)
    antall = lambda q: np.bincount(nr[q & m], minlength=n + 1)
    alle = np.maximum(1, antall(m))
    # hele bygget er med når det meste av det står i byen, så kanten av byen ikke går tvers gjennom et kvartal
    gaard = (
        (alle * s * s >= MINST_M2)
        & (antall(by) > alle / 2)
        & (antall(ndi.binary_dilation(hus, iterations=max(1, round(8 / s)))) > 0)
    )
    gaard[0] = False
    return by, gaard[nr], gaard[nr] | (m & by)


def finn(L, rgb) -> None:
    """Finner byen og bygårdene i den, og tar dem ut av trehøydene."""
    chm, punkt = L.chm, L.kart.bygningspunkt
    L.by = L.bygard = np.zeros(L.g.shape, bool)
    if not L.omr.regler.bygarder or chm is None or not len(punkt):
        return
    grønt = gronnhet(*(q.astype(np.float32) for q in rgb))
    skog, kjent = L.kart.mask(["wood"], L.g), L.kart.mask(["grunnflate"], L.g)
    L.by, L.bygard, ikke_trær = _tett(chm, grønt, skog, kjent, punkt, L.g)
    L.bygardshoyde = np.where(L.bygard, chm, 0).astype(np.float32)
    chm[ikke_trær] = 0
    L.taket = taket(*rgb)


def uten_bekker(L, stykker: list) -> list:
    """De beregnede bekkene som ikke er i byen. Der går de i rør. Elver og bekker i kartet er ikke med her, og beholdes."""
    if not L.by.any():
        return stykker
    x, z = (
        v.astype(int) for v in L.g.cell(*np.array([((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b, *_ in stykker]).T)
    )
    ute = (x < 0) | (z < 0) | (x >= L.g.W) | (z >= L.g.H)
    by = ~ute & L.by[z.clip(0, L.g.H - 1), x.clip(0, L.g.W - 1)]
    return [q for q, i_by in zip(stykker, by) if not i_by]


def reis(L) -> None:
    """Bygger bygårdene: vegger der taket er høyere enn det ved siden av, vinduer i annenhver blokk, og flatt tak."""
    g, s, add = L.g, L.g.s, L.legg
    m = L.bygard = L.bygard & L.land & ~(L.vei | L.sti | L.lake | L.riv | L.see)
    if not m.any():
        return
    tak = L.omr.hav + np.round((L.h + L.bygardshoyde) * L.valg.hoydefaktor / s).astype(np.int16)
    jevnt = ndi.median_filter(np.where(m, tak, NOWATER), 3)  # piper, kvister og heishus
    tak = np.maximum(np.where(jevnt > NOWATER, jevnt, tak), L.ground + 2)
    ved_siden = np.pad(np.where(m, tak, L.ground), 1, mode="edge")
    lavest = np.minimum.reduce([ved_siden[:-2, 1:-1], ved_siden[2:, 1:-1], ved_siden[1:-1, :-2], ved_siden[1:-1, 2:]])
    z, x = np.nonzero(m)
    bunn, topp = np.maximum(L.ground, lavest)[m].astype(int) + 1, tak[m].astype(int)
    # fargen følger stedet, så den er lik i to byggeruter
    gx, gz = (np.floor(v / FASADE_M).astype(int) for v in (g.w + x * s, g.n - z * s))
    vegg = np.array([B[k] for k in VEGGER], np.uint8)[(gx * 7 + gz * 13) % len(VEGGER)]
    kol = np.floor((g.w + x * s) / s + 0.5).astype(int) + np.floor((g.n - z * s) / s + 0.5).astype(int)
    for y in range(int(bunn.min()), int(topp.max()) + 1):
        v = (y >= bunn) & (y < topp)
        vindu = (kol % 2 == 1) & ((y - L.ground[m]) % 2 == 0)
        add(x[v], y, z[v], np.where(vindu, B["glass"], vegg)[v])
        t = y == topp
        add(x[t], y, z[t], L.taket[z[t], x[t]])
    L.surf[m], L.water[m], L.fall[m] = B["cobblestone"], NOWATER, 0
    L.occupied[m] = L.hus[m] = True
