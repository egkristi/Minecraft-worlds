# SPDX-License-Identifier: Apache-2.0
"""Cachen: filene ligger etter sjekksum, registeret vet hvor de kom fra, og kildene spørres bare når det trengs."""

import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from minecraft_worlds.kilder.cache import Cache, Kall
from minecraft_worlds.kilder.nett import IkkeFunnet

DAG = datetime(2026, 12, 24, 12, tzinfo=UTC)


def kilde(navn="a", dager=30):
    return SimpleNamespace(navn=navn, lisens="CC-BY-4.0", kontroller_etter_dager=dager)


class Tjeneste:
    """Gir data, og teller spørringene."""

    def __init__(self, data=b"data"):
        self.data, self.spurt = data, []

    def __call__(self, url, *a, **k):
        self.spurt.append(url)
        if isinstance(self.data, Exception):
            raise self.data
        return self.data


def cache(mappe, http, dag=0, **valg):
    return Cache(mappe, http, klokke=lambda: DAG + timedelta(days=dag), **valg)


def les(c, k=None, navn="x.bin"):
    return c.for_kilde(k or kilde()).adresse(navn, "https://a.invalid/x").read_bytes()


def test_filen_hentes_bare_en_gang(tmp_path):
    t = Tjeneste()
    for _ in range(2):
        c = cache(tmp_path, t)
        assert les(c) == les(c) == b"data"
    assert len(t.spurt) == 1 and list(c.brukt) == [("a", "x.bin")]


def test_registeret_sier_hvor_filen_kom_fra(tmp_path):
    les(cache(tmp_path, Tjeneste()))
    d = json.loads((tmp_path / "deler/a/x.bin.json").read_text("utf8"))
    sha = "3a6eb0790f39ac87c94f3856b2dd2c5d110e6811602261a9a923d3bb23adc8b7"
    assert d["filer"]["x.bin"][:2] == [sha, 4] and d["lisens"] == "CC-BY-4.0"
    assert d["hentet"] == d["kontrollert"] == "2026-12-24T12:00:00Z"
    assert (tmp_path / f"filer/3a/{sha}.bin").read_bytes() == b"data"


def test_like_filer_lagres_en_gang(tmp_path):
    c = cache(tmp_path, Tjeneste())
    les(c, navn="x.bin"), les(c, navn="y.bin"), les(c, kilde("b"))
    assert len(list((tmp_path / "filer").glob("*/*"))) == 1 and len(c.brukt) == 3


def test_ugyldig_svar_lagres_ikke(tmp_path):
    def nei(d):
        raise RuntimeError("ødelagt")

    with pytest.raises(RuntimeError, match="ødelagt"):
        cache(tmp_path, Tjeneste()).for_kilde(kilde()).adresse("x.bin", "https://a.invalid", nei)
    assert list(tmp_path.iterdir()) == []


def test_et_avbrudd_etterlater_ingen_halv_fil(tmp_path, monkeypatch):
    from pathlib import Path

    skriv = Path.write_bytes

    def stopp(self, d):
        skriv(self, d[:2])
        raise KeyboardInterrupt

    with monkeypatch.context() as m, pytest.raises(KeyboardInterrupt):
        m.setattr(Path, "write_bytes", stopp)
        les(cache(tmp_path, Tjeneste()))
    assert not [p for p in tmp_path.rglob("*") if p.is_file()]
    assert les(cache(tmp_path, Tjeneste())) == b"data"


def test_etter_fristen_kontrolleres_filen_og_byttes_bare_naar_den_er_endret(tmp_path):
    t = Tjeneste()
    les(cache(tmp_path, t))
    les(cache(tmp_path, t, dag=29))
    assert len(t.spurt) == 1, "innenfor fristen"
    c = cache(tmp_path, t, dag=30)
    assert les(c) == b"data" and c.hva == {"uendret": ["a/x.bin"]} and len(t.spurt) == 2
    d = json.loads((tmp_path / "deler/a/x.bin.json").read_text("utf8"))
    assert d["kontrollert"][:10] == "2027-01-23" and d["hentet"][:10] == "2026-12-24"
    les(cache(tmp_path, t, dag=59))
    assert len(t.spurt) == 2, "fristen løper fra kontrollen"
    t.data = b"nye data"
    c = cache(tmp_path, t, dag=60)
    assert les(c) == b"nye data" and c.hva == {"endret": ["a/x.bin"]}
    assert len(list((tmp_path / "filer").glob("*/*"))) == 2, "den gamle blir liggende til ingen bruker den"


def test_uten_frist_kontrolleres_det_bare_naar_noen_ber_om_det(tmp_path):
    t, k = Tjeneste(), kilde(dager=None)
    les(cache(tmp_path, t), k)
    les(cache(tmp_path, t, dag=5000), k)
    assert len(t.spurt) == 1
    les(cache(tmp_path, t, oppdater=["a"]), k)
    les(cache(tmp_path, t, oppdater=["b"]), k)
    assert len(t.spurt) == 2


def test_bare_mangler_spor_aldri_om_noe_som_finnes(tmp_path):
    t = Tjeneste()
    les(cache(tmp_path, t))
    les(cache(tmp_path, t, dag=900, bare_mangler=True, oppdater=["a"]))
    assert len(t.spurt) == 1


