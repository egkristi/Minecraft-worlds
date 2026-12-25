# SPDX-License-Identifier: Apache-2.0
"""Finner steder til hvaler, båter og dyr i en ferdig verden, og skriver enheter, datapakke, kart og level.dat."""

import json
import math
import random
import re
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from ..logg import log
from ..manifest import manifest
from ..minecraft.blokker import B
from ..minecraft.nbt import F32, IA
from ..minecraft.niva import kanthoyde, level_dat
from ..minecraft.region import write_entities
from ..motor.rutenett import til_lokal
from . import anlop, datapakke, modeller, ruter as R
from .bakken import sett_ned
from .definisjon import Innhold

SNU = (60, 100, 160, 240, 360, 520)
KLARING = {"knolhval": 62, "finnhval": 175}  # blokker dypt vann rundt hvalen, så hele ringen den svømmer i, får plass
HVALDYP = {"knolhval": 5.2, "finnhval": 6.0}  # blokker under havflaten
MERKE = {"knolhval": "rs_hval", "finnhval": "rs_finn"}
FARTSKLASSE = {0.6: 1, 1.1: 2, 1.9: 3}  # blokker per halve sekund -> klassen i datapakken
NAVN = {
    "knolhval": "Knølhval",
    "finnhval": "Finnhval",
    "frakteskip": "Frakteskip",
    "bronnbat": "Brønnbåt",
    "seilbat": "Seilbåt",
    "sjark_bla": "Sjark",
    "sjark_hvit": "Sjark",
    "sjark_rod": "Sjark",
}


class Plass:
    """Kartlagene i halv oppløsning, med avstand til nærmeste grunne eller land."""

    def __init__(self, G, ov, hav, seed=70, sperret=None):
        """sperret: celler på 8 blokker der verken hvaler eller frie båter skal være."""
        self.G, self.ov, self.hav, self.r = G, ov, hav, random.Random(seed)
        self.T = til_lokal(G.proj)
        g, w = ov["ground"][::4, ::4], ov["water"][::4, ::4]
        self.q = 8  # 8 blokker per celle
        self.dyp = (w == hav) & (g < hav - 9)
        if sperret is not None:
            self.dyp &= ~sperret[: self.dyp.shape[0], : self.dyp.shape[1]]
        self.fri = ndi.distance_transform_edt(self.dyp).astype(np.float32) * self.q
        self.brukt = []

    def blokk(self, lat, lon):
        x, z = self.G.cell(*self.T.transform(lon, lat))
        return float(x), float(z)

    def bakke(self, x, z):
        i = int(z) // 2, int(x) // 2
        return int(self.ov["ground"][i]), int(self.ov["water"][i]), int(self.ov["surf"][i])

    def sjo(self, omr, fri, avst=60, forsok=600):
        """Et tilfeldig punkt med minst fri blokker dypt vann rundt seg, og avst til det som alt er plassert."""
        for _ in range(forsok):
            la, lo, rad = self.r.choice(omr)
            cx, cz = self.blokk(la, lo)
            a, d = self.r.uniform(0, 2 * math.pi), rad / self.G.s * math.sqrt(self.r.random())
            x, z = cx + d * math.cos(a), cz + d * math.sin(a)
            i, j = int(z) // self.q, int(x) // self.q
            if (
                0 <= i < self.fri.shape[0]
                and 0 <= j < self.fri.shape[1]
                and self.fri[i, j] >= fri
                and all((x - u) ** 2 + (z - v) ** 2 > avst**2 for u, v in self.brukt)
            ):
                self.brukt.append((x, z))
                return x, z
        return None

    def strekning(self, x, z, yaw, klar, maks):
        """Hvor langt en båt kan gå rett fram fra (x, z)."""
        dx, dz = -math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        n = 0
        while n < maks:
            i, j = int(z + dz * n) // self.q, int(x + dx * n) // self.q
            if not (0 <= i < self.fri.shape[0] and 0 <= j < self.fri.shape[1]) or self.fri[i, j] < klar:
                break
            n += self.q
        return n - self.q

    def rute(self, omr, klar, fart, maks):
        """Lengste rette seilas gjennom et punkt: (x, z, yaw, steg) der båten starter i enden."""
        best = None
        for _ in range(12):
            p = self.sjo(omr, klar, 40)
            if not p:
                continue
            self.brukt.pop()
            for yaw in range(0, 180, 10):
                f, b = self.strekning(*p, yaw, klar, maks), self.strekning(*p, yaw + 180, klar, maks)
                n = [s for s in SNU if s * fart <= f + b]
                if n and (best is None or n[-1] > best[3]):
                    dx, dz = math.sin(math.radians(yaw)), -math.cos(math.radians(yaw))
                    best = (p[0] + dx * b, p[1] + dz * b, yaw, n[-1])
        if best:
            self.brukt.append(best[:2])
        return best

    def land(self, lat, lon, rad, ok, forsok=400):
        cx, cz = self.blokk(lat, lon)
        for _ in range(forsok):
            x, z = cx + self.r.uniform(-1, 1) * rad / self.G.s, cz + self.r.uniform(-1, 1) * rad / self.G.s
            if not (8 < x < self.G.W - 8 and 8 < z < self.G.H - 8):
                continue
            g, w, s = self.bakke(x, z)
            nb = [self.bakke(x + a, z + b)[0] for a in (-4, 0, 4) for b in (-4, 0, 4)]
            if w <= g and max(nb) - min(nb) <= 3 and ok(g - self.hav, s):
                return math.floor(x / 2) * 2 + 0.5, g + 1.0, math.floor(z / 2) * 2 + 0.5
        return None


