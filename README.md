<div align="center">

# 🏔️ Minecraft-worlds

**Ekte norske øyer i Minecraft, bygget av laserdata, satellittbilder og havdybder.**

![Minecraft Java 1.21.1+](https://img.shields.io/badge/Minecraft_Java-1.21.1_og_nyere-5b8731?style=for-the-badge)
![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776ab?style=for-the-badge&logo=python&logoColor=white)
![Målestokk 1:4](https://img.shields.io/badge/Målestokk-1:4-b5651d?style=for-the-badge)
![Åpne data](https://img.shields.io/badge/Data-Kartverket_·_Copernicus_·_EMODnet-0a6ebd?style=for-the-badge)

### [⬇️ Last ned verdenene fra Google Drive](https://drive.google.com/drive/folders/1_HKKImS8t0piRZ-qO2lmL3mVDnQBgf7D)

<img src="bilder/Rognsund_panorama.jpg" alt="Rognsundet sett fra Altafjorden, med Stjernøya til venstre, Seiland til høyre og Sørøya bakerst" width="100%">

<sub>Rognsundet sett fra Altafjorden: Stjernøya til venstre, Seiland til høyre og Sørøya bakerst. Tegnet direkte fra blokkene i verdenen, uten overdrevet høyde.</sub>

</div>

---

## 🐋 Rognsund: alt i én verden

<img align="right" src="bilder/Rognsund_kart_liten.jpg" alt="Kart over Rognsund-verdenen" width="380">

Stjernøya, Seiland og Sørøya ligger der de skal i forhold til hverandre, med **Rognsundet**, **Sørøysundet** og hele **Altafjorden** inn til Alta mellom seg. Du kan ta båten fra Pollen, krysse sundet til Hakkstabben og fortsette til Alta eller Hammerfest.

- **19 968 × 25 600 blokker**, 80 × 102 km i virkeligheten
- **3576 km² land.** De tre øyene har full detalj. Fastlandet og naboøyene er grovere og følger med i et belte langs fjordene
- **5,4 millioner trær** og **3316 skilt** på norsk og samisk
- **Reisebok** i sekken fra start, med klikkbar teleportering
- Liv i sjøen og på land, uten mods

<br clear="right">

<img src="bilder/liv.jpg" alt="Modellene: knølhval, finnhval, spekkhogger, rein, havørn, sjark, seilbåt, ferge, kystskip, frakteskip, hurtigbåt og oppdrettsmerd" width="100%">

Hvalene svømmer i ring, kommer opp for å puste og blåser. Noen knølhvaler og spekkhoggere hopper. Ferger, sjarker, seilbåter, hurtigbåter og kystskip går fram og tilbake, ørna sirkler over sundet, og reinen beiter på vidda. Alt er plassert på måfå og er **oppdiktet**, mens fjell, vann og fyrlykter står der de står i virkeligheten. Stopp bevegelsen med `/function rognsund_liv:stopp`, og start igjen med `/function rognsund_liv:start`.

## 🗺️ Øyene hver for seg

| | **Stjernøya** | **Seiland** | **Sørøya** |
|---|:---:|:---:|:---:|
| | <img src="bilder/Stjernoya_kart_liten.jpg" alt="Kart over Stjernøya" width="260"> | <img src="bilder/Seiland_kart_liten.jpg" alt="Kart over Seiland" width="200"> | <img src="bilder/Soroya_kart_liten.jpg" alt="Kart over Sørøya" width="280"> |
| Landareal i modellen | 245 km² | 584 km² | 815 km² |
| Høyeste punkt i modellen | 959 moh. | 1077 moh. | 662 moh. |
| Verden i blokker | 7168 × 5120 | 8704 × 10 752 | 15 360 × 12 288 |
| Trær | 431 661 | 705 115 | 520 346 |
| Hus og naust | 357 | 799 | 849 |
| Innsjøer og tjern | 354 | 1599 | 2543 |
| Stedsskilt | 276 | 448 | 951 |
| Startpunkt | Pollen | Hakkstabben | Hasvik |

Én blokk er 4 meter i alle retninger. Da får fjellene plass i vanlig byggehøyde.

<div align="center">
<img src="bilder/Soroya_panorama.jpg" alt="Sørøya sett fra sørvest" width="49%"> <img src="bilder/Stjernoya_panorama.jpg" alt="Stjernøya sett fra nord" width="49%">
</div>

## 🎮 Spill

1. Last ned **alle** delene for verdenen du vil ha fra [Drive-mappen](https://drive.google.com/drive/folders/1_HKKImS8t0piRZ-qO2lmL3mVDnQBgf7D). Høyreklikk på mappen og velg «Last ned», så får du alt samlet.
2. Pakk ut alle delene rett i `saves`-mappen, så de havner i én og samme mappe. `.zip` åpnes av alle maskiner. `.7z` åpnes av Windows 11 eller [7-Zip](https://www.7-zip.org/).
   - Windows: `%APPDATA%\.minecraft\saves`
   - macOS: `~/Library/Application Support/minecraft/saves`
3. Start Minecraft Java Edition (1.21.1 eller nyere) og velg verdenen. Nyere versjoner spør om å oppgradere den: svar ja.

| Verden | Plass på disken |
|---|---|
| Rognsund | ca. 6,5 GB |
| Stjernøya / Seiland / Sørøya | ca. 1,5 / 3,6 / 7,2 GB |

De tre øyene krymper til omtrent en tredel hvis du velger *Rediger → Optimaliser verden* i Minecraft.
Verdenene åpner i kreativ modus. Trykk mellomrom to ganger for å fly, og sett synsvidden høyt.

### 🧭 Interaktivt kart

I [`docs/`](docs/) ligger et kart over alle verdenene. Søk på norsk eller samisk, trykk på et sted og kopier kommandoen som tar deg dit. Åpne det slik:

```bash
python -m http.server -d docs      # og gå til http://localhost:8000
```

Kartet kan også legges på nett med GitHub Pages: *Settings → Pages → Deploy from a branch → main, /docs*.

Fra GPS til Minecraft og tilbake:

```bash
uv run gps.py ut/Rognsund_1-4 70.316 22.993
uv run gps.py ut/Rognsund_1-4 --blokk 10775 15151
```

## 🛠️ Bygg selv

Med [uv](https://docs.astral.sh/uv/) trengs ingen installasjon av biblioteker:

```bash
uv run bygg_oy.py stjernoya --saves auto      # hele Stjernøya, rett inn i Minecraft
uv run bygg_oy.py seiland                     # hele Seiland (trenger rundt 10 GB minne)
uv run bygg_oy.py soroya                      # hele Sørøya (trenger rundt 12 GB minne)
uv run samlet_verden.py                       # Rognsund-verdenen, i ruter. Kan avbrytes og gjenopptas

# 1:1 rundt et punkt: lat,lon,radius i meter (bygges for 1.21.1 med økt byggehøyde)
uv run bygg_oy.py stjernoya --skala 1 --utsnitt 70.3415,22.8356,1000

# eget georeferert flyfoto oppå satellittbildet
uv run bygg_oy.py seiland --ortofoto flyfoto.tif
```

Første kjøring laster ned noen gigabyte kartdata til `cache/`, rundt 25 GB for Rognsund. Resultatet havner i `ut/`, og en eldre verden blir aldri slettet. Se alle valg med `--help`.

**Egne rettelser** av hus, veier, kaier og skilt tegnes som GeoJSON, se [`rettelser/`](rettelser/LESMEG.md).

**En ny øy** legges til med én oppføring i `ISLES` øverst i `bygg_oy.py`: navn, kartutsnitt, et punkt på øya, forventet areal, havnivå og startpunkt.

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
    H & V & T & O & S & N & G --> M(["🌍 Minecraft-verden"])
```

| Lag | Metode |
|---|---|
| **Terreng** | 1 m laserdata, snittet til blokkstørrelsen |
| **Trær** | Forskjellen mellom overflate og terreng. Hver topp blir en bjørk med høyde etter målingen |
| **Hus** | Glatte, plane takflater i overflatemodellen, skilt fra ujevne trekroner |
| **Vann** | Helt flate områder i laserdataene, utvidet til alt på samme nivå |
| **Bekker** | Beregnet fra hvor terrenget samler vann. Fall i bratt terreng blir fosser |
| **Berg** | Lyst og mørkt fjell fra satellittbildet, i sammenhengende partier. Lag i bratte vegger og ur under stupene |
| **Overflate** | Farger fra satellittbildet, der fjellskygge er regnet ut |
| **Bre** | Store, sammenhengende snøflater får snø over blå is |

### Hva som ikke er nøyaktig

- **Bergartene er forenklet.** Lillebukt-komplekset på Stjernøya, peridotitten ved Bumannsfjordan på Seiland, og gabbroene, karbonatitten og marmoren på Sørøya er lagt inn som omtrentlige soner, ikke etter NGUs kartgrenser.
- **Overflaten følger 10 m satellittbilder fra 2016**, ikke flyfoto. Den åpne flyfototjenesten til Norge i bilder ble stengt i 2026.
- **Veier mangler.** De hentes fra OpenStreetMap når tjenesten svarer, og det gjorde den ikke da verdenene ble bygget.
- **Hus og bekker er tolket automatisk.** Noen hus kan mangle, og enkelte steinblokker kan ha blitt hus.
- **I enkeltverdenene er naboøyene utelatt**, så sjøbunnen der de skulle ligget, er anslått.
- **I Rognsund-verdenen** slutter fastlandet noen kilometer inn fra fjorden. Fastlandstopper over 1000 meter er dempet for å få plass.
- **De tre enkeltverdenene er bygget før forbedringene av berg og naust.** Rognsund-verdenen har dem.

## 📁 Innhold

| Fil | |
|---|---|
| `bygg_oy.py` | Henter data, tolker terrenget og skriver en verden |
| `samlet_verden.py` | Bygger Rognsund-verdenen i ruter |
| `liv.py`, `plasser_liv.py` | Modellene og datapakken som gir liv, og hvor alt skal stå |
| `gps.py` | Regner mellom GPS og Minecraft |
| `lag_kart.py`, `docs/` | Det interaktive kartet |
| `pakk_smaa.py` | Pakker en verden i små filer uten tap |
| `rettelser/` | Egne rettelser fra GeoJSON |
| `tests/` | Kjøres automatisk på GitHub |
| [`IDEAS.md`](IDEAS.md) | Ideer til videre arbeid, med status |

```bash
pip install "numpy>=2" scipy pillow rasterio pyproj shapely nbtlib
python tests/test_deler.py && python tests/test_syntetisk.py
```

Alle verdenene er åpnet i de offisielle serverne for Minecraft 1.21.1 og 26.4.1.

## 📜 Kilder og lisenser

- Terreng, overflate og stedsnavn: © Kartverket, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Bilde: [Sentinel-2 cloudless](https://s2maps.eu) by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)
- Dybder: EMODnet Bathymetry Consortium, CC BY 4.0. **Ikke for navigasjon.**
- Geologi, som grunnlag for de omtrentlige sonene: [NGU-rapport 2009.061](https://hdl.handle.net/11250/2664712) om Lillebukt, og [Sturt, Speedyman og Griffin](https://researchers.mq.edu.au/en/publications/the-nordre-bumandsfjord-ultramafic-pluton-seiland-north-norway-pa/) om Nordre Bumandsfjord, og [Hasvik kommune](https://www.hasvik.kommune.no/tjenester/idrett-og-friluft/friluftsliv/geologi-og-mineralogi) om Sørøya
- Kartet bruker [Leaflet](https://leafletjs.com) og [Proj4js](http://proj4js.org), se lisensene i `docs/lib/`

<sub>Ikke et offisielt Minecraft-produkt. Ikke godkjent av eller tilknyttet Mojang eller Microsoft.</sub>
