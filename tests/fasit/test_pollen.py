# SPDX-License-Identifier: Apache-2.0
"""Bygger to utsnitt ved Pollen av det frosne testgrunnlaget, og kontrollerer at de er som før."""

import re
import shutil
from pathlib import Path

import pytest

import testgrunnlag
from minecraft_worlds import fasit, kommando

ROT = Path(__file__).resolve().parents[2]

UTSNITT = {
    "pollen-1-4": ["--utsnitt", "70.3415,22.8356,1000"],
    "pollen-1-1": ["--skala", "1", "--utsnitt", "70.3415,22.8356,500"],
}


@pytest.mark.parametrize("navn", UTSNITT)
def test_pollen_er_uendret(navn, tmp_path, ny_fasit, capfd):
    data = testgrunnlag.hent("data", frosset=True)
    shutil.copytree(data, tmp_path / "cache")
    shutil.copytree(ROT / "verdener", tmp_path / "verdener")
    shutil.copy(ROT / "configuration.yaml", tmp_path)
    y = tmp_path / "verdener/stjernoya/verden.yaml"
    tekst, antall = re.subn(r"(?m)^kommuner: .*$", 'kommuner: ["5601"]', y.read_text("utf8"))
    assert antall == 1, "testgrunnlaget har bare Alta, som Pollen ligger i"
    y.write_text(tekst, "utf8")
    felles = ["--konfigurasjon", str(tmp_path / "configuration.yaml"), "--cache", str(tmp_path / "cache")]
    sted = ["stjernoya", *UTSNITT[navn], *felles]
    assert kommando.main(["hent", *sted, "--bare-mangler"]) == 0, "testgrunnlaget skal ha alt, og nettet er sperret"
    assert kommando.main(["bygg", *sted, "--ut", str(tmp_path / "ut")]) == 0
    logg = capfd.readouterr().out
    assert "Uten" not in logg and "uten" not in logg and "0 spørringer" in logg, (
        f"noe manglet i testgrunnlaget:\n{logg}"
    )
    verden = next(p for p in (tmp_path / "ut").iterdir() if (p / "region").is_dir())
    fil = Path(__file__).parent / f"{navn}.json.gz"
    if ny_fasit:
        fasit.skriv(fasit.avtrykk(verden), fil)
        pytest.skip(f"ny fasit: {fil}, bygget i {verden}")
    ulike = fasit.forskjeller(fasit.les(fil), fasit.avtrykk(verden))
    assert not ulike, fasit.rapport(verden, ulike, testgrunnlag.hent("verdener", frosset=True) / navn)
