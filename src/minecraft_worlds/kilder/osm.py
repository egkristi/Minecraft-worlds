# SPDX-License-Identifier: Apache-2.0
"""OpenStreetMap gjennom Overpass. Brukes når Kartverket ikke svarer."""

import json
import urllib.parse

import numpy as np

from ..motor.kartlag import Kartlag
from ..motor.rutenett import til_lokal

OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]


def is_osm(d):
    j = json.loads(d)
    if "timed out" in j.get("remark", "") or not j.get("elements"):
        raise RuntimeError("Overpass ga ufullstendig svar: " + j.get("remark", "tomt"))


def fetch_osm(cache, boks):
    w, s, e, n = boks
    q = f"""[out:json][timeout:240][bbox:{s},{w},{n},{e}];
(way["natural"~"^(water|wood|wetland|scrub|bare_rock|scree|glacier)$"];
relation["natural"~"^(water|wood|wetland|scrub|bare_rock|scree|glacier)$"];
way["landuse"="forest"];relation["landuse"="forest"];
way["waterway"~"^(river|stream)$"];way["building"];way["highway"];way["man_made"~"^(pier|breakwater|quay)$"];
node["place"];node["natural"="peak"];);out geom;"""

    def go():
        err = None
        for u in OVERPASS:
            try:
                d = cache.http(u, urllib.parse.urlencode({"data": q}).encode(), 300, 2)
                is_osm(d)
                return d
            except Exception as ex:
                err = ex
        raise RuntimeError(f"Overpass svarte ikke: {err}")

    return json.loads(cache.fil("osm.json", go, is_osm).read_bytes())


def les(js: dict, proj: str) -> Kartlag:
    """Svaret fra Overpass som kartlag i lokale meter."""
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
