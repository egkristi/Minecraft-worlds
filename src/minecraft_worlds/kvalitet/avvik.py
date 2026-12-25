# SPDX-License-Identifier: Apache-2.0
"""Hvert avvik kontrollen finner, med stedet det er på. Nettkartet viser dem i et eget lag.

Antallet i kartet er det samme som i rapporten, for begge kommer fra den samme listen."""

import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..kart.nettkart import utsikt
from ..konfigurasjon import Oppsett
from ..motor.rutenett import Grid, til_lokal

# slaget -> (det som står i kartet, det verdenen er målt mot)
SLAG = {
    "bekk": ("Bekk som stopper", "blokkene, som skal føre den til havet"),
    "vann": ("Vann som ikke er i kartet", "N50"),
    "hus_mangler": ("Registrert bygning uten hus", "Matrikkelen"),
    "hus_i_vann": ("Hus i vann", "blokkene rundt huset"),
    "hus_storrelse": ("Stor bygning med feil størrelse", "grunnflaten i N50"),
    "vei": ("Brudd på bilvei", "Vegnett"),
    "sti": ("Brudd på sti", "N50"),
    "bro": ("Bro med hull", "Vegnett"),
    "kai": ("Kai uten land", "blokkene rundt kaia"),
    "stopp": ("Stopp uten et sted å gå i land", "kaiene og stranda"),
    "dyr": ("Dyr som står feil", "blokkene rundt dyret"),
    "sted": ("Sted uten plass til en spiller", "blokkene på stedet"),
}


@dataclass(frozen=True)
class Avvik:
    slag: str
    x: float  # blokker
    z: float
    tekst: str


def tabell(avvik: Iterable[Avvik]) -> str:
    """Antallet av hvert slag, i samme rekkefølge som i SLAG."""
    n = Counter(q.slag for q in avvik)
    rader = "".join(f"| {navn} | {mot} | {n[k]} |\n" for k, (navn, mot) in SLAG.items() if n[k])
    return f"| Avvik | Målt mot | Antall |\n|---|---|---|\n{rader}" if rader else "Ingen avvik.\n"


def omrader(o: Oppsett, G: Grid) -> list[dict]:
    """Områdene noen har gått over for hånd, med hjørnene i blokker."""
    T, ut = til_lokal(G.proj), []
    for fil in o.data.get("kontrollert", []):
        for f in json.loads(Path(fil).read_text(encoding="utf8"))["features"]:
            g = f["geometry"]
            for ring in [p[0] for p in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"])]:
                x, z = G.cell(*T.transform(*np.array(ring)[:, :2].T))
                ut.append({**f["properties"], "flate": np.stack([x, z], 1).round().astype(int).tolist()})
    return ut


def skriv(fil: Path, avvik: list[Avvik], o: Oppsett, G: Grid, bakke: dict[str, np.ndarray], hav: int, maalt: str):
    """Filen kartet leser. Høyden er over bakken, så den som teleporterer dit, ser stedet ovenfra."""
    rader = [(q.slag, x := int(q.x), utsikt(bakke, x, z := int(q.z), hav), z, q.tekst) for q in avvik]
    d = dict(maalt=maalt, slag={k: SLAG[k] for k in SLAG if any(q.slag == k for q in avvik)}, avvik=rader, omrader=omrader(o, G))  # fmt: skip
    fil.parent.mkdir(parents=True, exist_ok=True)
    fil.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
