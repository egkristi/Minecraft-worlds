# SPDX-License-Identifier: Apache-2.0
"""Hva som er med i en verden: typene i utsnitt, oppslaget av kommuner, og kommandoen for et nytt sted."""

import json
import urllib.parse
from pathlib import Path

import pytest
from shapely.geometry import Point, box, mapping

from minecraft_worlds import bygging, kommando
from minecraft_worlds.kilder.cache import Cache, IkkeFunnet, IkkeHentet
from minecraft_worlds.kilder.protokoller import Kommuneinfo
from minecraft_worlds.konfigurasjon import Konfigurasjonsfeil, les_oppsett
from minecraft_worlds.motor.rutenett import til_lokal
from minecraft_worlds.utsnitt import les_utsnitt

ROT = Path(__file__).resolve().parents[2]
FLATER = {"0101": box(8.0, 58.0, 8.5, 58.5), "0102": box(8.5, 58.0, 9.0, 58.5)}


@pytest.fixture
def prosjekt(tmp_path):
    (tmp_path / "configuration.yaml").write_text((ROT / "configuration.yaml").read_text("utf8"), encoding="utf8")
    return tmp_path


def lag(rot, utsnitt, polygon=None):
    m = rot / "verdener/a"
    m.mkdir(parents=True)
    (m / "verden.yaml").write_text(f"skjema: 1\nnavn: A\nutsnitt: {json.dumps(utsnitt)}\n", encoding="utf8")
    if polygon:
        f = {"type": "Feature", "properties": {}, "geometry": mapping(polygon)}
        (m / "p.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": [f]}), encoding="utf8")
    return les_utsnitt(les_oppsett(rot / "configuration.yaml", "a"), FLATER.__getitem__)


def proj(u):
    lon, lat = u.sentrum
    return til_lokal(f"+proj=tmerc +lat_0={lat} +lon_0={lon} +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs")


def test_radius(prosjekt):
    u = lag(prosjekt, {"type": "radius", "punkt": {"lat": 58.34, "lon": 8.59}, "radius_m": 3000})
    assert u.sentrum == (8.59, 58.34) and u.ramme(proj(u)) == pytest.approx((-3000, -3000, 3000, 3000), abs=0.01)


def test_boks_med_marg(prosjekt):
    b = {"vest": 8.5, "sor": 58.3, "ost": 8.7, "nord": 58.4}
    u = lag(prosjekt, {"type": "boks", "boks": b, "margin_m": 500})
    w, s, e, n = u.ramme(proj(u))
    assert u.sentrum == pytest.approx((8.6, 58.35))
    assert e - w == pytest.approx(11717 + 1000, rel=0.01) and n - s == pytest.approx(11140 + 1000, rel=0.01)


def test_boks_paa_hodet(prosjekt):
    with pytest.raises(Konfigurasjonsfeil, match="vest mindre enn ost"):
        lag(prosjekt, {"type": "boks", "boks": {"vest": 8.7, "sor": 58.3, "ost": 8.5, "nord": 58.4}})


def test_polygon_og_kommuner_gir_flaten(prosjekt):
    ring = Point(8.6, 58.35).buffer(0.05)
    u = lag(prosjekt, {"type": "polygon", "polygon": "p.geojson"}, ring)
    assert u.flate.symmetric_difference(ring).area < 1e-9 and u.boks == pytest.approx(ring.bounds)
    (prosjekt / "verdener/a/verden.yaml").unlink()
    (prosjekt / "verdener/a/p.geojson").unlink()
    (prosjekt / "verdener/a").rmdir()
    u = lag(prosjekt, {"type": "kommuner", "kommuner": ["0101", "0102"]})
    assert u.boks == (8.0, 58.0, 9.0, 58.5) and u.flate.area == pytest.approx(0.5)


# ---------------------------------------------------------------- kommunene slås opp
def kommuneinfo(spurt):
    def http(u, *a, **k):
        spurt.append(u)
        q = urllib.parse.urlsplit(u)
        if q.path.endswith("/punkt"):
            v = dict(urllib.parse.parse_qsl(q.query))
            p = Point(float(v["ost"]), float(v["nord"]))
            nr = next((n for n, f in FLATER.items() if f.intersects(p)), None)
            if nr is None:
                raise IkkeFunnet(u)
            return json.dumps({"kommunenummer": nr}).encode()
        return json.dumps({"omrade": mapping(FLATER[q.path.split("/")[-2]])}).encode()

    return http


