# SPDX-License-Identifier: Apache-2.0
"""Når testgrunnlaget er påkrevd, skal GitHub aldri være grønn uten at Pollen er kontrollert."""

import pytest

import testgrunnlag


@pytest.mark.parametrize(
    ("paakrevd", "ci", "ventet"), [(False, "true", True), (True, "true", False), (True, "", True), (False, "", True)]
)
def test_naar_testene_for_pollen_kan_hoppes_over(monkeypatch, paakrevd, ci, ventet):
    monkeypatch.setattr(testgrunnlag, "beskrivelse", lambda: {"paakrevd": paakrevd})
    monkeypatch.setenv("CI", ci)
    assert testgrunnlag.kan_hoppes_over() is ventet
