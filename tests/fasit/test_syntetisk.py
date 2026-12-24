# SPDX-License-Identifier: Apache-2.0
"""Bygger en oppdiktet øy og kontrollerer høydene og hele innholdet. Tar rundt fem minutter."""

from pathlib import Path

import numpy as np
import pytest

import oppdiktet
from minecraft_worlds import bygging, fasit
from provested import hent_og_bygg

FASIT = Path(__file__).parent / "syntetisk.json.gz"


@pytest.mark.treg
def test_oppdiktet_oy(tmp_path, ny_fasit):
    mapper = ["--ut", str(tmp_path / "ut"), "--cache", str(tmp_path / "cache")]
    a = bygging.argumenter().parse_args(["stjernoya", *mapper, "--prosesser", "2"])
    verden, g = hent_og_bygg(a, bygging.les_stedet(a), tmp_path / "cache", oppdiktet.http)
    rng, avvik = np.random.default_rng(1), []
    while len(avvik) < 150:
        x, z = int(rng.integers(g.W)), int(rng.integers(g.H))
        h = float(oppdiktet.height(g.w + (x + 0.5) * g.s, g.n - (z + 0.5) * g.s))
        if h > 5:
            avvik.append(
                oppdiktet.solid(verden / f"region/r.{x >> 9}.{z >> 9}.mca", x, z) - oppdiktet.STED.hav - h / g.s
            )
    e = np.abs(avvik)
    print(f"høydeavvik i blokker: median {np.median(e):.2f}, 95 % {np.percentile(e, 95):.2f}, maks {e.max():.2f}")
    assert np.percentile(e, 95) <= 1.0, "terrenget treffer ikke den kjente formen"
    if ny_fasit:
        fasit.skriv(fasit.avtrykk(verden), FASIT)
        pytest.skip(f"ny fasit: {FASIT}")
    ulike = fasit.forskjeller(fasit.les(FASIT), fasit.avtrykk(verden))
    assert not ulike, fasit.rapport(verden, ulike)
