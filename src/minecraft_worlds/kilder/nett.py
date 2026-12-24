# SPDX-License-Identifier: Apache-2.0
"""Spørringer til kartkildene, med hensyn til dem som deler data gratis."""

import threading
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import format_datetime, parsedate_to_datetime

LENGSTE_VENTING_S = 120  # ber tjenesten om mer enn dette, er det bedre å prøve en annen gang


class IkkeFunnet(RuntimeError):
    """Kilden svarer at det ikke finnes. Det er et svar, og ikke en feil hos kilden."""


@dataclass(frozen=True)
class Svar:
    """Svaret på en spørring. Hodene har små bokstaver."""

    kode: int
    data: bytes
    hoder: Mapping[str, str] = field(default_factory=dict)

    @property
    def etag(self) -> str:
        return self.hoder.get("etag", "")

    @property
    def endret(self) -> str:
        """Last-Modified som ISO 8601 i UTC, så to datoer kan sammenlignes. Tom når den mangler."""
        t = _tid(self.hoder.get("last-modified", ""))
        return t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else ""

    @property
    def storrelse(self) -> int:
        """Størrelsen på hele filen, også når bare en bit av den er hentet."""
        hele = self.hoder.get("content-range", "").rpartition("/")[2]
        return int(hele) if hele.isdigit() else len(self.data)


class Nett:
    """Henter fra nettet: få spørringer om gangen, stadig lengre pauser, og så lang ventetid som tjenesten ber om."""

    def __init__(self, brukeragent: str, samtidige_per_tjener: int, forsok: int, tidsgrense_s: float):
        self.brukeragent, self.forsok, self.tidsgrense_s = brukeragent, forsok, tidsgrense_s
        self.koer: dict = defaultdict(lambda: threading.BoundedSemaphore(samtidige_per_tjener))
        self.laas = threading.Lock()
        self.sporringer = self.byte = 0  # det som er brukt til nå

    def svar(
        self,
        url: str,
        data: bytes | None = None,
        timeout: float | None = None,
        tries: int | None = None,
        headers: dict | None = None,
    ) -> Svar:
        """Spør en adresse. 304 er et vanlig svar. Prøver ikke igjen når svaret er et klart nei."""
        with self.laas:
            ko = self.koer[urllib.parse.urlsplit(url).netloc]
        err: Exception | None = None
        antall = tries or self.forsok
        for i in range(antall):
            try:
                req = urllib.request.Request(
                    url, data=data, headers={"User-Agent": self.brukeragent, **(headers or {})}
                )
                with ko, urllib.request.urlopen(req, timeout=timeout or self.tidsgrense_s) as r:
                    d = r.read()
                    self._tell(len(d))
                    hoder = {k.lower(): v for k, v in (getattr(r, "headers", None) or {}).items()}
                    return Svar(getattr(r, "status", 200), d, hoder)
            except Exception as e:
                err = e
                kode = getattr(e, "code", 0)
                self._tell(0)
                if kode == 304:
                    return Svar(304, b"", {k.lower(): v for k, v in (getattr(e, "headers", None) or {}).items()})
                if kode in (400, 401, 403, 404):
                    break
                bedt_om = ventetid(getattr(e, "headers", None))
                if bedt_om > LENGSTE_VENTING_S:
                    raise RuntimeError(
                        f"{url[:140]} ber oss vente i {bedt_om / 60:.0f} minutter. Prøv igjen da."
                    ) from e
                if i + 1 < antall:
                    time.sleep(max(2 + 4 * i, bedt_om))
        feil = IkkeFunnet if getattr(err, "code", 0) == 404 else RuntimeError
        raise feil(f"Fikk ikke hentet {url[:140]}: {err}")

    def __call__(self, *a, **k) -> bytes:
        """Bare innholdet i svaret."""
        return self.svar(*a, **k).data

    def _tell(self, antall_byte: int) -> None:
        with self.laas:
            self.sporringer += 1
            self.byte += antall_byte


def ventetid(hoder) -> float:
    """Sekundene tjenesten ber oss vente med Retry-After, som er et tall eller et tidspunkt. Null når den ikke gjør det."""
    v = (hoder.get("Retry-After") or "").strip() if hoder else ""
    if v.isdigit():
        return float(v)
    t = _tid(v)
    return max(0.0, (t - datetime.now(UTC)).total_seconds()) if t else 0.0


def _tid(v: str) -> datetime | None:
    """Tidspunktet i et HTTP-hode."""
    try:
        t = parsedate_to_datetime(v)
    except (TypeError, ValueError):
        return None
    return t.astimezone(UTC) if t.tzinfo else t.replace(tzinfo=UTC)


def httpdato(iso: str) -> str:
    """ISO 8601 slik det skrives i et HTTP-hode."""
    return format_datetime(datetime.fromisoformat(iso).astimezone(UTC), usegmt=True)


def sporr(http: Callable[..., bytes], url: str, *a, **k) -> Svar:
    """Spør gjennom http, som er et Nett eller en funksjon som bare gir innholdet."""
    return http.svar(url, *a, **k) if isinstance(http, Nett) else Svar(200, http(url, *a, **k))
