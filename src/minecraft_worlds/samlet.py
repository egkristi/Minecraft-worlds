# SPDX-License-Identifier: Apache-2.0
"""Bygger en stor verden i ruter: flere øyer med landet mellom dem, innenfor en ramme.

Øyene bygges av 1 m laserdata. Fastlandet og naboøyene bygges av hvert fjerde målepunkt, og bare i et belte langs fjordene.
Bygder langs fjordene får likevel hus fra 1 m data. Verdenen bygges i ruter med felles terskler, slik at skjøtene ikke synes.

Verdenen bygges i en egen mappe og får sitt endelige navn når alt er ferdig. Den forrige blir liggende. Avbrytes byggingen, fortsetter den der den slapp,
så lenge koden og definisjonen er de samme.
"""

import argparse
import json
import math
import os
import pickle
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from shapely.geometry import box

from .kart.oversikt import oversikt
from .kilder import bilde, innhenting, oppdrett, sjo, stedsnavn
from .kilder.cache import Cache
from .kilder.hoyde import Hoyder
from .kilder.kart import Kart
from .kilder.lager import skriv_trygt
from .kilder.oyeblikksbilde import avtrykk_av_kildene
from .kilder.valg import Kildevalg
from .konfigurasjon import Konfigurasjonsfeil, Oppsett
from .konfigurasjon.definisjon import omrade
from .kreditering import brukte
from .liv import plassering
from .liv.definisjon import Innhold
from .logg import log
from .manifest import grunnlag, kildehash
from .minecraft.blokker import B
from .minecraft.region import lagre_objekter, write_region
from .motor import terreng
from .motor.bygg import build, samle_objekter
from .motor.bygninger import koble
from .motor.kartlag import Kartlag, rettelser
from .motor.kontrakt import kontroller
from .motor.omrade import Omrade, Valg
from .motor.rangering import Terskler
from .motor.rutenett import Grid, near_grid, til_lokal, upsample
from .utmappe import bytt_inn

TERRENG = (  # koden som avgjør terrenget
    "motor",
    "minecraft",
    "kilder",
    "landprofiler",
    "konfigurasjon/definisjon.py",
    "samlet.py",
)
BAKGRUNN_DYP = 40  # blokker ned til bunnen i åpent hav, der ingen rute er bygd


@dataclass(frozen=True)
class Ramme:
    """Utstrekningen av verdenen, og hvordan den deles i ruter."""

    omr: Omrade
    x0: float  # vest, øst, sør og nord i meter fra senteret
    x1: float
    y0: float
    y1: float
    s: float  # meter per blokk
    rute: int  # regioner i hver rute
    pad: int  # blokker overlapp

    @classmethod
    def fra(cls, o: Oppsett) -> "Ramme":
        u, bygging = o["utsnitt"], o["bygging"]
        if "ruter" not in bygging:
            raise Konfigurasjonsfeil(f"{o['navn']}: en ramme bygges i ruter, og må ha bygging.ruter i verden.yaml.")
        x0, x1, y0, y1 = (u["ramme_m"][k] for k in ("vest", "ost", "sor", "nord"))
        if x0 >= x1 or y0 >= y1:
            raise Konfigurasjonsfeil(f"{o['navn']}: rammen må ha vest mindre enn ost, og sor mindre enn nord.")
        q = bygging["ruter"]
        omr = omrade(o, (u["senter"]["lon"], u["senter"]["lat"]))
        return cls(omr, x0, x1, y0, y1, float(bygging["meter_per_blokk"]), q["regioner"], q["overlapp_blokker"])

    def rutenett(self) -> Grid:
        """Hele verdenen, i hele regioner."""
        W, H = (round(m / self.s / 512) * 512 for m in (self.x1 - self.x0, self.y1 - self.y0))
        return Grid(self.x0, self.y1, W, H, self.s, self.omr.proj)


def _detaljer(o: Oppsett) -> dict:
    return o["utsnitt"].get("full_detalj", {})


def kildene(o: Oppsett, R: Ramme, rot: Cache) -> tuple[Kildevalg, Hoyder]:
    """Kildene for verdenen."""
    grader = til_lokal(R.omr.proj).transform_bounds(*R.rutenett().bounds, 50, direction="INVERSE")
    kilder = Kildevalg(o, rot, grader)
    return kilder, Hoyder(kilder)


