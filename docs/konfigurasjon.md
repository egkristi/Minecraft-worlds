# Konfigurasjon

Alt som kan velges, står i YAML-filer. Feil i dem oppdages før noe lastes ned, og meldingen sier hvilken fil og linje det gjelder.

| Fil | Innhold |
|---|---|
| [`configuration.yaml`](../configuration.yaml) | Felles valg: mapper, Minecraft-versjon, målestokk og hvor hardt kildene spørres |
| [`verdener/<navn>/verden.yaml`](../verdener/stjernoya/verden.yaml) | Ett sted: hva som er med, geologi og rettelser |
| [`landprofiler/norge/kilder.yaml`](../src/minecraft_worlds/landprofiler/norge/kilder.yaml) | Kartkildene i Norge, og hvilke som gir hvert [kartlag](lag.md) |

## Se hva som gjelder

```bash
uv run minecraft-worlds vis stjernoya --skala 2
```

```text
navn                       Stjernøya   verdener/stjernoya/verden.yaml, linje 3
bygging.meter_per_blokk    2           kommandolinjen
bygging.fro                960         configuration.yaml, linje 22
minecraft.versjon          1.21.1      configuration.yaml, linje 15
kilder.n50.cachenavn       n50         landprofiler/norge/kilder.yaml, linje 53
```

## Hvilken verdi som vinner

Det siste stedet en verdi er satt, gjelder:

**standard** → **landprofil** → **`configuration.yaml`** → **verdener det arves fra** → **verdenen** → **kommandolinjen**

