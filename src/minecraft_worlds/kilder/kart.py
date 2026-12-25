# SPDX-License-Identifier: Apache-2.0
"""Vektorlagene for ett sted: arealdekke, veier, stier, kaier, båtruter og bygninger, i lokale meter."""

import hashlib
import pickle
from pathlib import Path

import numpy as np

from ..logg import log
from ..motor.kartlag import Kartlag
from .cache import IPlanen
from .lager import skriv_trygt
from .protokoller import GeonorgeNedlasting
from .protokoller.overpass import les as les_osm
from .valg import Boks, Kildevalg

LAGENE = ("arealdekke", "veier", "stier", "kaier", "batruter", "bygninger", "grunnflater")
KODE = ("kart.py", "gml.py", "oversett.py", "protokoller/geonorge.py")


class IkkeSvar(RuntimeError):
    """Tjenesten er nede, eller vil ikke levere."""


class Kart:
    """felt() gir det som ligger i ett rutenett. Hver kommune får hvert lag fra den første kilden som har det.

    Med stort brukes ikke kildene som gir en hel boks om gangen. Overpass skal ikke spørres om en hel landsdel. Med bare_hent
    lastes alt ned, og valget av kilder er det samme, men ingenting leses. Da er feilet det eneste resultatet."""

    def __init__(
        self,
        valg: Kildevalg,
        kommuner: list[str] | None,
        proj: str,
        boks: Boks,
        lagene: tuple[str, ...] = LAGENE,
        stort: bool = False,
        bare_hent: bool = False,
    ):
        from shapely import STRtree

        self.valg, self.proj, self.bare_hent = valg, proj, bare_hent
        self.reserve: list[Kartlag] = []  # fra kilder som gir en hel boks om gangen
        self.feilet: set[str] = set()  # lag der en kilde ikke svarte, og ingen annen hadde dem
        self.poly: dict = {}
        self.line: list = []
        self.ruter: list = []
        self.hus: list = []  # (x, y, slags hus, bredde, dybde)
        kilder = {lag: valg.kilder(lag) for lag in lagene}
        if stort:
            kilder = {lag: [k for k in q if isinstance(k, GeonorgeNedlasting)] for lag, q in kilder.items()}
        self._les(kommuner, boks, kilder)
        self.tre = {k: STRtree(v) for k, v in self.poly.items()}
        self.ltre = STRtree([l for l, _ in self.line])
        self.hus_xy = np.array([h[:2] for h in self.hus], float).reshape(-1, 2)

    def _les(self, kommuner: list[str] | None, boks: Boks, kilder: dict[str, list]) -> None:
        alle = {*kommuner} if kommuner is not None else {None}  # uten kommuner spørres bare kildene som tar en boks
        igjen = {lag: set(alle) for lag in kilder if kilder[lag]}
        per_kommune = [k for k in self.valg.objekter.values() if isinstance(k, GeonorgeNedlasting)]
        per_kommune.sort(
            key=lambda k: list(self.valg.register).index(k.kilde.navn)
        )  # rekkefølgen avgjør hva som tegnes øverst
        nede = {k.kilde.navn for k in per_kommune} if kommuner is None else set()
        for nr in range(max(map(len, kilder.values()), default=0)):
            tur = {lag: k[nr] for lag, k in kilder.items() if nr < len(k) and igjen[lag]}
            for kommune in kommuner or []:
                for k in per_kommune:
                    lag = {n for n, q in tur.items() if q is k and kommune in igjen[n]}
                    if not lag or k.kilde.navn in nede:
                        continue
                    try:
                        d = self._kommune(k, kommune, lag)
                    except IkkeSvar as ex:
                        nede.add(k.kilde.navn)
                        log(f"  {k.kilde.navn} svarte ikke: {str(ex)[:120]}")
                        continue
                    if d is None:
                        log(f"  {k.kilde.navn} har ingen data for kommune {kommune}")
                        continue
                    self._legg_til(d)
                    for n in d["brukt"]:
                        self.valg.noter(k, n)
                    for n in lag:
                        igjen[n].discard(kommune)
            for k in {id(q): q for q in tur.values() if not isinstance(q, GeonorgeNedlasting)}.values():
                self._boks(k, {n for n, q in tur.items() if q is k}, igjen, alle, boks, nede)
        self.feilet = {n for n, k in igjen.items() if k and any(q.kilde.navn in nede for q in kilder[n])}

    def _kommune(self, k: GeonorgeNedlasting, kommune: str, lag: set[str]) -> dict | None:
        """Objektene i én kommune som geometri. Det er tidkrevende å lese GML, så resultatet lagres."""
        tomt: dict = dict(poly={}, line=[], hus=[], ruter=[], brukt=set())
        try:  # bare nedlastingen. En feil i lesingen er en feil i koden, og skal ikke skjules av neste kilde
            filer = k.hent(kommune)
        except IPlanen:
            return tomt
        except Exception as ex:
            raise IkkeSvar(str(ex)) from ex
        if filer is None:
            return None
        if self.bare_hent:
            return tomt
        her = Path(__file__).parent
        regler = Path(k.kilde.oversettelse).read_bytes()
        kode = hashlib.sha256(
            b"".join((her / f).read_bytes() for f in KODE)
            + regler
            + repr(
                (kommune, self.proj, sorted(lag), k.kilde.projeksjon, sorted((n, p.stem) for n, p in filer.items()))
            ).encode()
        ).hexdigest()[:12]
        f = k.cache.avledet / f"kart_{k.kilde.navn}_{kommune}_{kode}.pkl"
        if not f.exists():
            skriv_trygt(f, pickle.dumps(_geometri(k, k.les(filer, kommune, lag), self.proj)))
        return pickle.loads(f.read_bytes())

    def _legg_til(self, d: dict) -> None:
        for slag, flater in d["poly"].items():
            self.poly.setdefault(slag, []).extend(flater)
        self.line += d["line"]
        self.ruter += d["ruter"]
        self.hus += d["hus"]

    def _boks(self, k, lag: set[str], igjen: dict, alle: set, boks: Boks, nede: set[str]) -> None:
        """Lagene som mangler, fra en kilde som gir en hel boks. Kommunene som har dem fra før, klippes bort."""
        from shapely.ops import transform, unary_union

        from ..motor.rutenett import til_lokal

        try:
            svar = k.hent(boks)
            if self.bare_hent:  # det som skal klippes, trenger grensene
                (grenser,) = self.valg.kilder("grenser")[:1]
                for nr in sorted({nr for n in lag for nr in igjen[n] if igjen[n] != alle}):
                    grenser.omrade("kommuner", nr)
        except IPlanen:
            return
        except Exception as ex:
            log(f"  {k.kilde.navn} svarte ikke: {str(ex)[:120]}")
            nede.add(k.kilde.navn)
            return
        if self.bare_hent:
            for n in lag:
                igjen[n].clear()
            return
        for mangler in {frozenset(igjen[n]) for n in lag}:
            disse = {n for n in lag if igjen[n] == mangler}
            kart = les_osm(svar, self.proj, disse)
            if mangler != alle:
                (grenser,) = self.valg.kilder("grenser")[:1]
                flate = unary_union([grenser.omrade("kommuner", nr) for nr in mangler])
                kart.klipp(transform(til_lokal(self.proj).transform, flate))
            self.reserve.append(kart)
            for n in disse:
                self.valg.noter(k, n)
                igjen[n].clear()

    def felt(self, lag: Kartlag, g) -> list:
        """Fyller lag med det som ligger innenfor g, og gir bygningspunktene der."""
        from shapely.geometry import box

        b = box(*g.bounds)
        for k, t in self.tre.items():
            lag.poly.setdefault(k, []).extend(self.poly[k][i] for i in t.query(b))
        lag.line += [self.line[i] for i in self.ltre.query(b)]
        w, s, e, n = g.bounds
        for r in self.reserve:
            for k, flater in r.poly.items():
                lag.poly.setdefault(k, []).extend(p for p in flater if p.intersects(b))
            lag.line += [q for q in r.line if q[0].intersects(b)]
            lag.pts += [q for q in r.pts if w < q[0] < e and s < q[1] < n]
        h = self.hus_xy
        inne = (h[:, 0] > w) & (h[:, 0] < e) & (h[:, 1] > s) & (h[:, 1] < n)
        return [self.hus[i] for i in np.flatnonzero(inne)]


