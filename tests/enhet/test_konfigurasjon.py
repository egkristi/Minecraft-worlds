# SPDX-License-Identifier: Apache-2.0
"""Konfigurasjonen: feil oppdages med fil og linje, arven virker, og hver verdi vet hvor den kom fra."""

import json
from pathlib import Path

import pytest

from minecraft_worlds import kommando
from minecraft_worlds.konfigurasjon import Konfigurasjonsfeil, finn_fil, les_oppsett
from minecraft_worlds.konfigurasjon.definisjon import omrade
from minecraft_worlds.konfigurasjon.skjema import validator
from minecraft_worlds.minecraft.blokker import B
from minecraft_worlds.motor.geologi import ROCKS

ROT = Path(__file__).resolve().parents[2]
VERDENER = sorted(p.parent.name for p in (ROT / "verdener").glob("*/verden.yaml"))
TOM = '{"type": "FeatureCollection", "features": []}'
RADIUS = "utsnitt: {type: radius, punkt: {lat: 58.3405, lon: 8.5934}, radius_m: 3000}\n"


@pytest.fixture
def prosjekt(tmp_path):
    """En egen prosjektmappe. verden(navn, innhold) lager en definisjon i den."""
    (tmp_path / "configuration.yaml").write_text((ROT / "configuration.yaml").read_text("utf8"), encoding="utf8")

    def verden(navn, innhold, **filer):
        m = tmp_path / "verdener" / navn
        m.mkdir(parents=True)
        (m / "verden.yaml").write_text(innhold, encoding="utf8")
        for f, innhold in filer.items():
            (m / f"{f}.geojson").write_text(innhold, encoding="utf8")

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
        (
            f"skjema: 1\nnavn: A\nlandskap: {{demp_topper: {{over_moh: 900, faktor: 2}}}}\n{RADIUS}",
            "faktor er 2, men skal være",
        ),
        (f"skjema: 1\nnavn: A\nlandskap: {{demp_topper: {{faktor: 0.5}}}}\n{RADIUS}", "demp_topper.over_moh» mangler"),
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
            r=TOM,
        )
    verden("c", "skjema: 1\nnavn: c\narver: [a, b]\nrettelser: [egen.geojson]\n" + RADIUS, egen=TOM)
    o = les(rot, "c")
    assert [Path(p).relative_to(rot / "verdener").as_posix() for p in o["rettelser"]] == [
        "c/egen.geojson",
        "a/r.geojson",
        "b/r.geojson",
    ]
    assert o["minecraft.havniva_y"] == 50 and "kommuner" not in o.data and o["navn"] == "c"


def test_en_verden_som_arves_to_ganger_er_med_en_gang(prosjekt):
    rot, verden = prosjekt
    verden("d", "skjema: 1\nnavn: d\nrettelser: [r.geojson]\n" + RADIUS, r=TOM)
    verden("b", "skjema: 1\nnavn: b\narver: [d]\n" + RADIUS)
    verden("c", "skjema: 1\nnavn: c\narver: [d]\n" + RADIUS)
    verden("a", "skjema: 1\nnavn: a\narver: [b, c]\n" + RADIUS)
    assert len(les(rot, "a")["rettelser"]) == 1


def test_kommandolinjen_kontrolleres_ogsaa(prosjekt):
    rot, _ = prosjekt
    tekst = feil(rot, None, bygging={"meter_per_blokk": 0.5})
    assert tekst.startswith("kommandolinjen: bygging.meter_per_blokk er 0.5, men skal være minst 1.")


# ---------------------------------------------------------------- filene en verden viser til
def _punkt(lon, lat, **egenskaper):
    return {"type": "Feature", "properties": egenskaper, "geometry": {"type": "Point", "coordinates": [lon, lat]}}


def _samling(*objekter):
    return json.dumps({"type": "FeatureCollection", "features": objekter}, indent=1)


SONE = _punkt(8.59, 58.34, bergart="gabbro", radius_m=500)


