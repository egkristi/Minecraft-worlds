# SPDX-License-Identifier: Apache-2.0
"""Den lokale cachen, felles for alle verdenene. Spør kildene bare når en del mangler, er for gammel eller er ødelagt."""

import json
import threading
from collections import defaultdict
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from ..logg import log
from .lager import DELER, FILER, Del, Lager, naa, tidspunkt
from .nett import IkkeFunnet, httpdato, sporr

if TYPE_CHECKING:
    from .oyeblikksbilde import Bilde

AVLEDET, FEEDER, BILDER = "avledet", "feeder", "oyeblikksbilder"
EGNE = {FILER, DELER, AVLEDET, FEEDER, BILDER}  # alt annet er mapper fra den gamle ordningen, én per verden
UTEN_SVAR_DAGER = 30  # så lenge gjelder et svar om at noe ikke finnes, når kilden ikke har egen frist


class IkkeHentet(BaseException):
    """Bygget trenger noe som ikke er hentet. Arver ikke Exception, så ingen prøver neste kilde i stedet."""


class IPlanen(BaseException):
    """Delen er ikke hentet ennå, og er ført opp i planen. Arver ikke Exception, av samme grunn."""


@dataclass
class Hentet:
    """Det en kilde svarte: filene i delen, og det den sa om dem."""

    filer: dict[str, bytes]
    etag: str = ""
    endret: str = ""
    merke: dict = field(default_factory=dict)


class Henting(Protocol):
    """Hvordan én del hentes og kontrolleres."""

    def anslag(self) -> int:
        """Omtrent hvor mange byte som må lastes ned."""

    def hent(self) -> Hentet: ...

    def kontroller(self, d: Del) -> Hentet | None:
        """Den nye utgaven, eller None når delen er uendret. Kan legge det kilden sa, i d."""


class Adresse:
    """Én fil på én adresse. Kontrolleres med ETag eller dato når tjenesten har det, og ellers ved å hente den igjen."""

    def __init__(self, http, navn: str, url: str, kontroll: Callable[[bytes], object] | None = None, byte: int = 0):
        self.http, self.navn, self.url, self.kontroll, self.byte = http, navn, url, kontroll, byte

    def anslag(self) -> int:
        return self.byte

    def _ut(self, svar) -> Hentet:
        if self.kontroll:
            self.kontroll(svar.data)
        return Hentet({self.navn: svar.data}, svar.etag, svar.endret)

    def hent(self) -> Hentet:
        return self._ut(sporr(self.http, self.url))

    def kontroller(self, d: Del) -> Hentet | None:
        hoder = {"If-None-Match": d.etag} if d.etag else {"If-Modified-Since": httpdato(d.endret)} if d.endret else {}
        svar = sporr(self.http, self.url, **({"headers": hoder} if hoder else {}))
        return None if svar.kode == 304 else self._ut(svar)


class Kall:
    """Noe som må settes sammen av flere spørringer, eller en tjeneste uten egne adresser. Hentes på nytt ved kontroll."""

    def __init__(self, navn: str, finn: Callable[[], bytes], byte: int = 0):
        self.navn, self.finn, self.byte = navn, finn, byte

    def anslag(self) -> int:
        return self.byte

    def hent(self) -> Hentet:
        return Hentet({self.navn: self.finn()})

    def kontroller(self, d: Del) -> Hentet | None:
        return self.hent()


