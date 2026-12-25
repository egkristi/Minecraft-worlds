# Datakilder for Norge

Hva de norske kildene tilbyr, på hvilke vilkår, og hvordan de oppfører seg. Grunnlaget for [planen om å skille kode og definisjoner](../ROADMAP.md#v22-kode-og-definisjoner-hver-for-seg).

Kontrollert 23. og 24. desember 2026. Hver opplysning er av én av disse typene:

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
| Turruter | [Turrutebasen](https://kartkatalog.geonorge.no/metadata/d1422d17-6d95-4ef1-96ab-8af31744dd63) | Kommune | Ukentlig | CC BY 4.0 | [Kan velges](datasett.md#merkede-turer) |
| Oppdrettsanlegg | [Akvakulturregisteret og anleggssertifikatene](https://kartkatalog.geonorge.no/metadata/4ca8af5e-ffc7-4636-847d-4eca92c4a3b0), Fiskeridirektoratet | Utsnitt, GeoJSON | Daglig | NLOD | Ja |
| Satellittbilde | [Sentinel-2 cloudless 2016](https://eox.at/2025/03/sentinel-2-cloudless-2024) fra EOX | Fliser | Fast årgang | CC BY 4.0 | Ja |
| Satellittbilde | [Sentinel-2 skyfritt opptak Norge 2025](https://kartkatalog.geonorge.no/metadata/a4b61196-c2a3-4b19-834a-07aef20377f2) fra Kartverket. [Lisensen skifter fra år til år](datasett.md#satellittbildene) | GeoTIFF i ruter | Årlig | CC BY 4.0 | Nei |

[NLOD](https://data.norge.no/nlod/no/1.0) og CC BY krever begge at kilden navngis. [Kartverket](https://www.kartverket.no/api-og-data/vilkar-for-bruk) ber om å bli navngitt overalt der dataene brukes.

### Åpne, og nyttige for Rognsund

Hele listen over nyttige datasett, for hele landet, står i [datasett.md](datasett.md). Disse er undersøkt nærmere, men ikke tatt i bruk. Tallene er **målt** 24. desember 2026 for Alta, Hammerfest, Loppa og Hasvik kommuner, med samme nedlasting som N50. De kan derfor legges inn med en oppføring og en tabell, når motoren har noe å bruke dem til.

| Kilde | Innhold i de fire kommunene | Kan gi | Lisens | Pakke |
|---|---|---|---|---|
| [Fiskeplasser](https://kartkatalog.geonorge.no/metadata/09a40026-00e2-4fd8-b390-afd8d6f88c63) og [gyteområder](https://kartkatalog.geonorge.no/metadata/c3d6bba0-e4b0-44e6-93a4-5b379946acb7), Fiskeridirektoratet | 165 fiskeplasser, 71 gyteområder | Sjarker og fisk der det faktisk fiskes | NLOD | [AP-47](../ROADMAP.md#ap-47-fiskebåter-og-fisk-på-de-registrerte-plassene) |
| [Låssettingsplasser](https://kartkatalog.geonorge.no/metadata/fb59846b-edb3-4631-ba85-90dd0193e3be), Fiskeridirektoratet | 32 plasser | Steder der levende fisk holdes i not | NLOD | [AP-47](../ROADMAP.md#ap-47-fiskebåter-og-fisk-på-de-registrerte-plassene) |
| [Nettanlegg utbygd](https://kartkatalog.geonorge.no/metadata/9f71a24b-9997-409f-8e42-ce6f0c62e073), NVE | 11 224 master, 1363 luftlinjer, 87 sjøkabler | Kraftledninger i landskapet, og færre falske trær | NLOD | [AP-48](../ROADMAP.md#ap-48-kraftledninger-fyrlys-og-sjømerker) |
| [Navigasjonsinstallasjoner](https://kartkatalog.geonorge.no/metadata/94b8c392-e2c8-426a-8dbe-ae828049a1df), Kystverket | Ikke målt. Lastes ned et annet sted | Fyrlys, staker og bøyer | NLOD | [AP-48](../ROADMAP.md#ap-48-kraftledninger-fyrlys-og-sjømerker) |
| [Hovedled og biled](https://kartkatalog.geonorge.no/metadata/8ff1538a-a93c-4391-8d6f-3555fc37819c), Kystverket | 51 | Riktige veier for frakteskip | NLOD | [AP-11](../ROADMAP.md#ap-11-flere-fartøy) |
| [Korallrev](https://kartkatalog.geonorge.no/metadata/31edb985-138e-46a7-a910-a0c1cd9baf4c), Havforskningsinstituttet | 49 | Levende sjøbunn der den er kjent | NLOD | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Vrak og hefter](https://kartkatalog.geonorge.no/metadata/a5821b74-096d-4923-aa3c-387cfa0e6218), Kartverket | 18 vrak, 112 hefter | Vrak å dykke til | CC BY 4.0 | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Dybdemodell, 50 m](https://kartkatalog.geonorge.no/metadata/bbd687d0-d34f-4d95-9e60-27e330e0f76e), Kartverket | Ikke målt | Bedre sjøbunn enn EMODnet | Ingen vilkår oppgitt | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [SEFRAK-bygninger](https://kartkatalog.geonorge.no/metadata/93f06149-037c-48cf-b294-d166f65b6838), Riksantikvaren | 486, ingen i Hasvik | Eldre hus med mål, etasjer, takform og alder | NLOD | [AP-17](../ROADMAP.md#ap-17-kulturminner-i-kartet-og-verdenen), [AP-30](../ROADMAP.md#ap-30-en-bygd-før-1944) |
| [Kulturminner](https://kartkatalog.geonorge.no/metadata/c72906a0-2bc2-41d7-bea2-c92d368e3c49), Riksantikvaren | 2806 lokaliteter, 7226 enkeltminner | Historiske steder | NLOD | [AP-17](../ROADMAP.md#ap-17-kulturminner-i-kartet-og-verdenen) |
| [Reindriftsanlegg](https://kartkatalog.geonorge.no/metadata/8dfa67c5-3099-4353-9ce0-72f9ebd44a2c), [flyttleier](https://kartkatalog.geonorge.no/metadata/f9c1e228-892f-4f1a-9e4e-b6d6149f373c) og [årstidsbeiter](https://kartkatalog.geonorge.no/metadata/d5d1e2d4-7dc0-47ce-8776-ff64b07d788e), Landbruksdirektoratet | Ikke målt. Krever tilgang til `kart8.nibio.no` | Rein og gjerder der de hører til | NLOD | – |
| [Arter, funksjonsområder](https://kartkatalog.geonorge.no/metadata/49c3c642-87d5-480a-bd67-53a8fe6732b8), [marine naturtyper](https://kartkatalog.geonorge.no/metadata/e4f40b02-7a32-4163-87af-d4121de48e6d) og [naturvernområder](https://kartkatalog.geonorge.no/metadata/5857ec0a-8d2c-4cd8-baa2-0dc54ae213b4), Miljødirektoratet | Ikke målt. Krever tilgang til `geoapi.p.aks.miljodirektoratet.no` | Sel, fugl og tareskog der de er registrert, og grensen til nasjonalparken | NLOD | – |

### Ikke åpne, eller med vilkår som ikke passer

| Kilde | Hvorfor ikke |
|---|---|
| Havnedata, Maritim infrastruktur, FKB-Ledning, luftfartshindre, FKB-Bygning, FKB-AR5, N5 Kartdata, Norge i bilder (WMS), «Høyde DTM/DOM Sømløs» (WCS) | Norge digitalt begrenset |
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
| Høydemodellen (WCS) | Ingen `ETag`, `Last-Modified` eller dato. Et lite vindu sammenlignes med ruten på disken, [se under](#målt-kontroll-av-høydene) | 67 kB per rute på 13 MB |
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

Metodene er i bruk i `hent`, se [kartdata.md](kartdata.md). Datasettet kan altså være oppdatert uten at din kommune er det. `HEAD` svarer med omdirigering, så bruk `GET` med `Range`. Feedene per datasett svarer `401` uten nøkkel, og brukes ikke.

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

## Målt: kontroll av høydene

Én rute i 1 m er 2 × 2 km og rundt 13 MB. Skulle alle rutene for Rognsund hentes på nytt for å se om de er endret, ville det blitt rundt 30 GB. To måter å gjøre det billigere på er prøvd 24. desember 2026.

**Grovere ruter kan ikke brukes.** Med 4 meter mellom punktene er de fleste punktene nøyaktig snittet av 4 × 4 punkter i 1 m, i 21 av 44 ruter. I resten er de forskjøvet. Med 8 til 64 meter stemmer de ikke med de finere svarene, så det er ikke kjent hvilke data de kommer fra. En ny laserskanning kunne altså blitt oversett.

**Et lite vindu i samme oppløsning virker.** Samme sted ble hentet på nytt og sammenlignet med ruten på disken:

| Slag | Meter mellom punktene | Prøver | Største forskjell |
|---|---|---|---|
| Terreng | 1 | 8 | 0,000 m |
| Overflate | 1 | 8 | 0,000 m |
| Terreng | 4 | 6 | 0,000 m |
| Overflate | 4 | 6 | 0,000 m |
| Terreng | 25 | 5 | 0,000 m |

Tjenesten deler svarene i blokker på 128 × 128 punkter, så et vindu på den størrelsen er det minste som lønner seg: 67 kB og rundt ett sekund. `hent` legger vinduet der det er mest land i ruten, og henter hele ruten på nytt hvis noe er mer enn 5 mm ulikt. En ny skanning som bare dekker en annen del av ruten, kan bli oversett.

## Målt: hva de alternative kildene gir

**Sjøkart mot EMODnet i Alta kommune.** Sjøkartet har 55 576 dybdepunkter og grunner, med 57 m (median) til nærmeste nabo, og dybdekurver fra 2 til 500 m. På de samme punktene sier EMODnet *land* 4,8 % av gangene. Ellers er forskjellen 2,4 m i median, og over 18,8 m i 5 % av punktene.

**Berggrunn.** I et utsnitt ved Lillebukt på Stjernøya har kartet i 1:50 000 ingen flater. Det i 1:250 000 har klinopyroksengabbro (`hovedbergart` 454). I et utsnitt ved Grimstad har 1:50 000 38 flater. Kildene må altså kunne falle tilbake på hverandre, og de håndtegnede sonene på Stjernøya kan være mer detaljerte enn det åpne kartet.

**Treslag.** SR16 skiller mellom [gran (1), furu (2) og lauv (3)](https://register.geonorge.no/data/documents/produktark_sr16_v2_sr16-produktark-20220218-hfm_.pdf).

## Målt: hvor oppdrettsanleggene ligger

Tjenesten til Fiskeridirektoratet, `FiskeridirWFS_akva`, har fem lag som brukes sammen. I rammen rundt Rognsund var det 24. desember 2026:

| Lag | Antall | Sier |
|---|---|---|
| Lokaliteter | 72, av dem 65 i sjø | Midtpunkt, navn og status |
| Flate etter registeret | 65 | Hvor anlegget **har lov til** å ligge |
| NYTEK-areal | 79 | Omriss av anlegget og fôrflåten, fra anleggssertifikatet |
| NYTEK-fortøyningslinjer | 1826 | Hvor rammen er fortøyd |
| Biomasse | 63 | Om det sto fisk der ved siste månedsrapport |

Fiskeridirektoratet skriver selv at koordinatene fra sertifikatene ikke er kvalitetskontrollert. Derfor er de sammenlignet med registeret og med satellittbilder fra 2024:

- **Sertifikatet viser hvor anlegget er.** På Mårsanjarga og Rakkenes ligger merdene på bildet i omrisset fra sertifikatet, 294 og 184 meter fra midtpunktet i registeret. For lokalitet 32237 gjelder sertifikatet et annet sted, 7 km unna. Omriss mer enn 1 km fra den tillatte flaten brukes derfor ikke.
- **Godkjent betyr ikke i bruk.** Ti lokaliteter har verken nytt sertifikat eller månedsrapport fra de siste to årene. Pollen rapporterte sist i februar 2022, og på bildet er det tomt. De er utelatt.
- **Fortøyningene viser antallet merder.** De er festet i hjørnene av et rutenett, for eksempel 5 × 2 ruter på 100 meter på Kleppenes. Er bare ytterhjørnene oppgitt, brukes at rutene er omtrent kvadratiske. Antallet er plassene i rammen, og ikke alle er alltid i bruk.
- **Fôrflåten** ligger i 12 av anleggene som egen flate. Ellers brukes midten av flåtens fortøyninger, som er innen 12 meter fra flaten der begge finnes og er hele. Til slutt brukes spissen av den tillatte flaten. Den er innen 62 meter i 17 av 19 kjente tilfeller.

Hele landet: 636 av 650 lokaliteter med fisk har et omriss. Anlegg på land er med i registeret, men tegnes ikke. De finnes som bygninger i laserdataene.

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

Etter at grensene leses av landskapet, målt 25. desember 2026:

| Sted | Fjellet begynner | Trær | Vann |
|---|---|---|---|
| Lom, Bøverdalen, 3 × 3 km | 1000 moh. | 74 150. Før: 0 | 21 |
| Oslo, Nordmarka, 2 × 2 km | ikke noe fjell | 25 203 | 13 |
| Grimstad, byen, 2 × 2 km | ikke noe fjell | 8722 | 1, som i N50. Før: 38 |

### Byer, kraftledninger og land under havet

Målt 25. desember 2026 i 2 × 2 km av Oslo sentrum og 2 × 2 km av Nordmarka, i 1 m laserdata og satellittbildet:

| Spørsmål | Målt |
|---|---|
| Kan ruheten skille tak fra trekroner? | Nei. Avviket fra et plan i 3 × 3 m er 0,40 m i Slottsparken og 0,20 m på takene, regnet som median, og spredningen er mye større enn forskjellen |
| Kan fargen i satellittbildet? | Ja. Med grensen 0,03 for hvor grønt det er, er 91 % av det høye i parkene grønt, og 5 % av det høye i N50s bymessige bebyggelse |
| Hvor tett står bygningene i en by? | I de ferdige blokkene dekker de 77 % av området innen 100 m på Karl Johan, 68 % på Frogner og 65 % i Grimstad sentrum. På Vinderen, som er et villastrøk, er det 22 % |
| Er mørk granskog grønn nok? | Ikke alltid. 15 % av den i Nordmarka er like grå som et tak. Derfor brukes også skogen i N50 |
| Oslo sentrum, før og etter | 8337 trær mellom og på gårdene, og 90,5 % av landet som skog. Nå 2369 trær, ingen av dem i et hus, og 26,2 % skog. 99,9 % av 2572 registrerte bygninger har et hus innen 10 m |
| Blir master og kraftledninger til trær? | Nei. Overflatemodellen er uten dem. Innen 5 m fra ledningene i N50 er 2 % høyere enn 8 m, mot 31 % i skogen lenger unna, og det er der linja i kartet ligger ved siden av |
| Hvor mye land under havet blir til sjø? | 0,4 hektar i Oslo sentrum, i nedkjøringer og byggegroper |

Objekttyper i N50 Arealdekke som lastes ned, men ikke brukes:

| Objekttype | Alta | Grimstad | Lom |
|---|---|---|---|
| `ElvBekk` (bekker som linjer) | 11 205 | 650 | 4636 |
| `Tregruppe` | 744 | 5 | 215 |
| `FerskvannTørrfall` | 124 | – | 62 |
| `Tettbebyggelse` | 25 | 42 | 6 |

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
