# Kvalitetsrapport for Stjernøya

Målt 25.12.2026 på byggeversjon `1e868ebbae38`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.

7 168 × 5 120 blokker, 432 002 trær, 701 hus og 284 skilt. Én blokk er 4 meter.

Ingenting i kontrollen hindrer en publisering.

## Terreng

| Kontroll | Omfang | Resultat |
|---|---|---|
| Regionfiler | 140 filer | alle er der, hele og uendret |
| Høyde, lest i 1 m | 164 høydepunkter | median 1,0 m, 95 % innenfor 3,0 m |
| Kystlinje | 2 920 punkter | median 8 m, 95 % innenfor 8 m |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. En skjøt er god når spranget over den er like stort som like ved.

## Vann

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bekker og elver | 171 km | 99,9 % renner ned til havet eller ut av kartet. 0,1 % må opp én blokk, og 0,0 % mer enn det, det meste 2 blokker ved x=1560 z=2719 |
| Bekker som stopper | 0 vannløp | 0,0 % av lengden når ikke havet. 0 av dem ender i et vann uten utløp |
| Vann over 5 000 m² som ikke er i kartet | 0 vann | alle finnes i kartet |

Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.

## Bygninger

| Kontroll | Omfang | Resultat |
|---|---|---|
| Registrerte bygninger | 140 punkter | 99,3 % har et hus innen 10 m, og 95,7 % ligger inne i huset. 1 mangler hus |
| Hus som står i vann | 144 hus | 0 har ferskvann på alle kanter |
| Størrelsen på store bygninger | 3 grunnflater fra 1 085 m² | 100,0 % har et hus på flaten. Huset dekker 100 % av den, regnet som median. 100 % har et hus mellom halvparten og det dobbelte av riktig størrelse |
| Retningen på store bygninger | 3 avlange | median 2° feil, og 67 % er innenfor 15° |

Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50. De er brukt der laserdataene ikke har hele taket, så de viser om husene er bygget riktig, ikke om kartet stemmer.

## Veier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bilveier | 7 km | 100,0 % av lengden er vei. 0 brudd |
| Bilveier, stigning | over 100 m | 0,0 % er brattere enn 20 %. 0 steder går veien mer enn én blokk opp eller ned på én blokk |
| Stier | 12 km | 100,0 % av lengden er vei. 0 brudd |
| Stier, stigning | over 100 m | 9,6 % er brattere enn 20 %. 3 steder går veien mer enn én blokk opp eller ned på én blokk |

Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.

## Trær

| Kontroll | Omfang | Resultat |
|---|---|---|
| Trær på feil sted | 431 998 trær | 0 i hus, 0 i vann, 0 midt på en bilvei og 0 midt på en sti |
| Løv på feil sted | 15 094 271 kolonner land | 0 inne i et hus. 0 har løv der det øverste jordlaget skulle vært (0,0 %) |

## Båter og kaier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Kaier | 10 kaier | 10 henger sammen med land. 0 gjør ikke det |

Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten, og ved stoppene fra skroget.

## Avvik i kartet

| Avvik | Målt mot | Antall |
|---|---|---|
| Registrert bygning uten hus | Matrikkelen | 1 |

Hvert av dem vises på stedet sitt i kartet på nettsiden, i laget *Avvik*.

## Kilder

| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |
|---|---|---|---|---|
| Terreng, kyst | nhm_dtm | 100,0 % av landet | – | 2026-12-22 |
| Dybder | emodnet | 78,6 % av sjøen | – | 2026-12-22 |
| Bilde | satellitt | 100,0 % av landet | 2017-08-17 | 2026-12-22 |
| Vann, myr, skog, jorder | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Veier | vegnett | 100,0 % av kommunene | – | 2026-12-23 |
| Stier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Kaier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Bygningstyper | bygningspunkt | 100,0 % av kommunene | 2026-12-18 | 2026-12-23 |
| Grunnflater til store bygninger | n50 | 100,0 % av kommunene | – | 2026-12-23 |

Høydene er lest i 1 m for 100,0 % av landet, og i 4 m for resten. Der dybden ikke er målt, brukes det nærmeste målte punktet. Ingen reserver ble brukt.
