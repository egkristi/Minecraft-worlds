# SPDX-License-Identifier: Apache-2.0
"""verden.json: hvor verdenen ligger på kloden, og hva den er bygget av."""

import hashlib
import json
import time
from pathlib import Path

from .kilder import bilde, hoyde, sjo, stedsnavn
from .minecraft.versjon import MCNAME


def kildehash(deler: tuple[str, ...] = (".",), param=None) -> str:
    """Kort hash av kildefilene i deler av pakken, og av parameterne. Samme hash gir samme verden."""
    h = hashlib.sha256()
    rot = Path(__file__).parent
    filer = {p for d in deler for p in ([rot / d] if (rot / d).is_file() else (rot / d).rglob("*.py"))}
    for n, p in sorted((p.relative_to(rot).as_posix(), p) for p in filer):
        h.update(n.encode() + p.read_bytes())
    h.update(repr(param).encode())
    return h.hexdigest()[:12]


def manifest(world, omr, g, spawn, extra=None):
    """verden.json: hvor verdenen ligger på kloden, og hva den er bygget av. Brukes av gps.py og kartet."""
    kode = kildehash()
    d = dict(
        navn=omr.navn,
        meter_per_blokk=g.s,
        projeksjon=omr.proj,
        nordvest=[g.w, g.n],
        storrelse=[g.W, g.H],
        havnivaa_y=omr.hav,
        start=list(spawn),
        minecraft=MCNAME,
        bygget=time.strftime("%Y-%m-%d"),
        generator=kode,
        kilder={
            "terreng og overflate": hoyde.WCS_DTM,
            "dybder": sjo.WCS_SEA,
            "bilde": bilde.EOX,
            "stedsnavn": stedsnavn.NAVN,
        },
        **(extra or {}),
    )
    (Path(world) / "verden.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf8")
