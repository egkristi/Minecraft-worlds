# SPDX-License-Identifier: Apache-2.0
"""Felles for alle testene: nettet er sperret, og numpy regner likt på alle maskiner."""

import minecraft_worlds  # noqa: F401  først av alt, for den bestemmer hvordan numpy regner. Se __init__.py

# isort: split
import shutil
from datetime import timedelta
from pathlib import Path

import pytest

import karttjener
import provested
import testgrunnlag
import uten_nett
from minecraft_worlds.konfigurasjon import les_oppsett

ROT = Path(__file__).resolve().parents[1]


def pytest_addoption(parser):
    parser.addoption(
        "--ny-fasit",
        action="store_true",
        help="lager fasiten på nytt. Forklar i commiten hva som er annerledes i verdenen, og hvorfor det er riktig",
    )


@pytest.fixture
def ny_fasit(request) -> bool:
    return request.config.getoption("--ny-fasit")


@pytest.fixture
def oppsett():
    """Den felles konfigurasjonen i repoet."""
    return les_oppsett(ROT / "configuration.yaml")


@pytest.fixture(autouse=True)
def sperret_nett(request):
    """Bare tester merket med nett får bruke nettet."""
    if request.node.get_closest_marker("nett"):
        yield
        return
    aapne = uten_nett.sperr()
    yield
    aapne()


@pytest.fixture(scope="session")
def fylt(tmp_path_factory):
    """Et prosjekt der alt er hentet én gang: (mappen, det kildene ble spurt om, øyeblikksbildet, cachen)."""
    rot = tmp_path_factory.mktemp("fylt")
    provested.lag(rot)
    with pytest.MonkeyPatch.context() as m, karttjener.kjor(provested.DAG - timedelta(days=40)) as t:
        m.setenv("no_proxy", "127.0.0.1")
        c, b, _ = provested.Prosjekt(rot, t).hent()
        return rot, t.telling(), b, c


@pytest.fixture
def prosjekt(fylt, tmp_path, monkeypatch):
    """En kopi av prosjektet, og en ny prøvetjener."""
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    shutil.copytree(fylt[0], tmp_path / "p")
    with karttjener.kjor(provested.DAG - timedelta(days=40)) as t:
        yield provested.Prosjekt(tmp_path / "p", t)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item):
    """Uten utgivelsen med testgrunnlaget hoppes testene for Pollen over, til den er påkrevd."""
    try:
        return (yield)
    except testgrunnlag.Mangler as e:
        if not testgrunnlag.kan_hoppes_over():
            raise
        pytest.skip(str(e))
