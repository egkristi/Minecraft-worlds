# Endringslogg

Alt som er gjort i prosjektet, nyeste øverst. Formatet følger [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Det som skal gjøres, står i [ROADMAP.md](ROADMAP.md), og ideene bak i [IDEAS.md](IDEAS.md).

**Versjonsnummer:** Første tall økes når verdenene ikke lenger passer sammen med eldre utgaver, for eksempel når koordinatene flyttes mye eller en ny verdenstype kommer til. Andre tall økes ved ny funksjonalitet, tredje ved feilretting. Versjonene til og med 2.1.0 er satt i ettertid og har ingen tagger i git.

## [Ikke utgitt]

### Lagt til

- Skogen, fjellet og snøen begynner og slutter der de gjør det på stedet, og ikke der de gjør det i Finnmark. Fjellgrensen leses av satellittbildet, høye trær godtas i skog, og trær kan være gran. Et utsnitt av Bøverdalen i Lom går fra 0 til 74 150 trær. De fire verdenene har sine egne verdier i `verden.yaml` og er uendret. Se `docs/konfigurasjon.md`. (AP-44)
- Tre steder som ikke ligner Finnmark, i `verdener/`: Oslo fra fjorden til Nordmarka, Grimstad med skjærgården, og Bøverdalen i Lom med Galdhøpiggen. De er bygget og kontrollert med samme kode som Rognsund. `docs/nytt-sted.md` viser hvordan du lager et nytt. (AP-45)
- Bygårder i tett by får form og høyde fra laserdataene, med vinduer, bakgårder og takfarge fra satellittbildet. Før ble de til skog: Oslo sentrum hadde 8337 trær mellom og på gårdene. Nå har det 2369, i parkene og alleene, og 99,9 % av de registrerte bygningene har et hus. Er slått av for de fire verdenene. (AP-44)
- Bekkene i nye steder kommer fra N50, og går i rør der de gjør det i virkeligheten. I Oslo er Sognsvannsbekken, Mærradalsbekken og Hoffselva der de skal. Før ble bekker beregnet av terrenget, også gjennom gater og boligstrøk. Kontrollen skiller mellom en bekk som stopper, og en som slutter der kartet sier det. De fire verdenene er uendret. (AP-15)
- Idrettsplasser i N50 er ikke lenger vann. (AP-44)
- Havnivået senkes av seg selv når fjellene trenger det, og innlandet har flatt land utenfor kartet i stedet for hav. Bøverdalen i 1:4 får plass i vanlig byggehøyde, og Galdhøpiggen i 1:1 får plass i utvidet. Kan bestemmes med `minecraft.havniva_y` og `landskap.utenfor`. (AP-44)
- `hent` sier fra når en kommune har land i verdenen uten å stå i `kommuner`. Stjernøya manglet Loppa og Hasvik, og ingen så det før kvalitetskontrollen kom.
- Høydeprofil i nettkartet når du måler avstand: terrenget langs linja, høyeste punkt, hvor mye det går opp og ned, og det bratteste. Høydene er lest av den ferdige verdenen, i 32 m. Fra Pollen til Kjerringa blir toppen 960 m, og N50 sier 959. (AP-21)
- Egne steder og GPX-spor i nettkartet. Trykk på *Lagre stedet*, eller åpne et GPX-spor fra en tur. De har GPS-koordinater, så de vises i alle verdenene, og kan lastes ned som GPX. Alt ligger i nettleseren, og ingenting sendes noe sted. Prøvd med en 3,2 km lang sti på Stjernøya: hele sporet ligger innenfor én blokk fra stien i spillet. (AP-50)
- Reiseplanlegger i nettkartet. Velg et sted, trykk på *Reis herfra* og så dit du skal. Kartet finner den raskeste turen med rutebåtene: gangen til kaia, båtene, byttene, tiden det tar og kommandoen til hver kai. Går det ingen båt, sier det hvor langt det er å gå eller ro. Reiseboka viser båtklokka, og skriver du den i kartet, får du vite når båten går. Tidene er lest av den samme planen som båtene følger, og prøvd mot en følging av alle båtene steg for steg. (AP-49)
- Rutebåtene følger en felles klokke. Båten er der ruteplanen sier når du kommer, også når ingen har vært der på lenge. Før sto den stille der den sist var lastet inn, så en båt kunne være borte fra ruta i timevis. Prøvd i begge serverne. (AP-08)
- Rutebåtene legger til ved kaia. De går rett inn det siste stykket, ligger stille, og rygger ut igjen. Finnes det ingen kai i N50 innen 600 m, går de inn til stranda. Før hadde 7 av 22 stopp i Rognsund en kai innen 50 m, og båten lå opptil 720 m fra land. To ruter ligger aldri på samme sted. (AP-08)
- Forsøk: du kan gå om bord i en rutebåt og sitte på dekket. Stå ved kaia når båten ligger der, og trykk på *Gå om bord* i reiseboka. Trykk Shift for å gå av. En passasjer følger med i begge serverne, men ingen har prøvd det som spiller ennå. (AP-08)
- Reiseboka har en side for rutebåtene. Stå ved et stopp og trykk på *Neste båt herfra*, så ser du hvor mange minutter det er til neste avgang i hver retning. (AP-08)
- Nettkartet har et lag med avvikene: hver bekk som stopper, hvert vann som ikke er i kartet, hus som mangler eller har feil størrelse, brudd på veier og stier, og kaier og stopp uten land eller kai. Du får kommandoen dit, og kan melde feil fra samme sted. `kontroller` skriver filen, og antallet er det samme som i rapporten. (AP-54)
- Områder noen har gått over for hånd, kan legges i en fil i mappen til verdenen, `kontrollert`. De vises i det samme laget. (AP-54)
- `kontroller` måler alle verdener, ikke bare en ramme. Hver har sin rapport i `docs/kvalitet/`. `alt` kontrollerer også øyer og kommuner før de pakkes.
- `kontroller` finner regionfiler som mangler, er endret eller ikke skulle vært der. `verden.json` har en liste over filene, med et avtrykk av innholdet i hver. Båtruter som står i oppsettet, men ikke ble bygget, stopper også en publisering.
- Søket i nettkartet finner båtruter, oppdrettsanlegg, dyr og båter. Anlegg finnes også på lokalitetsnummeret. Oppdrettsanleggene har et eget lag.
- Lenker til oppdrettsanlegg og rutebåter bruker lokalitetsnummeret og navnet på ruta, så de virker også når en ny utgave flytter dem.
- En verden som er for stor for minnet, deles i ruter av seg selv. Mindre verdener kan deles med `bygging.ruter`, så de kan bygges på en maskin med lite minne. (AP-43)
- Alle steder kan ha dyr, båter, reisebok og nettkart, ikke bare en ramme. (AP-43)
- `--dem`, `--ortofoto`, `--spawn` og `--saves` virker også for Rognsund. (AP-43)
- Hver endring prøves i de offisielle Minecraft-serverne for 1.21.1 og 26.4.1. GitHub bygger en liten verden, laster alle chunkene, sammenligner 200 blokker, og følger en hval, en rutebåt og en rein. Se `docs/spillprove.md`. (AP-03)
- Kartlaget `grunnflater`: omrisset av store bygninger, fra N50.
- `kontroller` leser alle de ferdige blokkene, og måler bekker, vann, bygninger, veier, broer, trær, dyr, kaier, reisemål, skjøter i begge retninger, og hvor mye hver kilde dekket. Dyr eller reisemål inne i en blokk, og ødelagte regionfiler, stopper en publisering. Rognsund tar rundt 11 minutter med to prosesser. (AP-02)
- `verden.json` viser nøyaktig hva verdenen er bygget av: konfigurasjonen, filene, koden og kartdataene fra hver kilde med dato. `hent` sier fra når en ferdig verden er bygget av eldre kartdata. Eldre verdener virker som før. (AP-01)
- En test av en verden i fire ruter, der byggingen avbrytes og fortsetter. Resultatet er likt et uavbrutt bygg. (AP-02)
- `bygg --siste` bruker de samme kartdataene som forrige bygg, også etter en ny `hent`. (AP-42)
- `alt` henter, bygger, kontrollerer og pakker en verden. (AP-42)
- Kildene har en frist, `kontroller_etter_dager`. Etter den spørres kilden om noe er endret, uten å laste det ned: med datoen i hovedfeeden til Geonorge, `ETag`, én byte av filen, eller et lite vindu av høydene. Utsnittet ved Pollen, på 502 MB, ble kontrollert med 6,6 MB. (AP-41)
- `rydd` viser og sletter det i cachen som ingen verden bruker. (AP-41)
- Kommandoen `hent`, som henter kartdataene en verden trenger og ser etter endringer hos kildene. `--plan` viser hva som ville blitt hentet, og hvor mange megabyte. `--oppdater` ser etter endringer nå. Se `docs/kartdata.md`. (AP-41)
- `--overskriv` erstatter et eldre bygg av samme verden. Uten den blir det liggende. Kan også settes med `bygging.overskriv` i `configuration.yaml`.
- `docs/bedrock.md`: hvordan en verden gjøres om til Minecraft Bedrock med Chunker, hva som blir med, og målinger for Stjernøya og Rognsund.
- Kilden `turruter`, merkede fotruter fra Turrutebasen. Velges med `lag: {stier: [turruter, n50]}`.
- `docs/datasett.md`: hele Geonorge gått gjennom, med de 71 datasettene som kan brukes i en verden, lisensen deres og hvor de hentes.
- Protokollen `arcgis`, som henter objekter fra ArcGIS-tjenester. Se `docs/lag.md`.
- Oppdrettsanleggene i Rognsund ligger der de er, etter Akvakulturregisteret og anleggssertifikatene fra Fiskeridirektoratet: 52 anlegg med 553 merder og 49 fôrflåter. Før var de plassert på måfå. Godkjente lokaliteter som ikke er i bruk, er utelatt. Målingene står i `docs/kilder.md`. Gjelder verdener bygget etter 2.1.0.
- Pakkene AP-47 til AP-52 i `ROADMAP.md`, flere kontroller i AP-02, og en liste over åpne kilder som er nyttige for Rognsund i `docs/kilder.md`, med tall for dem som kunne nås.
- Én bryter, `paakrevd` i `tests/data/testgrunnlag.json`, som gjør testene for Pollen obligatoriske på GitHub når utgivelsen med testgrunnlaget finnes. (AP-36)
- Hvert kartlag har en liste over kilder i `kilder.yaml`. Den første som dekker stedet, brukes, og de neste fyller hull. En verden kan ha egne kilder, også egne GeoTIFF-filer. Et nytt datasett på en kjent protokoll trenger bare en oppføring og en tabell. Se `docs/lag.md`. (AP-40)
- Kilder med lisenser som ikke er godtatt, blir avvist. Bilder fra 2024 velges med `--bilde satellitt_2024 --tillat-lisens CC-BY-NC-SA-4.0`. (AP-40)
- Loggen viser objekttyper som lastes ned uten å bli brukt. (AP-40)
- Fasit: et avtrykk av innholdet i hver chunk, som sier hvilke blokker som er ulike og hvor. Dekker en oppdiktet øy, Pollen i 1:4 og 1:1, og to byggeruter av Rognsund med dyr og båter. Se `docs/fasit.md`. (AP-36)
- Låste versjoner av bibliotekene i `uv.lock`, og prøvebygg av enkelte byggeruter av Rognsund med `--bare-ruter`. (AP-36)
- `configuration.yaml` med felles valg, og `kilder.yaml` med adresser, datasett og lisens for de norske kartkildene. Feil oppdages før noe lastes ned, og meldingen sier fil, linje og hva som er ventet. Se `docs/konfigurasjon.md`. (AP-38)
- `minecraft-worlds vis <verden>` viser hver verdi og hvor den kom fra. (AP-38)
- Et nytt sted er en mappe i `verdener/`, uten kode. Det kan være en øy, en radius, en boks, et polygon, kommuner eller en ramme, og `minecraft-worlds ny <navn>` lager mappen. Prøvd i Grimstad. (AP-39)
- Kommunene i et utsnitt slås opp hos Kartverket når de ikke er oppgitt. (AP-39)
- Verdener kan arve innstillinger, geologi, funn og rettelser fra hverandre. (AP-38, AP-39)
- Kommandoen `minecraft-worlds` med `bygg`, `kart`, `gps`, `pakk`, `kontroller` og `fasit`. (AP-37)
- pytest, Ruff og typesjekk på GitHub. Tester som spør ekte karttjenester, er merket og kjøres ikke som standard. (AP-37)
- `docs/kilder.md`: vilkår, oppløsning og oppførsel for de norske kartkildene, med målinger.
- `AGENTS.md`: instruksjoner for KI-agenter.
- Lisenser: Apache-2.0 for koden, og CC BY 4.0 for de publiserte verdenene, kartene og bildene. `NOTICE` sier hvem som skal krediteres, og nye verdener har lisensen i `KILDER.txt`.

### Endret

- Alle fire verdenene er bygget på nytt og lagt på Google Drive 26. desember 2026, og er åpnet i serverne for 1.21.1 og 26.4.1. Koordinatene er de samme.
  - Vann og tjern er hele på Stjernøya, Seiland og Sørøya. Vann som ikke finnes i kartet, gikk fra 9 til 1 på Seiland og fra 12 til 1 på Sørøya.
  - Rognsund har 45 oppdrettsanlegg med 482 merder. De sju som er borte, ligger ved land i Troms som ikke er bygget. Verdenen tar 8 GB på disken, og er 639 MB å laste ned.
- Forsiden, bildene og kartet ligger samlet under `docs/`. Adressene er de samme, og lenker folk har delt til steder i kartet, virker fortsatt. Menyen i kartet lages av verdenene som har kart, og viser hvor store de er. (AP-46)
- `minecraft-worlds kart <verden>` leser regionfilene til den ferdige verdenen, og virker for alle steder. Før gjaldt den bare øyer, og tok høydene fra kartdataene. Kartbildet finner den selv, eller det oppgis med `--bilde`.
- **Ett program bygger alle verdenene.** En øy, en kommune og flere øyer i en ramme bygges av `bygger.py`. Før var det to programmer, og bare det ene kunne bygge i ruter eller sette ut dyr og båter. Pollen, den oppdiktede øya og de to byggerutene av Rognsund er uendret, kontrollert mot fasitene. (AP-43)
- Hvor mye fjelltopper dempes, står i `verden.yaml` med `landskap.demp_topper`. Før var det fast i koden og gjaldt bare Rognsund. (AP-43)
- `bygging.fro` gjelder også verdener som bygges i ruter. (AP-43)
- Kvalitetskontrollen regner ikke lenger små tjern som bekker som stopper, og et vann på tvers av to regioner er ett vann. I et utsnitt på 38 km² var alle de 15 vannløpene som gjensto, tjern.
- **Nye utgaver av Stjernøya, Seiland og Sørøya på Google Drive og i nettkartet, 25. desember 2026.** De har nå det samme som Rognsund: veier, stier, kaier, breer og bygningstyper fra Kartverket, og rettelsene i AP-53. Koordinatene er som før. Hus står der bygningene er registrert. På Stjernøya var 378 av de 449 gamle husene mer enn 200 m fra nærmeste bygning, trolig store steiner i laserdataene. Nå er det 148 hus, og 1 av 140 registrerte bygninger mangler. Hver øy har en [kvalitetsrapport](docs/kvalitet/), og er prøvd i serverne for 1.21.1 og 26.4.1. (AP-05)
- **Ny utgave av Rognsund på Google Drive og i nettkartet, 25. desember 2026.** Den har rettelsene i AP-53: Bekkene når havet, veiene og stiene er hele, og Melkøya, Leirvika og Alta sentrum er ikke lenger vann. Bekker som stopper, gikk fra 24,1 til 0,2 %, og brudd på stiene fra 7009 til 62. Sjøbunnen er jevn, og 14 vann er ukjente for N50, mot 188 før. Rutebåtene følger klokka og legger til ved kaia, og du kan prøve å gå om bord. Oppdrettsanleggene ligger der de er registrert. Koordinatene er som i utgaven fra 23. desember. Se [kvalitetsrapporten](docs/kvalitet/rognsund.md). Prøvd i serverne for 1.21.1 og 26.4.1. (AP-05)
- `kontroller` måler avstanden til land fra kystlinja. Før ble kartkanten også regnet som land.
- **Kjør `hent` før `bygg`.** `bygg` leser bare kartdataene `hent` har lagret, og bruker aldri nettet. Mangler noe, stopper den og viser kommandoen som trengs. Samme kartdata og samme kode gir da samme verden. (AP-42)
- Tjenester som ber om lengre ventetid med `Retry-After`, får det. (AP-41)
- Alle verdenene deler én cache. Filene ligger etter sjekksum, og et register sier hvor de kom fra. En eldre cache tas inn av seg selv uten ny nedlasting. Verdenene er uendret, kontrollert mot fasiten. (AP-41)
- Hvaler og båter holder seg unna oppdrettsanleggene, så de fleste har fått nye steder i neste bygg av Rognsund. Fasiten for de to byggerutene er oppdatert for dyr og båter. Terrenget er likt.
- De 2402 stedene i kartene over Stjernøya, Seiland og Sørøya har stedsnummer, så lenker til dem ikke avhenger av koordinatene. Alt annet i kartdataene er likt.
- Kvalitetskontrollen følger båtene i rute gjennom hele runden, med hele skroget, slik den ferdige datapakken flytter dem. Før så den bare på punkter med opptil 1,8 km mellom, og meldte at alle rutene gikk over sjø. Rapporten for den publiserte Rognsund-verdenen er målt på nytt.
- `KILDER.txt` og `verden.json` lages av kildene som faktisk ga data, og sier fra når en lisens har vilkår som følger med. Fasiten er oppdatert for disse to filene. Alt annet i verdenene er likt. (AP-40)
- Stedsnavn og kommunegrenser hentes fra `api.kartverket.no`, som Kartverket har anbefalt siden 2023. (AP-40)
- Svarer ikke én av tjenestene, erstattes bare lagene den gir. Før ble alt kartgrunnlaget byttet med OpenStreetMap. (AP-40)
- `--dem` legges oppå den nasjonale høydemodellen, så trærne og husene blir med. Før erstattet den alt. `--bildelag` er byttet med `--bilde`. (AP-40)
- Stjernøya, Seiland, Sørøya og Rognsund ligger i `verdener/`, med uendrede verdier. Bergartssoner og funn er GeoJSON, og dyr, båter, ruter, reisemål og tekster for Rognsund er YAML. Egne rettelser er flyttet fra `rettelser/` til mappen til verdenen. Ingen steder nevnes lenger i koden. (AP-39)
- Et flagg som ikke gjelder for verdenen, stopper byggingen. Før ble `--bare-ruter` avvist for øyene, men uten forklaring. (AP-39)
- `minecraft-worlds kontroller` må få navnet på verdenen. (AP-39)
- Satellittbildet og kvalitetskontrollen for Rognsund trenger mindre minne. Kontrollen bruker 3 GB, mot over 6 før.
- Koden ligger i `src/minecraft_worlds/`. `bygg_oy.py` er delt i moduler for terreng, vann, geologi, vegetasjon, bygninger, veier, kilder og Minecraft-formatet. Ingen modul endrer globale variabler, så to områder kan bygges i samme prosess. (AP-37)
- numpy regner likt på alle prosessorer. Før kunne to maskiner få noen få ulike steinblokker av de samme dataene. (AP-36)
- Høyst tre samtidige spørringer til samme tjener. Satellittbildene ble før hentet med fire. (AP-38)
- Nedlastingen hos Geonorge oppgir hvem som spør, som de andre kildene. (AP-37)
- Python 3.12 eller nyere kreves, og `uv sync` erstatter `pip install`.
- Ideer, planer og historikk er delt i `IDEAS.md`, `ROADMAP.md` og `CHANGELOG.md`.
- Veikartet begynner med å skille kode, landprofil og områder. Versjonene etter er flyttet ett hakk, og AP-33 og AP-35 er delt i nye pakker.

### Rettet

**Det kvalitetskontrollen fant i Rognsund, er rettet i koden (AP-53).** Målt i 126 km² ved Hammerfest, Alta og Store Kvalfjord på Stjernøya, med de samme kartdataene og den samme kontrollen:

| | Før | Etter |
|---|---|---|
| Bekker som ikke når havet | 40,6 % av 53 km | 0,0 % av 49 km |
| Bekker som må oppover | 19,6 % | 0,0 % |
| Bilveier brutt av bekker | 795 steder på 267 km | 6 |
| Bilveier brutt av hus | 238 steder | 0 |
| Stier brutt av trær | 634 steder på 102 km | 0 |
| Hus med vann på alle kanter | 106 | 0 |
| Vann over 5000 m² som ikke er i N50 | 51, på 83 hektar | 7, på 8 hektar. Ingen dekker hus eller vei |
| Store bygninger med riktig størrelse | 11 % av 233 | 92 % |
| Løv i stedet for bakke | 1,3 % av landet | 0 |

Også prøvd i 4 km² av Grimstad, som ikke ligner Finnmark: 0,07 km² falske vann i byen er borte, og tjernet som finnes, står.

- `minecraft-worlds pakk --help` viser hva kommandoen kan. Før stoppet den med en feil.
- Stjernøya manglet kartdata for Loppa og Hasvik, for bare Alta sto i oppsettet. Nå har vestsiden 18 hus til, veiene og stiene sine, og 30 vann på til sammen 0,99 km² finnes i kartet. Funnet av kvalitetskontrollen, som nå også måler øyene.
- En kai, molo eller bro ved land som ikke er bygget, sto alene ute i havet. Ved Stjernøya var det en kai 3,6 km fra land.
- Antall hus i `verden.json` og kvalitetsrapporten er de som er bygget. Før ble også hus på land utenfor verdenen talt med: 701 for Stjernøya, som har 148.
- Nettkartet viste steder som ikke er i verdenen, for eksempel Øksfjord kirke midt i sjøen ved Stjernøya. Nå er et sted med bare når landet det hører til, er bygget. 83 av 359 steder er borte fra kartet over Stjernøya, 465 av 912 fra Seiland, 227 av 1131 fra Sørøya og 1000 av 4567 fra Rognsund. Finnes stedet i en av de andre verdenene, viser kartet veien dit.
- En lenke til et dyr, en båt eller et anlegg som ikke finnes i den nye utgaven, ga et punkt i høyde 318. Nå går den dit det er flyttet, eller sier at det er borte.
- Stoppet i Sør-Tverrfjord lå 1,9 km ute i fjorden, og det i Øksfjord 0,8 km fra ferjekaia. Begge har nå koordinatene til kaia i stedsnavnregisteret.
- Båtene hadde dobbelt så stort skrog i ruteplanen og kontrollen som i spillet. En hurtigbåt er 36 × 16 meter, men ble regnet som 72 × 33.
- Oppdrettsanlegg er bare med når landet ved siden av er det. Sju anlegg i Kvænangen lå i åpen sjø i Rognsund, for Troms er ikke bygget. Nå er det 45 anlegg.
- Kartlagte vann er hele. Der laserdataene heller svakt i vannet, lå det flekker av berg midt uti: 4,0 av 254 hektar vann i Grimstad og 2,3 av 59 i Bøverdalen. Nå er det 0,3 og 0,7. Skjær stikker fortsatt opp. (AP-45)
- I Rognsund manglet kartdata for Kvænangen i kanten mot Troms, der landet tones ut over 1,2 km. Nå er 138 vann, 2,6 km² bre, mest Langfjordjøkelen, 10 km² skog og 19 km vei og sti med. Funnet av den nye advarselen i `hent`, som nå bare ser på land innenfor verdenen.
- Flate jorder, myrer og skogsletter er ikke lenger vann. I Rognsund var 124 «vann» på til sammen 1,7 km² ukjente for N50, og nesten alle lå der N50 har dyrket mark, myr eller skog. Nå er det 14, på til sammen 0,15 km². Et vann som er større enn 5000 m² og ikke er i N50, godtas nå bare når bildet er mørkt som et vann, og kartet ikke sier noe annet.
- Sjøbunnen er den samme i to byggeruter ved siden av hverandre. Der innlandet er kuttet bort, fant hver rute dybden i den sjøen som var nærmest i sin egen fil, og bunnen fikk et trinn i skjøten. Nå leser alle rutene dybdene for hele verdenen, og en rute uten land bygges når den har målte dybder. Før ble en slik rute flat og 40 blokker dyp, og bunnen hoppet 1,15 blokker i snitt i skjøtene. Nå er det 0,04, som like ved. (AP-04)
- Verdener med økt byggehøyde, som alle i 1:1, åpnet ikke i de nyeste versjonene av Minecraft. Nå er dimensjonen beskrevet slik både 1.21.1 og 26.4.1 vil ha den. Prøvd i begge serverne.
- En verden i ruter fikk utvidet byggehøyde når toppen var nær grensen, også når den fikk plass. Den åpnet da ikke i de nyeste versjonene. Det gjaldt Seiland, og ble oppdaget før den ble lagt ut.
- Et reisemål i en region som manglet, sto som «fri plass» i kvalitetsrapporten. Nå står det at det ikke kunne måles, og publiseringen stoppes.
- En båtrute på et sted uten rutelinjer i kartet stoppet byggingen. Nå går den rett mellom stoppene, utenom land.
- Trær står ikke lenger på stier, og løv erstatter ikke bakken ved siden av treet. Over stier og veier henger løvet så høyt at det er plass til å gå under.
- Hus står ikke lenger på veier eller i bekker. De flyttes så lite som mulig, og ikke mer enn 8 m. Er det ikke plass, går veien foran, og huset mister de rutene.
- Veier og stier går over bekkene. Før stoppet veien på den ene siden og fortsatte på den andre. Nå har den et dekke i samme høyde, og vannet renner under, som i en stikkrenne.
- Bekkene når fram. Før ble en beregnet bekk kuttet 60 m fra elva i kartet, og noen stoppet på stranda. Nå går den helt inn i elva, vannet eller havet, og fortsetter der elva i kartet slutter. Den følger det laveste terrenget, og graver seg gjennom veifyllinger på inntil 6 m, så vannet ikke renner oppover.
- Store bygninger har riktig form, størrelse og retning. Taket på en hall eller et kjøpesenter ble ikke funnet i laserdataene, og bygget ble en liten boks. Nå brukes grunnflaten i N50 når de målte takene dekker mindre enn 60 % av den. Bygninger over 700 m² har flatt tak.
- Flate tomter i byer og havner er ikke lenger vann. Før ble store bygninger, kaier og industriområder tatt for innsjøer, for eksempel hele Melkøya. Et flatt område er ikke vann når noe høyt står på det, eller når det ligger inntil hus og vei uten at kartet har vann der.
- Sauer, kaniner, rein og sel står på bakken i de ferdige blokkene. Før sto 108 av 383 inne i en blokk, i lufta eller over vann, for plasseringen brukte høyder i halv oppløsning. Tre laks sto i sjøbunnen.
- Et bygg i ruter som ble avbrutt og gjenopptatt, mistet krediteringen av kildene de ferdige rutene var laget av. `KILDER.txt` og `verden.json` nevner nå alle.
- Et ugyldig `--utsnitt` ga en feil som ikke sa hva som var galt. Nå står det hvordan det skal skrives.
- Var OpenStreetMap eneste kilde til et lag og ikke svarte, manglet laget uten at det sto i loggen. (AP-41)
- Forslag fra kartet fulgte med til en annen verden når man byttet. Nå har hver verden sin egen liste, der forslag kan fjernes.
- «En kai mangler», «En vei mangler» og «Noe annet» i kartet ga GeoJSON som ikke kunne bygges. Kaier og veier tegnes nå som linjer, og resten sendes som en observasjon i vanlig tekst. Se `docs/rettelser.md`.
- Delte lenker i kartet ga høyde 318 for steder på øyene, og for dyr og båter i Rognsund. Nå kommer navnet, høyden og utsiktspunktet tilbake, også fra gamle lenker.
- Skyssbåt Rognsund gikk over et nes mellom Pollen og Altneset i 102 av 10 484 steg, 606 meter til sammen. Hjørnene i en rute rundes nå bare av der hele kuttet har farbart vann. 
- Et nytt bygg av Rognsund slettet det forrige, selv om README lover det motsatte. Nå blir det liggende som `Rognsund_1-4_gammel_<tid>`, som for øyene. Vil du heller erstatte det, bruker du `--overskriv`.
- En avbrutt bygging av en stor verden fortsatte på det som var ferdig, også når bergartssonene eller havnivået var endret. (AP-39)
- Rognsund kunne bygges med felles terskler regnet ut på en annen måte enn resten, fordi cachen ikke visste hvilken versjon av numpy som ble brukt. (AP-38)
- Testen som skulle være uten nett, lastet ned kart over Alta fra Kartverket hver gang den ble kjørt på GitHub. Nå er nettet sperret i testene. (AP-36)
- Øyer med veier fra Kartverket ble kreditert OpenStreetMap i `KILDER.txt`. Ingen publisert verden er berørt.
- Krediteringen av Sentinel-2 cloudless sier 2016 og 2017, slik EOX ber om.
- En verden som deles i flere zip-filer, tar ikke lenger nesten tre ganger så mye plass på disken som den skal. Den første utgaven av Rognsund i to deler var pakket slik. Alle zip-filer leses nå tilbake og kontrolleres.
- Navnet på et stort vann er med i kartet på nett også når det er langt fra navnet til land. Storvannet på Seiland manglet.

## [2.1.0] – 23. desember 2026

Rognsund-verdenen ut til fylkesgrensen, med veier, virkelige båtruter og egen forside. **Koordinatene er flyttet siden 2.0.0**, så den gamle `Rognsund_1-4` må slettes før den nye pakkes ut.

### Lagt til

- Hele Loppa kommune, ut til Brynnilen og grensen mot Troms, og Altafjorden forbi Kåfjord. Verdenen er 27 648 × 27 136 blokker. ([152d573])
- Veier, broer, stier, kaier, moloer, rullebaner, breer, myr, dyrket mark og store elver fra N50 og NVDB, og bygningstyper fra Matrikkelen. Naust, hytter, gammer, fjøs og kirker har egen utforming. ([8dd8f0d])
- Rutebåter langs rutelinjene i N50: AltafjordXpressen, Skyssbåt Rognsund, VargsundXpressen, Øksfjord–Hasvik, Øksfjord–Bergsfjord, Loppa og kystskipet. De legger til ved kai, svinger gradvis og har lys. ([e3dd719])
- Nise, sel og måker. Rein som går og beiter. ([e3dd719])
- Side i reiseboka for midnattssol, mørketid, nordlys og uvær. ([e3dd719])
- Kartet: søk på GPS og blokk, lenke til sted, filter, avstandsmåling, båtruter, vanlig kart og melding av feil som GeoJSON. ([01ee6cf])
- Forside på nett med panorama, nedlasting, dyreliv og et terrengsnitt fra verdenen. ([c1d229b])
- Kvalitetsrapport som måler høyder og kystlinje mot N50. ([eec2fb2])
- Én vanlig zip per verden, lest tilbake og sammenlignet chunk for chunk. ([703c0a5])
- Tester for pakking, båtruter, reisemål og bygningstyper. ([703c0a5])

### Endret

- Rognsund bygges i egen mappe og bytter plass med den forrige når alt er ferdig. Byggingen fortsetter bare når koden og kartutsnittet er de samme. ([152d573])
- Små deler av modellene tegnes bare på kort avstand, og en oppdrettsmerd er 24 enheter i stedet for 60. ([e3dd719])
- Byggemanifestet dekker alle kildefilene, ikke bare `bygg_oy.py`. Parameterne mangler fortsatt, se AP-01. ([8dd8f0d])

### Rettet

- Reiseboka sendte deg til feil Kvalfjord, 55 km unna. Reisemål bruker nå Kartverkets stedsnummer, og byggingen stopper hvis et sted mangler. ([e3dd719])
- Teleportering fra kartet til rein endte inne i fjellet. ([e3dd719])
- Rettelser i GeoJSON kom ikke med i Rognsund-verdenen. ([152d573])
- Kartet beholdt gammel teleportkommando når du byttet verden. ([01ee6cf])
- Stedsnavn over 500 treff i ett område ble ikke hentet. ([8dd8f0d])
- Antall trær i Rognsund var antall stammeblokker. ([152d573])
- Reinen klatrer ikke i trærne, og båtrutene unngår stengte havnebasseng. ([e350a65])

### Kjente mangler

- Sjøbunnen har trappetrinn i øst, utenfor kanten der innlandet er kuttet bort. Rettet i AP-04.
- Stjernøya, Seiland og Sørøya som egne verdener var ikke bygget på nytt. Det ble gjort i AP-05.
- Verdenen er prøvd i serverne for 1.21.1 og 26.4.1, men ikke i en vanlig klient. Se [AP-06](ROADMAP.md#ap-06-prøve-i-vanlig-klient).

## [2.0.0] – 22. desember 2026

Alle tre øyene i én verden.

### Lagt til

- Rognsund-verdenen: Stjernøya, Seiland og Sørøya med Rognsundet, Sørøysundet, Altafjorden og fastlandet rundt, bygget i ruter med felles terskler. ([9fb2f73])
- Hvaler, båter, ørn, rein, oppdrettsanlegg og reisebok, uten mods. ([de0e57b])
- Rognsund i det interaktive kartet, med panorama og ikon. ([b3ff3ad], [035b55b])
- LZ4 i pakkene, som gir en tredel av plassen på disken, og færre deler. ([6ae690b], [35278fd])

### Rettet

- Ødelagte svar fra høydetjenesten oppdages og lagres ikke. ([47e31d7])

## [1.1.0] – 22. desember 2026

Sørøya, interaktivt kart og sju feilrettinger fra den første gjennomgangen.

### Lagt til

- Sørøya, med bånd av bergarter og mineralfunn. ([e7c5fbe])
- Sammenhengende berg, lagdelte fjellvegger og ur under stupene. ([c9a3ffd])
- Røde naust ved sjøen, egne farger for store bygg, og vinduer i 1:1. ([6a09585])
- Egne rettelser fra GeoJSON. ([6f92ba1])
- Byggemanifest i verdenen, og `gps.py` for å regne mellom GPS og Minecraft. ([45a606d])
- Interaktivt kart med søk på norsk og samisk, og teleportkommando. ([9f0153c])
- Støtte for å bygge store verdener i ruter. ([7647de6])
- Pakking med 7z, som ga mye mindre nedlastinger. ([a6adb0c])
- Raske tester og automatisk testing på GitHub. ([7b337d3])

### Rettet

- Snø forsvant i snørike utsnitt. ([81a37a3])
- Små holmer falt ut av avstandsberegningen på store kart. ([bbe9059])
- Hus fra OpenStreetMap ble erstattet av beregnede tak. ([0ef1b22])
- Én kartlagt bekk slo av beregningen av alle de andre. ([b8203ca])
- Et nytt bygg slettet en ferdig verden, og parallelle bygg ødela for hverandre. ([dd07949])
- Gzip-pakkede chunker ble ødelagt av pakkeverktøyet. ([647ff46])

## [1.0.0] – 22. desember 2026

### Lagt til

- Generator for norske øyer i 1:4, med terreng, trær, hus, vann, bekker, sjøbunn og stedsskilt fra åpne kartdata.
- Stjernøya og Seiland. ([dbcf00f])

[01ee6cf]: https://github.com/egkristi/Minecraft-worlds/commit/01ee6cf
[035b55b]: https://github.com/egkristi/Minecraft-worlds/commit/035b55b
[0ef1b22]: https://github.com/egkristi/Minecraft-worlds/commit/0ef1b22
[152d573]: https://github.com/egkristi/Minecraft-worlds/commit/152d573
[35278fd]: https://github.com/egkristi/Minecraft-worlds/commit/35278fd
[45a606d]: https://github.com/egkristi/Minecraft-worlds/commit/45a606d
[47e31d7]: https://github.com/egkristi/Minecraft-worlds/commit/47e31d7
[647ff46]: https://github.com/egkristi/Minecraft-worlds/commit/647ff46
[6a09585]: https://github.com/egkristi/Minecraft-worlds/commit/6a09585
[6ae690b]: https://github.com/egkristi/Minecraft-worlds/commit/6ae690b
[6f92ba1]: https://github.com/egkristi/Minecraft-worlds/commit/6f92ba1
[703c0a5]: https://github.com/egkristi/Minecraft-worlds/commit/703c0a5
[7647de6]: https://github.com/egkristi/Minecraft-worlds/commit/7647de6
[7b337d3]: https://github.com/egkristi/Minecraft-worlds/commit/7b337d3
[81a37a3]: https://github.com/egkristi/Minecraft-worlds/commit/81a37a3
[8dd8f0d]: https://github.com/egkristi/Minecraft-worlds/commit/8dd8f0d
[9f0153c]: https://github.com/egkristi/Minecraft-worlds/commit/9f0153c
[9fb2f73]: https://github.com/egkristi/Minecraft-worlds/commit/9fb2f73
[a6adb0c]: https://github.com/egkristi/Minecraft-worlds/commit/a6adb0c
[b3ff3ad]: https://github.com/egkristi/Minecraft-worlds/commit/b3ff3ad
[b8203ca]: https://github.com/egkristi/Minecraft-worlds/commit/b8203ca
[bbe9059]: https://github.com/egkristi/Minecraft-worlds/commit/bbe9059
[c1d229b]: https://github.com/egkristi/Minecraft-worlds/commit/c1d229b
[c9a3ffd]: https://github.com/egkristi/Minecraft-worlds/commit/c9a3ffd
[dbcf00f]: https://github.com/egkristi/Minecraft-worlds/commit/dbcf00f
[dd07949]: https://github.com/egkristi/Minecraft-worlds/commit/dd07949
[de0e57b]: https://github.com/egkristi/Minecraft-worlds/commit/de0e57b
[e350a65]: https://github.com/egkristi/Minecraft-worlds/commit/e350a65
[e3dd719]: https://github.com/egkristi/Minecraft-worlds/commit/e3dd719
[e7c5fbe]: https://github.com/egkristi/Minecraft-worlds/commit/e7c5fbe
[eec2fb2]: https://github.com/egkristi/Minecraft-worlds/commit/eec2fb2
[Ikke utgitt]: https://github.com/egkristi/Minecraft-worlds/compare/4931c8d...main
[2.1.0]: https://github.com/egkristi/Minecraft-worlds/compare/4aff302...4931c8d
[2.0.0]: https://github.com/egkristi/Minecraft-worlds/compare/de0701d...4aff302
[1.1.0]: https://github.com/egkristi/Minecraft-worlds/compare/dbcf00f...de0701d
[1.0.0]: https://github.com/egkristi/Minecraft-worlds/tree/dbcf00f
