# SPDX-License-Identifier: Apache-2.0
"""Setter sammen konfigurasjonen for én verden.

Det siste laget vinner: standard i skjemaet → landprofil → configuration.yaml → verdener det arves fra → verdenen →
kommandolinjen.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..minecraft.versjon import Versjon
from .lag import Lag, hent, slaa_sammen
from .skjema import standarder, valider
from .yamlfil import Fil, Konfigurasjonsfeil, Sti, les

FILNAVN = "configuration.yaml"
ARVES_IKKE = ("skjema", "navn", "mappe", "arver", "utsnitt", "kommuner", "kontroll", "start")  # gjelder ett sted
FILLISTER: tuple[Sti, ...] = (("geologi", "soner"), ("geologi", "funn"), ("rettelser",))
FELLES = ("skjema", "landprofil", "mapper", "minecraft", "bygging", "nett")  # nøklene i configuration.yaml
LANDPROFILER = Path(__file__).parents[1] / "landprofiler"


@dataclass(frozen=True)
class Kilde:
    """En kartkilde fra landprofilen. Hvilke felter som er satt, avhenger av protokollen."""

    navn: str
    protokoll: str
    beskrivelse: str
    lisens: str
    kreditering: str
    tjener: str = ""
    tjenere: tuple[str, ...] = ()
    dekning: str = ""
    lag: str = ""
    zoom: int = 0
    datasett: str = ""
    projeksjon: str = ""
    cachenavn: str = ""


class Oppsett:
    """Den ferdige konfigurasjonen. o["minecraft.versjon"] gir en verdi, og opphav sier hvor den kom fra."""

    def __init__(self, data: dict, opphav: dict[Sti, str], rot: Path):
        self.data, self.opphav, self.rot = data, opphav, rot

    def __getitem__(self, nokkel: str):
        return hent(self.data, tuple(nokkel.split(".")))

    def mappe(self, navn: str) -> Path:
        """En av mappene, regnet fra configuration.yaml."""
        return self.rot / self[f"mapper.{navn}"]

    @property
    def versjon(self) -> Versjon:
        m = self["minecraft"]
        return Versjon(m["versjon"], m["dataversjon"], m["datapakkeformat"])

    @property
    def prosesser(self) -> int:
        p = self["bygging.prosesser"]
        return max(1, min(12, (os.cpu_count() or 2) - 1)) if p == "auto" else p

    @property
    def kilder(self) -> dict[str, Kilde]:
        ut = {}
        for n, q in self["kilder"].items():
            felt: dict[str, Any] = {k: tuple(v) if isinstance(v, list) else v for k, v in q.items()}
            ut[n] = Kilde(n, **felt)
        return ut


def finn_fil(fra: Path | None = None) -> Path:
    """configuration.yaml i mappen, eller i den nærmeste over."""
    start = (fra or Path.cwd()).resolve()
    for m in (start, *start.parents):
        if (m / FILNAVN).is_file():
            return m / FILNAVN
    raise Konfigurasjonsfeil(
        f"Fant ikke {FILNAVN} i {start} eller mappene over. Kjør kommandoen fra prosjektmappen, "
        "eller vis hvor filen er med --konfigurasjon."
    )


def les_oppsett(
    fil: Path | str | None = None, verden: str | None = None, over: dict | None = None, innebygd: dict | None = None
) -> Oppsett:
    """Leser og kontrollerer alt, og slår lagene sammen.

    verden er navnet på en mappe i verdener. over er verdier fra kommandolinjen. innebygd er verdener som ennå er
    definert i koden: navn -> (innhold, hvor det står).
    """
    fil = Path(fil).resolve() if fil else finn_fil()
    rot = fil.parent
    felles = les(fil, _kort(fil, rot))
    valider(felles.data, "configuration", felles.sted)
    profil = _landprofil(felles)
    lag = [
        Lag(standarder("configuration"), lambda s: "standard"),
        Lag({"kilder": profil.data["kilder"]}, profil.sted),
        Lag(felles.data, felles.sted),
    ]
    if verden:
        lag += _verdener(verden, rot, rot / felles.data["mapper"]["verdener"], innebygd or {})
    if over:
        lag.append(Lag(over, lambda s: "kommandolinjen"))
    data, opphav = slaa_sammen(lag)

    def sted(sti: Sti) -> str:
        return next((o for s, o in opphav.items() if s[: len(sti)] == sti), "kommandolinjen")

    # kommandolinjen er ikke kontrollert ennå. Nøkler som bare finnes i en verden, er kontrollert der de sto
    egne = {"bygging": {k: v for k, v in data["bygging"].items() if k != "ruter"}}
    egne["minecraft"] = {k: v for k, v in data["minecraft"].items() if k != "havniva_y"}
    valider({**{k: data[k] for k in FELLES}, **egne}, "configuration", sted)
    valider({"skjema": 1, "navn": profil.data["navn"], "kilder": data["kilder"]}, "kilder", sted)
    return Oppsett(data, opphav, rot)


def _landprofil(felles: Fil) -> Fil:
    navn = felles.data["landprofil"]
    fil = LANDPROFILER / navn / "kilder.yaml"
    if not fil.is_file():
        finnes = ", ".join(sorted(p.parent.name for p in LANDPROFILER.glob("*/kilder.yaml")))
        raise Konfigurasjonsfeil(
            f"{felles.sted(('landprofil',))}: landprofilen «{navn}» finnes ikke. Du kan bruke {finnes}."
        )
    profil = les(fil, f"landprofiler/{navn}/kilder.yaml")
    valider(profil.data, "kilder", profil.sted)
    return profil


def _verdener(navn: str, rot: Path, mappe: Path, innebygd: dict) -> list[Lag]:
    """Lagene for en verden og alle den arver fra. En verden som arves to ganger, er med én gang."""
    ut: dict[str, Lag] = {}
    rang: dict[str, int] = {}  # verdenen selv først, så dem den arver fra, i den rekkefølgen de står

    def ta_med(n: str, vei: tuple[str, ...], hvor: str):
        if n in vei:
            raise Konfigurasjonsfeil(f"{hvor}: arven går i ring: {' → '.join((*vei[vei.index(n) :], n))}.")
        if n in ut:
            return
        rang.setdefault(n, len(rang))
        data, sted, egen = _definisjon(n, rot, mappe, innebygd, hvor)
        for i, m in enumerate(data.get("arver", [])):
            ta_med(m, (*vei, n), sted(("arver", i)))
        if vei:  # det som bare gjelder ett sted, arves ikke
            data = {k: v for k, v in data.items() if k not in ARVES_IKKE}
        ut[n] = Lag(_med_mappe(data, egen, sted), sted, rang[n])

    ta_med(navn, (), "kommandolinjen")
    return list(ut.values())


def _definisjon(navn: str, rot: Path, mappe: Path, innebygd: dict, hvor: str):
    fil = mappe / navn / "verden.yaml"
    if fil.is_file():
        f = les(fil, _kort(fil, rot))
        valider(f.data, "verden", f.sted)
        return f.data, f.sted, fil.parent
    if navn in innebygd:
        data, kode = innebygd[navn]
        valider(data, "verden", lambda s: kode)
        return data, lambda s: kode, None
    finnes = ", ".join(sorted({*innebygd, *(p.parent.name for p in mappe.glob("*/verden.yaml"))}))
    raise Konfigurasjonsfeil(
        f"{hvor}: verdenen «{navn}» finnes ikke i {_kort(mappe, rot)}. Du kan bruke {finnes or '(ingen)'}."
    )


def _med_mappe(data: dict, egen: Path | None, sted) -> dict:
    """Filnavnene blir hele stier, så de virker også i verdener som arver dem. En fil som mangler, stopper lesingen."""
    if egen is None:
        return data
    data = {k: dict(v) if isinstance(v, dict) else v for k, v in data.items()}
    for *foran, siste in FILLISTER:
        d = data
        for k in foran:
            d = d.get(k, {})
        if siste in d:
            for i, n in enumerate(d[siste]):
                if not (egen / n).is_file():
                    sti = (*foran, siste, i)
                    raise Konfigurasjonsfeil(f"{sted(sti)}: filen {n} finnes ikke i {egen.name}.")
            d[siste] = [(egen / n).as_posix() for n in d[siste]]
    return data


def _kort(p: Path, rot: Path) -> str:
    try:
        return p.resolve().relative_to(rot.resolve()).as_posix()
    except ValueError:
        return p.as_posix()
