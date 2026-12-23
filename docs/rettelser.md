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
