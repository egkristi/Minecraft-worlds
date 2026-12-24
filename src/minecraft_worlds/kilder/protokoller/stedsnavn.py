# SPDX-License-Identifier: Apache-2.0
"""Oppslag i stedsnavnregisteret til Kartverket."""

import json

from ..cache import Kildecache

RADIUS, PER_SIDE = 5000, 500
SVAR_BYTE = 23_000  # median av 661 svar i Vest-Finnmark


class Stedsnavn:
    """Navnene rundt et punkt."""

    LAG = frozenset(("stedsnavn",))
    AVSTAND = 6500  # meter mellom punktene det spørres om, så sirklene dekker alt

    def __init__(self, kilde, cache: Kildecache):
        self.kilde, self.cache = kilde, cache

    def rundt(self, lat: float, lon: float) -> list[dict]:
        """Alle stedene innenfor fem kilometer, slik registeret beskriver dem."""
        ut: list[dict] = []
        side = 1
        while True:
            u = (
                f"{self.kilde.tjener}?nord={lat:.4f}&ost={lon:.4f}&koordsys=4258&utkoordsys=4258"
                f"&radius={RADIUS}&treffPerSide={PER_SIDE}" + (f"&side={side}" if side > 1 else "")
            )
            navn = f"navn_{lat:.4f}_{lon:.4f}{f'_{side}' if side > 1 else ''}.json"
            d = json.loads(self.cache.adresse(navn, u, json.loads, SVAR_BYTE).read_bytes())
            ut += d["navn"]
            if not d["navn"] or len(ut) >= d["metadata"]["totaltAntallTreff"]:
                return ut
            side += 1
