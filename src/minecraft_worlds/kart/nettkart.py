# SPDX-License-Identifier: Apache-2.0
"""Lager data til det interaktive kartet i docs/ for en ferdig verden.

minecraft-worlds kart <verden>
"""

import argparse
import base64
import json
import math
import zlib
from pathlib import Path

import numpy as np

from ..kilder import oyeblikksbilde
from ..konfigurasjon import Konfigurasjonsfeil, Oppsett
from ..logg import log
from ..motor.rutenett import LAND_M, Grid, naermeste_land
from ..valg import legg_til, oppsett_fra

VIS = {
    "By": 1,
    "Tettsted": 1,
    "Tettbebyggelse": 1,
    "Bygdelag (bygd)": 2,
    "Grend": 2,
    "Isbre": 2,
    "Fjord": 2,
    "Sund i sjø": 1,
    "Øy i sjø": 2,
    "Fjell": 3,
    "Topp": 3,
    "Kirke": 3,
    "Fyrlykt": 4,
    "Ferjekai": 3,
    "Flyplass": 3,
    "Vann": 4,
    "Vik i sjø": 5,
    "Nes i sjø": 5,
    "Dal": 4,
    "Ås": 5,
    "Tjern": 6,
}


NAER_M = 100  # så langt fra den nærmeste cellen med land i høydemodellen skal det være land i verdenen


def _utsnitt(bakke: dict[str, np.ndarray], x: float, z: float, r: int) -> tuple[np.ndarray, np.ndarray]:
    """Bakken og vannet innenfor r halve blokker."""
    i, j = int(z) // 2, int(x) // 2
    q = np.s_[max(0, i - r) : max(0, i + r + 1), max(0, j - r) : max(0, j + r + 1)]
    return bakke["ground"][q], bakke["water"][q]


def utsikt(bakke: dict[str, np.ndarray], x: int, z: int, hav: int) -> int:
    """En høyde over bakken og vannet rundt en blokk."""
    g, w = _utsnitt(bakke, x, z, 3)
    return min(318, max(int(g.max(initial=hav)), int(w.max(initial=hav))) + 7)


LANDCELLE = 64  # blokker i hver celle i landkartet reiseplanleggeren går etter


def landkart(bakke: dict[str, np.ndarray]) -> dict:
    """Hvor det er land, i grove celler med én bit for hver, rad for rad fra nord. Halve cellen må være over vann."""
    k = LANDCELLE // 2
    land = bakke["ground"] >= bakke["water"]
    h, b = (math.ceil(v / k) for v in land.shape)
    hel = np.zeros((h * k, b * k), bool)
    hel[: land.shape[0], : land.shape[1]] = land
    biter = np.packbits(hel.reshape(h, k, b, k).mean((1, 3)) >= 0.5)
    return {"celle": LANDCELLE, "bredde": b, "hoyde": h, "biter": base64.b64encode(biter.tobytes()).decode()}


HOYDECELLE = 8  # blokker i hver celle i høydefilen


