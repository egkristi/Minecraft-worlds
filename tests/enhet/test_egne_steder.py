# SPDX-License-Identifier: Apache-2.0
"""Egne steder og GPX-spor i nettkartet. Kjører docs/kart/kartlogikk.js i Node."""

import json

import numpy as np
import pytest

from kartjs import DOCS, js
from minecraft_worlds.motor.rutenett import Grid, til_lokal

# Slik Garmin skriver: med navnerom, høyder og tid, og ruta som et eget slag
FIL = """<?xml version="1.0"?>
<gpx creator="Garmin Connect" version="1.1" xmlns="http://www.topografix.com/GPX/1/1" xmlns:ns3="http://www.garmin.com/xmlschemas/TrackPointExtension/v1">
 <metadata><name>Hele fila</name></metadata>
 <wpt lon="22.8356359" lat="70.3414893"><ele>2.0</ele><name><![CDATA[Naust & kai]]></name></wpt>
 <wpt lat="70.35" lon='22.90'/>
 <wpt lat="170.35" lon="22.90"><name>Feil</name></wpt>
 <trk><name>Pollen &amp; tilbake &#x2013; 1</name><type>hiking</type>
  <trkseg><trkpt lat="70.3414" lon="22.8356"><ele>5</ele><extensions><ns3:hr>120</ns3:hr></extensions></trkpt><trkpt lat="70.3450" lon="22.8400"/></trkseg>
  <trkseg><trkpt lat="70.3460" lon="22.8410"/></trkseg>
  <trkseg><trkpt lat="70.3470" lon="22.8420"/><trkpt lat="70.3480" lon="22.8430"/></trkseg>
 </trk>
 <rte><rtept lat="70.1" lon="23.0"><name>Start</name></rtept><rtept lat="70.2" lon="23.1"/></rte>
</gpx>"""


def test_en_gpx_fil_leses():
    g = js(f"return K.lesGpx({json.dumps(FIL)})")
    assert g["steder"] == [{"navn": "Naust & kai", "lat": 70.3414893, "lon": 22.8356359}, {"navn": "Punkt 2", "lat": 70.35, "lon": 22.9}]  # fmt: skip
    assert [q["navn"] for q in g["spor"]] == ["Pollen & tilbake – 1"] * 2 + ["Spor 3"], "et opphold deler sporet"
    assert g["spor"][0]["punkter"] == [[70.3414, 22.8356], [70.345, 22.84]]


@pytest.mark.parametrize(("tekst", "ventet"), [("<kml></kml>", "Dette er ikke en GPX-fil."), ("", "Dette er ikke en GPX-fil."), ("<gpx version='1.1'></gpx>", "Det er ingen steder eller spor i filen.")])  # fmt: skip
def test_feil_fil_sier_hva_som_er_galt(tekst, ventet):
    assert js(f"try {{ K.lesGpx({json.dumps(tekst)}); return '' }} catch (e) {{ return e.message }}") == ventet


def test_det_som_lastes_ned_kan_aapnes_igjen():
    mine = {
        "steder": [{"navn": 'Kåres "naust" <1>&', "lat": 70.341489, "lon": 22.835636}],
        "spor": [{"navn": "Áltá", "punkter": [[70.1, 23.0], [70.2, 23.1]]}],
    }
    assert js(f"return K.lesGpx(K.lagGpx({json.dumps(mine)}))") == mine


def test_et_langt_spor_forenkles_uten_aa_flytte_seg():
    """Et spor med ett punkt i sekundet har mange tusen punkter. De som tas bort, ligger høyst 5 m fra linja."""
    t = np.linspace(0, 6 * np.pi, 5000)
    p = np.stack([70.3 + t / 1000, 22.8 + np.sin(t) / 200], 1).round(7)
    ut = np.array(js(f"return K.forenkle({json.dumps(p.tolist())})"))
    m = lambda q: np.stack([q[:, 1] * 111320 * np.cos(np.radians(70.3)), q[:, 0] * 111320], 1)
    a, b, q = m(ut[:-1]), m(ut[1:]), m(p)
    d = b - a
    k = np.clip(((q[:, None] - a) * d).sum(2) / (d**2).sum(1), 0, 1)
    assert np.hypot(*np.moveaxis(q[:, None] - a - k[..., None] * d, 2, 0)).min(1).max() < 5.2
    assert len(ut) < 200 and ut[0].tolist() == p[0].round(6).tolist()


def test_odelagt_lager_stopper_ikke_kartet():
    ok = {"navn": "A", "lat": 70, "lon": 23}
    lager = [None, "tull", "null", "[]", '{"steder": 5}', json.dumps({"steder": [ok, {"navn": 3}, None], "spor": [{"navn": "B", "punkter": [[1, 2]]}]})]  # fmt: skip
    svar = js(f"return {json.dumps(lager)}.map(K.lesMine)")
    assert svar == [{"steder": [], "spor": []}] * 5 + [{"steder": [ok], "spor": []}]


@pytest.mark.parametrize("fil", sorted((DOCS / "kart").glob("*.json")), ids=lambda f: f.stem)
def test_et_spor_havner_paa_de_samme_blokkene_som_i_byggingen(fil):
    """Nettkartet regner om med proj4js, og byggingen med PROJ."""
    d = json.loads(fil.read_text("utf8"))
    G = Grid(*d["nv"], d["bredde"], d["hoyde"], d["s"], d["proj"])
    rng = np.random.default_rng(1)
    x, z = rng.uniform(0, d["bredde"], 300), rng.uniform(0, d["hoyde"], 300)
    lon, lat = til_lokal(G.proj).transform(G.w + x * G.s, G.n - z * G.s, direction="INVERSE")
    svar = np.array(
        js(f"""
        const proj4 = require({json.dumps(str(DOCS / "kart/lib/proj4.js"))});
        return {json.dumps(np.stack([lon, lat], 1).tolist())}.map(p => proj4("WGS84", {json.dumps(d["proj"])}, p));
    """)
    )
    assert np.abs((svar[:, 0] - G.w) / G.s - x).max() < 0.01 and np.abs((G.n - svar[:, 1]) / G.s - z).max() < 0.01
