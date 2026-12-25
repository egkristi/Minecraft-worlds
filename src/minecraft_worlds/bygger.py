# SPDX-License-Identifier: Apache-2.0
"""Henter det en verden trenger, og bygger den: i ett stykke når den får plass i minnet, og ellers i ruter.

Det er det samme programmet for en øy, en kommune og flere øyer i én ramme. steder/ sier hva som er med, motor/ bygger
landskapet, og liv/ setter ut dyr og båter når verdenen har det.
"""

import argparse
import json
import os
import pickle
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .gjenopptak import Halvferdig
from .kart.bilder import panorama, preview
from .kart.oversikt import oversikt
from .kilder import innhenting, oppdrett
from .kilder.cache import Cache, IPlanen
from .kilder.kart import Kart
from .kilder.lager import skriv_trygt
from .kilder.oyeblikksbilde import avtrykk_av_kildene
from .konfigurasjon import Konfigurasjonsfeil, Oppsett
from .kreditering import brukte, kilder_txt
from .liv import plassering
from .liv.definisjon import Innhold
from .logg import log
from .manifest import grunnlag, kildehash, manifest
from .minecraft import flate
from .minecraft.blokker import B
from .minecraft.niva import kanthoyde, level_dat
from .minecraft.region import lagre_objekter, write_region
from .motor import ruter as R
from .motor.bygg import samle_objekter
from .motor.rangering import Terskler
from .motor.rutenett import Grid, til_lokal, upsample
from .motor.vegetasjon import SLAG
from .steder import Sted, finn, lokaliteter
from .steder.sted import SPISS_M, kommuner_som_mangler
from .utmappe import bytt_inn

TERRENG = (  # koden som avgjør terrenget
    "motor",
    "minecraft",
    "kilder",
    "landprofiler",
    "steder",
    "konfigurasjon/definisjon.py",
    "utsnitt.py",
    "bygger.py",
)
MED_LIV = ("liv", "batruter", "reisemal", "tekster", "kart")  # har verdenen noe av dette, får den datapakke og reisebok
HALVE = {"ground": np.int16, "water": np.int16, "surf": np.uint8}  # lagene som finnes for hele verdenen


@dataclass
class Terreng:
    """En verden med ferdige regionfiler, men uten resten."""

    verden: Path
    arbeid: Path
    lag: dict[str, np.ndarray]  # ground, water og surf
    steg: int  # blokker mellom hver verdi i lagene
    objekter: np.ndarray | None  # enkeltblokkene, når alt er bygget i ett stykke
    antall: list[int]  # trær, hus og skilt
    regioner: dict[str, str]  # regionfilene, med avtrykk av innholdet
    kart: Kart
    bunn: int
    topp: int
    utvidet: bool  # høyere enn det som er vanlig i versjonen


def har_liv(o: Oppsett) -> bool:
    """Skal verdenen ha datapakke, reisebok og kart, i tillegg til landskapet?"""
    return o["utsnitt.type"] == "ramme" or any(k in o.data for k in MED_LIV)


def finn_stedet(a: argparse.Namespace, o: Oppsett, rot: Cache) -> Sted:
    return finn(o, rot, a.utsnitt, a.naboland)


def hent(a: argparse.Namespace, o: Oppsett, rot: Cache) -> list[Exception]:
    """Henter alt bygg og kontroller trenger. Gir feilene som ville stoppet byggingen."""
    sted = finn_stedet(a, o, rot)
    kilder, deling = sted.kilder, sted.deling
    sted.kart(bare_hent=True)
    if not a.utsnitt:
        _se_etter_kommuner(sted, rot)
    feil = []
    if Innhold.fra(o).liv.get("oppdrett") and not a.utsnitt:
        log("Oppdrettsanlegg")
        feil += innhenting.alle([lambda: oppdrett.anlegg(kilder, sted.omr.proj), lambda: lokaliteter(kilder)])
    alle: list[tuple[Grid, bool]] = [(sted.G, False)]
    if deling:
        alle = [(deling.grovt(), True), *((r.g, False) for r in deling.ruter() if not sted.tomt(r.g))]
    for nr, (g, felles) in enumerate(alle, 1):
        log(f"Høyder, dybder og bilder{f': rute {nr}/{len(alle)}' if deling else ''}")
        n = sted.naer(g, felles)
        feil += innhenting.rutenett(g, kilder, sted.finn, n.detalj, n.bilde, n.grovt, sted.G)
    return feil