def anleggene(G, ov, hav, anlegg) -> list[dict]:
    """Oppdrettsanleggene i blokker: (navn, nr, midt, merder, flåter, liten). En merd eller flåte på grunt vann eller land utelates."""
    g, w = ov["ground"], ov["water"]
    ut = []

    def flyter(x, z, r):
        a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        xx, zz = np.r_[x, x + r * np.cos(a)], np.r_[z, z + r * np.sin(a)]
        if xx.min() < 60 or zz.min() < 60 or xx.max() > G.W - 60 or zz.max() > G.H - 60:
            return False
        i, j = zz.astype(int) // 2, xx.astype(int) // 2
        return bool(((w[i, j] == hav) & (g[i, j] <= hav - 2)).all())

    for a in anlegg:
        liten = a.rute_m / G.s < 12
        merder = [
            (float(x), float(z)) for x, z in (G.cell(*p) for p in a.merder) if flyter(x, z, 2.6 if liten else 5.2)
        ]
        flaater = []
        for x, y, r in a.flaater:
            fx, fz = (float(v) for v in G.cell(x, y))
            if flyter(fx, fz, 4.5):
                flaater.append((fx, fz, math.degrees(math.atan2(-math.cos(r), -math.sin(r)))))
        if merder:
            midt = np.mean(merder, axis=0)
            ut.append(
                dict(navn=a.navn, nr=a.nr, midt=(float(midt[0]), float(midt[1])), merder=merder, flaater=flaater)
                | dict(liten=liten, antall=len(a.merder))
            )
    borte = [a.navn for a in anlegg if a.nr not in {q["nr"] for q in ut}]
    if borte:
        log(f"  oppdrettsanlegg utenfor kartet, på land eller på grunt vann: {', '.join(borte)}")
    return ut


