# SPDX-License-Identifier: Apache-2.0
"""Nettstedet i docs/: at lenkene virker, og at menyen i kartet har alle verdenene."""

import json
import re

import pytest

from kartjs import DOCS
from minecraft_worlds.kart import nettkart

ROT = DOCS.parent
SIDER = [
    ROT / "index.html",
    *(DOCS / f for f in ("index.html", "kart/index.html", "docs/index.html", "docs/kart/index.html")),
]


@pytest.mark.parametrize("side", SIDER, ids=lambda f: f.relative_to(ROT).as_posix())
def test_lenkene_peker_paa_noe_som_finnes(side):
    tekst = side.read_text("utf8")
    lenker = re.findall(r'(?:href|src)="([^"${]+)"|url\(([\w/.-]+)\)', tekst)
    egne = {a or b for a, b in lenker if not re.match(r"https?:|#", a or b)}
    assert egne
    for q in sorted(egne):
        sti, _, anker = q.partition("#")
        maal = (side.parent / sti).resolve()
        maal = maal / "index.html" if maal.is_dir() else maal
        assert maal.is_file(), f"{q} finnes ikke"
        if anker and anker not in nettkart_verdener():
            assert f'id="{anker}"' in maal.read_text("utf8"), f"{q} har ikke noe anker"


def nettkart_verdener() -> set[str]:
    return {f.stem for f in (DOCS / "kart").glob("*.json")}


def test_forsiden_skiller_sine_egne_ankere_fra_gamle_lenker_til_kartet():
    """Kartet lå i docs/. En lenke som docs/#rognsund/fra-1234 er delt av folk, og skal fortsatt åpne kartet."""
    tekst = (DOCS / "index.html").read_text("utf8")
    (liste,) = re.findall(r"!(\[[^]]+\])\.includes\(h\(\)\)", tekst)
    ankere = set(re.findall(r'<(?:section|header)[^>]* id="([^"]+)"', tekst))
    assert set(json.loads(liste)) == ankere and not ankere & nettkart_verdener()
    assert 'location.replace("kart/"+location.hash)' in tekst
    assert 'addEventListener("hashchange"' in tekst, (
        "en lenke limt inn mens forsiden er åpen, laster ikke siden på nytt"
    )
    assert 'location.replace("../kart/"+location.hash)' in (DOCS / "docs/index.html").read_text("utf8")


def test_menyen_i_kartet_lages_av_verdenene(tmp_path):
    kart = lambda navn, b, h, s: json.dumps(dict(navn=navn, bredde=b, hoyde=h, s=s))
    (tmp_path / "a.json").write_text(kart("Øya", 1000, 500, 4), encoding="utf8")
    (tmp_path / "b.json").write_text(kart("Alt", 9000, 9000, 4), encoding="utf8")
    nettkart.skriv_listen(tmp_path)
    svar = (tmp_path / "verdener.js").read_text("utf8")
    assert svar == 'const VERDENER = {"b": "Alt", "a": "Øya"}, KM = {"b": [36, 36], "a": [4, 2]};\n'
    gammel = (DOCS / "kart/verdener.js").read_text("utf8")
    assert set(re.findall(r'"(\w+)": "', gammel)) == nettkart_verdener()
