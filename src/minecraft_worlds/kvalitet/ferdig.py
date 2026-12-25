# SPDX-License-Identifier: Apache-2.0
"""En ferdig verden, lest fra regionfilene, og kartdataene den måles mot."""

import json
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import numpy as np

from ..bygger import har_liv
from ..kilder import oyeblikksbilde
from ..kilder.cache import Cache
from ..kilder.kart import Kart
from ..konfigurasjon import Konfigurasjonsfeil, Oppsett
from ..logg import log
from ..motor.landskap import NOWATER
from ..motor.rutenett import Grid
from ..steder import Sted, finn
from . import dyr, maaling, n50, veier
from .terreng import Kyst


@dataclass
class Ferdig:
    o: Oppsett
    sted: Sted
    kart: Kart
    rot: Cache
    data: dict  # det byggingen la igjen i arbeidsmappen: steder, dyr og båter, anlegg og ruter
    n50: n50.Fasit | None
    dyrene: list
    veipunkter: list[veier.Veipunkter]  # bilveier og stier
    bakke: np.ndarray  # halv oppløsning
    vann: np.ndarray
    deler: list[maaling.Del] = field(default_factory=list)
    veisvar: list[np.ndarray] = field(default_factory=list)  # (y, hva) for hvert punkt i veipunkter
    punkter: dict[str, list] = field(default_factory=dict)  # Punkt for steder, liv og dyr. None der regionfilen mangler

    @property
    def G(self) -> Grid:
        return self.sted.G

    @property
    def hav(self) -> int:
        return self.sted.omr.hav

    @property
    def verden(self) -> Path:
        return self.o.mappe("ut") / self.o.verdensmappe

    @cached_property
    def manifest(self) -> dict:
        """verden.json."""
        return json.loads((self.verden / "verden.json").read_text(encoding="utf8"))

    @cached_property
    def sjo(self) -> np.ndarray:
        return self.vann == self.hav

    @cached_property
    def til_land(self) -> Kyst:
        return Kyst(self.sjo, self.G.s)

    def i_oversikten(self, lag: np.ndarray, x: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Verdien av et lag i 50 m-oversikten i hvert punkt. x og z er blokker."""
        return i_oversikten(self.sted, lag, x, z)


def i_oversikten(sted: Sted, lag: np.ndarray, x, z) -> np.ndarray:
    G, cg = sted.G, sted.cg
    return lag[
        np.clip(((cg.n - (G.n - np.asarray(z) * G.s)) / cg.s).astype(int), 0, cg.H - 1),
        np.clip(((G.w + np.asarray(x) * G.s - cg.w) / cg.s).astype(int), 0, cg.W - 1),
    ]


def les(o: Oppsett) -> Ferdig:
    """Leser verdenen i ut, og øyeblikksbildet den er bygget av."""
    verden = o.mappe("ut") / o.verdensmappe
    if not (verden / "region").is_dir() or not (verden / "verden.json").exists():
        raise Konfigurasjonsfeil(f"Fant ikke en ferdig {o['navn']} i {o.mappe('ut')}. Bygg den først.")
    d: dict = {"steder": [], "liv": [], "ruter": []}
    if har_liv(o):
        arbeid = o.mappe("ut") / o.arbeidsmappe / "kart.json"
        if not arbeid.exists():
            raise Konfigurasjonsfeil(f"Mangler {arbeid}, som byggingen legger igjen. Bygg {o['navn']} på nytt.")
        d = json.loads(arbeid.read_text(encoding="utf8"))
    rot = oyeblikksbilde.apne(o, oyeblikksbilde.HELE, siste=None)
    sted = finn(o, rot)
    kart = sted.kart()
    G, hav = sted.G, sted.omr.hav
    kilde = sted.kilder.objekter.get("n50")
    fasit = n50.les(kilde, sted.kommuner or [], G) if kilde else None
    med = lambda x, z: i_oversikten(sted, sted.vekt, x + 0.5, z + 0.5) > 0.98
    dyrene = dyr.les(verden)
    f = Ferdig(
        o, sted, kart, rot, d, fasit, dyrene, [veier.punktene(kart.line, G, med, stier) for stier in (False, True)],
        np.full((G.H // 2, G.W // 2), hav - sted.havbunn, np.int16), np.full((G.H // 2, G.W // 2), hav, np.int16),
    )  # fmt: skip
    _skann(f)
    return f


def _skann(f: Ferdig) -> None:
    """Leser alle regionene og fordeler svarene."""
    vei = np.concatenate([p.xz for p in f.veipunkter])
    sporsmaal = {
        "steder": np.array([q[1:4] for q in f.data["steder"]], np.int32).reshape(-1, 3),
        "liv": np.array([q[3:6] for q in f.data["liv"]], np.int32).reshape(-1, 3),
        "dyr": dyr.blokkene(f.dyrene),
    }
    punkter = np.concatenate(list(sporsmaal.values()))
    veiene, punktene = maaling.del_opp(vei, 1), maaling.del_opp(punkter, 2)
    ingen = np.zeros(0, int)
    oppgaver = maaling.regionene(f.verden / "region", f.G, f.hav)
    for oppg in oppgaver:
        k = oppg.rx, oppg.rz
        oppg.vei, oppg.punkter = vei[veiene.get(k, ingen)], punkter[punktene.get(k, ingen)]
    log(f"Leser {len(oppgaver)} regioner")
    veisvar = np.full((len(vei), 2), [0, maaling.BORTE], np.int32)
    svar: list = [None] * len(punkter)
    for d in maaling.alle(oppgaver, f.o.prosesser):
        her = np.s_[d.rz * 256 : d.rz * 256 + 256, d.rx * 256 : d.rx * 256 + 256]
        skrevet = d.bakke != NOWATER
        f.bakke[her][skrevet], f.vann[her][skrevet] = d.bakke[skrevet], d.vann[skrevet]
        k = d.rx, d.rz
        veisvar[veiene.get(k, ingen)] = d.vei
        for i, p in zip(punktene.get(k, ingen), d.punkter):
            svar[i] = p
        d.bakke = d.vann = np.zeros((0, 0), np.int16)  # ligger i f nå
        f.deler.append(d)
    skrevne = f.manifest.get("regioner")
    if skrevne is not None:  # resten er åpent hav. En fil som er skrevet og er borte, forblir umålt
        for i, (x, y, z) in enumerate(punkter.tolist()):
            if svar[i] is None and f"r.{x >> 9}.{z >> 9}.mca" not in skrevne and 0 <= x < f.G.W and 0 <= z < f.G.H:
                svar[i] = maaling.i_aapent_hav(y, f.hav)
    f.veisvar = np.split(veisvar, np.cumsum([len(p.xz) for p in f.veipunkter])[:-1])
    fra = 0
    for navn, q in sporsmaal.items():
        f.punkter[navn] = svar[fra : fra + len(q)]
        fra += len(q)
