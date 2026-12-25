# SPDX-License-Identifier: Apache-2.0
"""Måler en ferdig verden mot uavhengige kartdata, og skriver en rapport i docs/kvalitet/.

    minecraft-worlds kontroller <verden>

Alt om blokkene leses fra de ferdige regionfilene. Høydepunktene og kystlinja i N50 er ikke brukt til å bygge verdenen, så
de er en ekte kontroll. Båtene i rute følges steg for steg, slik kommandoene i den ferdige datapakken flytter dem.
"""

import argparse
import math
import time
from collections import Counter
from dataclasses import dataclass, field

import numpy as np
from scipy.spatial import cKDTree

from ..konfigurasjon import Oppsett
from ..liv import modeller
from ..liv.definisjon import Innhold
from ..liv.seilas import seilas, skrog
from ..manifest import kildene
from ..motor.kontrakt import LAG
from ..motor.rutenett import Grid, near_grid, til_lokal, upsample
from ..steder import lokaliteter
from ..valg import legg_til, oppsett_fra
from . import avvik, bygninger, dekning, dyr, sjoen, terreng, vannlop, veier
from .avvik import Avvik, tabell
from .ferdig import Ferdig, les
from .maaling import BORTE, I_HUS, I_TRE, I_VANN

KANT = 8  # blokker langs kanten av verdenen som ikke måles
NAER_KAI = 50  # meter fra båten til kaia den legger til ved


@dataclass
class Rad:
    """Én linje i rapporten. feil er det som ikke skal kunne skje, og som stopper en publisering."""

    kontroll: str
    omfang: str
    resultat: str
    feil: list[str] = field(default_factory=list)
    avvik: list[Avvik] = field(default_factory=list)


def tall(v: float, desimaler: int = 0) -> str:
    """1234.5 blir 1 234,5."""
    return f"{v:,.{desimaler}f}".replace(",", " ").replace(".", ",")


def andel(v: float, desimaler: int = 1) -> str:
    return "–" if math.isnan(v) else f"{tall(100 * v, desimaler)} %"


def _innenfor(f: Ferdig, a: np.ndarray) -> np.ndarray:
    """Hvilke punkter (x, z, …) som er i den delen av verdenen som er bygd som den er."""
    inne = (a[:, 0] > KANT) & (a[:, 1] > KANT) & (a[:, 0] < f.G.W - KANT) & (a[:, 1] < f.G.H - KANT)
    return inne & (f.i_oversikten(f.sted.vekt, a[:, 0], a[:, 1]) > 0.98)


# ---------------------------------------------------------------- terreng og vann
def _filene(f: Ferdig) -> Rad:
    """Filene som ligger der, mot listen byggingen skrev i verden.json."""
    finnes = {f"r.{d.rx}.{d.rz}.mca": d for d in f.deler}
    galt = [f"{n} {d.galt}" for n, d in finnes.items() if d.galt]
    ventet = f.manifest.get("regioner")
    if ventet is None:
        svar = "verden.json sier ikke hvilke filer som skal være der, så manglende filer oppdages ikke"
        return Rad("Regionfiler", f"{tall(len(finnes))} filer", ", ".join([*galt, svar]), galt)
    galt += [f"{n} mangler" for n in sorted(ventet.keys() - finnes.keys())]
    alle = {p.name for p in (f.verden / "region").glob("*.mca")}
    galt += [f"{n} skulle ikke vært der" for n in sorted(alle - ventet.keys())]
    galt += [f"{n} er endret" for n, d in finnes.items() if not d.galt and d.avtrykk != ventet.get(n, d.avtrykk)]
    return Rad("Regionfiler", f"{tall(len(ventet))} filer", _kort(galt) or "alle er der, hele og uendret", galt)


def _kort(feil: list[str], maks: int = 5) -> str:
    return ", ".join(feil[:maks]) + (f" og {len(feil) - maks} til" if len(feil) > maks else "")


