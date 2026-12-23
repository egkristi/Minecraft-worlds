# SPDX-License-Identifier: Apache-2.0
"""Grensene for kommuner og fylker, og hvilken kommune et punkt ligger i."""

import hashlib
import json

from ..cache import Cache, IkkeFunnet


class Kommuneinfo:
    """Grensene i lengde- og breddegrad."""

    LAG = frozenset(("grenser",))
    FELLES = True

    def __init__(self, kilde, cache: Cache):
        self.kilde, self.cache = kilde, cache

    def omrade(self, slag: str, nr: str):
        """Flaten til en kommune eller et fylke. slag er kommuner eller fylker."""
        from shapely.geometry import shape

        u = f"{self.kilde.tjener}/{slag}/{nr}/omrade?utkoordsys=4258"
        f = self.cache.fil(
            f"grense_{slag}_{nr}.json", lambda: json.dumps(json.loads(self.cache.http(u, None, 120))["omrade"]).encode()
        )
        return shape(json.loads(f.read_text())).buffer(0)

    def kommuner_i(self, flate) -> list[str]:
        """Kommunene som berører en flate i lengde- og breddegrad.

        Spør om ett punkt av gangen, og tar bort hele kommunen fra det som gjenstår. Punkter uten kommune er hav langt fra land
        eller et annet land."""

        def finn() -> bytes:
            rest, ut = flate, []
            for _ in range(60):
                if rest.area < 1e-5:  # grader i andre, rundt 0,1 km²
                    break
                p = rest.representative_point()
                u = f"{self.kilde.tjener}/punkt?nord={p.y:.5f}&ost={p.x:.5f}&koordsys=4258"
                try:
                    nr = json.loads(self.cache.http(u, None, 120))["kommunenummer"]
                except IkkeFunnet:
                    rest = rest.difference(p.buffer(0.05))
                    continue
                if nr in ut:  # punktet ligger på grensen, der de to tjenestene ikke er helt enige
                    rest = rest.difference(p.buffer(0.005))
                    continue
                ut.append(nr)
                rest = rest.difference(self.omrade("kommuner", nr))
            else:
                raise RuntimeError("Fant ikke alle kommunene i utsnittet. Skriv dem i kommuner i verden.yaml.")
            return json.dumps(sorted(ut)).encode()

        navn = hashlib.sha256(flate.wkt.encode()).hexdigest()[:12]
        return json.loads(self.cache.fil(f"kommuner_{navn}.json", finn).read_bytes())
