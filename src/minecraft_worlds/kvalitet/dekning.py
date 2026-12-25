# SPDX-License-Identifier: Apache-2.0
"""Hvor stor del av verdenen hver kilde dekket, hvor gamle dataene er, og hvor reserven ble brukt.

Kildene leses på nytt fra øyeblikksbildet i samme rekkefølge som når verdenen bygges. Da er svaret det samme.
"""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from ..kilder.kart import LAGENE
from ..kilder.protokoller import GeonorgeNedlasting
from ..kilder.valg import Kildevalg
from ..motor.rutenett import Grid, tiles, warp_into
from ..motor.terreng import OVERSIKT_M, clean_dem


@dataclass
class Bruk:
    """Det én kilde ga til ett lag."""

    lag: str
    kilde: str
    nr: int  # 0 er førstevalget, og resten er reserver
    andel: float
    av: str  # hva andelen er regnet av


def raster(valg: Kildevalg, lag: str, bruk: Callable, maske: np.ndarray, av: str) -> list[Bruk]:
    """bruk(kilde) sier hvor kilden har data, i rutenettet til masken. En reserve spørres bare når kildene foran den har hull."""
    ut, igjen, helt = [], maske.copy(), True
    for nr, k in enumerate(valg.kilder(lag)):
        if nr and helt:
            break
        try:
            a = bruk(k)
        except Exception:  # den svarte ikke da det ble hentet
            helt = False
            continue
        helt = bool(a.all())
        ut.append(Bruk(lag, k.kilde.navn, nr, float((igjen & a).sum() / max(maske.sum(), 1)), av))
        igjen &= ~a
    return ut


def terreng(valg: Kildevalg, g, crs: str, land: np.ndarray) -> list[Bruk]:
    """Hvem høydene kommer fra, i oversikten g. Kildene velges for hver rute, som i kilder/hoyde.py."""
    import rasterio

    kilder = valg.kilder("terreng")
    hvem = np.full(g.shape, np.nan, np.float32)
    for q in tiles(g, OVERSIKT_M, None, crs):
        fra, tr = None, None
        for nr, k in enumerate(kilder):
            try:
                sti = k.rute(q, OVERSIKT_M, crs)
            except Exception:  # den svarte ikke da det ble hentet
                continue
            with rasterio.open(sti) as d:
                har, tr = np.isfinite(clean_dem(d.read(1), d.nodata)), d.transform
            fra = np.full(har.shape, np.nan, np.float32) if fra is None else fra
            fra[har & np.isnan(fra)] = nr
            if np.isfinite(fra).all():
                break
        if fra is not None:
            warp_into(hvem, fra, tr, crs, g, "nearest")
    n = max(int(land.sum()), 1)
    andel = [float((hvem[land] == nr).sum()) / n for nr in range(len(kilder))]
    return [
        Bruk("terreng", k.kilde.navn, nr, a, "landet") for nr, (k, a) in enumerate(zip(kilder, andel)) if a or not nr
    ]


def _malte_dybder(k, g) -> np.ndarray:
    """Der kilden har en dybde. Når verdenen bygges, fylles resten av sjøen fra det nærmeste målte punktet."""
    import rasterio

    a = np.full(g.shape, np.nan, np.float32)
    for fil in k.utsnitt(g):
        with rasterio.open(fil) as d:
            v = d.read(1).astype(np.float32)
            v[(v >= 0) | (v < -6000) | (v == d.nodata)] = np.nan
            warp_into(a, v, d.transform, d.crs or k.kilde.projeksjon, g, "nearest")
    return np.isfinite(a)


def _bilder(k, g, naer, rader: int = 128) -> np.ndarray:
    """Der kilden har et bilde. Det leses i striper, for mosaikken av en stor verden er på flere gigabyte."""
    striper = [
        Grid(g.w, g.n - z * g.s, g.W, min(rader, g.H - z), g.s, g.proj)  # fliser hentes etter nummer, så de er de samme
        for z in range(0, g.H, rader)
    ]
    return np.concatenate([np.isfinite(k.bilde(q, naer)).all(0) for q in striper])


def kommunevis(valg: Kildevalg, kommuner: list[str]) -> list[Bruk]:
    """Kildene som gir en kommune om gangen. valg.brukt må være fylt ut av Kart."""
    ut = []
    for lag in LAGENE:
        for nr, k in enumerate(valg.kilder(lag)):
            if isinstance(k, GeonorgeNedlasting) and lag in valg.brukt.get(k.kilde.navn, ()):
                har = sum(k.hent(kommune) is not None for kommune in kommuner)
                ut.append(Bruk(lag, k.kilde.navn, nr, har / len(kommuner), "kommunene"))
    return ut


def alle(valg: Kildevalg, kommuner: list[str], crs: str, oversikt, keep, grovt, naer, land, sjoen) -> list[Bruk]:
    """keep er landet i rutenettet oversikt. land og sjoen er masker i rutenettet grovt, og naer sier hvor det trengs bilder.

    grovt må ha samme ytterkant som når verdenen bygges, for den avgjør hvilke filer kildene gir."""
    return [
        *terreng(valg, oversikt, crs, keep),
        *raster(valg, "sjobunn", lambda k: _malte_dybder(k, grovt), sjoen, "sjøen"),
        *raster(valg, "bilde", lambda k: _bilder(k, grovt, naer), land, "landet"),
        *kommunevis(valg, kommuner),
    ]
