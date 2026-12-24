# SPDX-License-Identifier: Apache-2.0
"""Bytter inn en ferdig verden uten å slette den som lå der."""

import time
from pathlib import Path

from .logg import log


def bytt_inn(ny: Path, ferdig: Path) -> Path | None:
    """Gir mappen ny navnet ferdig. En eldre verden får navnet <navn>_gammel_<tid>, og blir liggende.

    Gir mappen den eldre ble flyttet til. Noen kan ha spilt i den, så bare brukeren sletter den."""
    kopi = None
    if ferdig.exists():
        merke = ferdig.with_name(f"{ferdig.name}_gammel_{time.strftime('%Y%m%d-%H%M%S')}")
        kopi, nr = merke, 2
        while kopi.exists():  # to bygg i samme sekund
            kopi, nr = merke.with_name(f"{merke.name}-{nr}"), nr + 1
        ferdig.rename(kopi)
        log(f"Forrige bygg er flyttet til {kopi}. Slett det selv når du ikke trenger det")
    ny.rename(ferdig)
    return kopi
