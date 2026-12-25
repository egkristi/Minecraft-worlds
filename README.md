<div align="center">

# 🏔️ Minecraft-worlds

**Ekte norske øyer i Minecraft, bygget av laserdata, satellittbilder og havdybder.**

![Minecraft Java 1.21.1+](https://img.shields.io/badge/Minecraft_Java-1.21.1_og_nyere-5b8731?style=for-the-badge)
![Python 3.12+](https://img.shields.io/badge/Python-3.12+-3776ab?style=for-the-badge&logo=python&logoColor=white)
![Målestokk 1:4](https://img.shields.io/badge/Målestokk-1:4-b5651d?style=for-the-badge)
![Åpne data](https://img.shields.io/badge/Data-Kartverket_·_Copernicus_·_EMODnet-0a6ebd?style=for-the-badge)

### [🏠 Forside](https://egkristi.github.io/Minecraft-worlds/) &nbsp; [🗺️ Interaktivt kart](https://egkristi.github.io/Minecraft-worlds/docs/) &nbsp; [⬇️ Last ned](https://drive.google.com/drive/folders/1_HKKImS8t0piRZ-qO2lmL3mVDnQBgf7D)

<img src="bilder/Rognsund_panorama.jpg" alt="Rognsundet sett fra Altafjorden, med Stjernøya til venstre, Seiland til høyre og Sørøya bakerst" width="100%">

<sub>Rognsundet sett fra Altafjorden: Stjernøya til venstre, Seiland til høyre og Sørøya bakerst. Tegnet direkte fra blokkene i verdenen, uten overdrevet høyde.</sub>

</div>

---

## 🐋 Rognsund: alt i én verden

<img align="right" src="bilder/Rognsund_kart_liten.jpg" alt="Kart over Rognsund-verdenen" width="380">

Stjernøya, Seiland og Sørøya ligger der de skal i forhold til hverandre, med **Rognsundet**, **Sørøysundet** og hele **Altafjorden** inn til Alta og Kåfjord mellom seg. I vest er hele **Loppa** med, ut til Brynnilen og grensen mot Troms. Du kan ta båten fra Pollen, krysse sundet til Hakkstabben og fortsette til Alta eller Hammerfest.

- **27 648 × 27 136 blokker**, 111 × 109 km i virkeligheten
- **4106 km² land.** Stjernøya, Seiland, Sørøya, Loppa og Silda har full detalj. Fastlandet er grovere og følger med i et belte langs fjordene
- **4,7 millioner trær**, **23 380 hus** og **3850 skilt** på norsk og samisk
- **Veier, broer, kaier og moloer** fra Kartverket
- **Rutebåter i virkelige ruter**, blant dem AltafjordXpressen
- **Reisebok** i sekken fra start, med klikkbar teleportering
- Liv i sjøen og på land, uten mods

<br clear="right">

<img src="bilder/liv.jpg" alt="Modellene: knølhval, finnhval, spekkhogger, rein, havørn, sjark, seilbåt, ferge, kystskip, frakteskip, hurtigbåt og oppdrettsmerd" width="100%">

Hvalene svømmer, kommer opp for å puste og blåser. Noen knølhvaler og spekkhoggere hopper. Niser går i små grupper, sel hviler på skjærene, måker kretser over kaiene, ørna sirkler over sundet, og reinen går og beiter på vidda.

AltafjordXpressen, Skyssbåt Rognsund, VargsundXpressen, fergen mellom Øksfjord og Hasvik, båtene i Loppa og kystskipet følger **rutelinjene i Kartverkets N50** og legger til ved kaiene. De 52 oppdrettsanleggene ligger der de er **registrert hos Fiskeridirektoratet**. Dyr, sjarker og seilbåter er **plassert på måfå**.

Reiseboka har også en side for lys og vær: midnattssol, mørketid, nordlys og uvær. Dyrene og båtene stoppes med `/function rognsund_liv:stopp` og startes igjen med `/function rognsund_liv:start`. Rutebåtene følger en klokke, og er der ruteplanen sier når du kommer. Reiseboka viser når neste båt går. Dyr og andre båter beveger seg bare der verdenen er lastet inn rundt deg.

## 🗺️ Øyene hver for seg

| | **Stjernøya** | **Seiland** | **Sørøya** |
|---|:---:|:---:|:---:|
| | <img src="bilder/Stjernoya_kart_liten.jpg" alt="Kart over Stjernøya" width="260"> | <img src="bilder/Seiland_kart_liten.jpg" alt="Kart over Seiland" width="200"> | <img src="bilder/Soroya_kart_liten.jpg" alt="Kart over Sørøya" width="280"> |
| Landareal i modellen | 245 km² | 585 km² | 817 km² |
| Høyeste punkt i modellen | 959 moh. | 1077 moh. | 662 moh. |
| Verden i blokker | 7168 × 5120 | 8704 × 10 752 | 15 360 × 12 288 |
| Trær | 432 002 | 705 322 | 517 747 |
| Hus og naust | 148 | 535 | 1801 |
| Bekker og elver | 171 km | 429 km | 480 km |
| Stedsskilt | 284 | 468 | 952 |
| Målt mot kartet | [Rapport](docs/kvalitet/stjernoya.md) | [Rapport](docs/kvalitet/seiland.md) | [Rapport](docs/kvalitet/soroya.md) |
| Startpunkt | Pollen | Hakkstabben | Hasvik |

Én blokk er 4 meter i alle retninger. Da får fjellene plass i vanlig byggehøyde.

<div align="center">
<img src="bilder/Soroya_panorama.jpg" alt="Sørøya sett fra sørvest" width="49%"> <img src="bilder/Stjernoya_panorama.jpg" alt="Stjernøya sett fra nord" width="49%">
</div>

## 🎮 Spill

1. Last ned verdenen du vil ha fra [Drive-mappen](https://drive.google.com/drive/folders/1_HKKImS8t0piRZ-qO2lmL3mVDnQBgf7D).
2. Pakk den ut i `saves`-mappen. Alle maskiner kan åpne zip-filen.
   - Windows: `%APPDATA%\.minecraft\saves`
   - macOS: `~/Library/Application Support/minecraft/saves`
3. Start Minecraft Java Edition (1.21.1 eller nyere) og velg verdenen. Nyere versjoner spør om å oppgradere den: svar ja.

Spiller du Bedrock, på mobil, nettbrett, konsoll eller Windows? Landskapet kan konverteres, men dyr og båter blir ikke med. Se [docs/bedrock.md](docs/bedrock.md).

| Verden | Plass på disken |
|---|---|
| Rognsund | ca. 8 GB |
| Stjernøya / Seiland / Sørøya | ca. 0,6 / 1,5 / 3 GB |

Verdenene åpner i kreativ modus. Trykk mellomrom to ganger for å fly, og sett synsvidden høyt.

### 🧭 Interaktivt kart

[Kartet](https://egkristi.github.io/Minecraft-worlds/docs/) dekker alle verdenene. Søk på norsk eller samisk navn, båt, oppdrettsanlegg, GPS eller blokk, og kopier kommandoen som tar deg dit. Du kan også måle avstander og se hvor bratt det er, planlegge en reise med rutebåtene, lagre egne steder, åpne et GPX-spor fra en tur, se båtrutene og [avvikene kontrollen fant](docs/kvalitet/), dele lenke til et sted og **melde feil**: marker et hus, en kai eller et navn som ikke stemmer, og send det rett til GitHub.

Fra GPS til Minecraft og tilbake:

```bash
uv run minecraft-worlds gps ut/Rognsund_1-4 70.316 22.993
uv run minecraft-worlds gps ut/Rognsund_1-4 --blokk 10775 15151
```

## 🛠️ Bygg selv

Med [uv](https://docs.astral.sh/uv/) trengs ingen installasjon av biblioteker:

```bash
uv run minecraft-worlds hent stjernoya                   # henter kartdataene, én gang
uv run minecraft-worlds bygg stjernoya --saves auto      # hele Stjernøya, rett inn i Minecraft

uv run minecraft-worlds alt seiland                      # henter, bygger, kontrollerer og pakker Seiland
uv run minecraft-worlds alt rognsund                     # Rognsund, i ruter. Kan avbrytes og gjenopptas

# 1:1 rundt et punkt: lat,lon,radius i meter (med økt byggehøyde)
uv run minecraft-worlds alt stjernoya --skala 1 --utsnitt 70.3415,22.8356,1000

# eget georeferert flyfoto oppå satellittbildet
uv run minecraft-worlds alt seiland --ortofoto flyfoto.tif
```

`hent` legger kartdataene i `cache/`, rundt 30 GB for Rognsund. Med `--plan` ser du hvor mye det blir først. Kildene blir bare spurt om det som mangler eller kan være endret, se [docs/kartdata.md](docs/kartdata.md). `bygg` bruker ikke nettet, og trenger 3–4 GB minne for en øy. Rognsund brukte 5,1 GB på det meste, og 84 minutter med to prosesser. Avbrytes byggingen av Rognsund, fortsetter den der den slapp. Resultatet havner i `ut/`. Et eldre bygg av samme verden blir liggende ved siden av, som `Rognsund_1-4_gammel_<tid>`, hvis du ikke bruker `--overskriv`. Se alle valg med `--help`, og hva som gjelder for én verden, med `uv run minecraft-worlds vis stjernoya`. Mapper, Minecraft-versjon og annet som er felles, står i [`configuration.yaml`](configuration.yaml).

**Andre steder i Norge:** Oslo, Grimstad og Bøverdalen i Lom kan bygges på samme måte, for eksempel med `uv run minecraft-worlds alt oslo`. Et nytt sted er én liten fil, se [docs/nytt-sted.md](docs/nytt-sted.md).

**Egne rettelser** av hus, veier, kaier og skilt tegnes som GeoJSON, se [docs/rettelser.md](docs/rettelser.md). De gjelder både øya de hører til og Rognsund-verdenen, som arver fra øyene.

**Et nytt sted i Norge** er en mappe i [`verdener/`](verdener/), uten kode:

```bash
uv run minecraft-worlds ny grimstad --punkt 58.3405,8.5934 --radius 1000
uv run minecraft-worlds alt grimstad
```

Et sted kan være en øy, en sirkel, en boks, et polygon eller hele kommuner, se [docs/konfigurasjon.md](docs/konfigurasjon.md#et-nytt-sted). Landskapsreglene er foreløpig laget for Finnmark, så lenger sør blir ikke alt riktig ennå.

## 🔬 Slik blir den til

```mermaid
flowchart LR
    A["Kartverket DTM<br/>terreng, 1 m"] --> H[Høyder og kystlinje]
    A --> V[Innsjøer og bekker]
    B["Kartverket DOM<br/>overflate, 1 m"] --> T[Trær og hus]
    C["Sentinel-2<br/>satellittbilde, 10 m"] --> O[Fjell, gress, lyng, snø]
    D["EMODnet<br/>havdybder"] --> S[Sjøbunn]
    E["Stedsnavnregisteret"] --> N[Skilt]
    F["Faglitteratur<br/>om geologien"] --> G[Bergarter]
    K["N50, NVDB og Matrikkelen"] --> I[Veier, kaier, breer, hustyper og båtruter]
    H & V & T & O & S & N & G & I --> M(["🌍 Minecraft-verden"])
```

| Lag | Metode |
|---|---|
| **Terreng** | 1 m laserdata, snittet til blokkstørrelsen |
| **Trær** | Forskjellen mellom overflate og terreng. Hver topp blir en bjørk med høyde etter målingen |
| **Hus** | Glatte, plane takflater i overflatemodellen, koblet med bygningspunktene i Matrikkelen. Naust, hytter, gammer, fjøs og kirker får egen utforming |
| **Veier og broer** | NVDB Vegnett Pluss, med broer i kartlagt høyde. Stier og traktorveier fra N50. Tunneler vises ikke |
| **Vann** | Helt flate områder i laserdataene, utvidet til alt på samme nivå |
| **Bekker** | Beregnet fra hvor terrenget samler vann. Fall i bratt terreng blir fosser |
| **Berg** | Lyst og mørkt fjell fra satellittbildet, i sammenhengende partier. Lag i bratte vegger og ur under stupene |
| **Overflate** | Farger fra satellittbildet, der fjellskygge er regnet ut |
| **Bre** | Kartlagt utbredelse fra N50, med snø over blå is |

### Hva som ikke er nøyaktig

- **Bergartene er forenklet.** Lillebukt-komplekset på Stjernøya, peridotitten ved Bumannsfjordan på Seiland, og gabbroene, karbonatitten og marmoren på Sørøya er lagt inn som omtrentlige soner, ikke etter NGUs kartgrenser.
- **Overflaten følger 10 m satellittbilder fra 2016**, ikke flyfoto. Den åpne flyfototjenesten til Norge i bilder ble stengt i 2026.
- **Hus og bekker er tolket automatisk.** Hus uten målt tak får vanlig størrelse for typen, og kan stå med feil retning.
- **I enkeltverdenene er naboøyene utelatt**, så sjøbunnen der de skulle ligget, er anslått.
- **I Rognsund-verdenen** slutter fastlandet noen kilometer inn fra fjorden, og ved fylkesgrensen mot Troms. Fastlandstopper over 1000 meter er dempet for å få plass.
- **Noen flate jorder og myrer i Rognsund-verdenen er blitt vann**, til sammen 1,7 km², og sjøbunnen har trinn utenfor kanten i øst og sør. Dette er [rettet i koden](CHANGELOG.md), og blir borte neste gang verdenen bygges.

[Kvalitetsrapporten](docs/kvalitet/rognsund.md) viser hvor godt Rognsund stemmer med uavhengige kartdata, målt i de ferdige blokkene.

## 📁 Innhold

| Fil | |
|---|---|
| [`verdener/`](verdener/) | Stedene som kan bygges, én mappe for hvert: utsnitt, geologi, rettelser, dyr, båtruter og reisemål |
| `src/minecraft_worlds/bygger.py` | Bygger en verden, i ett stykke eller i ruter når den er stor |
| … `steder/` | Hva som er med: en øy, en kommune, et polygon eller en ramme rundt flere øyer |
| … `motor/` | Terreng, vann, bergarter, vegetasjon, veier, hus og skilt. Kjenner ingen steder og ingen kartkilder |
| … `kilder/` | Velger kilde for hvert kartlag, og henter gjennom en lokal cache som er felles for alle verdenene. Nye datasett på en kjent protokoll trenger ingen kode |
| … `minecraft/` | Blokker, NBT, regionfiler og `level.dat` |
| … `liv/` | Dyr, båter, datapakken og reiseboka, og tidsplanene båtene følger |
| … `kart/` | Kartbilder, data til nettkartet, og omregning mellom GPS og Minecraft |
| … `konfigurasjon/`, `landprofiler/` | Leser og kontrollerer konfigurasjonen, og beskriver kartkildene |
| [`configuration.yaml`](configuration.yaml) | Felles valg: mapper, Minecraft-versjon, målestokk og nettbruk |
| … `kvalitet/`, `fasit.py`, `pakking.py` | Måler en verden mot kartdata, sier om den er uendret, og pakker den |
| `docs/` | Det interaktive kartet og dokumentasjonen |
| `index.html`, `side/` | Forsiden på nett |
| `tests/` | Kjøres automatisk på GitHub |
| [`IDEAS.md`](IDEAS.md) | Ideer til hva prosjektet kan bli |
| [`ROADMAP.md`](ROADMAP.md) | Det som skal gjøres, i arbeidspakker |
| [`CHANGELOG.md`](CHANGELOG.md) | Det som er gjort, etter versjon |
| [`docs/fasit.md`](docs/fasit.md) | Slik kontrolleres det at en verden er uendret |
| [`docs/konfigurasjon.md`](docs/konfigurasjon.md) | Hva som kan velges, og hvilken verdi som vinner |
| [`docs/datasett.md`](docs/datasett.md) | Alle åpne datasett i Geonorge som kan brukes i en verden |
| [`docs/spillprove.md`](docs/spillprove.md) | Slik prøves verdenen i de offisielle Minecraft-serverne |
| [`docs/bedrock.md`](docs/bedrock.md) | Slik gjør du om en verden til Bedrock Edition, og hva som blir med |
| [`docs/rettelser.md`](docs/rettelser.md) | Slik retter du et hus, en vei eller et skilt |
| [`docs/lag.md`](docs/lag.md) | Hvilke kartlag motoren bruker, og hvordan du bytter kilde |
| [`docs/kartdata.md`](docs/kartdata.md) | Hvordan kartdataene hentes, og når kildene blir spurt på nytt |
| [`docs/kilder.md`](docs/kilder.md) | Kartkildene: vilkår, oppløsning og hva som er målt |
| [`AGENTS.md`](AGENTS.md) | Regler for KI-agenter som arbeider i repoet |
| [`LICENSE`](LICENSE), [`NOTICE`](NOTICE), `LICENSES/` | Lisensene, og hvem som skal krediteres |

```bash
uv sync                                     # nøyaktig de versjonene som er prøvd
uv run pytest -m "not nett and not treg"    # rundt tre minutter
uv run pytest                               # også to oppdiktede verdener. Rundt ti minutter
uv run pytest -m nett                       # spør de ekte karttjenestene
```

Alle verdenene er åpnet i de offisielle serverne for Minecraft 1.21.1 og 26.4.1.

## 📜 Lisens og kilder

| Hva | Lisens |
|---|---|
| Koden, og alt som ikke er nevnt under | [Apache-2.0](LICENSE) |
| De publiserte verdenene, kartene (`docs/kart/`) og bildene (`bilder/` og `side/*.webp`) | [CC BY 4.0](LICENSES/CC-BY-4.0.txt) |
| Leaflet, Proj4js og skriften Barlow | Sine egne, se nederst |

Du kan bruke, endre og dele alt, også kommersielt, når du krediterer. For en verden, et kart eller et bilde holder dette:

> «Rognsund» av Erling Gustav Moland Kristiansen ([Minecraft-worlds](https://github.com/egkristi/Minecraft-worlds)), CC BY 4.0. Laget av data fra © Kartverket, Sentinel-2 cloudless av EOX (inneholder modifiserte Copernicus Sentinel-data 2016 og 2017) og EMODnet Bathymetry Consortium.

Har du endret noe, skal det også stå. Bygger du din egen verden med koden, er den din, men kildene skal fortsatt krediteres. Velger du andre kilder, for eksempel nyere satellittbilder, gjelder vilkårene deres. Lisensene gjelder ikke Minecraft, som tilhører Mojang og har [egne regler](https://www.minecraft.net/en-us/usage-guidelines). Bidrag til repoet gis med samme lisens som det de endrer.

### Kilder

- Terreng, overflate, veier, bygninger, arealdekke, båtruter og stedsnavn: © Kartverket, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Bilde: [Sentinel-2 cloudless](https://s2maps.eu) by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017), CC BY 4.0
- Oppdrettsanlegg: © Fiskeridirektoratet, NLOD 1.0. I verdener bygget etter 2.1.0.
- Dybder: EMODnet Bathymetry Consortium, CC BY 4.0. **Ikke for navigasjon.**
- Geologi, som grunnlag for de omtrentlige sonene: [NGU-rapport 2009.061](https://hdl.handle.net/11250/2664712) om Lillebukt, og [Sturt, Speedyman og Griffin](https://researchers.mq.edu.au/en/publications/the-nordre-bumandsfjord-ultramafic-pluton-seiland-north-norway-pa/) om Nordre Bumandsfjord, og [Hasvik kommune](https://www.hasvik.kommune.no/tjenester/idrett-og-friluft/friluftsliv/geologi-og-mineralogi) om Sørøya
- Forsiden bruker skriften Barlow (OFL), se `side/LISENS-Barlow.txt`
- Kartet bruker [Leaflet](https://leafletjs.com) og [Proj4js](http://proj4js.org), se lisensene i `docs/lib/`

<sub>Ikke et offisielt Minecraft-produkt. Ikke godkjent av eller tilknyttet Mojang eller Microsoft.</sub>