def hoydefil(bakke: dict[str, np.ndarray], hav: int) -> tuple[dict, bytes]:
    """Høydene til høydeprofilen i kartet: den høyeste blokken over havet i hver celle, rad for rad fra nord.

    Lagret som forskjellen fra cellene til venstre og over, 0, -1, 1, -2 … som 0, 1, 2, 3 …, med alle de lave bytene først.
    Da blir filen en tredel mindre enn med bare forskjellene bortover."""
    k = HOYDECELLE // 2
    topp = np.maximum(bakke["ground"], bakke["water"]).astype(np.int16) - hav
    h, b = (v // k for v in topp.shape)
    celler = topp[: h * k, : b * k].reshape(h, k, b, k).max((1, 3)).clip(0)
    trinn = np.diff(np.diff(celler, axis=1, prepend=0), axis=0, prepend=0)
    trinn = (trinn << 1 ^ trinn >> 15).astype("<i2")
    data = trinn.view(np.uint8).reshape(-1, 2).T.tobytes()
    return {"celle": HOYDECELLE, "bredde": b, "hoyde": h}, zlib.compress(data, 9)


def rutene(ruter: list[dict], bakke: dict[str, np.ndarray], hav: int) -> list[dict]:
    """Båtrutene slik nettkartet vil ha dem, der hver kai har fått en høyde du kan settes ned fra."""
    med_hoyde = lambda p: p and [p[0], utsikt(bakke, p[0], p[1], hav), p[1]]
    return [q | ({"kai": [med_hoyde(p) for p in q["kai"]]} if "kai" in q else {}) for q in ruter]


class Steder:
    """Svarer på om et sted i stedsnavnregisteret er med i den ferdige verdenen.

    Stedet hører til landet det ligger nærmest. Er det landet ikke bygget, er heller ikke fjorden, vika eller kirken der."""

    def __init__(self, G: Grid, cg: Grid, hoyder: np.ndarray, bakke: dict[str, np.ndarray], hav: int):
        self.G, self.cg, self.bakke, self.hav = G, cg, bakke, hav
        self.til_land = naermeste_land(hoyder > LAND_M)

    def med(self, x: float, y: float) -> bool:
        """x og y er meter."""
        cx, cz = (int(v) for v in self.cg.cell(x, y))
        if not (0 <= cx < self.cg.W and 0 <= cz < self.cg.H):
            return False
        lz, lx = (int(v) for v in self.til_land[:, cz, cx])
        cg, G = self.cg, self.G
        bx, bz = G.cell(cg.w + (lx + 0.5) * cg.s, cg.n - (lz + 0.5) * cg.s)
        g, w = _utsnitt(self.bakke, bx, bz, math.ceil(NAER_M / (2 * G.s)))
        return bool(((g >= w) | (w > self.hav)).any())  # midt i et stort vann er det ikke land, men vannet er bygget


def skriv(verden, omr, g, cg, hoyder, names, bilde, ut, bakke, tillegg=None, ruter=None) -> int:
    """Skriver bildet og dataene, og gir antall steder. bakke er høydelagene til den ferdige verdenen i halv oppløsning."""
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(bilde).convert("RGB")
    im.thumbnail((3600, 3600))
    im.save(ut / f"{verden}.jpg", quality=84)
    navn, borte = [], 0
    her = Steder(g, cg, hoyder, bakke, omr.hav)
    for x, y, t in names:
        v = VIS.get(t["kind"])
        cx, cz = (int(q) for q in g.cell(x, y))
        if v is None or not (0 <= cx < g.W and 0 <= cz < g.H):
            continue
        if not her.med(x, y):
            borte += 1
            continue
        ty = utsikt(bakke, cx, cz, omr.hav)
        navn.append([t["name"], t["sami"] if t["sami"] != t["name"] else "", t["kind"], cx, ty, cz, v, t.get("id", 0)])
    navn.sort(key=lambda q: (q[6], q[0]))
    d = dict(
        navn=omr.navn,
        bredde=g.W,
        hoyde=g.H,
        nv=[g.w, g.n],
        s=g.s,
        proj=g.proj,
        steder=navn,
        liv=tillegg or [],
        ruter=rutene(ruter or [], bakke, omr.hav),
    )
    d["hoyder"], data = hoydefil(bakke, omr.hav)
    (ut / "hoyder").mkdir(exist_ok=True)
    (ut / "hoyder" / f"{verden}.bin").write_bytes(data)
    if any("avganger" in q for q in d["ruter"]):
        d["land"] = landkart(bakke)
    (ut / f"{verden}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    skriv_listen(ut)
    log(f"Kartet på nett: {len(navn)} steder. {borte} er utelatt, for landet de hører til, er ikke med i verdenen")
    return len(navn)


def skriv_listen(mappe: Path) -> None:
    """Verdenene som har kart i mappen, den største først, til menyen i kartet."""
    alle = {f.stem: json.loads(f.read_text(encoding="utf8")) for f in sorted(mappe.glob("*.json"))}
    alle = dict(sorted(alle.items(), key=lambda q: -q[1]["bredde"] * q[1]["hoyde"] * q[1]["s"] ** 2))
    navn = {k: d["navn"] for k, d in alle.items()}
    km = {k: [round(d[n] * d["s"] / 1000) for n in ("bredde", "hoyde")] for k, d in alle.items()}
    tekst = lambda q: json.dumps(q, ensure_ascii=False)
    (mappe / "verdener.js").write_text(f"const VERDENER = {tekst(navn)}, KM = {tekst(km)};\n", encoding="utf8")


def lag(o: Oppsett, bilde: Path | None = None) -> int:
    """Dataene til en ferdig verden i ut, lest fra regionfilene. Gir antall steder."""
    from ..kvalitet import maaling  # leser regionfilene, og trenger bygger.py, som trenger denne filen
    from ..steder import finn

    ut = o.mappe("ut")
    region, bilde = ut / o.verdensmappe / "region", bilde or ut / f"{o.verdensmappe}_kart.png"
    for fil in (region, bilde):
        if not fil.exists():
            raise Konfigurasjonsfeil(f"Fant ikke {fil}. Bygg {o['navn']} først.")
    sted = finn(o, oyeblikksbilde.apne(o, oyeblikksbilde.HELE, siste=None))
    kart = ut / o.arbeidsmappe / "kart.json"
    d = json.loads(kart.read_text(encoding="utf8")) if kart.exists() else {}
    mappe = o.mappe("nettkart")
    mappe.mkdir(parents=True, exist_ok=True)
    bakke = maaling.hoydene(region, sted.G, sted.omr.hav, sted.havbunn, o.prosesser)
    return skriv(o.verden, sted.omr, sted.G, sted.cg, sted.hoyder, sted.navn, bilde, mappe, bakke, d.get("liv"), d.get("ruter"))  # fmt: skip


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="minecraft-worlds kart", description="Lager dataene til kartet på nett av en ferdig verden."
    )
    ap.add_argument("verden", help="navnet på en mappe i verdener")
    ap.add_argument("--bilde", type=Path, help="kartbildet, når det ikke ligger ved siden av verdenen i ut")
    legg_til(ap, "ut", "cache", "skala", "prosesser")
    a = ap.parse_args(argv)
    lag(oppsett_fra(a, a.verden), a.bilde)


if __name__ == "__main__":
    main()
