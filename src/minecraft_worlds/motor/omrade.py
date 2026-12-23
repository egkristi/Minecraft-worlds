# SPDX-License-Identifier: Apache-2.0
"""Det motoren må vite om et sted, og valgene for ett bygg."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Omrade:
    """Et sted som kan bygges. Koordinater er (lengde, bredde) der ikke annet står."""

    navn: str
    mappe: str
    kommuner: tuple[str, ...]
    boks: tuple[float, float, float, float]  # vest, sør, øst, nord
    punkt: tuple[float, float]  # et sted på øya. Kartprojeksjonen sentreres her
    areal: tuple[float, float]  # km². Utenfor dette er høydedataene ødelagt
    hav: int  # øverste vannblokk i havet
    spawn: tuple[str, float, float]  # navn, breddegrad, lengdegrad
    berg: str
    soner: tuple = ()  # se geologi.py
    funn: tuple = ()  # mineralfunn: (navn, breddegrad, lengdegrad, blokk)

    @property
    def proj(self) -> str:
        """Kartprojeksjonen. Nord er rett opp, og 1 m er 1 m."""
        lon, lat = self.punkt
        return f"+proj=tmerc +lat_0={lat} +lon_0={lon} +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs"


@dataclass(frozen=True)
class Valg:
    """Valgene for ett bygg."""

    kantdyp: float  # dybden ved kanten av kartet, i meter
    naboland: bool = False  # ta med land som ikke henger sammen med øya
    utsnitt: bool = False  # bare en del av stedet. Da får ikke høyeste punkt eget skilt
    hoydefaktor: float = 1.0
