# SPDX-License-Identifier: Apache-2.0
"""Offisielle kartdata fra Geonorge: N50 Kartdata, NVDB Vegnett Pluss og Matrikkelens bygningspunkter, som GML per kommune.

Gir veier, broer, stier, kaier, moloer, breer, myr, dyrket mark, store elver, bygningstyper og båtruter til generatoren.
Alt er åpne data fra Kartverket (CC BY 4.0) og lastes ned én gang.

    python -m minecraft_worlds.kilder.geonorge cache/geonorge 5601 5614
"""

import io
import json
import pickle
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np

from .cache import Cache

API = "https://nedlasting.geonorge.no/api"
SETT = {
    "n50": "ea192681-d039-42ec-b1bc-f3ce04c189ac",
    "veg": "97e6a869-8dd4-4379-bf39-f7d7dbf94863",
    "bygg": "24d7e9d1-87f6-45a0-b38e-3447f8d7f9a1",
}


def _json(cache, url, d=None):
    hoder = {"Content-Type": "application/json", "Accept": "application/json"}
    return json.loads(cache.http(url, json.dumps(d).encode() if d else None, 120, 1, hoder))


def hent(cache, sett, kommune, epsg="25833"):
    """Mappe med GML-filene for ett datasett i én kommune. Lastes ned én gang."""
    m = cache.mappe / f"{sett}_{kommune}"
    if (m / "ferdig").exists():
        return m
    u = SETT[sett]
    omr = next((a for a in _json(cache, f"{API}/codelists/area/{u}") if a["code"] == kommune), None)
    if not omr:
        raise RuntimeError(f"{sett} finnes ikke for kommune {kommune}")
    f = [
        (p["code"], p["name"], p["codespace"])
        for p in omr["projections"]
        if any(x["name"] == "GML" for x in p["formats"])
    ]
    p = next((q for q in f if q[0] == epsg), f[0])
    best = {
        "email": "",
        "usageGroup": "privat",
        "usagePurpose": ["privat"],
        "orderLines": [
            {
                "metadataUuid": u,
                "areas": [{"code": kommune, "type": omr["type"], "name": omr["name"]}],
                "formats": [{"name": "GML"}],
                "projections": [dict(zip(("code", "name", "codespace"), p))],
            }
        ],
    }
    o = _json(cache, f"{API}/order", best)
    for _ in range(60):
        if all(x.get("status") == "ReadyForDownload" for x in o["files"]):
            break
        time.sleep(5)
        o = _json(cache, f"{API}/order/{o['referenceNumber']}")
    m.mkdir(parents=True, exist_ok=True)
    for x in o["files"]:
        with zipfile.ZipFile(io.BytesIO(cache.http(x["downloadUrl"], timeout=600))) as z:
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


def omrade(cache, slag, nr):
    """Grensen for en kommune eller et fylke (lengde/breddegrad)."""
    from shapely.geometry import shape

    f = cache.mappe / f"grense_{slag}_{nr}.json"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(
            json.dumps(
                _json(cache, f"https://ws.geonorge.no/kommuneinfo/v1/{slag}/{nr}/omrade?utkoordsys=4258")["omrade"]
            )
        )
    return shape(json.loads(f.read_text())).buffer(0)


