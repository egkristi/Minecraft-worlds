# SPDX-License-Identifier: Apache-2.0
"""Hva motoren venter av hvert kartlag. Kildene må levere dette, uansett hvor dataene kommer fra."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Kontrakt:
    """Et kartlag. minst og hoyst er grensene for gyldige verdier i et raster."""

    form: str  # raster, bilde, flater, linjer, punkter eller grenser
    kreditert: str  # det laget kalles i KILDER.txt
    enhet: str = ""
    hoydegrunnlag: str = ""
    ingen_data: str = ""
    minst: float = 0
    hoyst: float = 0
    pakrevd: bool = False


LAG = {
    "terreng": Kontrakt("raster", "terreng, kyst", "meter", "NN2000", "NaN", -60, 2600, pakrevd=True),
    "overflate": Kontrakt("raster", "trær, hus", "meter", "NN2000", "NaN", -60, 2600),
    "sjobunn": Kontrakt("raster", "dybder", "meter under havflaten", "kildens eget nullnivå", "NaN", 0, 6000),
    "bilde": Kontrakt("bilde", "bilde", "rød, grønn og blå fra 0 til 255", "", "NaN", 0, 255),
    "arealdekke": Kontrakt("flater", "vann, myr, skog, jorder", ingen_data="tom liste"),
    "veier": Kontrakt("linjer", "veier", ingen_data="tom liste"),
    "stier": Kontrakt("linjer", "stier", ingen_data="tom liste"),
    "kaier": Kontrakt("linjer", "kaier", ingen_data="tom liste"),
    "batruter": Kontrakt("linjer", "båtruter", ingen_data="tom liste"),
    "bygninger": Kontrakt("punkter", "bygningstyper", ingen_data="tom liste"),
    "grunnflater": Kontrakt("flater", "grunnflater til store bygninger", ingen_data="tom liste"),
    "stedsnavn": Kontrakt("punkter", "stedsnavn", ingen_data="tom liste"),
    "oppdrett": Kontrakt("punkter", "oppdrettsanlegg", ingen_data="tom liste"),
    "grenser": Kontrakt("grenser", "grenser", "grader (ETRS89)", ingen_data="IkkeFunnet"),
}
FLATER = (
    "innsjo",
    "elv",
    "water",
    "wetland",
    "wood",
    "bre",
    "dyrket",
    "bare_rock",
    "scree",
    "rullebane",
    "grunnflate",
    "idrettsplass",
)
HUS = ("ukjent", "bolig", "hytte", "gamme", "naust", "fjos", "storbygg", "kirke", "kapell")


def kontroller(navn: str, a: np.ndarray, form: tuple[int, ...]) -> np.ndarray:
    """Stopper et raster som ikke er det motoren venter. Gir det samme rasteret tilbake."""
    k = LAG[navn]
    if a.shape != form:
        raise ValueError(f"Laget {navn} har formen {a.shape}, men rutenettet er {form}.")
    if a.size and np.isfinite(a).any():
        lav, hoy = float(np.nanmin(a)), float(np.nanmax(a))
        if lav < k.minst or hoy > k.hoyst:
            raise ValueError(
                f"Laget {navn} har verdier fra {lav:g} til {hoy:g}, men skal være {k.enhet} fra {k.minst:g} til {k.hoyst:g}."
            )
    return a