@pytest.mark.parametrize(
    ("nokkel", "innhold", "ventet"),
    [
        ("soner", "{", "ikke gyldig YAML"),
        ("soner", _samling(_punkt(8.59, 58.34, bergart="gabro", radius_m=5)), 'bergart er "gabro", men skal være'),
        ("soner", _samling(_punkt(8.59, 58.34, bergart="gabbro")), "radius_m» mangler"),
        ("soner", _samling(_punkt(8.59, 158.34, bergart="gabbro", radius_m=5)), "men skal være høyst 90"),
        ("soner", _samling(SONE | {"geometry": {"type": "Polygon", "coordinates": []}}), "LineString"),
        ("funn", _samling(_punkt(8.59, 58.34, navn="A")), "blokk» mangler"),
        ("rettelser", _samling(_punkt(8.59, 58.34, type="slott")), 'type er "slott", men skal være'),
        ("rettelser", _samling(_punkt(8.59, 58.34, type="hus")), "Polygon"),
        ("rettelser", _samling(_punkt(8.59, 58.34, type="skilt")), "navn» mangler"),
    ],
)
def test_feil_i_filene_vises_med_linje(prosjekt, nokkel, innhold, ventet):
    rot, verden = prosjekt
    liste = f"{nokkel}: [f.geojson]\n"
    verden(
        "a", "skjema: 1\nnavn: A\n" + (liste if nokkel == "rettelser" else "geologi:\n  " + liste) + RADIUS, f=innhold
    )
    tekst = feil(rot, "a")
    assert tekst.startswith("verdener/a/f.geojson, linje ") and ventet in tekst


def test_ombyttede_koordinater_oppdages(prosjekt):
    rot, verden = prosjekt
    verden("a", "skjema: 1\nnavn: A\ngeologi:\n  soner: [f.geojson]\n" + RADIUS, f=_samling(SONE))
    assert omrade(les(rot, "a"), (8.5934, 58.3405)).soner[0].linje == ((8.59, 58.34),)
    snudd = _samling(_punkt(58.34, 8.59, bergart="gabbro", radius_m=500))
    verden("b", "skjema: 1\nnavn: B\ngeologi:\n  soner: [f.geojson]\n" + RADIUS, f=snudd)
    with pytest.raises(Konfigurasjonsfeil, match="GeoJSON skriver lengdegrad først"):
        omrade(les(rot, "b"), (8.5934, 58.3405))


def test_en_blokk_som_ikke_finnes(prosjekt):
    rot, verden = prosjekt
    f = _samling(_punkt(8.59, 58.34, navn="Skatten", blokk="gull"))
    verden("a", "skjema: 1\nnavn: A\ngeologi:\n  funn: [f.geojson]\n" + RADIUS, f=f)
    with pytest.raises(Konfigurasjonsfeil, match="blokken gull er ikke i bruk"):
        omrade(les(rot, "a"), (8.5934, 58.3405))


def test_et_nytt_sted_har_noytrale_verdier(prosjekt):
    """En verden uten geologi får vanlig grått fjell. Ingen bergart blir gjettet."""
    rot, verden = prosjekt
    verden("a", "skjema: 1\nnavn: A\n" + RADIUS)
    o = les(rot, "a")
    assert o["geologi.standard"] == "ukjent" and "havniva_y" not in o["minecraft"], "det regnes ut av høydene"
    assert omrade(o, (8.5934, 58.3405)).hav == 62
    assert o.opphav[("geologi", "standard")] == "standard"


def test_bergartene_i_skjemaet_er_de_motoren_har():
    felles = json.loads((ROT / "src/minecraft_worlds/konfigurasjon/skjema/felles.schema.json").read_text("utf8"))
    assert felles["$defs"]["bergart"]["enum"] == list(ROCKS)
    for navn, blokker in ROCKS.items():
        assert abs(sum(a for _, a in blokker) - 1) < 1e-9 and all(b in B for b, _ in blokker), navn


# ---------------------------------------------------------------- filene i repoet
GEOJSON = ("soner", "funn", "polygon", "rettelser")


@pytest.mark.parametrize(
    "navn",
    [
        "configuration",
        "verden",
        "kilder",
        "soner",
        "funn",
        "polygon",
        "rettelser",
        "liv",
        "ruter",
        "reisemal",
        "tekster",
    ],
)
def test_skjemaene_er_gyldige_og_strenge(navn):
    v = validator(navn)
    v.check_schema(v.schema)

    def gaa(s, sti):
        if isinstance(s, dict):
            if "properties" in s and s.get("type") == "object" and "allOf" not in s and navn not in GEOJSON:
                assert s.get("additionalProperties") is not None, f"{sti} godtar ukjente nøkler"
            for k, x in s.items():
                gaa(x, f"{sti}/{k}")

    gaa(v.schema, navn)
    assert navn in GEOJSON or "skjema" in v.schema["required"]


