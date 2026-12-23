# SPDX-License-Identifier: Apache-2.0
"""Cachen og nettet bak den."""

import urllib.error
import urllib.request

import pytest

import uten_nett
from minecraft_worlds.kilder.cache import Cache, http


def test_filen_hentes_bare_en_gang(tmp_path):
    svar = []
    c = Cache(tmp_path)
    for _ in range(2):
        f = c.fil("a.bin", lambda: svar.append(1) or b"data")
        assert f.read_bytes() == b"data"
    assert svar == [1] and c.brukt == {tmp_path / "a.bin"}


def test_ugyldig_svar_lagres_ikke(tmp_path):
    def nei(d):
        raise RuntimeError("ødelagt")

    with pytest.raises(RuntimeError, match="ødelagt"):
        Cache(tmp_path).fil("a.bin", lambda: b"feil", nei)
    assert list(tmp_path.iterdir()) == []


def test_undermapper_husker_sammen(tmp_path):
    c = Cache(tmp_path)
    c.under("a").fil("b.bin", lambda: b"1")
    assert c.brukt == {tmp_path / "a" / "b.bin"}


@pytest.mark.parametrize(("kode", "forsok"), [(400, 1), (401, 1), (403, 1), (404, 1), (503, 4)])
def test_klart_nei_gir_ikke_nye_forsok(monkeypatch, kode, forsok):
    kall = []

    def urlopen(q, timeout):
        kall.append(q)
        raise urllib.error.HTTPError(q.full_url, kode, "nei", {}, None)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr("time.sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="Fikk ikke hentet"):
        http("https://eksempel.invalid/")
    assert len(kall) == forsok
    assert "github.com/egkristi/Minecraft-worlds" in kall[0].get_header("User-agent")


def test_nettet_er_sperret_i_testene():
    with pytest.raises((uten_nett.Sperret, OSError), match="Testen prøvde"):
        urllib.request.urlopen("http://192.0.2.1/", timeout=2)