def plan(o: Oppsett, R: Ramme, kilder: Kildevalg, finn: Hoyder):
    """Oversikt på 50 m: hva er land, hvilke øyer er hvilke, og hva skal være med."""
    detaljer, fastland = _detaljer(o), o["utsnitt"].get("fastland", {})
    c, belte, kant = 50.0, fastland.get("belte_m", math.inf), max(fastland.get("avrunding_m", 1000), 1)
    cg = Grid(R.x0 - 5000, R.y1 + 5000, int((R.x1 - R.x0 + 10000) / c), int((R.y1 - R.y0 + 10000) / c), c, R.omr.proj)
    innhenting.oversikt(cg, finn)
    dem = terreng.overview(cg, finn, finn.crs)
    land = dem > 0.3
    lab, n = ndi.label(land, np.ones((3, 3)))
    T = til_lokal(R.omr.proj)
    isl = np.zeros(land.shape, bool)
    for navn in detaljer.get("oyer", []):
        oy = o.andre(navn)
        if oy["utsnitt.type"] != "oy":
            raise Konfigurasjonsfeil(f"{o['navn']}: {navn} i full_detalj.oyer må ha utsnitt av typen oy.")
        x, z = (int(v) for v in cg.cell(*T.transform(oy["utsnitt.punkt.lon"], oy["utsnitt.punkt.lat"])))
        m = lab == lab[z, x]
        km2, areal = m.sum() * c * c / 1e6, oy.data.get("kontroll", {}).get("areal_km2", {"min": 0, "maks": math.inf})
        if not lab[z, x] or not areal["min"] < km2 < areal["maks"]:
            sys.exit(
                f"Stopper: {oy['navn']} skal være {areal['min']} til {areal['maks']} km², men høydemodellen ga "
                f"{km2 if lab[z, x] else 0:.0f}. Se etter ødelagte ruter i cachen med hent --sjekk-filer, og prøv igjen."
            )
        isl |= m
    wl, n = ndi.label(~land)
    size = np.bincount(wl.ravel())
    size[0] = 0
    sea = wl == size.argmax()
    inn = ndi.distance_transform_edt(~sea) * c
    taper = np.clip((belte + kant - inn) / kant, 0, 1)
    taper = taper * taper * (3 - 2 * taper)
    hull = ndi.binary_fill_holes(taper > 0.98) & land
    hl, _ = ndi.label(hull & (taper < 0.98))
    hs = np.bincount(hl.ravel()) * c * c < 1.5e8
    hs[0] = False
    taper[hs[hl]] = 1
    from rasterio.features import rasterize
    from shapely.ops import transform

    def flate(slag, nr):
        grense = kilder.krev("grenser", lambda k: k.omrade(slag, nr))
        return rasterize([transform(T.transform, grense)], cg.shape, transform=cg.tr, dtype="uint8").astype(bool)

    for nr in detaljer.get("kommuner", []):
        taper[flate("kommuner", nr)] = 1
    for nr in fastland.get("utelat_fylker", []):  # landet slutter ved fylkesgrensen
        taper *= np.clip(1 - ndi.distance_transform_edt(flate("fylker", nr)) * c / 1200, 0, 1)
    taper[isl] = 1
    fin = isl.copy()
    for p in detaljer.get("punkter", []):
        x, z = (int(v) for v in cg.cell(*T.transform(p["lon"], p["lat"])))
        l = lab[z - 8 : z + 9, x - 8 : x + 9]
        fin |= lab == np.bincount(l[l > 0]).argmax()
    keep = land & (taper > 0.02)
    ut = ndi.distance_transform_edt(~keep) * c
    fjord = ndi.distance_transform_edt(ut < 9000) * c
    vekt = np.maximum(
        np.clip((4500 - ut) / 1000, 0, 1), np.clip((fjord - 7500) / 1500, 0, 1)
    )  # ekte dybder også midt i fjordene
    log(
        f"Land i verdenen: {keep.sum() * c * c / 1e6:.0f} km², derav øyene med full detalj {isl.sum() * c * c / 1e6:.0f} km²"
    )
    return cg, dem, isl, keep, taper, vekt, fin


def verdensnavn(a: argparse.Namespace, o: Oppsett) -> str:
    """Navnet på mappen i ut."""
    return o.verdensmappe


def arbeidsmappe(o: Oppsett) -> str:
    """Mappen i ut med det som er halvferdig, og kartlagene kontrollen leser etterpå."""
    return f"_{o.verden}"