def _terreng(f: Ferdig) -> list[Rad]:
    ut, s = [_filene(f)], f.G.s
    if f.n50:
        hp = f.n50.hoyder
        demp = f.o.data.get("landskap", {}).get("demp_topper")
        hp = hp[_innenfor(f, hp) & (hp[:, 2] < (demp["over_moh"] if demp else np.inf))]
        av = terreng.hoydeavvik(f.bakke, hp, f.hav, s)
        fint = f.i_oversikten(f.sted.detalj, hp[:, 0], hp[:, 1]) > 0
        for navn, m in (("1 m", fint), ("4 m", ~fint)):
            if m.any():
                ut.append(Rad(f"Høyde, lest i {navn}", f"{tall(int(m.sum()))} høydepunkter", f"median {tall(np.median(av[m]), 1)} m, 95 % innenfor {tall(np.percentile(av[m], 95), 1)} m"))  # fmt: skip
        ky = f.n50.kyst
        ky = ky[_innenfor(f, ky)][::3]
        if len(ky):
            a = f.til_land(ky[:, 0], ky[:, 1])
            ut.append(Rad("Kystlinje", f"{tall(len(ky))} punkter", f"median {tall(np.median(a))} m, 95 % innenfor {tall(np.percentile(a, 95))} m"))  # fmt: skip
    deling = f.sted.deling
    if not deling:
        return ut
    for hvor, med in (("på land", ~f.sjo), ("i sjøbunnen", f.sjo)):
        for retning, akse in (("nord–sør", 1), ("øst–vest", 0)):
            q = terreng.skjoter(f.bakke, med, deling.regioner * 256, akse)
            if q.antall:
                ut.append(Rad(f"Skjøter som går {retning}, {hvor}", f"{q.antall} skjøter", f"høydesprang {tall(q.paa, 2)} blokker, mot {tall(q.ved, 2)} like ved"))  # fmt: skip
    return ut


def _bunnen(bakke: np.ndarray, x: int, z: int, r: int = 4) -> int:
    """Det laveste terrenget like ved. Streken i kartet kan slutte et stykke oppe på kanten av det bekken har gravd ut."""
    return int(bakke[max(0, z - r) : z + r + 1, max(0, x - r) : x + r + 1].min())


def _kartlagte_bekker(kart, G: Grid) -> list[np.ndarray]:
    """(x, z) langs hver bekk i kartet, i blokker. Det som er utenfor kanten, er ikke med, for der er det ingen høyder."""
    linjer = [
        np.stack(G.cell(*np.array(l.coords)[:, :2].T), 1) for l, t in kart.line if t.get("waterway") == "kartlagt"
    ]
    linjer = [p[((p >= 0) & (p < (G.W, G.H))).all(1)] for p in linjer]
    return [p for p in linjer if len(p) > 1]


