# SPDX-License-Identifier: Apache-2.0
"""Dokumentasjonen: lenker og ankere virker, og hver arbeidspakke har det den skal ha."""

import re
from pathlib import Path

import pytest

ROT = Path(__file__).resolve().parents[2]
FILER = sorted([*ROT.glob("*.md"), *(ROT / "docs").glob("*.md")])


def _uten_kode(fil: Path) -> str:
    return re.sub(r"```.*?```", "", fil.read_text("utf8"), flags=re.S)


def _ankere(fil: Path) -> set[str]:
    """Ankrene GitHub lager av overskriftene. Den andre med samme navn får -1 bak."""
    ut: set[str] = set()
    antall: dict[str, int] = {}
    for m in re.finditer(r"^#+ (.+)$", _uten_kode(fil), re.M):
        s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", m[1]).strip().lower()
        s = re.sub(r"[^\w\- ]", "", s).replace(" ", "-")
        n = antall.get(s, 0)
        antall[s] = n + 1
        ut.add(f"{s}-{n}" if n else s)
    return ut


@pytest.mark.parametrize("fil", FILER, ids=lambda p: p.relative_to(ROT).as_posix())
def test_lenkene_virker(fil):
    feil = []
    for lenke in re.findall(r"\]\(([^)\s]+)\)", _uten_kode(fil)):
        if lenke.startswith(("http", "mailto")):
            continue
        sti, _, anker = lenke.partition("#")
        mal = (fil.parent / sti).resolve() if sti else fil
        if not mal.exists():
            feil.append(f"{lenke}: filen finnes ikke")
        elif anker and mal.suffix == ".md" and anker not in _ankere(mal):
            feil.append(f"{lenke}: overskriften finnes ikke")
    assert feil == []


def test_arbeidspakkene_er_hele():
    tekst = (ROT / "ROADMAP.md").read_text("utf8")
    deler = re.split(r"^### (AP-\d+) .*$", tekst, flags=re.M)
    pakker = dict(zip(deler[1::2], deler[2::2]))
    assert list(pakker) == re.findall(r"^\| \[(AP-\d+) ", tekst, re.M), "oversikten og pakkene er ikke like"
    for navn, innhold in pakker.items():
        for krav in ("**Mål:**", "**Størrelse:**", "**Status:**", "**Leveranse**", "**Ferdig når**", "- [ ]"):
            assert krav in innhold, f"{navn} mangler {krav}"
