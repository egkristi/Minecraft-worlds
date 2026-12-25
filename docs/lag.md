# Kartlagene

Motoren spør aldri etter N50 eller Matrikkelen. Den ber om et **lag**, og får det på samme form uansett kilde. Hvilke kilder som gir hvert lag i Norge, står øverst i [`kilder.yaml`](../src/minecraft_worlds/landprofiler/norge/kilder.yaml).

## Hva motoren får

| Lag | Form | Enhet | Ingen data |
|---|---|---|---|
| `terreng` | Raster. Må finnes | Meter over havet i NN2000, fra −60 til 2600 | `NaN` |
| `overflate` | Raster med trær og hus | Meter over havet i NN2000 | `NaN`. Uten laget blir det ingen målte trær |
| `sjobunn` | Raster | Meter under havflaten, regnet fra kildens eget nullnivå | `NaN`. Dybden regnes da av avstanden fra land |
| `bilde` | Raster med rødt, grønt og blått | 0 til 255 | `NaN`. Uten bilder i det hele tatt stopper byggingen |
| `arealdekke` | Flater | Lokale meter | Tom liste |
| `veier`, `stier`, `kaier`, `batruter` | Linjer | Lokale meter | Tom liste |
| `bygninger` | Punkter med slags hus og grunnflate | Lokale meter | Tom liste. Husene kommer da bare fra laserdataene |
| `grunnflater` | Flater for store bygninger | Lokale meter | Tom liste. Store hus får da den flaten laserdataene gir |
| `stedsnavn` | Punkter med norsk og samisk navn | Lokale meter | Tom liste |
| `oppdrett` | Anlegg med merder, omriss og fôrflåter | Lokale meter | Tom liste. Svarer ikke kilden, stopper byggingen |
| `grenser` | Flater for kommuner og fylker | Grader (ETRS89) | «Finnes ikke» |

Rasterne ligger i rutenettet til verdenen. Verdier utenfor grensene stopper byggingen, se [`kontrakt.py`](../src/minecraft_worlds/motor/kontrakt.py).

Arealdekket kan være `innsjo`, `elv`, `water`, `wetland`, `wood`, `bre`, `dyrket`, `bare_rock`, `scree`, `rullebane`, `grunnflate` og `idrettsplass`. Hus kan være `bolig`, `hytte`, `gamme`, `naust`, `fjos`, `storbygg`, `kirke`, `kapell` og `ukjent`.

## Hvilken kilde som brukes

```yaml
lag:
  arealdekke: [n50, osm]
```

1. Lisensen må være tillatt. Det kontrolleres før noe lastes ned. Se [lisenser](#lisenser).
2. Kilden må dekke stedet. Det står i `gjelder`.
3. Den første som gir et gyldig svar, brukes. Hull fylles av den neste: per punkt i et raster, og per kommune for resten.

At et datasett mangler for en kommune, er ikke en feil. Sjøkartet finnes for 231 av de 357 kommunene. Svarer ikke tjenesten, brukes også neste kilde, og det står i loggen. En tom liste slår laget av.

Kildene som faktisk ga data, står i `KILDER.txt` og `verden.json`.

## Bruke en annen kilde ett sted

Dette skrives i `verden.yaml`, og gjelder bare den verdenen og dem som arver fra den:

```yaml
kilder:
  drone:
    beskrivelse: Eget flyfoto
    protokoll: lokal_fil
    filer: [drone.tif]              # regnet fra mappen til verdenen
    lisens: Egen
    kreditering: Foto fra egen drone
lag:
  bilde: [drone, satellitt]         # der dronen ikke har vært, brukes satellittbildet
```

GeoTIFF-filer virker for `terreng`, `overflate`, `sjobunn` og `bilde`. Et eget flyfoto får samme fargenivå som bildet under. For et enkelt bygg er det kortere å bruke `--dem` og `--ortofoto`. Legg ikke bildene i git.

## Lisenser

`lisenser.tillatt` i [`configuration.yaml`](../configuration.yaml) har dem som passer med at verdenene publiseres med CC BY 4.0, og ODbL for reserven fra OpenStreetMap. Andre må godtas for hver verden:

```bash
uv run minecraft-worlds alt stjernoya --bilde satellitt_2024 --tillat-lisens CC-BY-NC-SA-4.0
```

`KILDER.txt` sier da at vilkårene følger med når verdenen deles.

## Legge til et datasett

Snakker tjenesten en protokoll som finnes, trengs ingen kode:

1. En oppføring i `kilder.yaml`, eller i `verden.yaml` for å prøve det ett sted.
2. For `geonorge_nedlasting`: en tabell fra objekttypene i datasettet til lagene over.
3. Navnet på kilden i `lag`.

| Protokoll | Gir | Nøkler |
|---|---|---|
| `wcs_1_0` | `terreng`, `overflate` | `tjener`, `dekning`, `projeksjon` |
| `wcs_2_0` | `sjobunn` | `tjener`, `dekning`, `projeksjon`, `akser` |
| `wmts` | `bilde` | `tjener`, `lag`, `projeksjon`, `zoom` |
| `geonorge_nedlasting` | Flater, linjer og bygninger | `tjener`, `datasett`, `projeksjon`, `oversettelse`, og gjerne `hovedfeed` |
| `kommuneinfo` | `grenser` | `tjener` |
| `stedsnavn` | `stedsnavn` | `tjener` |
| `overpass` | Flater, linjer og bygninger | `tjenere` |
| `arcgis` | `oppdrett` | `tjener`, `deler` |
| `lokal_fil` | Raster | `filer` |

Alle utenom `lokal_fil` kan ha `kontroller_etter_dager`, som sier hvor ofte `hent` skal se etter endringer. Uten den regnes dataene som faste. Se [kartdata.md](kartdata.md).

Tabellen har én regel per linje, og den første som passer, gjelder:

```yaml
# n50.yaml
skjema: 1
filer:
  - fil: Samferdsel                 # en del av filnavnet
    regler:
      - {type: Veglenke, nar: {typeVeg: [sti, barmarksløype]}, lag: stier, linje: {highway: path}}
      - {type: Veglenke, utelates: Veiene kommer fra vegnettet}
```

Objekttyper som lastes ned uten en regel, telles i loggen. Slik ser du hva som er mulig å ta i bruk. Se [`n50.yaml`](../src/minecraft_worlds/landprofiler/norge/n50.yaml), [`vegnett.yaml`](../src/minecraft_worlds/landprofiler/norge/vegnett.yaml) og [`bygningspunkt.yaml`](../src/minecraft_worlds/landprofiler/norge/bygningspunkt.yaml).
