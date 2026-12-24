# SPDX-License-Identifier: Apache-2.0
"""Øyeblikksbilder: nøyaktig hvilke kartdata en verden bygges av, med sjekksum.

hent lager ett for det den ble bedt om, og bygg leser bare det. Da gir samme kode samme verden, også når cachen er oppdatert for
en annen verden i mellomtiden.

    oyeblikksbilder/<verden>/<id>.json        delene, med sjekksum, dato og lisens
    oyeblikksbilder/<verden>/oversikt.json    det nyeste og det sist bygde, for hvert utsnitt
"""

import hashlib
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from ..konfigurasjon import Oppsett
from .cache import BILDER, Cache, IkkeHentet
from .lager import Del, Fil, skriv_trygt, tidspunkt
from .nett import IkkeFunnet

OVERSIKT = "oversikt.json"
HELE = (None, False)  # ingen argumenter om stedet på kommandolinjen


@dataclass
class Bilde:
    """Delene en verden bygges av."""

    verden: str
    utsnitt: str  # avtrykk av alt som avgjør hvilke data som trengs
    valg: list[str]  # argumentene det ble hentet med, til meldinger
    tatt: str
    deler: dict[tuple[str, str], Del]
    feilet: dict[tuple[str, str], str]

    @property
    def id(self) -> str:
        """Avtrykk av innholdet. Likt id betyr de samme kartdataene, uansett når de ble hentet."""
        innhold = [
            (*n, sorted((navn, f.sha256) for navn, f in d.filer.items()), d.finnes)
            for n, d in sorted(self.deler.items())
        ]
        return hashlib.sha256(json.dumps([innhold, sorted(self.feilet)]).encode()).hexdigest()[:12]


def avtrykk_av_kildene(o: Oppsett) -> list:
    """Kildene, med innholdet i tabellene de viser til og ikke hvor filene ligger. Fristene endrer ikke dataene."""
    ut = []
    for k in o.kilder.values():
        regler = Path(k.oversettelse).read_text(encoding="utf8") if k.oversettelse else ""
        filer = tuple(f"{Path(f).name} {Path(f).stat().st_size} {Path(f).stat().st_mtime_ns}" for f in k.filer)
        ut.append(replace(k, oversettelse=regler, filer=filer, kontroller_etter_dager=None, hovedfeed=""))
    return ut


def utsnitt(o: Oppsett, sted: Sequence) -> str:
    """Avtrykk av alt som avgjør hvilke data som trengs. sted er argumentene fra kommandolinjen som flytter eller endrer kartet."""
    oyer = [o.andre(n)["utsnitt"] for n in o["utsnitt"].get("full_detalj", {}).get("oyer", [])]
    deler = o["utsnitt"], oyer, o["bygging.meter_per_blokk"], o["bygging"].get("ruter"), o.data.get("kommuner")
    return hashlib.sha256(repr((deler, o["lag"], avtrykk_av_kildene(o), tuple(sted))).encode()).hexdigest()[:12]


def ta(cache: Cache, verden: str, avtrykk: str, valg: list[str]) -> Bilde:
    """Øyeblikksbildet av alt cachen har lest."""
    return Bilde(verden, avtrykk, valg, tidspunkt(cache.klokke()), dict(cache.brukt), dict(cache.feilet))


def _mappe(cache: Path, verden: str) -> Path:
    return cache / BILDER / verden


def _oversikt(cache: Path, verden: str) -> dict:
    try:
        return json.loads((_mappe(cache, verden) / OVERSIKT).read_text(encoding="utf8"))
    except (OSError, ValueError):
        return {"nyeste": {}, "bygget": {}}


def _merk(cache: Path, b: Bilde, hva: str) -> None:
    q = _oversikt(cache, b.verden)
    q[hva][b.utsnitt] = b.id
    skriv_trygt(_mappe(cache, b.verden) / OVERSIKT, json.dumps(q, indent=1, sort_keys=True).encode())


def lagre(cache: Path, b: Bilde) -> bool:
    """Lagrer bildet som det nyeste. Gir True når kartdataene er andre enn sist."""
    nytt = _oversikt(cache, b.verden)["nyeste"].get(b.utsnitt) != b.id
    d = {**asdict(b), "id": b.id, "deler": {}, "feilet": {}}
    for (kilde, navn), q in sorted(b.deler.items()):
        post = {"filer": {n: [f.sha256, f.byte] for n, f in q.filer.items()}, "hentet": q.hentet}
        post |= {k: v for k, v in (("endret", q.endret), ("lisens", q.lisens)) if v}
        d["deler"].setdefault(kilde, {})[navn] = post if q.finnes else None
    for (kilde, navn), feil in sorted(b.feilet.items()):
        d["feilet"].setdefault(kilde, {})[navn] = feil
    skriv_trygt(_mappe(cache, b.verden) / f"{b.id}.json", json.dumps(d, ensure_ascii=False, indent=0).encode())
    _merk(cache, b, "nyeste")
    return nytt


