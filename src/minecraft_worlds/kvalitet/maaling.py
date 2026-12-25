# SPDX-License-Identifier: Apache-2.0
"""Leser alle regionene i en ferdig verden én gang, og gir det kontrollene trenger fra hver av dem."""

import struct
import zlib
from collections.abc import Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..logg import log
from ..minecraft.blokker import B
from ..minecraft.flate import FRI, HUS, KAI, KLOPP, KODER, LOFT, LOV, STAMME, VEI, Flate, les, tom
from ..motor.landskap import NOWATER
from ..motor.rutenett import Grid
from .vannlop import Vannflater, flatene

CHUNKER = 1024  # i en hel region
# det som er i en rute på veien
VEIEN, BRO, I_VANN, I_HUS, I_TRE, BORTE = range(6)
INNTIL_TORT, INNTIL_VANN = 1, 2  # det som er rett ved siden av et hus. Vann er ferskvann


@dataclass
class Oppgave:
    """Én region, og punktene kontrollene spør om der. Alle koordinater er blokker i verdenen."""

    fil: Path
    rx: int
    rz: int
    hav: int
    vei: np.ndarray = field(default_factory=lambda: np.zeros((0, 2), np.int32))  # (x, z)
    punkter: np.ndarray = field(default_factory=lambda: np.zeros((0, 3), np.int32))  # (x, y, z)


@dataclass
class Punkt:
    """Kolonnen ved et punkt."""

    fri: bool  # plass til en spiller, to blokker
    fast: bool  # terreng rett under
    i_vann: bool  # blokken er vann
    fall: int  # blokker ned til det første som ikke er luft, planter eller skilt
    over_vann: bool  # det er vann der en faller


@dataclass
class Del:
    """Det kontrollene får fra én region."""

    rx: int
    rz: int
    bakke: np.ndarray  # halv oppløsning
    vann: np.ndarray
    bekker: Vannflater
    hus: np.ndarray  # (x, z, INNTIL_TORT og INNTIL_VANN) for hver kolonne som er del av et hus
    kai: np.ndarray  # (x, z, om den ligger inntil land)
    vei: np.ndarray  # (y, hva som er der) for hvert veipunkt
    punkter: list[Punkt | None]  # None når kolonnen ikke er skrevet
    trær: dict[str, int]
    galt: str = ""  # hvorfor regionen ikke er hel
    avtrykk: str = ""  # av innholdet i chunkene


def _naer(m: np.ndarray) -> np.ndarray:
    from scipy import ndimage as ndi

    return ndi.binary_dilation(m, np.ones((3, 3)))


def _steder(m: np.ndarray, o: Oppgave, *ekstra: np.ndarray) -> np.ndarray:
    z, x = np.nonzero(m)
    return np.stack([x + o.rx * 512, z + o.rz * 512, *(e[m] for e in ekstra)], 1).astype(np.int32)


def _veien(f: Flate, x: np.ndarray, z: np.ndarray) -> np.ndarray:
    """(y for veidekket, hva som er der) for hvert punkt."""
    har = lambda bit: (f.over[z, x] & bit) > 0
    bro, klopp = f.bro[z, x], har(KLOPP)
    vaatt = (f.vann[z, x] != NOWATER) & ~klopp
    paa_bakken = (VEI[f.dekke[z, x]] | klopp) & ~vaatt
    bakke = np.where(klopp, f.vann[z, x], f.bakke[z, x])
    hva = np.select(
        [bro != NOWATER, har(HUS), har(STAMME), paa_bakken, vaatt], [BRO, I_HUS, I_TRE, VEIEN, I_VANN], BORTE
    )
    return np.stack([np.where(bro != NOWATER, bro, bakke), hva], 1).astype(np.int32)


def _punkt(f: Flate, x: int, y: int, z: int) -> Punkt | None:
    if (z >> 4, x >> 4) not in f.chunker:
        return None
    fall = 0
    while y - fall > -2048 and FRI[f.blokk(x, y - fall - 1, z)]:
        fall += 1
    under = KODER[f.blokk(x, y - 1, z)]
    return Punkt(
        fri=bool(FRI[f.blokk(x, y, z)] and FRI[f.blokk(x, y + 1, z)]),
        fast=not under & LOFT,
        i_vann=f.blokk(x, y, z) == B["water"],
        fall=fall,
        over_vann=f.blokk(x, y - fall - 1, z) == B["water"],
    )


def i_aapent_hav(y: int, hav: int) -> Punkt:
    """Der ingen region er skrevet med vilje, for spillet lager det flate havet utenfor kartet selv."""
    return Punkt(fri=y > hav, fast=y <= hav + 1, i_vann=y <= hav, fall=max(0, y - hav - 1), over_vann=True)


