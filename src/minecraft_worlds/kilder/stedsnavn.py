# SPDX-License-Identifier: Apache-2.0
"""Stedsnavn i rutenettet til motoren."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from ..motor.rutenett import til_lokal
from .valg import Kildevalg


def navn(g, valg: Kildevalg) -> list:
    """Offisielle stedsnavn: (x, y, {name, sami, kind, id}), der id er stedsnummeret. Tom når ingen kilde svarer."""
    return valg.forste("stedsnavn", lambda k: _fra(k, g)) or []


def punkter(g, st: float) -> list[tuple[float, float]]:
    """(breddegrad, lengdegrad) for punktene det spørres rundt, med st meter mellom seg."""
    from pyproj import Transformer

    inv = Transformer.from_crs(g.proj, "EPSG:4326", always_xy=True)
    w, s, e, n = g.bounds
    return [
        inv.transform(x, y)[::-1]
        for x in np.arange(w + st / 2, e + st / 2, st)
        for y in np.arange(s + st / 2, n + st / 2, st)
    ]


def _fra(k, g) -> list:
    T = til_lokal(g.proj)
    got = {}
    with ThreadPoolExecutor(3) as ex:
        for ns in ex.map(lambda q: k.rundt(*q), punkter(g, k.AVSTAND)):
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
