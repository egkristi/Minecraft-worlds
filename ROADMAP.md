# Veikart

Det som skal gjøres, delt i arbeidspakker. Ideene bak står i [IDEAS.md](IDEAS.md), og det som er ferdig, i [CHANGELOG.md](CHANGELOG.md).

## Slik brukes filene

1. En ny idé skrives i `IDEAS.md`.
2. Når det er bestemt at den skal gjøres, blir den en arbeidspakke her, med akseptansekrav.
3. Når kravene er oppfylt, flettes endringen til `main`. Pakken slettes herfra og føres i `CHANGELOG.md` under *Ikke utgitt*.

Numrene er faste og brukes ikke om igjen. AP-33 er delt i AP-37 til AP-40, og AP-35 er blitt AP-44 og AP-45. Hver pakke er én eller flere commits med nummeret i meldingen, for eksempel `AP-21: høydeprofil i kartet`. Rekkefølgen i versjonene er et forslag og kan endres.

**Størrelse:** *Liten* berører én del av koden. *Middels* berører flere, eller krever ny bygging. *Stor* bør deles opp før den startes.

**Status:** *Klar* mangler ingenting, og tas når versjonen står for tur. *Etter* må vente på en annen pakke. *Venter på* mangler noe utenfra. *Ikke avklart* begynner med et forsøk.

## Oversikt

