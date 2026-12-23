# SPDX-License-Identifier: Apache-2.0
"""Nedlasting av datasett per kommune, slik Geonorge har beskrevet det. NGU og NIBIO bruker samme protokoll."""

import io
import json
import time
import zipfile
from collections import Counter
from functools import cached_property
from pathlib import Path

from ...logg import log
from ..cache import Cache
from ..gml import objekter
from ..oversett import Oversettelse


def _json(cache: Cache, url: str, d: dict | None = None):
    hoder = {"Content-Type": "application/json", "Accept": "application/json"}
    return json.loads(cache.http(url, json.dumps(d).encode() if d else None, 120, 1, hoder))


class GeonorgeNedlasting:
    """Ett datasett. les() gir objektene i én kommune, oversatt til det motoren kjenner."""

    LAG = frozenset(("arealdekke", "veier", "stier", "kaier", "batruter", "bygninger"))
    FELLES = True  # cachen deles av alle verdenene

    def __init__(self, kilde, cache: Cache):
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

    def hent(self, kommune: str) -> Path | None:
        """Mappen med GML-filene for én kommune. Lastes ned én gang. None når datasettet ikke har data for kommunen."""
        k = self.kilde
        m = self.cache.mappe / f"{k.cachenavn or k.navn}_{kommune}"
        if (m / "ferdig").exists():
            return m
        omr = self.omrader.get(kommune)
        if not omr:
            return None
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
                break
            time.sleep(5)
            o = _json(self.cache, f"{self.adresser['order']}/{o['referenceNumber']}")
        m.mkdir(parents=True, exist_ok=True)
        for x in o["files"]:
            with zipfile.ZipFile(io.BytesIO(self.cache.http(x["downloadUrl"], timeout=600))) as z:
                for n in z.namelist():
                    if n.lower().endswith((".gml", ".xsd")):
                        (m / Path(n).name).write_bytes(z.read(n))
        (m / "ferdig").write_text(
            json.dumps(
                {"epsg": p[0], "hentet": time.strftime("%Y-%m-%d"), "filer": [x["name"] for x in o["files"]]},
                ensure_ascii=False,
            )
        )
        return m

    def les(self, kommune: str, lag: set[str]):
        """(regel, egenskaper, geometrier, er bro) for alt i kommunen som hører til lagene. None når det ikke er data der.

        Objekttypene som ikke er i bruk, telles og vises i loggen."""
        mappe = self.hent(kommune)
        if mappe is None:
            return None
        return self._objekter(mappe, kommune, lag)

    def _objekter(self, mappe: Path, kommune: str, lag: set[str]):
        ubrukt: Counter = Counter()
        for q in self.regler.filer:
            fil = next(iter(sorted(mappe.glob(f"*{q.fil}*.gml"))), None)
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
