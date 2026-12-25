# SPDX-License-Identifier: Apache-2.0
"""Kildene: hvem som brukes til hva, hva som skjer når de mangler data, og hvem som krediteres."""

import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box, mapping

from minecraft_worlds.kilder import bilde, sjo
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.kilder.hoyde import Hoyder
from minecraft_worlds.kilder.kart import Kart
from minecraft_worlds.kilder.oversett import Oversettelse
from minecraft_worlds.kilder.protokoller import PROTOKOLLER
from minecraft_worlds.kilder.valg import Kildevalg
from minecraft_worlds.konfigurasjon import Konfigurasjonsfeil, les_oppsett
from minecraft_worlds.konfigurasjon.skjema import validator
from minecraft_worlds.kreditering import brukte, kilder_txt, lisensnavn
from minecraft_worlds.motor import kontrakt
from minecraft_worlds.motor.kartlag import Kartlag
from minecraft_worlds.motor.rutenett import Grid

ROT = Path(__file__).resolve().parents[2]
PROFIL = ROT / "src/minecraft_worlds/landprofiler/norge"
UTM = "EPSG:25833"
STED = (8.5, 58.3, 8.7, 58.4)
RADIUS = "utsnitt: {type: radius, punkt: {lat: 58.35, lon: 8.6}, radius_m: 900}\n"


@pytest.fixture
def prosjekt(tmp_path):
    """valg(tekst, http, filer) gir kildene for en verden der tekst står i verden.yaml."""
    (tmp_path / "configuration.yaml").write_text((ROT / "configuration.yaml").read_text("utf8"), encoding="utf8")
    m = tmp_path / "verdener/a"
    m.mkdir(parents=True)

    def valg(tekst="", http=ingen, **filer):
        (m / "verden.yaml").write_text("skjema: 1\nnavn: A\n" + RADIUS + tekst, encoding="utf8")
        for navn, innhold in filer.items():
            (m / f"{navn}.yaml").write_text(innhold, encoding="utf8")
        return Kildevalg(les_oppsett(tmp_path / "configuration.yaml", "a"), Cache(tmp_path / "cache", http), STED)

    valg.mappe = m
    return valg


def ingen(u, *a, **k):
    raise RuntimeError(f"{u} er nede")


# ---------------------------------------------------------------- en oppdiktet nedlastingstjeneste
def gml(*objekter) -> bytes:
    """objekter er (type, egenskaper, ringen til en flate)."""
    ut = []
    for t, egenskaper, ring in objekter:
        e = "".join(f"<app:{k}>{v}</app:{k}>" for k, v in egenskaper.items())
        pos = " ".join(f"{x} {y}" for x, y in ring)
        ut.append(
            f"<gml:featureMember><app:{t}>{e}<app:omrade><gml:Surface><gml:patches><gml:PolygonPatch><gml:exterior>"
            f"<gml:LinearRing><gml:posList>{pos}</gml:posList></gml:LinearRing></gml:exterior></gml:PolygonPatch>"
            f"</gml:patches></gml:Surface></app:omrade></app:{t}></gml:featureMember>"
        )
    return (
        '<gml:FeatureCollection xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:app="http://a.invalid">'
        + "".join(ut)
        + "</gml:FeatureCollection>"
    ).encode()


def tjeneste(filer: dict[str, bytes], kommuner=("4202",), epost=False, spurt=None):
    """Svarer som Geonorge. Adressene står bare i svaret fra capabilities, og ligner ikke på hverandre."""

    def http(u, data=None, *a, **k):
        if spurt is not None:
            spurt.append(u)
        if "/capabilities/" in u:
            lenker = [("area", "https://kart.invalid/x/omrader"), ("order", "https://bestill.invalid/y")]
            return json.dumps(
                {
                    "deliveryNotificationByEmail": epost,
                    "_links": [{"rel": f"http://rel.geonorge.no/download/{r}", "href": h} for r, h in lenker],
                }
            ).encode()
        if u == "https://kart.invalid/x/omrader":
            p = [{"code": "25833", "name": "UTM33", "codespace": "x", "formats": [{"name": "GML"}]}]
            return json.dumps([{"code": n, "type": "kommune", "name": n, "projections": p} for n in kommuner]).encode()
        if u == "https://bestill.invalid/y":
            assert json.loads(data)["orderLines"][0]["areas"][0]["code"] in kommuner
            svar = {"status": "ReadyForDownload", "downloadUrl": "https://fil.invalid/z", "name": "z.zip"}
            return json.dumps({"files": [svar], "referenceNumber": "1"}).encode()
        if u == "https://fil.invalid/z":
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                for n, innhold in filer.items():
                    z.writestr(n, innhold)
            return b.getvalue()
        raise RuntimeError(f"{u} er nede")

    return http