def _se_etter_kommuner(sted: Sted, rot: Cache) -> None:
    """Sier fra når listen over kommuner er for kort. Grensene er ikke en del av kartdataene verdenen bygges av."""
    brukt, feilet = dict(rot.brukt), dict(rot.feilet)
    try:
        if mangler := kommuner_som_mangler(sted):
            hvem = f"Kommune {mangler[0]}" if len(mangler) == 1 else f"Kommunene {', '.join(mangler)}"
            log(f"OBS: {hvem} har land her, men står ikke i kommuner. Der ville veier, hus og vann manglet.")
    except (RuntimeError, IPlanen) as ex:
        log(f"Så ikke etter om noen kommuner mangler: {ex}")
    rot.brukt, rot.feilet = brukt, feilet


def verdensnavn(a: argparse.Namespace, o: Oppsett) -> str:
    """Navnet på mappen i ut."""
    return o.verdensmappe + ("_utsnitt" if a.utsnitt else "") + ("_prove" if getattr(a, "bare_ruter", None) else "")


def byggeversjon(o: Oppsett, kartdata: str = "", linjen: tuple = ()) -> str:
    """Alt som avgjør terrenget. Ferdige ruter og felles terskler brukes bare om igjen når dette er likt.

    kartdata er øyeblikksbildet det bygges av, og linjen er det som er valgt på kommandolinjen."""
    filer = [*o["geologi"].get("soner", []), *o["geologi"].get("funn", []), *o.data.get("rettelser", [])]
    if "polygon" in o["utsnitt"]:
        filer.append(o["utsnitt.polygon"])
    egne = [Path(p).read_text(encoding="utf8") for p in filer]
    oyer = [o.andre(n)["utsnitt"] for n in o["utsnitt"].get("full_detalj", {}).get("oyer", [])]
    bygging = o["bygging.meter_per_blokk"], o["bygging.fro"], o["bygging"].get("ruter")
    sted = o["utsnitt"], oyer, bygging, o["minecraft"].get("havniva_y"), o["geologi.standard"], o.data.get("kommuner")
    regnemaate = np.__version__, os.environ.get("NPY_DISABLE_CPU_FEATURES")
    param = sted, o.data.get("landskap"), egne, o["lag"], avtrykk_av_kildene(o), o.versjon, regnemaate, kartdata, linjen
    return kildehash(TERRENG, param)


