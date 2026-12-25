# SPDX-License-Identifier: Apache-2.0
"""Pakking av ferdige verdener."""

import gzip
import shutil
import struct
import subprocess
import zipfile
import zlib

import pytest

from minecraft_worlds import pakking


def test_pakking_leser_alle_formater(tmp_path):
    for kind, fn in ((1, gzip.compress), (2, zlib.compress), (3, bytes)):
        c = fn(b"chunk" * 50)
        c = struct.pack(">IB", len(c) + 1, kind) + c
        h = bytearray(8192)
        struct.pack_into(">I", h, 0, 2 << 8 | 1)
        f = tmp_path / "r.mca"
        f.write_bytes(bytes(h) + c.ljust(4096, b"\0"))
        b = pakking.unpacked(f)
        n, k = struct.unpack(">IB", b[8192:8197])
        assert k == 3 and b[8197 : 8196 + n] == b"chunk" * 50


def _verden(d, k=2):
    """En liten verden med én region og litt annet."""
    w = d / "Prove"
    (w / "region").mkdir(parents=True)
    h = bytearray(8192)
    body = b""
    for i in range(3):
        c = zlib.compress(bytes([i]) * 9000 + b"chunk" * 40)
        c = struct.pack(">IB", len(c) + 1, 2) + c
        struct.pack_into(">I", h, i * 4, (2 + i) << 8 | 1)
        body += c.ljust(4096, b"\0")
    (w / "region/r.0.0.mca").write_bytes(bytes(h) + body)
    (w / "level.dat").write_bytes(b"abc")
    return w


def test_en_zip_leses_tilbake(tmp_path):
    d = tmp_path
    w = _verden(d)
    z = pakking.en_zip(w, d / "p.zip")
    pakking.kontroller(w, z)


def test_kommandoen_forklarer_seg(tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        pakking.main(["--help"])
    assert e.value.code == 0 and "level.dat" not in capsys.readouterr().err
    with pytest.raises(SystemExit) as e:
        pakking.main([str(tmp_path), str(tmp_path / "ut"), "--en"])
    assert e.value.code == 2 and "mangler level.dat" in capsys.readouterr().err and not (tmp_path / "ut").exists()
    pakking.main([str(_verden(tmp_path)), str(tmp_path / "ut"), "--en"])
    assert (tmp_path / "ut/Prove.zip").is_file() and "uten avvik" in capsys.readouterr().out


@pytest.mark.skipif(not shutil.which("7z"), reason="7z er ikke installert")
def test_7z_leses_tilbake(tmp_path):
    d = tmp_path
    w = _verden(d)
    ut = d / "ut"
    ut.mkdir()
    pakking.seven(w, ut, 1e6)
    inn = d / "inn"
    inn.mkdir()
    for f in ut.glob("*.7z"):
        subprocess.run(["7z", "x", "-y", "-bso0", f"-o{inn}", str(f)], check=True)
    assert (
        pakking.chunker(inn / "Prove/region/r.0.0.mca") == pakking.chunker(w / "region/r.0.0.mca")
        and (inn / "Prove/level.dat").read_bytes() == b"abc"
    )


def test_deler_tar_ikke_mer_plass_enn_en_zip(tmp_path):
    """Delene ble lagret med upakkede chunker. Verdenen tok da nesten tre ganger så mye plass på disken som den skulle."""
    w = _verden(tmp_path)
    r = (w / "region/r.0.0.mca").read_bytes()
    for i in range(1, 4):
        (w / f"region/r.{i}.0.mca").write_bytes(r)
    hele = pakking.deler(w, tmp_path, 1e6)
    en = max(pakking._pakket(p) for p in w.rglob("*.mca"))
    delt = pakking.deler(w, tmp_path, 3 * (en + 200))
    assert [f.name for f in hele] == ["Prove.zip"] and [f.name for f in delt] == [
        "Prove_del1av2.zip",
        "Prove_del2av2.zip",
    ]
    for ut in (hele, delt):
        pakking.kontroller(w, *ut)
        n = {q.filename: q.file_size for f in ut for q in zipfile.ZipFile(f).infolist()}
        assert max(n.values()) <= len(r), "større på disken enn verdenen den er laget av"
    with pytest.raises(AssertionError, match="Filene stemmer ikke"):
        pakking.kontroller(w, delt[0])