NYTT_DATASETT = """
kilder:
  grunnkart:
    beskrivelse: Et oppdiktet datasett
    protokoll: geonorge_nedlasting
    tjener: https://ny.invalid/api
    datasett: 00000000-0000-0000-0000-000000000001
    projeksjon: "EPSG:25833"
    oversettelse: grunnkart.yaml
    lisens: NLOD-2.0
    kreditering: © Oppdiktet kartverk
lag:
  arealdekke: [grunnkart]
  veier: []
  stier: []
  kaier: []
  batruter: []
  bygninger: []
  grunnflater: []
"""
REGLER = """skjema: 1
filer:
  - regler:
      - {type: Tjern, nar: {vann: ["ja"]}, lag: arealdekke, flate: innsjo}
      - {type: Lynghei, lag: arealdekke, flate: wetland}
"""
RING = [(100000, 6500000), (100100, 6500000), (100100, 6500100), (100000, 6500000)]


def test_en_ny_kilde_uten_ny_kode(prosjekt, capfd):
    """Akseptansekravet i AP-40: en kilde på en kjent protokoll er en oppføring og en tabell."""
    spurt = []
    filer = {"kart.gml": gml(("Tjern", {"vann": "ja"}, RING), ("Tjern", {"vann": "nei"}, RING), ("Ukjent", {}, RING))}
    v = prosjekt(NYTT_DATASETT, tjeneste(filer, spurt=spurt), grunnkart=REGLER)
    k = Kart(v, ["4202"], UTM, STED)
    assert {n: len(p) for n, p in k.poly.items()} == {"innsjo": 1, "wetland": 0}
    assert k.poly["innsjo"][0].area == pytest.approx(5000) and not k.feilet
    assert brukte(v) == {"grunnkart": {"lag": ["arealdekke"], "lisens": "NLOD-2.0", "tjener": "https://ny.invalid/api"}}
    assert "https://ny.invalid/api/capabilities/00000000-0000-0000-0000-000000000001" == spurt[0]
    assert spurt[1:] == ["https://kart.invalid/x/omrader", "https://bestill.invalid/y", "https://fil.invalid/z"]
    logg = capfd.readouterr().out
    assert "ikke i bruk: 1 Tjern utenfor reglene, 1 Ukjent" in logg
    Kart(prosjekt(NYTT_DATASETT, ingen, grunnkart=REGLER), ["4202"], UTM, STED)  # alt ligger i cachen


def test_varsel_paa_epost_stottes_ikke(prosjekt, capfd):
    v = prosjekt(NYTT_DATASETT, tjeneste({}, epost=True), grunnkart=REGLER)
    assert Kart(v, ["4202"], UTM, STED).feilet == {"arealdekke"}
    assert "varsler på e-post" in capfd.readouterr().out


def test_en_kommune_uten_data_er_ikke_en_feil(prosjekt, capfd):
    v = prosjekt(NYTT_DATASETT, tjeneste({"kart.gml": gml(("Lynghei", {}, RING))}), grunnkart=REGLER)
    k = Kart(v, ["4202", "4203"], UTM, STED)
    assert len(k.poly["wetland"]) == 1 and not k.feilet
    assert "grunnkart har ingen data for kommune 4203" in capfd.readouterr().out


def test_neste_kilde_fyller_kommunen_som_mangler(prosjekt):
    """Den ene kommunen har kart. Den andre får OpenStreetMap, og bare innenfor sin egen grense."""
    vest, ost = box(8.5, 58.3, 8.6, 58.4), box(8.6, 58.3, 8.7, 58.4)
    geonorge = tjeneste({"kart.gml": gml(("Lynghei", {}, RING))})
    skog = [
        {"lon": x, "lat": y} for x, y in ((8.55, 58.33), (8.65, 58.33), (8.65, 58.34), (8.55, 58.34), (8.55, 58.33))
    ]

    def http(u, data=None, *a, **k):
        if "overpass" in u:
            return json.dumps({"elements": [{"type": "way", "tags": {"natural": "wood"}, "geometry": skog}]}).encode()
        if "kommuneinfo" in u:
            return json.dumps({"omrade": mapping(vest if "/4202/" in u else ost)}).encode()
        return geonorge(u, data)

    v = prosjekt(NYTT_DATASETT.replace("[grunnkart]", "[grunnkart, osm]"), http, grunnkart=REGLER)
    k = Kart(v, ["4202", "4203"], UTM, STED)
    (reserve,) = k.reserve
    hele = Kart(
        prosjekt(
            "lag: {arealdekke: [osm], veier: [], stier: [], kaier: [], batruter: [], bygninger: [], grunnflater: []}\n",
            http,
        ),
        None,
        UTM,
        STED,
    )
    halv, hel = reserve.poly["wood"][0].area, hele.reserve[0].poly["wood"][0].area
    assert halv == pytest.approx(hel / 2, rel=0.01)
    assert set(brukte(v)) == {"grunnkart", "osm"} | {"grenser"} & set(brukte(v))