def bygget(cache: Path, b: Bilde) -> None:
    """Husker at en verden er bygget av bildet, så det kan brukes igjen med --siste."""
    _merk(cache, b, "bygget")


def les(cache: Path, verden: str, bilde_id: str) -> Bilde:
    d = json.loads((_mappe(cache, verden) / f"{bilde_id}.json").read_text(encoding="utf8"))
    deler = {}
    for kilde, poster in d["deler"].items():
        for navn, q in poster.items():
            filer = {n: Fil(sha, byte, 0) for n, (sha, byte) in q["filer"].items()} if q else {}
            q = q or {"hentet": d["tatt"]}
            deler[kilde, navn] = Del(
                kilde, navn, filer, q["hentet"], q["hentet"], q.get("lisens", ""), endret=q.get("endret", ""),
                finnes=bool(filer),
            )  # fmt: skip
    feilet = {(kilde, navn): feil for kilde, poster in d["feilet"].items() for navn, feil in poster.items()}
    return Bilde(verden, d["utsnitt"], d["valg"], d["tatt"], deler, feilet)


def finn(cache: Path, verden: str, avtrykk: str, siste: bool = False) -> Bilde | None:
    """Det nyeste bildet for utsnittet, eller det som sist ble bygget. None når det ikke finnes."""
    bilde_id = _oversikt(cache, verden)["bygget" if siste else "nyeste"].get(avtrykk)
    return les(cache, verden, bilde_id) if bilde_id else None


def alle(cache: Path):
    """(bilde, brukes) for alle bildene. brukes er False når det finnes et nyere, og ingen verden er bygget av det."""
    for m in sorted((cache / BILDER).glob("*")):
        q = _oversikt(cache, m.name)
        i_bruk = {*q["nyeste"].values(), *q["bygget"].values()}
        for p in sorted(m.glob("*.json")):
            if p.name != OVERSIKT:
                yield les(cache, m.name, p.stem), p.stem in i_bruk


class Frossen(Cache):
    """Cachen sett gjennom et øyeblikksbilde. Bruker aldri nettet, og endrer ingen kartdata."""

    def __init__(self, mappe: Path | str, bilde: Bilde):
        super().__init__(mappe, _sperret)
        self.bilde = bilde

    @property
    def avtrykk(self) -> str:
        return self.bilde.id

    def _skaff(self, kilde, navn: str, henting) -> Del:
        nokkel = kilde.navn, navn
        if nokkel in self.bilde.feilet:
            raise RuntimeError(f"svarte ikke da dataene ble hentet: {self.bilde.feilet[nokkel]}")
        d = self.bilde.deler.get(nokkel)
        if d is None:
            raise IkkeHentet(f"{navn} fra {kilde.navn} er ikke hentet.")
        if not d.finnes:
            raise IkkeFunnet(f"{kilde.navn} har ikke {navn}.")
        if not self.lager.hel(d):  # tidspunktet i bildet er ukjent, så sjekksummen regnes for hver fil som leses
            raise IkkeHentet(f"{navn} fra {kilde.navn} mangler eller er ødelagt i cachen.")
        return d


def apne(o: Oppsett, sted: Sequence, siste: bool | None = False) -> Frossen:
    """Kartdataene for stedet: de nyeste som er hentet, eller med siste de samme som verdenen sist ble bygget av.

    Med None brukes de verdenen er bygget av når det er kjent, og ellers de nyeste. Det trengs for å måle en ferdig verden."""
    mappe, avtrykk = o.mappe("cache"), utsnitt(o, sted)
    b = finn(mappe, o.verden, avtrykk, siste=siste is not False)
    if b is None and siste is None:
        b = finn(mappe, o.verden, avtrykk)
    if b is None and siste:
        raise IkkeHentet(f"Fant ikke noe tidligere bygg av {o['navn']} med disse valgene, så --siste kan ikke brukes.")
    if b is None:
        raise IkkeHentet(f"Kartdataene for {o['navn']} er ikke hentet, eller valgene er andre enn da de ble hentet.")
    return Frossen(mappe, b)


def _sperret(url: str, *a, **k) -> bytes:
    raise IkkeHentet(f"Byggingen prøvde å bruke nettet: {url[:140]}")
