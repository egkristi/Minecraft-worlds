# SPDX-License-Identifier: Apache-2.0
"""Livet, båtrutene, reisemålene og tekstene en verden viser til, kontrollert før byggingen starter."""

from dataclasses import dataclass
from pathlib import Path

from ..konfigurasjon import Konfigurasjonsfeil, Oppsett

Sirkel = tuple[float, float, float]  # breddegrad, lengdegrad og radius i meter


@dataclass(frozen=True)
class Rute:
    """En båtrute. stopp er (navn, breddegrad, lengdegrad)."""

    navn: str
    modell: str
    fart: float  # blokker per halve sekund
    antall: int
    stopp: tuple[tuple[str, float, float], ...]


@dataclass(frozen=True)
class Innhold:
    """Alt som settes inn i verdenen etter at terrenget er ferdig. Det som ikke er definert, er tomt."""

    omrader: dict[str, list[Sirkel]]
    liv: dict
    ruter: tuple[Rute, ...]
    reisemal: dict
    tekster: dict

    @classmethod
    def fra(cls, o: Oppsett) -> "Innhold":
        liv, r = o.innhold("liv"), o.innhold("batruter")
        omrader = {n: [(c["lat"], c["lon"], c["radius_m"]) for c in s] for n, s in liv.get("omrader", {}).items()}
        for slag, liste in liv.items():
            for i, q in enumerate(liste if isinstance(liste, list) else []):
                if "omrade" in q:
                    _finnes(o, "liv", f"{slag}[{i}].omrade", q["omrade"], omrader)
        stopp = {n: (s["navn"], s["lat"], s["lon"]) for n, s in r.get("stopp", {}).items()}
        ruter = []
        for i, q in enumerate(r.get("ruter", [])):
            for n in q["stopp"]:
                _finnes(o, "batruter", f"ruter[{i}].stopp", n, stopp)
            ruter.append(Rute(q["navn"], q["modell"], q["fart"], q["antall"], tuple(stopp[n] for n in q["stopp"])))
        return cls(omrader, liv, tuple(ruter), o.innhold("reisemal"), o.innhold("tekster"))

    def i_omrader(self, slag: str) -> list[tuple[dict, list[Sirkel]]]:
        """Det som er definert av ett slag, sammen med sirklene det skal være i."""
        return [(q, self.omrader[q["omrade"]]) for q in self.liv.get(slag, [])]


def _finnes(o: Oppsett, nokkel: str, sted: str, navn: str, kjente: dict) -> None:
    if navn not in kjente:
        fil = Path(o.data[nokkel])
        raise Konfigurasjonsfeil(
            f"{fil.parent.name}/{fil.name}: {sted} er «{navn}», som ikke er definert. "
            f"Du kan bruke {', '.join(kjente) or '(ingen)'}."
        )