def inputs(g, kilder: Kildevalg, finn: Hoyder, P, detail, low):
    cg, _, isl, keep, taper, vekt, _f = P
    near = near_grid(keep, g, cg, 300)
    dem, chm, frac, flat, roofs = terreng.load_terrain(g, finn, finn.crs, detail, use_dom=finn.har_overflate, low=low)
    kontroller("terreng", dem, g.shape)
    t = upsample(taper, cg, g)
    top = upsample(isl, cg, g) < 0.5
    dem *= t
    hi = top & (dem > 1000)
    dem[hi] = 1000 + (dem[hi] - 1000) * 0.36  # fastlandstopper over 1000 m dempes for å få plass
    frac &= t > 0.02
    if t.min() < 0.98:
        if chm is not None:
            chm[t < 0.5] = 0
        flat &= t > 0.98
    sea = sjo.dybder(g, kilder)
    rgb = bilde.farger(g, kilder, near)
    return dict(
        dem=dem,
        chm=chm,
        frac=frac,
        flat=flat,
        sea=sea.astype(np.float16),
        rgb=bilde.compact_rgb(rgb),
        vekt=upsample(vekt, cg, g).astype(np.float32),
    ), roofs


def byggeversjon(o: Oppsett, kartdata: str = "") -> str:
    """Alt som avgjør terrenget. kartdata er øyeblikksbildet det bygges av. Ferdige ruter og felles terskler brukes bare om igjen når dette er likt."""
    filer = [*o["geologi"].get("soner", []), *o["geologi"].get("funn", []), *o.data.get("rettelser", [])]
    egne = [Path(p).read_text(encoding="utf8") for p in filer]
    oyer = [o.andre(n)["utsnitt"] for n in _detaljer(o).get("oyer", [])]
    bygging = o["bygging.meter_per_blokk"], o["bygging"].get("ruter")
    sted = o["utsnitt"], oyer, bygging, o["minecraft.havniva_y"], o["geologi.standard"], o.data.get("kommuner")
    regnemaate = np.__version__, os.environ.get("NPY_DISABLE_CPU_FEATURES")
    return kildehash(TERRENG, (sted, egne, o["lag"], avtrykk_av_kildene(o), o.versjon, regnemaate, kartdata))


