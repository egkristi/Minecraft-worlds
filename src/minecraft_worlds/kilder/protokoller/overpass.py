# SPDX-License-Identifier: Apache-2.0
"""OpenStreetMap gjennom Overpass."""

import hashlib
import json
import urllib.parse

import numpy as np

from ...motor.kartlag import Kartlag
from ...motor.rutenett import til_lokal
from ..cache import Cache

STIER = ("path", "footway", "track", "steps", "bridleway", "cycleway")


def _kontroller(d):
    j = json.loads(d)
    if "timed out" in j.get("remark", "") or not j.get("elements"):
        raise RuntimeError("Overpass ga ufullstendig svar: " + j.get("remark", "tomt"))


class Overpass:
    """Kartdata i en boks. Ett svar har alle lagene."""

    LAG = frozenset(("arealdekke", "veier", "stier", "kaier", "bygninger"))
    FELLES = False

    def __init__(self, kilde, cache: Cache):
        self.kilde, self.cache = kilde, cache

    def hent(self, boks) -> dict:
        """Svaret for en boks i lengde- og breddegrad (vest, sør, øst, nord)."""
        w, s, e, n = boks
        q = f"""[out:json][timeout:240][bbox:{s},{w},{n},{e}];
(way["natural"~"^(water|wood|wetland|scrub|bare_rock|scree|glacier)$"];
relation["natural"~"^(water|wood|wetland|scrub|bare_rock|scree|glacier)$"];
way["landuse"="forest"];relation["landuse"="forest"];
way["waterway"~"^(river|stream)$"];way["building"];way["highway"];way["man_made"~"^(pier|breakwater|quay)$"];
node["place"];node["natural"="peak"];);out geom;"""

        def go():
            err = None
            for u in self.kilde.tjenere:
                try:
                    d = self.cache.http(u, urllib.parse.urlencode({"data": q}).encode(), 300, 2)
                    _kontroller(d)
                    return d
                except Exception as ex:
                    err = ex
            raise RuntimeError(f"Overpass svarte ikke: {err}")

        merke = hashlib.sha256(q.encode()).hexdigest()[:12]
        return json.loads(self.cache.fil(f"osm_{merke}.json", go, _kontroller).read_bytes())


def lag_for(t: dict) -> str:
    """Hvilket kartlag et objekt hører til. Punkter med navn følger arealdekket."""
    if "building" in t:
        return "bygninger"
    if "highway" in t:
        return "stier" if t["highway"] in STIER else "veier"
    return "kaier" if "man_made" in t else "arealdekke"


def les(js: dict, proj: str, lag=Overpass.LAG) -> Kartlag:
    """Svaret fra Overpass som kartlag i lokale meter, med bare de lagene det spørres om."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import polygonize, unary_union

    T = til_lokal(proj)
    kart = Kartlag()

    def xy(g):
        g = [p for p in g if p]
        return np.column_stack(T.transform([p["lon"] for p in g], [p["lat"] for p in g]))

    def kind(t):
        if "building" in t:
            return "building"
        if t.get("landuse") == "forest":
            return "wood"
        return t.get("natural")

    for el in js["elements"]:
        t = el.get("tags", {})
        if lag_for(t) not in lag:
            continue
        if el["type"] == "node":
            x, y = T.transform(el["lon"], el["lat"])
            kart.pts.append((x, y, t))
            continue
        if el["type"] == "way":
            if len(el.get("geometry") or []) < 2:
                continue
            c = xy(el["geometry"])
            if "waterway" in t or "highway" in t or "man_made" in t:
                kart.line.append((LineString(c), t))
                continue
            k = kind(t)
            if k and len(c) >= 4:
                p = Polygon(c)
                kart.poly.setdefault(k, []).append(p if p.is_valid else p.buffer(0))
        elif el["type"] == "relation":
            k = kind(t)
            parts: dict[str, list] = {"outer": [], "inner": []}
            for m in el.get("members", []):
                if m["type"] == "way" and len(m.get("geometry") or []) > 1:
                    parts["inner" if m.get("role") == "inner" else "outer"].append(LineString(xy(m["geometry"])))
            if not k or not parts["outer"]:
                continue
            p = unary_union(list(polygonize(unary_union(parts["outer"]))))
            if parts["inner"]:
                p = p.difference(unary_union(list(polygonize(unary_union(parts["inner"])))))
            if not p.is_empty:
                kart.poly.setdefault(k, []).append(p)
    return kart
