# SPDX-License-Identifier: Apache-2.0
"""Alle stegene etter hverandre: hent, bygg, kontroller og pakk. Stopper ved det første som ikke går.

uv run minecraft-worlds alt <verden>       de samme argumentene som bygg og hent
"""

from . import bygging, henting, kvalitet, pakking
from .logg import log


def main(argv=None) -> int:
    ap = bygging.argumenter("alt")
    henting.legg_til_kontroll(ap)
    a = ap.parse_args(argv)
    o = bygging.les_stedet(a)
    if not a.siste and (kode := henting.kjor(a, o)):
        return kode
    verden = bygging.kjor(a, o)
    if a.bare_terreng or a.bare_ruter:
        log("Et prøvebygg kontrolleres og pakkes ikke")
        return 0
    if o["utsnitt.type"] == "ramme":
        if feil := kvalitet.kontroller(o):
            return feil
    else:
        log("Kontrollen virker bare for verdener som bygges i ruter ennå")
    pakking.main([str(verden), str(o.mappe("ut") / "pakket"), "--en"])
    return 0
