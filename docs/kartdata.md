# Henting av kartdata

Henting og bygging er to steg. `hent` er det eneste som bruker nettet. Da kan du bygge så mange ganger du vil på de samme dataene, og kildene slipper å svare på det samme flere ganger.

```bash
uv run minecraft-worlds hent stjernoya                    # henter det som mangler
uv run minecraft-worlds bygg stjernoya                    # bygger, uten nett
```

`alt` gjør begge deler, og kontrollerer og pakker verdenen etterpå.

Bygger du bare en del av stedet, får `hent` de samme argumentene: `--utsnitt`, `--skala`, `--margin`, `--naboland`, `--bilde`, `--dem` og `--ortofoto`.

## Se hva som blir hentet

```bash
uv run minecraft-worlds hent stjernoya --plan
```

Planen viser antall deler og megabyte for hver kilde, og laster ikke ned noe av det. Størrelsen på filene fra Geonorge er spurt om, og resten er anslag. På et helt nytt sted er det ikke kjent hva som er land. Da regnes alt som land, og tallene er det meste det kan bli.

## Når kildene blir spurt

En del er én kommune i ett datasett, én høyderute, én bildeflis eller ett svar fra en tjeneste.

| Delen er … | Da skjer dette | Trafikk hos kilden |
|---|---|---|
| kontrollert innenfor fristen | Ingenting | Ingen |
| over fristen, men uendret | Ny kontrolldato | Ingen data, se under |
| over fristen og endret | Bare denne delen lastes ned | Denne delen |
| ikke hentet før, eller ødelagt på disken | Lastes ned | Denne delen |
| over fristen, og kilden svarer ikke | Den gamle beholdes, og det står i loggen | Noen forsøk |

Fristen er `kontroller_etter_dager` for hver kilde i [`kilder.yaml`](../src/minecraft_worlds/landprofiler/norge/kilder.yaml). Den kan endres i `configuration.yaml` eller i `verden.yaml`:

```yaml
kilder:
  n50: {kontroller_etter_dager: 7}
```

Slik ser `hent` om noe er endret, uten å laste det ned:

| Kilde | Metode |
|---|---|
| Geonorge | Datoen i hovedfeeden. Er den ny, spørres det om én byte av hver kommune, og `ETag` sammenlignes |
| Høyder | Et lite vindu sammenlignes med ruten på disken. [Målt](kilder.md#målt-kontroll-av-høydene) |
| Tjenester med `ETag` eller dato | Svarer `304` når ingenting er endret |
| Stedsnavn, grenser, oppdrett og OpenStreetMap | Hentes på nytt og sammenlignes. Svarene er små |
| Satellittbilder | Kontrolleres ikke. Hver årgang er fast |

| Argument | Virkning |
|---|---|
| `--oppdater n50 nhm` | Ser etter endringer i disse kildene nå, uansett alder. `alt` gjelder alle |
| `--bare-mangler` | Henter bare det som mangler |
| `--sjekk-filer` | Regner ut sjekksummen til hver fil, og henter ødelagte på nytt. Vanligvis ser `hent` bare på størrelse og dato |

## Øyeblikksbilder

Til slutt lagrer `hent` et øyeblikksbilde: en liste over nøyaktig hvilke filer verdenen skal bygges av, med sjekksum. `bygg` leser bare det. Derfor gir det samme bildet og den samme koden den samme verdenen, også når kartdataene er oppdatert for en annen verden i mellomtiden.

For å bygge en gang til av de samme dataene etter en ny `hent`:

```bash
uv run minecraft-worlds bygg stjernoya --siste
```

Vent med `hent` når byggingen av en stor verden er avbrutt. Er noe endret hos kildene, begynner den på nytt.

Mangler noe som må til, for eksempel høydene, lagres ikke noe bilde. Det som er hentet, ligger der til neste gang. Uten dybder, stedsnavn eller kartlag kan det bygges likevel, og bildet husker hva som manglet.

## Cachen

Alle verdenene deler én mappe, `cache/`. Den kan flyttes med `mapper.cache` i `configuration.yaml`.

| Mappe | Innhold |
|---|---|
| `filer/` | Kartdataene. Navnet er sjekksummen, så en fil endres aldri. Den byttes ut med en annen |
| `deler/` | Ett kort per del: filene, når den ble hentet og kontrollert, datoen hos kilden og lisensen |
| `oyeblikksbilder/` | Hva hver verden bygges av |
| `feeder/` | Datoene fra hovedfeeden |
| `avledet/` | Mellomresultater. Kan slettes når som helst |

En eldre cache, med én mappe per verden, tas inn av seg selv uten ny nedlasting. Filene bruker ikke mer plass, for de deler innhold med de gamle så lenge begge ligger på samme disk.

```bash
uv run minecraft-worlds rydd            # viser hva ingen verden bruker
uv run minecraft-worlds rydd --slett    # sletter det
```

I bruk er det nyeste bildet for hvert utsnitt, og det som sist ble bygget.
