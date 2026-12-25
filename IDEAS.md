# Ideer

Hva Minecraft-worlds kan bli. Her står ideene, uten rekkefølge og frister.

- **Skal gjøres:** [ROADMAP.md](ROADMAP.md) har arbeidspakkene, med akseptansekrav. Kolonnen *Pakke* viser hvor en idé er tatt inn.
- **Er gjort:** [CHANGELOG.md](CHANGELOG.md).
- **Egen idé?** Legg den til under riktig tema, eller opprett en sak på GitHub.

«–» i kolonnen betyr at ideen ikke er planlagt ennå.

## Retningen

**Rognsund skal være et levende og gjenkjennelig område, der du kan reise med rutebåt, besøke bygdene, gå på fjellet, oppleve dyrelivet og utforske lokalhistorien.**

Prinsipper for alt som lages:

- **Ekte data først.** Når kildene er uenige, gjelder denne rekkefølgen: manuelt verifiserte rettelser, offisielle kartdata, OpenStreetMap, tolkning av laserdata, og til slutt genererte objekter.
- **Vanlig Minecraft Java er nok.** Ressurspakker og mods er valgfrie.
- **Det oppdiktede merkes.** Ingenting om historie eller steder skal gjettes.
- **Store verdener i 1:4, bygder i 1:1.** Et hus på 8 × 12 meter er bare 2 × 3 blokker i 1:4.
- **Alt skal kunne kontrolleres** mot kartdata som ikke er brukt i byggingen.

## Landskap

### Berg og geologi

