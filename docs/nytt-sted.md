# Lage et nytt sted

Et sted er en mappe i `verdener/` med filen `verden.yaml`. Du trenger ikke skrive kode. Denne veiledningen er skrevet mens Oslo, Grimstad og Bøverdalen i Lom ble laget, og tallene er målt der.

Alle valgene står i [konfigurasjon.md](konfigurasjon.md). Her er rekkefølgen, og det som er lett å gjøre feil.

## 1. Velg hvor stort

Begynn med noe lite. En radius på 800 m er nok til å se om stedet blir riktig, og tar noen minutter med nedlasting.

```bash
uv run minecraft-worlds ny oslo --punkt 59.9149,10.7370 --radius 800
```

Koordinatene er breddegrad og så lengdegrad, som i Google Maps og [norgeskart.no](https://www.norgeskart.no/). Får du beskjed om at stedet er utenfor Norge, har du trolig byttet dem om.

Når det lille området er bra, bytter du ut `utsnitt` med det du egentlig vil ha:

| Du vil ha | Bruk `type` |
|---|---|
| Et område rundt et punkt | `radius` |
| Et rektangel | `boks` |
| En hel øy | `oy` |
| Én eller flere kommuner | `kommuner` |
| En form du har tegnet | `polygon` |

## 2. Se hvor mye som må hentes

```bash
uv run minecraft-worlds hent oslo --plan
```

Høydene er det meste. Regn med rundt 27 MB for hver rute på 2 × 2 km, terreng og overflate til sammen, og med at rutene stikker utenfor stedet på alle kanter.

## 3. Hent, bygg og kontroller

```bash
uv run minecraft-worlds alt oslo
```

`alt` henter kartdataene, bygger verdenen, leser den ferdige verdenen og sammenligner den med kartet. Rapporten havner i `docs/kvalitet/`. Les hele rapporten. Den sier fra om det som må rettes, og viser også det som er lov, men ser rart ut.

## 4. Se på resultatet

Tall fanger ikke alt. Åpne `ut/<navn>_kart.png`, og se etter:

| Ser det slik ut | Så er det trolig |
|---|---|
| Flekker av berg i et vann, eller vann på et jorde | En feil i motoren. Meld fra, med koordinatene |
| Bygninger eller veier som mangler langs en kant | En kommune som ikke er med. `hent` sier fra om det |
| Hav der det skulle vært land utenfor kartet | Kanten når sjøen et sted. Sett `landskap: {utenfor: land}` |
| Trær høyt til fjells, eller bart berg i en skog | Grensene er lest feil av landskapet. De kan bestemmes, se [konfigurasjon.md](konfigurasjon.md#skog-fjell-og-snø) |

Loggen sier hvor fjellet begynner, og hvor høyt verdenen når.

## 5. Gjør det til ditt

- `start` er der spilleren begynner. Slå opp koordinatene i [stedsnavnregisteret](https://stadnamn.kartverket.no/), ikke fra hukommelsen.
- `rettelser` er hus, veier og skilt du tegner selv, se [rettelser.md](rettelser.md).
- `liv`, `batruter` og `reisemal` gir dyr, båter i rute og en reisebok. [Rognsund](../verdener/rognsund/verden.yaml) har alle tre.
- `geologi` er bergartene. Uten den er fjellet grå stein, og ingen bergart er påstått.

Ikke kopier `landskap` fra Finnmark til et sted lenger sør. Der står det at ingen trær vokser over 420 moh., og at ingen er over 16 m.

## Tre eksempler

| | [Oslo](../verdener/oslo/verden.yaml) | [Grimstad](../verdener/grimstad/verden.yaml) | [Bøverdalen](../verdener/lom/verden.yaml) |
|---|---|---|---|
| Område | 8 × 10 km, fra Bygdøy til Maridalsvannet | 8 × 6 km, byen og skjærgården | 6 × 12 km, fra dalbunnen til Galdhøpiggen |
| Å hente | 2,2 GB | 0,9 GB | 1,4 GB |
| Tid og minne, én prosess | 5,3 min, 1,1 GB | 1,6 min, 0,5 GB | 1,4 min, 0,7 GB |
| Bekker fra kartet | 54 km | 15 km | 49 km |
| Trær | 197 617 | 113 052 | 146 220 |
| Hus | 53 350 | 9145 | 651 |
| Fjellet begynner | 350 moh. | ikke noe fjell | 1200 moh. |
| Rapport | [oslo.md](kvalitet/oslo.md) | [grimstad.md](kvalitet/grimstad.md) | [lom.md](kvalitet/lom.md) |

De er definisjoner du kan bygge selv, og er ikke lagt ut ferdige. Kontrollen fant ikke noe som må rettes i noen av dem. Det som ikke er riktig ennå, er bergartene, og at alle trær er bjørk. Mange bekker i Oslo slutter midt i byen, og det gjør de i kartet også, for der går de i rør.
