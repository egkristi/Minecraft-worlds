# SPDX-License-Identifier: Apache-2.0
"""Cachen og nettet bak den."""

import io
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import pytest

import uten_nett
from minecraft_worlds.kilder.cache import Cache, Nett


def ingen(url, *a, **k):
    raise AssertionError(f"skulle ikke hentet {url}")


def test_filen_hentes_bare_en_gang(tmp_path):
    svar = []
    c = Cache(tmp_path, ingen)
    for _ in range(2):
        f = c.fil("a.bin", lambda: svar.append(1) or b"data")
        assert f.read_bytes() == b"data"
    assert svar == [1] and c.brukt == {tmp_path / "a.bin"}


def test_ugyldig_svar_lagres_ikke(tmp_path):
    def nei(d):
        raise RuntimeError("ødelagt")

    with pytest.raises(RuntimeError, match="ødelagt"):
        Cache(tmp_path, ingen).fil("a.bin", lambda: b"feil", nei)
    assert list(tmp_path.iterdir()) == []


def test_undermapper_husker_sammen(tmp_path):
    c = Cache(tmp_path, ingen)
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
        Nett("prøve/1.0", 3, 4, 10)("https://eksempel.invalid/")
    assert len(kall) == forsok
    assert kall[0].get_header("User-agent") == "prøve/1.0"


def test_nettet_er_sperret_i_testene():
    with pytest.raises((uten_nett.Sperret, OSError), match="Testen prøvde"):
        urllib.request.urlopen("http://192.0.2.1/", timeout=2)


def test_hoyst_saa_mange_samtidige_per_tjener(monkeypatch):
    naa, mest, laas = Counter(), Counter(), threading.Lock()

    @contextmanager
    def urlopen(q, timeout):
        vert = q.host
        with laas:
            naa[vert] += 1
            mest[vert] = max(mest[vert], naa[vert])
        time.sleep(0.01)
        with laas:
            naa[vert] -= 1
        yield io.BytesIO(b"svar")

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    nett = Nett("prøve/1.0", samtidige_per_tjener=2, forsok=1, tidsgrense_s=10)
    adresser = [f"https://{v}.invalid/{i}" for i in range(12) for v in ("a", "b")]
    with ThreadPoolExecutor(12) as ex:
        assert set(ex.map(nett, adresser)) == {b"svar"}
    assert mest == {"a.invalid": 2, "b.invalid": 2}