def test_naar_den_eneste_kilden_er_nede_meldes_laget_som_feilet(prosjekt):
    """Det ble bare meldt når en nedlasting per kommune var nede. En verden kunne mangle veier uten at det sto i loggen."""
    v = prosjekt(
        "lag: {arealdekke: [osm], veier: [osm], stier: [], kaier: [], batruter: [], bygninger: [], grunnflater: []}\n",
        ingen,
    )
    assert Kart(v, ["4202"], UTM, STED).feilet == {"arealdekke", "veier"}


# ---------------------------------------------------------------- valget av kilde
def test_ikke_kommersiell_lisens_maa_godtas(prosjekt):
    with pytest.raises(Konfigurasjonsfeil) as e:
        prosjekt("lag: {bilde: [satellitt_2024]}\n")
    assert "linje 4: satellitt_2024 har lisensen CC-BY-NC-SA-4.0, som ikke er tillatt" in str(e.value)
    v = prosjekt(
        "lag: {bilde: [satellitt_2024]}\nlisenser: {tillatt: [CC-BY-4.0, NLOD-1.0, ODbL-1.0, CC-BY-NC-SA-4.0]}\n"
    )
    assert [k.kilde.navn for k in v.kilder("bilde")] == ["satellitt_2024"]


@pytest.mark.parametrize(
    ("tekst", "ventet"),
    [
        ("lag: {bilde: [satelitt]}\n", "kilden «satelitt» i lag.bilde finnes ikke"),
        ("lag: {bilde: [n50]}\n", "geonorge_nedlasting, som ikke kan gi laget bilde"),
        ("lag: {terreng: []}\n", "Laget terreng må ha minst én kilde"),
        ("lag: {terren: [nhm_dtm]}\n", "ukjent nøkkel «lag.terren». Mente du «terreng»"),
        ("kilder: {n50: {tjner: https://a.invalid}}\n", "ukjent nøkkel «kilder.n50.tjner»"),
        ("kilder: {n50: {oversettelse: mangler.yaml}}\n", "filen mangler.yaml finnes ikke i a"),
        ("kilder: {ny: {protokoll: lokal_fil, filer: [mangler.tif]}}\n", "mangler.tif finnes ikke"),
    ],
)
def test_feil_i_valget_forklares(prosjekt, tekst, ventet):
    with pytest.raises(Konfigurasjonsfeil) as e:
        prosjekt(tekst)
    assert ventet in str(e.value)


def test_en_kilde_utenfor_dekningen_brukes_ikke(prosjekt):
    v = prosjekt()
    assert [k.kilde.navn for k in v.kilder("terreng")] == ["nhm_dtm"]
    paris = v.her((2.2, 48.8, 2.4, 48.9))
    assert [k.kilde.navn for k in paris.kilder("sjobunn")] == ["emodnet"]
    with pytest.raises(RuntimeError, match="Ingen av kildene for terreng dekker stedet: nhm_dtm"):
        paris.kilder("terreng")


# ---------------------------------------------------------------- raster fra flere kilder
def tif(sti, a, x, y, res, crs=UTM):
    a = np.atleast_3d(a).transpose(2, 0, 1) if a.ndim == 3 else a[None]
    with rasterio.open(
        sti, "w", driver="GTiff", count=len(a), height=a.shape[1], width=a.shape[2], dtype=a.dtype, crs=crs,
        transform=from_origin(x, y, res, res), nodata=-9999 if a.dtype == np.float32 else None,
    ) as d:  # fmt: skip
        d.write(a)


def lokale(lag, *navn):
    kilder = "".join(
        f"  {n}: {{beskrivelse: B, protokoll: lokal_fil, filer: [{n}.tif], lisens: Egen, kreditering: Egen fil {n}}}\n"
        for n in navn
    )
    return f"kilder:\n{kilder}lag: {{{lag}: [{', '.join(navn)}]}}\n"


