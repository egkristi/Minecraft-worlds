# SPDX-License-Identifier: Apache-2.0
"""Høydeprofilen i nettkartet. Kjører docs/kart/kartlogikk.js i Node."""

import base64
import json
import zlib

import numpy as np
import pytest

from kartjs import DOCS, js
from minecraft_worlds.kart import nettkart

LES = "const les = (d, t) => K.lesHoyder(d, new Uint8Array(Buffer.from(t, 'base64')));"
pakket = lambda data: base64.b64encode(zlib.decompress(data)).decode()


def test_hoydene_er_de_samme_etter_utpakking():
    rng = np.random.default_rng(1)
    bakke = {"ground": rng.integers(20, 900, (90, 120)).astype(np.int16), "water": np.full((90, 120), 62, np.int16)}
    d, data = nettkart.hoydefil(bakke, 62)
    svar = js(f"{LES} const h = les({json.dumps(d)}, '{pakket(data)}'); return [h.W, h.H, [...h.h]]")
    k = nettkart.HOYDECELLE // 2
    ventet = [[max(0, int(np.maximum(bakke["ground"], 62)[z : z + k, x : x + k].max()) - 62) for x in range(0, 120, k)] for z in range(0, 88, k)]  # fmt: skip
    assert svar[:2] == [30, 22] and svar[2] == sum(ventet, [])


def test_profilen_over_en_jevn_bakke():
    """Opp 200 m på 400 m, og rett ned igjen til sjøen. 1:4, så 100 blokker er 400 m."""
    x = np.arange(200)
    bakke = {"ground": np.tile(np.where(x < 50, 62 + x, np.where(x < 100, 162 - x, 30)), (40, 1)).astype(np.int16), "water": np.full((40, 200), 62, np.int16)}  # fmt: skip
    d, data = nettkart.hoydefil(bakke, 62)
    p = js(f"{LES} return K.profil(les({json.dumps(d)}, '{pakket(data)}'), {{x: 0, z: 40}}, {{x: 300, z: 40}}, 4)")
    assert p["lengde"] == 1200 and p["punkter"][0][1] < 20 and p["punkter"][-1] == [1200, 0]
    assert 190 <= p["hoyest"] <= 200 and 170 < p["opp"] <= 200 and 180 < p["ned"] <= 200
    assert 24 < p["brattest"] < 32, "200 m på 400 m er 27 grader"


def test_samme_punkt_to_ganger_er_flatt():
    d, data = nettkart.hoydefil({k: np.full((20, 20), v, np.int16) for k, v in (("ground", 72), ("water", 62))}, 62)
    p = js(f"{LES} return K.profil(les({json.dumps(d)}, '{pakket(data)}'), {{x: 9, z: 9}}, {{x: 9, z: 9}}, 4)")
    assert (p["lengde"], p["hoyest"], p["opp"], p["ned"], p["brattest"]) == (0, 40, 0, 0, 0)


KART = [f for f in sorted((DOCS / "kart").glob("*.json")) if "hoyder" in json.loads(f.read_text("utf8"))]


@pytest.mark.parametrize("fil", KART, ids=lambda f: f.stem)
def test_hoydefilen_passer_til_kartet(fil):
    d = json.loads(fil.read_text("utf8"))
    data = (fil.parent / f"hoyder/{fil.stem}.bin").read_bytes()
    q = d["hoyder"]
    assert len(data) < 2e6 and len(zlib.decompress(data)) == 2 * q["bredde"] * q["hoyde"]
    assert (q["bredde"] * q["celle"], q["hoyde"] * q["celle"]) == (d["bredde"], d["hoyde"])


def test_fra_pollen_til_toppen_av_stjernoya():
    """Kjerringa er det høyeste punktet på Stjernøya, og er 959 m i N50."""
    fil = DOCS / "kart/stjernoya.json"
    d = json.loads(fil.read_text("utf8"))
    data = (DOCS / "kart/hoyder/stjernoya.bin").read_bytes()
    pollen = next(q for q in d["steder"] if q[0] == "Pollen")
    svar = js(f"""
        {LES} const h = les({json.dumps(d["hoyder"])}, '{pakket(data)}'), nr = h.h.indexOf(h.h.reduce((a, b) => Math.max(a, b)));
        const topp = {{x: (nr % h.W + .5) * h.celle, z: (Math.floor(nr / h.W) + .5) * h.celle}};
        const p = K.profil(h, {{x: {pollen[3]}, z: {pollen[5]}}}, topp, {d["s"]}); return [p.hoyest, p.punkter.at(-1)[1], p.opp - p.ned];
    """)
    assert abs(svar[0] - 959) <= 10 and svar[0] == svar[1] and abs(svar[2] - 959) < 60
