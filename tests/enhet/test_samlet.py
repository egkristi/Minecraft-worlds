# SPDX-License-Identifier: Apache-2.0
"""Gjenopptakelse av Rognsund: hva som må være likt for at det som er lagret, kan brukes om igjen."""

from minecraft_worlds.samlet import byggeversjon


def test_lagret_arbeid_brukes_ikke_med_en_annen_regnemaate(oppsett, monkeypatch):
    foer = byggeversjon(oppsett)
    assert byggeversjon(oppsett) == foer
    monkeypatch.setenv("NPY_DISABLE_CPU_FEATURES", "")
    assert byggeversjon(oppsett) != foer


def test_lagret_arbeid_brukes_ikke_med_en_annen_kilde(oppsett):
    foer = byggeversjon(oppsett)
    oppsett.data["kilder"]["nhm_dtm"]["dekning"] = "en_annen"
    assert byggeversjon(oppsett) != foer
