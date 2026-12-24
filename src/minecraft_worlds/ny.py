# SPDX-License-Identifier: Apache-2.0
"""minecraft-worlds ny: lager mappen for et nytt sted, med en gyldig verden.yaml."""

import argparse
from pathlib import Path

from .konfigurasjon import Konfigurasjonsfeil, les_oppsett

MAL = """# SPDX-License-Identifier: Apache-2.0
# Alle nøklene er beskrevet i docs/konfigurasjon.md. Se hva som gjelder:  uv run minecraft-worlds vis {mappe}
skjema: 1
navn: {navn}
utsnitt:
  type: radius                      # også oy, boks, kommuner, polygon eller ramme
  punkt: {{lat: {lat}, lon: {lon}}}
  radius_m: {radius}
rettelser: [rettelser.geojson]      # egne hus, veier, kaier og skilt
"""


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="minecraft-worlds ny", description="Lager mappen for et nytt sted.")
    ap.add_argument("mappe", help="navnet på mappen, med a-z, tall og understrek")
    ap.add_argument("--punkt", required=True, metavar="LAT,LON", help="midt i stedet, for eksempel 58.3405,8.5934")
    ap.add_argument("--radius", type=float, default=3000, help="meter fra punktet til kanten (standard: 3000)")
    ap.add_argument("--navn", help="navnet i spillet (standard: mappen med stor forbokstav)")
    ap.add_argument("--konfigurasjon", type=Path, help="en annen fil enn configuration.yaml i denne mappen eller over")
    a = ap.parse_args(argv)
    try:
        lat, lon = map(float, a.punkt.split(","))
    except ValueError:
        raise Konfigurasjonsfeil(
            f"--punkt er «{a.punkt}», men skal være LAT,LON, for eksempel 58.3405,8.5934."
        ) from None
    o = les_oppsett(a.konfigurasjon)
    if not a.mappe.replace("_", "").isalnum() or not a.mappe.isascii() or a.mappe != a.mappe.lower():
        raise Konfigurasjonsfeil(f"«{a.mappe}» kan ikke brukes som mappe. Bruk a-z, tall og understrek.")
    mappe = o.mappe("verdener") / a.mappe
    if mappe.exists():
        raise Konfigurasjonsfeil(f"{mappe} finnes fra før, og blir ikke endret.")
    navn = a.navn or a.mappe.replace("_", " ").capitalize()
    mappe.mkdir(parents=True)
    tekst = MAL.format(mappe=a.mappe, navn=_yaml(navn), lat=lat, lon=lon, radius=f"{a.radius:g}")
    (mappe / "verden.yaml").write_text(tekst, encoding="utf8")
    (mappe / "rettelser.geojson").write_text('{"type": "FeatureCollection", "features": []}\n', encoding="utf8")
    try:
        les_oppsett(o.fil, a.mappe)
    except Konfigurasjonsfeil:  # tallene var ugyldige: ikke etterlat en mappe som ikke virker
        for p in mappe.iterdir():
            p.unlink()
        mappe.rmdir()
        raise
    print(f"Laget {mappe / 'verden.yaml'}. Hent kartdata og bygg med: uv run minecraft-worlds alt {a.mappe}")


def _yaml(navn: str) -> str:
    """Navnet i anførselstegn, så alt som kan skrives, er tekst."""
    return '"' + navn.replace("\\", "\\\\").replace('"', '\\"') + '"'