class Cache:
    """Henter det som mangler, og kontrollerer det som er eldre enn fristen til kilden. http er vanligvis et Nett.

    oppdater er kildene som skal kontrolleres uansett alder. Med bare_mangler kontrolleres ingenting."""

    def __init__(
        self,
        mappe: Path | str,
        http: Callable[..., bytes],
        oppdater: Collection[str] = (),
        bare_mangler: bool = False,
        grundig: bool = False,
        klokke: Callable[[], datetime] = naa,
    ):
        self.mappe, self.http, self.klokke = Path(mappe), http, klokke
        self.oppdater, self.bare_mangler, self.grundig = set(oppdater), bare_mangler, grundig
        self.lager = Lager(self.mappe)
        self.brukt: dict[tuple[str, str], Del] = {}  # alle delene som er lest
        self.feilet: dict[tuple[str, str], str] = {}  # det som ikke kunne hentes, og hvorfor
        self.hva: dict[str, list[str]] = defaultdict(list)  # hentet, endret, uendret, beholdt eller tatt inn -> delene
        self.laas = threading.Lock()
        self.laaser: dict[tuple[str, str], threading.Lock] = defaultdict(threading.Lock)
        self.feeder: dict[str, dict] = {}
        self.bilde: Bilde | None = None  # øyeblikksbildet, når kartdataene er bestemt på forhånd
        self._gamle: dict[str, Path] | None = None

    def for_kilde(self, kilde) -> "Kildecache":
        return Kildecache(self, kilde)

    @property
    def avledet(self) -> Path:
        """Mappen for det som er regnet ut av filene. Den kan slettes når som helst, og lages på nytt."""
        m = self.mappe / AVLEDET
        m.mkdir(parents=True, exist_ok=True)
        return m

    def finn(self, kilde, navn: str, henting: Henting) -> Del:
        """Delen, hentet eller kontrollert nå hvis det trengs. Hver del håndteres én gang per kjøring."""
        nokkel = kilde.navn, navn
        with self.laas:
            laas = self.laaser[nokkel]
        with laas:
            if nokkel in self.feilet:
                raise RuntimeError(self.feilet[nokkel])
            d = self.brukt.get(nokkel)
            if d is None:
                d = self.brukt[nokkel] = self._skaff(kilde, navn, henting)
        if not d.finnes:
            raise IkkeFunnet(f"{kilde.navn} har ikke {navn}.")
        return d

    def _skaff(self, kilde, navn: str, henting: Henting) -> Del:
        d = self.lager.les(kilde.navn, navn)
        if d is None and (d := self._gammel(kilde, navn)):
            self._merk("tatt inn", d)
        if d:
            filer = dict(d.filer)
            if not self.lager.hel(d, self.grundig):
                log(f"  {kilde.navn}: {navn} mangler eller er ødelagt på disken")
                d = None
            elif d.filer != filer:
                self.lager.skriv(d)
        if d is None:
            return self._hent(kilde, navn, henting)
        if self._skal_kontrolleres(kilde, d):
            return self._kontroller(kilde, d, henting)
        return d

    def _skal_kontrolleres(self, kilde, d: Del) -> bool:
        if self.bare_mangler:
            return False
        if kilde.navn in self.oppdater:
            return True
        dager = kilde.kontroller_etter_dager or (None if d.finnes else UTEN_SVAR_DAGER)
        if dager is None:
            return False
        return self.klokke() - datetime.fromisoformat(d.kontrollert) >= timedelta(days=dager)

    def _hent(self, kilde, navn: str, henting: Henting) -> Del:
        try:
            ny = henting.hent()
        except IkkeFunnet:
            d = self._ny(kilde, navn, Hentet({}))
            d.finnes = False
            self.lager.skriv(d)
            return d
        except Exception as ex:
            self.feilet[kilde.navn, navn] = str(ex)
            raise
        d = self._ny(kilde, navn, ny)
        self._merk("hentet", d)
        return d

    def _kontroller(self, kilde, d: Del, henting: Henting) -> Del:
        try:
            ny = henting.kontroller(d)
        except IkkeFunnet:  # fantes den før, er det tryggere å beholde den enn å tømme en verden for data
            ny = None
            if d.finnes:
                log(f"  {kilde.navn} har ikke lenger {d.navn}. Bruker den fra {d.hentet[:10]}")
        except Exception as ex:
            log(f"  {kilde.navn} svarte ikke ved kontroll av {d.navn}, bruker den fra {d.hentet[:10]}: {str(ex)[:120]}")
            self._merk("beholdt", d)
            return d
        if ny is not None:
            e = self._ny(kilde, d.navn, ny)
            if {n: f.sha256 for n, f in e.filer.items()} != {n: f.sha256 for n, f in d.filer.items()}:
                self._merk("endret", e)
                return e
            e.hentet = d.hentet  # de samme bytene en gang til
            d = e
        d.kontrollert = tidspunkt(self.klokke())
        self.lager.skriv(d)
        self._merk("uendret", d)
        return d

    def _ny(self, kilde, navn: str, h: Hentet) -> Del:
        nu = tidspunkt(self.klokke())
        filer = {n: self.lager.legg_inn(n, b) for n, b in h.filer.items()}
        d = Del(kilde.navn, navn, filer, nu, nu, kilde.lisens, h.etag, h.endret, h.merke)
        self.lager.skriv(d)
        return d

    def _merk(self, hva: str, d: Del) -> None:
        with self.laas:
            self.hva[hva].append(f"{d.kilde}/{d.navn}")

    # ---------------------------------------------------------------- den gamle ordningen, med én mappe per verden
    def _gammel(self, kilde, navn: str) -> Del | None:
        """Delen fra en eldre cache, der filene lå etter navn i en mappe per verden. Tas inn uten ny nedlasting."""
        p = self._gamle_navn().get(navn)
        if p is None:
            return None
        merke = {}
        if p.is_dir():
            if not (p / "ferdig").exists():  # nedlastingen ble avbrutt
                return None
            filer = {q.name: q for q in sorted(p.iterdir()) if q.suffix.lower() in (".gml", ".xsd")}
            merke = json.loads((p / "ferdig").read_text(encoding="utf8"))
            hentet = f"{merke.pop('hentet')}T00:00:00Z"
            merke = {"epsg": merke["epsg"]}
        elif p.stat().st_size:
            filer, hentet = {navn: p}, tidspunkt(datetime.fromtimestamp(p.stat().st_mtime).astimezone())
        else:
            return None
        inn = {n: self.lager.ta_inn(n, q) for n, q in filer.items()}
        d = Del(kilde.navn, navn, inn, hentet, hentet, kilde.lisens, merke=merke)
        self.lager.skriv(d)
        return d

    def _gamle_navn(self) -> dict[str, Path]:
        with self.laas:
            if self._gamle is None:
                self._gamle = {
                    p.name: p
                    for m in sorted(self.mappe.glob("*"))
                    if m.is_dir() and m.name not in EGNE
                    for p in sorted(m.iterdir())
                }
            return self._gamle


class Kildecache:
    """Cachen sett fra én kilde."""

    def __init__(self, cache: Cache, kilde):
        self.cache, self.kilde = cache, kilde

    @property
    def http(self) -> Callable[..., bytes]:
        return self.cache.http

    @property
    def avledet(self) -> Path:
        return self.cache.avledet

    def stier(self, d: Del) -> dict[str, Path]:
        """Filene i en del som alt er hentet."""
        return self.cache.lager.stier(d)

    def filer(self, navn: str, henting: Henting) -> dict[str, Path]:
        """Filene i en del, etter navnet kilden ga dem."""
        return self.stier(self.cache.finn(self.kilde, navn, henting))

    def fil(self, navn: str, henting: Henting) -> Path:
        """Filen, når delen bare har én."""
        (sti,) = self.filer(navn, henting).values()
        return sti

    def adresse(self, navn: str, url: str, kontroll=None, byte: int = 0) -> Path:
        """Filen på en adresse."""
        return self.fil(navn, Adresse(self.http, navn, url, kontroll, byte))