def test_hull_i_hoydene_fylles_av_neste_kilde(prosjekt):
    fin, grov = np.full((40, 40), 100, np.float32), np.full((20, 20), 50, np.float32)
    fin[:, 20:] = -9999
    tif(prosjekt.mappe / "fin.tif", fin, 0, 40, 1.0)
    tif(prosjekt.mappe / "grov.tif", grov, 0, 40, 2.0)
    v = prosjekt(lokale("terreng", "fin", "grov"))
    f = Hoyder(v)
    with rasterio.open(f("dtm", (0, 0, 40, 40), 1.0)) as d:
        a = d.read(1)
    assert a.shape == (40, 40) and (a[:, :19] == 100).all() and (a[2:-2, 22:-2] == 50).all()
    assert set(v.brukt) == {"fin", "grov"}
    with rasterio.open(f("dtm", (4000, 0, 4040, 40), 1.0)) as d:  # utenfor begge filene
        assert (d.read(1) == d.nodata).all() and d.shape == (40, 40)


def test_en_tjeneste_som_er_nede_er_ikke_hav(prosjekt):
    with pytest.raises(RuntimeError, match="er nede"):
        Hoyder(prosjekt())("dtm", (100000, 6500000, 102000, 6502000), 1.0)


def test_dybder_fylles_av_neste_kilde_og_feil_stopper_ikke(prosjekt, capfd):
    g = Grid(100000, 6500400, 100, 100, 4.0, UTM)
    a = np.full((50, 50), -20, np.float32)
    tif(prosjekt.mappe / "fjord.tif", a, 100000, 6500400, 4.0)
    v = prosjekt(lokale("sjobunn", "fjord").replace("[fjord]}", "[emodnet, fjord]}"))
    ut = sjo.dybder(g, v)
    assert np.nanmin(ut) == np.nanmax(ut) == 20 and np.isnan(ut[60:, 60:]).all() and set(v.brukt) == {"fjord"}
    assert np.isnan(sjo.dybder(g, prosjekt())).all()
    assert "Bruker avstand fra land" in capfd.readouterr().out


def test_eget_flyfoto_ligger_oppaa(prosjekt):
    g = Grid(100000, 6500400, 100, 100, 4.0, UTM)
    foto = np.zeros((100, 100, 3), np.uint8)
    foto[..., 1] = 200
    tif(prosjekt.mappe / "foto.tif", foto, 100000, 6500400, 2.0)
    v = prosjekt(lokale("bilde", "foto"))
    ut = bilde.farger(g, v, lambda b: True)
    assert (ut[1, 2:48, 2:48] == 200).all() and np.isnan(ut[:, 60:, 60:]).all()


def test_uten_farger_stopper_byggingen(prosjekt):
    with pytest.raises(RuntimeError, match="Ingen kilde ga bilde"):
        bilde.farger(Grid(100000, 6500400, 100, 100, 4.0, UTM), prosjekt(), lambda b: True)


# ---------------------------------------------------------------- kreditering
def test_bare_brukte_kilder_krediteres(prosjekt):
    v = prosjekt()
    for navn, lag in (("nhm_dtm", "terreng"), ("n50", "arealdekke"), ("n50", "kaier"), ("emodnet", "sjobunn")):
        v.noter(v.objekter[navn], lag)
    assert kilder_txt("Stedet 1:4.", v, "Hvalene er oppdiktet.").splitlines() == [
        "Stedet 1:4.",
        "",
        "Terreng, kyst, vann, myr, skog, jorder, kaier: © Kartverket, CC BY 4.0",
        "Dybder: EMODnet Bathymetry Consortium, CC BY 4.0. Ikke for navigasjon.",
        "Hvalene er oppdiktet.",
        "Verdener publisert av Minecraft-worlds har lisensen CC BY 4.0. "
        "Krediter kildene over og Minecraft-worlds, https://github.com/egkristi/Minecraft-worlds",
    ]


@pytest.mark.parametrize(
    ("navn", "lag", "lisens"), [("osm", "veier", "ODbL 1.0"), ("satellitt_2024", "bilde", "CC BY-NC-SA 4.0")]
)
def test_andre_lisenser_folger_med(prosjekt, navn, lag, lisens):
    v = prosjekt(
        "lag: {bilde: [satellitt_2024]}\nlisenser: {tillatt: [CC-BY-4.0, NLOD-1.0, ODbL-1.0, CC-BY-NC-SA-4.0]}\n"
    )
    v.noter(v.objekter[navn], lag)
    tekst = kilder_txt("A", v)
    assert f"data med lisensen {lisens}. Vilkårene der gjelder også når du deler den" in tekst
    assert "har lisensen CC BY 4.0" not in tekst


def test_lisensnavn():
    assert [lisensnavn(n) for n in ("CC-BY-4.0", "NLOD-2.0", "Egen")] == ["CC BY 4.0", "NLOD 2.0", "Egen"]


