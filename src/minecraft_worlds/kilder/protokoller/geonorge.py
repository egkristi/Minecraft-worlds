# SPDX-License-Identifier: Apache-2.0
"""Nedlasting av datasett per kommune, slik Geonorge har beskrevet det. NGU og NIBIO bruker samme protokoll."""

import io
import json
import time
import zipfile
from collections import Counter
from datetime import datetime, timedelta
from fnmatch import fnmatchcase
from functools import cached_property
from pathlib import Path

from ...logg import log
from ..cache import Hentet, Kildecache
from ..feed import dato
from ..gml import objekter
from ..lager import Del
from ..nett import IkkeFunnet, Svar, sporr
from ..oversett import Oversettelse


def _json(cache: Kildecache, url: str, d: dict | None = None):
    hoder = {"Content-Type": "application/json", "Accept": "application/json"}
    return json.loads(cache.http(url, json.dumps(d).encode() if d else None, 120, 1, hoder))


class GeonorgeNedlasting:
    """Ett datasett. hent() laster ned én kommune, og les() oversetter objektene til det motoren kjenner."""

    LAG = frozenset(("arealdekke", "veier", "stier", "kaier", "batruter", "bygninger", "grunnflater"))

    def __init__(self, kilde, cache: Kildecache):
        self.kilde, self.cache = kilde, cache

    @cached_property
    def regler(self) -> Oversettelse:
        return Oversettelse.les(self.kilde.oversettelse)

    @cached_property
    def adresser(self) -> dict[str, str]:
        """Adressene tjenesten selv oppgir: area, format, projection og order."""
        d = _json(self.cache, f"{self.kilde.tjener}/capabilities/{self.kilde.datasett}")
        if d.get("deliveryNotificationByEmail"):
            raise RuntimeError(f"{self.kilde.navn} varsler på e-post når bestillingen er klar. Det støttes ikke.")
        ut = {q["rel"].rsplit("/", 1)[-1]: q["href"] for q in d["_links"]}
        if mangler := {"area", "order"} - set(ut):
            raise RuntimeError(f"{self.kilde.navn} oppgir ikke adressen til {' og '.join(sorted(mangler))}.")
        return ut

    @cached_property
    def omrader(self) -> dict[str, dict]:
        """Kommunene og de andre områdene datasettet finnes for."""
        return {a["code"]: a for a in _json(self.cache, self.adresser["area"])}

    def navn(self, kommune: str) -> str:
        """Navnet på delen i cachen."""
        return f"{self.kilde.cachenavn or self.kilde.navn}_{kommune}"

    def hent(self, kommune: str) -> dict[str, Path] | None:
        """GML-filene for én kommune, etter navn. None når datasettet ikke har data for kommunen."""
        try:
            return self.cache.filer(self.navn(kommune), _Kommune(self, kommune))
        except IkkeFunnet:
            return None

    def bestill(self, kommune: str) -> tuple[str, list[dict]]:
        """Bestiller en kommune. Gir projeksjonen og filene, som er klare til å lastes ned."""
        k = self.kilde
        omr = self.omrader.get(kommune)
        if not omr:
            raise IkkeFunnet(f"{k.navn} har ingen data for kommune {kommune}.")
        former = [
            (p["code"], p["name"], p["codespace"])
            for p in omr["projections"]
            if any(x["name"] == "GML" for x in p["formats"])
        ]
        if not former:
            raise RuntimeError(f"{k.navn} finnes ikke som GML for kommune {kommune}.")
        epsg = k.projeksjon.removeprefix("EPSG:")
        p = next((q for q in former if q[0] == epsg), former[0])
        best = {
            "email": "",
            "usageGroup": "privat",
            "usagePurpose": ["privat"],
            "orderLines": [
                {
                    "metadataUuid": k.datasett,
                    "areas": [{"code": kommune, "type": omr["type"], "name": omr["name"]}],
                    "formats": [{"name": "GML"}],
                    "projections": [dict(zip(("code", "name", "codespace"), p))],
                }
            ],
        }
        o = _json(self.cache, self.adresser["order"], best)
        for _ in range(60):
            if all(x.get("status") == "ReadyForDownload" for x in o["files"]):
                return p[0], o["files"]
            time.sleep(5)
            o = _json(self.cache, f"{self.adresser['order']}/{o['referenceNumber']}")
        raise RuntimeError(f"Bestillingen av {k.navn} for kommune {kommune} ble ikke klar på fem minutter.")

    def les(self, filer: dict[str, Path], kommune: str, lag: set[str]):
        """(regel, egenskaper, geometrier, er bro) for alt i filene som hører til lagene.

        Objekttypene som ikke er i bruk, telles og vises i loggen."""
        ubrukt: Counter = Counter()
        for q in self.regler.filer:
            fil = finn_gml(filer, q.fil)
            if fil is None:
                log(f"  {self.kilde.navn} for {kommune} har ingen fil med {q.fil or 'GML'}")
                continue
            for t, e, geo in objekter(fil, {r.type for r in q.regler}, ubrukt):
                r = q.finn(t, e)
                if r is None:
                    ubrukt[f"{t} utenfor reglene"] += 1
                elif r.lag in lag:
                    yield r, e, geo, q.er_bro(e)
        if ubrukt:
            liste = ", ".join(f"{n} {t}" for t, n in ubrukt.most_common(8))
            flere = f" og {len(ubrukt) - 8} typer til" if len(ubrukt) > 8 else ""
            log(f"  {self.kilde.navn} for {kommune}, ikke i bruk: {liste}{flere}")


