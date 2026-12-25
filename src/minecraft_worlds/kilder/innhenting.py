# SPDX-License-Identifier: Apache-2.0
"""Henter det motoren kommer til å spørre om, uten å regne på det.

Hvilke ruter og fliser som trengs, avgjøres av de samme funksjonene som når verdenen bygges. Går noe galt med én del, hentes
resten likevel, og cachen husker hva som mangler.
"""

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from functools import partial

from ..motor.rutenett import tiles
from ..motor.terreng import OVERSIKT_M, rutene
from . import stedsnavn
from .cache import IPlanen
from .hoyde import Hoyder
from .protokoller import LokalFil
from .valg import Kildevalg


def alle(oppgaver: Iterable[Callable[[], object]]) -> list[Exception]:
    """Gjør alle oppgavene, tre om gangen. Gir feilene."""

    def prov(f) -> Exception | None:
        try:
            f()
        except IPlanen:
            pass
        except Exception as ex:
            return ex
        return None

    with ThreadPoolExecutor(3) as ex:
        return [feil for feil in ex.map(prov, oppgaver) if feil]


def oversikt(cg, finn: Hoyder) -> list[Exception]:
    """Terrenget i 25 m, som avgjør hvor det er land."""
    return alle(partial(finn, "dtm", q, OVERSIKT_M) for q in tiles(cg, OVERSIKT_M, None, finn.crs))


def rutenett(g, kilder: Kildevalg, finn: Hoyder, near, naer_bilde, grovt=None, hele=None) -> list[Exception]:
    """Høyder, dybder og bilder i ett rutenett. hele er hele verdenen når g er en byggerute, se sjo.py. Gir feilene som ville stoppet byggingen. Det kan bygges uten dybder."""
    feil = alle(partial(finn, *q) for q in rutene(g, finn.crs, near, finn.har_overflate, grovt))
    alle(partial(k.utsnitt, hele or g) for k in kilder.kilder("sjobunn"))
    for k in kilder.kilder("bilde"):
        if not isinstance(k, LokalFil):
            feil += alle(partial(k.flis, *q) for q in k.fliser(g, naer_bilde))
    return feil


def navn(g, kilder: Kildevalg) -> None:
    """Stedsnavnene. Det kan bygges uten."""
    for k in kilder.kilder("stedsnavn")[:1]:
        alle(partial(k.rundt, *q) for q in stedsnavn.punkter(g, k.AVSTAND))
