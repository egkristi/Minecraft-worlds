"""Finner steder til hvaler, båter og dyr i en ferdig Rognsund-verden, og skriver enheter, datapakke, kart og level.dat."""

import json, math, random
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from . import liv, ruter as R

# (navn, breddegrad, lengdegrad, radius i m) for områdene livet samles i. Rognsund får mest.
ROGNSUND = [(70.345, 22.945, 3500), (70.316, 22.993, 2500), (70.285, 23.045, 2500), (70.375, 22.900, 3000)]
SOROYSUND = [(70.444, 22.503, 7000), (70.500, 22.850, 6000), (70.560, 23.200, 5000), (70.430, 22.250, 6000)]
LOPPA = [(70.300, 21.600, 6000), (70.390, 21.600, 6000), (70.300, 21.950, 5000)]
ALTAFJORD = [
    (70.200, 23.070, 5000),
    (70.120, 23.080, 5000),
    (70.060, 23.150, 5000),
    (70.010, 23.300, 4000),
    (70.245, 22.750, 4000),
    (70.390, 23.550, 4000),
]
SNU = (60, 100, 160, 240, 360, 520)


class Plass:
    """Kartlagene i halv oppløsning, med avstand til nærmeste grunne eller land."""

    def __init__(self, M, G, ov, seed=70):
        self.M, self.G, self.ov, self.r = M, G, ov, random.Random(seed)
        self.T = M.to_local()
        g, w = ov["ground"][::4, ::4], ov["water"][::4, ::4]
        self.q = 8  # 8 blokker per celle
        self.dyp = (w == M.SEA) & (g < M.SEA - 9)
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
            if w <= g and max(nb) - min(nb) <= 3 and ok(g - self.M.SEA, s):
                return math.floor(x / 2) * 2 + 0.5, g + 1.0, math.floor(z / 2) * 2 + 0.5
        return None


