# SPDX-License-Identifier: Apache-2.0
"""Hovedfeeden til Geonorge: datoen hvert datasett sist ble oppdatert, i én fil. Uendret feed koster ingenting å spørre om."""

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from io import BytesIO

from ..logg import log
from .cache import FEEDER, Cache
from .lager import skriv_trygt
from .nett import sporr

UUID = re.compile(r"[&?]id=([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})", re.I)


def dato(cache: Cache, feed: str, datasett: str) -> str:
    """Når datasettet sist ble oppdatert, som ISO 8601 uten tidssone. Tom når feeden ikke nevner det.

    Et datasett har én oppføring per filformat. Den nyeste gjelder."""
    with cache.laaser["", feed]:
        if feed not in cache.feeder:
            try:
                cache.feeder[feed] = _les(cache, feed)
            except Exception as ex:  # uten feeden kontrolleres hver fil for seg. Det koster bare flere spørringer
                log(f"  Hovedfeeden svarte ikke: {str(ex)[:120]}")
                cache.feeder[feed] = {}
    return cache.feeder[feed].get(datasett.lower(), "")


def _les(cache: Cache, feed: str) -> dict[str, str]:
    fil = cache.mappe / FEEDER / f"{hashlib.sha256(feed.encode()).hexdigest()[:12]}.json"
    try:
        gammel = json.loads(fil.read_text(encoding="utf8"))
    except (OSError, ValueError):
        gammel = {}
    hoder = {"If-None-Match": gammel["etag"]} if gammel.get("etag") else {}
    svar = sporr(cache.http, feed, **({"headers": hoder} if hoder else {}))
    if svar.kode == 304:
        return gammel["datoer"]
    datoer = les_datoer(svar.data)
    if not datoer:
        raise RuntimeError(f"Fant ingen datasett i {feed}.")
    skriv_trygt(fil, json.dumps({"adresse": feed, "etag": svar.etag, "datoer": datoer}, indent=0).encode())
    return datoer


def les_datoer(xml: bytes) -> dict[str, str]:
    """{datasett: dato} fra feeden."""
    a = "{http://www.w3.org/2005/Atom}"
    ut: dict[str, str] = {}
    for _, e in ET.iterparse(BytesIO(xml)):
        if e.tag != f"{a}entry":
            continue
        nar = (e.findtext(f"{a}updated") or "").strip()
        for lenke in e.iter(f"{a}link"):
            if nar and (m := UUID.search(lenke.get("href", ""))):
                ut[m[1].lower()] = max(ut.get(m[1].lower(), ""), nar)
        e.clear()
    return ut
