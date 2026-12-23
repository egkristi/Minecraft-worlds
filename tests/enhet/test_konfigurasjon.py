# SPDX-License-Identifier: Apache-2.0
"""Konfigurasjonen: feil oppdages med fil og linje, arven virker, og hver verdi vet hvor den kom fra."""

import json
from pathlib import Path

import pytest

from minecraft_worlds import kommando
from minecraft_worlds.konfigurasjon import Konfigurasjonsfeil, finn_fil, les_oppsett
from minecraft_worlds.konfigurasjon.skjema import validator
from minecraft_worlds.omrader import OYER, innebygd

ROT = Path(__file__).resolve().parents[2]
RADIUS = "utsnitt: {type: radius, punkt: {lat: 58.3405, lon: 8.5934}, radius_m: 3000}\n"


@pytest.fixture
def prosjekt(tmp_path):
    """En egen prosjektmappe. verden(navn, innhold) lager en definisjon i den."""
    (tmp_path / "configuration.yaml").write_text((ROT / "configuration.yaml").read_text("utf8"), encoding="utf8")

    def verden(navn, innhold, **filer):
        m = tmp_path / "verdener" / navn
        m.mkdir(parents=True)
        (m / "verden.yaml").write_text(innhold, encoding="utf8")
        for f in filer:
            (m / f"{f}.geojson").write_text("{}", encoding="utf8")

    return tmp_path, verden


def les(rot, verden=None, **over):
    return les_oppsett(rot / "configuration.yaml", verden, over)


def feil(rot, verden=None, **over):
    with pytest.raises(Konfigurasjonsfeil) as e:
        les(rot, verden, **over)
    return str(e.value)


# ---------------------------------------------------------------- akseptansekravene i AP-38
def test_kommunenummer_uten_anforselstegn(prosjekt):
    rot, verden = prosjekt
    verden("oslo", "skjema: 1\nnavn: Oslo\nkommuner: [0301]\n" + RADIUS)
    assert feil(rot, "oslo") == (
        "verdener/oslo/verden.yaml, linje 3: kommuner[0] er 301, men skal være tekst. "
        'Kommunenummer er fire sifre i anførselstegn, for eksempel "0301".'
    )


def test_feilskrevet_nokkel(prosjekt):
    rot, verden = prosjekt
    verden("oslo", 'skjema: 1\nnavn: Oslo\nkomuner: ["0301"]\n' + RADIUS)
    assert feil(rot, "oslo") == ("verdener/oslo/verden.yaml, linje 3: ukjent nøkkel «komuner». Mente du «kommuner»?")


@pytest.mark.parametrize(
    ("arver", "ring"),
    [({"a": "a"}, "a → a"), ({"a": "b", "b": "a"}, "a → b → a"), ({"a": "b", "b": "c", "c": "b"}, "b → c → b")],
)
def test_arv_i_ring(prosjekt, arver, ring):
    rot, verden = prosjekt
    for n, m in arver.items():
        verden(n, f"skjema: 1\nnavn: {n}\narver:\n  - {m}\n{RADIUS}")
    assert "linje 4: arven går i ring: " + ring in feil(rot, "a")


def test_adresse_versjon_og_mapper_kan_byttes_uten_kode(prosjekt):
    rot, _ = prosjekt
    p = rot / "configuration.yaml"
    s = p.read_text("utf8").replace("cache: cache", "cache: et/annet/sted").replace('"1.21.1"', '"1.21.4"')
    p.write_text(s.replace("dataversjon: 3955", "dataversjon: 4189"), encoding="utf8")
    o = les(rot, None, kilder={"nhm_dtm": {"tjener": "https://speil.invalid/wcs"}})
    assert o.mappe("cache") == rot / "et/annet/sted"
    assert (o.versjon.navn, o.versjon.data) == ("1.21.4", 4189)
    assert o.kilder["nhm_dtm"].tjener == "https://speil.invalid/wcs"


# ---------------------------------------------------------------- lesingen
def test_doble_nokler(prosjekt):
    rot, verden = prosjekt
    verden("a", "skjema: 1\nnavn: A\nnavn: B\n" + RADIUS)
    assert feil(rot, "a") == "verdener/a/verden.yaml, linje 3: nøkkelen «navn» står to ganger."


def test_no_er_tekst_og_ikke_usann(prosjekt):
    rot, verden = prosjekt
    verden("a", "skjema: 1\nnavn: no\n" + RADIUS)
    assert les(rot, "a")["navn"] == "no"