def bygg(a: argparse.Namespace, o: Oppsett, rot: Cache) -> tuple[Path, Grid]:
    """Bygger stedet, eller bare en del av det. Gir mappen med verdenen, og rutenettet den ligger i."""
    sted = finn_stedet(a, o, rot)
    G, deling = sted.G, sted.deling
    log(f"Verden: {G.W} x {G.H} blokker, {G.W // 512} x {G.H // 512} regioner, 1:{G.s:g}")
    if not deling and (a.bare_ruter or a.bare_terreng):
        raise Konfigurasjonsfeil(f"{o['navn']} får plass i én rute, og bygges i ett stykke.")
    navn, ut = verdensnavn(a, o), o.mappe("ut")
    ut.mkdir(parents=True, exist_ok=True)
    halv = None
    if deling:
        endelse = navn.removeprefix(o.verdensmappe)
        versjon = byggeversjon(o, rot.bilde.id if rot.bilde else "", (a.utsnitt, bool(a.naboland)))
        halv = Halvferdig(ut / f"{navn}.bygges", ut / (o.arbeidsmappe + endelse), versjon)
        t = _i_ruter(sted, deling, halv, a.bare_ruter, rot.avledet / f"felles_{versjon}.pkl")
        if a.bare_terreng:
            return t.verden, G
        arbeid = None
    else:
        arbeid = Path(tempfile.mkdtemp(prefix="_bygg_", dir=ut))  # egen mappe per bygg
        t = _i_ett(sted, arbeid, arbeid / navn)
    linjen = {k: getattr(a, k) for k in ("utsnitt", "naboland", "spawn", "bare_ruter")}
    av = grunnlag(o, {k: v for k, v in linjen.items() if v}, rot.bilde)
    ferdig = ut / navn
    if har_liv(o) and not a.utsnitt:
        start = _med_liv(a, sted, t, av, halv is not None)
    else:
        start = _uten_liv(a, sted, t, av, ut / navn)
    bytt_inn(t.verden, ferdig, o["bygging.overskriv"])
    if halv:
        halv.slutt()
    if arbeid:
        shutil.rmtree(arbeid, ignore_errors=True)
    if not deling:
        zf = shutil.make_archive(str(ferdig), "zip", ut, navn)
        log(f"  {os.path.getsize(zf) / 1e6:.0f} MB zip")
    if a.saves:
        _til_minecraft(ferdig, a.saves)
    log(f"Ferdig: {ferdig}. Du starter ved x={start[0]} y={start[1]} z={start[2]}.")
    return ferdig, G


