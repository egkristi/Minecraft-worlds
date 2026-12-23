# SPDX-License-Identifier: Apache-2.0
"""Den lokale cachen, og nettet når noe mangler i den."""

import threading
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path


class IkkeFunnet(RuntimeError):
    """Kilden svarer at det ikke finnes. Det er et svar, og ikke en feil hos kilden."""


class Nett:
    """Henter fra nettet, og tar hensyn til dem som deler data gratis: få spørringer om gangen, og stadig lengre pauser."""

    def __init__(self, brukeragent: str, samtidige_per_tjener: int, forsok: int, tidsgrense_s: float):
        self.brukeragent, self.forsok, self.tidsgrense_s = brukeragent, forsok, tidsgrense_s
        self.koer: dict = defaultdict(lambda: threading.BoundedSemaphore(samtidige_per_tjener))
        self.laas = threading.Lock()

    def __call__(
        self,
        url: str,
        data: bytes | None = None,
        timeout: float | None = None,
        tries: int | None = None,
        headers: dict | None = None,
    ) -> bytes:
        """Henter en adresse. Prøver ikke igjen når svaret er et klart nei."""
        with self.laas:
            ko = self.koer[urllib.parse.urlsplit(url).netloc]
        err = None
        for i in range(tries or self.forsok):
            try:
                req = urllib.request.Request(
                    url, data=data, headers={"User-Agent": self.brukeragent, **(headers or {})}
                )
                with ko, urllib.request.urlopen(req, timeout=timeout or self.tidsgrense_s) as r:
                    return r.read()
            except Exception as e:
                err = e
                if getattr(e, "code", 0) in (400, 401, 403, 404):
                    break
                time.sleep(2 + 4 * i)
        feil = IkkeFunnet if getattr(err, "code", 0) == 404 else RuntimeError
        raise feil(f"Fikk ikke hentet {url[:140]}: {err}")


class Cache:
    """En mappe med filer som er hentet før. http henter det som mangler, vanligvis et Nett."""

    def __init__(self, mappe: Path | str, http: Callable[..., bytes]):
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