def _trær(f: Flate) -> dict[str, int]:
    """Antall kolonner med trær, og med trær der de ikke skal være."""
    hus, stamme, lov = f.har(HUS), f.har(STAMME), f.har(LOV)
    inne = 0
    for z, x in zip(*np.nonzero(hus & lov)):  # løv over taket er i orden, løv under det er inne i huset
        y0, v = f.chunker[int(z) >> 4, int(x) >> 4]
        kol = v[max(int(f.bakke[z, x]) + 1 - y0, 0) :, z & 15, x & 15]
        tak = np.flatnonzero((KODER[kol] & HUS > 0) | (kol == B["moss_block"]))[-1]  # det kan være torv på taket
        inne += bool(np.flatnonzero(KODER[kol] & LOV)[0] < tak)
    return dict(
        stammer=int(stamme.sum()),
        stamme_i_hus=int((stamme & hus).sum()),
        stamme_i_vann=int((stamme & (f.vann != NOWATER)).sum()),
        lov_i_hus=inne,
        lov_i_bakken=int((lov & (f.dekke == B["dirt"])).sum()),  # jord ligger aldri øverst av seg selv
        land=int(((f.bakke != NOWATER) & (f.vann == NOWATER)).sum()),
    )


def maal(o: Oppgave) -> Del:
    """Leser én region. Er filen ødelagt, måles resten av verdenen likevel."""
    galt = ""
    try:
        f = les(o.fil)
        if mangler := CHUNKER - len(f.chunker):
            galt = f"mangler {mangler} chunker"
    except (ValueError, KeyError, IndexError, struct.error, zlib.error) as ex:
        f, galt = tom(), f"kan ikke leses ({type(ex).__name__})"
    skrevet = f.bakke != NOWATER
    land = skrevet & (f.vann == NOWATER)
    hus = f.har(HUS)
    inntil = _naer(land & ~hus) * INNTIL_TORT + _naer((f.vann != NOWATER) & (f.vann != o.hav)) * INNTIL_VANN
    vx, vz = o.vei[:, 0] - o.rx * 512, o.vei[:, 1] - o.rz * 512
    return Del(
        rx=o.rx,
        rz=o.rz,
        bakke=f.bakke[::2, ::2].copy(),
        vann=f.vann[::2, ::2].copy(),
        bekker=flatene(f, o.hav, o.rx * 512, o.rz * 512),
        hus=_steder(hus, o, inntil),
        kai=_steder(f.har(KAI), o, _naer(land)),
        vei=_veien(f, vx, vz),
        punkter=[_punkt(f, int(x) - o.rx * 512, int(y), int(z) - o.rz * 512) for x, y, z in o.punkter],
        trær=_trær(f),
        galt=galt,
        avtrykk=f.avtrykk,
    )


def alle(oppgaver: Iterable[Oppgave], prosesser: int) -> Iterator[Del]:
    """Leser regionene. Rekkefølgen er den samme som i oppgaver."""
    oppgaver = list(oppgaver)
    with ProcessPoolExecutor(prosesser) as ex:
        for i, d in enumerate(ex.map(maal, oppgaver, chunksize=4), 1):
            if i % 200 == 0 or i == len(oppgaver):
                log(f"  {i}/{len(oppgaver)} regioner")
            yield d


def hoydene(region: Path, G: Grid, hav: int, havbunn: int, prosesser: int) -> dict[str, np.ndarray]:
    """Bakken og vannet i en ferdig verden, i halv oppløsning. Der det ikke er skrevet noe, er det hav."""
    ut = {"ground": np.full((G.H // 2, G.W // 2), hav - havbunn, np.int16), "water": np.full((G.H // 2, G.W // 2), hav, np.int16)}  # fmt: skip
    for d in alle(regionene(region, G, hav), prosesser):
        her = np.s_[d.rz * 256 : d.rz * 256 + 256, d.rx * 256 : d.rx * 256 + 256]
        for k, v in (("ground", d.bakke), ("water", d.vann)):
            ut[k][her] = np.where(d.bakke != NOWATER, v, ut[k][her])
    return ut


def regionene(region: Path, G: Grid, hav: int) -> list[Oppgave]:
    """Regionfilene som er innenfor rutenettet."""
    ut = []
    for fil in sorted(region.glob("r.*.mca")):
        rx, rz = (int(q) for q in fil.name.split(".")[1:3])
        if 0 <= rx < G.W // 512 and 0 <= rz < G.H // 512:
            ut.append(Oppgave(fil, rx, rz, hav))
    return ut


def del_opp(punkter: np.ndarray, kolonne_z: int) -> dict[tuple[int, int], np.ndarray]:
    """Radene i punkter etter hvilken region de ligger i. x er kolonne 0, og z er kolonne_z. Gir radnumrene."""
    if not len(punkter):
        return {}
    rx, rz = punkter[:, 0] >> 9, punkter[:, kolonne_z] >> 9
    orden = np.lexsort((rx, rz))
    skille = np.flatnonzero(np.diff(rx[orden]) | np.diff(rz[orden])) + 1
    return {(int(rx[q[0]]), int(rz[q[0]])): q for q in np.split(orden, skille)}
