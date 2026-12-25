# SPDX-License-Identifier: Apache-2.0
"""Stedet en verden viser: hva som er med, hvor dataene er, og hvordan de tilpasses."""

from ..kilder.cache import Cache
from ..konfigurasjon import Oppsett
from .ramme import Rammen
from .sted import Sted, lokaliteter
from .utsnittet import Utsnittet

__all__ = ["Rammen", "Sted", "Utsnittet", "finn", "lokaliteter"]


def finn(o: Oppsett, rot: Cache, bit: str | None = None, naboland: bool = False) -> Sted:
    """Stedet i konfigurasjonen. bit er LAT,LON,RADIUS når bare en del av det skal bygges."""
    if o["utsnitt.type"] == "ramme":
        return Rammen(o, rot)
    return Utsnittet(o, rot, bit, naboland)
