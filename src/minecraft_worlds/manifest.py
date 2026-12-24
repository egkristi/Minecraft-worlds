# SPDX-License-Identifier: Apache-2.0
"""verden.json: hvor verdenen ligger på kloden, og hva den er bygget av."""

import hashlib
import json
import time
from pathlib import Path

from .kilder.lager import Del, sjekksum
from .kilder.oyeblikksbilde import Bilde
from .konfigurasjon import Oppsett

UTEN = ("mapper", "nett", "skjema", "lisenser", "kontroll")  # avgjør ikke hvordan verdenen blir
UTEN_BYGGING = ("prosesser", "overskriv")
UTEN_KILDE = ("kontroller_etter_dager", "hovedfeed", "cachenavn")


def kildehash(deler: tuple[str, ...] = (".",), param=None) -> str:
    """Kort hash av koden og kilderegisteret i deler av pakken, og av parameterne. Samme hash gir samme verden."""
    h = hashlib.sha256()
    rot = Path(__file__).parent
    filer = {
        p
        for d in deler
        for p in ([rot / d] if (rot / d).is_file() else (q for s in ("*.py", "*.yaml") for q in (rot / d).rglob(s)))
    }
    for n, p in sorted((p.relative_to(rot).as_posix(), p) for p in filer):
        h.update(n.encode() + p.read_bytes())
    h.update(repr(param).encode())
    return h.hexdigest()[:12]


def grunnlag(oppsett: Oppsett, valg: dict, bilde: Bilde | None = None) -> dict:
    """Alt som avgjør hvordan verdenen blir: koden, konfigurasjonen, filene den viser til, og kartdataene.

    valg er argumentene fra kommandolinjen som ikke står i konfigurasjonen. Verdenen deles med andre, så mapper på denne
    maskinen er ikke med."""
    filer: dict[str, str] = {}
    data = {k: v for k, v in oppsett.data.items() if k not in UTEN}
    data["bygging"] = {k: v for k, v in data["bygging"].items() if k not in UTEN_BYGGING}
    i_bruk = {n for navn in data["lag"].values() for n in navn}
    data["kilder"] = {
        n: {k: v for k, v in q.items() if k not in UTEN_KILDE} for n, q in data["kilder"].items() if n in i_bruk
    }
    ut = {
        "skjema": 1,
        "kode": kildehash(),
        "valg": valg,
        "konfigurasjon": _med_korte_stier(data, oppsett.rot, filer),
        "filer": dict(sorted(filer.items())),
    }
    if bilde:
        ut["kartdata"] = {"id": bilde.id, "hentet": bilde.tatt, "kilder": kildene(bilde)}
    innhold = {k: v for k, v in ut.items() if k != "kartdata"} | {"kartdata": bilde.id if bilde else ""}
    return {"versjon": hashlib.sha256(json.dumps(innhold, sort_keys=True).encode()).hexdigest()[:12], **ut}


def kildene(bilde: Bilde) -> dict[str, dict]:
    """Hver kilde i et øyeblikksbilde: hvor mange deler, et avtrykk av innholdet, og de nyeste datoene."""
    deler: dict[str, dict[str, Del]] = {}
    for (kilde, navn), d in sorted(bilde.deler.items()):
        deler.setdefault(kilde, {})[navn] = d
    ut = {}
    for kilde, q in deler.items():
        innhold = [[n, sorted((f, v.sha256) for f, v in d.filer.items())] for n, d in q.items()]
        ut[kilde] = {
            "deler": len(q),
            "avtrykk": hashlib.sha256(json.dumps(innhold).encode()).hexdigest()[:12],
            "hentet": max(d.hentet for d in q.values())[:10],
        }
        if endret := max(d.endret for d in q.values()):  # datoen hos kilden, når den oppgir en
            ut[kilde]["endret"] = endret[:10]
    return ut


def nye_kartdata(verden: Path, bilde: Bilde) -> list[str] | None:
    """Kildene som gir andre kartdata enn dem en ferdig verden er bygget av. None når verdenen ikke sier hva den er bygget av."""
    try:
        d = json.loads((verden / "verden.json").read_text(encoding="utf8"))["bygget_av"]["kartdata"]["kilder"]
    except (OSError, ValueError, KeyError):
        return None
    nye = kildene(bilde)
    return sorted(k for k in d.keys() | nye.keys() if d.get(k, {}).get("avtrykk") != nye.get(k, {}).get("avtrykk"))


def _med_korte_stier(v, rot: Path, filer: dict[str, str]):
    """Verdien med stier regnet fra prosjektmappen. Filene de viser til, føres opp i filer med sjekksum."""
    if isinstance(v, dict):
        return {k: _med_korte_stier(q, rot, filer) for k, q in v.items()}
    if isinstance(v, list | tuple):
        return [_med_korte_stier(q, rot, filer) for q in v]
    if not (isinstance(v, str) and Path(v).is_absolute() and Path(v).is_file()):
        return v
    navn = Path(v).name  # en fil et annet sted på maskinen
    for mappe in (rot, Path(__file__).parent):
        if Path(v).is_relative_to(mappe):
            navn = Path(v).relative_to(mappe).as_posix()
            break
    filer[navn] = sjekksum(Path(v))
    return navn


def manifest(world, omr, g, spawn, oppsett: Oppsett, kilder: dict, extra=None, bygget_av: dict | None = None):
    """verden.json: hvor verdenen ligger på kloden, og hva den er bygget av. Brukes av gps.py og kartet.

    kilder er de som ble brukt, og bygget_av er det grunnlag() gir. Verdener fra før desember 2026 mangler det siste."""
    d = dict(
        navn=omr.navn,
        meter_per_blokk=g.s,
        projeksjon=omr.proj,
        nordvest=[g.w, g.n],
        storrelse=[g.W, g.H],
        havnivaa_y=omr.hav,
        start=list(spawn),
        minecraft=oppsett.versjon.navn,
        bygget=time.strftime("%Y-%m-%d"),
        generator=kildehash(),
        kilder=kilder,
        **(extra or {}),
        **({"bygget_av": bygget_av} if bygget_av else {}),
    )
    (Path(world) / "verden.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf8")
