# Fra Java til Bedrock

Verdenene er laget for Minecraft Java Edition. Med [Chunker](https://github.com/HiveGamesOSS/Chunker) kan de gjøres om til Bedrock Edition, som brukes på mobil, nettbrett, konsoll og i Minecraft for Windows. Chunker er gratis, har åpen kildekode (MIT) og er omtalt i [Microsofts dokumentasjon](https://learn.microsoft.com/en-us/minecraft/creator/documents/chunkeroverview).

**Landskapet blir med. Dyr, båter og reiseboka gjør det ikke.** Den originale verdenen endres ikke.

Konverteringen er prøvd og målt, se [målingene](#målinger). Resultatet er ikke åpnet i Bedrock ennå. Prøver du, så [skriv gjerne en sak](https://github.com/egkristi/Minecraft-worlds/issues) om hvordan det gikk.

## Hva som blir med

| | Blir med | Merknad |
|---|---|---|
| Terreng, sjøbunn, skog, hus, veier og kaier | Ja | Alle blokktyper var like etter konvertering til Bedrock og tilbake |
| Skilt | Ja | Teksten på begge sider, også samiske bokstaver |
| Startsted, navn og kreativ modus | Ja | Koordinatene er de samme, så [kartet](https://egkristi.github.io/Minecraft-worlds/docs/) stemmer fortsatt |
| Dyr, hvaler, fugler og fisk | Nei | Chunker konverterer ikke entiteter |
| Båter, ferger, robåter, fyrlykter og oppdrettsanlegg | Nei | De er også entiteter |
| Reiseboka, menyene, båtrutene, nordlys og vær | Nei | De ligger i en datapakke, og den virker bare i Java |
| Åpen sjø der verdenen ikke er bygget | Nei | Blir tomrom, se [under](#sjøen-som-forsvinner) |

## Slik gjør du det

Begynn med Stjernøya. Den er minst, og viser om alt virker hos deg.

1. Last ned og pakk ut verdenen, eller bygg den selv, se [README](../README.md).
2. Last ned Chunker fra [utgivelsene på GitHub](https://github.com/HiveGamesOSS/Chunker/releases). Den finnes for Windows, macOS og Linux.
3. Start Chunker, og velg mappen som har `level.dat` i seg.
4. Velg en Bedrock-versjon som er lik eller eldre enn spillet ditt, og trykk **Convert**.
5. Trykk **Save** når den er ferdig. Du får en `.mcworld`-fil.

Chunker bruker opptil 75 % av minnet. Vil du gi den en annen grense, start den med for eksempel `Chunker.exe -Xmx8G`.

### Åpne verdenen i Bedrock

| Spiller på | Gjør dette |
|---|---|
| Windows | Dobbeltklikk på `.mcworld`-filen. Verdenen dukker opp i listen |
| Android | Trykk på filen i Filer-appen, og velg Minecraft |
| iPhone og iPad | Trykk på filen i Filer-appen. Skjer det ingenting, trykk **Del** og velg Minecraft |
| Xbox, PlayStation og Switch | Konsollene kan ikke åpne filen. Åpne den på en av enhetene over, og [last den opp til et Realm](https://help-redesign.zendesk.com/hc/en-us/articles/38965567426701) som konsollen også bruker |

Fremgangsmåten er hentet fra [denne veiledningen](https://arnismc.com/guides/import-minecraft-world.html). Et Realm er et abonnement. [Hjelpesiden om opplasting](https://help-redesign.zendesk.com/hc/en-us/articles/37836030141197) oppgir ingen størrelsesgrense, men spillere [melder om problemer med store verdener](https://feedback.minecraft.net/hc/en-us/community/posts/40177272731917).

For å reise til et sted, kopier `/tp`-kommandoen fra kartet og lim den inn i chatten. Juksekoder er slått på i den konverterte verdenen.

## Fra kommandolinjen

Krever Java 17 eller nyere, og `chunker-cli`-filen fra de samme utgivelsene.

```bash
java -jar chunker-cli-VERSJON.jar -f ?          # viser formatene du kan velge
java -Xmx4g -jar chunker-cli-VERSJON.jar -i ut/Stjernoya_1-4 -f BEDROCK_1_21_130 -o ut/Stjernoya_bedrock
```

Resultatet er en mappe. Pakk innholdet, ikke selve mappen, og gi filen endelsen `.mcworld`:

```bash
cd ut/Stjernoya_bedrock && zip -r ../Stjernoya.mcworld .
```

### Bare en del av verdenen

Hele Rognsund tar rundt to timer. Med `-p` tar du med bare et område. Området oppgis i chunker: del koordinatene fra kartet på 16, og rund ned.

Denne filen, `omrade.json`, tar med 16 × 16 km rundt startstedet i Rognsund:

```json
{"configs": {"minecraft:overworld": {"include": true, "regions": [
  {"minChunkX": 1101, "minChunkZ": 884, "maxChunkX": 1356, "maxChunkZ": 1139}
]}}}
```

```bash
java -Xmx4g -jar chunker-cli-VERSJON.jar -i ut/Rognsund_1-4 -f BEDROCK_1_21_130 -p omrade.json -o ut/Rognsund_bedrock
```

Se etter at resultatet ble mindre. Er det skrevet noe annet enn `minecraft:overworld`, tar Chunker med hele verdenen uten å si fra. I appen finner du det samme valget under **Advanced Mode**, i fanen **Dimensions/Pruning**.

Utenfor området blir det tomrom.

## Begrensninger

### Sjøen som forsvinner

I Java lager spillet åpen sjø der verdenen ikke er bygget. Den innstillingen følger ikke med til Bedrock, så der blir det tomrom. For Stjernøya gjelder det bare utenfor kanten av kartet. I Rognsund er 71 % av kartet bygget, og resten, som er åpent hav, blir borte.

### Høye fjell i 1:1

Verdenene i 1:4 holder seg innenfor vanlig byggehøyde, som er y = 319. I 1:1 blir fjell over omtrent 250 meter høyere enn det. Chunker tar vare på blokkene, men Bedrock [viser dem ikke](https://learn.microsoft.com/en-us/minecraft/creator/documents/datadrivenoverworldheight). Høyden kan økes til 512 med en atferdspakke. Det er ikke prøvd her, og er for lite til de høyeste fjellene.

## Målinger

Målt 24. desember 2026 med Chunker 1.22.1, bygget fra kildekoden, på en maskin med to prosessorkjerner.

| Verden | Størrelse i Java | I Bedrock | Som `.mcworld` | Tid | Minnegrense |
|---|---|---|---|---|---|
| Stjernøya, hele | 562 MB | 120 MB | 108 MB | 7 min | 3 GB |
| Rognsund, hele | 8,1 GB | 1,7 GB | 1,5 GB | 1 t 56 min | 4 GB |
| Rognsund, 16 × 16 km | – | 50 MB | 44 MB | 4 min | 1,5 GB |
| Store Kvalfjord, 6 × 6 km | 38 MB | 8 MB | – | 20 s | 4 GB |

Fire steder er konvertert tilbake til Java og sammenlignet med originalen, blokk for blokk:

| Sted | Blokker | Ulik blokktype | Skilt med hel tekst |
|---|---|---|---|
| Store Kvalfjord, 1:4 | 201 millioner, i to av ni regioner | 0 | 76 av 76 |
| Rognsund, 1:4, tre regioner spredt i verdenen | 302 millioner | 0 | 8 av 8 |
| Pollen, 1:1 | 403 millioner | 0 | 10 av 10 |
| Kjerringa på Stjernøya, 1:1 | 298 millioner | 0 | 1 av 1 |

Det eneste som skiller, er egenskaper som ikke synes på blokkene: retningen på dypskifer, og tellere i bjørkeløv og tare. Noen steder har biomene andre verdier etter turen fram og tilbake. Hva det betyr for utseendet, er ikke undersøkt.

På fem skilt med lange navn sto teksten én linje lavere etterpå. Det skjer på vei tilbake til Java. I Bedrock-filene er linjene uendret.

På Kjerringa, 958 moh., ligger alle blokkene i filene, men toppen er for høy til å vises i Bedrock.
