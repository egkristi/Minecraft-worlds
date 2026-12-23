# Konfigurasjon

Alt som kan velges, står i YAML-filer. Feil i dem oppdages før noe lastes ned, og meldingen sier hvilken fil og linje det gjelder.

| Fil | Innhold |
|---|---|
| [`configuration.yaml`](../configuration.yaml) | Felles valg: mapper, Minecraft-versjon, målestokk og hvor hardt kildene spørres |
| `verdener/<navn>/verden.yaml` | Ett sted. Kan leses og kontrolleres nå, og bygges fra [AP-39](../ROADMAP.md#ap-39-områdene-ut-av-koden) |
| [`landprofiler/norge/kilder.yaml`](../src/minecraft_worlds/landprofiler/norge/kilder.yaml) | Kartkildene i Norge: adresser, datasett, projeksjon, lisens og kreditering |

Til AP-39 er ferdig, ligger Stjernøya, Seiland, Sørøya og Rognsund i `src/minecraft_worlds/omrader.py`.

## Se hva som gjelder

```bash
uv run minecraft-worlds vis stjernoya --skala 2
```

```text
navn                       Stjernøya   omrader.py
bygging.meter_per_blokk    2           kommandolinjen
bygging.fro                960         configuration.yaml, linje 23
minecraft.versjon          1.21.1      configuration.yaml, linje 16
kilder.n50.cachenavn       n50         landprofiler/norge/kilder.yaml, linje 31
```

## Hvilken verdi som vinner

Det siste stedet en verdi er satt, gjelder:

**standard** → **landprofil** → **`configuration.yaml`** → **verdener det arves fra** → **verdenen** → **kommandolinjen**

- Standardverdiene står i skjemaene. Adresser, versjoner og mapper har ingen standard og må stå i en fil.
- Lister erstattes. Unntaket er `geologi.soner`, `geologi.funn` og `rettelser`: der settes filene fra verdenene det arves fra, etter de egne.
- `navn`, `mappe`, `arver`, `utsnitt`, `kommuner`, `kontroll` og `start` gjelder ett sted og arves ikke. Ellers ville Rognsund fått arealkontrollen til Sørøya.
- Får `utsnitt` en ny `type`, byttes hele blokken ut.
- Mappene er regnet fra `configuration.yaml`. Det du gir på kommandolinjen, er regnet fra mappen du står i.

`configuration.yaml` finnes i mappen du står i, eller i den nærmeste over. En annen fil velges med `--konfigurasjon`.

## Et sted

Det minste som trengs, er et navn og et utsnitt:

```yaml
# verdener/grimstad/verden.yaml
skjema: 1
navn: Grimstad
utsnitt:
  type: radius
  punkt: {lat: 58.3405, lon: 8.5934}
  radius_m: 3000
```

Stjernøya, med verdiene som står i koden i dag:

```yaml
# verdener/stjernoya/verden.yaml
skjema: 1
navn: Stjernøya
mappe: Stjernoya
kommuner: ["5601"]
utsnitt:
  type: oy                          # landet som henger sammen med punktet
  punkt: {lat: 70.30, lon: 22.66}
  sokeboks: {vest: 21.90, sor: 70.08, ost: 23.35, nord: 70.52}
  margin_m: 1200
kontroll:
  areal_km2: {min: 190, maks: 280}  # stopper hvis høydedataene er ødelagt
start: {navn: Pollen, lat: 70.3414893, lon: 22.8356359}
minecraft:
  havniva_y: 62
geologi:
  standard: gabbro
  soner: [geologi.geojson]
```

| `utsnitt.type` | Andre nøkler |
|---|---|
| `oy` | `punkt`, `sokeboks`, og eventuelt `margin_m` |
| `radius` | `punkt`, `radius_m` |
| `boks` | `boks`, og eventuelt `margin_m` |
| `kommuner` | `kommuner`, og eventuelt `margin_m` |
| `ramme` | `senter`, `ramme_m`, og eventuelt `full_detalj` og `fastland` |

Alle nøklene er beskrevet i [`verden.schema.json`](../src/minecraft_worlds/konfigurasjon/skjema/verden.schema.json). Redigeringsprogrammer som forstår JSON Schema, kan bruke filen til å foreslå nøkler.

## Vanlige feil

| Skrevet | Melding |
|---|---|
| `kommuner: [0301]` | `verdener/oslo/verden.yaml, linje 3: kommuner[0] er 301, men skal være tekst. Kommunenummer er fire sifre i anførselstegn, for eksempel "0301".` |
| `komuner: ["0301"]` | `… linje 3: ukjent nøkkel «komuner». Mente du «kommuner»?` |
| `navn` to ganger | `… linje 3: nøkkelen «navn» står to ganger.` |
| `a` arver `b`, og `b` arver `a` | `… linje 4: arven går i ring: a → b → a.` |

Filene leses som YAML 1.2. Da er `no` og `ja` vanlig tekst, og bare `true` og `false` er ja og nei.

## Legge til en nøkkel

1. Skriv den inn i skjemaet, med beskrivelse. Enheten står i navnet: `margin_m`, `areal_km2`, `havniva_y`.
2. Bruk den i koden. En nøkkel som ikke gjør noe, skal ikke finnes.
3. Lag en test for en ugyldig verdi i `tests/enhet/test_konfigurasjon.py`.