def befolk(M, G, ov, names, linjer):
    P = Plass(M, G, ov)
    r = P.r
    E, antall, kart = [], {}, []
    H = M.SEA + 0.8
    start, kaier, maaker = [], {}, []

    def sett(kind, x, y, z, yaw, tags, rot=(), navn=None):
        E.extend(liv.entities(M, kind, (x, y, z), yaw, tags, r, rot))
        antall[kind] = antall.get(kind, 0) + 1
        if navn:
            kart.append(utsikt(P, navn, x, y, z))

    # hvaler
    for kind, omr, n, hopp in (
        ("knolhval", ROGNSUND, 6, True),
        ("knolhval", SOROYSUND, 4, True),
        ("knolhval", ALTAFJORD, 6, True),
        ("knolhval", LOPPA, 4, True),
        ("finnhval", SOROYSUND, 3, False),
        ("finnhval", ALTAFJORD, 3, False),
        ("finnhval", LOPPA, 2, False),
    ):
        for _ in range(n):
            p = P.sjo(omr, 62 if kind == "knolhval" else 175, 90)
            if not p:
                continue
            h = hopp and r.random() < 0.5
            f = r.choice((0, 20, 40, 60))
            oppe = 4 if f == 40 else 0  # fase 40 er midt i pusten, da ligger hvalen allerede oppe
            sett(
                kind,
                p[0],
                M.SEA - (5.2 if kind == "knolhval" else 6.0) + oppe,
                p[1],
                r.uniform(0, 360),
                ["rs_liv", "rs_hval" if kind == "knolhval" else "rs_finn", "rs_dykk", f"rs_f{f}"]
                + (["rs_hopp"] if h else []),
                ["rs_blas"] + (["rs_hopprot"] if h else []),
                "Knølhval" if kind == "knolhval" else "Finnhval",
            )
    for omr, n in ((ROGNSUND, 3), (SOROYSUND, 2), (ALTAFJORD, 2), (LOPPA, 2)):
        for _ in range(n):
            p = P.sjo(omr, 95, 120)
            if not p:
                continue
            yaw, f = r.uniform(0, 360), r.choice((0, 20, 40, 60))
            for k in range(r.randint(4, 6)):
                sett(
                    "spekkhogger",
                    p[0] + r.uniform(-9, 9),
                    M.SEA - 4.9 + (4 if f == 40 else 0),
                    p[1] + r.uniform(-9, 9),
                    yaw,
                    ["rs_liv", "rs_flokk", "rs_dykk", f"rs_f{f}"] + (["rs_hopp"] if k == 0 else []),
                    ["rs_blas"] + (["rs_hopprot"] if k == 0 else []),
                    "Spekkhoggere" if k == 0 else None,
                )
    for omr, n in ((ROGNSUND, 4), (ALTAFJORD, 4), (SOROYSUND, 3), (LOPPA, 3)):  # niser i små grupper
        for _ in range(n):
            p = P.sjo(omr, 24, 40)
            if not p:
                continue
            yaw = r.uniform(0, 360)
            for k in range(r.randint(2, 4)):
                sett(
                    "nise",
                    p[0] + r.uniform(-4, 4),
                    M.SEA - 0.25,
                    p[1] + r.uniform(-4, 4),
                    yaw,
                    ["rs_liv", "rs_nise"],
                    (),
                    "Niser" if k == 0 else None,
                )
    sjo = R.Sjokart(ov["ground"], ov["water"], M.SEA, 8)
    M.log("Båtruter")
    rut = R.lag(linjer, G, P.T, sjo, M.log)
    for i, (nv, modell, n, plan, runde, stopp) in enumerate(rut):
        for k in range(n):
            t = int(runde * k / n)
            x, z, yaw = R.stilling(plan, t)
            sett(modell, x, H, z, yaw, ["rs_liv", f"rs_rute{i}", f"rs_s{t}"], ["rs_kjolvann"], nv if k == 0 else None)
            start.append(t)
        kaier.update({s[0]: s[1:] for s in stopp})
    # frie båter: (modell, område, antall, klaring, fart, største lengde)
    navn = dict(
        frakteskip="Frakteskip",
        bronnbat="Brønnbåt",
        seilbat="Seilbåt",
        sjark_bla="Sjark",
        sjark_hvit="Sjark",
        sjark_rod="Sjark",
    )
    fart = {1: 0.6, 2: 1.1, 3: 1.9}
    for kind, omr, n, klar, v, maks in (
        ("frakteskip", SOROYSUND, 2, 40, 1, 900),
        ("bronnbat", ROGNSUND, 1, 24, 1, 500),
        ("seilbat", LOPPA, 2, 16, 1, 400),
        ("sjark_bla", LOPPA, 3, 16, 1, 300),
        ("sjark_rod", LOPPA, 2, 16, 1, 300),
        ("seilbat", ROGNSUND, 3, 16, 1, 400),
        ("seilbat", ALTAFJORD, 4, 16, 1, 400),
        ("seilbat", SOROYSUND, 2, 16, 1, 400),
        ("sjark_bla", ROGNSUND, 3, 16, 1, 300),
        ("sjark_hvit", ROGNSUND, 3, 16, 1, 300),
        ("sjark_rod", ROGNSUND, 3, 16, 1, 300),
        ("sjark_bla", SOROYSUND, 3, 16, 1, 300),
        ("sjark_hvit", ALTAFJORD, 4, 16, 1, 300),
        ("sjark_rod", SOROYSUND, 3, 16, 1, 300),
    ):
        for _ in range(n):
            q = P.rute(omr, klar, fart[v], maks)
            if q:
                sett(kind, q[0], H, q[1], q[2], ["rs_liv", f"rs_fart{v}", f"rs_snu{q[3]}"], ["rs_kjolvann"], navn[kind])
    # oppdrettsanlegg: to rekker merder og en brønnbåt ved siden av. Plasseringen er oppdiktet.
    for omr, n in ((ROGNSUND, 2), (ALTAFJORD, 2), (SOROYSUND, 1)):
        for _ in range(n):
            p = P.sjo(omr, 48, 110)
            if not p:
                continue
            yaw = r.uniform(0, 180)
            a = math.radians(yaw)
            kart.append(utsikt(P, "Oppdrettsanlegg", p[0], M.SEA, p[1]))
            maaker.append(p)
            for i in range(4):
                for k in (-1, 1):
                    u, w = (i - 1.5) * 13.5, k * 7
                    x, z = p[0] - math.sin(a) * u + math.cos(a) * w, p[1] + math.cos(a) * u + math.sin(a) * w
                    sett("merd", x, H - 0.1, z, 0, [])
                    for _s in range(3):
                        E.append(liv.animal(M, "salmon", (x + r.uniform(-2, 2), M.SEA - 3, z + r.uniform(-2, 2)), r))
    for omr, n in ((ROGNSUND, 14), (SOROYSUND, 10), (ALTAFJORD, 14)):  # ekte Minecraft-dyr i sjøen
        for i in range(n):
            p = P.sjo(omr, 20, 30)
            if not p:
                continue
            for k in range(r.randint(3, 6)):
                kd = "dolphin" if i % 2 else "cod"
                E.append(liv.animal(M, kd, (p[0] + r.uniform(-4, 4), M.SEA - 3, p[1] + r.uniform(-4, 4)), r))
                antall[kd] = antall.get(kd, 0) + 1
    # ørn, rein og husdyr på begge sider av Rognsundet, og litt ellers
    ROCK = {
        int(M.B[k])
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
    GRONN = {int(M.B[k]) for k in ("grass_block", "moss_block", "podzol")}
    for la, lo, rad, n in (
        (70.34, 22.80, 6000, 5),
        (70.31, 23.15, 6000, 5),
        (70.56, 22.70, 14000, 3),
        (70.12, 22.95, 9000, 2),
        (70.45, 23.25, 9000, 3),
        (70.24, 21.95, 11000, 3),
        (70.33, 21.74, 3000, 1),
    ):
        for _ in range(n):
            q = P.land(la, lo, rad, lambda h, s: 25 < h < 110 and s in ROCK)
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
    for la, lo, rad, n in (
        (70.335, 22.90, 7000, 8),
        (70.45, 22.9, 16000, 6),
        (70.15, 23.1, 14000, 5),
        (70.33, 21.65, 9000, 5),
    ):
        for _ in range(n):
            x, z = (c + r.uniform(-1, 1) * rad / G.s for c in P.blokk(la, lo))
            g = max(
                P.bakke(min(max(x + a, 0), G.W - 1), min(max(z + b, 0), G.H - 1))[0]
                for a in range(-48, 49, 16)
                for b in range(-48, 49, 16)
            )
            y = max(g, M.SEA) + r.uniform(10, 26)
            if y < 316 and 60 < x < G.W - 60 and 60 < z < G.H - 60:
                sett("orn", x, y, z, r.uniform(0, 360), ["rs_liv", "rs_orn"])
    for navn_, x, z in [
        (t["name"], *G.cell(a, b))
        for a, b, t in names
        if t["kind"] in ("Grend", "Bygdelag (bygd)", "Tettsted", "Tettbebyggelse")
    ]:
        if not (40 < x < G.W - 40 and 40 < z < G.H - 40) or r.random() > 0.5:
            continue
        for _ in range(r.randint(2, 4)):
            xx, zz = x + r.uniform(-30, 30), z + r.uniform(-30, 30)
            g, w, s = P.bakke(xx, zz)
            if w <= g and s in GRONN and 0 < g - M.SEA < 25:
                kd = r.choice(("sheep", "sheep", "sheep", "rabbit"))
                E.append(liv.animal(M, kd, (math.floor(xx / 2) * 2 + 0.5, g + 1.2, math.floor(zz / 2) * 2 + 0.5), r))
                antall[kd] = antall.get(kd, 0) + 1
    for x, z in [*maaker, *kaier.values()]:  # måker over merder og kaier
        for _ in range(r.randint(3, 6)):
            xx, zz = x + r.uniform(-8, 8), z + r.uniform(-8, 8)
            g, w, _s = P.bakke(xx, zz)
            sett("maake", xx, max(g, M.SEA) + r.uniform(8, 14), zz, r.uniform(0, 360), ["rs_liv", "rs_maake"])
    lavt = (ov["ground"][::1, ::1] == M.SEA + 1) & (ov["water"] < 0)
    sj = ndi.uniform_filter((ov["water"] == M.SEA).astype(np.float32), 9) > 0.8
    zz, xx = np.nonzero(lavt & sj)
    del lavt, sj
    for k in r.sample(range(zz.size), min(45, zz.size)):  # sel på små skjær
        x, z = float(xx[k] * 2 + 1), float(zz[k] * 2 + 1)
        for q in range(r.randint(1, 3)):
            a, b = x + r.uniform(-1, 1) * q, z + r.uniform(-1, 1) * q
            g, w, _s = P.bakke(a, b)
            if w <= g:
                sett("sel", a, g + 1.0, b, r.uniform(0, 360), [], (), "Sel" if q == 0 else None)
    for a, b, t in names:  # fyrlyktene står der de faktisk står
        if t["kind"] != "Fyrlykt":
            continue
        x, z = (float(v) for v in G.cell(a, b))
        if 10 < x < G.W - 10 and 10 < z < G.H - 10 and ov["vekt"][int(z) // 2, int(x) // 2]:
            g, w, _s = P.bakke(x, z)
            sett("fyr", x, max(g + 1.0, H if w > g else -99), z, 0, [])
    return E, antall, kart, rut, start


def utsikt(P, navn, x, y, z):
    """Kartmerke med et sted å stå: (navn, x, z, tx, ty, tz). Punktet ligger litt unna, over bakken og over trærne."""
    tx, tz = min(max(x - 14, 1), P.G.W - 2), z
    i, j = int(tz) // 2, int(tx) // 2
    g = max(int(P.ov["ground"][max(0, i - 3) : i + 4, max(0, j - 3) : j + 4].max()), P.M.SEA)
    return navn, x, z, tx, max(g + 6, int(y) + 5), tz


def baater_ved_land(M, P_, steder, r):
    """Vanlige robåter spilleren kan bruke, i sjøkanten ved bygdene."""
    ut = []
    for navn, x, z in steder:
        w, g = P_.ov["water"], P_.ov["ground"]
        i, j = int(z) // 2, int(x) // 2
        q = 120
        z0, x0 = max(0, i - q), max(0, j - q)
        s = (w[z0 : i + q, x0 : j + q] == M.SEA) & (g[z0 : i + q, x0 : j + q] < M.SEA - 1)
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
                    "Pos": [float((xx[n] + x0) * 2 + 1), M.SEA + 1.0, float((zz[n] + z0) * 2 + 1)],
                    "Motion": [0.0, 0.0, 0.0],
                    "Rotation": [M.F32(r.uniform(0, 360)), M.F32(0)],
                    "UUID": M.IA(r.randrange(-(2**31), 2**31) for _ in range(4)),
                    "Tags": ["rs_robat"],
                }
            )
    return ut


