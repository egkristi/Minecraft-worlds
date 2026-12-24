# SPDX-License-Identifier: Apache-2.0
"""Henter kartdataene en verden trenger, og ser etter endringer hos kildene. Det eneste steget som bruker nettet.

uv run minecraft-worlds hent <verden>                  det som mangler, og det som er eldre enn fristen til kilden
uv run minecraft-worlds hent <verden> --plan           viser hva som ville blitt hentet, og hvor mye
uv run minecraft-worlds hent <verden> --oppdater n50   ser etter endringer i N50 nå, uansett alder

Til slutt lagres et øyeblikksbilde: en liste over nøyaktig hvilke filer verdenen skal bygges av.
"""

import argparse
import sys
from collections import defaultdict

from .bygging import byggeren, legg_til_sted, les_stedet, som_argumenter, stedet
from .kilder import oyeblikksbilde
from .kilder.cache import Cache, IPlanen
from .kilder.lager import Del
from .kilder.nett import Nett
from .konfigurasjon import Konfigurasjonsfeil, Oppsett
from .logg import log
from .manifest import nye_kartdata
from .valg import nett


class Planlegger(Cache):
    """Ser hva som mangler, uten å hente det. Bare grensene hentes, for uten dem er det ukjent hva som trengs."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.mangler: dict[str, list[int | None]] = defaultdict(list)  # kilde -> byte for hver del. None er ukjent
        self.gamle: dict[str, int] = defaultdict(int)

    def _hent(self, kilde, navn, henting) -> Del:
        if kilde.protokoll == "kommuneinfo":
            return super()._hent(kilde, navn, henting)
        try:
            byte = henting.anslag() or None
        except Exception as ex:
            log(f"  {kilde.navn} oppga ikke størrelsen på {navn}: {str(ex)[:120]}")
            byte = None
        with self.laas:
            self.mangler[kilde.navn].append(byte)
        self.feilet[kilde.navn, navn] = "ikke hentet"  # så den ikke telles to ganger
        raise IPlanen(navn)

    def _kontroller(self, kilde, d, henting) -> Del:
        with self.laas:
            self.gamle[kilde.navn] += 1
        return d

    def finn(self, kilde, navn, henting) -> Del:
        if (kilde.navn, navn) in self.feilet:
            raise IPlanen(navn)
        return super().finn(kilde, navn, henting)

    def vis(self) -> str:
        ut = [f"{'Kilde':<16}{'Mangler':>8}{'Omtrent':>12}{'Skal kontrolleres':>20}"]
        sum_mb = 0.0
        for navn in sorted({*self.mangler, *self.gamle}):
            q = self.mangler.get(navn, [])
            mb = sum(b or 0 for b in q) / 1e6
            sum_mb += mb
            ukjent = " +" if None in q else ""
            ut.append(f"{navn:<16}{len(q):>8}{f'{mb:.1f} MB{ukjent}':>12}{self.gamle.get(navn, 0):>20}")
        if len(ut) == 1:
            return "Alt er hentet, og ingenting er eldre enn fristen."
        ut.append(
            f"\nTil sammen omtrent {sum_mb:.0f} MB. Det som skal kontrolleres, lastes bare ned hvis det er endret."
        )
        if any(None in q for q in self.mangler.values()):
            ut.append("+ betyr at størrelsen på noe er ukjent.")
        return "\n".join(ut)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="minecraft-worlds hent",
        description="Henter kartdataene en verden trenger, og ser etter endringer.",
        allow_abbrev=False,  # ellers ville --ut blitt lest som --utsnitt
    )
    legg_til_sted(ap, "ut")
    ap.add_argument("--plan", action="store_true", help="vis hva som ville blitt hentet, uten å hente det")
    legg_til_kontroll(ap)
    a = ap.parse_args(argv)
    return kjor(a, les_stedet(a), a.plan)


def legg_til_kontroll(ap: argparse.ArgumentParser) -> None:
    """Argumentene som sier hva kildene skal spørres om."""
    ap.add_argument(
        "--oppdater",
        nargs="+",
        default=[],
        metavar="KILDE",
        help="se etter endringer nå, for eksempel n50 nhm, eller alt",
    )
    ap.add_argument("--bare-mangler", action="store_true", help="ikke se etter endringer i det som er hentet før")
    ap.add_argument(
        "--sjekk-filer", action="store_true", help="regn ut sjekksummen til hver fil, og hent ødelagte på nytt"
    )


def kjor(a: argparse.Namespace, o: Oppsett, plan: bool = False) -> int:
    """Henter alt verdenen trenger, og lagrer øyeblikksbildet. Gir 1 når noe som må til, mangler."""
    cache = (Planlegger if plan else Cache)(
        o.mappe("cache"), nett(o), _kilder(a.oppdater, o), a.bare_mangler, a.sjekk_filer
    )
    if isinstance(cache, Planlegger):
        return _plan(a, o, cache)
    feil = byggeren(o).hent(a, o, cache)
    print("\n" + rapport(cache))
    if feil:
        print(f"\nNoe mangler, så {o['navn']} kan ikke bygges ennå. Prøv igjen senere:", file=sys.stderr)
        for tekst in sorted({str(f)[:200] for f in feil})[:10]:
            print(f"  {tekst}", file=sys.stderr)
        return 1
    b = oyeblikksbilde.ta(cache, o.verden, oyeblikksbilde.utsnitt(o, stedet(a)), som_argumenter(a))
    nytt = oyeblikksbilde.lagre(cache.mappe, b)
    byte = sum(f.byte for d in b.deler.values() for f in d.filer.values())
    print(
        f"Øyeblikksbilde {b.id}: {len(b.deler)} deler, {byte / 1e6:.0f} MB. "
        + ("Dette er nye kartdata." if nytt else "Kartdataene er de samme som sist.")
    )
    verden = o.mappe("ut") / byggeren(o).verdensnavn(a, o)
    nye = nye_kartdata(verden, b)
    if nye:
        print(f"{verden.name} er bygget av andre kartdata fra {', '.join(nye)}. Bygg den på nytt for å få dem med.")
    elif nye is not None:
        print(f"{verden.name} er bygget av de samme kartdataene.")
    return 0


def _plan(a: argparse.Namespace, o: Oppsett, cache: Planlegger) -> int:
    hele = True
    try:
        byggeren(o).hent(a, o, cache)
    except IPlanen:
        hele = False
    print("\n" + cache.vis())
    if ("dtm_25m" in "".join(n for _, n in cache.feilet)) or not hele:
        print(
            "Oversikten er ikke hentet ennå. "
            + ("Alt er regnet som land, så dette er det meste det kan bli." if hele else "Resten avhenger av den.")
        )
    return 0


def _kilder(navn: list[str], o: Oppsett) -> set[str]:
    """Kildene som er bedt om. nhm gir både nhm_dtm og nhm_dom, og alt gir alle."""
    if "alt" in navn:
        return set(o.kilder)
    ut = set()
    for n in navn:
        treff = {k for k in o.kilder if k == n or k.startswith(f"{n}_")}
        if not treff:
            raise Konfigurasjonsfeil(f"Kilden «{n}» i --oppdater finnes ikke. Du kan bruke alt, {', '.join(o.kilder)}.")
        ut |= treff
    return ut


def rapport(cache: Cache) -> str:
    """Hva som skjedde, med tall."""
    tekst = {
        "hentet": "hentet",
        "endret": "var endret og ble hentet på nytt",
        "uendret": "kontrollert, og uendret",
        "beholdt": "kunne ikke kontrolleres, og er beholdt",
        "tatt inn": "tatt inn fra den gamle cachen",
    }
    ut = [f"{len(cache.brukt)} deler"]
    ut += [f"  {len(cache.hva[k])} {t}" for k, t in tekst.items() if cache.hva.get(k)]
    if endret := sorted(cache.hva.get("endret", [])):
        ut.append(f"  Endret: {', '.join(endret[:8])}{f' og {len(endret) - 8} til' if len(endret) > 8 else ''}")
    if cache.feilet:
        ut.append(f"  {len(cache.feilet)} svarte ikke: {', '.join(sorted({k for k, _ in cache.feilet}))}")
    if isinstance(cache.http, Nett):
        ut.append(f"  {cache.http.sporringer} spørringer, {cache.http.byte / 1e6:.1f} MB")
    return "\n".join(ut)
