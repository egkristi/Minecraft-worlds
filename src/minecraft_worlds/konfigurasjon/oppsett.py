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
ARVES_IKKE = (  # gjelder ett sted
    "skjema",
    "navn",
    "mappe",
    "arver",
    "utsnitt",
    "kommuner",
    "kontroll",
    "start",
    "liv",
    "batruter",
    "reisemal",
    "tekster",
    "kart",
    "kontrollert",
)
# nøkler som viser til filer i samme mappe, og skjemaet de kontrolleres med
FILLISTER: dict[Sti, str] = {
    ("geologi", "soner"): "soner",
    ("geologi", "funn"): "funn",
    ("rettelser",): "rettelser",
    ("kontrollert",): "kontrollert",
}
FILER: dict[Sti, str] = {
    ("utsnitt", "polygon"): "polygon",
    ("liv",): "liv",
    ("batruter",): "ruter",
    ("reisemal",): "reisemal",
    ("tekster",): "tekster",
}
FELLES = ("skjema", "landprofil", "mapper", "minecraft", "bygging", "nett", "lisenser")  # nøklene i configuration.yaml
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
    kontroller_etter_dager: int | None = None  # None når dataene aldri endres
    hovedfeed: str = ""
    oversettelse: str = ""
    akser: tuple[str, ...] = ()
    filer: tuple[str, ...] = ()
    deler: dict | None = None  # navnet på hver del av tjenesten, og nummeret den har der
    gjelder: dict | None = None
    merknad: str = ""


class Oppsett:
    """Den ferdige konfigurasjonen. o["minecraft.versjon"] gir en verdi, og opphav sier hvor den kom fra."""

    def __init__(self, data: dict, opphav: dict[Sti, str], rot: Path, fil: Path, verden: str = ""):
        self.data, self.opphav, self.rot, self.fil = data, opphav, rot, fil
        self.verden = verden  # navnet på mappen i verdener

    def __getitem__(self, nokkel: str):
        return hent(self.data, tuple(nokkel.split(".")))

    def andre(self, verden: str) -> "Oppsett":
        """Konfigurasjonen for en annen verden i samme prosjekt."""
        return les_oppsett(self.fil, verden)

    def innhold(self, nokkel: str) -> dict:
        """Innholdet i filen en nøkkel viser til. Tomt når den ikke er satt."""
        return les(Path(self.data[nokkel]), nokkel).data if nokkel in self.data else {}

    def mappe(self, navn: str) -> Path:
        """En av mappene, regnet fra configuration.yaml."""
        return self.rot / self[f"mapper.{navn}"]

    @property
    def verdensmappe(self) -> str:
        """Navnet på mappen med den ferdige verdenen, for eksempel Navn_1-4."""
        return f"{self.data.get('mappe', self.verden)}_1-{self['bygging.meter_per_blokk']:g}"

    @property
    def arbeidsmappe(self) -> str:
        """Mappen i ut med det som er halvferdig, og kartlagene kontrollen leser etterpå."""
        return f"_{self.verden}"

    @property
    def versjon(self) -> Versjon:
        m = self["minecraft"]
        return Versjon(m["versjon"], m["dataversjon"], m["datapakkeformat"], m["bunn_y"], m["topp_y"])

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


def les_oppsett(fil: Path | str | None = None, verden: str | None = None, over: dict | None = None) -> Oppsett:
    """Leser og kontrollerer alt, og slår lagene sammen.

    verden er navnet på en mappe i verdener. over er verdier fra kommandolinjen.
    """
    fil = Path(fil).resolve() if fil else finn_fil()
    rot = fil.parent
    felles = les(fil, _kort(fil, rot))
    valider(felles.data, "configuration", felles.sted)
    profil = _landprofil(felles)
    standard = standarder("configuration")
    if verden:
        standard = slaa_sammen([Lag(standard, str), Lag(standarder("verden"), str)])[0]
    lag = [
        Lag(standard, lambda s: "standard"),
        Lag({"kilder": profil.data["kilder"], "lag": profil.data["lag"]}, profil.sted),
        Lag(_med_kildefiler(felles.data, rot, rot, felles.sted), felles.sted),
    ]
    if verden:
        lag += _verdener(verden, rot, rot / felles.data["mapper"]["verdener"])
    if over:
        lag.append(Lag(over, lambda s: "kommandolinjen"))
    data, opphav = slaa_sammen(lag)

    def sted(sti: Sti) -> str:
        return next((o for s, o in opphav.items() if s[: len(sti)] == sti), "kommandolinjen")

    # kommandolinjen er ikke kontrollert ennå. Nøkler som bare finnes i en verden, er kontrollert der de sto
    egne = {"bygging": {k: v for k, v in data["bygging"].items() if k != "ruter"}}
    egne["minecraft"] = {k: v for k, v in data["minecraft"].items() if k != "havniva_y"}
    valider({**{k: data[k] for k in FELLES}, **egne}, "configuration", sted)
    korte = {n: _korte_navn(q) for n, q in data["kilder"].items()}
    valider({"skjema": 1, "navn": profil.data["navn"], "kilder": korte, "lag": data["lag"]}, "kilder", sted)
    if verden:
        utsnitt = {k: Path(v).name if k == "polygon" else v for k, v in data["utsnitt"].items()}
        valider({"skjema": 1, "navn": data["navn"], "utsnitt": utsnitt}, "verden", sted)
    return Oppsett(data, opphav, rot, fil, verden or "")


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
    return Fil(profil.navn, _med_kildefiler(profil.data, fil.parent, LANDPROFILER.parent, profil.sted), profil.linjer)


