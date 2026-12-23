# SPDX-License-Identifier: Apache-2.0
"""Kontrollerer innholdet mot JSON Schema, og forklarer feilene på norsk med fil og linje."""

import difflib
import json
from collections.abc import Callable
from functools import cache
from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from referencing import Registry, Resource

from .yamlfil import Konfigurasjonsfeil, Sti, tekst_av

TYPER = {
    "string": "tekst",
    "integer": "et helt tall",
    "number": "et tall",
    "boolean": "true eller false",
    "array": "en liste",
    "object": "nøkler og verdier",
}


@cache
def _les(navn: str) -> dict:
    return json.loads((resources.files(__package__) / "skjema" / f"{navn}.schema.json").read_text(encoding="utf8"))


@cache
def validator(navn: str) -> Draft202012Validator:
    """Skjemaet configuration, verden eller kilder."""
    felles = Resource.from_contents(_les("felles"))
    return Draft202012Validator(_les(navn), registry=Registry().with_resource("felles.schema.json", felles))


def valider(data: dict, navn: str, sted: Callable[[Sti], str]) -> None:
    """Stopper med alle feilene samlet. sted gir filen og linjen en verdi står på."""
    feil = sorted(validator(navn).iter_errors(data), key=lambda e: [str(d) for d in e.absolute_path])
    linjer = []
    for e in feil:
        linjer += [f"{sted(s)}: {t}" for s, t in _forklar(e)]
    if linjer:
        raise Konfigurasjonsfeil("\n".join(dict.fromkeys(linjer)))


def _forklar(e: ValidationError) -> list[tuple[Sti, str]]:
    """Hvor feilen er, og en setning om den."""
    sti: Sti = tuple(e.absolute_path)
    navn, k = tekst_av(sti) or "filen", str(e.validator)
    v: Any = e.instance
    skjema: Any = e.schema
    krav: Any = e.validator_value
    ventet = _beskrivelse(skjema)
    if k == "additionalProperties":
        kjente = list(skjema.get("properties", {}))
        ut = []
        for n in sorted(set(v) - set(kjente)):
            likt = difflib.get_close_matches(n, kjente, 1)
            rad = f"Mente du «{likt[0]}»?" if likt else f"Her kan du bruke {', '.join(kjente)}."
            ut.append(((*sti, n), f"ukjent nøkkel «{tekst_av((*sti, n))}». {rad}"))
        return ut
    if k == "required":
        n = next(q for q in krav if q not in v)
        b = _beskrivelse(skjema.get("properties", {}).get(n, {}))
        return [(sti, f"«{tekst_av((*sti, n))}» mangler.{b}")]
    if k == "type":
        typer = krav if isinstance(krav, list) else [krav]
        return [
            (sti, f"{navn} er {_vis(v)}, men skal være {' eller '.join(str(TYPER.get(t, t)) for t in typer)}.{ventet}")
        ]
    if k in ("enum", "const"):
        lov = krav if k == "enum" else [krav]
        return [(sti, f"{navn} er {_vis(v)}, men skal være {' eller '.join(map(_vis, lov))}.{ventet}")]
    if k in ("minimum", "exclusiveMinimum", "maximum", "exclusiveMaximum"):
        ord_ = {"minimum": "minst", "exclusiveMinimum": "over", "maximum": "høyst", "exclusiveMaximum": "under"}[k]
        return [(sti, f"{navn} er {_vis(v)}, men skal være {ord_} {krav}.{ventet}")]
    if k == "pattern":
        return [(sti, f"{navn} er {_vis(v)}, og det har ikke riktig form.{ventet}")]
    if k in ("minItems", "minLength", "minProperties"):
        return [(sti, f"{navn} kan ikke være tom.{ventet}")]
    if k in ("oneOf", "anyOf"):
        return [(sti, f"{navn} er {_vis(v)}, og det passer ikke.{ventet}")]
    return [(sti, f"{navn}: {e.message}{ventet}")]


def _beskrivelse(s) -> str:
    return f" {s['description']}" if isinstance(s, dict) and s.get("description") else ""


def _vis(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def standarder(navn: str) -> dict:
    """Verdiene skjemaet oppgir som standard."""

    def gaa(s: dict) -> dict:
        ut = {}
        for n, q in s.get("properties", {}).items():
            if "default" in q:
                ut[n] = q["default"]
            elif under := gaa(q):
                ut[n] = under
        return ut

    return gaa(_les(navn))
