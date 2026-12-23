# SPDX-License-Identifier: Apache-2.0
"""Kommandoen minecraft-worlds."""

import subprocess
import sys

import pytest

from minecraft_worlds import kommando


def test_uten_argumenter_vises_hjelpen(capsys):
    assert kommando.main([]) == 2
    assert "bygg" in capsys.readouterr().err
    assert kommando.main(["--help"]) == 0


@pytest.mark.parametrize(
    "arg",
    [
        ["bygg", "--help"],
        ["ny", "--help"],
        ["kontroller", "--help"],
        ["vis", "--help"],
        ["gps", "--help"],
        ["fasit", "--help"],
    ],
)
def test_delene_kan_lastes(arg, capsys):
    with pytest.raises(SystemExit) as e:
        kommando.main(arg)
    assert e.value.code == 0 and capsys.readouterr().out.startswith("usage: minecraft-worlds")


def test_alle_delene_finnes():
    import importlib

    for modul, _ in kommando.DELER.values():
        assert callable(importlib.import_module(f"minecraft_worlds.{modul}").main)


def test_kan_kjores_som_modul():
    r = subprocess.run(
        [sys.executable, "-m", "minecraft_worlds", "--help"], capture_output=True, text=True, encoding="utf8"
    )
    assert r.returncode == 0 and "minecraft-worlds" in r.stdout
