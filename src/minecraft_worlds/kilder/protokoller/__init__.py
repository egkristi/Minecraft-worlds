# SPDX-License-Identifier: Apache-2.0
"""Måtene kildene snakker på. En ny kilde på en kjent protokoll trenger bare en oppføring i kilder.yaml."""

from typing import Any

from .arcgis import Arcgis
from .geonorge import GeonorgeNedlasting
from .kommuneinfo import Kommuneinfo
from .lokal_fil import LokalFil
from .overpass import Overpass
from .stedsnavn import Stedsnavn
from .wcs import Wcs10, Wcs20
from .wmts import Wmts

PROTOKOLLER: dict[str, Any] = {
    "wcs_1_0": Wcs10,
    "wcs_2_0": Wcs20,
    "wmts": Wmts,
    "geonorge_nedlasting": GeonorgeNedlasting,
    "kommuneinfo": Kommuneinfo,
    "stedsnavn": Stedsnavn,
    "overpass": Overpass,
    "arcgis": Arcgis,
    "lokal_fil": LokalFil,
}