# Reisemål i reiseboka: (navn i boka, Kartverkets stedsnummer). Nummeret er entydig, navnet er det ikke.
STEDER = [
    ("Hakkstabben", 141926),
    ("Pollen", 565888),
    ("Altneset", 565906),
    ("Store Kvalfjord", 80908),
    ("Lille Kvalfjord", 383921),
    ("Lillebukt", 141109),
    ("Store Bekkarfjord", 154613),
    ("Storekorsnes", 19539),
    ("Nyvoll", 201537),
    ("Årøya", 868601),
    ("Talvik", 19801),
    ("Kåfjord", 930448),
    ("Alta", 625468),
    ("Langfjordbotn", 201574),
    ("Øksfjord", 929466),
    ("Nuvsvåg", 688251),
    ("Bergsfjord", 201340),
    ("Langfjordhamn", 808266),
    ("Sør-Tverrfjord", 930392),
    ("Sandland", 686266),
    ("Loppa", 46151),
    ("Andsnes", 19121),
    ("Hasvik", 808300),
    ("Breivikbotn", 202353),
    ("Sørvær", 384697),
    ("Hammerfest", 445004),
    ("Øksfjordjøkelen", 564260),
    ("Seilandsjøkelen", 504025),
    ("Seilandstuva", 626073),
    ("Kommagaksla", 262099),
]
EKSTRA = [("Rognsundet", 70.316, 22.9926), ("Ametysthula", 70.5128, 22.125)]


