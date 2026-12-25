# SPDX-License-Identifier: Apache-2.0
"""Nettlaget: få spørringer om gangen, og hensyn til det tjenesten svarer."""

import io
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import pytest

import uten_nett
from minecraft_worlds.kilder.nett import Nett, Svar, httpdato, ventetid


@pytest.fixture
def svarer(monkeypatch):
    """svarer(kode, hoder) gir (nettet, det som ble spurt om, pausene) når tjenesten alltid svarer med en feilkode."""

    def lag(kode, hoder=None):
        kall, pauser = [], []

        def urlopen(q, timeout):
            kall.append(q)
            raise urllib.error.HTTPError(q.full_url, kode, "nei", hoder or {}, None)

        monkeypatch.setattr(urllib.request, "urlopen", urlopen)
        monkeypatch.setattr("time.sleep", pauser.append)
        return Nett("prøve/1.0", 3, 4, 10), kall, pauser

    return lag


@pytest.mark.parametrize(("kode", "forsok"), [(400, 1), (401, 1), (403, 1), (404, 1), (503, 4)])
def test_klart_nei_gir_ikke_nye_forsok(svarer, kode, forsok):
    nett, kall, _ = svarer(kode)
    with pytest.raises(RuntimeError, match="Fikk ikke hentet"):
        nett("https://eksempel.invalid/")
    assert len(kall) == forsok == nett.sporringer
    assert kall[0].get_header("User-agent") == "prøve/1.0"


def test_uendret_er_et_vanlig_svar(svarer):
    nett, kall, _ = svarer(304, {"ETag": '"a"'})
    s = nett.svar("https://eksempel.invalid/", headers={"If-None-Match": '"a"'})
    assert (s.kode, s.data, s.etag, len(kall)) == (304, b"", '"a"', 1)


def test_ventetiden_blir_lengre_og_folger_tjenesten(svarer):
    nett, _, pauser = svarer(503)
    with pytest.raises(RuntimeError):
        nett("https://eksempel.invalid/")
    assert pauser == [2, 6, 10], "ingen pause etter det siste forsøket"
    nett, _, pauser = svarer(429, {"Retry-After": "30"})
    with pytest.raises(RuntimeError):
        nett("https://eksempel.invalid/")
    assert pauser == [30, 30, 30]


def test_lang_ventetid_betyr_prov_igjen_senere(svarer):
    nett, kall, pauser = svarer(429, {"Retry-After": "3600"})
    with pytest.raises(RuntimeError, match="ber oss vente i 60 minutter"):
        nett("https://eksempel.invalid/")
    assert len(kall) == 1 and pauser == []


def test_ventetiden_kan_vaere_et_tidspunkt():
    om_litt = format_datetime(datetime.now(UTC) + timedelta(seconds=50), usegmt=True)
    assert 40 < ventetid({"Retry-After": om_litt}) <= 50
    assert ventetid({"Retry-After": "tull"}) == ventetid({}) == ventetid(None) == 0


def test_datoer_kan_sammenlignes_og_sendes_tilbake():
    s = Svar(206, b"P", {"last-modified": "Fri, 18 Dec 2026 05:00:00 GMT", "content-range": "bytes 0-0/55100000"})
    assert s.endret == "2026-12-18T05:00:00Z" and s.storrelse == 55100000
    assert httpdato(s.endret) == s.hoder["last-modified"]
    assert Svar(200, b"abc").endret == "" and Svar(200, b"abc").storrelse == 3


def test_nettet_er_sperret_i_testene():
    with pytest.raises((uten_nett.Sperret, OSError), match="Testen prøvde"):
        urllib.request.urlopen("http://192.0.2.1/", timeout=2)


def test_en_mellomtjener_paa_maskinen_slipper_ingen_ut(monkeypatch):
    """Testen av Pollen hentet kartdata fra Kartverket uten at noen merket det, for trafikken gikk om 127.0.0.1."""
    monkeypatch.setenv("https_proxy", "http://127.0.0.1:9")
    monkeypatch.setattr(urllib.request, "_opener", None)
    with pytest.raises((uten_nett.Sperret, OSError), match="Testen prøvde"):
        urllib.request.urlopen("https://kartverket.invalid/", timeout=2)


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
    assert nett.sporringer == 24 and nett.byte == 24 * 4
