# SPDX-License-Identifier: Apache-2.0
"""Konfigurasjonen: lesing, kontroll, arv, og hvor hver verdi kom fra. Beskrevet i docs/konfigurasjon.md."""

from .oppsett import Kilde, Oppsett, finn_fil, les_oppsett
from .yamlfil import Konfigurasjonsfeil

__all__ = ["Kilde", "Konfigurasjonsfeil", "Oppsett", "finn_fil", "les_oppsett"]
