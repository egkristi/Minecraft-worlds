# SPDX-License-Identifier: Apache-2.0
"""Fra objekttypene i et datasett til det motoren kjenner, etter reglene i en YAML-fil."""

from dataclasses import dataclass, field
from pathlib import Path

from ..konfigurasjon.yamlfil import les


@dataclass(frozen=True)
class Regel:
    """Hva én objekttype blir til. Uten lag utelates den."""

    type: str
    nar: dict = field(default_factory=dict)  # egenskap -> verdien, eller en liste med verdier
    lag: str = ""
    flate: str = ""
    linje: dict = field(default_factory=dict)
    rute: bool = False
    hus: str = ""  # egenskapen med bygningstypen
    utelates: str = ""

    def passer(self, egenskaper: dict) -> bool:
        return all(egenskaper.get(k) in (v if isinstance(v, list) else [v]) for k, v in self.nar.items())


@dataclass(frozen=True)
class Filregler:
    fil: str  # en del av filnavnet. Tom når datasettet bare har én fil
    regler: tuple[Regel, ...]
    bro_nar: dict

    def finn(self, objekttype: str, egenskaper: dict) -> Regel | None:
        return next((r for r in self.regler if r.type == objekttype and r.passer(egenskaper)), None)

    def er_bro(self, egenskaper: dict) -> bool:
        return bool(self.bro_nar) and all(egenskaper.get(k) == v for k, v in self.bro_nar.items())


@dataclass(frozen=True)
class Oversettelse:
    filer: tuple[Filregler, ...]
    hustyper: tuple[dict, ...]

    @classmethod
    def les(cls, fil: str | Path) -> "Oversettelse":
        d = les(Path(fil)).data
        filer = tuple(
            Filregler(q.get("fil", ""), tuple(Regel(**r) for r in q["regler"]), q.get("bro_nar", {}))
            for q in d["filer"]
        )
        return cls(filer, tuple(d.get("hus", [])))

    @property
    def lag(self) -> set[str]:
        """Lagene datasettet kan gi."""
        return {r.lag for f in self.filer for r in f.regler if r.lag}

    def hus(self, kode: int) -> tuple[str, float, float]:
        """Hva slags hus en bygningstype er, og grunnflaten det får når taket ikke er målt."""
        for h in self.hustyper:
            if h["fra"] <= kode <= h["til"]:
                return h["blir"], *h["mal_m"]
        return "ukjent", 9, 13