def reisemaal(P, names):
    """(navn, x, y, z) for alle reisemålene, med fri plass over bakken. Et sted som ikke finnes, stopper byggingen."""
    nr = {t.get("id"): (x, y) for x, y, t in names}
    ut = []
    G, ov = P.G, P.ov
    mangler = [n for n, k in STEDER if k not in nr]
    if mangler:
        raise RuntimeError(f"Reisemål uten treff i stedsnavnregisteret: {', '.join(mangler)}")
    for navn, x, z in [(n, *(float(v) for v in G.cell(*nr[k]))) for n, k in STEDER] + [
        (n, *P.blokk(la, lo)) for n, la, lo in EKSTRA
    ]:
        if not (20 < x < G.W - 20 and 20 < z < G.H - 20):
            raise RuntimeError(f"{navn} ligger utenfor verdenen")
        i, j = int(z) // 2, int(x) // 2
        ut.append(
            (navn, int(x), int(max(ov["ground"][i - 3 : i + 4, j - 3 : j + 4].max(), ov["water"][i, j])) + 9, int(z))
        )
    return ut


def fullfor(M, G, ov, names, world, tmp, tall, linjer):
    log = M.log
    world = Path(world)
    log("Setter ut hvaler, båter og dyr")
    E, antall, livkart, rut, start = befolk(M, G, ov, names, linjer)
    P = Plass(M, G, ov, 7)
    steder = reisemaal(P, names)
    f = {q[0]: q for q in reversed(livkart)}
    ekstra = [
        (n, *(int(v) for v in f[n][3:]))
        for n in ("Knølhval", "Spekkhoggere", "Reinflokk", "Oppdrettsanlegg", "AltafjordXpressen")
        if n in f
    ]
    flyt = baater_ved_land(M, P, [(n, x, z) for n, x, _, z in steder[:26]], P.r)
    E += flyt
    antall["robåt"] = len(flyt)
    turns = sorted({int(t[6:]) for e in E for t in e.get("Tags", []) if t.startswith("rs_snu")})
    liv.datapack(world, turns, [(q[3], q[4]) for q in rut], start)
    B_ = lambda t: (t, True, "dark_blue")
    T_ = lambda t: (t, False, "black")
    liv.reisebok(
        world,
        steder + ekstra,
        [
            [
                B_("Rognsund\n\n"),
                T_(
                    "Stjernøya, Seiland, Sørøya og Loppa, med Altafjorden mellom fjellene.\n\n1 blokk er 4 meter.\n\nTrykk mellomrom to ganger for å fly. Bla om for å reise."
                ),
            ],
            [
                B_("I sjøen\n\n"),
                T_(
                    "Knølhval, finnhval og spekkhogger går i ring og puster hvert 40. sekund. Noen hopper.\n\nAltafjordXpressen, fergene og kystskipet følger de virkelige rutene."
                ),
            ],
            [
                B_("På land\n\n"),
                T_(
                    "Rein på vidda, ørn over sundet, sel på skjærene og sau i bygdene.\n\nSkiltene har norsk navn foran og samisk bak.\n\nDyr og anlegg er oppdiktet. Fjell, vann, veier og fyrlykter er ekte."
                ),
            ],
        ],
    )
    liv.write_entities(M, world, E)
    log("  " + ", ".join(f"{v} {k}" for k, v in sorted(antall.items(), key=lambda q: -q[1])))
    x, z = P.blokk(*M.SPAWN[1:])
    i, j = int(z) // 2, int(x) // 2
    q = 60
    g, w = ov["ground"][i - q : i + q, j - q : j + q], ov["water"][i - q : i + q, j - q : j + q]
    ok = (w <= g) & (g > M.SEA) & (np.abs(ndi.maximum_filter(g, 3) - ndi.minimum_filter(g, 3)) < 2)
    zz, xx = np.nonzero(ok)
    k = np.argmin((zz - q) ** 2 + (xx - q) ** 2)
    sx, sz = int(xx[k] + j - q) * 2, int(zz[k] + i - q) * 2
    sp = (sx, int(g[zz[k], xx[k]]) + 3, sz)
    M.level_dat(world, "Rognsund", sp, -64, 320, 40, G.W, G.H, False, [liv.DP])
    M.manifest(world, G, sp, {"antall": {**antall, "trær": tall[0], "hus": tall[1], "skilt": tall[2]}})
    (Path(tmp) / "kart.json").write_text(
        json.dumps(
            dict(
                steder=steder,
                liv=[(q[0], *(round(v) for v in q[1:])) for q in livkart],
                ruter=[
                    dict(
                        navn=q[0],
                        linje=[(round(b[1]), round(b[2])) for b in q[3][::4]],
                        stopp=[(s[0], round(s[1]), round(s[2])) for s in q[5]],
                    )
                    for q in rut
                ],
            ),
            ensure_ascii=False,
        ),
        encoding="utf8",
    )
    return sp


