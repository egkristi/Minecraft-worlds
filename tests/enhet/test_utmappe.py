# SPDX-License-Identifier: Apache-2.0
"""Et eldre bygg av samme verden blir liggende, hvis ingen har bedt om noe annet."""

import argparse
import re
from pathlib import Path

import pytest

from minecraft_worlds import utmappe
from minecraft_worlds.konfigurasjon import Konfigurasjonsfeil, les_oppsett
from minecraft_worlds.utmappe import bytt_inn
from minecraft_worlds.valg import FELLES, legg_til, oppsett_fra

ROT = Path(__file__).resolve().parents[2]


def bygg(ut, innhold, **valg):
    ny = ut / "Verden.bygges"
    ny.mkdir()
    (ny / "level.dat").write_text(innhold)
    return bytt_inn(ny, ut / "Verden", **valg)


def test_alle_tidligere_bygg_blir_liggende(tmp_path):
    assert bygg(tmp_path, "første") is None
    kopier = [bygg(tmp_path, "andre"), bygg(tmp_path, "tredje")]  # i samme sekund
    assert (tmp_path / "Verden/level.dat").read_text() == "tredje"
    assert [(k / "level.dat").read_text() for k in kopier] == ["første", "andre"]
    assert all(re.fullmatch(r"Verden_gammel_\d{8}-\d{6}(-2)?", k.name) for k in kopier)


def test_overskriv_fjerner_bare_det_siste_bygget(tmp_path):
    bygg(tmp_path, "første")
    kopi = bygg(tmp_path, "andre")
    assert bygg(tmp_path, "tredje", overskriv=True) is None
    assert (tmp_path / "Verden/level.dat").read_text() == "tredje"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Verden", kopi.name], "kopier fra før blir liggende"


def test_forrige_slettes_foerst_naar_den_nye_er_paa_plass(tmp_path, monkeypatch):
    """Stopper det midt i, skal minst én hel verden finnes."""
    bygg(tmp_path, "første")

    def stopp(mappe):
        assert (tmp_path / "Verden/level.dat").read_text() == "andre", "den nye må være på plass først"
        raise OSError("disken forsvant")

    monkeypatch.setattr(utmappe.shutil, "rmtree", stopp)
    with pytest.raises(OSError, match="disken"):
        bygg(tmp_path, "andre", overskriv=True)
    assert (tmp_path / "Verden.slettes/level.dat").read_text() == "første"


def valgt(*argumenter):
    ap = argparse.ArgumentParser()
    legg_til(ap, *FELLES)
    return oppsett_fra(ap.parse_args(["--konfigurasjon", str(ROT / "configuration.yaml"), *argumenter]), "rognsund")


def test_valget_kommer_fra_kommandolinjen():
    assert valgt()["bygging.overskriv"] is False, "det trygge er standard"
    assert valgt("--overskriv")["bygging.overskriv"] is True


def test_uten_flagget_gjelder_konfigurasjonen(tmp_path):
    fil = tmp_path / "configuration.yaml"
    tekst = (ROT / "configuration.yaml").read_text(encoding="utf8")
    for skrevet, ventet in (("true", True), ("false", False)):
        fil.write_text(re.sub(r"overskriv: false", f"overskriv: {skrevet}", tekst), encoding="utf8")
        assert les_oppsett(fil)["bygging.overskriv"] is ventet
    fil.write_text(re.sub(r"overskriv: false", "overskriv: kanskje", tekst), encoding="utf8")
    with pytest.raises(Konfigurasjonsfeil, match="overskriv"):
        les_oppsett(fil)


def test_begge_byggerne_bruker_valget():
    """Verdenen i ruter hadde sin egen variant, og den slettet alltid det forrige bygget."""
    for fil in ("enkel.py", "samlet.py"):
        kode = (ROT / "src/minecraft_worlds" / fil).read_text(encoding="utf8")
        assert re.search(r'bytt_inn\(world, ferdig, \w+\["bygging.overskriv"\]\)', kode) and ".rename(" not in kode, fil