def test_det_gamle_beholdes_naar_kilden_ikke_svarer(tmp_path, capfd):
    t = Tjeneste()
    les(cache(tmp_path, t))
    t.data = RuntimeError("stengt for vedlikehold")
    c = cache(tmp_path, t, dag=100)
    assert les(c) == b"data" and c.hva == {"beholdt": ["a/x.bin"]} and not c.feilet
    assert "bruker den fra 2026-12-24: stengt for vedlikehold" in capfd.readouterr().out
    les(cache(tmp_path, t, dag=101))
    assert len(t.spurt) == 3, "den prøves igjen neste gang"


def test_et_svar_om_at_noe_ikke_finnes_huskes(tmp_path):
    t = Tjeneste(IkkeFunnet("404"))
    for dag in (0, 29):
        with pytest.raises(IkkeFunnet):
            les(cache(tmp_path, t, dag))
    assert len(t.spurt) == 1
    t.data = b"kom senere"
    assert les(cache(tmp_path, t, dag=31)) == b"kom senere"


def test_en_feil_er_ikke_et_svar_og_prøves_bare_en_gang_per_kjoring(tmp_path):
    t = Tjeneste(RuntimeError("nede"))
    c = cache(tmp_path, t)
    for _ in range(2):
        with pytest.raises(RuntimeError, match="nede"):
            les(c)
    assert len(t.spurt) == 1 and c.feilet == {("a", "x.bin"): "nede"}
    t.data = b"oppe igjen"
    assert les(cache(tmp_path, t)) == b"oppe igjen"


# ---------------------------------------------------------------- ødelagte og flyttede filer
@pytest.mark.parametrize("skade", ["kortere", "like lang", "borte"])
def test_en_odelagt_fil_hentes_paa_nytt(tmp_path, skade):
    t = Tjeneste()
    les(cache(tmp_path, t))
    (fil,) = (tmp_path / "filer").glob("*/*")
    if skade == "borte":
        fil.unlink()
    else:
        fil.write_bytes({"kortere": b"da", "like lang": b"dada"}[skade])
    assert les(cache(tmp_path, t)) == b"data" and len(t.spurt) == 2


def test_grundig_kontroll_finner_en_skade_som_ikke_synes_paa_datoen(tmp_path):
    import os

    t = Tjeneste()
    les(cache(tmp_path, t))
    (fil,) = (tmp_path / "filer").glob("*/*")
    s = fil.stat()
    fil.write_bytes(b"dada")
    os.utime(fil, ns=(s.st_atime_ns, s.st_mtime_ns))
    assert les(cache(tmp_path, t)) == b"dada", "den raske kontrollen ser bare på størrelse og dato"
    assert les(cache(tmp_path, t, grundig=True)) == b"data"


def test_en_kopiert_cache_brukes_uten_nye_sporringer(tmp_path):
    t = Tjeneste()
    les(cache(tmp_path / "a", t))
    shutil.copytree(tmp_path / "a", tmp_path / "b", copy_function=shutil.copyfile)  # nye datoer
    assert les(cache(tmp_path / "b", t)) == b"data" and len(t.spurt) == 1


def test_et_odelagt_register_betyr_bare_ny_nedlasting(tmp_path):
    t = Tjeneste()
    les(cache(tmp_path, t))
    (tmp_path / "deler/a/x.bin.json").write_text("{halv")
    assert les(cache(tmp_path, t)) == b"data" and len(t.spurt) == 2


def test_mange_om_gangen_gir_en_sporring_per_fil(tmp_path):
    t = Tjeneste()
    c = cache(tmp_path, t)
    with ThreadPoolExecutor(8) as ex:
        assert set(ex.map(lambda i: les(c, navn=f"{i % 5}.bin"), range(200))) == {b"data"}
    assert len(t.spurt) == 5


# ---------------------------------------------------------------- den gamle ordningen
def test_gamle_filer_tas_inn_uten_sporringer(tmp_path):
    (tmp_path / "stedet").mkdir()
    (tmp_path / "stedet/x.bin").write_bytes(b"fra foer")
    (tmp_path / "stedet/tom.bin").write_bytes(b"")
    t = Tjeneste()
    c = cache(tmp_path, t)
    assert les(c) == b"fra foer" and t.spurt == [] and c.hva == {"tatt inn": ["a/x.bin"]}
    assert (tmp_path / "stedet/x.bin").read_bytes() == b"fra foer", "originalen blir liggende"
    (fil,) = (tmp_path / "filer").glob("*/*")
    assert fil.stat().st_ino == (tmp_path / "stedet/x.bin").stat().st_ino, "uten å bruke mer plass"
    assert les(c, navn="tom.bin") == b"data" and len(t.spurt) == 1, "en tom fil er en avbrutt nedlasting"


def test_en_gammel_kommune_tas_inn_bare_naar_den_er_hel(tmp_path):
    for nr, hel in (("1", True), ("2", False)):
        m = tmp_path / f"geonorge/n50_{nr}"
        m.mkdir(parents=True)
        (m / "kart.gml").write_bytes(b"<gml/>")
        if hel:
            (m / "ferdig").write_text('{"epsg": "25833", "hentet": "2026-11-01", "filer": ["a.zip"]}')
    k, t = kilde("n50"), Tjeneste()
    c = cache(tmp_path, t, bare_mangler=True)
    hent = lambda nr: c.for_kilde(k).filer(f"n50_{nr}", Kall("ny.gml", lambda: t("u")))
    assert list(hent("1")) == ["kart.gml"] and t.spurt == []
    assert c.brukt["n50", "n50_1"].hentet == "2026-11-01T00:00:00Z"
    assert list(hent("2")) == ["ny.gml"]
