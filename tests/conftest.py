# SPDX-License-Identifier: Apache-2.0
"""Felles for alle testene: nettet er sperret, og numpy regner likt på alle maskiner."""

import pytest

import minecraft_worlds  # noqa: F401  må komme før numpy, se __init__.py
import testgrunnlag
import uten_nett


def pytest_addoption(parser):
    parser.addoption(
        "--ny-fasit",
        action="store_true",
        help="lager fasiten på nytt. Forklar i commiten hva som er annerledes i verdenen, og hvorfor det er riktig",
    )


@pytest.fixture
def ny_fasit(request) -> bool:
    return request.config.getoption("--ny-fasit")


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
    """Uten utgivelsen med testgrunnlaget hoppes testene for Pollen over."""
    try:
        return (yield)
    except testgrunnlag.Mangler as e:
        pytest.skip(str(e))