- Standardverdiene står i skjemaene. Adresser, versjoner og mapper har ingen standard og må stå i en fil.
- `kilder`, `lag` og `lisenser` kan endres i alle filene, også for én verden. Se [lag.md](lag.md#bruke-en-annen-kilde-ett-sted).
- Lister erstattes. Unntaket er `geologi.soner`, `geologi.funn` og `rettelser`: der settes filene fra verdenene det arves fra, etter de egne.
- `navn`, `mappe`, `arver`, `utsnitt`, `kommuner`, `kontroll`, `start`, `liv`, `batruter`, `reisemal`, `tekster`, `kart` og `kontrollert` gjelder ett sted og arves ikke. Ellers ville Rognsund fått arealkontrollen til Sørøya.
- Får `utsnitt` en ny `type`, byttes hele blokken ut.
- Mappene er regnet fra `configuration.yaml`. Det du gir på kommandolinjen, er regnet fra mappen du står i.

`configuration.yaml` finnes i mappen du står i, eller i den nærmeste over. En annen fil velges med `--konfigurasjon`.

## Forrige bygg av samme verden

Et eldre bygg i `ut/` blir liggende når det nye er ferdig. Det får navnet `Rognsund_1-4_gammel_<tid>`. Rognsund tar rundt 8 GB, så slett dem du ikke trenger.

Med `--overskriv` erstattes det i stedet:

```bash
uv run minecraft-worlds bygg rognsund --overskriv
```

Det eldre slettes først når det nye er på plass. Avbrytes byggingen, er det urørt. Kopier som alt heter `_gammel_`, blir liggende.

Skal det alltid være slik, sett `bygging: {overskriv: true}` i `configuration.yaml` eller i `verden.yaml`.

Valget gjelder bare `ut/`. En verden som ligger i Minecraft, blir aldri overskrevet av `--saves`.

## Et nytt sted

```bash
uv run minecraft-worlds ny mitt_sted --punkt 58.3405,8.5934 --radius 1000
uv run minecraft-worlds alt mitt_sted
```

`ny` lager mappen `verdener/<navn>/` med en gyldig `verden.yaml`, og endrer aldri en mappe som finnes. [Veiledningen](nytt-sted.md) tar deg gjennom resten.

Det minste som trengs, er et navn og et utsnitt:

```yaml
# verdener/mitt_sted/verden.yaml
skjema: 1
navn: Mitt sted
utsnitt:
  type: radius
  punkt: {lat: 58.3405, lon: 8.5934}
  radius_m: 3000
```

Stjernøya har også eget startpunkt, en kontroll av arealet, og bergartssoner:

```yaml
# verdener/stjernoya/verden.yaml
skjema: 1
navn: Stjernøya
mappe: Stjernoya
kommuner: ["5601", "5614", "5616"]  # uten listen slås de opp hos Kartverket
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
rettelser: [rettelser.geojson]
```

| `utsnitt.type` | Andre nøkler |
|---|---|
| `oy` | `punkt`, `sokeboks`, og eventuelt `margin_m` |
| `radius` | `punkt`, `radius_m` |
| `boks` | `boks`, og eventuelt `margin_m` |
| `kommuner` | `kommuner`, og eventuelt `margin_m`. Land i andre kommuner blir hav |
| `polygon` | `polygon`, en GeoJSON-fil, og eventuelt `margin_m`. Land utenfor blir hav |
| `ramme` | `senter`, `ramme_m`, og eventuelt `full_detalj` og `fastland` |

Uten `kommuner` øverst i filen slås de opp hos Kartverket. Står de der, sier `hent` fra om noen mangler. Uten `start` begynner spilleren midt i utsnittet. Uten `geologi` er fjellet vanlig grå stein, uten at noen bergart er påstått.

En `ramme` er for store områder med flere øyer. [Rognsund](../verdener/rognsund/verden.yaml) er eksempelet.

### Store verdener

En verden på mer enn 200 millioner kolonner får ikke plass i minnet, og bygges i ruter av seg selv. Det er 57 × 57 km i 1:4. Avbrytes byggingen, fortsetter den der den slapp.

En mindre verden kan også deles, for eksempel når maskinen har lite minne:

```yaml
bygging:
  ruter: {regioner: 10, overlapp_blokker: 256}   # 10 × 10 regioner om gangen. 256 blokker er 1 km i 1:4
```

Terreng, vann, veier og hus blir de samme. Steinsorter, planter og trær uten målt høyde trekkes for hver rute, så de blir andre enn i ett stykke. Får alt plass i én rute, deles det ikke.

Stjernøya, med 37 millioner kolonner i ett stykke, brukte 2,8 GB minne. Seiland og Sørøya i ruter på 10 × 10 regioner brukte 3,3 GB, selv om Sørøya er fem ganger så stor.

### Skog, fjell og snø

Uten noe i `verden.yaml` leses grensene av landskapet: Fjellet begynner der mindre enn halvparten av landet er grønt i satellittbildet. I fjellet er en topp i laserdataene et tre bare når den står innen 100 m fra skogen, for ellers er den oftest en stein. Hvite flater er snø bare i fjellet. Trær kan være 50 m, men topper over 16 m må stå i skog, for ellers er de master, spir og kraner. De høyeste trærne som er målt i Norge, er [to graner på 47 m i Sogn](https://www.nationen.no/karet-norgeshoyeste/s/23-148-786175803277986504).

Hver grense kan bestemmes. Slik er de fire verdenene i Finnmark:

```yaml
landskap:
  traer: {hoyeste_m: 16, tregrense_moh: 420}   # slag: gran gir granskog i stedet for bjørk
  fjell_fra_moh: 250
  sno_fra_moh: 200
  utenfor: hav
  bygarder: false
  bekker: beregnet
```

### Byer

Der bygningene står tett, får de form og høyde fra laserdataene: flate tak i riktig høyde, vinduer i veggene, bakgårder, og farge på taket fra satellittbildet. Det som er høyt og ikke grønt i bildet, er en bygning når det står en registrert bygning der, og ellers ingenting. Trærne i parkene er grønne, og blir stående.

Hus som står hver for seg, får vanlig størrelse for typen, som ellers. `landskap.bygarder: false` slår det av for hele stedet.

### Bekker

Bekkene kommer fra kartet. Hver av dem følger bunnen av dalen, renner nedover, og slutter der den gjør det i kartet. I en by er det som regel der den går i rør.

Har ikke kartet bekker, beregnes de av hvor terrenget samler vann. Slik er det også med `landskap.bekker: beregnet`, som de fire verdenene i Finnmark har. Beregnede bekker når alltid havet, men noen av dem finnes ikke i virkeligheten.

### Havnivået, og det som er utenfor kartet

Havet ligger på y 62, som i en vanlig verden, eller så mye lavere som fjellene trenger for å få plass. Er det ikke noe hav på kartet, kan nivået ligge under bunnen av verdenen. `minecraft.havniva_y` bestemmer det selv.

Når kanten av kartet når sjøen, fortsetter havet utenfor. Ellers er det flatt land der, midt i høydene langs kanten. `landskap.utenfor` kan være `hav`, `land` eller `tomt`.

### Høye fjell

Minecraft har plass til 276 blokker over havet når havnivået er 44. I 1:4 er det 1100 m. En verden som ikke får plass, får utvidet byggehøyde. Skal den holde seg i den vanlige, kan toppene dempes:

```yaml
landskap:
  demp_topper: {over_moh: 1000, faktor: 0.36}    # 1500 m blir 1180 m
```

Med `gjelder: fastland` beholder øyene i `full_detalj.oyer` høydene sine.

Alle nøklene er beskrevet i [`verden.schema.json`](../src/minecraft_worlds/konfigurasjon/skjema/verden.schema.json). Redigeringsprogrammer som forstår JSON Schema, kan bruke filen til å foreslå nøkler.

## Filene i mappen

Navnene velger du selv, og de må stå i `verden.yaml`.

| Nøkkel | Innhold | Skjema |
|---|---|---|
| `geologi.soner` | GeoJSON. Et punkt med `radius_m`, eller en linje med `halv_bredde_m`, og en `bergart`. De siste tegnes oppå | [`soner`](../src/minecraft_worlds/konfigurasjon/skjema/soner.schema.json) |
| `geologi.funn` | GeoJSON. Punkter med `navn` og `blokk`. Blokken settes ved nærmeste strand | [`funn`](../src/minecraft_worlds/konfigurasjon/skjema/funn.schema.json) |
| `rettelser` | GeoJSON. Egne hus, veier, kaier og skilt, se [rettelser.md](rettelser.md) | [`rettelser`](../src/minecraft_worlds/konfigurasjon/skjema/rettelser.schema.json) |
| `kontrollert` | GeoJSON. Områder noen har gått over for hånd, med `dato` og `merknad`. De vises i nettkartet, i laget *Avvik* | [`kontrollert`](../src/minecraft_worlds/konfigurasjon/skjema/kontrollert.schema.json) |
| `utsnitt.polygon` | GeoJSON. Én eller flere flater | [`polygon`](../src/minecraft_worlds/konfigurasjon/skjema/polygon.schema.json) |
| `liv` | YAML. Hvaler, båter og dyr, og områdene de trekkes i | [`liv`](../src/minecraft_worlds/konfigurasjon/skjema/liv.schema.json) |
| `batruter` | YAML. Kaier, og båtene som går mellom dem | [`ruter`](../src/minecraft_worlds/konfigurasjon/skjema/ruter.schema.json) |
| `reisemal` | YAML. Stedene i reiseboka, etter stedsnummer | [`reisemal`](../src/minecraft_worlds/konfigurasjon/skjema/reisemal.schema.json) |
| `tekster` | YAML. Sidene først i reiseboka, og teksten i `KILDER.txt` | [`tekster`](../src/minecraft_worlds/konfigurasjon/skjema/tekster.schema.json) |

Med noen av de fire siste, eller `kart`, får verdenen datapakke, reisebok og data til nettkartet. En `ramme` får det alltid. `--utsnitt` bygger bare landskapet. Rekkefølgen i `liv` er en del av resultatet: flyttes en linje, trekkes nye steder for alt som kommer etter.

GeoJSON skriver lengdegrad før breddegrad. Ligger noe mer enn 500 km fra stedet, stopper byggingen og sier fra om at de kan være byttet om.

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

Ingen steder nevnes i `src/`, heller ikke i skjemaene og hjelpetekstene. En test kontrollerer det.