def sperret_av(anlegg, G, q=8, rom=16):
    """Celler på q blokker som er opptatt av et anlegg, med rom blokker rundt."""
    ut = np.zeros((G.H // q, G.W // q), bool)
    for a in anlegg:
        for x, z in [*a["merder"], *(f[:2] for f in a["flaater"])]:
            i0, i1, j0, j1 = (int(v) // q for v in (z - rom, z + rom, x - rom, x + rom))
            ut[max(i0, 0) : i1 + 1, max(j0, 0) : j1 + 1] = True
    return ut


def _kaiene(linjer, G) -> np.ndarray:
    """Cellene med kai, i halv oppløsning. Bredden er den samme som i motor/veier.py."""
    from rasterio.features import rasterize
    from rasterio.transform import from_origin

    form = G.H // 2, G.W // 2
    kai = [l.buffer(max(1.5, G.s / 2)) for l, t in linjer if t.get("man_made") == "pier"]
    if not kai:
        return np.zeros(form, bool)
    return rasterize(kai, form, transform=from_origin(G.w, G.n, 2 * G.s, 2 * G.s), all_touched=True, dtype="uint8").astype(bool)  # fmt: skip


def befolk(G, ov, hav, names, linjer, inn: Innhold, anlegg=(), kaier_i_kartet=()):
    """Alle enhetene, antallet av hvert slag, merkene til kartet, rutene og startstegene. Rekkefølgen avgjør hva som trekkes."""
    oppdrett = anleggene(G, ov, hav, anlegg)
    sperret = sperret_av(oppdrett, G)
    P = Plass(G, ov, hav, sperret=sperret)
    r = P.r
    E: list = []
    antall: dict = {}
    kart: list = []
    H = hav + 0.8
    kaier: dict = {}
    maaker = []

    merker: dict = {}

    def sett(kind, x, y, z, yaw, tags, rot=(), navn=None, nokkel=""):
        E.extend(modeller.entities(kind, (x, y, z), yaw, tags, r, rot))
        antall[kind] = antall.get(kind, 0) + 1
        if navn:
            k = _nokkel(navn)
            merker[k] = merker.get(k, 0) + 1
            kart.append(utsikt(P, navn, x, y, z, nokkel or f"{k}-{merker[k]}"))

    # hvaler
    for q, omr in inn.i_omrader("hvaler"):
        kind, hopp = q["art"], q.get("hopper", False)
        for _ in range(q["antall"]):
            p = P.sjo(omr, KLARING[kind], 90)
            if not p:
                continue
            h = hopp and r.random() < 0.5
            f = r.choice((0, 20, 40, 60))
            oppe = 4 if f == 40 else 0  # fase 40 er midt i pusten, da ligger hvalen allerede oppe
            sett(
                kind,
                p[0],
                hav - HVALDYP[kind] + oppe,
                p[1],
                r.uniform(0, 360),
                ["rs_liv", MERKE[kind], "rs_dykk", f"rs_f{f}"] + (["rs_hopp"] if h else []),
                ["rs_blas"] + (["rs_hopprot"] if h else []),
                NAVN[kind],
            )
    for q, omr in inn.i_omrader("spekkhoggere"):
        for _ in range(q["flokker"]):
            p = P.sjo(omr, 95, 120)
            if not p:
                continue
            yaw, f = r.uniform(0, 360), r.choice((0, 20, 40, 60))
            for k in range(r.randint(4, 6)):
                sett(
                    "spekkhogger",
                    p[0] + r.uniform(-9, 9),
                    hav - 4.9 + (4 if f == 40 else 0),
                    p[1] + r.uniform(-9, 9),
                    yaw,
                    ["rs_liv", "rs_flokk", "rs_dykk", f"rs_f{f}"] + (["rs_hopp"] if k == 0 else []),
                    ["rs_blas"] + (["rs_hopprot"] if k == 0 else []),
                    "Spekkhoggere" if k == 0 else None,
                )
    for q, omr in inn.i_omrader("niser"):  # i små grupper
        for _ in range(q["grupper"]):
            p = P.sjo(omr, 24, 40)
            if not p:
                continue
            yaw = r.uniform(0, 360)
            for k in range(r.randint(2, 4)):
                sett(
                    "nise",
                    p[0] + r.uniform(-4, 4),
                    hav - 0.25,
                    p[1] + r.uniform(-4, 4),
                    yaw,
                    ["rs_liv", "rs_nise"],
                    (),
                    "Niser" if k == 0 else None,
                )
    kai = _kaiene(kaier_i_kartet, G)
    h, b = sperret.shape
    stengt = sperret | kai[: h * 4, : b * 4].reshape(h, 4, b, 4).any((1, 3))
    sjo = R.Sjokart(ov["ground"], ov["water"], hav, 8, stengt)
    log("Båtruter")
    havn = anlop.Havn(ov["ground"], ov["water"], hav, kai, sperret)
    rut = R.lag(inn.ruter, linjer, G, P.T, sjo, havn, log)
    for baat in rut:  # modellene settes inn av datapakken når noen kommer nær, se rutebat.py
        for k in range(baat.antall):
            x, z, _ = R.stilling(baat.plan, baat.forste(k))
            modeller.entities(
                baat.modell, (x, H, z), 0, (), r
            )  # så dyrene etter dem trekkes på de samme stedene som før
            if k == 0:
                kart.append(utsikt(P, baat.navn, x, H, z, f"rute-{_nokkel(baat.navn)}"))
        antall[baat.modell] = antall.get(baat.modell, 0) + baat.antall
        kaier.update({s[0]: s[1:] for s in baat.stopp})
    for b, omr in inn.i_omrader("bater"):  # frie båter
        kind, fart = b["modell"], b["fart"]
        for _ in range(b["antall"]):
            q = P.rute(omr, b["klaring_blokker"], fart, b["strekning_blokker"])
            if q:
                sett(
                    kind,
                    q[0],
                    H,
                    q[1],
                    q[2],
                    ["rs_liv", f"rs_fart{FARTSKLASSE[fart]}", f"rs_snu{q[3]}"],
                    ["rs_kjolvann"],
                    NAVN[kind],
                )
    for a in oppdrett:  # der Fiskeridirektoratet sier at de ligger
        merd = "merd_liten" if a["liten"] else "merd"
        kart.append(utsikt(P, f"Oppdrettsanlegg {a['navn']}", a["midt"][0], hav, a["midt"][1], f"anlegg-{a['nr']}"))
        maaker.append(a["midt"])
        for x, z in a["merder"]:
            sett(merd, x, H - 0.1, z, 0, [])
            for _ in range(1 if a["liten"] else 3):
                fx, fz = x + r.uniform(-2, 2), z + r.uniform(-2, 2)
                E.append(modeller.animal("salmon", (fx, max(hav - 3, P.bakke(fx, fz)[0] + 1), fz), r))
        for x, z, yaw in a["flaater"]:
            sett("forflate", x, H, z, yaw, [])
    for q, omr in inn.i_omrader("fisk"):  # ekte Minecraft-dyr i sjøen
        for i in range(q["stimer"]):
            p = P.sjo(omr, 20, 30)
            if not p:
                continue
            for _ in range(r.randint(3, 6)):
                kd = "dolphin" if i % 2 else "cod"
                E.append(modeller.animal(kd, (p[0] + r.uniform(-4, 4), hav - 3, p[1] + r.uniform(-4, 4)), r))
                antall[kd] = antall.get(kd, 0) + 1
    ROCK = {
        int(B[k])
        for k in (
            "stone",
            "andesite",
            "tuff",
            "cobblestone",
            "grass_block",
            "moss_block",
            "coarse_dirt",
            "gravel",
            "podzol",
        )
    }
    GRONN = {int(B[k]) for k in ("grass_block", "moss_block", "podzol")}
    for flokk in inn.liv.get("rein", []):
        for _ in range(flokk["flokker"]):
            q = P.land(flokk["lat"], flokk["lon"], flokk["radius_m"], lambda h, s: 25 < h < 110 and s in ROCK)
            if q:
                f = r.randint(5, 9)
                fase = [0, 20, 40, 60]
                for k in range(f):
                    x, z = q[0] + r.uniform(-9, 9), q[2] + r.uniform(-9, 9)
                    g, w, _s = P.bakke(x, z)
                    if w <= g:
                        ft = r.choice(fase)
                        sett(
                            "rein_lys" if r.random() < 0.25 else "rein",
                            x,
                            g + 1.0,
                            z,
                            r.uniform(0, 360),
                            ["rs_liv", "rs_rein", f"rs_f{ft}"],
                            (),
                            "Reinflokk" if k == 0 else None,
                        )
    for q in inn.liv.get("orn", []):
        for _ in range(q["antall"]):
            x, z = (c + r.uniform(-1, 1) * q["radius_m"] / G.s for c in P.blokk(q["lat"], q["lon"]))
            g = max(
                P.bakke(min(max(x + a, 0), G.W - 1), min(max(z + b, 0), G.H - 1))[0]
                for a in range(-48, 49, 16)
                for b in range(-48, 49, 16)
            )
            y = max(g, hav) + r.uniform(10, 26)
            if y < 316 and 60 < x < G.W - 60 and 60 < z < G.H - 60:
                sett("orn", x, y, z, r.uniform(0, 360), ["rs_liv", "rs_orn"])
    husdyr = inn.liv.get("husdyr", {"ved": [], "andel": 0})
    for x, z in [G.cell(a, b) for a, b, t in names if t["kind"] in husdyr["ved"]]:
        if not (40 < x < G.W - 40 and 40 < z < G.H - 40) or r.random() > husdyr["andel"]:
            continue
        for _ in range(r.randint(2, 4)):
            xx, zz = x + r.uniform(-30, 30), z + r.uniform(-30, 30)
            g, w, s = P.bakke(xx, zz)
            if w <= g and s in GRONN and 0 < g - hav < 25:
                kd = r.choice(("sheep", "sheep", "sheep", "rabbit"))
                E.append(modeller.animal(kd, (math.floor(xx / 2) * 2 + 0.5, g + 1.2, math.floor(zz / 2) * 2 + 0.5), r))
                antall[kd] = antall.get(kd, 0) + 1
    for x, z in [*maaker, *kaier.values()]:  # måker over merder og kaier
        for _ in range(r.randint(3, 6)):
            xx, zz = x + r.uniform(-8, 8), z + r.uniform(-8, 8)
            g, w, _s = P.bakke(xx, zz)
            sett("maake", xx, max(g, hav) + r.uniform(8, 14), zz, r.uniform(0, 360), ["rs_liv", "rs_maake"])
    lavt = (ov["ground"][::1, ::1] == hav + 1) & (ov["water"] < 0)
    sj = ndi.uniform_filter((ov["water"] == hav).astype(np.float32), 9) > 0.8
    zz, xx = np.nonzero(lavt & sj)
    del lavt, sj
    skjar = inn.liv.get("sel", {}).get("skjar", 0)
    for k in r.sample(range(zz.size), min(skjar, zz.size)):  # sel på små skjær
        x, z = float(xx[k] * 2 + 1), float(zz[k] * 2 + 1)
        for nr in range(r.randint(1, 3)):
            a, b = x + r.uniform(-1, 1) * nr, z + r.uniform(-1, 1) * nr
            g, w, _s = P.bakke(a, b)
            if w <= g:
                sett("sel", a, g + 1.0, b, r.uniform(0, 360), [], (), "Sel" if nr == 0 else None)
    for a, b, t in names:  # fyrlyktene står der de faktisk står
        if t["kind"] != "Fyrlykt" or not inn.liv.get("fyrlykter"):
            continue
        x, z = (float(v) for v in G.cell(a, b))
        if 10 < x < G.W - 10 and 10 < z < G.H - 10 and ov["vekt"][int(z) // 2, int(x) // 2]:
            g, w, _s = P.bakke(x, z)
            sett("fyr", x, max(g + 1.0, H if w > g else -99), z, 0, [])
    return E, antall, kart, rut, H, oppdrett


def _nokkel(navn: str) -> str:
    """Navnet med bare a-z, tall og bindestrek."""
    t = navn.lower().translate(str.maketrans({"æ": "ae", "ø": "o", "å": "a"}))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def utsikt(P, navn, x, y, z, nokkel):
    """Kartmerke med et sted å stå: (navn, x, z, tx, ty, tz, nøkkel). Punktet ligger litt unna, over bakken og over trærne.

    Nøkkelen er den samme i neste utgave av verdenen, så en lenke fortsatt går til det samme anlegget eller den samme ruten."""
    tx, tz = min(max(x - 14, 1), P.G.W - 2), z
    i, j = int(tz) // 2, int(tx) // 2
    g = max(int(P.ov["ground"][max(0, i - 3) : i + 4, max(0, j - 3) : j + 4].max()), P.hav)
    return navn, x, z, tx, max(g + 6, int(y) + 5), tz, nokkel


def baater_ved_land(P_, steder, r):
    """Vanlige robåter spilleren kan bruke, i sjøkanten ved bygdene."""
    hav = P_.hav
    ut = []
    for _navn, x, z in steder:
        w, g = P_.ov["water"], P_.ov["ground"]
        i, j = int(z) // 2, int(x) // 2
        q = 120
        z0, x0 = max(0, i - q), max(0, j - q)
        s = (w[z0 : i + q, x0 : j + q] == hav) & (g[z0 : i + q, x0 : j + q] < hav - 1)
        s = ndi.binary_erosion(s, iterations=1)
        zz, xx = np.nonzero(s)
        if not zz.size:
            continue
        k = np.argsort((zz + z0 - i) ** 2 + (xx + x0 - j) ** 2)[[0, min(40, zz.size - 1)]]
        for n in k:
            ut.append(
                {
                    "id": "minecraft:boat",
                    "Type": "oak",
                    "Pos": [float((xx[n] + x0) * 2 + 1), hav + 1.0, float((zz[n] + z0) * 2 + 1)],
                    "Motion": [0.0, 0.0, 0.0],
                    "Rotation": [F32(r.uniform(0, 360)), F32(0)],
                    "UUID": IA(r.randrange(-(2**31), 2**31) for _ in range(4)),
                    "Tags": ["rs_robat"],
                }
            )
    return ut


def reisemal(P, names, steder, punkter):
    """(navn, x, y, z) for alle reisemålene, med fri plass over bakken. Et sted som ikke finnes, stopper byggingen."""
    nr = {t.get("id"): (x, y) for x, y, t in names}
    ut = []
    G, ov = P.G, P.ov
    mangler = [q["navn"] for q in steder if q["stedsnummer"] not in nr]
    if mangler:
        raise RuntimeError(f"Reisemål uten treff i stedsnavnregisteret: {', '.join(mangler)}")
    for navn, x, z in [(q["navn"], *(float(v) for v in G.cell(*nr[q["stedsnummer"]]))) for q in steder] + [
        (q["navn"], *P.blokk(q["lat"], q["lon"])) for q in punkter
    ]:
        if not (20 < x < G.W - 20 and 20 < z < G.H - 20):
            raise RuntimeError(f"{navn} ligger utenfor verdenen")
        i, j = int(z) // 2, int(x) // 2
        ut.append(
            (navn, int(x), int(max(ov["ground"][i - 3 : i + 4, j - 3 : j + 4].max(), ov["water"][i, j])) + 9, int(z))
        )
    return ut


def fullfor(
    sted, inn: Innhold, ov, terreng, fra, tmp, kilder: dict, bygget_av: dict, anlegg=()
) -> tuple[int, int, int]:
    """Alt som settes inn etter at terrenget er ferdig, og level.dat. Gir startpunktet, som er land så nær fra som mulig.

    ov er lagene i halv oppløsning, og fra er lengde- og breddegrad."""
    omr, oppsett, G, names = sted.omr, sted.o, sted.G, sted.navn
    hav, world, tall = omr.hav, terreng.verden, terreng.antall
    log("Setter ut hvaler, båter og dyr")
    E, antall, livkart, rut, H, oppdrett = befolk(G, ov, hav, names, terreng.kart.ruter, inn, anlegg, terreng.kart.line)
    E, bort = sett_ned(E, world)
    for kind, n in bort.items():
        log(f"  {n} {kind} fikk ikke plass på bakken")
        antall[kind] -= n
    P = Plass(G, ov, hav, 7)
    registrert, punkter = inn.reisemal.get("steder", []), inn.reisemal.get("punkter", [])
    steder = reisemal(P, names, registrert, punkter)
    f = {q[0]: q for q in reversed(livkart)}
    merker = inn.reisemal.get("liv", [])
    ekstra = [(n, *(int(v) for v in f[n][3:6])) for n in merker if n in f]
    if mangler := [n for n in merker if n not in f]:
        log(f"  ikke i reiseboka, for de fikk ikke plass: {', '.join(mangler)}")
    ved_sjoen = [(n, x, z) for q, (n, x, _, z) in zip(registrert, steder) if q.get("robat")]
    flyt = baater_ved_land(P, ved_sjoen, P.r)
    E += flyt
    antall["robåt"] = len(flyt)
    turns = sorted({int(t[6:]) for e in E for t in e.get("Tags", []) if t.startswith("rs_snu")})
    dp = f"{oppsett.verden}_liv"
    datapakke.datapack(world, dp, omr.navn, turns, oppsett.versjon.datapakke, rut, H)
    sider = [
        [(q["overskrift"] + "\n\n", True, "dark_blue"), (q["tekst"], False, "black")]
        for q in inn.tekster.get("reisebok", [])
    ]
    datapakke.reisebok(world, dp, omr.navn, steder + ekstra, sider, bool(rut))
    write_entities(world, E, oppsett.versjon.data)
    log("  " + ", ".join(f"{v} {k}" for k, v in sorted(antall.items(), key=lambda q: -q[1])))
    x, z = P.blokk(fra[1], fra[0])
    i, j = int(z) // 2, int(x) // 2
    i0, j0, n = max(0, i - 60), max(0, j - 60), 60
    g, w = ov["ground"][i0 : i + n, j0 : j + n], ov["water"][i0 : i + n, j0 : j + n]
    ok = (w <= g) & (g > hav) & (np.abs(ndi.maximum_filter(g, 3) - ndi.minimum_filter(g, 3)) < 2)
    zz, xx = np.nonzero(ok)
    if not len(zz):
        raise RuntimeError(
            f"Det er ikke noe flatt land innen {2 * n} blokker fra startpunktet. Flytt start i verden.yaml."
        )
    nr = np.argmin((zz + i0 - i) ** 2 + (xx + j0 - j) ** 2)
    sx, sz = int(xx[nr] + j0) * 2, int(zz[nr] + i0) * 2
    sp = (sx, int(g[zz[nr], xx[nr]]) + 3, sz)
    v = oppsett.versjon
    level_dat(
        world,
        omr.navn,
        sp,
        terreng.bunn,
        terreng.topp,
        sted.havbunn,
        G.W,
        G.H,
        terreng.utvidet,
        [dp],
        hav=hav,
        versjon=v,
        utenfor=(sted.valg.utenfor, kanthoyde(ov["ground"])),
    )
    alle = {"antall": {**antall, "trær": tall[0], "hus": tall[1], "skilt": tall[2]}, "regioner": terreng.regioner}
    manifest(world, omr, G, sp, oppsett, kilder, alle, bygget_av)
    (Path(tmp) / "kart.json").write_text(
        json.dumps(
            dict(
                steder=steder,
                liv=[(q[0], *(round(v) for v in q[1:6]), q[6]) for q in livkart],
                oppdrett=[
                    dict(navn=q["navn"], nr=q["nr"], ventet=q["antall"])
                    | {k: [[round(v, 1) for v in p] for p in q[k]] for k in ("merder", "flaater")}
                    for q in oppdrett
                ],
                ruter=[
                    dict(
                        navn=q.navn,
                        linje=[(round(b[1]), round(b[2])) for b in q.plan[::4]],
                        stopp=[(s[0], round(s[1]), round(s[2])) for s in q.stopp],
                        kai=[p and [int(v) for v in p] for p in q.i_land],
                        runde=q.runde,
                        antall=q.antall,
                        avganger=q.avganger,
                    )
                    for q in rut
                ],
            ),
            ensure_ascii=False,
        ),
        encoding="utf8",
    )
    return sp
