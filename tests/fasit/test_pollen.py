# SPDX-License-Identifier: Apache-2.0
"""Bygger to utsnitt ved Pollen av det frosne testgrunnlaget, og kontrollerer at de er som før."""

import shutil
from pathlib import Path

import pytest

import testgrunnlag
from minecraft_worlds import bygging, fasit

UTSNITT = {
    "pollen-1-4": ["--utsnitt", "70.3415,22.8356,1000"],
    "pollen-1-1": ["--skala", "1", "--utsnitt", "70.3415,22.8356,500"],
}


@pytest.mark.parametrize("navn", UTSNITT)
def test_pollen_er_uendret(navn, tmp_path, ny_fasit, capfd):
    data = testgrunnlag.hent("data", frosset=True)
    shutil.copytree(data, tmp_path / "cache")
    bygging.main(["stjernoya", *UTSNITT[navn], "--cache", str(tmp_path / "cache"), "--ut", str(tmp_path / "ut")])
    logg = capfd.readouterr().out
    assert "Uten" not in logg and "uten" not in logg, f"noe manglet i testgrunnlaget:\n{logg}"
    verden = next(p for p in (tmp_path / "ut").iterdir() if (p / "region").is_dir())
    fil = Path(__file__).parent / f"{navn}.json.gz"
    if ny_fasit:
        fasit.skriv(fasit.avtrykk(verden), fil)
        pytest.skip(f"ny fasit: {fil}, bygget i {verden}")
    ulike = fasit.forskjeller(fasit.les(fil), fasit.avtrykk(verden))
    assert not ulike, fasit.rapport(verden, ulike, testgrunnlag.hent("verdener", frosset=True) / navn)