@pytest.mark.parametrize(
    ("innhold", "ventet"),
    [
        ("skjema: 1\nnavn: [\n", "ikke gyldig YAML"),
        ("", "skal inneholde nøkler og verdier"),
        ("navn: A\n" + RADIUS, "«skjema» mangler. Versjonen av formatet"),
        ("skjema: 2\nnavn: A\n" + RADIUS, "linje 1: skjema er 2, men skal være 1."),
        ("skjema: 1\nnavn: A\n", "«utsnitt» mangler."),
        ("skjema: 1\nnavn: A\nutsnitt: {type: sirkel}\n", 'utsnitt.type er "sirkel", men skal være "oy" eller'),
        ("skjema: 1\nnavn: A\nutsnitt: {type: radius, radius_m: 9}\n", "«utsnitt.punkt» mangler."),
        ("skjema: 1\nnavn: A\n" + RADIUS.replace("58.3405", "158"), "utsnitt.punkt.lat er 158, men skal være høyst 90"),
        ("skjema: 1\nnavn: A\n" + RADIUS.replace("radius_m", "radius_km"), "ukjent nøkkel «utsnitt.radius_km»"),
        ("skjema: 1\nnavn: A\narver: [finnes_ikke]\n" + RADIUS, "linje 3: verdenen «finnes_ikke» finnes ikke"),
        ("skjema: 1\nnavn: A\nrettelser: [mangler.geojson]\n" + RADIUS, "linje 3: filen mangler.geojson finnes ikke"),
        ("skjema: 1\nnavn: A\nrettelser: [../a.geojson]\n" + RADIUS, "har ikke riktig form"),
        ("skjema: 1\nnavn: !!python/object:os.system A\n" + RADIUS, "støttes ikke"),
    ],
)
def test_ugyldige_verdener(prosjekt, innhold, ventet):
    rot, verden = prosjekt
    verden("a", innhold)
    tekst = feil(rot, "a")
    assert "verdener/a/verden.yaml" in tekst and ventet in tekst


def test_alle_feilene_vises_samlet(prosjekt):
    rot, verden = prosjekt
    verden("a", "skjema: 1\nnavn: 5\nkommuner: [301]\n" + RADIUS)
    assert len(feil(rot, "a").splitlines()) == 2


# ---------------------------------------------------------------- rekkefølgen
def test_det_siste_laget_vinner(prosjekt):
    rot, verden = prosjekt
    verden("mor", "skjema: 1\nnavn: Mor\nbygging: {fro: 1, meter_per_blokk: 2}\n" + RADIUS)
    verden("barn", "skjema: 1\nnavn: Barn\narver: [mor]\nbygging: {fro: 2}\n" + RADIUS)
    o = les(rot, "barn", bygging={"prosesser": 3})
    assert (o["bygging.fro"], o["bygging.meter_per_blokk"], o["bygging.prosesser"]) == (2, 2, 3)
    assert o.opphav[("bygging", "fro")] == "verdener/barn/verden.yaml, linje 4"
    assert o.opphav[("bygging", "meter_per_blokk")] == "verdener/mor/verden.yaml, linje 3"
    assert o.opphav[("bygging", "prosesser")] == "kommandolinjen"
    assert o.opphav[("nett", "forsok")].startswith("configuration.yaml, linje ")
    assert o.opphav[("kilder", "n50", "datasett")].startswith("landprofiler/norge/kilder.yaml, linje ")


def test_standard_gjelder_naar_ingenting_er_satt(prosjekt):
    rot, _ = prosjekt
    p = rot / "configuration.yaml"
    p.write_text(p.read_text("utf8").replace("  forsok: 4\n", ""), encoding="utf8")
    o = les(rot)
    assert o["nett.forsok"] == 4 and o.opphav[("nett", "forsok")] == "standard"


def test_filer_samles_men_det_som_gjelder_stedet_arves_ikke(prosjekt):
    rot, verden = prosjekt
    for n, by in (("a", '["0301"]'), ("b", '["4202"]')):
        verden(
            n,
            f"skjema: 1\nnavn: {n}\nkommuner: {by}\nrettelser: [r.geojson]\nminecraft: {{havniva_y: 50}}\n{RADIUS}",
            r=1,
        )
    verden("c", "skjema: 1\nnavn: c\narver: [a, b]\nrettelser: [egen.geojson]\n" + RADIUS, egen=1)
    o = les(rot, "c")
    assert [Path(p).relative_to(rot / "verdener").as_posix() for p in o["rettelser"]] == [
        "c/egen.geojson",
        "a/r.geojson",
        "b/r.geojson",
    ]
    assert o["minecraft.havniva_y"] == 50 and "kommuner" not in o.data and o["navn"] == "c"


def test_en_verden_som_arves_to_ganger_er_med_en_gang(prosjekt):
    rot, verden = prosjekt
    verden("d", "skjema: 1\nnavn: d\nrettelser: [r.geojson]\n" + RADIUS, r=1)
    verden("b", "skjema: 1\nnavn: b\narver: [d]\n" + RADIUS)
    verden("c", "skjema: 1\nnavn: c\narver: [d]\n" + RADIUS)
    verden("a", "skjema: 1\nnavn: a\narver: [b, c]\n" + RADIUS)
    assert len(les(rot, "a")["rettelser"]) == 1


