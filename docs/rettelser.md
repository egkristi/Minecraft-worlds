# Egne rettelser

Legg hus, veier, kaier og skilt som mangler, i `rettelser.geojson` i mappen til verdenen, for eksempel
`verdener/stjernoya/rettelser.geojson`. Filen må stå i `rettelser` i `verden.yaml`. Den leses ved neste bygg, og gjelder også
verdener som arver fra denne. GeoJSON skriver lengdegrad først.

Tegn den gjerne i [geojson.io](https://geojson.io), og gi hvert objekt en egenskap `type`:

| `type` | Geometri | Virkning |
|---|---|---|
| `hus` | flate | Setter opp et hus som laserdataene ikke fant |
| `fjern_hus` | flate | Fjerner hus som er feiltolket, for eksempel store steiner |
| `vann`, `skog`, `myr`, `berg` | flate | Bestemmer hva som dekker bakken |
| `veg`, `sti`, `bekk`, `kai` | linje | Legger inn en linje |
| `skilt` | punkt | Skilt med teksten i `navn`, og `samisk` på baksiden |

```json
{"type": "FeatureCollection", "features": [
  {"type": "Feature", "properties": {"type": "skilt", "navn": "Gamle Pollen"},
   "geometry": {"type": "Point", "coordinates": [22.8356, 70.3415]}}
]}
```

## Forslag fra kartet

Du trenger ikke kunne GeoJSON for å melde fra. Velg et sted i [kartet](https://egkristi.github.io/Minecraft-worlds/docs/), trykk
**Meld feil her**, og send forslagene på GitHub. Hver verden har sin egen liste, og den forsvinner når siden lukkes.

| | Rettelse | Observasjon |
|---|---|---|
| Hva | Skilt, hus, kai eller vei, plassert eller tegnet i kartet | «Noe annet», beskrevet med ord |
| Form | GeoJSON som er gyldig etter skjemaet over | Tekst med sted og koordinater i saken på GitHub |
| Videre | Kontrolleres, og limes inn i `rettelser.geojson` for verdenen | Noen må finne ut hva som er galt, og rette koden eller tegne en rettelse |

Ingenting av dette endrer en verden av seg selv. En rettelse gjelder først når den ligger i `rettelser.geojson`.
