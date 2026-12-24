# SPDX-License-Identifier: Apache-2.0
"""Det som ligger i cachen: filene etter sjekksum, og et register over hvilken kilde og del de hører til.

    filer/ab/abcdef….tif      innholdet. Navnet er sjekksummen, så en fil endres aldri. Den byttes ut med en annen
    deler/n50/n50_5601.json   én del av én kilde: filene, når den ble hentet og kontrollert, og det kilden sa om den

En ny utgave av en del får nye filer. De gamle ligger der til ingen øyeblikksbilder bruker dem, se rydd.py.
"""

import hashlib
import json
import os
import shutil
import threading
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

FILER, DELER = "filer", "deler"


class Fil(NamedTuple):
    sha256: str
    byte: int
    endret_ns: int  # tidspunktet filsystemet oppgir. Er det likt, er filen ikke rørt siden sjekksummen ble regnet


@dataclass
class Del:
    """Én del av en kilde: en kommune, en høyderute, en bildeflis eller et svar fra en tjeneste."""

    kilde: str
    navn: str
    filer: dict[str, Fil]
    hentet: str  # tidspunkter er ISO 8601 i UTC
    kontrollert: str
    lisens: str = ""
    etag: str = ""
    endret: str = ""  # datoen hos kilden, når den oppgir en
    merke: dict = field(default_factory=dict)  # annet kilden sa, som protokollen vil huske
    finnes: bool = True  # False når kilden har svart at den ikke har denne delen


def naa() -> datetime:
    return datetime.now(UTC)


def tidspunkt(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def sjekksum(sti: Path) -> str:
    with sti.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Lager:
    """Leser og skriver filene og registeret. Alt får sitt endelige navn først når det er helt."""

    def __init__(self, mappe: Path):
        self.mappe = mappe

    def sti(self, sha256: str, navn: str) -> Path:
        """Der innholdet ligger. Endelsen til navnet følger med, så filen kan åpnes i andre programmer."""
        return self.mappe / FILER / sha256[:2] / f"{sha256}{Path(navn).suffix.lower()}"

    def stier(self, d: Del) -> dict[str, Path]:
        return {n: self.sti(f.sha256, n) for n, f in d.filer.items()}

    def legg_inn(self, navn: str, data: bytes) -> Fil:
        """Lagrer innholdet, hvis det ikke finnes fra før."""
        sha = hashlib.sha256(data).hexdigest()
        sti = self.sti(sha, navn)
        if not _er(sti, sha, len(data)):
            skriv_trygt(sti, data)
        return Fil(sha, len(data), sti.stat().st_mtime_ns)

    def ta_inn(self, navn: str, fil: Path) -> Fil:
        """Tar inn en fil som finnes fra før, uten å bruke mer plass når filsystemet kan det. Originalen blir liggende."""
        sha, byte = sjekksum(fil), fil.stat().st_size
        sti = self.sti(sha, navn)
        if not _er(sti, sha, byte):
            sti.parent.mkdir(parents=True, exist_ok=True)
            tmp = midlertidig(sti)
            try:
                os.link(fil, tmp)
            except OSError:  # et annet filsystem, eller et uten harde lenker
                shutil.copy2(fil, tmp)
            tmp.replace(sti)
            tmp.unlink(missing_ok=True)  # replace gjør ingenting når begge navnene alt er den samme filen
        return Fil(sha, byte, sti.stat().st_mtime_ns)

    def hel(self, d: Del, grundig: bool = False) -> bool:
        """Er alle filene der, og uten feil? Sjekksummen regnes når filen er rørt, eller når det skal være grundig.

        Tidspunktet rettes i d når innholdet er i orden, for en kopiert cache har nye tidspunkter."""
        for n, f in d.filer.items():
            try:
                s = self.sti(f.sha256, n).stat()
            except OSError:
                return False
            if s.st_size != f.byte:
                return False
            if grundig or s.st_mtime_ns != f.endret_ns:
                if sjekksum(self.sti(f.sha256, n)) != f.sha256:
                    return False
                d.filer[n] = f._replace(endret_ns=s.st_mtime_ns)
        return True

    def les(self, kilde: str, navn: str) -> Del | None:
        try:
            q = json.loads(self._post(kilde, navn).read_text(encoding="utf8"))
        except (OSError, ValueError):  # mangler, eller er ødelagt. Da hentes delen på nytt
            return None
        return Del(**{**q, "filer": {n: Fil(*f) for n, f in q["filer"].items()}})

    def skriv(self, d: Del) -> None:
        skriv_trygt(self._post(d.kilde, d.navn), json.dumps(asdict(d), ensure_ascii=False, indent=1).encode())

    def slett(self, d: Del) -> None:
        """Tar delen ut av registeret. Filene blir liggende."""
        self._post(d.kilde, d.navn).unlink(missing_ok=True)

    def alle(self):
        """Alle delene i registeret."""
        for p in sorted((self.mappe / DELER).glob("*/*.json")):
            if d := self.les(p.parent.name, p.stem):
                yield d

    def _post(self, kilde: str, navn: str) -> Path:
        return self.mappe / DELER / kilde / f"{navn}.json"


def _er(sti: Path, sha256: str, byte: int) -> bool:
    """Ligger innholdet der fra før? En skadet fil kan ha riktig størrelse, så sjekksummen regnes også."""
    return sti.exists() and sti.stat().st_size == byte and sjekksum(sti) == sha256


def midlertidig(sti: Path) -> Path:
    return sti.with_name(f"{sti.name}.{os.getpid()}-{threading.get_ident()}.del")


def skriv_trygt(sti: Path, data: bytes) -> None:
    """Skriver til en midlertidig fil, og bytter navn til slutt."""
    sti.parent.mkdir(parents=True, exist_ok=True)
    tmp = midlertidig(sti)
    try:
        tmp.write_bytes(data)
        tmp.replace(sti)
    finally:
        tmp.unlink(missing_ok=True)