def _verdener(navn: str, rot: Path, mappe: Path) -> list[Lag]:
    """Lagene for en verden og alle den arver fra. En verden som arves to ganger, er med én gang."""
    ut: dict[str, Lag] = {}
    rang: dict[str, int] = {}  # verdenen selv først, så dem den arver fra, i den rekkefølgen de står

    def ta_med(n: str, vei: tuple[str, ...], hvor: str):
        if n in vei:
            raise Konfigurasjonsfeil(f"{hvor}: arven går i ring: {' → '.join((*vei[vei.index(n) :], n))}.")
        if n in ut:
            return
        rang.setdefault(n, len(rang))
        data, sted, egen = _definisjon(n, rot, mappe, hvor)
        for i, m in enumerate(data.get("arver", [])):
            ta_med(m, (*vei, n), sted(("arver", i)))
        if vei:  # det som bare gjelder ett sted, arves ikke
            data = {k: v for k, v in data.items() if k not in ARVES_IKKE}
        ut[n] = Lag(_med_mappe(data, egen, rot, sted), sted, rang[n])

    ta_med(navn, (), "kommandolinjen")
    return list(ut.values())


def _definisjon(navn: str, rot: Path, mappe: Path, hvor: str):
    fil = mappe / navn / "verden.yaml"
    if not fil.is_file():
        finnes = ", ".join(sorted(p.parent.name for p in mappe.glob("*/verden.yaml")))
        raise Konfigurasjonsfeil(
            f"{hvor}: verdenen «{navn}» finnes ikke i {_kort(mappe, rot)}. Du kan bruke {finnes or '(ingen)'}."
        )
    f = les(fil, _kort(fil, rot))
    valider(f.data, "verden", f.sted)
    return f.data, f.sted, fil.parent


def _med_mappe(data: dict, egen: Path, rot: Path, sted) -> dict:
    """Filnavnene blir hele stier, så de virker også i verdener som arver dem. Filene kontrolleres med det samme."""

    def fil(navn: str, sti: Sti, skjema: str) -> str:
        p = egen / navn
        if not p.is_file():
            raise Konfigurasjonsfeil(f"{sted(sti)}: filen {navn} finnes ikke i {egen.name}.")
        f = les(p, _kort(p, rot))
        valider(f.data, skjema, f.sted)
        return p.as_posix()

    data = {k: dict(v) if isinstance(v, dict) else v for k, v in _med_kildefiler(data, egen, rot, sted).items()}
    for (*foran, siste), skjema in (FILLISTER | FILER).items():
        d = data
        for k in foran:
            d = d.get(k, {})
        if siste in d:
            v = d[siste]
            if isinstance(v, list):
                d[siste] = [fil(n, (*foran, siste, i), skjema) for i, n in enumerate(v)]
            else:
                d[siste] = fil(v, (*foran, siste), skjema)
    return data


def _med_kildefiler(data: dict, egen: Path, rot: Path, sted) -> dict:
    """Som _med_mappe, for filene kildene viser til."""
    if "kilder" not in data:
        return data
    kilder = {}
    for navn, q in data["kilder"].items():
        q = dict(q)
        if isinstance(q.get("oversettelse"), str):
            p = egen / q["oversettelse"]
            if not p.is_file():
                raise Konfigurasjonsfeil(
                    f"{sted(('kilder', navn, 'oversettelse'))}: filen {q['oversettelse']} finnes ikke i {egen.name}."
                )
            f = les(p, _kort(p, rot))
            valider(f.data, "oversettelse", f.sted)
            q["oversettelse"] = p.as_posix()
        if isinstance(q.get("filer"), list):
            stier = [egen / Path(str(n)).expanduser() for n in q["filer"]]
            for i, p in enumerate(stier):
                if not p.is_file():
                    raise Konfigurasjonsfeil(f"{sted(('kilder', navn, 'filer', i))}: filen {p} finnes ikke.")
            q["filer"] = [p.as_posix() for p in stier]
        kilder[navn] = q
    return {**data, "kilder": kilder}


def _korte_navn(kilde: dict) -> dict:
    """Kilden slik den ble skrevet, uten mappen foran filen."""
    o = kilde.get("oversettelse")
    return {**kilde, "oversettelse": Path(o).name} if isinstance(o, str) else kilde


def _kort(p: Path, rot: Path) -> str:
    try:
        return p.resolve().relative_to(rot.resolve()).as_posix()
    except ValueError:
        return p.as_posix()
