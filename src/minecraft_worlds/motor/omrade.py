# SPDX-License-Identifier: Apache-2.0
"""Det motoren må vite om et sted, og valgene for ett bygg."""

from dataclasses import dataclass

Punkt = tuple[float, float]  # (lengde, bredde)


@dataclass(frozen=True)
class Sone:
    """En bergart langs en linje, eller rundt ett punkt."""

    linje: tuple[Punkt, ...]
    radius_m: float
    bergart: str


@dataclass(frozen=True)
class Funn:
    """Et mineralfunn. Det havner ved nærmeste strand."""

    navn: str
    punkt: Punkt
    blokk: str


@dataclass(frozen=True)
class Regler:
    """Det som skiller landsdelene. None betyr at grensen leses av landskapet."""

    hoyeste_tre_m: float = 50.0  # høyere topper i laserdataene er master, kraner og målefeil
    tregrense_moh: float | None = None
    treslag: str = "bjork"
    fjell_fra_moh: float | None = None
    sno_fra_moh: float | None = None  # uten den er det der fjellet begynner
    bekker: str = "kart"  # eller beregnet, av hvor terrenget samler vann
    bygarder: bool = True  # bygninger i tett by får form og høyde fra laserdataene


@dataclass(frozen=True)
class Omrade:
    """Et sted som kan bygges."""

    navn: str
    sentrum: Punkt  # kartprojeksjonen sentreres her
    hav: int  # øverste vannblokk i havet
    berg: str
    soner: tuple[Sone, ...] = ()  # tegnes i rekkefølge, så de siste ligger øverst
    funn: tuple[Funn, ...] = ()
    regler: Regler = Regler()

    @property
    def proj(self) -> str:
        """Kartprojeksjonen. Nord er rett opp, og 1 m er 1 m."""
        lon, lat = self.sentrum
        return f"+proj=tmerc +lat_0={lat} +lon_0={lon} +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs"


@dataclass(frozen=True)
class Valg:
    """Valgene for ett bygg."""

    kantdyp: float  # dybden ved kanten av kartet, i meter
    naboland: bool = False  # ta med land som ikke henger sammen med øya
    utenfor: str = "hav"  # eller land eller tomt
    utsnitt: bool = False  # bare en del av stedet. Da får ikke høyeste punkt eget skilt
    hoydefaktor: float = 1.0
