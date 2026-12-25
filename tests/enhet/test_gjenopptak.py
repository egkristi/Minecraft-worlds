# SPDX-License-Identifier: Apache-2.0
"""Gjenopptakelse av en verden i ruter: hva som må være likt for at det som er lagret, kan brukes om igjen."""

from pathlib import Path

import pytest

from minecraft_worlds.bygger import byggeversjon
from minecraft_worlds.konfigurasjon import les_oppsett


@pytest.fixture
def oppsett():
    return les_oppsett(Path(__file__).parents[2] / "configuration.yaml", "rognsund")


def test_lagret_arbeid_brukes_ikke_med_en_annen_regnemaate(oppsett, monkeypatch):
    foer = byggeversjon(oppsett)
    assert byggeversjon(oppsett) == foer
    monkeypatch.setenv("NPY_DISABLE_CPU_FEATURES", "")
    assert byggeversjon(oppsett) != foer


def test_lagret_arbeid_brukes_ikke_med_en_annen_kilde(oppsett):
    foer = byggeversjon(oppsett)
    oppsett.data["kilder"]["nhm_dtm"]["dekning"] = "en_annen"
    assert byggeversjon(oppsett) != foer


@pytest.mark.parametrize(
    ("sti", "verdi"),
    [
        ("utsnitt.ramme_m.vest", -72000),
        ("utsnitt.full_detalj.kommuner", []),
        ("minecraft.havniva_y", 45),
        ("bygging.ruter.overlapp_blokker", 128),
        ("geologi.standard", "gabbro"),
        ("geologi.soner", []),
        ("kommuner", ["5601"]),
    ],
)
def test_lagret_arbeid_brukes_ikke_med_en_annen_definisjon(oppsett, sti, verdi):
    foer = byggeversjon(oppsett)
    *foran, siste = sti.split(".")
    (oppsett[".".join(foran)] if foran else oppsett.data)[siste] = verdi
    assert byggeversjon(oppsett) != foer
