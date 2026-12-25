# SPDX-License-Identifier: Apache-2.0
"""Et lite prosjekt med ett sted på den oppdiktede øya, der kildene er den lokale prøvetjeneren."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import karttjener
from minecraft_worlds import bygging
from minecraft_worlds.kilder import oyeblikksbilde
from minecraft_worlds.kilder.cache import Cache
from minecraft_worlds.valg import nett

ROT = Path(__file__).resolve().parents[1]
DAG = datetime(2026, 12, 24, 12, tzinfo=UTC)
VERDEN = f"""skjema: 1
navn: Sted
kommuner: ["0101", "0102"]
utsnitt: {{type: radius, punkt: {{lat: 70.260976, lon: 22.631469}}, radius_m: 200}}
bygging: {{meter_per_blokk: 1}}
kilder:
  grunnkart:
    beskrivelse: Et oppdiktet datasett
    protokoll: geonorge_nedlasting
    tjener: https://a.invalid/api
    datasett: {karttjener.DATASETT}
    projeksjon: "EPSG:25833"
    oversettelse: grunnkart.yaml
    hovedfeed: https://a.invalid/feed.xml
    kontroller_etter_dager: 30
    lisens: NLOD-2.0
    kreditering: © Oppdiktet kartverk
lag: {{arealdekke: [grunnkart], veier: [], stier: [], kaier: [], batruter: [], bygninger: [], grunnflater: []}}
"""
I_RUTER = (
    VERDEN.replace("navn: Sted", "navn: I ruter")
    .replace(
        "utsnitt: {type: radius, punkt: {lat: 70.260976, lon: 22.631469}, radius_m: 200}",
        "utsnitt: {type: ramme, senter: {lat: 70.25158, lon: 22.73952}, ramme_m: {vest: -2048, ost: 2048, sor: -2048, nord: 2048}, "
        "full_detalj: {punkter: [{lat: 70.25875, lon: 22.73955}]}}\nstart: {navn: Midt i, lat: 70.25875, lon: 22.73955}\nminecraft: {havniva_y: 44}",
    )
    .replace(
        "bygging: {meter_per_blokk: 1}", "bygging: {meter_per_blokk: 4, ruter: {regioner: 1, overlapp_blokker: 64}}"
    )
)
# Den samme rammen med dyr, båter og reisebok, til prøven i de offisielle serverne. Havet er i sør.
I_SPILLET = (
    I_RUTER.replace("navn: I ruter", "navn: Prøve") + "liv: liv.yaml\nbatruter: ruter.yaml\nreisemal: reisemal.yaml\n"
)
LIV = """skjema: 1
omrader: {fjorden: [{lat: 70.23814, lon: 22.73947, radius_m: 1500}]}
hvaler: [{art: knolhval, omrade: fjorden, antall: 1, hopper: true}]
niser: [{omrade: fjorden, grupper: 1}]
bater: [{modell: sjark_bla, omrade: fjorden, antall: 1, klaring_blokker: 16, fart: 0.6, strekning_blokker: 300}]
rein: [{lat: 70.25875, lon: 22.73955, radius_m: 1000, flokker: 1}]
"""
RUTER = """skjema: 1
stopp:
  vest: {navn: Vestre, lat: 70.24308, lon: 22.70504}
  ost: {navn: Østre, lat: 70.24439, lon: 22.77924}
ruter: [{navn: Prøvebåten, modell: hurtigbat, fart: 1.9, antall: 1, stopp: [vest, ost]}]
"""
REISEMAL = "skjema: 1\npunkter: [{navn: Midt i, lat: 70.25875, lon: 22.73955}]\n"
REGLER = "skjema: 1\nfiler:\n  - regler:\n      - {type: Myr, lag: arealdekke, flate: wetland}\n"


def lag(rot: Path) -> None:
    """Skriver konfigurasjonen og definisjonene av stedene."""
    (rot / "configuration.yaml").write_text((ROT / "configuration.yaml").read_text("utf8"), encoding="utf8")
    for navn, verden in (("sted", VERDEN), ("i_ruter", I_RUTER), ("i_spillet", I_SPILLET)):
        m = rot / "verdener" / navn
        m.mkdir(parents=True)
        (m / "verden.yaml").write_text(verden, encoding="utf8")
        (m / "grunnkart.yaml").write_text(REGLER, encoding="utf8")
    for fil, tekst in (("liv", LIV), ("ruter", RUTER), ("reisemal", REISEMAL)):
        (rot / "verdener/i_spillet" / f"{fil}.yaml").write_text(tekst, encoding="utf8")


class Prosjekt:
    def __init__(self, rot: Path, tjener):
        self.rot, self.tjener, self.cache = rot, tjener, rot / "cache"

    def oppsett(self, *argumenter, verden="sted"):
        ap = bygging.argumenter()
        a = ap.parse_args([verden, "--konfigurasjon", str(self.rot / "configuration.yaml"), *argumenter])
        o = bygging.les_stedet(a)
        t, k = self.tjener.adresse, o.data["kilder"]
        for navn, sti in {
            "nhm_dtm": "wcs-hoyde-dtm-geonorge", "nhm_dom": "wcs-hoyde-dom-geonorge", "emodnet": "wcs-dybder",
            "satellitt": "eox/{layer}/{z}/{y}/{x}.jpg", "stedsnavn": "stedsnavn", "grunnkart": "api",
        }.items():  # fmt: skip
            k[navn]["tjener"] = f"{t}/{sti}"
        k["grunnkart"]["hovedfeed"] = f"{t}/feed.xml"
        return a, o

    def nett(self, o):
        """Nettet slik konfigurasjonen sier, men uten nye forsøk når tjeneren er nede."""
        n = nett(o)
        n.forsok = 1
        return n

    def hent(self, *argumenter, dag=0, verden="sted", **valg):
        """(cachen, øyeblikksbildet, feilene) etter en henting dag dager etter den første."""
        a, o = self.oppsett(*argumenter, verden=verden)
        c = Cache(self.cache, self.nett(o), klokke=lambda: DAG + timedelta(days=dag), **valg)
        feil = bygging.byggeren(o).hent(a, o, c)
        b = oyeblikksbilde.ta(c, verden, "utsnitt", [])
        oyeblikksbilde.lagre(self.cache, b)
        return c, b, feil


def hent_og_bygg(a, o, cache: Path, http):
    """De to stegene etter hverandre. http svarer som kildene, og byggingen har ikke noe nett."""
    c = Cache(cache, http)
    assert not bygging.byggeren(o).hent(a, o, c)
    b = oyeblikksbilde.ta(c, o.verden, oyeblikksbilde.utsnitt(o, bygging.stedet(a)), [])
    oyeblikksbilde.lagre(cache, b)
    return bygging.byggeren(o).bygg(a, o, oyeblikksbilde.apne(o, bygging.stedet(a)))