@pytest.mark.parametrize(
    ("flate", "ventet"),
    [
        (box(8.1, 58.1, 8.2, 58.2), ["0101"]),
        (box(8.4, 58.4, 8.6, 58.6), ["0101", "0102"]),  # over grensen, og ut i havet
        (box(9.5, 59.5, 9.6, 59.6), []),  # bare hav
    ],
)
def test_kommunene_i_en_flate(tmp_path, oppsett, flate, ventet):
    spurt = []
    kilde = oppsett.kilder["grenser"]
    grenser = Kommuneinfo(kilde, Cache(tmp_path, kommuneinfo(spurt)).for_kilde(kilde))
    assert grenser.kommuner_i(flate) == ventet
    n = len(spurt)
    assert grenser.kommuner_i(flate) == ventet
    assert len(spurt) == n < 45, "svaret skal ligge i cachen"


# ---------------------------------------------------------------- et nytt sted
def test_ny_lager_en_gyldig_verden(prosjekt, capsys):
    konf = ["--konfigurasjon", str(prosjekt / "configuration.yaml")]
    assert kommando.main(["ny", "grimstad", "--punkt", "58.3405,8.5934", "--navn", 'Grimstad: "byen"', *konf]) == 0
    o = les_oppsett(prosjekt / "configuration.yaml", "grimstad")
    assert o["navn"] == 'Grimstad: "byen"' and o.verdensmappe == "grimstad_1-4"
    assert o["utsnitt"] == {"type": "radius", "punkt": {"lat": 58.3405, "lon": 8.5934}, "radius_m": 3000}
    foer = (prosjekt / "verdener/grimstad/verden.yaml").read_bytes()
    assert kommando.main(["ny", "grimstad", "--punkt", "1,1", *konf]) == 2
    assert "finnes fra før" in capsys.readouterr().err
    assert (prosjekt / "verdener/grimstad/verden.yaml").read_bytes() == foer


@pytest.mark.parametrize(
    ("arg", "ventet"),
    [
        (["ny", "--punkt", "58.3"], "skal være LAT,LON"),
        (["ny", "--punkt", "158.3,8.5"], "men skal være høyst 90"),
        (["../ny", "--punkt", "58.3,8.5"], "kan ikke brukes som mappe"),
        (["Ny", "--punkt", "58.3,8.5"], "kan ikke brukes som mappe"),
    ],
)
def test_ny_etterlater_ingenting_naar_noe_er_feil(prosjekt, capsys, arg, ventet):
    assert kommando.main(["ny", *arg, "--konfigurasjon", str(prosjekt / "configuration.yaml")]) == 2
    assert ventet in capsys.readouterr().err
    assert not [p for p in (prosjekt / "verdener").glob("*")]


@pytest.mark.parametrize(
    ("verden", "flagg"), [("stjernoya", ["--bare-ruter", "0_0"]), ("rognsund", ["--utsnitt", "70,22,500"])]
)
def test_flagg_som_ikke_passer(verden, flagg):
    with pytest.raises(Konfigurasjonsfeil, match=f"{flagg[0]} kan ikke brukes"):
        bygging.main([verden, *flagg, "--konfigurasjon", str(ROT / "configuration.yaml")])


@pytest.mark.parametrize(("innhold", "kan"), [("", True), ("liv: liv.yaml\n", False)])
def test_panorama_fra_kommandolinjen(prosjekt, innhold, kan):
    """En verden med dyr og båter har bildene i verden.yaml. Et flagg som blir oversett i stillhet, er verre enn en feil."""
    m = prosjekt / "verdener/a"
    m.mkdir(parents=True)
    (m / "verden.yaml").write_text(
        f"skjema: 1\nnavn: A\nutsnitt: {{type: radius, punkt: {{lat: 58, lon: 8}}, radius_m: 9}}\n{innhold}", "utf8"
    )
    (m / "liv.yaml").write_text("skjema: 1\n", "utf8")
    linje = ["a", "--panorama", "0,0,9,1,1,9", "--konfigurasjon", str(prosjekt / "configuration.yaml")]
    with pytest.raises(IkkeHentet if kan else Konfigurasjonsfeil, match="hent a" if kan else "--panorama kan ikke"):
        bygging.main(linje)
