# SPDX-License-Identifier: Apache-2.0
"""Legger lag av verdier oppå hverandre, og husker hvor hver verdi kom fra."""

from collections.abc import Callable
from dataclasses import dataclass

from .yamlfil import Sti

SAMLES: set[Sti] = {("geologi", "soner"), ("geologi", "funn"), ("rettelser",)}
ERSTATTES: set[Sti] = {("utsnitt",)}  # med en ny type byttes hele blokken ut


@dataclass
class Lag:
    """Et sett verdier fra ett sted. opphav gir teksten som vises for en verdi."""

    data: dict
    opphav: Callable[[Sti], str]
    rang: int = 0  # rekkefølgen i listene som samles. Den laveste kommer først


def slaa_sammen(lag: list[Lag]) -> tuple[dict, dict[Sti, str]]:
    """Det siste laget vinner. Lister erstattes, bortsett fra dem i SAMLES, som settes sammen etter rang."""
    ut: dict = {}
    kom_fra: dict[Sti, str] = {}
    samlet: dict[Sti, list] = {}

    def fjern(sti: Sti):
        for s in [s for s in kom_fra if s[: len(sti)] == sti]:
            del kom_fra[s]

    def legg(til: dict, fra: dict, sti: Sti, opphav: Callable[[Sti], str], rang: int):
        for k, v in fra.items():
            s = (*sti, k)
            if isinstance(v, dict) and not (s in ERSTATTES and "type" in v):
                if not isinstance(til.get(k), dict):
                    fjern(s)
                    til[k] = {}
                legg(til[k], v, s, opphav, rang)
            elif s in SAMLES:
                samlet.setdefault(s, []).extend((rang, i, x, opphav((*s, i))) for i, x in enumerate(v))
                samlet[s].sort(key=lambda q: q[:2])
                fjern(s)
                til[k] = [x for _, _, x, _ in samlet[s]]
                kom_fra.update({(*s, i): o for i, (_, _, _, o) in enumerate(samlet[s])})
            else:
                fjern(s)
                til[k] = _kopi(v)
                for blad in blader(v, s):
                    kom_fra[blad] = opphav(blad)

    for q in lag:
        legg(ut, q.data, (), q.opphav, q.rang)
    return ut, kom_fra


def _kopi(v):
    if isinstance(v, dict):
        return {k: _kopi(x) for k, x in v.items()}
    return [_kopi(x) for x in v] if isinstance(v, list) else v


def blader(v, sti: Sti = ()) -> list[Sti]:
    """Stiene til alle verdiene som ikke er nøkler eller lister selv. En tom liste er en verdi."""
    if isinstance(v, dict) and v:
        return [b for k, x in v.items() for b in blader(x, (*sti, k))]
    if isinstance(v, list) and v:
        return [b for i, x in enumerate(v) for b in blader(x, (*sti, i))]
    return [sti]


def hent(data, sti: Sti):
    for d in sti:
        data = data[d]
    return data