# ---------------------------------------------------------------- terrenget
def _i_ett(sted: Sted, arbeid: Path, verden: Path) -> Terreng:
    """Bygger alt på én gang."""
    o, G = sted.o, sted.G
    kart = sted.kart()
    D, tak = sted.data(G)
    lag = sted.objekter(kart, G, tak)
    L = sted.bygg(G, lag, D, np.random.default_rng(o["bygging.fro"]), None)
    if not L.land.any():
        sys.exit(f"Stopper: det er ikke noe land i utsnittet for {sted.omr.navn}.")
    objekter = samle_objekter(L)
    lav, hoy = int(L.ground.min()), max(int(L.ground.max()), int(objekter[:, 1].max()) if len(objekter) else 0)
    bunn, topp, utvidet = _byggehoyde(o, lav, hoy)
    (verden / "region").mkdir(parents=True)
    lagene = L.ferdig()
    objekter = objekter[(objekter[:, 0] >= 0) & (objekter[:, 2] >= 0) & (objekter[:, 0] < G.W) & (objekter[:, 2] < G.H)]
    regioner = [(x, z) for z in range(G.H // 512) for x in range(G.W // 512)]
    skrevet = _skriv(arbeid, verden, lagene, objekter, L.skilt, regioner, (0, 0), (bunn, topp), o)
    antall = [_stammer(objekter), len(L.bygde_hus), len(L.skilt)]
    return Terreng(verden, arbeid, lagene, 1, objekter, antall, skrevet, kart, bunn, topp, utvidet)


def _i_ruter(sted: Sted, deling: R.Deling, halv: Halvferdig, bare: list[str] | None, felles: Path) -> Terreng:
    """Bygger én rute om gangen. bare er navnene på rutene som skal med i et prøvebygg. Resten blir åpent hav."""
    o, G, omr, fro = sted.o, sted.G, sted.omr, sted.o["bygging.fro"]
    for navn, ga in halv.kilder.items():  # det de ferdige rutene er laget av, skal også krediteres
        sted.kilder.brukt.setdefault(navn, set()).update(ga)
    log(f"Versjon {halv.st['versjon']}, {len(halv.ruter)} ruter ferdige fra før")
    kart = sted.kart()
    if not felles.exists():
        g = deling.grovt()
        log(f"Felles terskler på {g.s:g} m")
        skriv_trygt(felles, pickle.dumps(R.felles(sted.bygg, g, sted.data(g, felles=True)[0], fro)))
    faste = pickle.loads(felles.read_bytes())
    bunn, topp, utvidet = o.versjon.bunn_y, o.versjon.topp_y, False
    if not sted.fast_hoyde:
        bunn, topp, utvidet = _byggehoyde(o, bunn + 2, omr.hav + round((faste["hoyest_m"] + SPISS_M) / G.s))
    terskler = Terskler(faste)
    hele: dict[str, np.ndarray] = {}
    for k, slag in HALVE.items():
        fil = halv.arbeid / f"o_{k}.npy"
        hele[k] = np.lib.format.open_memmap(
            fil, mode="r+" if fil.exists() else "w+", dtype=slag, shape=(G.H // 2, G.W // 2)
        )
    alle = list(deling.ruter())
    for nr, r in enumerate(alle, 1):
        if halv.ferdig(r):
            continue
        utelatt = bare is not None and r.navn not in bare
        if utelatt or sted.tomt(r.g):
            for k, tomt in (("ground", omr.hav - sted.havbunn), ("water", omr.hav), ("surf", int(B["gravel"]))):
                hele[k][r.halv] = tomt
            if not utelatt:
                halv.merk(r, [0, 0, 0], {}, sted.kilder.brukt)
            continue
        log(f"=== Rute {r.navn} ({nr}/{len(alle)})")
        D, tak = sted.data(r.g)
        vekt = D["vekt"][r.kjerne]
        lag = sted.objekter(kart, r.g, tak)
        L = sted.bygg(r.g, lag, D, R.tilfeldig(fro, r), terskler)
        lagene, objekter, skilt = R.klipp(L, r, samle_objekter(L))
        for k in HALVE:
            hele[k][r.halv] = lagene[k][::2, ::2]
        lav, hoy = int(L.ground.min()), max(int(L.ground.max()), int(objekter[:, 1].max()) if len(objekter) else 0)
        if lav <= bunn or hoy >= topp:
            raise RuntimeError(
                f"Rute {r.navn} går fra y {lav} til {hoy}, og får ikke plass mellom {bunn} og {topp}. Senk minecraft.havniva_y, "
                "bruk flere meter per blokk, eller demp toppene med landskap.demp_topper."
            )
        regioner = [
            (x, z)
            for z in range(r.h // 512)
            for x in range(r.w // 512)
            if sted.skrives(vekt[z * 512 : z * 512 + 512, x * 512 : x * 512 + 512])
        ]
        midten = [lag.poly["building"][k].centroid for k in L.bygde_hus]
        hus = sum(bool(r.inne(*r.g.cell(p.x, p.y))) for p in midten)
        del L, D
        skrevet = _skriv(halv.arbeid, halv.verden, lagene, objekter, skilt, regioner, (r.i, r.j), (bunn, topp), o)
        for v in hele.values():
            v.flush()  # type: ignore[attr-defined]
        halv.merk(r, [_stammer(objekter), hus, len(skilt)], skrevet, sted.kilder.brukt)
        log(f"    {len(regioner)} regioner skrevet, y {lav}..{hoy}")
    halv.lagre()
    antall = halv.antall
    log(f"Terrenget er ferdig: {antall[0]} trær, {antall[1]} hus, {antall[2]} skilt")
    return Terreng(halv.verden, halv.arbeid, hele, 2, None, antall, halv.regioner, kart, bunn, topp, utvidet)


def _byggehoyde(o: Oppsett, lav: int, hoy: int) -> tuple[int, int, bool]:
    """(laveste blokk, første over byggehøyden, om den er utvidet) for en verden fra lav til hoy."""
    bunn, topp = o.versjon.bunn_y, o.versjon.topp_y
    utvidet = lav < bunn + 2 or hoy > topp - 4
    if utvidet:
        bunn, topp = min(bunn, (lav - 4) // 16 * 16), min(2032, max(topp, (hoy + 48) // 16 * 16 + 16))
    hva = f"utvidet byggehøyde {bunn}..{topp} (spill i {o.versjon.navn})" if utvidet else "vanlig byggehøyde"
    log(f"Høyder i spillet: y {lav} til {hoy}, {hva}")
    return bunn, topp, utvidet


def _stammer(objekter: np.ndarray) -> int:
    """Antall trær. Hvert tre har én stamme."""
    m = np.isin(objekter[:, 3], [B[stamme] for stamme, _ in SLAG.values()])
    return len(np.unique(objekter[m, 0].astype(np.int64) << 20 | objekter[m, 2]))


def _skriv(arbeid: Path, verden: Path, lagene, objekter, skilt, regioner, fra, hoyder, o: Oppsett) -> dict[str, str]:
    """Skriver regionfilene, og gir navnene med avtrykk av innholdet. regioner og blokker regnes fra regionen fra, og hoyder er laveste og høyeste y."""
    for k, v in lagene.items():
        np.save(arbeid / f"{k}.npy", v)
    (arbeid / "signs.json").write_text(json.dumps(skilt), encoding="utf8")
    for f in arbeid.glob("obj_*.npy"):
        f.unlink()
    lagre_objekter(arbeid, objekter, lagene["ground"].shape[1])
    jobber = [(str(arbeid), str(verden / "region"), x, z, *hoyder, o.versjon.data, *fra) for x, z in regioner]
    with ProcessPoolExecutor(o.prosesser) as ex:
        ut = {}
        for i, (x, z, avtrykk) in enumerate(ex.map(write_region, jobber), 1):
            ut[f"r.{x}.{z}.mca"] = avtrykk
            if i % 25 == 0:
                log(f"  {i}/{len(jobber)} regioner")
    return ut


# ---------------------------------------------------------------- resten av verdenen
def _med_liv(a: argparse.Namespace, sted: Sted, t: Terreng, av: dict, i_ruter: bool) -> tuple[int, int, int]:
    """Dyr, båter, reisebok, kart og level.dat. Gir startpunktet."""
    o, G, omr, inn = sted.o, sted.G, sted.omr, Innhold.fra(sted.o)
    ut = o.mappe("ut")
    arbeid = ut / (o.arbeidsmappe + ("_prove" if a.bare_ruter else ""))  # kontrollen leser herfra etterpå
    arbeid.mkdir(exist_ok=True)
    halve = {k: v[:: 2 // t.steg, :: 2 // t.steg] for k, v in t.lag.items() if k in HALVE}
    halve["vekt"] = upsample(sted.havdyp, sted.cg, Grid(G.w, G.n, G.W // 2, G.H // 2, 2 * G.s, omr.proj)) > 0.02
    anlegg = []
    if inn.liv.get("oppdrett"):
        log("Oppdrettsanlegg")
        alle = oppdrett.anlegg(sted.kilder, omr.proj)
        anlegg = [q for q in alle if sted.ved_landet([np.mean(q.merder, axis=0)])]
        if borte := [q.navn for q in alle if q not in anlegg]:
            log(f"  utelatt, for landet ved siden av er ikke med: {', '.join(borte)}")
        log(f"  {len(anlegg)} anlegg i bruk, med {sum(len(q.merder) for q in anlegg)} merder")
    fra = tuple(map(float, reversed(a.spawn.split(",")))) if a.spawn else sted.start
    start = plassering.fullfor(sted, inn, halve, t, fra, arbeid, brukte(sted.kilder), av, anlegg)
    kartmappe = ut / "kart" if a.bare_ruter else o.mappe("nettkart")
    oversikt(
        omr, o, inn.tekster, sted.kilder, G, sted.cg, sted.hoyder, halve, sted.navn, t.verden, ut, arbeid, kartmappe
    )
    return start


def _uten_liv(a: argparse.Namespace, sted: Sted, t: Terreng, av: dict, bilder: Path) -> tuple[int, int, int]:
    """level.dat, bilder og kildeliste for en verden med bare landskap. Gir startpunktet."""
    o, G, omr, lag = sted.o, sted.G, sted.omr, t.lag
    lon, lat = map(float, reversed(a.spawn.split(","))) if a.spawn else sted.start
    cx, cz = (int(v) // t.steg for v in G.cell(*til_lokal(omr.proj).transform(lon, lat)))
    z, x = np.nonzero((lag["water"] <= lag["ground"]) & (lag["surf"] != B["cobblestone"]))
    nr = np.argmin((z - cz) ** 2 + (x - cx) ** 2)
    sx, sz = int(x[nr]) * t.steg, int(z[nr]) * t.steg
    sy = _overst(t, sx, sz) + 1
    navn = f"{omr.navn} 1:{G.s:g}"
    level_dat(t.verden, navn, (sx, sy, sz), t.bunn, t.topp, sted.havbunn, G.W, G.H, t.utvidet, hav=omr.hav, versjon=o.versjon, utenfor=(sted.valg.utenfor, kanthoyde(lag["ground"])))  # fmt: skip
    antall = dict(zip(("trær", "hus", "skilt"), t.antall))
    manifest(t.verden, omr, G, (sx, sy, sz), o, brukte(sted.kilder), {"antall": antall, "regioner": t.regioner}, av)
    objekter = t.objekter if t.objekter is not None else np.zeros((0, 4), np.int32)
    bilde = preview(lag, objekter, bilder.with_name(f"{bilder.name}_kart.png"))
    q = min(bilde.size)
    midt = [(v - q) // 2 for v in bilde.size] + [(v + q) // 2 for v in bilde.size]
    bilde.crop(midt).resize((64, 64)).save(t.verden / "icon.png")
    if a.panorama:
        ox, oz, oy, lx, lz, ly = map(float, a.panorama.split(","))
        H, W = lag["ground"].shape
        fil = bilder.with_name(f"{bilder.name}_panorama.jpg")
        s = t.steg
        panorama(np.maximum(lag["ground"], lag["water"]) / s, np.asarray(bilde), fil, (ox * W, oz * H, oy / s), (lx * W, lz * H, ly / s), omr.hav / s)  # fmt: skip
    ingress = f"{navn}. {G.W} x {G.H} blokker. Nord er opp (negativ Z)."
    (t.verden / "KILDER.txt").write_text(kilder_txt(ingress, sted.kilder), encoding="utf8")
    return sx, sy, sz


def _overst(t: Terreng, x: int, z: int) -> int:
    """Den øverste blokken i en kolonne."""
    if t.objekter is not None:
        o = t.objekter
        kolonne = o[(o[:, 0] == x) & (o[:, 2] == z), 1]
        return max(int(t.lag["ground"][z, x]), int(kolonne.max()) if len(kolonne) else -999)
    f = flate.les(t.verden / "region" / f"r.{x >> 9}.{z >> 9}.mca")
    y0, blokker = f.chunker[(z >> 4) & 31, (x >> 4) & 31]
    return y0 + int(np.flatnonzero(blokker[:, z & 15, x & 15] != B["air"])[-1])


def _til_minecraft(verden: Path, valg: str) -> None:
    """Kopierer verdenen til mappen Minecraft leser fra."""
    d = Path(os.environ.get("APPDATA", Path.home())) / ".minecraft/saves" if valg == "auto" else Path(valg)
    if sys.platform == "darwin" and valg == "auto":
        d = Path.home() / "Library/Application Support/minecraft/saves"
    t = d / verden.name
    if t.exists():
        log(f"{t} finnes fra før og blir ikke overskrevet.")
    elif not d.exists():
        log(f"Fant ikke {d}.")
    else:
        shutil.copytree(verden, t)
        log(f"Lagt i {t}")