| Idé | Pakke |
|---|---|
| Bergarter etter NGUs grenser i stedet for omtrentlige soner | [AP-13](ROADMAP.md#ap-13-bergarter-fra-ngu) |
| Dagbruddet og industrien i Lillebukt etter tilgjengelige data | [AP-26](ROADMAP.md#ap-26-håndlagde-bygninger) |
| Snøfonner som følger terreng, himmelretning og helning | [AP-18](ROADMAP.md#ap-18-vinterutgave-av-rognsund) |

### Vegetasjon

| Idé | Pakke |
|---|---|
| Skog, myr og jordbruk fra NIBIO, elver fra NVE | [AP-15](ROADMAP.md#ap-15-skog-myr-og-elver) |
| Fjellbjørk med varierende form, vierkratt og lyngheier | [AP-15](ROADMAP.md#ap-15-skog-myr-og-elver) |
| Nyere satellittbilder enn 2016 | [AP-14](ROADMAP.md#ap-14-nyere-satellittbilder) |
| Gressletter rundt tidligere gårdsbruk | – |

### Kyst og undervann

| Idé | Pakke |
|---|---|
| Svaberg, rullesteinsfjærer og sandstrender | [AP-16](ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| Tangbelter, tareskog, undervannsrygger og bratte fjordkanter | [AP-16](ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| Korallrev og skipsvrak der de er registrert | [AP-16](ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| Sjøbunn uten trappetrinn | [AP-04](ROADMAP.md#ap-04-jevn-sjøbunn-mellom-byggerutene) |

## Bygninger og steder

| Idé | Pakke |
|---|---|
| Bibliotek med håndlagde modeller på riktig koordinat og med riktig retning | [AP-26](ROADMAP.md#ap-26-håndlagde-bygninger) |
| Rognsund kirke, Kvalfjord skole, Nordlyskatedralen og andre kjente bygg | [AP-26](ROADMAP.md#ap-26-håndlagde-bygninger) |
| Fjærasjå på påler, gårdsbruk og industri som egne typer | [AP-26](ROADMAP.md#ap-26-håndlagde-bygninger) |
| Færre falske tak. `plane_rms` trekker fra for mye der bakken skråner, så ujevn mark og trær kan bli tatt for tak. **Målt:** 10 treff i to ruter ved Pollen, og ingen med riktig formel. De fleste siles bort fordi tak uten registrert bygning innen 45 m fjernes. Grensen på 0,12 m må velges på nytt, og husene i verdenene endres | – |
| Kraftledninger og master | [AP-48](ROADMAP.md#ap-48-kraftledninger-fyrlys-og-sjømerker) |
| Fyrlys, staker og bøyer med riktig farge | [AP-48](ROADMAP.md#ap-48-kraftledninger-fyrlys-og-sjømerker) |
| Takfarge fra flyfoto | – |
| «Spillbar» variant i 1:4, med litt større hus, dører og innredning | – |
| Kulturminner og historiske installasjoner | [AP-17](ROADMAP.md#ap-17-kulturminner-i-kartet-og-verdenen) |

## Bygdene i 1:1

Oversiktsverdenen beholdes i 1:4. Bygdene lages i 1:1 ved siden av, og spilleren går inn i detaljversjonen derfra. Det gir plass til riktige husmål, innredning, gjerder, steinmurer, brygger og båter i full størrelse.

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

| Idé | Pakke |
|---|---|
| Pollen som pilot | [AP-23](ROADMAP.md#ap-23-pollen-i-11) |
| Reise mellom målestokkene | [AP-24](ROADMAP.md#ap-24-reise-mellom-14-og-11) |
| De andre bygdene | [AP-25](ROADMAP.md#ap-25-resten-av-bygdene) |

## Livet på fjorden

### Skipsfart

| Modus | Innhold | Pakke |
|---|---|---|
| Simulert | Trafikk langs virkelige ruter | Ferdig i 2.1.0 |
| Historisk | Avspilling av en tidligere dag fra AIS | [AP-12](ROADMAP.md#ap-12-historisk-skipstrafikk-fra-ais) |
| Direkte | Dagens posisjoner, på en server | [AP-28](ROADMAP.md#ap-28-direkte-skipstrafikk-og-posisjoner) |

| Idé | Pakke |
|---|---|
| Være passasjer fra Alta til Kvalfjord | [AP-08](ROADMAP.md#ap-08-passasjer-på-rutebåtene) |
| Felles klokke, så rutebåtene er på riktig sted når du kommer | [AP-08](ROADMAP.md#ap-08-passasjer-på-rutebåtene) |
| Tankskip og flere fiskefartøy med riktige proporsjoner | [AP-11](ROADMAP.md#ap-11-flere-fartøy) |
| Fiskebåter på de registrerte fiskeplassene | [AP-47](ROADMAP.md#ap-47-fiskebåter-og-fisk-på-de-registrerte-plassene) |
| Oppdrettsanlegg der de ligger | Ferdig, ikke utgitt |
| Arbeidsbåter og brønnbåter ved oppdrettsanleggene | – |
| Rutetider etter den virkelige rutetabellen, fra Entur | – |
| Kjølvann etter fart og størrelse | – |

### Dyr

| Idé | Pakke |
|---|---|
| Knølhval med varierende dykk, halefinne, næringssøk og vandring | [AP-09](ROADMAP.md#ap-09-hvaler-og-ørn-med-variert-adferd) |
| Spekkhoggere i skiftende formasjoner | [AP-09](ROADMAP.md#ap-09-hvaler-og-ørn-med-variert-adferd) |
| Havørn med glideflukt, stup og hvile på fjell | [AP-09](ROADMAP.md#ap-09-hvaler-og-ørn-med-variert-adferd) |
| Oter mellom sjø og land, og fiskestimer etter dybde | [AP-10](ROADMAP.md#ap-10-oter-og-fiskestimer) |
| Reinflokker som vandrer mellom beiter, etter registrerte flyttleier og årstidsbeiter | – |
| Sel, sjøfugl og tareskog der Miljødirektoratet har registrert dem | – |
| Dyreliv etter årstid | [AP-18](ROADMAP.md#ap-18-vinterutgave-av-rognsund) |

## Årstider og vær

| Idé | Pakke |
|---|---|
| Snødekke etter høyde, og frosne innsjøer | [AP-18](ROADMAP.md#ap-18-vinterutgave-av-rognsund) |
| Høstfarger | [AP-19](ROADMAP.md#ap-19-høstutgave) |
| Tåke i fjordene, snøstorm og tidevann | [AP-20](ROADMAP.md#ap-20-tåke-snøstorm-og-tidevann) |
| Valgfri ressurspakke eller mod med mer avansert nordlys og atmosfære | – |

## Kartet

| Idé | Pakke |
|---|---|
| Høydeprofil mellom to punkter | [AP-21](ROADMAP.md#ap-21-høydeprofil-mellom-to-punkter) |
| Veksling mellom Minecraft-kart og vanlig kart | [AP-22](ROADMAP.md#ap-22-vanlig-kart-og-bilder-i-samme-visning) |
| Historiske bilder knyttet til steder | [AP-22](ROADMAP.md#ap-22-vanlig-kart-og-bilder-i-samme-visning) |
| Reiseplanlegger med overganger mellom båtrutene | [AP-49](ROADMAP.md#ap-49-reiseplanlegger) |
| Favoritter, egne merker og GPX-spor inn og ut | [AP-50](ROADMAP.md#ap-50-favoritter-og-gpx) |
| Stå der et historisk bilde ble tatt, og se samme vei | [AP-51](ROADMAP.md#ap-51-fotopunkter-med-riktig-synsretning) |
| Tegne et område og få en ferdig definisjon | [AP-52](ROADMAP.md#ap-52-tegn-et-nytt-sted-i-kartet) |
| Se hvor verdenen ikke stemmer med kartet, og hva som er kontrollert for hånd | [AP-54](ROADMAP.md#ap-54-avvikene-i-kartet) |
| Skyve mellom Minecraft og satellittbildet | [AP-22](ROADMAP.md#ap-22-vanlig-kart-og-bilder-i-samme-visning) |
| Laste ned en liten verden av et utsnitt i kartet | – |
| Se en egen rettelse slik den blir i verdenen, før den sendes | – |
| Forslag til turer, med navn og gradering fra Turrutebasen | – |
| Vise kilde, alder og nøyaktighet for stedet du trykker på | – |
| Verdenen i 3D i nettleseren | – |
| Sammenligne to versjoner av samme verden i kartet. Fasiten finner allerede hvilke blokker som er ulike | – |
| Skip og dyr med oppdatert posisjon | [AP-28](ROADMAP.md#ap-28-direkte-skipstrafikk-og-posisjoner) |

## Opplevelser

| Utgave | Innhold | Pakke |
|---|---|---|
| **Rognsund Explorer** | Kreativ utforskning av dagens landskap | Dagens verden |
| **Rognsund Historical** | Historiske bosettinger og lokalhistorie | [AP-30](ROADMAP.md#ap-30-en-bygd-før-1944) |
| **Rognsund Survival** | Overlevelse i nordnorsk kystlandskap | [AP-32](ROADMAP.md#ap-32-utgaver-for-overlevelse-og-undervisning) |
| **Rognsund Education** | Geologi, geografi, sjøsamisk kultur og historie | [AP-32](ROADMAP.md#ap-32-utgaver-for-overlevelse-og-undervisning) |

| Idé | Pakke |
|---|---|
| Fortellinger om steder, fjell og natur i reiseboka | [AP-31](ROADMAP.md#ap-31-oppdrag-og-fortellinger-i-reiseboka) |
| Oppdagelsesoppdrag og avkryssing av besøkte steder | [AP-31](ROADMAP.md#ap-31-oppdrag-og-fortellinger-i-reiseboka) |
| Historiske båtruter og fiskeplasser der de er dokumentert | [AP-31](ROADMAP.md#ap-31-oppdrag-og-fortellinger-i-reiseboka) |
| Fortellinger med lyd fra folk på stedet. Krever en ressurspakke, og tillatelse fra dem som forteller | – |
| Guidede turer som går av seg selv mellom utsiktspunktene | – |
| Redningsoppdrag på fjorden | – |
| Dykke ned til vrak som er dokumentert | Etter [AP-16](ROADMAP.md#ap-16-strand-og-undervannslandskap) |
| Fiske med artene som er registrert på plassen | Etter [AP-47](ROADMAP.md#ap-47-fiskebåter-og-fisk-på-de-registrerte-plassene) |
| Bygdene slik de var før evakueringen og nedbrenningen i 1944 | [AP-30](ROADMAP.md#ap-30-en-bygd-før-1944) |
| Bedrock-utgave der sjøen utenfor kartet, dyr, båter og ruter er med. I dag blir bare landskapet med, se [docs/bedrock.md](docs/bedrock.md) | – |
| Offentlig server | [AP-27](ROADMAP.md#ap-27-offentlig-server) |
| Kobling til rognsund.com | [AP-29](ROADMAP.md#ap-29-kobling-til-rognsundcom) |

## Teknikk og kvalitet

| Idé | Pakke |
|---|---|
| Kontroll av bekker, bygninger, dyr og gjenopptatt bygging | [AP-02](CHANGELOG.md) |
| Kontroll av kaier, veier, vegetasjon, reisemål og kildenes dekning og alder | [AP-02](CHANGELOG.md) |
| Finne feilplasserte objekter ved å sammenligne kilder, og lage forslag til rettelser | – |
| Kvalitetskontroll også for verdener som bygges i ett stykke, som de tre øyene og Grimstad | – |
| Hus, veier og bekker uten vann, trær og hull der de ikke skal være | [AP-53](CHANGELOG.md) |
| Sju oppdrettsanlegg i Kvænangen ligger i åpen sjø i Rognsund, for landet rundt dem er ikke bygget. De kan utelates, eller landet kan tas med | – |
| Høyden på store bygninger fra overflatemodellen. I dag er alle like høye. Medianen er 7,3 m i Hammerfest og 7,1 m i Alta, og én av tjue er over 13 m | – |
| Automatisk innlasting i støttede Minecraft-versjoner | [AP-03](CHANGELOG.md) |
| Måling av bildefrekvens i en vanlig klient | [AP-06](ROADMAP.md#ap-06-prøve-i-vanlig-klient) |
| Ferdige verdener som utgivelser med sjekksum | [AP-07](ROADMAP.md#ap-07-utgivelser-med-sjekksum) |
| Et byggemanifest som viser nøyaktig hva verdenen er bygget av | [AP-01](CHANGELOG.md) |
| Stjernøya, Seiland og Sørøya på samme nivå som Rognsund | [AP-05](ROADMAP.md#ap-05-de-tre-øyene-på-nytt) |
| Kode, landprofil og områder hver for seg, så et nytt område er én mappe uten kode | [AP-37 til AP-40](CHANGELOG.md), og resten av [v2.2](ROADMAP.md#v22-kode-og-definisjoner-hver-for-seg) |
| Hente kartdata bare når de er endret, og bygge mange ganger på samme data | [AP-41 og AP-42](CHANGELOG.md) |
| Bygge bare det som er endret | [AP-34](ROADMAP.md#ap-34-bygge-bare-det-som-er-endret) |
| Tilsvarende verdener for hele Norge | [AP-44](ROADMAP.md#ap-44-landskapsregler-som-ikke-er-laget-for-finnmark), [AP-45](ROADMAP.md#ap-45-tre-steder-som-ikke-ligner-finnmark) |
| Tilsvarende verdener i andre land | – |

## Datakilder

Vilkår, oppløsning og hva som er prøvd, står i [docs/kilder.md](docs/kilder.md). Alle datasettene i Geonorge som kan være nyttige, står i [docs/datasett.md](docs/datasett.md).

| Kilde | Gir | Status |
|---|---|---|
| Kartverket, laserdata (DTM og DOM) | Terreng, trær, takflater | I bruk |
| [Kartverket N50](https://www.kartverket.no/api-og-data/kartgrunnlag-fastlands-norge) | Stier, kaier, breer, myr, båtruter | I bruk |
| [NVDB Vegnett Pluss](https://kartverket.no/api-og-data/samferdselsdata) | Veier og broer | I bruk |
| Matrikkelen, bygningspunkt | Bygningstyper | I bruk |
| Stedsnavnregisteret | Skilt og reisemål | I bruk |
| Fiskeridirektoratet, akvakultur | Oppdrettsanlegg | I bruk |
| Sentinel-2 cloudless 2016 | Farger og overflate | I bruk |
| EMODnet | Dybder | I bruk |
| Kartverket, Sjøkart – Dybdedata | Dybdepunkter og dybdekurver | Åpen, ikke i bruk |
| Kartverket, Sentinel-2 skyfri 2025 | Nyere satellittbilde | Åpen, ikke i bruk |
| Kartverket, Turrutebasen | Merkede turer med navn og gradering | [Kan velges](docs/datasett.md#merkede-turer) |
| NIBIO SR16 | Gran, furu og lauv | Åpen, krever tilgang til `kartkatalog.nibio.no` |
| OpenStreetMap | Reserve når Geonorge ikke svarer | I bruk |
| Riksantikvaren, kulturminner | Historiske steder | Åpen, ikke i bruk |
| NGU Berggrunn | Bergarter | Åpen, krever tilgang til `geo.ngu.no` |
| NIBIO AR50 | Skog, myr og jordbruk | Åpen, krever tilgang til `kartkatalog.nibio.no` |
| [NVE ELVIS](https://www.nve.no/kart/kartdata/vassdragsdata/elvenettverk-elvis/) og [breatlas](https://temakart.nve.no/) | Elver og breer | Åpen, krever tilgang til `nedlasting.nve.no` |
| [Kystverket AIS](https://www.kystverket.no/sjotransport-og-havn/ais/tilgang-pa-ais-data/) | Skipstrafikk | Krever nedlasting av data |
| Fiskeridirektoratet, fiskeplasser og gyteområder | Fiske | Åpen, målt, ikke i bruk |
| NVE, nettanlegg | Kraftledninger og master | Åpen, målt, ikke i bruk |
| Riksantikvaren, SEFRAK | Eldre hus med mål og alder | Åpen, målt, ikke i bruk |
| Havforskningsinstituttet, korallrev | Sjøbunn | Åpen, målt, ikke i bruk |
| Kartverket, vrak og hefter | Skipsvrak | Åpen, målt, ikke i bruk |
| Kystverket, farleder og navigasjonsinstallasjoner | Skipsleder, fyrlys og sjømerker | Åpen, farledene er målt |
| Landbruksdirektoratet, reindrift | Beiter, flyttleier og gjerder | Åpen, krever tilgang til `kart8.nibio.no` |
| Miljødirektoratet, arter og naturtyper | Dyreliv, tareskog og vern | Åpen, krever tilgang til `geoapi.p.aks.miljodirektoratet.no` |
| Entur | Rutetabeller | Ikke undersøkt |
| Norge i bilder, FKB og AR5 | Flyfoto og mer detaljerte kart | Ikke fritt tilgjengelig |

## Opphav

Mange av ideene kommer fra fire gjennomganger gjort med ChatGPT 22. til 25. desember 2026. Funnene i de to siste er kontrollert mot koden, og rettelsene står i [CHANGELOG.md](CHANGELOG.md). Originaltekstene til de to første, med vurderinger, ligger i [versjon `4931c8d` av denne filen](https://github.com/egkristi/Minecraft-worlds/blob/4931c8d/IDEAS.md).