# ---------------------------------------------------------------- kontrakten og tabellene
def test_kontrakten_stopper_feil_form_og_verdier():
    a = np.full((4, 4), 100, np.float32)
    a[0, 0] = np.nan
    assert kontrakt.kontroller("terreng", a, (4, 4)) is a
    with pytest.raises(ValueError, match=r"terreng har formen \(4, 4\)"):
        kontrakt.kontroller("terreng", a, (5, 4))
    with pytest.raises(ValueError, match="skal være meter fra -60 til 2600"):
        kontrakt.kontroller("terreng", a * 100, (4, 4))


def test_skjemaene_og_motoren_er_enige():
    lag = validator("kilder").schema["properties"]["lag"]["properties"]
    regel = validator("oversettelse").schema["properties"]["filer"]["items"]["properties"]["regler"]["items"][
        "properties"
    ]
    hus = validator("oversettelse").schema["properties"]["hus"]["items"]["properties"]
    assert set(lag) == set(kontrakt.LAG)
    assert set().union(*(p.LAG for p in PROTOKOLLER.values())) == set(kontrakt.LAG)
    assert set(PROTOKOLLER) == set(
        validator("kilder").schema["properties"]["kilder"]["additionalProperties"]["properties"]["protokoll"]["enum"]
    )
    assert tuple(regel["flate"]["enum"]) == kontrakt.FLATER and tuple(hus["blir"]["enum"]) == kontrakt.HUS
    tekst = (ROT / "docs/lag.md").read_text("utf8")
    assert [n for n in (*kontrakt.LAG, *kontrakt.FLATER, *kontrakt.HUS) if f"`{n}`" not in tekst] == []


def test_turrutene_kan_velges_som_stier():
    o = Oversettelse.les(PROFIL / "turruter.yaml")
    assert o.lag == {"stier"}
    linje = lambda t, **e: (r := o.filer[0].finn(t, e)) and r.linje
    assert linje("Fotrute", ruteFølger="ST") == {"highway": "path"}
    assert linje("Fotrute", ruteFølger="TR") == {"highway": "track"}
    assert not linje("Fotrute", ruteFølger="BV") and not linje("Sykkelrute"), "veiene kommer fra vegnettet"


@pytest.mark.parametrize("fil", ["n50", "vegnett", "bygningspunkt"])
def test_tabellene_gir_lagene_kilden_brukes_til(fil, oppsett):
    o = Oversettelse.les(PROFIL / f"{fil}.yaml")
    assert o.lag == {lag for lag, kilder in oppsett["lag"].items() if fil in kilder}


@pytest.mark.parametrize(
    ("egenskaper", "ventet"),
    [
        ({"typeVeg": "bilveg", "vegkategori": "E"}, {"highway": "primary"}),
        ({"typeVeg": "bilveg"}, {"highway": "service"}),
        ({"typeVeg": "gangveg"}, {"highway": "footway"}),
        ({"typeVeg": "bilveg", "vegkategori": "E", "medium": "U"}, {}),
    ],
)
def test_veier_fra_nvdb(egenskaper, ventet):
    (f,) = Oversettelse.les(PROFIL / "vegnett.yaml").filer
    assert f.finn("Veglenke", egenskaper).linje == ventet
    assert f.er_bro({"medium": "L"}) and not f.er_bro(egenskaper)


@pytest.mark.parametrize(
    ("kode", "ventet"),
    [(111, ("bolig", 9, 11)), (165, ("hytte", 9, 13)), (172, ("gamme", 4, 5)), (183, ("naust", 6, 9)),
     (240, ("storbygg", 12, 18)), (243, ("fjos", 12, 18)), (671, ("kirke", 10, 20)), (0, ("ukjent", 9, 13))],
)  # fmt: skip
def test_bygningstyper_fra_matrikkelen(kode, ventet):
    assert Oversettelse.les(PROFIL / "bygningspunkt.yaml").hus(kode) == ventet


def test_felt_gir_bare_det_som_ligger_i_rutenettet(prosjekt):
    v = prosjekt(NYTT_DATASETT, tjeneste({"kart.gml": gml(("Lynghei", {}, RING))}), grunnkart=REGLER)
    k = Kart(v, ["4202"], UTM, STED)
    inne, ute = Kartlag(), Kartlag()
    k.felt(inne, Grid(100000, 6500100, 25, 25, 4.0, UTM))
    k.felt(ute, Grid(200000, 6500100, 25, 25, 4.0, UTM))
    assert len(inne.poly["wetland"]) == 1 and ute.poly["wetland"] == []