@pytest.mark.parametrize("navn", VERDENER)
def test_verdenene_i_repoet_er_gyldige(navn):
    o = les_oppsett(ROT / "configuration.yaml", navn)
    u = o["utsnitt"]
    p = u.get("punkt") or u.get("senter")
    punkt = (p["lon"], p["lat"]) if p else ((u["boks"]["vest"] + u["boks"]["ost"]) / 2, u["boks"]["sor"])
    assert omrade(o, punkt).navn == o["navn"]


def test_en_samlet_verden_faar_geologi_og_rettelser_fra_dem_den_arver():
    """Kopier ville sluttet å stemme når den ene ble endret."""
    alle = {n: les_oppsett(ROT / "configuration.yaml", n) for n in VERDENER}
    for navn, o in alle.items():
        for mor in o.data.get("arver", []):
            for gruppe, liste in (("geologi", "soner"), ("geologi", "funn"), (None, "rettelser")):
                hent = lambda q: (q.data[gruppe] if gruppe else q.data).get(liste, [])
                assert set(hent(alle[mor])) <= set(hent(o)), f"{navn} mangler {liste} fra {mor}"


def test_ingen_steder_i_koden():
    """Alt som gjelder ett sted, står i verdener/. Koden, hjelpetekstene og skjemaene nevner ingen av dem."""
    import re

    ord_ = set()
    for navn in VERDENER:
        o = les_oppsett(ROT / "configuration.yaml", navn)
        ord_ |= {navn, o["navn"], o.data.get("mappe", navn), *o.data.get("kommuner", []), o["start.navn"]}
    monster = re.compile(r"\b(" + "|".join(sorted(map(re.escape, ord_))) + r")\b", re.IGNORECASE)
    treff = [
        f"{p.relative_to(ROT)}, linje {i}: {linje.strip()[:90]}"
        for p in sorted((ROT / "src").rglob("*"))
        if p.suffix in (".py", ".yaml", ".json")
        for i, linje in enumerate(p.read_text("utf8").splitlines(), 1)
        if monster.search(linje)
    ]
    assert treff == []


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
    rot, verden = prosjekt
    verden("a", "skjema: 1\nnavn: A\n" + RADIUS)
    assert kommando.main(["vis", "a", "--skala", "2", "--konfigurasjon", str(rot / "configuration.yaml")]) == 0
    linjer = {r.split()[0]: r for r in capsys.readouterr().out.splitlines()}
    assert linjer["bygging.meter_per_blokk"].split()[1:] == ["2", "kommandolinjen"]
    assert "configuration.yaml, linje" in linjer["minecraft.versjon"]
    assert "landprofiler/norge/kilder.yaml" in linjer["kilder.n50.datasett"]


def test_feil_vises_uten_sporing(prosjekt, capsys):
    rot, verden = prosjekt
    verden("a", "skjema: 1\nnavn: A\n" + RADIUS)
    konf = ["--konfigurasjon", str(rot / "configuration.yaml")]
    assert kommando.main(["vis", "finnes_ikke", *konf]) == 2
    assert "Du kan bruke a." in capsys.readouterr().err
    assert kommando.main(["bygg", "a", "--bare-terreng", *konf]) == 2
    assert "--bare-terreng kan ikke brukes for A, som ikke har bygging.ruter i verden.yaml." in capsys.readouterr().err


def test_eksemplene_i_dokumentasjonen_er_gyldige(prosjekt):
    """Hver YAML-blokk med en verden i docs/konfigurasjon.md leses som den står."""
    import re

    rot, verden = prosjekt
    tekst = (ROT / "docs/konfigurasjon.md").read_text("utf8")
    blokker = re.findall(r"```yaml\n# verdener/(\w+)/verden\.yaml\n(.*?)```", tekst, re.S)
    assert len(blokker) >= 2
    for navn, innhold in blokker:
        verden(navn, innhold, **{f: TOM for f in re.findall(r"(\w+)\.geojson", innhold)})
    for navn, _ in blokker:
        assert json.dumps(les(rot, navn).data)