def finn_gml(filer: dict[str, Path], bit: str) -> Path | None:
    """Den første GML-filen med bit i navnet."""
    return next((filer[n] for n in sorted(filer) if fnmatchcase(n, f"*{bit}*.gml" if bit else "*.gml")), None)


class _Kommune:
    """Én kommune i ett datasett. Kontrolleres i tre trinn: datoen i hovedfeeden, så én byte av filene, og til slutt alt."""

    def __init__(self, sett: GeonorgeNedlasting, kommune: str):
        self.sett, self.kommune = sett, kommune
        self.http = sett.cache.http

    def anslag(self) -> int:
        """Størrelsen på filene. Bestiller dem, og spør om én byte."""
        return sum(s.storrelse for s in self._biter(self.sett.bestill(self.kommune)[1]))

    def _biter(self, filer: list[dict]) -> list[Svar]:
        """HEAD svarer med omdirigering, så én byte av filen er det minste som gir ETag, dato og størrelse."""
        return [sporr(self.http, x["downloadUrl"], headers={"Range": "bytes=0-0"}) for x in filer]

    def hent(self) -> Hentet:
        epsg, filer = self.sett.bestill(self.kommune)
        ut: dict[str, bytes] = {}
        svar = [sporr(self.http, x["downloadUrl"], timeout=600) for x in filer]
        for s in svar:
            with zipfile.ZipFile(io.BytesIO(s.data)) as z:
                ut |= {Path(n).name: z.read(n) for n in z.namelist() if n.lower().endswith((".gml", ".xsd"))}
        if not any(n.lower().endswith(".gml") for n in ut):
            raise RuntimeError(f"Nedlastingen av {self.sett.kilde.navn} for {self.kommune} hadde ingen GML-filer.")
        return Hentet(ut, _samlet(svar), max(s.endret for s in svar), {"epsg": epsg})

    def kontroller(self, d: Del) -> Hentet | None:
        k = self.sett.kilde
        if not d.finnes:
            return self.hent()
        if k.hovedfeed:
            endret = dato(self.sett.cache.cache, k.hovedfeed, k.datasett)
            # feeden sier ikke hvilken tidssone den bruker, så datoen må være et helt døgn eldre
            if endret and datetime.fromisoformat(endret).replace(tzinfo=None) + timedelta(days=1) < _uten_sone(
                d.kontrollert
            ):
                return None
        biter = self._biter(self.sett.bestill(self.kommune)[1])
        etag, endret = _samlet(biter), max(s.endret for s in biter)
        kjent = d.etag == etag if d.etag and etag else bool(endret) and endret < d.hentet
        if not kjent:
            return self.hent()
        d.etag, d.endret = etag, endret
        return None


def _samlet(svar: list[Svar]) -> str:
    """ETag for alle filene i en del. Tom når en av dem mangler."""
    return ";".join(s.etag for s in svar) if all(s.etag for s in svar) else ""


def _uten_sone(t: str) -> datetime:
    return datetime.fromisoformat(t).replace(tzinfo=None)