def objekter(fil, typer):
    """(type, egenskaper, geometrier) for objekttypene i en GML-fil. Geometri er ("linje", Nx2/3), ("flate", ytre, [hull]) eller ("punkt", koordinater)."""
    kort = lambda e: e.tag.rsplit("}", 1)[-1]
    ko = lambda e, n: np.array(e.text.split(), float).reshape(-1, n)
    dyp = 0
    for ev, e in ET.iterparse(fil, ("start", "end")):
        k = kort(e)
        if k in typer:
            dyp += 1 if ev == "start" else -1
        if ev == "start" or dyp:
            continue
        if k in typer:
            eg, geo = {}, []
            for u in e.iter():
                q = kort(u)
                n = int(u.get("srsDimension", 2))
                if q == "LineString":
                    geo.append(("linje", ko(next(c for c in u if kort(c) == "posList"), n)))
                elif q == "Point":
                    geo.append(("punkt", ko(next(c for c in u if kort(c) == "pos"), n)[0]))
                elif q == "Surface":
                    for pt in (c for c in u.iter() if kort(c) == "PolygonPatch"):
                        r = {"exterior": [], "interior": []}
                        for c in pt:
                            r.setdefault(kort(c), []).extend(ko(x, n)[:, :2] for x in c.iter() if kort(x) == "posList")
                        geo.append(("flate", r["exterior"][0], r["interior"]))
                elif len(u) == 0 and u.text and u.text.strip():
                    eg.setdefault(q, u.text.strip())
            yield k, eg, geo
            e.clear()
        elif k in ("featureMember", "member"):
            e.clear()


FLATER = {
    "Innsjø": "innsjo",
    "InnsjøRegulert": "innsjo",
    "Elv": "elv",
    "Myr": "wetland",
    "Skog": "wood",
    "SnøIsbre": "bre",
    "DyrketMark": "dyrket",
    "Steinbrudd": "bare_rock",
    "Rullebane": "rullebane",
}
VEG = {"E": "primary", "R": "primary", "F": "secondary", "K": "tertiary", "P": "service", "S": "track"}
STI = {"sti": "path", "barmarksløype": "path", "traktorveg": "track"}
BRUKT = {"TB", "FA", "MB", "MT", "FS", "GR"}  # bygninger som står der, ikke søknader og planer


def _les(cache, kommuner, til):
    from shapely.geometry import LineString, Polygon

    d = dict(poly={}, line=[], hus=[], ruter=[])
    xy = lambda a: np.column_stack(til(a[:, 0], a[:, 1]))
    for k in kommuner:
        n50 = hent(cache, "n50", k)
        f = lambda s: next(n50.glob(f"*{s}*.gml"), None)
        for t, _, geo in objekter(f("Arealdekke"), FLATER):
            for g in geo:
                if g[0] != "flate" or len(g[1]) < 4:
                    continue
                p = Polygon(xy(g[1]), [xy(h) for h in g[2] if len(h) > 3])
                p = p if p.is_valid else p.buffer(0)
                if not p.is_empty:
                    d["poly"].setdefault(FLATER[t], []).append(p)
        for t, _, geo in objekter(f("BygningerOgAnlegg"), {"KaiBrygge", "Flytebrygge", "Pir", "Molo"}):
            d["line"] += [
                (LineString(xy(g[1])), {"man_made": "breakwater" if t == "Molo" else "pier"})
                for g in geo
                if g[0] == "linje" and len(g[1]) > 1
            ]
        for _, e, geo in objekter(f("Samferdsel"), {"Veglenke"}):
            v = e.get("typeVeg")
            for g in geo:
                if g[0] != "linje" or len(g[1]) < 2:
                    continue
                if v in STI:
                    d["line"].append((LineString(xy(g[1])), {"highway": STI[v]}))
                elif v in ("passasjerferje", "bilferje"):
                    d["ruter"].append((v, xy(g[1])))
        for _, e, geo in objekter(next(hent(cache, "veg", k).glob("*.gml")), {"Veglenke"}):
            v = e.get("typeVeg")
            kl = (
                VEG.get(e.get("vegkategori"), "service")
                if v == "bilveg"
                else "footway"
                if v in ("gsv", "gangveg", "gagate")
                else None
            )
            if not kl or e.get("medium") in ("U", "B", "W"):
                continue  # tunneler vises ikke
            for g in geo:
                if g[0] == "linje" and len(g[1]) > 1:
                    d["line"].append(
                        (
                            LineString(xy(g[1])),
                            {
                                "highway": kl,
                                **({"bro": g[1][:, 2]} if e.get("medium") == "L" and g[1].shape[1] > 2 else {}),
                            },
                        )
                    )
        for _, e, geo in objekter(next(hent(cache, "bygg", k).glob("*.gml")), {"Bygning"}):
            if e.get("bygningsstatus") in BRUKT and geo and geo[-1][0] == "punkt":
                x, y = til(*geo[-1][1][:2])
                d["hus"].append((x, y, int(e.get("bygningstype", 0))))
    return d


