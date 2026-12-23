Jeg har gått gjennom kildekoden, testene, kartene og panoramabildene i [Minecraft-worlds](https://github.com/egkristi/Minecraft-worlds).

Prosjektet har allerede et godt fundament med laserdata i én meters oppløsning, havdybder, vegetasjon, geologi og norske og samiske stedsnavn.

**Jeg ville videreutviklet dette til en geografisk og historisk digital tvilling av Rognsund og ytre Altafjorden**, med Minecraft som plattform for utforskning.

## 1. Forbedringer jeg ville prioritert

| Forbedring | Gevinst | Arbeid |
|---|---|---|
| Stjernøya og Seiland i samme verden | Svært høy | Lav–middels |
| Korrekte hus, hytter og naust | Svært høy | Middels |
| Veier, stier, kaier og moloer | Svært høy | Lav–middels |
| Mer realistiske fjell og vegetasjon | Høy | Middels |
| Bedre sjøbunn og strandsoner | Høy | Middels |
| Virkelige geologiske grenser | Høy | Middels |
| Interaktivt kart med teleportering | Høy | Lav |
| Historiske versjoner av bygdene | Svært høy | Høy |
| Hele Altafjorden i 1:1 | Svært høy | Svært høy |
| Automatisk bygging og publisering | Høy | Middels |

## 2. Lag én sammenhengende verden

Dette er det første jeg ville gjort.

- Stjernøya
- Seiland
- Rognsundet
- Store og Lille Kvalfjord
- Pollen
- Altneset
- Hakkstabben
- Olanes
- Lillebukt
- Omkringliggende holmer og skjær

Det bør være mulig å ta en båt fra Pollen, følge kysten og krysse Rognsundet til Hakkstabben.

Generatoren har allerede mye av funksjonaliteten gjennom `--naboland` og `--utsnitt`.

**Du kan faktisk prøve følgende med dagens kode.**

```bash
uv run bygg_oy.py stjernoya \
  --skala 4 \
  --utsnitt 70.31,22.98,8000 \
  --naboland \
  --spawn 70.3414893,22.8356359 \
  --ut ut/rognsund-pilot
```

Jeg har kontrollert koordinatberegningen mot generatorens kartprojeksjon.

| Egenskap | Beregnet resultat |
|---|---:|
| Verden | 4096 × 4096 blokker |
| Geografisk utstrekning | 16,38 × 16,38 km |
| Areal inkludert sjø | 268,4 km² |
| Pollen, X/Z | 688 / 1175 |
| Hakkstabben, X/Z | 3395 / 2917 |
| Regionfiler | 64 |

Dette gir et godt pilotområde for Rognsund. Jeg har verifisert beregningene, men ikke generert hele denne verdenen.

## 3. Bruk flere norske datakilder

Her tror jeg du kan oppnå den største forbedringen i geografisk nøyaktighet.

| Datakilde | Bruksområde |
|---|---|
| [Kartverket N50](https://www.kartverket.no/api-og-data/kartgrunnlag-fastlands-norge) | Stier, arealdekke, bygninger og anlegg |
| Matrikkelen – Bygningspunkt | Bygningstype, plassering og status |
| [NVDB Vegnett Pluss](https://kartverket.no/api-og-data/samferdselsdata) | Veier og veistandard |
| [NVE ELVIS](https://www.nve.no/kart/kartdata/vassdragsdata/elvenettverk-elvis/) | Bekker, elver og sammenhengende vassdrag |
| [NVEs breatlas](https://temakart.nve.no/) | Faktisk utbredelse av isbreer |
| NGU Berggrunn | Bergarter og geologiske grenser |
| NIBIO AR5 | Skog, myr, dyrket mark og beite der data finnes |
| OpenStreetMap | Supplerende lokale detaljer |

Kartverket tilbyr gratis N50-data og NVDB Vegnett Pluss. Matrikkelens bygningspunkter inneholder blant annet bygningstype og status. [dokument.geonorge.no](https://dokument.geonorge.no/produktark/n50-kartdata/20260901/produktark-n50-kartdata-20260901.pdf?utm_source=chatgpt.com#page=1)

NVE har dessuten både et sammenhengende elvenettverk og kartlagt utbredelse av norske isbreer. [NVE](https://www.nve.no/kart/kartdata/vassdragsdata/elvenettverk-elvis/?utm_source=chatgpt.com)

Jeg ville brukt nedlastbare datasett med lokal mellomlagring slik at generatoren blir mindre avhengig av at eksterne API-er svarer under byggingen.

## 4. Gjør bebyggelsen gjenkjennelig

I dag identifiserer generatoren hus ved å lete etter plane takflater i laserdataene. Deretter velges husfarge etter en fast, repeterende rekkefølge.

Jeg ville kombinert følgende.

- Bygningspunkt fra Matrikkelen.
- Bygningsomriss fra tilgjengelige kartdata.
- Takform, høyde og orientering fra laserdata.
- Takfarge fra ortofoto.
- Manuelle korreksjoner av spesielle bygninger.

### Bygningstyper

| Type | Utforming i Minecraft |
|---|---|
| Bolighus | Panel, vinduer, pipe og saltak |
| Naust | Rød trekledning og porter mot sjøen |
| Hytte | Treverk, torvtak eller platetak |
| Fjærasjå | Fundament på stolper |
| Gårdsbruk | Våningshus, fjøs og uthus |
| Kai | Påler, dekke, fortøyningspunkter |
| Industri | Spesialtilpassede modeller |
| Kirke og skole | Håndlagde modeller |

Ved målestokk 1:4 blir et hus på 8 × 12 meter bare 2 × 3 blokker. Derfor ville jeg tilbudt to innstillinger for bygninger.

- **Geografisk korrekt** med eksakte dimensjoner så langt blokkstørrelsen tillater.
- **Spillbar** med noe større bygninger, dører, vinduer og innredning.

## 5. Forbedre det visuelle uttrykket

På panoramabildene dine ser terrengformene gode ut. Fjellsidene virker imidlertid litt spraglete, med mange små, tilfeldige fargevariasjoner.

Jeg ville gjort følgende.

### Fjell og geologi

- Sammenhengende bergartsformasjoner.
- Synlige geologiske lag i bratte fjellsider.
- Mer realistiske steinurer nedenfor fjellvegger.
- Snøfonner som følger terreng, himmelretning og helning.
- Geologiske soner fra NGU fremfor dagens omtrentlige sirkler.
- Modellering av dagbrudd og industrianlegg i Lillebukt basert på tilgjengelige data.

### Vegetasjon

- Fjellbjørk med varierende høyde og form.
- Vierkratt og lav vegetasjon.
- Lyngheier og myrområder.
- Gressletter rundt tidligere gårdsbruk.
- Tydeligere vegetasjonsgrenser mot snaufjellet.

### Kyst og undervannslandskap

- Svaberg.
- Rullesteinsfjærer.
- Sandstrender.
- Tidevannssoner.
- Tangbelter og tareskog.
- Undervannsrygger og bratte fjordkanter.
- Mer varierte bunnsedimenter.

## 6. Konkrete feil jeg fant i kildekoden

Jeg har også gjennomført enkelte isolerte tester av funksjonene.

| Prioritet | Problem | Konsekvens |
|---|---|---|
| Kritisk | [Eksisterende verden slettes ved ny bygging](https://github.com/egkristi/Minecraft-worlds/blob/main/bygg_oy.py#L911-L913) | Tidligere genererte verdener i ut-mappen kan gå tapt |
| Høy | [OSM-bygninger erstattes av beregnede tak](https://github.com/egkristi/Minecraft-worlds/blob/main/bygg_oy.py#L896-L897) | Registrerte bygninger kan forsvinne |
| Høy | [Én OSM-bekk deaktiverer terrengberegning](https://github.com/egkristi/Minecraft-worlds/blob/main/bygg_oy.py#L541-L549) | Store deler av bekkesystemet kan mangle |
| Høy | [Feil i snøklassifiseringen](https://github.com/egkristi/Minecraft-worlds/blob/main/bygg_oy.py#L571) | Snø kan forsvinne i snørike utsnitt |
| Høy | [Avstandsberegning ved store kart](https://github.com/egkristi/Minecraft-worlds/blob/main/bygg_oy.py#L447-L455) | Små holmer og smale landformasjoner kan overses i avstandsberegningen |
| Middels | [Pakking av regionfiler](https://github.com/egkristi/Minecraft-worlds/blob/main/pakk_smaa.py#L15-L23) | Gzip-komprimerte chunks håndteres feil |
| Middels | [Felles midlertidig mappe](https://github.com/egkristi/Minecraft-worlds/blob/main/bygg_oy.py#L913) | Parallelle bygg kan ødelegge hverandre |

### Snøproblemet er spesielt interessant

Jeg testet den eksisterende klassifiseringen med syntetiske data.

| Faktisk snødekke i testbildet | Identifisert snødekke |
|---:|---:|
| 2 % | 2 % |
| 10 % | 0 % |
| 70 % | 0 % |

Årsaken er at terskelverdien for snø kan overstige den maksimale lysstyrken på 255.

Dette kan særlig påvirke detaljerte utsnitt rundt Seilandsjøkelen. Jeg ville brukt NVEs brepolygoner som geografisk grunnlag og satellittbildene til å klassifisere snø og eksponert is.

## 7. Gjør det til en opplevelse

Her ligger det et stort potensial, spesielt med tanke på arbeidet ditt med rognsund.com.

### Fire forskjellige spillvarianter

| Variant | Innhold |
|---|---|
| **Rognsund Explorer** | Kreativ utforskning av dagens landskap |
| **Rognsund Historical** | Historiske bosettinger og lokalhistorie |
| **Rognsund Survival** | Overlevelse i nordnorsk kystlandskap |
| **Rognsund Education** | Geologi, geografi, sjøsamisk kultur og historie |

Jeg ville lagt til en digital guidebok i spillet med:

- Norske og samiske stedsnavn.
- Historiske fotografier via lenker til rognsund.com.
- Beskrivelser av tidligere bosettinger.
- Teleportering til utvalgte steder.
- Informasjon om fjell, geologi og natur.
- Oppdagelsesoppdrag og registrering av besøkte steder.
- Historiske båtruter og fiskeplasser der de er dokumentert.

En særlig interessant mulighet er å rekonstruere bygdene slik de så ut før evakueringen og nedbrenningen av Finnmark i 1944, basert på dokumenterte kilder og lokale bidrag.

## 8. Videreutvikle programvarearkitekturen

`bygg_oy.py` inneholder nå rundt 950 linjer. Jeg ville delt den opp før prosjektet vokser videre.

```text
Minecraft-worlds/
├── configs/
│   ├── stjernoya.yaml
│   ├── seiland.yaml
│   └── rognsund.yaml
├── providers/
│   ├── kartverket.py
│   ├── matrikkelen.py
│   ├── nvdb.py
│   ├── ngu.py
│   ├── nve.py
│   └── osm.py
├── generators/
│   ├── terrain.py
│   ├── geology.py
│   ├── vegetation.py
│   ├── hydrology.py
│   ├── buildings.py
│   └── infrastructure.py
├── minecraft/
│   ├── anvil.py
│   ├── nbt.py
│   └── datapacks.py
├── overrides/
├── tests/
└── cli.py
```

Jeg ville særlig prioritert:

- Flisbasert behandling med overlapp for å redusere minnebehovet.
- Inkrementell regenerering av regioner.
- Gjenopptakelse etter avbrutte bygg.
- Versjonerte datakilder og byggemanifest.
- GitHub Actions for automatiske tester.
- GitHub Releases med ferdige verdener og sjekksummer.
- Manuelle geografiske korreksjoner gjennom GeoJSON.
- En funksjon for konvertering mellom GPS-koordinater og Minecraft-koordinater.

## 9. Min anbefalte utviklingsplan

*Erstattet av planen i 11.10.*

| Versjon | Mål |
|---|---|
| **v1.1** | Feilretting, datakilder, veier og bygninger |
| **v1.2** | Sammenhengende Rognsund-verden i 1:4 |
| **v1.3** | Geologi, vegetasjon, sjøbunn og breer |
| **v1.4** | Detaljerte bygder i 1:1 |
| **v2.0** | Flisbasert generator for større geografiske områder |
| **v2.1** | Interaktivt webkart og integrasjon med rognsund.com |
| **v3.0** | Historiske rekonstruksjoner og undervisningsinnhold |

**Min langsiktige ambisjon for prosjektet ville vært å kunne generere et hvilket som helst område i Norge automatisk, samtidig som Stjernøya og Seiland blir referanseområdene med høyest detaljnivå og lokalhistorisk kvalitet.**

---

## 10. Status per 22. desember 2026

Gjennomgang av ideene over mot koden. Tallene for pilotområdet i kapittel 2 stemmer: Pollen havner på 688 / 1175 og Hakkstabben på 3395 / 2917. Alle sju feilene i kapittel 6 var reelle.

### Ferdig

| Idé | Løsning |
|---|---|
| Én sammenhengende verden (2) | `samlet_verden.py`: Rognsund, med alle tre øyene og Altafjorden, ikke bare piloten, og ut til fylkesgrensen i vest |
| De sju feilene (6) | Rettet, én commit for hver. Snø, holmer, gzip og rettelser har egne tester |
| Sammenhengende berg, lag i fjellvegger, ur (5) | Stedbundet støy i stedet for tilfeldige blokker |
| Bygningstyper (4) | Røde naust ved sjøen, egne farger for store bygg, vinduer i 1:1 |
| Manuelle korreksjoner (4, 8) | GeoJSON i `rettelser/`, for enkeltøyene og Rognsund |
| GPS til Minecraft (8) | `gps.py` |
| Interaktivt kart med teleportering (1) | `docs/` |
| Guidebok med teleportering (7) | Reisebok i Rognsund-verdenen |
| Flisbasert bygging, gjenopptakelse, byggemanifest (8) | `samlet_verden.py` og `verden.json` |
| Automatiske tester (8) | GitHub Actions |

Det som gjenstår, står i 11.11.

---

## 11. Ny gjennomgang, 23. desember 2026

ChatGPT har gått gjennom versjon [`4aff302`](https://github.com/egkristi/Minecraft-worlds/tree/4aff30250e770fbcdf5bce6df861c1c1060cc3f5): kildekode, kartdata, panoramabilder, denne filen og testloggene. Verdenen er ikke åpnet i Minecraft, og ytelsen er ikke målt. Feilene i 11.2 er etterpå kontrollert mot koden, kartdataene og den ferdige verdenen. Alle er rettet samme dag, se 11.11.

Hovedrådet er å prioritere geografisk nøyaktighet, naturtro bevegelser og opplevelsen av å utforske området.

### 11.1 Vurdering

| Område | Vurdering |
|---|---|
| Terreng og topografi | 🟢 Meget bra |
| Geografisk utstrekning | 🟢 Meget bra |
| Dyreliv | 🟢 Godt utgangspunkt |
| Interaktivt kart | 🟢 Godt utgangspunkt |
| Geologi | 🟡 Kan bli bedre |
| Vegetasjon | 🟡 Kan bli bedre |
| Havbunn | 🟡 Kan bli bedre |
| Hus og bebyggelse | 🟡 Forenklet |
| Skipsfart | 🟡 Lite realistiske ruter |
| Automatiske tester | 🟡 Begrenset dekning |
| Veier og infrastruktur | 🔴 Mangelfullt |
| Historisk gjengivelse | ⚪ Ikke laget |

Den syntetiske terrengtesten gir et avvik på 0,21 blokker i median, 0,46 i 95-persentilen og 1,50 på det meste. I 1:4 er det 0,84, 1,84 og 6,00 meter. Tallene måler generatoren, ikke hvor nøyaktige kildedataene er.

### 11.2 Feil og svakheter

| Prioritet | Problem | Kontrollert | Løsning |
|---|---|---|---|
| Høy | [Reiseboken sender deg til feil Kvalfjord](https://github.com/egkristi/Minecraft-worlds/blob/4aff30250e770fbcdf5bce6df861c1c1060cc3f5/plasser_liv.py#L149-L165) | Bekreftet. Boken går til 18048 / 4260, 55 km fra Store Kvalfjord på 9607 / 15094 | Bruk Kartverkets `stedsnummer` i stedet for navn |
| Høy | Store Bekkarfjord mangler i reiseboken | Bekreftet. Navnet finnes ikke som eget oppslag, og stedet hoppes over uten varsel | Som over, og stopp bygget når et reisemål ikke finnes |
| Høy | [Rettelser i GeoJSON når ikke Rognsund-verdenen](https://github.com/egkristi/Minecraft-worlds/blob/4aff30250e770fbcdf5bce6df861c1c1060cc3f5/samlet_verden.py#L66-L68) | Bekreftet. Bare `bygg_oy.py` leser `rettelser/` | Les rettelsene i begge, med prioriteringen under |
| Høy | [Teleportering til rein ender inne i fjellet](https://github.com/egkristi/Minecraft-worlds/blob/4aff30250e770fbcdf5bce6df861c1c1060cc3f5/docs/index.html#L40) | Bekreftet for alle 17 flokkene. Kartet bruker Y=60, bakken ligger på 72–152. De 73 andre markørene er i orden | Lagre høyden for hvert objekt, og land noen blokker unna |
| Middels | Kartet beholder gammel teleportkommando når du bytter verden | Bekreftet i koden | Nullstill valgt sted og kommando |
| Middels | `stat.json` avgjør alene hvilke ruter som hoppes over | Bekreftet i koden | Kontroller også filene og versjonen |
| Middels | `felles.pkl` gjenbrukes uten versjonskontroll | Bekreftet i koden | Versjoner mellomlageret |
| Middels | Rognsund bygges rett i den eksisterende mappen | Bekreftet i koden | Bygg i ny mappe og bytt til slutt |
| Middels | Stedsnavn hentes med maks 500 treff | Bekreftet. Gjelder 1 av 351 forespørsler, med 573 treff. Naboforespørsler overlapper og kan ha fanget opp noen av de 73 | Hent alle sidene |
| Lav | Antall trær i Rognsund er antall stammeblokker | Bekreftet. 5,4 millioner er stammeblokker. Telling i den ferdige verdenen gir **4,06 millioner trær** | Tell trær, ikke blokker |
| Lav | `verden.json` har bare hash av `bygg_oy.py` | Bekreftet i koden | Ta med alle kildefilene og parameterne |
| Lav | 7z-pakkingen har ingen egen test | Bekreftet. Lesing av gzip, zlib og upakkede chunker er testet, men ikke LZ4 og 7z | Test pakking, utpakking og gjenlesing |

**Funnet under kontrollen:** Kåfjord mangler også i reiseboken. Bygda ligger 66 blokker (264 meter) sør for verdenens kant, så den innerste enden av Kåfjorden er ikke med. Verdenen er nå utvidet sørover, så hele fjorden er med.

**Stedsnavn er ikke entydige.** Kartet har 3583 steder, og 763 av dem har samisk navn ved siden av. 284 navn forekommer flere ganger, blant annet Pollen (4), Storfjellet (10) og Klubben (10). 402 oppføringer deler både navn, samisk navn og type med minst én annen. `stedsnummer` hentes allerede fra Kartverket, men blir ikke med videre.

**Felles prioritering av datakilder:**

1. Manuelt verifiserte rettelser
2. Offisielle kartdata
3. OpenStreetMap
4. Automatisk tolkning av laserdata
5. Genererte objekter

### 11.3 Skipsfart fra virkelige data

Dette er favoritten blant de nye ideene. I dag går båtene i rette strekninger og snur 180 grader i enden.

| Modus | Innhold |
|---|---|
| Simulert | Generert trafikk langs realistiske seilingsleder |
| Historisk | Avspilling av tidligere skipstrafikk, der vilkårene tillater det |
| Direkte | Skipsposisjoner i sanntid på en server |

De to første kan bakes inn i en datapakke. Direkte modus krever en server med et program ved siden av, siden en datapakke ikke kan hente noe fra nettet.

**Start med AltafjordXpressen.** Den har [stopp ved](https://www.fergeruter.info/batrute/148/alta-kongshus) Alta hurtigbåtterminal, Kongshus, Storekorsnes, Altneset og Kvalfjord. [Skyssbåt Rognsund](https://www.fergeruter.info/batrute/156/kvalfjord-storekorsnes) binder sammen Kvalfjord, Pollen, Altneset og Storekorsnes. Målet er å kunne gå om bord i Alta og reise til Kvalfjord.

- Hurtigbåter og ferger som følger rutene og legger til ved riktig kai
- Tankskip, frakteskip og fiskebåter med riktige proporsjoner
- Gradvis kursendring, og lavere fart ved havner
- Kjølvann etter fart og størrelse
- Navigasjonslys og dekksbelysning om natten
- Mulighet for å være passasjer

Datakilder: [Kystverkets AIS-data](https://www.kystverket.no/sjotransport-og-havn/ais/tilgang-pa-ais-data/), og ruter og holdeplasser fra Entur (NeTEx og GTFS).

### 11.4 Dyreliv

| Art | Forbedring |
|---|---|
| Knølhval | Varierende dykk, halefinne, næringssøk og vandring |
| Finnhval | Lengre ruter og færre brå bevegelser |
| Spekkhogger | Samordnede flokker med skiftende formasjon |
| Havørn | Glideflukt, vingeslag, stup og hvile på fjell |
| Rein | Beiting, vandring og flokkadferd |
| Sel | Svømming og hvile på skjær |
| Oter | Bevegelse mellom sjø og land |
| Nise | Små grupper med korte pustepauser |
| Måker | Samles rundt fiskebåter og kaier |
| Fisk | Stimer etter dybde og bunnforhold |

**Ytelse:** Én merd er 60 `block_display`-enheter, så de fem anleggene med åtte merder hver er 2400 enheter. Løsningen er detaljnivå etter avstand: hele modeller nær spilleren, enklere modeller lenger unna, og ingen animasjon langt borte. Dette må måles i en vanlig Minecraft-klient.

### 11.5 Landskap og bebyggelse

Foreslått rekkefølge for datakildene i kapittel 3 og 10, med noen nye:

| Prioritet | Datasett | Gir |
|---|---|---|
| 1 | [NVDB Vegnett Pluss](https://kartverket.no/api-og-data/samferdselsdata) | Veier. Kan lastes ned per kommune som GML |
| 2 | Matrikkelen – Bygningspunkt | Riktige bygningstyper |
| 3 | N50 Kartdata | Stier, kaier og arealdekke |
| 4 | Nyere Sentinel-2 | Oppdatert vegetasjon og bebyggelse. I dag brukes bilder fra 2016 |
| 5 | NVE ELVIS | Elver og bekker |
| 6 | NVE Breatlas | Seilandsjøkelen og andre breer |
| 7 | NGU Berggrunn | Geologiske formasjoner |
| 8 | NIBIO AR5 | Myr, beite, skog og innmark |
| 9 | Marine bunndata | Undervannslandskap |
| 10 | Kulturminnedata | Historiske installasjoner |

**Håndlagde bygninger.** Et bibliotek med modeller som generatoren plasserer på riktig koordinat og med riktig retning:

- Rognsund kirke
- Kvalfjord skole
- Kaiene i Store Kvalfjord, Hakkstabben og Altneset
- Gruveanlegget i Lillebukt
- Sjøhus, naust og kjente gårdsbruk
- Fyrlykter og sjømerker
- Nordlyskatedralen
- Havneområdene i Alta og Hammerfest

### 11.6 Årstider og naturfenomener

| Funksjon | Arbeid | Opplevelse |
|---|---|---|
| Nordlys | Middels | Svært høy |
| Midnattssol | Lav–middels | Svært høy |
| Snødekke etter høyde og årstid | Middels | Svært høy |
| Mørketid | Lav–middels | Høy |
| Frosne innsjøer | Lav | Høy |
| Høstfarger | Middels | Høy |
| Tåke i fjordene | Middels | Høy |
| Snøstorm | Middels | Høy |
| Dyreliv etter årstid | Middels | Høy |
| Tidevann | Høy | Høy |

Årstiden velges i en meny i reiseboken. En del kan gjøres i en datapakke. Avansert atmosfære, nordlys og skiftende vegetasjon kan komme i en valgfri ressurspakke eller mod.

### 11.7 To målestokker i samme spill

Behold oversiktsverdenen i 1:4, og lag detaljerte lokalområder i 1:1 som egne dimensjoner eller verdener. Det er langt mer overkommelig enn hele Altafjorden i 1:1.

```text
Rognsund 1:4
├── Pollen 1:1
├── Store Kvalfjord 1:1
├── Lille Kvalfjord 1:1
├── Hakkstabben 1:1
├── Altneset 1:1
├── Olanes 1:1
├── Lillebukt 1:1
└── Alta sentrum 1:1
```

Spilleren besøker Pollen i oversiktsverdenen og velger å gå inn i detaljversjonen. Der er det plass til riktige husmål, innredning, dører og vinduer, gjerder og steinmurer, detaljerte brygger, båter i riktig størrelse og historiske rekonstruksjoner.

### 11.8 Det interaktive kartet

Kartet kan bli en egen attraksjon på rognsund.com.

- **Finne fram:** søk på GPS- og Minecraft-koordinater, direkte lenke til et sted, filter etter kategori, norske og samiske navn samtidig
- **Måle:** avstand, og høydeprofil mellom to punkter
- **Vise:** veksling mellom Minecraft-kart og vanlig kart, historiske bilder knyttet til steder, skip og dyr i sanntid fra en server
- **Rette:** lokalkjente markerer et feilplassert hus eller en manglende kai i kartet. Forslaget eksporteres som GeoJSON og godkjennes før det tas inn

### 11.9 Kvalitetssikring

| Test | Kontrollerer |
|---|---|
| Terreng | Høydeavvik mot uavhengige kontrollpunkter |
| Kystlinje | Avvik i meter mot referansedata |
| Bygninger | Manglende og feilplasserte hus |
| Hydrologi | Bekker som stopper, renner oppover eller krysser vannskiller |
| Skjøter mellom ruter | Sømløst terreng, vann og vegetasjon |
| Teleportering | Fri plass over bakken på alle reisemål |
| Stedsnavn | Riktig sted, språk og identitet |
| Skipsruter | Ingen kryssing av land eller grunner |
| Dyreliv | Ingen dyr inne i terrenget |
| Pakking | Gjenlesing av alle formatene |
| Gjenopptakelse | Avbrutt og gjenopptatt bygg gir samme resultat |
| Minecraft | Automatisk innlasting i støttede serverversjoner |

Hver publisert verden bør få en kvalitetsrapport med datakilder, dekningsgrad, avvik og kjente mangler.

### 11.10 Oppdatert utviklingsplan

Denne planen erstatter kapittel 9.

| Versjon | Innhold |
|---|---|
| **v2.1** | Reisemål, GeoJSON, teleportering, mellomlager og feilrettinger |
| **v2.2** | NVDB, N50, Matrikkelen, kaier og bebyggelse |
| **v2.3** | Realistiske skipsruter, kollektivtrafikk og dyreadferd |
| **v2.4** | NGU, NVE, vegetasjon og bedre havbunn |
| **v2.5** | Årstider, mørketid, midnattssol og nordlys |
| **v3.0** | Detaljerte lokalområder i 1:1 |
| **v3.1** | Offentlig server og integrasjon med rognsund.com |
| **v4.0** | Historiske verdener og lokalhistorisk formidling |

**Målet er et levende og gjenkjennelig Rognsund, der du kan reise med rutebåt, besøke bygdene, gå på fjellet, oppleve dyrelivet og utforske lokalhistorien.** Vanlig Minecraft Java skal fortsatt være nok, og utvidelser skal være valgfrie. På sikt kan generatoren bli generell nok til å lage tilsvarende verdener for hele Norge.

### 11.11 Status etter gjennomgangen

Datakildene fra Kartverket viste seg å være åpne for nedlasting fra Geonorge, så store deler av planen kunne gjennomføres med en gang.

| Kapittel | Gjort |
|---|---|
| 11.2 | Alle feilene i tabellen er rettet. Reisemål bruker `stedsnummer`, og byggingen stopper hvis et sted mangler. Verdenen går nå ut til fylkesgrensen i vest og forbi Kåfjord i sør |
| 11.3 | Simulert trafikk langs de virkelige rutelinjene i N50, med kaianløp, gradvis sving, fart etter avstand til kai og lys på båtene |
| 11.4 | Nise, sel og måker er nye. Rein går og beiter, finnhvalen svømmer i store ringer, og små deler tegnes bare på kort avstand. En merd er 24 enheter i stedet for 60 |
| 11.5 | Veier, broer, stier, kaier, moloer, rullebaner, myr, dyrket mark, store elver og breer fra N50 og NVDB. Bygningstyper fra Matrikkelen, med egen utforming for naust, hytter, gammer, fjøs og kirker |
| 11.6 | Meny i reiseboka for midnattssol, mørketid, nordlys og uvær |
| 11.8 | Søk på GPS og blokk, lenke til sted, filter, avstandsmåling, båtruter, vanlig kart, og melding av feil som GeoJSON |
| 11.9 | `kvalitet.py` måler høyder og kystlinje mot N50, og kontrollerer reisemål, ruter, utsiktspunkter og skjøter. Resultatet står i [`docs/kvalitet.md`](docs/kvalitet.md). Pakking, ruter, reisemål og bygningstyper har egne tester |

| Gjenstår | Hvorfor |
|---|---|
| Bergartsgrenser fra NGU, AR5 fra NIBIO, ELVIS og breatlas fra NVE | Tjenestene var ikke tilgjengelige der byggingen kjører. N50 dekker breer, myr og store elver |
| Historisk og direkte skipstrafikk fra AIS | Krever nedlastede data, og en server med eget program for direkte trafikk |
| Passasjer om bord | Spillet lar ikke spillere sitte trygt på modeller som flyttes av en datapakke |
| Håndlagde bygninger | Krever tegninger eller bilder av hver bygning. Kirkene har foreløpig en felles utforming |
| Detaljområder i 1:1 | Kan bygges som egne verdener med `--skala 1 --utsnitt` i dag. Å koble dem til Rognsund som dimensjoner gjenstår |
| Snødekke, høstfarger, tåke og tidevann | Krever ny bygging per årstid eller en mod |
| Nyere satellittbilder og høydeprofil i kartet | Ikke startet |
| De tre enkeltøyene med veier og bygningstyper | Koden er klar, men verdenene er ikke bygget på nytt |
| Bygdene før 1944 | Krever dokumenterte kilder og lokale bidrag |
