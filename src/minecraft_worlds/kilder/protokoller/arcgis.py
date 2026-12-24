# SPDX-License-Identifier: Apache-2.0
"""Objekter fra en ArcGIS-tjeneste (FeatureServer eller MapServer), innenfor en boks."""

import hashlib
import json
import urllib.parse

from ..cache import Kildecache

PER_SIDE = 1000
SIDE_BYTE = 30_000  # median av sju svar for en landsdel


class Arcgis:
    """Ett kall per del av tjenesten. Bare feltene det spørres om, blir hentet og lagret."""

    LAG = frozenset(("oppdrett",))

    def __init__(self, kilde, cache: Kildecache):
        self.kilde, self.cache = kilde, cache

    def objekter(self, del_: str, boks, felter: tuple[str, ...]) -> list[tuple[dict, dict]]:
        """(egenskaper, geometri som GeoJSON i grader) for alt i en boks (vest, sør, øst, nord), i fast rekkefølge."""
        sporring = {
            "where": "1=1",
            "geometry": ",".join(f"{v:.5f}" for v in boks),
            "geometryType": "esriGeometryEnvelope",
            "inSR": 4326,
            "outSR": 4326,
            "outFields": ",".join(felter),
            "orderByFields": "objectid",
            "resultRecordCount": PER_SIDE,
            "f": "geojson",
        }
        ut: list[tuple[dict, dict]] = []
        while True:
            u = f"{self.kilde.tjener}/{self.kilde.deler[del_]}/query?" + urllib.parse.urlencode(
                {**sporring, "resultOffset": len(ut)}
            )
            merke = hashlib.sha256(u.encode()).hexdigest()[:12]
            fil = self.cache.adresse(f"{self.kilde.navn}_{del_}_{merke}.json", u, _kontroller, SIDE_BYTE)
            side = json.loads(fil.read_bytes())["features"]
            ut += [(q["properties"], q["geometry"]) for q in side if q["geometry"]]
            if len(side) < PER_SIDE:
                return ut


def _kontroller(d: bytes) -> None:
    j = json.loads(d)
    if "features" not in j:  # feil kommer som et vanlig svar med koden 200
        raise RuntimeError(f"Tjenesten svarte med en feil: {str(j.get('error', j))[:200]}")
