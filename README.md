<div align="center">

# 🏔️ Minecraft-worlds

**Ekte norske øyer i Minecraft, bygget av laserdata, satellittbilder og havdybder.**

![Minecraft Java 1.21.1+](https://img.shields.io/badge/Minecraft_Java-1.21.1_og_nyere-5b8731?style=for-the-badge)
![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776ab?style=for-the-badge&logo=python&logoColor=white)
![Målestokk 1:4](https://img.shields.io/badge/Målestokk-1:4-b5651d?style=for-the-badge)
![Åpne data](https://img.shields.io/badge/Data-Kartverket_·_Copernicus_·_EMODnet-0a6ebd?style=for-the-badge)

### [⬇️ Last ned verdenene fra Google Drive](https://drive.google.com/drive/folders/1_HKKImS8t0piRZ-qO2lmL3mVDnQBgf7D)

<img src="bilder/Stjernoya_panorama.jpg" alt="Stjernøya sett fra nord, tegnet fra blokkene i verdenen" width="100%">

<sub>Stjernøya sett fra nord. Tegnet direkte fra blokkene i verdenen, uten overdrevet høyde.</sub>

</div>

---

## 🗺️ Øyene

| | **Stjernøya** | **Seiland** |
|---|:---:|:---:|
| | <img src="bilder/Stjernoya_kart_liten.jpg" alt="Kart over Stjernøya-verdenen" width="420"> | <img src="bilder/Seiland_kart_liten.jpg" alt="Kart over Seiland-verdenen" width="320"> |
| Landareal i modellen | 245 km² | 584 km² |
| Høyeste punkt i modellen | 959 moh. | 1077 moh. |
| Verden | 7168 × 5120 blokker | 8704 × 10752 blokker |
| Trær | 431 661 | 705 115 |
| Hus og naust | 357 | 799 |
| Innsjøer og tjern | 354 | 1599 |
| Stedsskilt | 276 | 448 |
| Startpunkt | Pollen | Hakkstabben |

Én blokk er 4 meter i alle retninger. Da får fjellene plass i vanlig byggehøyde, og verdenene virker uten mods eller datapakker.

<div align="center">
<img src="bilder/Seiland_panorama.jpg" alt="Seiland sett fra sørvest med Seilandsjøkelen" width="100%">
<sub>Seiland sett fra sørvest, med Seilandsjøkelen på toppen.</sub>
</div>

## 🎮 Spill

1. Last ned **alle** zip-delene for øya fra [Drive-mappen](https://drive.google.com/drive/folders/1_HKKImS8t0piRZ-qO2lmL3mVDnQBgf7D).
2. Pakk ut alle delene rett i `saves`-mappen, så de havner i én og samme mappe:
   - Windows: `%APPDATA%\.minecraft\saves`
   - macOS: `~/Library/Application Support/minecraft/saves`
3. Start Minecraft Java Edition og velg verdenen. Nyere versjoner spør om å oppgradere den: svar ja.

Verdenene åpner i kreativ modus. Trykk mellomrom to ganger for å fly, og sett synsvidden høyt. Skiltene har norsk navn foran og samisk bak der begge finnes.

## 🛠️ Bygg selv

Med [uv](https://docs.astral.sh/uv/) trengs ingen installasjon av biblioteker:

```bash
uv run bygg_oy.py stjernoya --saves auto      # hele Stjernøya, rett inn i Minecraft
uv run bygg_oy.py seiland                     # hele Seiland (trenger rundt 10 GB minne)

# 1:1 rundt et punkt: lat,lon,radius i meter (bygges for 1.21.1 med økt byggehøyde)
uv run bygg_oy.py stjernoya --skala 1 --utsnitt 70.3415,22.8356,1000

# eget georeferert flyfoto oppå satellittbildet
uv run bygg_oy.py seiland --ortofoto flyfoto.tif
```

Første kjøring laster ned noen gigabyte kartdata til `cache/`. Resultatet havner i `ut/`. Se alle valg med `--help`.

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
| **Overflate** | Farger fra satellittbildet, der fjellskygge er regnet ut |
| **Bre** | Store, sammenhengende snøflater får snø over blå is |

### Hva som ikke er nøyaktig

- **Bergartene er forenklet.** Gabbro er grunnfjellet overalt. Lillebukt-komplekset på Stjernøya og peridotitten ved Bumannsfjordan på Seiland er lagt inn som omtrentlige sirkler, ikke etter NGUs kartgrenser.
- **Overflaten følger 10 m satellittbilder fra 2016**, ikke flyfoto. Den åpne flyfototjenesten til Norge i bilder ble stengt i 2026.
- **Veier mangler.** De hentes fra OpenStreetMap når tjenesten svarer, og det gjorde den ikke da verdenene ble bygget.
- **Hus og bekker er tolket automatisk.** Noen hus kan mangle, og enkelte steinblokker kan ha blitt hus.
- **Naboøyene er utelatt**, så sjøbunnen der de skulle ligget, er anslått.

## 📁 Innhold

| Fil | |
|---|---|
| `bygg_oy.py` | Henter data, tolker terrenget og skriver verdenen |
| `pakk_smaa.py` | Pakker en verden i små zip-filer uten tap |
| `tests/test_syntetisk.py` | Bygger en oppdiktet øy uten nett og måler at høydene treffer |

```bash
uv run --with nbtlib,numpy,scipy,pillow,rasterio,pyproj,shapely tests/test_syntetisk.py
```

Begge verdenene er åpnet i de offisielle serverne for Minecraft 1.21.1 og 26.4.1.

## 📜 Kilder og lisenser

- Terreng, overflate og stedsnavn: © Kartverket, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Bilde: [Sentinel-2 cloudless](https://s2maps.eu) by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)
- Dybder: EMODnet Bathymetry Consortium, CC BY 4.0. **Ikke for navigasjon.**
- Geologi, som grunnlag for de omtrentlige sonene: [NGU-rapport 2009.061](https://hdl.handle.net/11250/2664712) om Lillebukt, og [Sturt, Speedyman og Griffin](https://researchers.mq.edu.au/en/publications/the-nordre-bumandsfjord-ultramafic-pluton-seiland-north-norway-pa/) om Nordre Bumandsfjord

<sub>Ikke et offisielt Minecraft-produkt. Ikke godkjent av eller tilknyttet Mojang eller Microsoft.</sub>
