# SPDX-License-Identifier: Apache-2.0
"""Oppdrettsanlegg i sjøen, slik de er registrert hos Fiskeridirektoratet.

Akvakulturregisteret sier hvor et anlegg har lov til å ligge. Anleggssertifikatene sier hvor det faktisk ligger, og hvor
fortøyningene er festet. Målingene bak reglene her står i docs/kilder.md.
"""

import math
from dataclasses import dataclass

import numpy as np

from ..logg import log
from ..motor.rutenett import til_lokal
from .valg import Kildevalg

MND = 30.44 * 86400e3  # millisekunder, som datoene i tjenesten
I_BRUK_MND = 24  # så gammel kan den siste månedsrapporten være
LENGST_FRA = 1000  # meter fra lokaliteten til omrisset. Ett sertifikat gjelder et sted 7 km unna
RUTE = (20, 130)  # meter mellom fortøyningene. Merdene ligger i hver sin rute
VANLIG_RUTE = 90
FLAATE = 60  # lengste side av en fôrflåte. Større flater er merder ført på feil slag


@dataclass(frozen=True)
class Anlegg:
    """Ett anlegg i lokale meter."""

    nr: int  # lokalitetsnummeret
    navn: str
    merder: tuple[tuple[float, float], ...]
    rute_m: float  # avstanden mellom merdene
    omriss: tuple[tuple[float, float], ...]  # de fire hjørnene av rammen rundt merdene
    flaater: tuple[tuple[float, float, float], ...]  # x, y og retning i radianer fra øst


def anlegg(valg: Kildevalg, proj: str) -> list[Anlegg]:
    """Anleggene som er i bruk. Stopper når ingen kilde svarer, for da ville de manglet uten at noen så det."""
    return valg.krev("oppdrett", lambda k: fra_registeret(k, valg.sted, proj))


def navn(tekst: str) -> str:
    """STORE KVALFJORD blir Store Kvalfjord, og AUSKARNES Ø blir Auskarnes Ø."""
    if tekst != tekst.upper():
        return tekst
    return " ".join(q.lower() if q in ("I", "PÅ", "VED", "OG") else q.capitalize() for q in tekst.split())


def fra_registeret(k, boks, proj: str) -> list[Anlegg]:
    from shapely.geometry import shape
    from shapely.ops import transform

    T = til_lokal(proj)
    lokalt = lambda g: transform(T.transform, shape(g))
    sted: dict = {}
    tillatt: dict = {}
    omriss: dict = {}
    flaater: dict[int, list] = {}
    for p, g in k.objekter("lokaliteter", boks, ("loknr", "navn", "status_lokalitet", "plassering")):
        if p["plassering"] == "SJØ" and p["status_lokalitet"] == "AKTIV":
            sted[p["loknr"]] = navn(p["navn"]), lokalt(g)
    for p, g in k.objekter("tillatt", boks, ("loknr",)):
        tillatt[p["loknr"]] = lokalt(g)
    rapport = {p["loknr"]: p["siste_rapport"] for p, _ in k.objekter("drift", boks, ("loknr", "siste_rapport"))}
    gyldig = set()
    for p, g in k.objekter("anlegg", boks, ("loknr", "areatype", "sertif_til_dato")):
        nr, f = p["loknr"], lokalt(g)
        if p["areatype"] == "RAFT" and _ramme(f)[3] <= FLAATE:
            flaater.setdefault(nr, []).append(f)
        elif nr not in omriss or f.area > omriss[nr].area:
            omriss[nr] = f
        if p["sertif_til_dato"]:  # etter reglene fra 2023. De eldre har ingen dato
            gyldig.add(nr)
    fester: dict[int, list] = {}
    flaatefester: dict[int, list] = {}
    felter = ("loknr", "moring_mooredunittype", "koord_besk")
    for p, g in k.objekter("fortoyninger", boks, felter):
        slag = (p["moring_mooredunittype"] or p["koord_besk"] or "").upper()
        if g["type"] == "LineString":  # linja begynner ved anlegget og slutter på bunnen
            (flaatefester if "RAFT" in slag else fester).setdefault(p["loknr"], []).append(
                T.transform(*g["coordinates"][0][:2])
            )
    nyest = max((t for t in rapport.values() if t), default=0)
    ut, ledig, uten = [], [], []
    for nr, (n, midt) in sorted(sted.items()):
        if nr not in gyldig and (rapport.get(nr) or 0) < nyest - I_BRUK_MND * MND:
            ledig.append(n)
            continue
        f = omriss.get(nr)
        if f is None or f.distance(tillatt.get(nr, midt)) > LENGST_FRA:
            uten.append(n)
            continue
        hjorne, langs, tvers, _ = _ramme(f)
        kol, rad = _ruter(hjorne, langs, tvers, np.array(fester.get(nr, [])).reshape(-1, 2))
        merder = [
            tuple(float(v) for v in hjorne + langs * (i + 0.5) / kol + tvers * (j + 0.5) / rad)
            for i in range(kol)
            for j in range(rad)
        ]
        ramme = [hjorne, hjorne + langs, hjorne + langs + tvers, hjorne + tvers]
        ut.append(
            Anlegg(
                nr,
                n,
                tuple(merder),  # type: ignore[arg-type]
                float(min(np.hypot(*langs) / kol, np.hypot(*tvers) / rad)),
                tuple((float(x), float(y)) for x, y in ramme),
                _flaatene(f, flaater.get(nr, []), flaatefester.get(nr, []), tillatt.get(nr), langs),
            )
        )
    if ledig:
        log(f"  {len(ledig)} godkjente oppdrettslokaliteter er ikke i bruk: {', '.join(ledig)}")
    if uten:
        log(f"  {len(uten)} anlegg i bruk mangler omriss, og er utelatt: {', '.join(uten)}")
    return ut


