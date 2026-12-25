# SPDX-License-Identifier: Apache-2.0
"""Fra konfigurasjonen til det motoren trenger."""

import json
import math
from pathlib import Path

from ..minecraft.blokker import B
from ..motor.omrade import Funn, Omrade, Punkt, Regler, Sone
from .oppsett import Oppsett
from .yamlfil import Konfigurasjonsfeil

LANGT_UNNA_KM = 500
VANLIG_HAV = 62  # som i en vanlig verden


def omrade(o: Oppsett, sentrum: Punkt) -> Omrade:
    """Stedet, med bergartssoner og funn fra filene."""
    geologi = o["geologi"]
    soner = []
    for _, p, g in _objekter(geologi.get("soner", []), sentrum):
        linje = [g["coordinates"]] if g["type"] == "Point" else g["coordinates"]
        bredde = p["radius_m"] if g["type"] == "Point" else p["halv_bredde_m"]
        soner.append(Sone(tuple((q[0], q[1]) for q in linje), bredde, p["bergart"]))
    funn = []
    for fil, p, g in _objekter(geologi.get("funn", []), sentrum):
        if p["blokk"] not in B:
            raise Konfigurasjonsfeil(f"{fil}: blokken {p['blokk']} er ikke i bruk. Den må inn i minecraft/blokker.py.")
        funn.append(Funn(p["navn"], (g["coordinates"][0], g["coordinates"][1]), p["blokk"]))
    return Omrade(
        o["navn"],
        sentrum,
        o.data.get("minecraft", {}).get("havniva_y", VANLIG_HAV),
        geologi["standard"],
        tuple(soner),
        tuple(funn),
        regler(o),
    )


def regler(o: Oppsett) -> Regler:
    """Det som er bestemt for stedet. Resten leser motoren av landskapet."""
    q = o.data.get("landskap", {})
    traer = q.get("traer", {})
    bestemt = {
        "hoyeste_tre_m": traer.get("hoyeste_m"),
        "tregrense_moh": traer.get("tregrense_moh"),
        "treslag": traer.get("slag"),
        "fjell_fra_moh": q.get("fjell_fra_moh"),
        "sno_fra_moh": q.get("sno_fra_moh"),
        "bekker": q.get("bekker"),
        "bygarder": q.get("bygarder"),
    }
    return Regler(**{k: v for k, v in bestemt.items() if v is not None})


def _objekter(filer: list[str], sentrum: Punkt):
    """(fil, egenskaper, geometri) for alt i filene. Stopper når noe ligger så langt unna at koordinatene må være snudd."""
    for fil in filer:
        for nr, f in enumerate(json.loads(Path(fil).read_text(encoding="utf8"))["features"]):
            g = f["geometry"]
            lon, lat = g["coordinates"][:2] if g["type"] == "Point" else g["coordinates"][0][:2]
            km = avstand_km(sentrum, (lon, lat))
            if km > LANGT_UNNA_KM:
                raise Konfigurasjonsfeil(
                    f"{Path(fil).parent.name}/{Path(fil).name}: objekt {nr + 1} ligger {km:.0f} km fra stedet. "
                    "GeoJSON skriver lengdegrad først: [22.66, 70.30]."
                )
            yield Path(fil).name, f["properties"], g


def avstand_km(a: Punkt, b: Punkt) -> float:
    """Storsirkelen mellom to punkter."""
    (x, y), (u, v) = ((math.radians(q) for q in p) for p in (a, b))
    h = math.sin((v - y) / 2) ** 2 + math.cos(y) * math.cos(v) * math.sin((u - x) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))
