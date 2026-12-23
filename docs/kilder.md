# Datakilder for Norge

Hva de norske kildene tilbyr, på hvilke vilkår, og hvordan de oppfører seg. Grunnlaget for [planen om å skille kode og definisjoner](../ROADMAP.md#v22-kode-og-definisjoner-hver-for-seg).

Kontrollert 23. desember 2026. Hver opplysning er av én av disse typene:

- **Målt:** spurt tjenesten direkte, og svaret er kontrollert.
- **Oppgitt:** står i metadataene i [Geonorges kartkatalog](https://kartkatalog.geonorge.no) eller hos eieren.
- **Ikke prøvd:** må undersøkes før noe bygges på det.

Planen gjelder **Fastlands-Norge**. Høydetjenesten dekker 57,27–72,10° nord, så Svalbard og Jan Mayen er ikke med.

## Kilder og vilkår

### Åpne og aktuelle

| Lag | Kilde | Enhet og oppløsning | Oppdateres | Lisens | Brukes i dag |
|---|---|---|---|---|---|
| Terreng | Nasjonal høydemodell DTM, WCS `hoyde-dtm-nhm-25833` | 1 m, hele fastlandet | Etter behov | CC BY 4.0 | Ja |
| Overflate | Nasjonal høydemodell DOM, WCS `hoyde-dom-nhm-25833` | 1 m, hele fastlandet | Etter behov | CC BY 4.0 | Ja |
| Arealdekke, stier, kaier, båtruter | [N50 Kartdata](https://kartkatalog.geonorge.no/metadata/ea192681-d039-42ec-b1bc-f3ce04c189ac) | Kommune, 1:50 000 | Ukentlig | CC BY 4.0 | Ja |
| Veier og broer | [NVDB Vegnett Pluss](https://kartkatalog.geonorge.no/metadata/97e6a869-8dd4-4379-bf39-f7d7dbf94863) | Kommune | Månedlig | CC BY 4.0 | Ja |
| Bygningspunkt | [Matrikkelen Bygningspunkt](https://kartkatalog.geonorge.no/metadata/24d7e9d1-87f6-45a0-b38e-3447f8d7f9a1) | Kommune | Kontinuerlig | CC BY 4.0 | Ja |
| Stedsnavn | [Stedsnavn](https://kartkatalog.geonorge.no/metadata/30caed2f-454e-44be-b5cc-26bb5c0110ca), som fil eller API | Kommune, eller søk | Kontinuerlig | CC BY 4.0 | Ja, via API |
| Grenser | Kommuneinfo-API, og [kommuner som fil](https://kartkatalog.geonorge.no/metadata/041f1e6e-bdbc-4091-b48f-8a5990f3cc5b) | Kommune, fylke | Årlig | CC BY 4.0 | Ja, via API |
| Dybder | [Sjøkart – Dybdedata](https://kartkatalog.geonorge.no/metadata/2751aacf-5472-4850-a208-3532a51c529a) | Kommune med kyst | Ukentlig | CC BY 4.0 | Nei |
| Dybder | [EMODnet Bathymetry](https://emodnet.ec.europa.eu/en/bathymetry), WCS | 1/16 bueminutt, ca. 115 m | Hvert andre år | CC BY 4.0 (ikke kontrollert på nytt) | Ja |
| Berggrunn | NGU [lokalt](https://geo.ngu.no/api/features/berggrunnlokalt) (1:50 000) og [regionalt](https://geo.ngu.no/api/features/berggrunnregionalt) (1:250 000) | Utsnitt, GeoJSON | Etter behov | NLOD | Nei |
| Treslag og skoghøyde | [NIBIO SR16](https://kartkatalog.geonorge.no/metadata/5de45872-f534-4e97-840e-3cfd8db04398) | Fylke, 16 m | Ujevnt | NLOD | Nei |
| Skog, myr, jordbruk | [NIBIO AR50](https://kartkatalog.geonorge.no/metadata/4bc2d1e0-f693-4bf2-820d-c11830d849a3) | 1:20 000–1:100 000 | Ujevnt | NLOD | Nei |
| Elver | [NVE ELVIS](https://kartkatalog.geonorge.no/metadata/3f95a194-0968-4457-a500-912958de3d39) | 1:50 000 | Etter behov | NLOD | Nei |
| Løsmasser | [NGU Løsmasser](https://kartkatalog.geonorge.no/metadata/b8cf02c7-b01b-498f-8e90-1fc9bc46056b) | Der det er kartlagt | Kontinuerlig | NLOD | Nei |
| Kulturminner | [Riksantikvaren](https://kartkatalog.geonorge.no/metadata/c72906a0-2bc2-41d7-bea2-c92d368e3c49) | Kommune | Kontinuerlig | NLOD | Nei |
| Turruter | [Turrutebasen](https://kartkatalog.geonorge.no/metadata/d1422d17-6d95-4ef1-96ab-8af31744dd63) | Kommune | Ukentlig | CC BY 4.0 | Nei |
| Satellittbilde | [Sentinel-2 cloudless 2016](https://eox.at/2025/03/sentinel-2-cloudless-2024) fra EOX | Fliser | Fast årgang | CC BY 4.0 | Ja |
| Satellittbilde | [Sentinel-2 skyfritt opptak Norge 2019](https://kartkatalog.geonorge.no/metadata/9183bd1b-6fc3-4fc0-9052-5bfa205ca8eb) fra Kartverket | 42 ruter, GeoTIFF | Fast årgang | CC BY 4.0 | Nei |

[NLOD](https://data.norge.no/nlod/no/1.0) og CC BY krever begge at kilden navngis. [Kartverket](https://www.kartverket.no/api-og-data/vilkar-for-bruk) ber om å bli navngitt overalt der dataene brukes.

### Ikke åpne, eller med vilkår som ikke passer

| Kilde | Hvorfor ikke |
|---|---|
| FKB-Bygning, FKB-AR5, N5 Kartdata, Norge i bilder (WMS), «Høyde DTM/DOM Sømløs» (WCS) | Norge digitalt begrenset |
| Dybdedata, rådata | Gradert innenfor 12 nautiske mil. Data med bedre oppløsning enn 50 × 50 m i territorialfarvannet er generelt gradert |
| Sentinel-2 cloudless 2018–2025 | [CC BY-NC-SA 4.0](https://cloudless.eox.at/license-non-commercial): ikke-kommersiell, og må deles på samme vilkår. 2024 er lagt inn som `satellitt_2024`, og må godtas for hver verden, se [lag.md](lag.md#lisenser) |
| Dybdedata, 5 meters grid | Åpent, men følger MAREANO-kartleggingen til havs, i 665 ruter. Ikke prøvd for fjordene |

## Felles protokoll for nedlasting

Kartverket, NGU og NIBIO bruker samme nedlastingsprotokoll: `capabilities` → `codelists/{area,format,projection}` → `order` → filer. **Målt** hos Kartverket. Hos NGU og NIBIO er `capabilities` og kodelister lest, men ingen bestilling er prøvd.

Forskjeller en klient må tåle:

| | Kartverket | NGU | NIBIO |
|---|---|---|---|
| Adresse | `nedlasting.geonorge.no/api` | `nedlasting.ngu.no/api/v2` | `kartkatalog.nibio.no/api/v2` |
| Varsel på e-post når bestillingen er klar | Nei | **Ja** | Nei |
| Formater | GML, SOSI, FGDB, PostGIS | Shape, SOSI, FGDB | Raster (SR16) |
| Minste område | Kommune | Ikke prøvd | Fylke (SR16) |

Adressene til kodelister og bestilling står i svaret fra `capabilities`. Koden leser dem derfra. Tjenester som varsler på e-post, støttes ikke ennå. For NGU er OGC API Features enklere: det gir GeoJSON for et utsnitt uten bestilling.

Områdekodene er **ikke** like i alle datasettene:

| Datasett | Kommuner | Merk |
|---|---|---|
| N50, N250, Vegnett Pluss | 357 | |
| Bygningspunkt | 358 | Også Svalbard (2100) |
| Stedsnavn | 359 | Også Svalbard og Jan Mayen |
| Sjøkart – Dybdedata | 231 | Bare kommuner med kyst, og fem havområder |
| Turrutebasen | 353 | Mangler blant andre Hasvik |

At en kommune mangler, kan altså bety «ingen data», ikke feil.

## Slik oppdages endringer uten å laste ned

| Kilde | Metode | Trafikk når ingenting er endret |
|---|---|---|
| Alle datasett hos Geonorge | [Hovedfeeden](https://nedlasting.geonorge.no/geonorge/Tjenestefeed.xml) har dato per datasett, `ETag` og `Last-Modified`. **Målt:** `If-None-Match` gir `304` | 0 byte. Hele feeden er 5 MB |
| Én kommune i ett datasett | Bestill, og hent én byte med `Range: bytes=0-0`. **Målt:** svaret har `ETag`, `Last-Modified` og full størrelse | 1 byte per fil |
| EOX-fliser | `If-Modified-Since`. **Målt:** gir `304`. Årgangen er fast, så det er ikke nødvendig | 0 byte |
| EMODnet | Ingen `ETag`. `Cache-Control: max-age=864000` (10 dager) | Følg utgavene |
| Høydemodellen (WCS) | Ingen `ETag`, `Last-Modified` eller dato. **Målt:** samme spørring gir de samme bytene to ganger | **Ingen billig metode funnet** |
| Stedsnavn- og kommuneinfo-API | Ingen `ETag` eller `Last-Modified` | Bruk fila i stedet |
| NGU, NIBIO, NVE | Ikke prøvd | – |

Kontroll av én kommune, med dato fra 23. desember:

| Fil | Størrelse | Sist endret |
|---|---|---|
| N50, Alta | 55,1 MB | 18.12.2026 |
| Vegnett Pluss, Alta | 5,6 MB | 13.11.2026 |
| Bygningspunkt, Grimstad | 2,7 MB | 16.12.2026 |
| Sjøkart, Alta | 21,6 MB | 05.10.2026 |
| Sjøkart, Grimstad | 33,5 MB | 22.09.2025 |

Datasettet kan altså være oppdatert uten at din kommune er det. `HEAD` svarer med omdirigering, så bruk `GET` med `Range`. Feedene per datasett svarer `401` uten nøkkel, og brukes ikke.

## Grenser og særheter

- **Høydetjenesten** svarte på 2016 × 2016 punkter på fire sekunder. 3000 og 4096 ga `504` etter 30 sekunder, og 5000 ga «Request image size exceeds allowed limit». Dagens ruter på 2016 er altså nær det som virker.
- **Høydetjenesten** kan svare med en rute der alt har samme høyde. `is_dem()` i koden oppdager det.
- **Adressene** `ws.geonorge.no/stedsnavn` og `/kommuneinfo` ble erstattet av `api.kartverket.no` i desember 2023. De gamle virker «inntil videre». Koden bruker de nye.
- **Dekning.** `DescribeCoverage` oppgir 57,27–72,10° nord og −2,01–33,34° øst for høydemodellen, og 11–90° nord og −70,5–43° øst for EMODnet. **Målt.** Kildene brukes ikke utenfor.
- **Kommuneinfo** svarer `404` for punkter i havet utenfor kommunegrensene og i andre land. **Målt** i Nordsjøen og Kiruna. Slik slår koden opp kommunene i et utsnitt.
- **Stedsnavn-API-et** teller feil når det bes om få treff per side: Alta ga 1 treff med `treffPerSide=1` og 8413 med 10. Dokumentasjonen sier at bare de første 5000 returneres, men side 11 av 500 kom for Bergen (7205 navn).
- **Overpass** (OpenStreetMap) ber brukere holde seg under [rundt 10 000 spørringer og 1 GB per dag](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html).
- **Høydegrunnlag:** Dybder i sjøkartet regnes fra sjøkartnull, i EMODnet fra laveste astronomiske tidevann, kystlinjen fra middel høyvann og terrenget fra NN2000. Forskjellen finnes som datasett ([NN2000 over sjøkartnull](https://kartkatalog.geonorge.no/metadata/8d122ce3-ff49-4617-93bd-2a4202defd9f)). I 1:4 er den liten, i 1:1 synes den.

### Kommunenumre endres

Alta var `2012` til 2019, `5403` fra 2020 og `5601` fra 2024 ([SSBs kommuneliste](https://dataportal.ssb.no/classifications/131/codes)). Datasettene bruker dagens nummer. Et område må derfor defineres med geometri, og kommunene slås opp.

## Målt: hva de alternative kildene gir

**Sjøkart mot EMODnet i Alta kommune.** Sjøkartet har 55 576 dybdepunkter og grunner, med 57 m (median) til nærmeste nabo, og dybdekurver fra 2 til 500 m. På de samme punktene sier EMODnet *land* 4,8 % av gangene. Ellers er forskjellen 2,4 m i median, og over 18,8 m i 5 % av punktene.

**Berggrunn.** I et utsnitt ved Lillebukt på Stjernøya har kartet i 1:50 000 ingen flater. Det i 1:250 000 har klinopyroksengabbro (`hovedbergart` 454). I et utsnitt ved Grimstad har 1:50 000 38 flater. Kildene må altså kunne falle tilbake på hverandre, og de håndtegnede sonene på Stjernøya kan være mer detaljerte enn det åpne kartet.

**Treslag.** SR16 skiller mellom [gran (1), furu (2) og lauv (3)](https://register.geonorge.no/data/documents/produktark_sr16_v2_sr16-produktark-20220218-hfm_.pdf).

## Målt: dagens regler andre steder i landet

Koden er laget for Vest-Finnmark. Den fjerner tretopper over 16 m som målefeil, og setter ingen trær over 420 moh. Trærne er telt i laserdata for ruter på 2 × 2 km:

| Sted | Høyde | Tretopper over 16 m | Tretopper over 420 moh. |
|---|---|---|---|
| Stjernøya, Pollen | 0–173 m | 0,0 % | 0,0 % |
| Grimstad, byen | 0–64 m | 3,8 % | 0,0 % |
| Grimstad, innlandet | 190–318 m | 7,0 % | 0,0 % |
| Elverum | 212–252 m | 14,9 % | 0,0 % |
| Trysil | 352–506 m | 9,7 % | 28,4 % |
| Oslo, Nordmarka | 286–418 m | 39,7 % | 0,0 % |
| Lom, Bøverdalen | 472–1279 m | 3,6 % | **100 %** |

Dagens motor ble så prøvd på to nye utsnitt på 2 × 2 km, uten endringer i koden, bare med nye oppføringer i `ISLES`:

| Sted | Resultat |
|---|---|
| Grimstad, byen | Bygde. 9077 trær, 2118 hus, 38 vann. N50 har ett av dem. 35 ligger på det N50 kaller åpent område og tettbebyggelse, og ett på 13 000 m² er en idrettsplass |
| Lom, Bøverdalen | Bygde. **0 trær**, selv om koden selv regnet 82,7 % av landet som skog. Utenfor kartet blir det hav |

Objekttyper i N50 Arealdekke som lastes ned, men ikke brukes:

| Objekttype | Alta | Grimstad | Lom |
|---|---|---|---|
| `ElvBekk` (bekker som linjer) | 11 205 | 650 | 4636 |
| `Tregruppe` | 744 | 5 | 215 |
| `FerskvannTørrfall` | 124 | – | 62 |
| `Tettbebyggelse` | 25 | 42 | 6 |
| `SportIdrettPlass` | 26 | 16 | 5 |

Bygningstyper med egne mål i koden dekker 79 % av bygningene i Alta, 84 % i Grimstad og 54 % i Lom, der seterhus og andre landbruksbygg er vanligere.

## Målt: er bygget likt hver gang?

Et utsnitt ved Pollen (512 × 512 blokker) ble bygget to ganger på samme maskin og samme cache, på 21 sekunder. Alle 1024 chunkene hadde likt innhold. Filene på disken var ulike, fordi `.mca` og `level.dat` har tidsstempler. **Sammenligninger må derfor gjøres på innholdet i chunkene, ikke på filene.**

Den oppdiktede øya fra testene (14 336 chunker) ble så bygget på fem maskiner med de samme låste bibliotekene:

| Maskin | Prosessor | numpy bruker prosessorens instruksjoner | Avvik fra første bygg |
|---|---|---|---|
| Lokalt, Ubuntu 24.04 | Intel Xeon | ja | – |
| Lokalt, Ubuntu 24.04 | Intel Xeon | nei | 1 chunk (én blokk, andesitt ble tuff) |
| GitHub, Ubuntu 24.04 | AMD EPYC 9V74 | ja | ingen |
| GitHub, Ubuntu 24.04 | Intel Xeon 6975P-C | nei | den samme chunken |
| GitHub, Ubuntu 26.04 | AMD EPYC 7763 | ja | 2 chunker, og siste desimal i `verden.json` |
| GitHub, Ubuntu 26.04 | AMD EPYC 9V74 | nei | de samme 2 chunkene og den samme desimalen |

I to byggeruter av Rognsund (389 regionfiler, 205 228 chunker) ga de to regnemåtene til numpy ulikt innhold i 28 filer. 24 av dem er dyr og båter som står andre steder. Verre er det å blande dem: brukes felles terskler regnet ut på den ene måten i et bygg på den andre, får 79 filer og 1132 blokker en annen steinsort.

Python 3.12.3 og 3.13.18 gir samme resultat. **numpy regner ulikt på ulike prosessorer, og mattebiblioteket i operativsystemet har også noe å si.** Uten instruksjonene er det bare operativsystemet som avgjør. Slik kontrolleres [fasiten](fasit.md). Windows, macOS og ARM er ikke prøvd.

Høydedata klippet til dette utsnittet tar 23 MB tapsfritt.

## Målt: hvordan konfigurasjon leses

| Skrevet i YAML | PyYAML 6.0.3 | ruamel.yaml 0.19.1 (YAML 1.2) |
|---|---|---|
| `land: no` | `False` | `"no"` |
| `kommune: 0301` | `193` | `301` |
| `tid: 12:30` | `750` | `"12:30"` |
| Samme nøkkel to ganger | Siste vinner, uten varsel | Feilmelding |

Ingen av dem beholder nullen foran i Oslos kommunenummer. Kommunenumre må stå i anførselstegn, og et skjema må kreve det: `301 is not of type 'string'`.

## Slik er det kontrollert

- Katalogen: `kartkatalog.geonorge.no/api/search` og `/api/getdata/{uuid}`.
- Tjenestene er spurt direkte fra kommandolinjen. NGU, NIBIO, EOX, EMODnet og SSB er lest gjennom en nettleser, fordi byggemiljøet ikke har tilgang til dem.
- Tretopper: lokale maksimum i DOM minus DTM over 1,9 m, som i `motor/vegetasjon.py`.
- Når noe her endres, skal datoen øverst også endres.
