# SPDX-License-Identifier: Apache-2.0
"""Den lokale cachen, og nettet når noe mangler i den."""

import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

UA = "minecraft-worlds/1.0 (github.com/egkristi/Minecraft-worlds)"


def http(
    url: str, data: bytes | None = None, timeout: float = 300, tries: int = 4, headers: dict | None = None
) -> bytes:
    """Henter en adresse. Venter lenger for hvert forsøk, og prøver ikke igjen når svaret er et klart nei."""
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            err = e
            if getattr(e, "code", 0) in (400, 401, 403, 404):
                break
            time.sleep(2 + 4 * i)
    raise RuntimeError(f"Fikk ikke hentet {url[:140]}: {err}")


class Cache:
    """En mappe med filer som er hentet før. http er det som brukes når en fil mangler, og byttes ut i testene."""

    def __init__(self, mappe: Path | str, http: Callable[..., bytes] = http):
        self.mappe, self.http = Path(mappe), http
        self.brukt: set[Path] = set()  # alle filene som er lest

    def under(self, navn: str) -> "Cache":
        """Cachen i en undermappe. Den husker filene sammen med denne."""
        c = Cache(self.mappe / navn, self.http)
        c.brukt = self.brukt
        return c

    def fil(self, navn: str, hent: Callable[[], bytes], kontroll: Callable[[bytes], object] | None = None) -> Path:
        """Filen, hentet nå hvis den mangler. kontroll stopper et ødelagt svar før det lagres."""
        path = self.mappe / navn
        if not (path.exists() and path.stat().st_size):
            d = hent()
            if kontroll:
                kontroll(d)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(path.suffix + ".del")
            tmp.write_bytes(d)
            tmp.replace(path)
        self.brukt.add(path)
        return path


def is_tiff(d):
    if d[:2] not in (b"II", b"MM"):
        raise RuntimeError("Tjenesten svarte ikke med GeoTIFF: " + d[:300].decode("utf8", "replace"))
