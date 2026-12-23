# SPDX-License-Identifier: Apache-2.0
"""Offisielle stedsnavn fra Kartverket."""

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from ..motor.rutenett import til_lokal

NAVN = "https://ws.geonorge.no/stedsnavn/v1/punkt"


def fetch_names(g, cache):
    """Offisielle stedsnavn fra Kartverket. Gir (x, y, {name, sami, kind, id}), der id er Kartverkets stedsnummer."""
    from pyproj import Transformer

    T = til_lokal(g.proj)
    inv = Transformer.from_crs(g.proj, "EPSG:4326", always_xy=True)
    w, s, e, n = g.bounds
    got = {}
    st = 6500

    def one(q):
        la, lo = q
        ut, side = [], 1
        while True:
            u = f"{NAVN}?nord={la:.4f}&ost={lo:.4f}&koordsys=4258&utkoordsys=4258&radius=5000&treffPerSide=500" + (
                f"&side={side}" if side > 1 else ""
            )
            d = json.loads(
                cache.fil(
                    f"navn_{la:.4f}_{lo:.4f}{f'_{side}' if side > 1 else ''}.json",
                    lambda: cache.http(u),
                    lambda d: json.loads(d),
                ).read_bytes()
            )
            ut += d["navn"]
            if not d["navn"] or len(ut) >= d["metadata"]["totaltAntallTreff"]:
                return ut
            side += 1

    pts = [
        inv.transform(x, y)[::-1]
        for x in np.arange(w + st / 2, e + st / 2, st)
        for y in np.arange(s + st / 2, n + st / 2, st)
    ]
    with ThreadPoolExecutor(3) as ex:
        for ns in ex.map(one, pts):
            for v in ns:
                got[v["stedsnummer"]] = v
    out = []
    for v in got.values():
        if v.get("stedstatus") != "aktiv":
            continue
        ok = [
            q
            for q in v["stedsnavn"]
            if q.get("navnestatus") == "hovednavn"
            and not q.get("skrivemåtestatus", "").startswith(("historisk", "avslått", "foreslått"))
        ]
        no = [q["skrivemåte"] for q in ok if q["språk"] == "Norsk"]
        sa = [q["skrivemåte"] for q in ok if "amisk" in q["språk"]]
        if no or sa:
            p = v["representasjonspunkt"]
            x, y = T.transform(p["øst"], p["nord"])
            out.append(
                (
                    x,
                    y,
                    {
                        "name": (no or sa)[0],
                        "sami": (sa or [""])[0],
                        "kind": v["navneobjekttype"].strip(),
                        "id": int(v["stedsnummer"]),
                    },
                )
            )
    return out