@dataclass
class Grunnlag:
    """Det som må være kjent før noe hentes eller bygges: kildene, planen og stedene med full detalj."""

    R: Ramme
    kilder: Kildevalg
    finn: Hoyder
    P: tuple  # det plan() gir
    names: list
    detalj: np.ndarray  # der høydene leses i 1 m, i rutenettet til oversikten
    kommuner: list[str]

    @classmethod
    def fra(cls, o: Oppsett, rot: Cache) -> "Grunnlag":
        R = Ramme.fra(o)
        kilder, finn = kildene(o, R, rot)
        P = plan(o, R, kilder, finn)
        cg, keep, fin = P[0], P[3], P[6]
        log("Stedsnavn")
        innhenting.navn(R.rutenett(), kilder)
        names = stedsnavn.navn(R.rutenett(), kilder)
        bygd = _bygder(cg, names) & keep & ~fin
        log(f"  {len(names)} navn, bygder på fastlandet med full detalj: {bygd.sum() * cg.s**2 / 1e6:.0f} km²")
        boks = kilder.sted
        assert boks
        kommuner = o.data.get("kommuner") or kilder.krev("grenser", lambda k: k.kommuner_i(box(*boks)))
        return cls(R, kilder, finn, P, names, fin | bygd, kommuner)

    def kart(self, bare_hent: bool = False) -> Kart:
        """Kartlagene for hele verdenen. Stopper når noe mangler, for det ville ellers bare vært borte."""
        log("Veier, bygninger, breer og kaier")
        assert self.kilder.sted
        k = Kart(self.kilder, self.kommuner, self.R.omr.proj, self.kilder.sted, stort=True, bare_hent=bare_hent)
        if k.feilet:
            raise RuntimeError(
                f"Fikk ikke {', '.join(sorted(k.feilet))}. Prøv igjen senere. Det som er ferdig, brukes da."
            )
        return k

    def ruter(self):
        """(i, j, bredde, høyde, rutenettet med overlapp) for hver byggerute. i og j er regionen i nordvest."""
        R, G = self.R, self.R.rutenett()
        nx, nz = G.W // 512, G.H // 512
        for j in range(0, nz, R.rute):
            for i in range(0, nx, R.rute):
                w, h = min(R.rute, nx - i) * 512, min(R.rute, nz - j) * 512
                x, y = R.x0 + (i * 512 - R.pad) * R.s, R.y1 - (j * 512 - R.pad) * R.s
                yield i, j, w, h, Grid(x, y, w + 2 * R.pad, h + 2 * R.pad, R.s, R.omr.proj)

    def grovt(self) -> Grid:
        """Hele verdenen, fire ganger så grovt. Brukes til de felles tersklene."""
        R, G = self.R, self.R.rutenett()
        return Grid(R.x0, R.y1, G.W // 4, G.H // 4, 4 * R.s, R.omr.proj)

    def naer(self, g: Grid) -> tuple:
        """(der høydene leses i 1 m, der de leses grovt) for en byggerute."""
        return near_grid(self.detalj, g, self.P[0], 150), near_grid(self.P[3], g, self.P[0], 300)

    def naer_grovt(self, g: Grid) -> tuple:
        return (lambda b: False), near_grid(self.P[3], g, self.P[0], 400)


def _bygder(cg: Grid, names: list) -> np.ndarray:
    """Der det bor folk, i rutenettet til oversikten."""
    bygd = np.zeros(cg.shape, bool)
    rad = {"By": 2600, "Tettsted": 1500, "Tettbebyggelse": 900, "Bygdelag (bygd)": 600, "Grend": 600}
    for x, y, t in names:
        r = rad.get(t["kind"])
        cx, cz = (int(v) for v in cg.cell(x, y))
        if r and 0 <= cx < cg.W and 0 <= cz < cg.H:
            q = int(r / cg.s)
            zz, xx = np.ogrid[-q : q + 1, -q : q + 1]
            z0, x0 = max(0, cz - q), max(0, cx - q)
            d = (zz * zz + xx * xx <= q * q)[z0 - cz + q :, x0 - cx + q :]
            sl = bygd[z0 : cz + q + 1, x0 : cx + q + 1]
            sl |= d[: sl.shape[0], : sl.shape[1]]
    return bygd


def hent(a: argparse.Namespace, o: Oppsett, rot: Cache) -> list[Exception]:
    """Henter alt bygg og kontroller trenger. Gir feilene som ville stoppet byggingen."""
    grunn = Grunnlag.fra(o, rot)
    cg, keep, kilder = grunn.P[0], grunn.P[3], grunn.kilder
    grunn.kart(bare_hent=True)
    feil = []
    if Innhold.fra(o).liv.get("oppdrett"):
        log("Oppdrettsanlegg")
        feil += innhenting.alle([lambda: oppdrett.anlegg(kilder, grunn.R.omr.proj), lambda: lokaliteter(kilder)])
    g = grunn.grovt()
    ruter = [(g, *grunn.naer_grovt(g))]
    ruter += [(g, *grunn.naer(g)) for *_, g in grunn.ruter() if (upsample(keep, cg, g) > 0.01).any()]
    for nr, (g, detalj, grovt) in enumerate(ruter, 1):
        log(f"Høyder, dybder og bilder: rute {nr}/{len(ruter)}")
        feil += innhenting.rutenett(g, kilder, grunn.finn, detalj, near_grid(keep, g, cg, 300), grovt)
    return feil


def lokaliteter(kilder: Kildevalg) -> list:
    """Midtpunktene til alle registrerte oppdrettsanlegg. Bare kontrollen bruker dem."""
    return kilder.krev("oppdrett", lambda k: k.objekter("lokaliteter", kilder.sted, ("loknr",)))


def bygg(a: argparse.Namespace, oppsett: Oppsett, root: Cache) -> Path:
    """Bygger verdenen, eller bare rutene i --bare-ruter. Gir mappen den ligger i."""
    ut, prosesser, mc = oppsett.mappe("ut"), oppsett.prosesser, oppsett.versjon
    inn, grunn = Innhold.fra(oppsett), Grunnlag.fra(oppsett, root)
    R, kilder, finn, names, P = grunn.R, grunn.kilder, grunn.finn, grunn.names, grunn.P
    omr, S, PAD = R.omr, R.s, R.pad
    valg = Valg(kantdyp=BAKGRUNN_DYP * S, naboland=True, utsnitt=True)
    G = R.rutenett()
    W, H = G.W, G.H
    log(f"Verden: {W} x {H} blokker, {W // 512} x {H // 512} regioner")
    cg, dem50, _, keep, _, vekt, _ = P
    prove = "_prove" if a.bare_ruter else ""
    navn, tmp = oppsett.verdensmappe + prove, ut / (arbeidsmappe(oppsett) + prove)
    ferdig = ut / navn
    world = ut / f"{navn}.bygges"
    versjon = byggeversjon(oppsett, root.bilde.id if root.bilde else "")
    st = json.loads((tmp / "stat.json").read_text()) if (tmp / "stat.json").exists() else {}
    if st.get("versjon") != versjon:  # annen kode eller annet utsnitt: begynn på nytt
        shutil.rmtree(world, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)
        st = {"versjon": versjon, "ruter": {}}
    (world / "region").mkdir(parents=True, exist_ok=True)
    tmp.mkdir(exist_ok=True)
    stat = st["ruter"]
    for navn_, lag in st.get("kilder", {}).items():  # det de ferdige rutene er laget av, skal også krediteres
        kilder.brukt.setdefault(navn_, set()).update(lag)
    log(f"Versjon {versjon}, {len(stat)} ruter ferdige fra før")
    kart = grunn.kart()

    anlegg = []
    if inn.liv.get("oppdrett"):
        log("Oppdrettsanlegg")
        anlegg = oppdrett.anlegg(kilder, omr.proj)
        log(f"  {len(anlegg)} anlegg i bruk, med {sum(len(q.merder) for q in anlegg)} merder")

    def objekter(g, tak):
        """Alt av kartdata, hus, navn og egne rettelser i ett rutenett."""
        w, s, e, n = g.bounds
        o = Kartlag()
        o.pts = [q for q in names if w < q[0] < e and s < q[1] < n]
        punkt = kart.felt(o, g)
        tak, typ = koble(tak, punkt, o.poly.get("grunnflate", []))
        fjern = [p for fil in oppsett.data.get("rettelser", []) for p in rettelser(o, fil, omr.proj)]
        egne = o.poly.get("building", [])
        ok = [
            i
            for i, p in enumerate(tak)
            if not any(q.intersects(p) for q in fjern) and not any(q.intersects(p) for q in egne)
        ]
        o.poly["building"], o.hustype = egne + [tak[i] for i in ok], ["ukjent"] * len(egne) + [typ[i] for i in ok]
        return o

    ref = root.avledet / f"felles_{versjon}.pkl"
    if not ref.exists():  # felles terskler og bekker fra hele området, fire ganger så grovt
        log(f"Felles terskler på {4 * S:g} m")
        g = grunn.grovt()
        D, _r = inputs(g, kilder, finn, P, *grunn.naer_grovt(g))
        felles = Terskler()
        build(g, Kartlag(), D, None, None, cg, omr, valg, np.random.default_rng(1), felles)
        skriv_trygt(ref, pickle.dumps(felles.funnet))
        del D, felles
    terskler = Terskler(pickle.loads(ref.read_bytes()))

    tb = dict(ground=np.int16, water=np.int16, surf=np.uint8)
    ov = {
        k: np.lib.format.open_memmap(
            tmp / f"o_{k}.npy", mode="r+" if (tmp / f"o_{k}.npy").exists() else "w+", dtype=v, shape=(H // 2, W // 2)
        )
        for k, v in tb.items()
    }  # halv oppløsning til kart og liv
    ruter = list(grunn.ruter())
    for nr, (i, j, w, h, g) in enumerate(ruter, 1):
        key = f"{i}_{j}"
        if key in stat and all(
            (world / "region" / f"r.{x}.{z}.mca").exists() and (world / "region" / f"r.{x}.{z}.mca").stat().st_size == n
            for x, z, n in stat[key]["filer"]
        ):
            continue
        mk = upsample(keep, cg, g) > 0.01
        va = upsample(vekt, cg, g)
        core = np.s_[PAD : PAD + h, PAD : PAD + w]
        utelatt = a.bare_ruter and key not in a.bare_ruter
        if utelatt or not mk.any():
            for k, verdi in (("ground", omr.hav - BAKGRUNN_DYP), ("water", omr.hav), ("surf", B["gravel"])):
                ov[k][j * 256 : j * 256 + h // 2, i * 256 : i * 256 + w // 2] = verdi
            if not utelatt:
                stat[key] = dict(antall=[0, 0, 0], filer=[])
            continue
        log(f"=== Rute {key} ({nr}/{len(ruter)})")
        D, roofs = inputs(g, kilder, finn, P, *grunn.naer(g))
        o = objekter(g, roofs)
        L = build(g, o, D, None, None, cg, omr, valg, np.random.default_rng(1000 + i * 100 + j), terskler)
        objs, signs, lagene = samle_objekter(L), L.skilt, L.ferdig()
        for k in lagene:
            np.save(tmp / f"{k}.npy", lagene[k][core])
        for k in tb:
            ov[k][j * 256 : j * 256 + h // 2, i * 256 : i * 256 + w // 2] = lagene[k][core][::2, ::2]
        objs[:, 0] -= PAD
        objs[:, 2] -= PAD
        objs = objs[(objs[:, 0] >= 0) & (objs[:, 2] >= 0) & (objs[:, 0] < w) & (objs[:, 2] < h)]
        json.dump(
            [(q[0] - PAD, q[1], q[2] - PAD, *q[3:]) for q in signs if PAD <= q[0] < PAD + w and PAD <= q[2] < PAD + h],
            open(tmp / "signs.json", "w", encoding="utf8"),
        )
        nxr, nzr = w // 512, h // 512
        for f in tmp.glob("obj_*.npy"):
            f.unlink()
        lagre_objekter(tmp, objs, w)
        vc = va[core]
        jobs = [
            (str(tmp), str(world / "region"), x, z, mc.bunn_y, mc.topp_y, mc.data, i, j)
            for z in range(nzr)
            for x in range(nxr)
            if vc[z * 512 : z * 512 + 512 : 8, x * 512 : x * 512 + 512 : 8].max() > 0.02
        ]  # åpent hav lages av spillet
        lo, hi = int(lagene["ground"].min()), int(max(lagene["ground"].max(), objs[:, 1].max() if len(objs) else 0))
        assert lo > mc.bunn_y and hi < mc.topp_y, (lo, hi)
        m = objs[:, 3] == B["birch_log"]
        ntre = len(np.unique(objs[m, 0].astype(np.int64) << 20 | objs[m, 2]))
        hx = [
            g.cell(p.centroid.x, p.centroid.y) for p in o.poly["building"]
        ]  # én stamme per tre, og hus uten overlappen
        nhus = int(sum(PAD <= x < PAD + w and PAD <= z < PAD + h for x, z in hx))
        del L, lagene, objs, D
        with ProcessPoolExecutor(prosesser) as ex:
            list(ex.map(write_region, jobs))
        stat[key] = dict(
            antall=[ntre, nhus, len(json.load(open(tmp / "signs.json", encoding="utf8")))],
            filer=[
                (i + q[2], j + q[3], (world / "region" / f"r.{i + q[2]}.{j + q[3]}.mca").stat().st_size) for q in jobs
            ],
        )
        st["kilder"] = {k: sorted(v) for k, v in kilder.brukt.items()}
        (tmp / "stat.json").write_text(json.dumps(st))
        log(f"    {len(jobs)} regioner skrevet, y {lo}..{hi}")
        for v in ov.values():
            v.flush()
    (tmp / "stat.json").write_text(json.dumps(st))
    tall = [int(v) for v in np.sum([v["antall"] for v in stat.values()], axis=0)]
    log(f"Terrenget er ferdig: {tall[0]} trær, {tall[1]} hus, {tall[2]} skilt")
    if a.bare_terreng:
        return world
    ov["vekt"] = upsample(vekt, cg, Grid(R.x0, R.y1, W // 2, H // 2, 2 * S, omr.proj)) > 0.02
    av = grunnlag(oppsett, {"bare_ruter": a.bare_ruter} if a.bare_ruter else {}, root.bilde)
    sp = plassering.fullfor(omr, oppsett, inn, G, ov, names, world, tmp, tall, kart.ruter, brukte(kilder), av, anlegg)
    oversikt(
        omr,
        oppsett,
        inn.tekster,
        kilder,
        G,
        cg,
        dem50,
        ov,
        names,
        world,
        ut,
        tmp,
        ut / "kart" if a.bare_ruter else oppsett.mappe("nettkart"),
    )
    bytt_inn(world, ferdig, oppsett["bygging.overskriv"])
    stat.clear()
    (tmp / "stat.json").unlink()
    log(f"Ferdig: {ferdig}. Du starter ved {sp}")
    return ferdig