class Kart:
    """Kartdata i lokale meter. felt() gir det som ligger i ett rutenett, på samme form som motor.kartlag.Kartlag."""

    def __init__(self, cache, kommuner, proj):
        import hashlib

        from pyproj import Transformer
        from shapely import STRtree

        kode = hashlib.sha256(Path(__file__).read_bytes() + repr((sorted(kommuner), proj)).encode()).hexdigest()[:12]
        f = cache.mappe / f"kart_{kode}.pkl"
        if not f.exists():
            T = Transformer.from_crs("EPSG:25833", proj, always_xy=True)
            d = _les(cache, kommuner, T.transform)
            f.write_bytes(pickle.dumps(d))
        d = pickle.loads(f.read_bytes())
        self.poly, self.line, self.ruter = d["poly"], d["line"], d["ruter"]
        self.hus = np.array(d["hus"], float).reshape(-1, 3)
        self.tre = {k: STRtree(v) for k, v in self.poly.items()}
        self.ltre = STRtree([l for l, _ in self.line])

    def felt(self, osm, g):
        """Fyller osm med det som ligger innenfor g."""
        from shapely.geometry import box

        b = box(*g.bounds)
        for k, t in self.tre.items():
            osm.poly.setdefault(k, []).extend(self.poly[k][i] for i in t.query(b))
        osm.line += [self.line[i] for i in self.ltre.query(b)]
        w, s, e, n = g.bounds
        h = self.hus
        return h[(h[:, 0] > w) & (h[:, 0] < e) & (h[:, 1] > s) & (h[:, 1] < n)]


MAAL = {
    111: (9, 11),
    112: (10, 12),
    161: (7, 9),
    162: (6, 8),
    163: (7, 9),
    171: (5, 7),
    172: (4, 5),
    181: (6, 7),
    183: (6, 9),
    241: (10, 18),
    671: (10, 20),
    672: (8, 14),
}


def bygninger(tak, punkt):
    """Kobler tak fra laserdata med Matrikkelens bygningspunkter: (flater, typer).

    Tak uten et bygningspunkt innen 45 m er som regel steinblokker og tas bort. Bygninger uten målt tak får vanlig størrelse for typen."""
    from shapely import STRtree
    from shapely.geometry import Point, box

    if not len(punkt):
        return list(tak), [0] * len(tak)
    P = [Point(x, y) for x, y, _ in punkt]
    tak = list(tak)
    typ = [0] * len(tak)
    brukt = np.zeros(len(P), bool)
    if tak:
        nær = STRtree(P)
        behold = []
        for i, p in enumerate(tak):
            c = nær.query(p, predicate="dwithin", distance=6)
            if len(c):
                j = min(c, key=lambda q: P[q].distance(p.centroid))
                typ[i] = int(punkt[j][2])
                brukt[c] = True
                behold.append(i)
            elif len(nær.query(p, predicate="dwithin", distance=45)):
                behold.append(i)
        tak, typ = [tak[i] for i in behold], [typ[i] for i in behold]
    for j in np.flatnonzero(~brukt):
        t = int(punkt[j][2])
        a, b = MAAL.get(t, (9, 13) if t < 200 else (12, 18))
        x, y = P[j].x, P[j].y
        if j % 2:
            a, b = b, a
        tak.append(box(x - a / 2, y - b / 2, x + a / 2, y + b / 2))
        typ.append(t)
    return tak, typ


if __name__ == "__main__":
    for k in sys.argv[2:]:
        for s in SETT:
            try:
                m = hent(Cache(sys.argv[1]), s, k)
                print(m, sum(f.stat().st_size for f in m.glob("*.gml")) // 1000, "kB")
            except Exception as e:
                print("FEIL", s, k, e)
