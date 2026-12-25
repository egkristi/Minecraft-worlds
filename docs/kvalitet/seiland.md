# Kvalitetsrapport for Seiland

Målt 25.12.2026 på byggeversjon `99a7edbe2905`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.

8 704 × 10 752 blokker, 705 322 trær, 535 hus og 468 skilt. Én blokk er 4 meter.

Ingenting i kontrollen hindrer en publisering.

## Terreng

| Kontroll | Omfang | Resultat |
|---|---|---|
| Regionfiler | 357 filer | alle er der, hele og uendret |
| Høyde, lest i 1 m | 307 høydepunkter | median 1,0 m, 95 % innenfor 3,0 m |
| Kystlinje | 5 360 punkter | median 8 m, 95 % innenfor 8 m |
| Skjøter som går nord–sør, på land | 1 skjøter | høydesprang 0,64 blokker, mot 0,66 like ved |
| Skjøter som går øst–vest, på land | 2 skjøter | høydesprang 0,57 blokker, mot 0,61 like ved |
| Skjøter som går nord–sør, i sjøbunnen | 1 skjøter | høydesprang 0,15 blokker, mot 0,14 like ved |
| Skjøter som går øst–vest, i sjøbunnen | 2 skjøter | høydesprang 0,07 blokker, mot 0,08 like ved |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. En skjøt er god når spranget over den er like stort som like ved.

## Vann

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bekker og elver | 429 km | 100,0 % renner ned til havet eller ut av kartet. 0,0 % må opp én blokk, og 0,0 % mer enn det, det meste 1 blokker ved x=5685 z=5211 |
| Bekker som stopper | 1 vannløp | 0,0 % av lengden når ikke havet. 0 av dem ender i et vann uten utløp. Det lengste slutter ved x=3934 z=5358 |
| Vann over 5 000 m² som ikke er i kartet | 9 vann | 0,09 km² til sammen. Det største er 3,1 hektar, ved x=7237 z=6421 |

Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.

## Bygninger

| Kontroll | Omfang | Resultat |
|---|---|---|
| Registrerte bygninger | 517 punkter | 99,8 % har et hus innen 10 m, og 96,5 % ligger inne i huset. 1 mangler hus |
| Hus som står i vann | 516 hus | 0 har ferskvann på alle kanter |
| Størrelsen på store bygninger | 2 grunnflater fra 950 m² | 100,0 % har et hus på flaten. Huset dekker 99 % av den, regnet som median. 100 % har et hus mellom halvparten og det dobbelte av riktig størrelse |
| Retningen på store bygninger | 2 avlange | median 3° feil, og 100 % er innenfor 15° |

Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50. De er brukt der laserdataene ikke har hele taket, så de viser om husene er bygget riktig, ikke om kartet stemmer.

## Veier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bilveier | 38 km | 99,9 % av lengden er vei. 1 brudd: 1 av vann. Det lengste er 32 m, ved x=7542 z=1878 |
| Bilveier, stigning | over 100 m | 0,0 % er brattere enn 20 %. 1 steder går veien mer enn én blokk opp eller ned på én blokk |
| Bilveier, broer | 2 broer | 2 har dekke over alt vannet. Der de møter veien, er 100 % av endene innenfor én blokk, og det verste spranget er 0 |
| Stier | 22 km | 99,7 % av lengden er vei. 3 brudd: 3 av vann. Det lengste er 56 m, ved x=4292 z=7889 |
| Stier, stigning | over 100 m | 5,3 % er brattere enn 20 %. 2 steder går veien mer enn én blokk opp eller ned på én blokk |

Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.

## Trær

| Kontroll | Omfang | Resultat |
|---|---|---|
| Trær på feil sted | 705 318 trær | 0 i hus, 0 i vann, 0 midt på en bilvei og 0 midt på en sti |
| Løv på feil sted | 35 188 712 kolonner land | 0 inne i et hus. 0 har løv der det øverste jordlaget skulle vært (0,0 %) |

## Båter og kaier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Kaier | 20 kaier | 19 henger sammen med land. 1 gjør ikke det, det lengste stykket er 0 m |

Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten, og ved stoppene fra skroget.

## Avvik i kartet

| Avvik | Målt mot | Antall |
|---|---|---|
| Bekk som stopper | blokkene, som skal føre den til havet | 1 |
| Vann som ikke er i kartet | N50 | 9 |
| Registrert bygning uten hus | Matrikkelen | 1 |
| Brudd på bilvei | Vegnett | 1 |
| Brudd på sti | N50 | 3 |
| Kai uten land | blokkene rundt kaia | 1 |

Hvert av dem vises på stedet sitt i kartet på nettsiden, i laget *Avvik*.

## Kilder

| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |
|---|---|---|---|---|
| Terreng, kyst | nhm_dtm | 100,0 % av landet | – | 2026-12-22 |
| Dybder | emodnet | 60,2 % av sjøen | – | 2026-12-25 |
| Bilde | satellitt | 100,0 % av landet | – | 2026-12-22 |
| Vann, myr, skog, jorder | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Veier | vegnett | 100,0 % av kommunene | – | 2026-12-23 |
| Stier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Kaier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Bygningstyper | bygningspunkt | 100,0 % av kommunene | 2026-12-18 | 2026-12-23 |
| Grunnflater til store bygninger | n50 | 100,0 % av kommunene | – | 2026-12-23 |

Høydene er lest i 1 m for 100,0 % av landet, og i 4 m for resten. Der dybden ikke er målt, brukes det nærmeste målte punktet. Ingen reserver ble brukt.
