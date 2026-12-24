# SPDX-License-Identifier: Apache-2.0
"""Setter en ferdig verden på plass, og tar vare på den som lå der, eller overskriver den."""

import shutil
import time
from pathlib import Path

from .logg import log


def bytt_inn(ny: Path, ferdig: Path, forrige: str = "behold") -> Path | None:
    """Gir mappen ny navnet ferdig. forrige er det som skjer med en verden som alt har navnet:

    behold      den får navnet <navn>_gammel_<tid>, og blir liggende. Noen kan ha spilt i den.
    overskriv   den slettes, men først når den nye er på plass. Kopier fra før blir liggende.

    Gir mappen den forrige ble flyttet til, eller None."""
    if forrige not in ("behold", "overskriv"):
        raise ValueError(f"forrige kan være behold eller overskriv, ikke {forrige}")
    if not ferdig.exists():
        ny.rename(ferdig)
        return None
    if forrige == "overskriv":
        bort = _ledig(ferdig.with_name(f"{ferdig.name}.slettes"))
        ferdig.rename(bort)
        ny.rename(ferdig)
        shutil.rmtree(bort)
        log(f"Forrige bygg i {ferdig} er overskrevet")
        return None
    kopi = _ledig(ferdig.with_name(f"{ferdig.name}_gammel_{time.strftime('%Y%m%d-%H%M%S')}"))
    ferdig.rename(kopi)
    ny.rename(ferdig)
    log(f"Forrige bygg er flyttet til {kopi}. Slett det selv, eller bruk --forrige overskriv neste gang")
    return kopi


def _ledig(mappe: Path) -> Path:
    """Mappen, eller den første med et tall bak som ikke finnes. To bygg kan bli ferdige i samme sekund."""
    ut, nr = mappe, 2
    while ut.exists():
        ut, nr = mappe.with_name(f"{mappe.name}-{nr}"), nr + 1
    return ut
