# SPDX-License-Identifier: Apache-2.0
"""Leser YAML 1.2, og husker linjenummeret til hver verdi.

Vanlige YAML-lesere gjør om `no` til usann og `0301` til 193, og godtar at en nøkkel står to ganger. Se docs/kilder.md.
"""

from dataclasses import dataclass, field
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.constructor import DuplicateKeyError
from ruamel.yaml.error import MarkedYAMLError

Sti = tuple[str | int, ...]  # ("minecraft", "versjon") eller ("kommuner", 0)


class Konfigurasjonsfeil(ValueError):
    """Noe er galt i en konfigurasjonsfil. Teksten sier hvor, og hva som er ventet."""


@dataclass
class Fil:
    """Innholdet i en fil som vanlige Python-verdier."""

    navn: str
    data: dict
    linjer: dict[Sti, int] = field(default_factory=dict)

    def sted(self, sti: Sti) -> str:
        """Fil og linje for en verdi, eller for det nærmeste rundt den."""
        while sti and sti not in self.linjer:
            sti = sti[:-1]
        return f"{self.navn}, linje {self.linjer.get(sti, 1)}"


def tekst_av(sti: Sti) -> str:
    """("kommuner", 0) blir kommuner[0], og ("minecraft", "versjon") blir minecraft.versjon."""
    ut = ""
    for d in sti:
        ut += f"[{d}]" if isinstance(d, int) else f".{d}" if ut else str(d)
    return ut


def les(fil: Path, navn: str | None = None) -> Fil:
    """Leser en fil. navn er det som vises i feilmeldinger."""
    navn = navn or fil.as_posix()
    try:
        tekst = fil.read_text(encoding="utf8")
    except FileNotFoundError:
        raise Konfigurasjonsfeil(f"Fant ikke {navn}.") from None
    except UnicodeDecodeError as e:
        raise Konfigurasjonsfeil(f"{navn} er ikke lagret som UTF-8.") from e
    try:
        rot = YAML(typ="rt", pure=True).load(tekst)
    except DuplicateKeyError as e:
        linje = e.problem_mark.line + 1
        nokkel = tekst.splitlines()[linje - 1].split(":")[0].strip(" -")
        raise Konfigurasjonsfeil(f"{navn}, linje {linje}: nøkkelen «{nokkel}» står to ganger.") from None
    except MarkedYAMLError as e:
        merke = e.problem_mark or e.context_mark
        hvor = f"{navn}, linje {merke.line + 1}" if merke else navn
        raise Konfigurasjonsfeil(f"{hvor}: dette er ikke gyldig YAML ({e.problem or e.context}).") from None
    ut = Fil(navn, {})
    data = _vanlig(rot, (), ut)
    if not isinstance(data, dict):
        raise Konfigurasjonsfeil(f"{navn} skal inneholde nøkler og verdier, for eksempel «skjema: 1».")
    ut.data = data
    return ut


def _vanlig(v, sti: Sti, fil: Fil):
    """Gjør om til dict, list, str, int, float, bool og None, og noterer linjene."""
    fil.linjer.setdefault(sti, 1)
    if isinstance(v, CommentedMap):
        ut = {}
        for k, x in v.items():
            linje = v.lc.data[k][0] + 1 if k in v.lc.data else fil.linjer[sti]
            if not isinstance(k, str):
                raise Konfigurasjonsfeil(f"{fil.navn}, linje {linje}: nøkkelen {k} skal være tekst.")
            fil.linjer[(*sti, k)] = linje
            ut[str(k)] = _vanlig(x, (*sti, str(k)), fil)
        return ut
    if isinstance(v, CommentedSeq):
        for i in range(len(v)):
            fil.linjer[(*sti, i)] = v.lc.data[i][0] + 1 if i in v.lc.data else fil.linjer[sti]
        return [_vanlig(x, (*sti, i), fil) for i, x in enumerate(v)]
    if v is None or isinstance(v, bool):
        return v
    for t in (str, int, float):
        if isinstance(v, t):
            return t(v)
    raise Konfigurasjonsfeil(f"{fil.sted(sti)}: {tekst_av(sti)} er {type(v).__name__}, og det støttes ikke her.")