| Pakke | Versjon | Størrelse | Status |
|---|---|---|---|
| [AP-36 Fasit før flytting](#ap-36-fasit-før-flytting) | v2.2 | Liten | Venter på eier |
| [AP-41 Lokal cache med kontroll](#ap-41-lokal-cache-med-kontroll) | v2.2 | Stor | Klar |
| [AP-42 Hente og bygge hver for seg](#ap-42-hente-og-bygge-hver-for-seg) | v2.2 | Middels | Etter AP-41 |
| [AP-01 Parameterne inn i byggemanifestet](#ap-01-parameterne-inn-i-byggemanifestet) | v2.2 | Liten | Etter AP-42 |
| [AP-43 Samlede områder i motoren](#ap-43-samlede-områder-i-motoren) | v2.2 | Stor | Etter AP-42 |
| [AP-44 Landskapsregler som ikke er laget for Finnmark](#ap-44-landskapsregler-som-ikke-er-laget-for-finnmark) | v2.2 | Stor | Etter AP-43 |
| [AP-45 Tre steder som ikke ligner Finnmark](#ap-45-tre-steder-som-ikke-ligner-finnmark) | v2.2 | Middels | Etter AP-44 |
| [AP-46 Nettstedet samlet i docs](#ap-46-nettstedet-samlet-i-docs) | v2.2 | Liten | Klar |
| [AP-02 Tester for landskap, dyr og avbrutt bygging](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging) | v2.3 | Middels | Klar |
| [AP-03 Automatisk innlasting i Minecraft](#ap-03-automatisk-innlasting-i-minecraft) | v2.3 | Middels | Klar |
| [AP-04 Jevn sjøbunn mellom byggerutene](#ap-04-jevn-sjøbunn-mellom-byggerutene) | v2.3 | Liten | Klar |
| [AP-05 De tre øyene på nytt](#ap-05-de-tre-øyene-på-nytt) | v2.3 | Middels | Klar |
| [AP-06 Prøve i vanlig klient](#ap-06-prøve-i-vanlig-klient) | v2.3 | Liten | Venter på noen som spiller |
| [AP-07 Utgivelser med sjekksum](#ap-07-utgivelser-med-sjekksum) | v2.3 | Liten | Venter på eier |
| [AP-08 Passasjer på rutebåtene](#ap-08-passasjer-på-rutebåtene) | v2.4 | Middels | Klar |
| [AP-09 Hvaler og ørn med variert adferd](#ap-09-hvaler-og-ørn-med-variert-adferd) | v2.4 | Middels | Klar |
| [AP-10 Oter og fiskestimer](#ap-10-oter-og-fiskestimer) | v2.4 | Liten | Etter AP-02 |
| [AP-11 Flere fartøy](#ap-11-flere-fartøy) | v2.4 | Liten | Klar |
| [AP-12 Historisk skipstrafikk fra AIS](#ap-12-historisk-skipstrafikk-fra-ais) | v2.4 | Stor | Venter på data |
| [AP-47 Fiskebåter og fisk på de registrerte plassene](#ap-47-fiskebåter-og-fisk-på-de-registrerte-plassene) | v2.4 | Middels | Klar |
| [AP-13 Bergarter fra NGU](#ap-13-bergarter-fra-ngu) | v2.5 | Middels | Klar |
| [AP-14 Nyere satellittbilder](#ap-14-nyere-satellittbilder) | v2.5 | Middels | Klar |
| [AP-15 Skog, myr og elver](#ap-15-skog-myr-og-elver) | v2.5 | Middels | Klar |
| [AP-16 Strand og undervannslandskap](#ap-16-strand-og-undervannslandskap) | v2.5 | Middels | Klar |
| [AP-17 Kulturminner i kartet og verdenen](#ap-17-kulturminner-i-kartet-og-verdenen) | v2.5 | Liten | Klar |
| [AP-48 Kraftledninger, fyrlys og sjømerker](#ap-48-kraftledninger-fyrlys-og-sjømerker) | v2.5 | Middels | Klar |
| [AP-18 Vinterutgave av Rognsund](#ap-18-vinterutgave-av-rognsund) | v2.6 | Stor | Etter AP-04 |
| [AP-19 Høstutgave](#ap-19-høstutgave) | v2.6 | Middels | Etter AP-18 |
| [AP-20 Tåke, snøstorm og tidevann](#ap-20-tåke-snøstorm-og-tidevann) | v2.6 | Stor | Ikke avklart |
| [AP-21 Høydeprofil mellom to punkter](#ap-21-høydeprofil-mellom-to-punkter) | v2.7 | Liten | Klar |
| [AP-22 Vanlig kart og bilder i samme visning](#ap-22-vanlig-kart-og-bilder-i-samme-visning) | v2.7 | Middels | Klar |
| [AP-49 Reiseplanlegger](#ap-49-reiseplanlegger) | v2.7 | Middels | Klar |
| [AP-50 Favoritter og GPX](#ap-50-favoritter-og-gpx) | v2.7 | Liten | Klar |
| [AP-51 Fotopunkter med riktig synsretning](#ap-51-fotopunkter-med-riktig-synsretning) | v2.7 | Middels | Venter på bilder |
| [AP-52 Tegn et nytt sted i kartet](#ap-52-tegn-et-nytt-sted-i-kartet) | v2.7 | Middels | Etter AP-44 |
| [AP-23 Pollen i 1:1](#ap-23-pollen-i-11) | v3.0 | Middels | Etter AP-01 |
| [AP-24 Reise mellom 1:4 og 1:1](#ap-24-reise-mellom-14-og-11) | v3.0 | Middels | Etter AP-23 |
| [AP-25 Resten av bygdene](#ap-25-resten-av-bygdene) | v3.0 | Stor | Etter AP-24 |
| [AP-26 Håndlagde bygninger](#ap-26-håndlagde-bygninger) | v3.0 | Stor | Venter på bilder |
| [AP-27 Offentlig server](#ap-27-offentlig-server) | v3.1 | Stor | Venter på valg |
| [AP-28 Direkte skipstrafikk og posisjoner](#ap-28-direkte-skipstrafikk-og-posisjoner) | v3.1 | Stor | Venter på valg |
| [AP-29 Kobling til rognsund.com](#ap-29-kobling-til-rognsundcom) | v3.1 | Middels | Venter på valg |
| [AP-30 En bygd før 1944](#ap-30-en-bygd-før-1944) | v4.0 | Stor | Venter på kilder |
| [AP-31 Oppdrag og fortellinger i reiseboka](#ap-31-oppdrag-og-fortellinger-i-reiseboka) | v4.0 | Middels | Klar |
| [AP-32 Utgaver for overlevelse og undervisning](#ap-32-utgaver-for-overlevelse-og-undervisning) | v4.0 | Stor | Venter på valg |
| [AP-34 Bygge bare det som er endret](#ap-34-bygge-bare-det-som-er-endret) | Grunnarbeid | Middels | Etter AP-01 |

**Foreslått start:** [AP-41](#ap-41-lokal-cache-med-kontroll), [AP-42](#ap-42-hente-og-bygge-hver-for-seg) og [AP-01](#ap-01-parameterne-inn-i-byggemanifestet). Så [AP-02](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging) og [AP-03](#ap-03-automatisk-innlasting-i-minecraft), før [AP-43](#ap-43-samlede-områder-i-motoren) og resten av [v2.2](#v22-kode-og-definisjoner-hver-for-seg). De to måler ferdige verdener, og AP-43 bygger alt på nytt. Da bør kontrollene være på plass først.

De andre pakkene i v2.3 og senere venter til v2.2 er ferdig, fordi de endrer kode som skal flyttes. Unntak er det som ikke berører generatoren: [AP-06](#ap-06-prøve-i-vanlig-klient), [AP-07](#ap-07-utgivelser-med-sjekksum), [AP-21](#ap-21-høydeprofil-mellom-to-punkter), [AP-49](#ap-49-reiseplanlegger) og [AP-50](#ap-50-favoritter-og-gpx).

## v2.2: Kode og definisjoner hver for seg

**Dette gjøres først.** Målet er at et nytt område i Norge skal være én mappe uten kode, og at en ny kilde skal være en oppføring og ikke en omskriving.

Ingen verden skal se annerledes ut når dette er ferdig. Det er slik vi vet at det er gjort riktig.

Tallene og vilkårene planen bygger på, er målt eller lest hos kilden 23. desember 2026. De står i [docs/kilder.md](docs/kilder.md), sammen med det som ikke er prøvd.

### Hva som blandes i dag

| Hva | Hvor | Skal til |
|---|---|---|
| Bjørk overalt, trær under 16 m og under 420 moh., snø over 200 m | `motor/overflate.py`, `motor/vegetasjon.py` | Landskapsregler med verdi per område |
| Hav utenfor kartkanten | `minecraft/niva.py` | Valg per område |
| Demping av topper over 1000 m på fastlandet | `samlet.py` | `verdener/rognsund/` |
| Listen over verdener i kartet | `docs/index.html` 34 | Lages av `verdener/` |

### Tre lag

```mermaid
flowchart LR
    O["<b>Område</b><br/>verdener/stjernoya/<br/>hvor, og hva som er spesielt her"] --> M
    L["<b>Landprofil</b><br/>Norge<br/>hvilke kilder som finnes,<br/>og hvordan de leses"] --> M
    K["<b>configuration.yaml</b><br/>felles valg"] --> M
    M["<b>Motor</b><br/>vet ikke at Norge finnes"] --> V(["Verden"])
```

- **Motoren** kjenner terreng, vann, skog, hus og blokker. Den nevner ingen kilde, kommune eller øy.
- **Landprofilen** kjenner kildene i ett land, og oversetter dem til motorens typer. Bare Norge lages.
- **Området** er data. Ingen kode.

En verdi hentes fra det siste stedet den er satt: motorens standard → landprofil → `configuration.yaml` → områder det arver fra → området → kommandolinjen. `vis` skriver ut hver verdi og hvor den kom fra, så ingen må gjette.

### Mappene

```text
Minecraft-worlds/
├── AGENTS.md  README.md  CHANGELOG.md  ROADMAP.md  IDEAS.md
├── LICENSE  NOTICE  LICENSES/       Apache-2.0, kreditering, CC BY 4.0
├── pyproject.toml  uv.lock          avhengigheter og verktøy
├── configuration.yaml               felles konfigurasjon
├── src/minecraft_worlds/
│   ├── kommando.py                  hent, bygg, kontroller, pakk, vis, ny
│   ├── konfigurasjon/               lesing, skjema, arv
│   ├── kilder/                      grensesnitt, protokoller, cache
│   ├── landprofiler/norge/          kildene, og tabeller fra N50, NVDB og Matrikkelen
│   ├── motor/                       terreng, vann, geologi, vegetasjon, bygninger, veier
│   ├── minecraft/                   blokker, NBT, regioner, datapakke
│   └── liv/  kart/  kvalitet/  pakking/
├── verdener/
│   ├── stjernoya/                   verden.yaml, geologi.geojson, rettelser.geojson
│   ├── seiland/  soroya/
│   └── rognsund/                    + liv.yaml, ruter.yaml, reisemal.yaml, tekster.yaml
├── tests/                           enhet/, fasit/, nett/, data/
├── docs/                            dokumentasjon og nettstedet
└── cache/  ut/                      ikke i git
```

`README`, `AGENTS`, `CHANGELOG`, `ROADMAP` og `IDEAS` blir liggende i roten, der GitHub, kodeagenter og lesere ser etter dem. All annen dokumentasjon ligger i `docs/`.

`src/` er valgt fordi testene da kjøres mot den installerte pakken og ikke mot tilfeldige filer i mappen. Det er [anbefalt av pytest](https://docs.pytest.org/en/stable/explanation/goodpractices.html) og [beskrevet av PyPA](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/).

### Byggingen i steg

```bash
uv run minecraft-worlds hent stjernoya         # 1. fyll eller oppdater cachen. Eneste steg som bruker nett
uv run minecraft-worlds bygg stjernoya         # 2. bygg fra cachen, så mange ganger du vil
uv run minecraft-worlds kontroller stjernoya   # 3. mål resultatet mot kartdata
uv run minecraft-worlds pakk stjernoya         # 4. zip og sjekksum
```

`hent` går gjennom hver del verdenen trenger: én kommune i ett datasett, eller én høyderute.

| Delen er … | Da skjer dette | Trafikk hos kilden |
|---|---|---|
| kontrollert innenfor fristen | Ingenting | Ingen |
| over fristen, men uendret | Ny kontrolldato | Én bestilling og 1 byte, eller `304` |
| over fristen og endret | Bare denne delen lastes ned, valideres og byttes | Denne delen |
| ikke hentet før | Lastes ned | Denne delen |
| ødelagt på disken | Lastes ned på nytt | Denne delen |
| over fristen, og kilden svarer ikke | Den gamle beholdes, med varsel | Ett forsøk om gangen, med økende ventetid |

Til slutt skriver `hent` et **øyeblikksbilde**: en liste over nøyaktig hvilke filer verdenen skal bygges av, med sjekksum. `bygg` leser bare det. Derfor gir samme øyeblikksbilde og samme kode samme verden, også om cachen er oppdatert for en annen verden i mellomtiden.

At dette lønner seg, er målt: N50 for Alta er 55 MB, og kontrollen er på én byte. Sjøkartfila for Grimstad var ikke endret på 15 måneder.

### Slik ser en definisjon ut

Formatet, og hvilken verdi som vinner, er beskrevet i [docs/konfigurasjon.md](docs/konfigurasjon.md), med Grimstad og Stjernøya som eksempler. Resten av planen bygger på dette:

**[Rognsund](verdener/rognsund/verden.yaml)** arver geologi, funn og rettelser fra øyene. Dette kommer i tillegg i AP-43, og er fast i koden i dag:

```yaml
landskap:
  demp_topper: {over_moh: 1000, faktor: 0.36, gjelder: fastland}
```

**Felles valg** ligger i [`configuration.yaml`](configuration.yaml). Disse nøklene kommer når det finnes kode som bruker dem. Fristene er forslag, og valgt etter hvor ofte kildene sier at de oppdateres:

```yaml
kilder:                             # AP-41
  n50: {kontroller_etter_dager: 30}
  bygningspunkt: {kontroller_etter_dager: 30}
  vegnett: {kontroller_etter_dager: 30}
  stedsnavn: {kontroller_etter_dager: 90}
  sjokart: {kontroller_etter_dager: 90}
  nhm_dtm: {kontroller_etter_dager: 365}
```

**Kildene** er beskrevet i [`kilder.yaml`](src/minecraft_worlds/landprofiler/norge/kilder.yaml), og motoren ber om et *lag* uansett hvor det kommer fra. Se [docs/lag.md](docs/lag.md).

### Slik utvides det

| Jeg vil … | Da trengs |
|---|---|
| lage et nytt område | En mappe i `verdener/` |
| rette et hus, en kai eller et skilt | En linje i `rettelser.geojson` |
| bruke en annen kilde for ett lag i ett område | `kilder:` i områdets `verden.yaml` |
| bruke egne høydedata eller flyfoto | Kilden `lokal_fil`, i områdets `verden.yaml` |
| legge til et datasett på en kjent protokoll | En oppføring i `kilder.yaml`, en oversettelsestabell og en test |
| legge til en ny protokoll | En klasse i `kilder/protokoller/`, med tester |
| legge til en ny type lag, for eksempel løsmasser | En kontrakt i motoren, og en regel som bruker den |
| lage et annet land | En ny landprofil. Ikke planlagt |

### Avgjørelser

| | Valg | Grunn |
|---|---|---|
| Bestemt av eier | Kode i `src/`, tester i `tests/`, dokumentasjon i `docs/`, verdener i `verdener/`, felles valg i `configuration.yaml` | |
| Bestemt av eier | Henting og bygging er to steg, med lokal cache mellom | Skåner kildene |
| Gjort | YAML 1.2 lest med `ruamel.yaml`, og JSON Schema | Vanlig lesing gjør `no` til usann og Oslos `0301` til 193. Målt, se [docs/kilder.md](docs/kilder.md#målt-hvordan-konfigurasjon-leses) |
| Gjort | Grenser og soner i GeoJSON | [Alltid WGS84, lengde før bredde](https://www.rfc-editor.org/rfc/rfc7946). Kan tegnes i geojson.io |
| Gjort | Områder defineres med geometri. Kommunenumre slås opp når de ikke er oppgitt | Alta har hatt tre numre siden 2019 |
| Gjort | Kommunenumre er tekst i anførselstegn, og skjemaet krever det | Nullen foran forsvinner ellers |
| Foreslått | Ett repo til den nye oppdelingen har vist seg å virke | To repoer gjør hver endring dobbelt |
| Bestemt av eier | Apache-2.0 for koden og definisjonene, CC BY 4.0 for verdenene, kartene og bildene | Se [README](README.md#-lisens-og-kilder) |

### Det vi ikke vet ennå

- Om Windows, macOS og ARM gir de samme chunkene som Ubuntu. På Ubuntu 26.04 er 2 av 14 336 chunker ulike, se [docs/kilder.md](docs/kilder.md#målt-er-bygget-likt-hver-gang).
- Hvordan nye laserskanninger oppdages billig. Høydetjenesten gir verken dato eller `ETag`. Avklares i [AP-41](#ap-41-lokal-cache-med-kontroll).
- Hvordan bestilling hos NGU og NIBIO virker i praksis. Bare beskrivelsene er lest. Avklares i [AP-13](#ap-13-bergarter-fra-ngu) og [AP-15](#ap-15-skog-myr-og-elver).

### Rekkefølgen

```mermaid
flowchart LR
    A41[AP-41<br/>Cache] --> A42[AP-42<br/>Byggesteg] --> A43[AP-43<br/>Samlede områder] --> A44[AP-44<br/>Landskapsregler] --> A45[AP-45<br/>Nye steder]
    A42 --> A01[AP-01<br/>Manifest]
    A46[AP-46<br/>Nettstedet]
```

Hver pakke flettes for seg, og `main` skal alltid kunne bygge en verden. Etter hver av dem fram til og med AP-43 skal fasiten fra AP-36 være uendret.

### AP-36 Fasit før flytting

**Mål:** Oppdage det med én gang hvis flyttingen endrer en verden.

**Størrelse:** Liten. **Status:** Venter på eier. **Trenger:** Eieren må opprette en utgivelse på GitHub.

Verktøyet, fasitene og testene er ferdige, se [docs/fasit.md](docs/fasit.md). Den oppdiktede øya kontrolleres på GitHub uten nett, og det er målt når to maskiner gir samme fasit. Det som står igjen, er at GitHub får kartdataene for Pollen.

**Leveranse**

- Utgivelsen `testgrunnlag-2` med filene `testgrunnlag-pollen-2.zip` og `fasitverdener-2.zip`. Adressen og sjekksummene står i `tests/data/testgrunnlag.json`.

**Ferdig når**

- [ ] Pollen kontrolleres på GitHub uten å spørre noen kartkilde.
- [ ] `paakrevd` er `true` i `tests/data/testgrunnlag.json`, så GitHub ikke kan være grønn uten at Pollen er kontrollert.

### AP-41 Lokal cache med kontroll

**Mål:** Hente fra kildene bare når det er nødvendig, og bare det som er endret.

**Størrelse:** Stor. **Status:** Klar.

**Grunnlag:** Cachen er i dag delt per verden, og brukes for alltid. Rognsund leter i mappene til øyene for å slippe dobbel nedlasting. Metodene for å oppdage endringer er [målt per kilde](docs/kilder.md#slik-oppdages-endringer-uten-å-laste-ned).

**Leveranse**

- Én cache for alle verdener. Filene lagres etter sjekksum, og et register sier hvilken kilde og del de hører til.
- For hver del: når den ble hentet og kontrollert, `ETag`, dato hos kilden, størrelse, sjekksum og lisens.
- Kontroll i tre trinn: datasettet i hovedfeeden, så én byte av fila, og til slutt nedlasting.
- Høyderutene kontrolleres etter en lang frist, eller når noen ber om det med `--oppdater nhm`. Et forsøk avklarer om den grove oversikten i 25 m avslører endringer i 1 m-dataene under.
- Nedlasting til en midlertidig fil, validering, og bytte i ett trinn. Et avbrudd etterlater ingen halv fil.
- Få samtidige spørringer, økende ventetid, respekt for `Retry-After`, og en brukeragent som peker til repoet.
- `hent --plan` viser hva som ville blitt hentet, og hvor mange megabyte, uten å hente det.
- Øyeblikksbilde per verden, og `rydd` som fjerner filer ingen øyeblikksbilder bruker.
- Dagens cache tas inn uten ny nedlasting. For alle verdenene er den på rundt 20 GB.

**Ferdig når**

- [ ] `hent` to ganger på rad gir ingen spørringer andre gang.
- [ ] Når fristen er ute og ingenting er endret, lastes ingen datafil ned.
- [ ] Når én kommune er endret, hentes bare den.
- [ ] En ødelagt fil oppdages og hentes på nytt.
- [ ] Alt over er tester mot en lokal prøvetjener, ikke mot Kartverket.

### AP-42 Hente og bygge hver for seg

**Mål:** Bygge så mange ganger du vil på samme data.

**Størrelse:** Middels. **Status:** Etter [AP-41](#ap-41-lokal-cache-med-kontroll).

**Leveranse**

- Kommandoene `hent`, `bygg`, `kontroller`, `pakk`, `rydd`, `vis` og `ny`. `alt` kjører de fire første i rekkefølge.
- `bygg` leser bare øyeblikksbildet. Mangler noe, stopper den og sier hvilken `hent` som trengs.
- `bygg --siste` bruker det samme øyeblikksbildet som forrige gang, også etter en ny `hent`.
- `dataversjon`, høyder og mapper tas fra konfigurasjonen.

**Ferdig når**

- [ ] En test bygger Pollen med nettet sperret.
- [ ] To bygg av samme øyeblikksbilde er like, også med en `hent` for en annen verden imellom.
- [ ] Et avbrutt bygg endrer verken cachen eller en ferdig verden.

### AP-01 Parameterne inn i byggemanifestet

**Mål:** `verden.json` skal vise nøyaktig hva en verden er bygget av.

**Størrelse:** Liten. **Status:** Etter [AP-42](#ap-42-hente-og-bygge-hver-for-seg).

**Leveranse**

- Manifestet får den endelige konfigurasjonen, øyeblikksbildet med datoene hos kildene, versjonen av koden og hash av rettelsene.
- `kart/gps.py` og kartet leser både gammelt og nytt format.

**Ferdig når**

- [ ] To bygg med ulikt utsnitt får ulik versjon.
- [ ] En test sammenligner manifestet med parameterne.
- [ ] Av manifestet alene kan du se om en ny `hent` ville gitt en annen verden.

### AP-43 Samlede områder i motoren

**Mål:** En stor verden bygget i ruter skal være et valg, ikke et eget program.

**Størrelse:** Stor. **Status:** Etter [AP-42](#ap-42-hente-og-bygge-hver-for-seg).

**Leveranse**

- Rutebyggingen fra `samlet.py` flyttes til motoren: overlapp, felles terskler, belte langs kysten, demping av topper og gjenopptakelse.
- Motoren velger ruter selv når området er for stort for minnet. I dag stopper den ved 200 millioner kolonner.

**Ferdig når**

- [ ] `samlet.py` finnes ikke lenger.
- [ ] Hele Rognsund er bygget på nytt og sammenlignet med 2.1.0, chunk for chunk.

### AP-44 Landskapsregler som ikke er laget for Finnmark

**Mål:** Regler som er riktige på Stjernøya, skal ikke ødelegge et sted på Østlandet.

**Størrelse:** Stor. **Status:** Etter [AP-43](#ap-43-samlede-områder-i-motoren).

**Grunnlag:** [Målt i laserdata](docs/kilder.md#målt-dagens-regler-andre-steder-i-landet) fra sju steder. Koden fjerner tretopper over 16 m. Det er 0 % på Stjernøya og 39,7 % i Nordmarka. Den setter ingen trær over 420 moh. Et prøvebygg i Bøverdalen ga 0 trær, der koden selv regnet 82,7 % av landet som skog.

**Leveranse**

| Regel i dag | Blir |
|---|---|
| Tretopper over 16 m er målefeil | Verdi per landsdel eller område. Høye topper kontrolleres mot kartlagt skog og kraftledninger |
| Ingen trær over 420 moh. | Tregrensen leses av trehøyden i laserdataene |
| Alle trær er bjørk | Treslag fra [AP-15](#ap-15-skog-myr-og-elver) der det finnes. Ellers en standard i landprofilen |
| Snø bare over 200 m, fjellbiom over 250 m | Verdi per område |
| Alt som er helt flatt, er vann | Kontrolleres mot kartlagt vann. I Grimstad ga regelen 38 vann der N50 har ett |
| Hav utenfor kartkanten | `hav`, `tomt` eller `fortsett terrenget` |
| Havnivået er y 62 eller 44 | Regnes ut fra høyeste punkt og målestokk når det ikke er satt |
| Land er alt over 0,05 m | Terreng under 0 m, målt til −3,5 m i Oslo sentrum, skilles fra sjø med kartlagt kystlinje |

- De fire verdenene får dagens verdier skrevet inn i sine egne filer, og endres ikke.
- Høydene får plass i hele landet: Minecraft tillater [4064 blokker, opp til y 2031](https://minecraft.wiki/w/Dimension_type). Galdhøpiggen er 2469 m og går i 1:1 hvis havnivået senkes.

**Ferdig når**

- [ ] Hver regel har en test med et sted der dagens verdi er feil.
- [ ] Fasiten er uendret for de fire verdenene.

### AP-45 Tre steder som ikke ligner Finnmark

**Mål:** Bevise at det virker, med områder som bare er definert i `verdener/`.

**Størrelse:** Middels. **Status:** Etter [AP-44](#ap-44-landskapsregler-som-ikke-er-laget-for-finnmark).

**Leveranse**

| Sted | Hva det prøver |
|---|---|
| Grimstad, by og skjærgård | Tettbygd kyst, høy skog, liten tidevannsforskjell, detaljert berggrunnskart |
| Bøverdalen i Lom | Innland uten hav, rundt 2000 meters høydeforskjell til Galdhøpiggen, bre, seterhus |
| Oslo, sentrum og Nordmarka | Kommunenummer med null foran, store bygninger, terreng under 0 m, barskog |

- En veiledning i `docs/` for å lage et nytt område, skrevet mens det gjøres.

**Ferdig når**

- [ ] De tre bygges uten endringer i `src/`.
- [ ] Kvalitetsrapporten har de samme målene for dem som for Rognsund.
- [ ] En som ikke har skrevet koden, lager et fjerde område etter veiledningen.

### AP-46 Nettstedet samlet i docs

**Mål:** Forsiden, bildene og kartet ligger under `docs/`, og roten er ryddig.

**Størrelse:** Liten. **Status:** Klar. Eieren må bytte én innstilling på GitHub.

**Grunnlag:** GitHub Pages kan publisere fra roten eller fra `/docs`, [og bare de to](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). I dag brukes roten.

**Leveranse**

- `index.html`, `side/` og `bilder/` flyttes til `docs/`, og kartet til `docs/kart/`.
- Adressen til forsiden er uendret. Den gamle adressen til kartet, `/docs/`, sender videre, også med `#sted`.
- Listen over verdener i kartet lages av `verdener/`.

**Ferdig når**

- [ ] Alle lenker i README, på forsiden og i kartet virker etter byttet.
- [ ] Gamle delte lenker til steder i kartet virker.

## v2.3: Trygt grunnlag

Retter det som er halvferdig, og gjør det tryggere å bygge videre.

### AP-02 Tester for landskap, dyr og avbrutt bygging

**Mål:** Feil i terreng og plassering skal oppdages før en verden publiseres.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- Bekker: ingen renner oppover eller stopper midt i terrenget.
- Bygninger: andel av bygningspunktene i Matrikkelen som har et hus, og hvor langt unna det står.
- Dyr: ingen landdyr står inne i terrenget eller i vann.
- Kaier: avstanden mellom kaia, land og stedet båten stopper.
- Veier: brudd, unaturlig stigning og broer som mangler.
- Vegetasjon: trær i hus, veier og vann.
- Skjøter mellom byggerutene både nord–sør og øst–vest, hver for seg.
- Reisemål: fri plass i de ferdige blokkene, ikke bare i høydelagene.
- Kilder: hvor stor del av verdenen hver kilde dekket, hvor gamle dataene er, og hvor reserven ble brukt.
- Et avbrutt og gjenopptatt bygg gir de samme chunkene som et uavbrutt.

**Ferdig når**

- [ ] Alt utenom gjenopptakelsen står i `docs/kvalitet.md`, med tall. Bygninger måles med treffprosent, avstand, størrelse og retning.
- [ ] Gjenopptakelse er en test som kjører på GitHub.

### AP-03 Automatisk innlasting i Minecraft

**Mål:** Hver endring skal prøves i spillet, ikke bare i testene.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- GitHub Actions bygger en liten prøveverden med dyr og båter og åpner den i de offisielle serverne for 1.21.1 og nyeste støttede versjon.
- Datapakken lastes, og en hval, en rutebåt og en rein flytter seg.

**Ferdig når**

- [ ] Kjøringen feiler ved chunkfeil, eller når en funksjon som skal virke i versjonen, ikke lastes.

### AP-04 Jevn sjøbunn mellom byggerutene

**Mål:** Fjerne trappetrinnene i sjøbunnen utenfor kanten i øst.

**Størrelse:** Liten. **Status:** Klar. **Trenger:** Ny bygging av Rognsund. Tas sammen med neste pakke som krever det.

**Leveranse**

- Avstanden til land beregnes for hele kartet, ikke for hver rute.

**Ferdig når**

- [ ] Høydespranget i skjøtene i sjøbunnen er på nivå med området like ved. I 2.1.0 er det 1,88 blokker mot 0,04.

### AP-05 De tre øyene på nytt

**Mål:** Stjernøya, Seiland og Sørøya skal ha det samme som Rognsund.

**Størrelse:** Middels. **Status:** Klar. **Trenger:** Rundt 25 GB ledig disk til høydedata for Sørøya.

**Leveranse**

- Ny bygging med veier, kaier, breer og bygningstyper.
- Nye kart, bilder og zip-filer.

**Ferdig når**

- [ ] Alle tre åpner uten feil i serverne.
- [ ] Zip-filene i Drive er byttet, og README sier ikke lenger at øyene er eldre.

### AP-06 Prøve i vanlig klient

**Mål:** Se verdenen slik spilleren ser den.

**Størrelse:** Liten. **Status:** Venter på noen som spiller. **Trenger:** En spiller med Minecraft Java.

**Leveranse**

- En sjekkliste: nordlys, midnattssol, lys på båtene, hvalhopp, reisebok, rein i bratt terreng.
- Bildefrekvens ved et oppdrettsanlegg, i Alta og på Seilandsjøkelen.

**Ferdig når**

- [ ] Resultatene står i `docs/kvalitet.md`, og feil er ført opp som egne pakker.

### AP-07 Utgivelser med sjekksum

**Mål:** Én fil per verden, uten manuell flytting.

**Størrelse:** Liten. **Status:** Venter på eier. **Trenger:** Eieren av repoet må opprette utgivelsen.

**Leveranse**

- GitHub Releases med én zip per verden og SHA-256.
- Et skript som lager sjekksummer og utkast til tekst fra denne endringsloggen.

**Ferdig når**

- [ ] Forsiden lenker til siste utgivelse.

## v2.4: Levende fjorder

Mer naturlig bevegelse, og båter du kan reise med.

### AP-08 Passasjer på rutebåtene

**Mål:** Gå om bord i Alta og reise til Kvalfjord.

**Størrelse:** Middels. **Status:** Klar. **Trenger:** En spiller til siste prøve.

**Leveranse**

- Først et forsøk: kan en spiller sitte på en modell som flyttes av datapakken, i begge serverversjonene?
- Hvis ja: på- og avstigning ved kai, og ruteoversikt i reiseboka.

**Ferdig når**

- [ ] En spiller har reist med AltafjordXpressen mellom to kaier uten å falle av.
- [ ] Hvis forsøket feiler, er årsaken dokumentert og ideen flyttet til mod.

### AP-09 Hvaler og ørn med variert adferd

**Mål:** Dyrene skal ikke gjøre det samme i samme takt.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- Knølhval: ulike dykk, halefinne før dypdykk og lengre vandring.
- Spekkhoggere: formasjoner som skifter.
- Havørn: glideflukt, vingeslag, stup og hvile på fjell.

**Ferdig når**

- [ ] To hvaler av samme art følger ikke samme mønster gjennom fem minutter.
- [ ] Delene i hver modell holder sammen i begge serverversjonene.

### AP-10 Oter og fiskestimer

**Mål:** Mer liv i strandsonen og under vann.

**Størrelse:** Liten. **Status:** Etter [AP-02](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging).

**Leveranse**

- Oter som går mellom sjø og land.
- Stimer med art etter dybde og bunn.
- Måker som følger sjarkene.

**Ferdig når**

- [ ] Ingen oter eller fisk står på land der den ikke skal, målt av [AP-02](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging).

### AP-11 Flere fartøy

**Mål:** Trafikk som ligner den virkelige.

**Størrelse:** Liten. **Status:** Klar.

**Leveranse**

- Tankskip og flere fiskebåter med riktige proporsjoner i 1:4.
- Frie båter får svingete turer i stedet for rette strekninger.
- Frakteskipene følger hovedled og biled fra Kystverket.

**Ferdig når**

- [ ] Alle turene går utenom land, kontrollert av `kvalitet.py`.

### AP-12 Historisk skipstrafikk fra AIS

**Mål:** Spille av en virkelig dag på fjorden.

**Størrelse:** Stor. **Status:** Venter på data. **Trenger:** Nedlastede filer fra [Kystverket](https://www.kystverket.no/sjotransport-og-havn/ais/tilgang-pa-ais-data/).

**Leveranse**

- Leser for nedlastede AIS-filer, som gjør spor om til tidsplaner i `ruter.py`.
- Valg i reiseboka mellom rutetrafikk og en historisk dag.

**Ferdig når**

- [ ] Et kjent anløp i Alta skjer til riktig tid og på riktig sted.
- [ ] Vilkårene for dataene er dokumentert, og fartøyene er ikke navngitt uten at det er avklart.

### AP-47 Fiskebåter og fisk på de registrerte plassene

**Mål:** Sjarkene skal fiske der det faktisk fiskes.

**Størrelse:** Middels. **Status:** Klar.

**Grunnlag:** Fiskeridirektoratet har 165 fiskeplasser, 71 gyteområder og 32 låssettingsplasser i de fire kommunene, med åpen lisens. I dag trekkes stedene innenfor sirkler vi har tegnet. Se [docs/kilder.md](docs/kilder.md#åpne-og-nyttige-for-rognsund).

**Leveranse**

- Laget `fiskeplasser` fra Geonorge, med redskap og art der det er oppgitt.
- Sjarker på fiskeplassene, og stimer i gyteområdene. Hvaler og seilbåter trekkes som før.

**Ferdig når**

- [ ] Alle sjarker i Rognsund ligger på en registrert plass, målt av `kvalitet.py`.

## v2.5: Natur og landskap

Virkelige grenser i stedet for tilnærminger. Alt her krever ny bygging, så pakkene samles i ett bygg.

### AP-13 Bergarter fra NGU

**Mål:** Geologiske grenser i stedet for omtrentlige soner.

**Størrelse:** Middels. **Status:** Klar. **Trenger:** Tilgang til `geo.ngu.no` der cachen fylles.

**Grunnlag:** NGU gir berggrunnen som GeoJSON for et utsnitt, uten bestilling og med åpen lisens. Kartet i 1:50 000 har ingen flater ved Lillebukt. Det i 1:250 000 har klinopyroksengabbro der, og skiller kanskje ikke ut de mindre bergartene vi har tegnet selv. Se [docs/kilder.md](docs/kilder.md#målt-hva-de-alternative-kildene-gir).

**Leveranse**

- Kildene `ngu_lokalt` og `ngu_regionalt` i Norgesprofilen. Rekkefølgen er områdets egne soner, så lokalt, så regionalt.
- Tabell fra bergart til blokker, og bergarten som skilt på utvalgte steder.

**Ferdig når**

- [ ] Lillebukt-komplekset, peridotitten ved Bumannsfjorden og gabbroene på Sørøya følger NGUs grenser, eller det står hvorfor de egne sonene er beholdt.

### AP-14 Nyere satellittbilder

**Mål:** Overflaten skal vise landskapet slik det er nå. I dag brukes bilder fra 2016.

**Størrelse:** Middels. **Status:** Klar.

**Grunnlag:** Kartverket har skyfrie bilder av Norge for hvert år. Sommeren 2025 er den nyeste med CC BY 4.0, og 2026 er ikke-kommersiell, se [docs/datasett.md](docs/datasett.md#satellittbildene). EOX har nyere årganger til og med 2024, men de er [ikke-kommersielle og må deles på samme vilkår](https://eox.at/2025/03/sentinel-2-cloudless-2024).

**Leveranse**

- Kartverkets bilde fra 2025 som kilde i Norgesprofilen, med en protokoll som henter GeoTIFF-ruter fra Geonorge. Kan også brukes til dybdemodellen i [AP-16](#ap-16-strand-og-undervannslandskap).
- Sammenligning av gammel og ny overflate for et prøveområde.

**Ferdig når**

- [ ] Vilkårene er avklart og står i README.
- [ ] Prøveområdet har ikke fått mer feilaktig snø eller berg.

### AP-15 Skog, myr og elver

**Mål:** Riktig vegetasjon der satellittbildet er for grovt.

**Størrelse:** Middels. **Status:** Klar. **Trenger:** Tilgang til `kartkatalog.nibio.no` og `nedlasting.nve.no` der cachen fylles, eller filene lagt inn av eieren.

**Grunnlag:** N50 har kartlagte bekker som linjer (`ElvBekk`), 11 205 bare i Alta. De lastes ned i dag, men brukes ikke. SR16 fra NIBIO skiller gran, furu og lauv i ruter på 16 m.

**Leveranse**

- Bekker fra N50. Beregnede bekker bare der kartet mangler dem.
- Treslag fra SR16, så skogen ikke er bjørk overalt.
- AR50 fra NIBIO for skog, myr og jordbruk. AR5 er mer detaljert, men er ikke åpne data.
- ELVIS og breatlaset fra NVE, brukt der N50 mangler noe.
- Lynghei, vierkratt og fjellbjørk i flere høyder.

**Ferdig når**

- [ ] Skoggrensen følger kartet, målt i `kvalitet.py`.
- [ ] Kjente bekker renner i riktig dal.

### AP-16 Strand og undervannslandskap

**Mål:** Kysten er det første du ser fra båten.

**Størrelse:** Middels. **Status:** Klar.

**Grunnlag:** Kartverkets sjøkart har åpne dybder per kommune, i Alta 55 576 punkter med 57 m mellom. EMODnet, som brukes nå, sier land på 4,8 % av dem. Dybder er ikke for navigasjon, og bedre oppløsning enn 50 m er gradert.

**Leveranse**

- Svaberg, rullestein og sandstrand etter helning og bølgeutsatthet.
- Tangbelte og tareskog etter dybde.
- Sjøkart – Dybdedata som første kilde til sjøbunn, og Kartverkets dybdemodell i 50 meter vurdert som den neste. EMODnet fyller hullene.
- Korallrev og skipsvrak der de er registrert, se [docs/kilder.md](docs/kilder.md#åpne-og-nyttige-for-rognsund).

**Ferdig når**

- [ ] Fem kjente strender har riktig type.
- [ ] Bratte fjordkanter er ikke jevnet ut.

### AP-17 Kulturminner i kartet og verdenen

**Mål:** Vise hvor folk har bodd og arbeidet.

**Størrelse:** Liten. **Status:** Klar.

**Leveranse**

- Kulturminner fra Riksantikvaren via Geonorge, som egen kategori i kartet og skilt i verdenen.
- Eldre hus fra SEFRAK, med alder. Registeret har 486 i de fire kommunene, mange med mål, etasjer og takform.

**Ferdig når**

- [ ] Bare minner som er åpne for publikum, vises.

### AP-48 Kraftledninger, fyrlys og sjømerker

**Mål:** Det du ser i horisonten, skal være det som står der.

**Størrelse:** Middels. **Status:** Klar.

**Grunnlag:** NVE har 11 224 master og 1363 luftlinjer i de fire kommunene. Kystverket har fyrlys, staker og bøyer, men på et annet nedlastingssted enn Geonorge. I dag brukes stedsnavnene til å finne fyrlyktene. Se [docs/kilder.md](docs/kilder.md#åpne-og-nyttige-for-rognsund).

**Leveranse**

- Kraftledninger med master, der spenningen gjør dem synlige i 1:4.
- Master og ledninger holdes utenfor når trærne leses av laserdataene.
- Fyrlys, staker og bøyer fra Kystverket, med riktig farge.

**Ferdig når**

- [ ] Det er målt hvor mange trær som egentlig var master.
- [ ] Et kjent fyrlys og en kjent stake har riktig plass og farge.

## v2.6: Årstider

Bygger videre på lysmenyen i reiseboka.

### AP-18 Vinterutgave av Rognsund

**Mål:** Snø etter høyde og frosne vann.

**Størrelse:** Stor. **Status:** Etter [AP-04](#ap-04-jevn-sjøbunn-mellom-byggerutene).

**Leveranse**

- Valg for årstid i byggingen av Rognsund: snødekke etter høyde og helning, is på innsjøer, åpen fjord.
- Dyr etter årstid. Reinen er på vinterbeite.

**Ferdig når**

- [ ] Vinterverdenen har samme terreng og koordinater som sommerverdenen.

### AP-19 Høstutgave

**Mål:** Høstfarger i bjørkeskog og lyng.

**Størrelse:** Middels. **Status:** Etter [AP-18](#ap-18-vinterutgave-av-rognsund).

**Leveranse**

- Egne blokker for løv og lyng om høsten.

**Ferdig når**

- [ ] Samme terreng og koordinater som sommerverdenen.

### AP-20 Tåke, snøstorm og tidevann

**Mål:** Finne ut hva som er mulig uten mod.

**Størrelse:** Stor. **Status:** Ikke avklart.

**Leveranse**

- Et forsøk for hver, med en kort konklusjon.

**Ferdig når**

- [ ] Det er bestemt hva som lages i datapakken, hva som krever ressurspakke eller mod, og hva som droppes.

## v2.7: Kartet

Kartet som egen attraksjon.

### AP-21 Høydeprofil mellom to punkter

**Mål:** Se hvor bratt det er før du går.

**Størrelse:** Liten. **Status:** Klar.

**Leveranse**

- En kompakt høydefil for hver verden.
- Profil i kartet når du måler avstand.

**Ferdig når**

- [ ] Profilen fra Pollen til toppen av Stjernøya treffer høyeste punkt innenfor 10 meter.
- [ ] Høydefilen er under 2 MB per verden.

### AP-22 Vanlig kart og bilder i samme visning

**Mål:** Bytte mellom Minecraft og virkeligheten.

**Størrelse:** Middels. **Status:** Klar. **Trenger:** Bilder fra lokale bidragsytere.

**Leveranse**

- Veksling til vanlig kart på samme utsnitt.
- Bilder knyttet til steder, med kilde og år.

**Ferdig når**

- [ ] Bildene er brukt med tillatelse eller fri lisens.

### AP-49 Reiseplanlegger

**Mål:** Finne veien fra Alta til Pollen med båt.

**Størrelse:** Middels. **Status:** Klar.

**Grunnlag:** Sju ruter har til sammen 14 stopp, og seks av dem deles av flere ruter. Båtene stopper ikke der stedsnavnet står: avstanden er 464 meter i Pollen, 643 på Altneset, 761 i Store Kvalfjord, 1866 i Sør-Tverrfjord og 2449 i Alta.

**Leveranse**

- Kartdataene får tidsplanen for hver rute, og kaia som eget punkt med navn og høyde.
- Søk fra sted til sted i kartet, med overganger, reisetid i spillet og kommando til riktig kai.
- Neste avgang, hvis båtene viser seg å holde samme takt. De beveger seg bare der spillere er i nærheten.

**Ferdig når**

- [ ] Alta til Pollen gir AltafjordXpressen, bytte og Skyssbåt Rognsund, med samme tider som i datapakken.
- [ ] En test regner ut alle reisene mellom de 14 stoppene.

### AP-50 Favoritter og GPX

**Mål:** Ta med egne steder og turer inn i Minecraft.

**Størrelse:** Liten. **Status:** Klar.

**Leveranse**

- Egne merker i kartet, lagret i nettleseren, med eksport og import.
- GPX-spor vises i kartet, og et merke kan lastes ned som GPX.

**Ferdig når**

- [ ] Et spor fra en virkelig tur ligger riktig på kartet i alle fire verdenene.
- [ ] Ingen spor eller merker sendes noe sted.

### AP-51 Fotopunkter med riktig synsretning

**Mål:** Stå der fotografen sto, og se det samme.

**Størrelse:** Middels. **Status:** Venter på bilder. **Trenger:** Bilder med sted, år og fotograf, som kan brukes.

**Leveranse**

- Fotopunkter i mappen til verdenen: posisjon, høyde, retning, år, fotograf, kilde og beskrivelse.
- Teleportering med riktig retning og helning, og bildet i kartet. Henger sammen med [AP-22](#ap-22-vanlig-kart-og-bilder-i-samme-visning), [AP-29](#ap-29-kobling-til-rognsundcom) og [AP-30](#ap-30-en-bygd-før-1944).

**Ferdig når**

- [ ] Fjellprofilen i spillet passer med tre bilder, sett ved siden av hverandre.
- [ ] Alle bildene er brukt med tillatelse eller fri lisens.

### AP-52 Tegn et nytt sted i kartet

**Mål:** Få en ferdig definisjon uten å skrive YAML.

**Størrelse:** Middels. **Status:** Etter [AP-44](#ap-44-landskapsregler-som-ikke-er-laget-for-finnmark).

**Leveranse**

- Et norgeskart der du tegner en sirkel, en boks eller et polygon, og laster ned mappen til `verdener/`.
- Anslag over størrelse, minne og nedlasting før du begynner.

**Ferdig når**

- [ ] Filene fra kartet bygges uten endringer, prøvd i en test for hver form.

## v3.0: Bygdene i 1:1

Detaljerte lokalområder ved siden av oversiktsverdenen.

### AP-23 Pollen i 1:1

**Mål:** Pilot for alle de andre bygdene.

**Størrelse:** Middels. **Status:** Etter [AP-01](#ap-01-parameterne-inn-i-byggemanifestet).

**Leveranse**

- Pollen bygget med `--skala 1`, med veier, kaier, bygningstyper, vinduer og dører.
- Gjerder og steinmurer der de er kartlagt.

**Ferdig når**

- [ ] Husene har riktige mål innenfor én blokk.
- [ ] Noen som er kjent i Pollen, har gått gjennom verdenen.

### AP-24 Reise mellom 1:4 og 1:1

**Mål:** Gå inn i detaljversjonen fra oversiktsverdenen.

**Størrelse:** Middels. **Status:** Etter [AP-23](#ap-23-pollen-i-11).

**Leveranse**

- Detaljområdet som egen dimensjon i Rognsund-verdenen, med datapakke.
- Valg i reiseboka for å gå inn og ut.

**Ferdig når**

- [ ] Turen fram og tilbake virker i 1.21.1 og nyeste versjon.
- [ ] Nedlastingen av Rognsund øker med under 50 MB per bygd.

### AP-25 Resten av bygdene

**Mål:** Store og Lille Kvalfjord, Hakkstabben, Altneset, Olanes, Lillebukt og Alta sentrum.

**Størrelse:** Stor. **Status:** Etter [AP-24](#ap-24-reise-mellom-14-og-11).

**Leveranse**

- Én bygd om gangen, som egne underpakker.

**Ferdig når**

- [ ] Hver bygd oppfyller kravene i [AP-23](#ap-23-pollen-i-11).

### AP-26 Håndlagde bygninger

**Mål:** Steder folk kjenner igjen.

**Størrelse:** Stor. **Status:** Venter på bilder. **Trenger:** Bilder eller tegninger av hver bygning.

**Leveranse**

- Format for modeller med koordinat og retning, og plassering i både 1:4 og 1:1.
- Første modell: Rognsund kirke.
- Deretter Kvalfjord skole, kaiene i Store Kvalfjord, Hakkstabben og Altneset, gruveanlegget i Lillebukt, Nordlyskatedralen, havnene i Alta og Hammerfest, og kjente gårdsbruk.
- Bedre standardbygg: fjærasjå på påler, gårdsbruk og industri.

**Ferdig når**

- [ ] Modellen erstatter det automatiske huset på samme sted.
- [ ] Noen som kjenner bygningen, har godkjent den.

## v3.1: Server og rognsund.com

Fra nedlasting til et sted man kan møtes.

### AP-27 Offentlig server

**Mål:** Besøke Rognsund uten å laste ned noe.

**Størrelse:** Stor. **Status:** Venter på valg. **Trenger:** Valg av drift, kostnad og hvem som har ansvar.

**Leveranse**

- Oppsett for drift, sikkerhetskopi, moderering og beskyttelse mot ødeleggelse.

**Ferdig når**

- [ ] To spillere har reist sammen i en time uten feil.

### AP-28 Direkte skipstrafikk og posisjoner

**Mål:** Se dagens trafikk på fjorden.

**Størrelse:** Stor. **Status:** Venter på valg. **Trenger:** [AP-12](#ap-12-historisk-skipstrafikk-fra-ais) og [AP-27](#ap-27-offentlig-server).

**Leveranse**

- Program ved siden av serveren som henter AIS-posisjoner og flytter båtene.
- Skip og dyr med oppdatert posisjon i kartet.

**Ferdig når**

- [ ] Et skip i kartet ligger under to minutter etter virkeligheten.

### AP-29 Kobling til rognsund.com

**Mål:** Samle stedet, historien og spillet.

**Størrelse:** Middels. **Status:** Venter på valg. **Trenger:** Valg av løsning.

**Leveranse**

- Kart og nedlasting på rognsund.com, og lenker fra reiseboka til stedene der.

**Ferdig når**

- [ ] Det er bestemt hva som ligger hvor, uten to kopier av samme innhold.

## v4.0: Historie og læring

Bygger på dokumenterte kilder. Ingenting skal gjettes.

### AP-30 En bygd før 1944

**Mål:** Vise en bygd slik den var før evakueringen og nedbrenningen.

**Størrelse:** Stor. **Status:** Venter på kilder. **Trenger:** [AP-23](#ap-23-pollen-i-11), og dokumenterte kilder og lokale bidrag.

**Leveranse**

- Kildeliste og kart over hus, naust og kaier for én bygd.
- Verdenen som egen utgave i 1:1.

**Ferdig når**

- [ ] Hvert hus har en kilde, og usikre plasseringer er merket.
- [ ] Lokale bidragsytere har sett gjennom resultatet.

### AP-31 Oppdrag og fortellinger i reiseboka

**Mål:** En grunn til å utforske.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- Beskrivelser av steder, fjell og natur, med kilder.
- Besøkte steder krysses av, og oppdrag låser opp nye.
- Historiske båtruter og fiskeplasser der de er dokumentert.

**Ferdig når**

- [ ] Oppdragene kan fullføres uten andre kommandoer enn reiseboka.

### AP-32 Utgaver for overlevelse og undervisning

**Mål:** Samme landskap, ulik bruk.

**Størrelse:** Stor. **Status:** Venter på valg. **Trenger:** [AP-13](#ap-13-bergarter-fra-ngu) og [AP-31](#ap-31-oppdrag-og-fortellinger-i-reiseboka), og en fagperson for undervisningsdelen.

**Leveranse**

- Overlevelse i nordnorsk kystlandskap: malm, dyr og vær tilpasset stedet.
- Undervisning i geologi, geografi, sjøsamisk kultur og historie.

**Ferdig når**

- [ ] Opplegget er prøvd av en lærer eller elevgruppe.

## Grunnarbeid: Når det trengs

Gir ikke noe synlig alene, og tas når en annen pakke har nytte av det.

### AP-34 Bygge bare det som er endret

**Mål:** En rettelse skal ikke kreve en full bygging på halvannen time.

**Størrelse:** Middels. **Status:** Etter [AP-01](#ap-01-parameterne-inn-i-byggemanifestet).

**Leveranse**

- Hver byggerute får egen hash av konfigurasjonen, rettelsene og delene av [øyeblikksbildet](#byggingen-i-steg) den bruker. Bare ruter med endring bygges på nytt.

**Ferdig når**

- [ ] En ny kai i `rettelser.geojson` gir bare nye regioner i den ruten den ligger i.
- [ ] En ny utgave av kartet for én kommune gir bare nye ruter i den kommunen.

## Ikke planlagt

| Forslag | Hvorfor |
|---|---|
| Hele Altafjorden i 1:1 | Seksten ganger så mange blokker som i dag. Bygdene i 1:1 gir det meste av verdien |
| Troms-siden av Kvænangen | Utenfor området prosjektet handler om |