def _ramme(f):
    """(hjørne, langside, kortside, lengste side) av det minste rektanglet rundt en flate."""
    r = f.minimum_rotated_rectangle
    c = np.array(r.exterior.coords)[:4]
    a, b = c[1] - c[0], c[2] - c[1]
    if np.hypot(*a) >= np.hypot(*b):
        return c[0], a, b, float(np.hypot(*a))
    return c[1], b, c[0] - c[1], float(np.hypot(*b))


def _ruter(hjorne, langs, tvers, fester) -> tuple[int, int]:
    """Hvor mange ruter rammen har på langs og på tvers.

    Fortøyningene er festet i hjørnene av rutene. Er det for få av dem, brukes at rutene er omtrent kvadratiske."""
    la, lb = np.hypot(*langs), np.hypot(*tvers)
    u, v = (fester - hjorne) @ langs / la, (fester - hjorne) @ tvers / lb
    ved = (u > -15) & (u < la + 15) & (v > -15) & (v < lb + 15)
    u, v = u[ved], v[ved]
    festet, etter_maal = [], []
    for kol in range(1, 41):
        d = la / kol
        if not RUTE[0] <= d <= RUTE[1]:
            continue
        rad = max(1, round(lb / d))
        e = lb / rad
        skjev = abs(e - d) / max(d, e)
        if rad > 4:
            continue
        etter_maal.append(((skjev > 0.12, d < 60, 2 * skjev + abs(d - VANLIG_RUTE) / VANLIG_RUTE), kol, rad))
        treff = (np.abs(u - np.round(u / d) * d) < 0.12 * d) & (np.abs(v - np.round(v / e) * e) < 0.12 * e)
        if len(u) >= 8 and treff.mean() >= 0.75 and skjev <= 0.3:  # halve ruter treffer også, så de største vinner
            festet.append(((skjev > 0.1, -round(treff.mean(), 1), -d), kol, rad))
    beste = min(festet or etter_maal, default=((), max(1, round(la / VANLIG_RUTE)), 1))
    return beste[1], beste[2]


def _flaatene(merder, flater, fester, tillatt, langs) -> tuple[tuple[float, float, float], ...]:
    """Fôrflåtene: fra sertifikatet, så midt mellom fortøyningene, og til slutt ytterst i tungen på den tillatte flaten."""
    from shapely.geometry import MultiPoint, Point

    ramme = merder.minimum_rotated_rectangle
    retning = math.atan2(langs[1], langs[0])
    ut = []
    for f in flater:
        a = _ramme(f)[1]
        ut.append((f.centroid, math.atan2(a[1], a[0])))
    if not ut and len(fester) >= 4:
        p = MultiPoint(fester)
        if max(p.centroid.distance(q) for q in p.geoms) <= FLAATE:
            ut.append((p.centroid, retning))
    if not ut and tillatt is not None:
        kant = [Point(c) for p in getattr(tillatt, "geoms", [tillatt]) for c in p.exterior.coords]
        ytterst = max(kant, key=lambda p: p.distance(ramme))
        if 60 <= ytterst.distance(ramme) <= 200:
            ut.append((MultiPoint([p for p in kant if p.distance(ytterst) < 60]).centroid, retning))
    return tuple((p.x, p.y, r) for p, r in ut if p.distance(ramme) > 5)
