# SPDX-License-Identifier: Apache-2.0
"""Offisielle kartdata fra Geonorge: N50 Kartdata, NVDB Vegnett Pluss og Matrikkelens bygningspunkter, som GML per kommune.

Gir veier, broer, stier, kaier, moloer, breer, myr, dyrket mark, store elver, bygningstyper og båtruter til generatoren.
Alt er åpne data fra Kartverket (CC BY 4.0) og lastes ned én gang.
"""

import hashlib
import io
import json
import pickle
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np

from .cache import IkkeFunnet


def _json(cache, url, d=None):
    hoder = {"Content-Type": "application/json", "Accept": "application/json"}
    return json.loads(cache.http(url, json.dumps(d).encode() if d else None, 120, 1, hoder))


def hent(cache, kilde, kommune):
    """Mappe med GML-filene for ett datasett i én kommune. Lastes ned én gang."""
    m = cache.mappe / f"{kilde.cachenavn}_{kommune}"
    if (m / "ferdig").exists():
        return m
    u, api, epsg = kilde.datasett, kilde.tjener, kilde.projeksjon.removeprefix("EPSG:")
    omr = next((a for a in _json(cache, f"{api}/codelists/area/{u}") if a["code"] == kommune), None)
    if not omr:
        raise RuntimeError(f"{kilde.navn} finnes ikke for kommune {kommune}")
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
    o = _json(cache, f"{api}/order", best)
    for _ in range(60):
        if all(x.get("status") == "ReadyForDownload" for x in o["files"]):
            break
        time.sleep(5)
        o = _json(cache, f"{api}/order/{o['referenceNumber']}")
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


def omrade(cache, kilde, slag, nr):
    """Grensen for en kommune eller et fylke (lengde/breddegrad)."""
    from shapely.geometry import shape

    f = cache.mappe / f"grense_{slag}_{nr}.json"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(_json(cache, f"{kilde.tjener}/{slag}/{nr}/omrade?utkoordsys=4258")["omrade"]))
    return shape(json.loads(f.read_text())).buffer(0)


def kommuner_i(cache, kilde, flate) -> list[str]:
    """Kommunene som berører en flate i lengde- og breddegrad.

    Spør om ett punkt av gangen, og tar bort hele kommunen fra det som gjenstår. Punkter uten kommune er hav langt fra land
    eller et annet land."""

    def finn() -> bytes:
        rest, ut = flate, []
        for _ in range(60):
            if rest.area < 1e-5:  # grader i andre, rundt 0,1 km²
                break
            p = rest.representative_point()
            u = f"{kilde.tjener}/punkt?nord={p.y:.5f}&ost={p.x:.5f}&koordsys=4258"
            try:
                nr = json.loads(cache.http(u, None, 120))["kommunenummer"]
            except IkkeFunnet:
                rest = rest.difference(p.buffer(0.05))
                continue
            if nr in ut:  # punktet ligger på grensen, der de to tjenestene ikke er helt enige
                rest = rest.difference(p.buffer(0.005))
                continue
            ut.append(nr)
            rest = rest.difference(omrade(cache, kilde, "kommuner", nr))
        else:
            raise RuntimeError("Fant ikke alle kommunene i utsnittet. Skriv dem i kommuner i verden.yaml.")
        return json.dumps(sorted(ut)).encode()

    navn = hashlib.sha256(flate.wkt.encode()).hexdigest()[:12]
    return json.loads(cache.fil(f"kommuner_{navn}.json", finn).read_bytes())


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


def _les(cache, kilder, kommuner, til):
    from shapely.geometry import LineString, Polygon

    d = dict(poly={}, line=[], hus=[], ruter=[])
    xy = lambda a: np.column_stack(til(a[:, 0], a[:, 1]))
    for k in kommuner:
        n50 = hent(cache, kilder["n50"], k)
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
        for _, e, geo in objekter(next(hent(cache, kilder["vegnett"], k).glob("*.gml")), {"Veglenke"}):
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
        for _, e, geo in objekter(next(hent(cache, kilder["bygningspunkt"], k).glob("*.gml")), {"Bygning"}):
            if e.get("bygningsstatus") in BRUKT and geo and geo[-1][0] == "punkt":
                x, y = til(*geo[-1][1][:2])
                d["hus"].append((x, y, int(e.get("bygningstype", 0))))
    return d


class Kart:
    """Kartdata i lokale meter. felt() gir det som ligger i ett rutenett, på samme form som motor.kartlag.Kartlag."""

    def __init__(self, cache, kilder, kommuner, proj):
        from pyproj import Transformer
        from shapely import STRtree

        brukes = [kilder[n] for n in ("n50", "vegnett", "bygningspunkt")]
        kode = hashlib.sha256(
            Path(__file__).read_bytes() + repr((sorted(kommuner), proj, brukes)).encode()
        ).hexdigest()[:12]
        f = cache.mappe / f"kart_{kode}.pkl"
        if not f.exists():
            T = Transformer.from_crs(brukes[0].projeksjon, proj, always_xy=True)
            d = _les(cache, kilder, kommuner, T.transform)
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
