# Datasett i Geonorge som kan brukes

Hele [Kartkatalogen](https://kartkatalog.geonorge.no) er gått gjennom, ikke bare det vi visste om fra før. Den hadde 1070 datasett 24. desember 2026. 890 av dem er merket som åpne, og 238 er med i [Det offentlige kartgrunnlaget](https://register.geonorge.no/det-offentlige-kartgrunnlaget). Tabellene har de 71 som kan vises i en Minecraft-verden, i kartet eller i reiseboka.

**Det som er utelatt**, er data som ikke kan ses i et landskap: klima og framskrivinger, støysoner, statistikk, valgkretser, planer og forvaltningsgrenser, petroleum, målestasjoner og prøver fra havbunnen. Det gjelder også data for én kommune, Svalbard og havområdene lenger ute.

## Slik leses tabellene

- **Status:** *I bruk* gjelder alle verdener som har laget. *Kan velges* er lagt inn i [`kilder.yaml`](../src/minecraft_worlds/landprofiler/norge/kilder.yaml), men må slås på. En pakke viser til veikartet. *Ikke planlagt* er mulig, men ingen har bestemt det.
- **Hentes fra:** *Geonorge* betyr samme nedlasting som N50. Da trengs bare en oppføring og en tabell, når motoren har et [lag](lag.md) for det. Datasettene på andre tjenere er ikke prøvd.
- **Lisensen** er lest i metadataene for hvert datasett. Den må kontrolleres på nytt før bruk, for *åpen* i katalogen betyr ikke alltid fri: [de nyeste satellittbildene](#satellittbildene) er ikke-kommersielle.

Hvordan tjenestene oppfører seg, og hva som er målt, står i [kilder.md](kilder.md).

### Terreng, vann og is

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [Dybdedata - terrengmodeller 50 meters grid landsdekkende](https://kartkatalog.geonorge.no/metadata/bbd687d0-d34f-4d95-9e60-27e330e0f76e) | Sjøbunn | Ingen vilkår oppgitt | Geonorge | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Sjøkart - Dybdedata](https://kartkatalog.geonorge.no/metadata/2751aacf-5472-4850-a208-3532a51c529a) | Sjøbunn, dybdekurver og skjær | CC BY 4.0 | Geonorge | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Dybdekart](https://kartkatalog.geonorge.no/metadata/9285f93e-d6d7-498c-a289-35700d795fc1) | Innsjødybder | NLOD | `nedlasting.nve.no` | [AP-15](../ROADMAP.md#ap-15-skog-myr-og-elver) |
| [ELVIS elvenett](https://kartkatalog.geonorge.no/metadata/3f95a194-0968-4457-a500-912958de3d39) | Elver og bekker med navn | NLOD | `nedlasting.nve.no` | [AP-15](../ROADMAP.md#ap-15-skog-myr-og-elver) |
| [Breer i Norge](https://kartkatalog.geonorge.no/metadata/ef3e36ad-6914-432e-a0e0-4ff8e091a423) | Isbreer, målt i flere årganger | NLOD | nve.no | [AP-15](../ROADMAP.md#ap-15-skog-myr-og-elver) |
| [Dam](https://kartkatalog.geonorge.no/metadata/8c906c83-5192-4c2b-86ca-0d85759d37b8) | Demninger | NLOD | `nedlasting.nve.no` | Ikke planlagt |
| [Middel høyvann over NN2000](https://kartkatalog.geonorge.no/metadata/66763109-0fef-4797-9ed0-f27e1a373b84) | Hvor høyt sjøen når | CC BY 4.0 | Geonorge | [AP-20](../ROADMAP.md#ap-20-tåke-snøstorm-og-tidevann) |
| [Middelvann over sjøkartnull](https://kartkatalog.geonorge.no/metadata/31b267a7-a6e8-4d04-83f4-131b2e90a3f8) | Riktig null for dybdene | CC BY 4.0 | Geonorge | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Største årlige snømengde, midlet over perioden 1991–2020](https://kartkatalog.geonorge.no/metadata/no.met.adc:eb148d6c-5345-51c5-87f7-059897ff736c) | Hvor det ligger mye snø | CC BY 4.0 | `thredds.met.no` | [AP-18](../ROADMAP.md#ap-18-vinterutgave-av-rognsund) |

### Berg, jord og strand

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [Berggrunn N50](https://kartkatalog.geonorge.no/metadata/a5c76d05-33bd-4a1d-b28b-81575092e468) | Bergarter | NLOD | `nedlasting.ngu.no` | [AP-13](../ROADMAP.md#ap-13-bergarter-fra-ngu) |
| [Berggrunn N250](https://kartkatalog.geonorge.no/metadata/7c39be66-77b6-4b74-b58d-53b6bee90067) | Bergarter der N50 mangler | NLOD | `nedlasting.ngu.no` | [AP-13](../ROADMAP.md#ap-13-bergarter-fra-ngu) |
| [Løsmasser detaljert](https://kartkatalog.geonorge.no/metadata/b8cf02c7-b01b-498f-8e90-1fc9bc46056b) | Stein, grus, sand og myr i bakken | NLOD | `nedlasting.ngu.no` | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Landformer](https://kartkatalog.geonorge.no/metadata/7d220e23-5835-4f83-ba96-1156c154e566) | Morenerygger, strandvoller og raviner | NLOD | `nedlasting.ngu.no` | Ikke planlagt |
| [Marin grense](https://kartkatalog.geonorge.no/metadata/cf8ccec7-9505-4d84-94a9-eac9c69971d3) | Hvor høyt havet sto etter istiden | NLOD | `nedlasting.ngu.no` | [AP-31](../ROADMAP.md#ap-31-oppdrag-og-fortellinger-i-reiseboka) |
| [Skjellsand - områder](https://kartkatalog.geonorge.no/metadata/e4b36821-bd63-4b0b-93c1-0fc4eebfa41e) | Hvit sandbunn | NLOD | `nedlasting.ngu.no` | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Bunnsedimenter (kornstørrelse), regionalt](https://kartkatalog.geonorge.no/metadata/c6738716-1954-4f88-aa5f-1be7eef36b25) | Sand, leire eller stein på sjøbunnen | NLOD | `geo.ngu.no` | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Geologisk arv](https://kartkatalog.geonorge.no/metadata/52a55a3c-bcd2-44d7-ac21-2f4550161937) | Severdige steder i berget | NLOD | `nedlasting.ngu.no` | [AP-31](../ROADMAP.md#ap-31-oppdrag-og-fortellinger-i-reiseboka) |
| [Mineralressurser: industrimineral, naturstein og metaller](https://kartkatalog.geonorge.no/metadata/5a887d78-07ef-44c6-8941-cb8017c6328c) | Gruver, brudd og forekomster | NLOD | `nedlasting.ngu.no` | [AP-26](../ROADMAP.md#ap-26-håndlagde-bygninger) |

### Skog, mark og dyrket jord

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [Satellittdata - Sentinel-2 - Skyfritt opptak Norge 2025](https://kartkatalog.geonorge.no/metadata/a4b61196-c2a3-4b19-834a-07aef20377f2) | Farger og overflate, 10 m | CC BY 4.0 | Geonorge | [AP-14](../ROADMAP.md#ap-14-nyere-satellittbilder) |
| [SR16 - Skogressurskart 16x16 meter - Raster](https://kartkatalog.geonorge.no/metadata/5de45872-f534-4e97-840e-3cfd8db04398) | Treslag og høyde | NLOD | `kartkatalog.nibio.no` | [AP-15](../ROADMAP.md#ap-15-skog-myr-og-elver) |
| [Arealressurskart - AR50](https://kartkatalog.geonorge.no/metadata/4bc2d1e0-f693-4bf2-820d-c11830d849a3) | Skog, myr og jordbruk | NLOD | `kartkatalog.nibio.no` | [AP-15](../ROADMAP.md#ap-15-skog-myr-og-elver) |
| [Vegetasjon - Vegetasjonstyper](https://kartkatalog.geonorge.no/metadata/7469d461-0633-422b-a223-344f5a6ec555) | Lynghei, rabb, snøleie og bjørkeskog | NLOD | `kart8.nibio.no` | [AP-15](../ROADMAP.md#ap-15-skog-myr-og-elver) |
| [Kulturlandskap - utvalgte](https://kartkatalog.geonorge.no/metadata/7ce68b6a-64a8-4cf3-9ca0-0f773483ba92) | Gårdslandskap med historie | NLOD | `karteksport.miljodirektoratet.no` | [AP-31](../ROADMAP.md#ap-31-oppdrag-og-fortellinger-i-reiseboka) |
| [Beitebruk - Sau sleppt på beite](https://kartkatalog.geonorge.no/metadata/e4899b15-79e6-492d-b27b-308964fd8fcb) | Hvor det går mye sau | NLOD | `kart8.nibio.no` | Ikke planlagt |

### Dyr og fisk

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [Fiskeplasser - redskap](https://kartkatalog.geonorge.no/metadata/09a40026-00e2-4fd8-b390-afd8d6f88c63) | Fiskebåter der det fiskes | NLOD | Geonorge | [AP-47](../ROADMAP.md#ap-47-fiskebåter-og-fisk-på-de-registrerte-plassene) |
| [Gyteområder](https://kartkatalog.geonorge.no/metadata/c3d6bba0-e4b0-44e6-93a4-5b379946acb7) | Torsk og andre stimer | NLOD | Geonorge | [AP-47](../ROADMAP.md#ap-47-fiskebåter-og-fisk-på-de-registrerte-plassene) |
| [Låssettingsplasser](https://kartkatalog.geonorge.no/metadata/fb59846b-edb3-4631-ba85-90dd0193e3be) | Not med levende fisk | NLOD | Geonorge | [AP-47](../ROADMAP.md#ap-47-fiskebåter-og-fisk-på-de-registrerte-plassene) |
| [Arter funksjonsområder](https://kartkatalog.geonorge.no/metadata/49c3c642-87d5-480a-bd67-53a8fe6732b8) | Hekkeplasser, hvileplasser og beiter | NLOD | `geoapi.p.aks.miljodirektoratet.no` | Ikke planlagt |
| [Artsutbredelse Sjøpattedyr](https://kartkatalog.geonorge.no/metadata/cef06e8f-3ecc-4406-90d2-25e42f7c3f60) | Hvor hvalene er til hvilken tid | CC BY 4.0 | `kart.hi.no` | Ikke planlagt |
| [SEAPOP Estimerte hekkebestander for sjøfugl](https://kartkatalog.geonorge.no/metadata/ed4f31ed-7497-479d-bc8d-9dfab7d8c37a) | Fuglefjell | Ingen vilkår oppgitt | – | Ikke planlagt |
| [Anadrome laksefisk - Strekninger](https://kartkatalog.geonorge.no/metadata/8e01b0fb-476b-4b7f-8c16-60fcfb2df508) | Laks og sjøørret i elvene | NLOD | `geoapi.p.aks.miljodirektoratet.no` | [AP-10](../ROADMAP.md#ap-10-oter-og-fiskestimer) |
| [Reindrift - Årstidsbeite - Sommerbeite](https://kartkatalog.geonorge.no/metadata/d5d1e2d4-7dc0-47ce-8776-ff64b07d788e) | Rein der den beiter | NLOD | `kart8.nibio.no` | Ikke planlagt |
| [Reindrift - Flyttlei](https://kartkatalog.geonorge.no/metadata/f9c1e228-892f-4f1a-9e4e-b6d6149f373c) | Vandring mellom beitene | NLOD | `kart8.nibio.no` | Ikke planlagt |
| [Reindrift - Reindriftsanlegg](https://kartkatalog.geonorge.no/metadata/8dfa67c5-3099-4353-9ce0-72f9ebd44a2c) | Gjerder og slakteplasser | NLOD | `kart8.nibio.no` | Ikke planlagt |
| [Tare - høstefelt](https://kartkatalog.geonorge.no/metadata/4d0bd656-640b-4592-be35-e7435aa313dc) | Tareskog som høstes. Ingen felt i de fire kommunene | NLOD | Geonorge | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Marine naturtyper (HB19)](https://kartkatalog.geonorge.no/metadata/e4f40b02-7a32-4163-87af-d4121de48e6d) | Tareskog, ålegress og skjellsand | NLOD | `geoapi.p.aks.miljodirektoratet.no` | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| [Korallrev](https://kartkatalog.geonorge.no/metadata/31edb985-138e-46a7-a910-a0c1cd9baf4c) | Korallrev | NLOD | Geonorge | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |

### Sjøen og skipene

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [Akvakultur - lokaliteter](https://kartkatalog.geonorge.no/metadata/4ca8af5e-ffc7-4636-847d-4eca92c4a3b0) | Oppdrettsanlegg | NLOD | `gis.fiskeridir.no` | I bruk |
| [Hovedled og Biled](https://kartkatalog.geonorge.no/metadata/8ff1538a-a93c-4391-8d6f-3555fc37819c) | Skipsleder | NLOD | Geonorge | [AP-11](../ROADMAP.md#ap-11-flere-fartøy) |
| [Navigasjonsinstallasjon](https://kartkatalog.geonorge.no/metadata/94b8c392-e2c8-426a-8dbe-ae828049a1df) | Fyrlys, staker og bøyer | NLOD | `kartkatalog.geonorge.no` | [AP-48](../ROADMAP.md#ap-48-kraftledninger-fyrlys-og-sjømerker) |
| [Automatisk identifikasjonssystem (AIS) - Shipsposisjoner - nedlasting ](https://kartkatalog.geonorge.no/metadata/7997fd76-83f9-4e94-bfe7-f4677a6cd787) | Skipstrafikk | NLOD | `ais-public.kystverket.no` | [AP-12](../ROADMAP.md#ap-12-historisk-skipstrafikk-fra-ais) |
| [Ankerplasser](https://kartkatalog.geonorge.no/metadata/de04136f-d739-4c31-9ae9-2961d1dfd0f9) | Ankrede båter | CC BY 4.0 | Geonorge | [AP-11](../ROADMAP.md#ap-11-flere-fartøy) |
| [Fiskerihavner](https://kartkatalog.geonorge.no/metadata/fabfe189-06b5-4a3f-84ba-3c48b02ce6de) | Moloer og havner | NLOD | `kystinfo.no` | [AP-26](../ROADMAP.md#ap-26-håndlagde-bygninger) |
| [Vrak og hefter i sjøkart](https://kartkatalog.geonorge.no/metadata/a5821b74-096d-4923-aa3c-387cfa0e6218) | Skipsvrak | CC BY 4.0 | Geonorge | [AP-16](../ROADMAP.md#ap-16-strand-og-undervannslandskap) |

### Veier, stier og anlegg

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [NVDB Vegnett Pluss](https://kartkatalog.geonorge.no/metadata/97e6a869-8dd4-4379-bf39-f7d7dbf94863) | Veier og broer | CC BY 4.0 | Geonorge | I bruk |
| [Turrutebasen](https://kartkatalog.geonorge.no/metadata/d1422d17-6d95-4ef1-96ab-8af31744dd63) | Merkede turer, med navn og gradering | CC BY 4.0 | Geonorge | Kan velges |
| [Barmarksløyper i Finnmark](https://kartkatalog.geonorge.no/metadata/d80faca7-2a0d-47de-b58b-5007a2afdc74) | Løyper for ATV | Ingen vilkår oppgitt | Geonorge | Ikke planlagt |
| [Snøscooterløyper](https://kartkatalog.geonorge.no/metadata/07e6b8af-84a7-43cb-9d91-887885a7342f) | Løyper i vinterutgaven | NLOD | `karteksport.miljodirektoratet.no` | [AP-18](../ROADMAP.md#ap-18-vinterutgave-av-rognsund) |
| [Nettanlegg utbygd](https://kartkatalog.geonorge.no/metadata/9f71a24b-9997-409f-8e42-ce6f0c62e073) | Kraftledninger og master | NLOD | Geonorge | [AP-48](../ROADMAP.md#ap-48-kraftledninger-fyrlys-og-sjømerker) |
| [Vindkraftverk](https://kartkatalog.geonorge.no/metadata/ac249604-cd82-490c-83cc-9cd24fe18088) | Vindturbiner | NLOD | `nedlasting.nve.no` | [AP-48](../ROADMAP.md#ap-48-kraftledninger-fyrlys-og-sjømerker) |
| [Trafikkmengde](https://kartkatalog.geonorge.no/metadata/af2c4a0a-1978-4e62-b08d-ed1f36bd5023) | Biler på veiene | NLOD | Geonorge | Ikke planlagt |
| [Lufthavn-punkt Avinor](https://kartkatalog.geonorge.no/metadata/22485273-dc0c-4484-a8be-357105d65689) | Flyplasser med navn | Ingen vilkår oppgitt | Geonorge | Ikke planlagt |

### Hus og steder

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [Matrikkelen - Bygningspunkt](https://kartkatalog.geonorge.no/metadata/24d7e9d1-87f6-45a0-b38e-3447f8d7f9a1) | Bygningstyper | CC BY 4.0 | Geonorge | I bruk |
| [Kulturminner - SEFRAK-bygninger](https://kartkatalog.geonorge.no/metadata/93f06149-037c-48cf-b294-d166f65b6838) | Eldre hus med mål, takform og alder | NLOD | Geonorge | [AP-30](../ROADMAP.md#ap-30-en-bygd-før-1944) |
| [Kulturminner - Freda bygninger](https://kartkatalog.geonorge.no/metadata/a4bfd879-120f-490e-9907-68ba870664b1) | Kjente bygg | NLOD | Geonorge | [AP-26](../ROADMAP.md#ap-26-håndlagde-bygninger) |
| [Kulturminner - Lokaliteter, Enkeltminner og Sikringssoner](https://kartkatalog.geonorge.no/metadata/c72906a0-2bc2-41d7-bea2-c92d368e3c49) | Historiske steder | NLOD | Geonorge | [AP-17](../ROADMAP.md#ap-17-kulturminner-i-kartet-og-verdenen) |
| [Kirkebygg - forenklet](https://kartkatalog.geonorge.no/metadata/eea87664-d936-478e-897a-c38ca7c478a0) | Kirker, med navn | Ingen vilkår oppgitt | Geonorge | [AP-26](../ROADMAP.md#ap-26-håndlagde-bygninger) |
| [Grunnskoler](https://kartkatalog.geonorge.no/metadata/db4b872f-264d-434c-9574-57232f1e90d2) | Skoler, med navn | CC BY 4.0 | Geonorge | [AP-26](../ROADMAP.md#ap-26-håndlagde-bygninger) |
| [Gravplass](https://kartkatalog.geonorge.no/metadata/261a2a6a-bcae-43bd-b7c3-cde40b22ee55) | Kirkegårder | Ingen vilkår oppgitt | – | [AP-26](../ROADMAP.md#ap-26-håndlagde-bygninger) |
| [Brannstasjoner](https://kartkatalog.geonorge.no/metadata/0ccce81d-a72e-46ca-8bd9-57b362376485) | Brannstasjoner | NLOD | Geonorge | [AP-26](../ROADMAP.md#ap-26-håndlagde-bygninger) |
| [Tilfluktsrom - Offentlige](https://kartkatalog.geonorge.no/metadata/dbae9aae-10e7-4b75-8d67-7f0e8828f3d8) | Rom under bakken | NLOD | Geonorge | Ikke planlagt |
| [Matrikkelen - Adresse](https://kartkatalog.geonorge.no/metadata/f7df7a18-b30f-4745-bd64-d0863812350c) | Gatenavn og husnummer på skilt | CC BY 4.0 | Geonorge | Ikke planlagt |
| [Friluftslivsområder - statlig sikra](https://kartkatalog.geonorge.no/metadata/e08ad2cb-3262-4a78-bc58-2f3b5c5ccfd2) | Badeplasser og turområder | NLOD | `geoapi.p.aks.miljodirektoratet.no` | [AP-31](../ROADMAP.md#ap-31-oppdrag-og-fortellinger-i-reiseboka) |
| [Naturvernområder](https://kartkatalog.geonorge.no/metadata/5857ec0a-8d2c-4cd8-baa2-0dc54ae213b4) | Grensen til nasjonalparker og reservater | NLOD | `geoapi.p.aks.miljodirektoratet.no` | [AP-31](../ROADMAP.md#ap-31-oppdrag-og-fortellinger-i-reiseboka) |

### Historie

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [Historiske kart](https://kartkatalog.geonorge.no/metadata/a8b1ad90-e0fc-4ea0-bab8-dd80a8494052) | Eldre kart som bilder | Ingen vilkår oppgitt | kartverket.no | [AP-30](../ROADMAP.md#ap-30-en-bygd-før-1944) |
| [Historiske flyfoto - vertikalbilder](https://kartkatalog.geonorge.no/metadata/be4f12d6-9145-41d8-99b0-16dd7a6cc729) | Landskapet sett ovenfra før i tiden | Ingen vilkår oppgitt | kartverket.no | [AP-30](../ROADMAP.md#ap-30-en-bygd-før-1944) |
| [Historiske flyfoto - skråbilder](https://kartkatalog.geonorge.no/metadata/36581b33-03a0-4c7c-9fb0-7eac51b5fc55) | Gårder og bygder på bilde | Ingen vilkår oppgitt | nb.no | [AP-22](../ROADMAP.md#ap-22-vanlig-kart-og-bilder-i-samme-visning) |
| [N50 Raster (UTM33) - Rutevis](https://kartkatalog.geonorge.no/metadata/1a7d4919-fc5d-4278-9ae9-45ee23f26808) | Vanlig kart ved siden av Minecraft-kartet | CC BY 4.0 | Geonorge | [AP-22](../ROADMAP.md#ap-22-vanlig-kart-og-bilder-i-samme-visning) |

### Navn og grenser

| Datasett | Kan gi | Lisens | Hentes fra | Status |
|---|---|---|---|---|
| [Stedsnavn](https://kartkatalog.geonorge.no/metadata/30caed2f-454e-44be-b5cc-26bb5c0110ca) | Skilt og reisemål | CC BY 4.0 | Geonorge | I bruk |
| [Administrative enheter kommuner](https://kartkatalog.geonorge.no/metadata/041f1e6e-bdbc-4091-b48f-8a5990f3cc5b) | Kommuner i et utsnitt | CC BY 4.0 | Geonorge | I bruk |
| [N50 Kartdata](https://kartkatalog.geonorge.no/metadata/ea192681-d039-42ec-b1bc-f3ce04c189ac) | Arealdekke, stier, kaier og båtruter | CC BY 4.0 | Geonorge | I bruk |

## Satellittbildene

Kartverket lager skyfrie bilder av hele Norge hvert år, i 10 meters oppløsning. Lisensen er ikke den samme fra år til år:

| Bilde | Lisens |
|---|---|
| Skyfritt opptak 2015–2017, 2018, 2019, 2021, 2022, 2023, 2024 og [2025](https://kartkatalog.geonorge.no/metadata/a4b61196-c2a3-4b19-834a-07aef20377f2) | CC BY 4.0 |
| Skyfritt opptak 2020 | CC BY-NC 4.0 |
| 16 bits for 2018, 2021, 2022, 2023, 2024 og 2025 | CC BY 4.0 |
| 16 bits for 2019 og 2020 | CC BY-NC 4.0 |
| 16 bits for enkeltmåneder, til og med juli–august 2026 | CC BY-NC 4.0, utenom juli–august 2021 |

Sommeren 2025 er altså den nyeste som kan brukes i verdener som deles fritt. Verdenene bruker i dag bilder fra 2016.

## Merkede turer

`turruter` er Turrutebasen, og kan velges i `verden.yaml`:

```yaml
lag:
  stier: [turruter, n50]            # bare merkede ruter. N50 brukes der kommunen ikke har levert
```

Den er ikke standard. I Alta, Hammerfest og Loppa har den 382 km, mot 1804 km stier og traktorveier i N50 for de fire kommunene. Bare 31 km av den ligger mer enn 40 meter fra en sti i N50. Hasvik har ikke levert. Verdien er navnene, graderingen og merkingen, og de brukes ikke ennå.

## Slik er oversikten laget

Alle datasettene er hentet med `kartkatalog.geonorge.no/api/search`, sortert etter eier og vurdert på tittelen. For dem i tabellene er lisens og nedlastingssted lest med `/api/getdata/{uuid}`. Et datasett med en tittel som skjuler innholdet, kan være oversett.
