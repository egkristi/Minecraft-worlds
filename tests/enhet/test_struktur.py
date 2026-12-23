# SPDX-License-Identifier: Apache-2.0
"""Reglene for koden: ingen filer i roten, lisens i hver fil, og ingen globale variabler som endres."""

import ast
from pathlib import Path

import pytest

ROT = Path(__file__).resolve().parents[2]
FILER = sorted((ROT / "src").rglob("*.py"))
ENDRER = {"append", "extend", "insert", "add", "update", "setdefault", "pop", "popitem", "remove", "discard", "clear"}


def _rot(n):
    """Navnet helt til venstre i a.b[c].d."""
    while isinstance(n, ast.Attribute | ast.Subscript):
        n = n.value
    return n.id if isinstance(n, ast.Name) else None


def _bundet(noder):
    """Navnene som får en verdi i noen av nodene."""
    ut = set()
    for n in noder:
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            ut.add(n.id)
        elif isinstance(n, ast.arg):
            ut.add(n.arg)
        elif isinstance(n, ast.Import | ast.ImportFrom):
            ut |= {(a.asname or a.name).split(".")[0] for a in n.names}
    return ut


def globale_endringer(kode: str) -> list[str]:
    """Stedene der en funksjon endrer noe som hører til en modul."""
    tre, ut = ast.parse(kode), []
    ytre = [n for d in tre.body if not isinstance(d, ast.FunctionDef | ast.ClassDef) for n in ast.walk(d)]
    modul = _bundet(ytre)
    for f in (n for n in ast.walk(tre) if isinstance(n, ast.FunctionDef | ast.Lambda)):
        lokale = _bundet(
            n for g in ast.walk(tre) if isinstance(g, ast.FunctionDef | ast.Lambda) and _inni(f, g) for n in ast.walk(g)
        )
        for n in ast.walk(f):
            if isinstance(n, ast.Global):
                ut.append(f"linje {n.lineno}: global {', '.join(n.names)}")
            mal = []
            if isinstance(n, ast.Assign | ast.Delete):
                mal = n.targets
            elif isinstance(n, ast.AugAssign | ast.AnnAssign):
                mal = [n.target]
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ENDRER:
                mal = [n.func]
            for m in (q for t in mal for q in (t.elts if isinstance(t, ast.Tuple) else [t])):
                if isinstance(m, ast.Attribute | ast.Subscript) and _rot(m) in modul - lokale:
                    ut.append(f"linje {n.lineno}: {ast.unparse(m)}")
    return sorted(set(ut))


def _inni(f, g):
    """Er f den samme som g, eller skrevet inne i den?"""
    return any(n is f for n in ast.walk(g))


def test_regelen_finner_det_den_skal():
    assert globale_endringer("X = 1\ndef f():\n    global X\n    X = 2") == ["linje 3: global X"]
    assert globale_endringer("from . import a\ndef f():\n    a.HAV = 3") == ["linje 3: a.HAV"]
    assert globale_endringer("L = {}\ndef f():\n    L.update(a=1)\n    L[2] = 3") == [
        "linje 3: L.update",
        "linje 4: L[2]",
    ]
    assert globale_endringer("L = []\ndef f(L):\n    L.append(1)\ndef g():\n    L = []\n    L.append(1)") == []


@pytest.mark.parametrize("fil", FILER, ids=lambda p: p.relative_to(ROT / "src").as_posix())
def test_ingen_endrer_globale_variabler(fil):
    assert globale_endringer(fil.read_text(encoding="utf8")) == []


def test_ingen_kode_i_roten():
    assert [p.name for p in ROT.glob("*.py")] == []


@pytest.mark.parametrize("mappe", ["src", "tests"])
def test_hver_fil_har_lisens(mappe):
    uten = [
        p for p in (ROT / mappe).rglob("*.py") if "SPDX-License-Identifier: Apache-2.0" not in p.read_text("utf8")[:200]
    ]
    assert uten == []


def test_motoren_kjenner_ikke_kildene():
    """Motoren skal kunne brukes med hvilke som helst kartdata, og vet ikke hvilke steder som finnes."""
    for p in (ROT / "src/minecraft_worlds/motor").glob("*.py"):
        for n in ast.walk(ast.parse(p.read_text(encoding="utf8"))):
            if isinstance(n, ast.ImportFrom):
                assert "kilder" not in (n.module or "") and "konfigurasjon" not in (n.module or ""), p.name


def test_verktoyene_i_tests_kan_lastes():
    """De kjøres sjelden, så en flyttet modul ville ellers ikke blitt oppdaget."""
    import lag_testgrunnlag
    import testgrunnlag

    assert callable(lag_testgrunnlag.main) and callable(testgrunnlag.hent)
