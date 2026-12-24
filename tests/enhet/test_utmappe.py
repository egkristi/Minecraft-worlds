# SPDX-License-Identifier: Apache-2.0
"""En eldre verden skal aldri slettes av et nytt bygg."""

import re
from pathlib import Path

from minecraft_worlds.utmappe import bytt_inn

KODE = Path(__file__).resolve().parents[2] / "src/minecraft_worlds"


def bygg(ut, innhold):
    ny = ut / "Verden.bygges"
    ny.mkdir()
    (ny / "level.dat").write_text(innhold)
    return bytt_inn(ny, ut / "Verden")


def test_alle_tidligere_bygg_blir_liggende(tmp_path):
    assert bygg(tmp_path, "første") is None
    kopier = [bygg(tmp_path, "andre"), bygg(tmp_path, "tredje")]  # i samme sekund
    assert (tmp_path / "Verden/level.dat").read_text() == "tredje"
    assert [(k / "level.dat").read_text() for k in kopier] == ["første", "andre"]
    assert all(re.fullmatch(r"Verden_gammel_\d{8}-\d{6}(-2)?", k.name) for k in kopier)


def test_begge_byggerne_bruker_den():
    """Verdenen i ruter hadde sin egen variant, og den slettet det forrige bygget."""
    for fil in ("enkel.py", "samlet.py"):
        kode = (KODE / fil).read_text(encoding="utf8")
        assert "bytt_inn(world, ferdig)" in kode and ".rename(" not in kode, fil