def oversikt(M, G, cg, dem, ov, names, world, ut, tmp, kartmappe=None):
    """Kartbilde, panorama, ikon, kildeliste og data til det interaktive kartet. kartmappe brukes av prøvebygg, så kartet på nett ikke endres."""
    from PIL import Image
    from . import lag_kart

    g, w, s = ov["ground"], ov["water"], ov["surf"]
    H, W = g.shape
    st = 2
    img = np.empty((H // st, W // st, 3), np.uint8)
    for z in range(0, H, 1024):
        a, b = max(0, z - st), min(H, z + 1024 + st)
        q = np.asarray(g[a:b:st, ::st]).astype(np.float32)
        v = np.asarray(w[a:b:st, ::st])
        c = M.CMAP[s[a:b:st, ::st]]
        wet = v > q
        d = np.clip((v - q) / 60, 0, 1)[..., None]
        c = np.where(wet[..., None], np.float32([70, 125, 165]) * (1 - d) + np.float32([18, 38, 80]) * d, c)
        gz, gx = np.gradient(np.where(wet, v, q))
        c = c * np.clip(1 + 0.32 * (gx + gz) / np.sqrt(1 + (gx * gx + gz * gz) / 4), 0.45, 1.45)[..., None]
        n = min(1024, H - z) // st
        img[z // st : z // st + n] = np.clip(c, 0, 255).astype(np.uint8)[(z - a) // st : (z - a) // st + n]
    png = Path(ut) / "Rognsund_1-4_kart.png"
    im = Image.fromarray(img)
    im.save(png)
    k = 4
    x, z = (int(v) // (2 * st) for v in G.cell(*M.to_local().transform(22.95, 70.34)))
    im.crop((x - 500, z - 500, x + 500, z + 500)).resize((64, 64)).save(Path(world) / "icon.png")
    top = np.maximum(g[::st, ::st], w[::st, ::st]).astype(np.float32) / k
    hav, M.SEA = M.SEA, M.SEA / k - 1 + 1 / k
    try:
        P = lambda la, lo, y: (*(float(v) / k for v in G.cell(*M.to_local().transform(lo, la))), y / k)
        M.panorama(top, img, Path(ut) / "Rognsund_panorama.jpg", P(70.205, 23.02, 430), P(70.33, 22.96, 150), far=6000)
        M.panorama(
            top, img, Path(ut) / "Altafjorden_panorama.jpg", P(70.30, 23.03, 520), P(70.10, 23.12, 130), far=6000
        )
    finally:
        M.SEA = hav
    d = json.loads((Path(tmp) / "kart.json").read_text(encoding="utf8"))
    kartmappe and kartmappe.mkdir(parents=True, exist_ok=True)
    lag_kart.skriv(
        "rognsund",
        G,
        cg,
        dem,
        names,
        png,
        **({"ut": kartmappe} if kartmappe else {}),
        tillegg=d["liv"],
        ruter=d["ruter"],
        bakke=ov,
    )
    (Path(world) / "KILDER.txt").write_text(
        "Rognsund 1:4. Stjernøya, Seiland, Sørøya og Loppa med Altafjorden, Rognsundet og Sørøysundet. Nord er opp (negativ Z).\n\nTerreng, kyst, vann, trær, hus, veier, breer, båtruter, stedsnavn: © Kartverket, CC BY 4.0\nBilde: Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017)\nDybder: EMODnet Bathymetry Consortium, CC BY 4.0. Ikke for navigasjon.\nHvaler, dyr, småbåter og oppdrettsanlegg er oppdiktet.\nVerdener publisert av Minecraft-worlds har lisensen CC BY 4.0. Krediter prosjektet og kildene over: https://github.com/egkristi/Minecraft-worlds\n",
        encoding="utf8",
    )