def test_kommandolinjen_kontrolleres_ogsaa(prosjekt):
    rot, _ = prosjekt
    tekst = feil(rot, None, bygging={"meter_per_blokk": 0.5})
    assert tekst.startswith("kommandolinjen: bygging.meter_per_blokk er 0.5, men skal være minst 1.")


# ---------------------------------------------------------------- filene i repoet
@pytest.mark.parametrize("navn", ["configuration", "verden", "kilder"])
def test_skjemaene_er_gyldige_og_strenge(navn):
    v = validator(navn)
    v.check_schema(v.schema)

    def gaa(s, sti):
        if isinstance(s, dict):
            if "properties" in s and s.get("type") == "object" and "allOf" not in s:
                assert s.get("additionalProperties") is not None, f"{sti} godtar ukjente nøkler"
            for k, x in s.items():
                gaa(x, f"{sti}/{k}")

    gaa(v.schema, navn)
    assert "skjema" in v.schema["required"]


def test_de_innebygde_verdenene_er_gyldige(prosjekt):
    rot, _ = prosjekt
    for n in innebygd():
        o = les_oppsett(rot / "configuration.yaml", n, None, innebygd())
        assert o.opphav[("navn",)] == "omrader.py"
    for n, omr in OYER.items():
        o = les_oppsett(rot / "configuration.yaml", n, None, innebygd())
        assert (o["navn"], o["minecraft.havniva_y"], tuple(o["kommuner"])) == (omr.navn, omr.hav, omr.kommuner)


def test_finner_filen_i_en_mappe_over(prosjekt):
    rot, _ = prosjekt
    (rot / "a/b").mkdir(parents=True)
    assert finn_fil(rot / "a/b") == rot / "configuration.yaml"
    with pytest.raises(Konfigurasjonsfeil, match="--konfigurasjon"):
        finn_fil(Path(rot.anchor))


def test_ukjent_landprofil(prosjekt):
    rot, _ = prosjekt
    p = rot / "configuration.yaml"
    p.write_text(p.read_text("utf8").replace("landprofil: norge", "landprofil: atlantis"), encoding="utf8")
    assert "landprofilen «atlantis» finnes ikke. Du kan bruke norge." in feil(rot)


def test_ingen_adresser_i_koden():
    """Adressene som blir spurt, står i landprofilen. Tekst til KILDER.txt kan nevne en adresse."""
    import ast

    for p in (ROT / "src").rglob("*.py"):
        for n in ast.walk(ast.parse(p.read_text("utf8"))):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                assert not n.value.startswith(("http://", "https://")), f"{p.name}, linje {n.lineno}: {n.value}"


# ---------------------------------------------------------------- kommandoen
def test_vis_skriver_verdi_og_opphav(prosjekt, capsys):
    rot, _ = prosjekt
    assert kommando.main(["vis", "stjernoya", "--skala", "2", "--konfigurasjon", str(rot / "configuration.yaml")]) == 0
    linjer = {r.split()[0]: r for r in capsys.readouterr().out.splitlines()}
    assert linjer["bygging.meter_per_blokk"].split()[1:] == ["2", "kommandolinjen"]
    assert "configuration.yaml, linje" in linjer["minecraft.versjon"]
    assert "landprofiler/norge/kilder.yaml" in linjer["kilder.n50.datasett"]


def test_feil_vises_uten_sporing(prosjekt, capsys):
    rot, verden = prosjekt
    verden("a", "skjema: 1\nnavn: A\n" + RADIUS)
    konf = ["--konfigurasjon", str(rot / "configuration.yaml")]
    assert kommando.main(["vis", "finnes_ikke", *konf]) == 2
    assert "Du kan bruke a, rognsund, seiland, soroya, stjernoya" in capsys.readouterr().err
    assert kommando.main(["bygg", "a", *konf]) == 2
    assert "Det kommer i AP-39" in capsys.readouterr().err


def test_eksemplene_i_dokumentasjonen_er_gyldige(prosjekt):
    """Hver YAML-blokk med en verden i docs/konfigurasjon.md leses som den står."""
    import re

    rot, verden = prosjekt
    tekst = (ROT / "docs/konfigurasjon.md").read_text("utf8")
    blokker = re.findall(r"```yaml\n# verdener/(\w+)/verden\.yaml\n(.*?)```", tekst, re.S)
    assert len(blokker) >= 2
    for navn, innhold in blokker:
        verden(navn, innhold, **{f: 1 for f in re.findall(r"(\w+)\.geojson", innhold)})
    for navn, _ in blokker:
        assert json.dumps(les(rot, navn).data)
