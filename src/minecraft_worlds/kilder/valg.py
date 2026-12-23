# SPDX-License-Identifier: Apache-2.0
"""Hvilke kilder som brukes til hvert kartlag på ett sted, og hvilke som faktisk ble brukt."""

from typing import Any

import numpy as np

from ..konfigurasjon import Konfigurasjonsfeil, Oppsett
from ..logg import log
from ..motor.kontrakt import LAG, kontroller
from .cache import Cache
from .protokoller import PROTOKOLLER

Boks = tuple[float, float, float, float]  # vest, sør, øst, nord i grader
EGEN = "Egen"  # lisensen til filer du har selv


class Kildevalg:
    """Kildene i den rekkefølgen konfigurasjonen sier. Den første som dekker stedet og gir et gyldig svar, brukes."""

    def __init__(self, o: Oppsett, rot: Cache, sted: Boks | None = None, brukt: dict[str, set[str]] | None = None):
        self.oppsett, self.rot, self.sted = o, rot, sted
        self.brukt = {} if brukt is None else brukt  # kilde -> lagene den ga
        self.register = o.kilder
        tillatt = {*o["lisenser.tillatt"], EGEN}
        felles, verden = rot.under("geonorge"), rot.under(o.verden)
        self.objekter: dict[str, Any] = {}
        self.lag: dict[str, list[str]] = {}
        for lag, navn in o["lag"].items():
            for i, n in enumerate(navn):
                hvor = o.opphav.get(("lag", lag, i), "kommandolinjen")
                if n not in self.register:
                    raise Konfigurasjonsfeil(
                        f"{hvor}: kilden «{n}» i lag.{lag} finnes ikke. Du kan bruke {', '.join(self.register)}."
                    )
                k = self.register[n]
                slag = PROTOKOLLER[k.protokoll]
                if lag not in slag.LAG:
                    raise Konfigurasjonsfeil(
                        f"{hvor}: {n} har protokollen {k.protokoll}, som ikke kan gi laget {lag}. "
                        f"Den kan gi {', '.join(sorted(slag.LAG))}."
                    )
                if k.lisens not in tillatt:
                    raise Konfigurasjonsfeil(
                        f"{hvor}: {n} har lisensen {k.lisens}, som ikke er tillatt. Vilkårene gjelder også når du deler "
                        f"verdenen. Er det i orden, legg {k.lisens} til i lisenser.tillatt i verden.yaml, eller bruk --tillat-lisens."
                    )
                if n not in self.objekter:
                    self.objekter[n] = slag(k, felles if slag.FELLES else verden)
            self.lag[lag] = list(navn)
        for lag, krav in LAG.items():
            if krav.pakrevd and not self.lag.get(lag):
                raise Konfigurasjonsfeil(f"Laget {lag} må ha minst én kilde. Se lag i kilder.yaml.")

    def her(self, sted: Boks) -> "Kildevalg":
        """Det samme valget for et bestemt sted. Det som blir brukt, noteres felles."""
        return Kildevalg(self.oppsett, self.rot, sted, self.brukt)

    def kilder(self, lag: str) -> list:
        """Kildene som dekker stedet, i rekkefølge."""
        ut = [self.objekter[n] for n in self.lag.get(lag, []) if self._dekker(n)]
        if not ut and LAG[lag].pakrevd:
            raise RuntimeError(f"Ingen av kildene for {lag} dekker stedet: {', '.join(self.lag[lag])}.")
        return ut

    def _dekker(self, navn: str) -> bool:
        b = self.register[navn].gjelder
        if not b or not self.sted:
            return True
        w, s, e, n = self.sted
        return w < b["ost"] and e > b["vest"] and s < b["nord"] and n > b["sor"]

    def flett(self, lag: str, bruk, form: tuple[int, ...], kilder: list | None = None) -> np.ndarray | None:
        """Rasteret bruk(kilde) gir for den første kilden, med hull fylt av de neste.

        None når ingen av dem har data her. En feil hos alle er noe annet, og stopper."""
        ut, feil = None, None
        for k in self.kilder(lag) if kilder is None else kilder:
            try:
                a = kontroller(lag, bruk(k), form)
            except Exception as ex:
                log(f"  {k.kilde.navn} ga ikke {lag}: {str(ex)[:120]}")
                feil = ex
                continue
            if not np.isfinite(a).any():
                continue
            self.noter(k, lag)
            ut = a if ut is None else np.where(np.isfinite(ut), ut, a)
            if np.isfinite(ut).all():
                break
        if ut is None and feil:
            raise RuntimeError(f"Ingen kilde ga {lag}: {str(feil)[:200]}")
        return ut

    def forste(self, lag: str, bruk):
        """bruk(kilde) for den første kilden som svarer. None når ingen gjør det."""
        for k in self.kilder(lag):
            try:
                svar = bruk(k)
            except Exception as ex:
                log(f"  {k.kilde.navn} svarte ikke for {lag}: {str(ex)[:120]}")
                continue
            if svar is not None:
                self.noter(k, lag)
                return svar
        return None

    def krev(self, lag: str, bruk):
        """Som forste, men stopper når ingen svarer."""
        svar = self.forste(lag, bruk)
        if svar is None:
            raise RuntimeError(f"Ingen kilde svarte for {lag}. Prøv igjen senere.")
        return svar

    def noter(self, k, lag: str) -> None:
        """Husker at en kilde ga data til et lag, så den blir kreditert."""
        self.brukt.setdefault(k.kilde.navn, set()).add(lag)