def _vann(f: Ferdig) -> list[Rad]:
    from rasterio.features import rasterize
    from rasterio.transform import from_origin

    G, ut = f.G, []
    slutter = None
    if f.sted.omr.regler.bekker == "kart":
        slutter = vannlop.ender_i_kartet(
            _kartlagte_bekker(f.kart, G), lambda x, z: _bunnen(f.bakke, int(x) // 2, int(z) // 2)
        )
    v = vannlop.folg({(d.rx, d.rz): d.bekker for d in f.deler}, G.W // 512, G.H // 512, slutter=slutter)
    if v.celler:
        km = lambda n: f"{tall(n * G.s / 1000)} km"
        i_vann = sum(e[3] for e in v.ender)
        ut.append(
            Rad(
                "Bekker og elver",
                km(v.celler),
                f"{andel(v.nedover / v.celler)} renner ned til havet eller ut av kartet. {andel(v.en_opp / v.celler)} må opp én "
                f"blokk, og {andel(v.mer_opp / v.celler)} mer enn det, det meste {v.verst[0]} blokker ved x={v.verst[1]} z={v.verst[2]}",
            )
        )
        lengst = f". Det lengste slutter ved x={v.ender[0][1]} z={v.ender[0][2]}" if v.ender else ""
        ut.append(Rad("Bekker som stopper", f"{tall(len(v.ender))} vannløp", f"{andel(v.stopper / v.celler)} av lengden når ikke havet. {i_vann} av dem ender i et vann uten utløp{lengst}", avvik=[Avvik("bekk", x, z, f"{tall(n * G.s)} m bekk når ikke havet") for n, x, z, _ in v.ender]))  # fmt: skip
        if v.i_kartet:
            ut.append(Rad("Bekker som slutter i kartet", f"{tall(len(v.i_kartet))} vannløp", f"{andel(sum(e[0] for e in v.i_kartet) / v.celler)} av lengden når ikke havet, men slutter der bekken gjør det i kartet. Der går den som regel i rør"))  # fmt: skip
    flater = [p for k in ("innsjo", "elv", "water") for p in f.kart.poly.get(k, [])]
    kart = np.zeros(f.vann.shape, np.uint8)
    if flater:
        kart = rasterize(flater, f.vann.shape, transform=from_origin(G.w, G.n, 2 * G.s, 2 * G.s), all_touched=True, dtype="uint8")  # fmt: skip
        u = terreng.ukjente_vann(f.vann, kart, f.hav, G.s)
        svar = "alle finnes i kartet"
        if u:
            svar = f"{tall(sum(q[0] for q in u) / 1e6, 2)} km² til sammen. Det største er {tall(u[0][0] / 1e4, 1)} hektar, ved x={u[0][1]} z={u[0][2]}"  # fmt: skip
        borte = [Avvik("vann", x, z, f"{tall(m2 / 1e4, 1)} hektar") for m2, x, z in u]
        ut.append(
            Rad(f"Vann over {tall(terreng.VANN_M2)} m² som ikke er i kartet", f"{len(u)} vann", svar, avvik=borte)
        )
    return ut


# ---------------------------------------------------------------- hus, veier og trær
def _hus(f: Ferdig) -> list[Rad]:
    s, ut = f.G.s, []
    kolonner = np.concatenate([d.hus for d in f.deler]) if f.deler else np.zeros((0, 3), np.int32)
    hus = bygninger.finn(kolonner[:, :2])
    if f.kart.hus:
        p = np.array([f.G.cell(h[0], h[1]) for h in f.kart.hus], float)
        p = p[_innenfor(f, p)]
        a = bygninger.avstander(p, hus, s)
        ut.append(Rad("Registrerte bygninger", f"{tall(len(p))} punkter", f"{andel((a <= bygninger.TREFF_M).mean())} har et hus innen {bygninger.TREFF_M} m, og {andel((a == 0).mean())} ligger inne i huset. {(a > bygninger.TREFF_M).sum()} mangler hus", avvik=[Avvik("hus_mangler", x, z, f"Det nærmeste huset er {tall(m)} m unna" if m < 1e4 else "Ingen hus i nærheten") for (x, z), m in zip(p, a) if m > bygninger.TREFF_M]))  # fmt: skip
    if hus.antall:
        i_vann = np.flatnonzero(bygninger.i_vann(hus, kolonner[:, 2]))
        n = len(i_vann)
        midt = [hus.xz[hus.nr == k].mean(0) for k in i_vann]
        ut.append(
            Rad(
                "Hus som står i vann",
                f"{tall(hus.antall)} hus",
                f"{tall(n)} har ferskvann på alle kanter",
                avvik=[Avvik("hus_i_vann", x, z, "Ferskvann på alle kanter") for x, z in midt],
            )
        )
    if f.n50 and (flater := [p for p in f.n50.bygninger if _innenfor(f, np.array([[p.centroid.x, p.centroid.y]]))[0]]):
        r = bygninger.mot_flater(flater, hus, s)
        m2 = [p.area * s * s for p in flater]
        godt = np.nan_to_num(r.forhold, nan=0)
        galt = [Avvik("hus_storrelse", p.centroid.x, p.centroid.y, f"Huset er {andel(q, 0)} av grunnflaten på {tall(m)} m²" if q else f"Ingen hus på en grunnflate på {tall(m)} m²") for p, q, m in zip(flater, godt, m2) if not 0.5 < q < 2]  # fmt: skip
        ut.append(Rad("Størrelsen på store bygninger", f"{len(flater)} grunnflater fra {tall(min(m2))} m²", f"{andel((r.dekket > 0).mean())} har et hus på flaten. Huset dekker {andel(float(np.median(r.dekket)), 0)} av den, regnet som median. {andel(((godt > 0.5) & (godt < 2)).mean(), 0)} har et hus mellom halvparten og det dobbelte av riktig størrelse", avvik=galt))  # fmt: skip
        v = r.vinkel[np.isfinite(r.vinkel)]
        if len(v):
            ut.append(Rad("Retningen på store bygninger", f"{len(v)} avlange", f"median {tall(np.median(v))}° feil, og {andel((v < 15).mean(), 0)} er innenfor 15°"))  # fmt: skip
    return ut


AARSAK = {I_VANN: "vann", I_HUS: "hus", I_TRE: "trær", BORTE: "annet"}


def _veier(f: Ferdig) -> list[Rad]:
    ut = []
    for navn, slag, p, y in zip(("Bilveier", "Stier"), ("vei", "sti"), f.veipunkter, f.veisvar):
        if not len(p.xz):
            continue
        v = veier.svar(p, y[:, 0], y[:, 1])
        hull = ", ".join(f"{tall(n)} av {AARSAK[k]}" for k, n in v.brudd.items() if n)
        lengst = f". Det lengste er {tall(v.verst[0] * f.G.s)} m, ved x={v.verst[1]} z={v.verst[2]}"
        ut.append(Rad(navn, f"{tall(v.km)} km", f"{andel(v.hel)} av lengden er vei. {tall(sum(v.brudd.values()))} brudd{': ' + hull + lengst if hull else ''}", avvik=[Avvik(slag, x, z, f"{tall(n * f.G.s)} m uten vei" + (f". Der er det {AARSAK[h]}" if h != BORTE else "")) for n, x, z, h in v.hull.tolist()]))  # fmt: skip
        ut.append(Rad(f"{navn}, stigning", f"over {veier.STIGNING_M} m", f"{andel(v.bratt)} er brattere enn {andel(veier.BRATT, 0)}. {v.trinn} steder går veien mer enn én blokk opp eller ned på én blokk"))  # fmt: skip
        if v.broer:
            ende = f". Der de møter veien, er {andel((v.ende <= 1).mean(), 0)} av endene innenfor én blokk, og det verste spranget er {v.ende.max()}" if len(v.ende) else ""  # fmt: skip
            ut.append(
                Rad(
                    f"{navn}, broer",
                    f"{v.broer} broer",
                    f"{v.hele_broer} har dekke over alt vannet{ende}",
                    avvik=[Avvik("bro", x, z, "Mangler dekke over vannet") for x, z in v.brohull.tolist()],
                )
            )
    return ut


def _traer(f: Ferdig) -> list[Rad]:
    t = Counter[str]()
    for d in f.deler:
        t.update(d.trær)
    paa_vei, paa_sti = (len(np.unique(p.xz[y[:, 1] == I_TRE], axis=0)) for p, y in zip(f.veipunkter, f.veisvar))
    if not t["stammer"]:
        return []
    return [
        Rad("Trær på feil sted", f"{tall(t['stammer'])} trær", f"{t['stamme_i_hus']} i hus, {t['stamme_i_vann']} i vann, {paa_vei} midt på en bilvei og {tall(paa_sti)} midt på en sti"),
        Rad("Løv på feil sted", f"{tall(t['land'])} kolonner land", f"{tall(t['lov_i_hus'])} inne i et hus. {tall(t['lov_i_bakken'])} har løv der det øverste jordlaget skulle vært ({andel(t['lov_i_bakken'] / t['land'])})"),
    ]  # fmt: skip


# ---------------------------------------------------------------- dyr, båter og reisemål
def _dyr(f: Ferdig) -> list[Rad]:
    ut = []
    galt = [(slag, dyr.feilplassert(slag, p) if p else ("" if slag in dyr.I_SJOEN else "utenfor regionfilene")) for (slag, _), p in zip(f.dyrene, f.punkter["dyr"])]  # fmt: skip
    for navn, slagene in (("Dyr på land", dyr.PAA_LAND), ("Fisk og delfiner", dyr.I_SJOEN)):
        alle = [(slagene[s], g) for s, g in galt if s in slagene]
        if not alle:
            continue
        feil = Counter(q for q in alle if q[1])
        svar = ", ".join(f"{n} {s} {g}" for (s, g), n in feil.most_common()) or "alle står riktig"
        n = sum(feil.values())
        ut.append(Rad(navn, f"{tall(len(alle))} dyr", f"{n} står feil: {svar}" if n else svar, [f"{n} {navn.lower()} står feil"] * bool(n), [Avvik("dyr", x, z, f"{slagene[s].capitalize()} {g}") for (s, g), (_, (x, _, z)) in zip(galt, f.dyrene) if g and s in slagene]))  # fmt: skip
    for navn, nokkel, rader in (("Reisemål i reiseboka", "steder", f.data["steder"]), ("Utsiktspunkter for dyr og båter", "liv", f.data["liv"])):  # fmt: skip
        p = [(q[0], r) for q, r in zip(rader, f.punkter[nokkel])]
        k = 1 if nokkel == "steder" else 3  # der x til punktet står
        if not p:
            continue
        trangt = [n for n, r in p if r and not r.fri]
        ukjent = [n for n, r in p if r is None]  # regionfilen mangler, så ingen vet hva som er der
        fall = max((r.fall for _, r in p if r), default=0)
        svar = (
            "ikke plass til en spiller: " + ", ".join(trangt)
            if trangt
            else "alle som er målt, har fri plass"
            if ukjent
            else "alle har fri plass"
        )
        if ukjent:
            svar += f". Ikke målt, for regionfilen finnes ikke: {_kort(ukjent)}"
        ut.append(Rad(navn, f"{len(p)} steder", f"{svar}. Lengste vei ned er {fall} blokker", [f"{n} har ikke plass til en spiller" for n in trangt] + [f"{n} kunne ikke måles" for n in ukjent], [Avvik("sted", q[k], q[k + 2], q[0]) for q, r in zip(rader, f.punkter[nokkel]) if not r or not r.fri]))  # fmt: skip
    return ut


def _rutene(ventet: list[str], bygd: list[str]) -> list[Rad]:
    """En rute uten farbart vann mellom stoppene blir utelatt når verdenen bygges."""
    mangler = [n for n in ventet if n not in bygd]
    svar = f"mangler i verdenen: {', '.join(mangler)}"
    return [Rad("Båtruter", f"{len(ventet)} ruter", svar, [f"{n} mangler" for n in mangler])] if mangler else []


def _baater(f: Ferdig) -> list[Rad]:
    ut, s = [], f.G.s
    anlegg = f.data.get("oppdrett", [])
    if anlegg:
        ut.append(_oppdrett(anlegg, f.sted.kilder, f.G, f.sjo))
    slag = {q.navn: q.modell for q in Innhold.fra(f.o).ruter}
    merder = [m for a in anlegg for m in a["merder"]]
    kaier = sjoen.kaiene(
        np.concatenate([d.kai for d in f.deler]) if f.deler else np.zeros((0, 3), np.int32), f.til_land
    )
    stopp = []
    ut += _rutene(list(slag), [q["navn"] for q in f.data["ruter"]])
    for nr, q in enumerate(f.data["ruter"]):
        p = seilas(f.verden, f"{f.o.verden}_liv", nr)
        omfang, svar, over_land = _seilas(p, slag[q["navn"]], f.sjo, f.bakke, f.vann, f.til_land, s)
        if merder:
            lengde, bredde = modeller.storrelse(slag[q["navn"]])
            fra = (cKDTree(merder).query(skrog(p, lengde, bredde).reshape(-1, 2))[0]).min() * s
            svar += f", {tall(fra)} m til nærmeste merd"
            over_land |= bool(fra < 25)  # en merd er rundt 50 meter bred
        ut.append(Rad(f"Rute: {q['navn']}", omfang, svar, [q["navn"]] * over_land))
        stopp += sjoen.stoppene(q, slag[q["navn"]], p, kaier, f.til_land, s)
    if len(kaier.fast):
        los = ~kaier.fast
        lose = []
        for k in np.flatnonzero(los):
            x, z = kaier.xz[kaier.nr == k].mean(0).tolist()
            lose.append(Avvik("kai", x, z, f"{tall(kaier.til_land[k])} m til land"))
        borte = f", det lengste stykket er {tall(kaier.til_land[los].max())} m" if los.any() else ""
        ut.append(Rad("Kaier", f"{len(kaier.fast)} kaier", f"{kaier.fast.sum()} henger sammen med land. {los.sum()} gjør ikke det{borte}", avvik=lose))  # fmt: skip
    if stopp:
        ved_kai = [q.til_kai for q in stopp if q.til_kai <= NAER_KAI]
        uten = [q for q in stopp if min(q.til_kai, q.til_land) > NAER_KAI]
        svar = f"{len(ved_kai)} har en kai innen {NAER_KAI} m, median {tall(np.median(ved_kai)) if ved_kai else '–'} m fra skroget. "
        svar += f"{len(stopp) - len(ved_kai) - len(uten)} har bare en strand så nær. "
        svar += (
            f"Uten et sted å gå i land: {', '.join(sorted({q.navn for q in uten}))}"
            if uten
            else "Du kommer i land fra alle"
        )
        ute = [Avvik("stopp", q.x, q.z, f"{q.navn}, {q.rute}. {tall(q.til_land)} m til land") for q in uten]
        ut.append(Rad("Stopp på båtrutene", f"{len(stopp)} stopp", svar, avvik=ute))
    return ut


def _seilas(p, modell: str, sjo, g, w, til_land, s: float) -> tuple[str, str, bool]:
    """Omfang og resultat for hele seilasen til en båt, og om skroget er over land. p er (x, z, retning) for hvert steg."""
    lengde, bredde = modeller.storrelse(modell)
    celle = lambda v: tuple((v[..., k] // 2).astype(int) for k in (1, 0))
    paa_land = (~sjo[celle(skrog(p, lengde, bredde))]).any(axis=1)
    midt = celle(p)
    meter = np.hypot(*np.diff(p[:, :2], axis=0).T).sum() * s
    omfang = f"{tall(len(p))} steg, {tall(meter / 1000)} km fram og tilbake"
    if paa_land.any():
        k = np.flatnonzero(paa_land)
        x, z = p[k[0], :2]
        borte = np.hypot(*np.diff(p[:, :2], axis=0).T)[k[:-1]].sum() * s
        return omfang, f"over land i {len(k)} steg, {borte:.0f} m til sammen, først ved x={x:.0f} z={z:.0f}", True
    dyp = (w[midt].astype(int) - g[midt]).min()
    return (
        omfang,
        f"hele skroget over sjø, minst {dyp} blokker vann og {til_land(p[:, 0], p[:, 1]).min():.0f} m til land",
        False,
    )


def _oppdrett(anlegg, kilder, G, sjo) -> Rad:
    """Måler anleggene mot midtpunktene i Akvakulturregisteret. De er ført for seg, og er ikke brukt til å plassere noe."""
    T = til_lokal(G.proj)
    midt = {p["loknr"]: G.cell(*T.transform(*g["coordinates"][:2])) for p, g in lokaliteter(kilder)}
    avstand = [math.dist(np.mean(a["merder"], axis=0), midt[a["nr"]]) * G.s for a in anlegg if a["nr"] in midt]
    i_land = [a["navn"] for a in anlegg if not all(sjo[int(z) // 2, int(x) // 2] for x, z in a["merder"])]
    n, ventet = sum(len(a["merder"]) for a in anlegg), sum(a["ventet"] for a in anlegg)
    svar = f"median {np.median(avstand):.0f} m fra midtpunktet i registeret, 90 % innenfor {np.percentile(avstand, 90):.0f} m"
    if ventet > n:
        svar += f". {ventet - n} merder er utelatt, for de ligger ved land, på grunt vann eller i kanten av kartet"
    if i_land:
        svar += f". På land: {', '.join(i_land)}"
    return Rad("Oppdrettsanlegg", f"{len(anlegg)} anlegg, {n} merder", svar, i_land)


# ---------------------------------------------------------------- kildene
def _kildene(f: Ferdig) -> str:
    """Tabellen over kildene, og hvor reserven ble brukt."""
    sted, G = f.sted, f.G
    n = 16  # blokker per celle. Bare andelene skal måles
    grovt = Grid(G.w, G.n, G.W // n, G.H // n, n * G.s, G.proj)
    cg, med = sted.cg, sted.med
    hav = f.sjo[n // 4 :: n // 2, n // 4 :: n // 2]
    naer = near_grid(med, grovt, cg, 300)
    bruk = dekning.alle(sted.kilder, sted.kommuner or [], sted.finn.crs, cg, med, grovt, naer, ~hav, hav & (upsample(sted.havdyp, cg, grovt) > 0.5))  # fmt: skip
    datoer = kildene(f.rot.bilde) if f.rot.bilde else {}
    t = "| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |\n|---|---|---|---|---|\n"
    for q in bruk:
        d = datoer.get(q.kilde, {})
        navn = LAG[q.lag].kreditert.capitalize() + (" (reserve)" if q.nr else "")
        t += f"| {navn} | {q.kilde} | {andel(q.andel)} av {q.av} | {d.get('endret', '–')} | {d.get('hentet', '–')} |\n"
    fint = (sted.detalj & med).sum() / max(med.sum(), 1)
    reserve = [f"{q.kilde} til {LAG[q.lag].kreditert}" for q in bruk if q.nr and q.andel]
    t += f"\nHøydene er lest i 1 m for {andel(float(fint))} av landet, og i 4 m for resten. "
    t += "Der dybden ikke er målt, brukes det nærmeste målte punktet. "
    t += f"Reserven ble brukt: {', '.join(reserve)}.\n" if reserve else "Ingen reserver ble brukt.\n"
    return t


FORKLARING = {
    "Terreng": "Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. En skjøt er god når spranget over den er like stort som like ved.",
    "Vann": "Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.",
    "Bygninger": "Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50. De er brukt der laserdataene ikke har hele taket, så de viser om husene er bygget riktig, ikke om kartet stemmer.",
    "Veier": "Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.",
    "Trær": "",
    "Dyr og reisemål": "Et dyr på land skal ha fast grunn under seg, og ikke stå inne i en blokk eller i vann. Et reisemål må ha plass til en spiller.",
    "Båter og kaier": "Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten, og ved stoppene fra skroget.",
    "Kilder": "",
}  # fmt: skip


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="minecraft-worlds kontroller", description="Måler en ferdig verden mot kartet.")
    ap.add_argument("verden", help="navnet på en mappe i verdener")
    legg_til(ap, "ut", "cache", "prosesser")
    a = ap.parse_args(argv)
    return kontroller(oppsett_fra(a, a.verden))


def kontroller(o: Oppsett) -> int:
    """Måler verdenen og skriver rapporten. Gir 1 når noe er feil."""
    f = les(o)
    deler = {
        "Terreng": _terreng(f), "Vann": _vann(f), "Bygninger": _hus(f), "Veier": _veier(f), "Trær": _traer(f),
        "Dyr og reisemål": _dyr(f), "Båter og kaier": _baater(f),
    }  # fmt: skip
    rader = [rad for r in deler.values() for rad in r]
    galt, feil = [q for rad in rader for q in rad.avvik], [q for rad in rader for q in rad.feil]
    t = _tekst(f, deler, _kildene(f), galt)
    avvik.skriv(o.mappe("nettkart") / "avvik" / f"{o.verden}.json", galt, o, f.G, {"ground": f.bakke, "water": f.vann}, f.hav, time.strftime("%d.%m.%Y"))  # fmt: skip
    fil = o.mappe("dokumentasjon") / "kvalitet" / f"{o.verden}.md"
    fil.parent.mkdir(parents=True, exist_ok=True)
    fil.write_text(t, encoding="utf8")
    print(t)
    return int(bool(feil))


def _tekst(f: Ferdig, deler: dict[str, list[Rad]], kilder: str, galt: list[Avvik]) -> str:
    v, G = f.manifest, f.G
    an = v.get("antall")  # mangler i øyene som er bygget før desember 2026
    t = f"# Kvalitetsrapport for {f.o['navn']}\n\nMålt {time.strftime('%d.%m.%Y')} på byggeversjon `{v['generator']}`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.\n\n"
    antall = f", {tall(an['trær'])} trær, {tall(an['hus'])} hus og {tall(an['skilt'])} skilt" if an else ""
    t += f"{tall(G.W)} × {tall(G.H)} blokker{antall}. Én blokk er {G.s:g} meter.\n\n"
    feil = [q for r in deler.values() for rad in r for q in rad.feil]
    t += f"**Må rettes før verdenen publiseres:** {', '.join(feil)}.\n" if feil else "Ingenting i kontrollen hindrer en publisering.\n"  # fmt: skip
    for navn, rader in deler.items():
        if not rader:
            continue
        t += f"\n## {navn}\n\n| Kontroll | Omfang | Resultat |\n|---|---|---|\n"
        t += "".join(f"| {r.kontroll} | {r.omfang} | {r.resultat} |\n" for r in rader)
        t += f"\n{FORKLARING[navn]}\n" if FORKLARING[navn] else ""
    t += f"\n## Avvik i kartet\n\n{tabell(galt)}"
    if (f.o.mappe("nettkart") / f"{f.o.verden}.json").exists():
        t += "\nHvert av dem vises på stedet sitt i kartet på nettsiden, i laget *Avvik*.\n"
    t += f"\n## Kilder\n\n{kilder}"
    if mangler := f.o.innhold("tekster").get("kjente_mangler"):
        t += "\n## Kjente mangler\n\n" + "".join(f"- {m}\n" for m in mangler)
    return t


if __name__ == "__main__":
    main()
