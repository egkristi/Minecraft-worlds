# SPDX-License-Identifier: Apache-2.0
"""Felles for alle testene: nettet er sperret, og numpy regner likt på alle maskiner."""

from pathlib import Path

import pytest

import minecraft_worlds  # noqa: F401  må komme før numpy, se __init__.py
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


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item):
    """Uten utgivelsen med testgrunnlaget hoppes testene for Pollen over, til den er påkrevd."""
    try:
        return (yield)
    except testgrunnlag.Mangler as e:
        if not testgrunnlag.kan_hoppes_over():
            raise
        pytest.skip(str(e))