def _geometri(k: GeonorgeNedlasting, objekter, proj: str) -> dict:
    """Objektene fra en kommune som geometri i lokale meter, i den rekkefølgen de står i filen."""
    from pyproj import Transformer
    from shapely.geometry import LineString, Polygon

    til = Transformer.from_crs(k.kilde.projeksjon, proj, always_xy=True).transform
    xy = lambda a: np.column_stack(til(a[:, 0], a[:, 1]))
    # et slag kilden kan gi, men som ikke finnes her, er en tom liste. Da er det kjent at det ikke er noe
    d: dict = dict(poly={}, line=[], hus=[], ruter=[], brukt=set())
    for r, e, geo, bro in objekter:
        if r.flate:
            for g in geo:
                if g[0] != "flate" or len(g[1]) < 4:
                    continue
                p = Polygon(xy(g[1]), [xy(h) for h in g[2] if len(h) > 3])
                p = p if p.is_valid else p.buffer(0)
                if not p.is_empty:
                    d["poly"].setdefault(r.flate, []).append(p)
                    d["brukt"].add(r.lag)
        elif r.hus:
            if geo and geo[-1][0] == "punkt":
                d["hus"].append((*til(*geo[-1][1][:2]), *k.regler.hus(int(e.get(r.hus, 0)))))
                d["brukt"].add(r.lag)
        else:
            for g in geo:
                if g[0] != "linje" or len(g[1]) < 2:
                    continue
                d["brukt"].add(r.lag)
                if r.rute:
                    d["ruter"].append(xy(g[1]))
                else:
                    hoyde = {"bro": g[1][:, 2]} if bro and g[1].shape[1] > 2 else {}
                    d["line"].append((LineString(xy(g[1])), {**r.linje, **hoyde}))
    for f in k.regler.filer:
        for r in f.regler:
            if r.flate:
                d["poly"].setdefault(r.flate, [])
    return d
