# Kvalitetsrapport for Bøverdalen

Målt 25.12.2026 på byggeversjon `f41b575183dc`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.

1 536 × 3 072 blokker, 146 220 trær, 651 hus og 63 skilt. Én blokk er 4 meter.

Ingenting i kontrollen hindrer en publisering.

## Terreng

| Kontroll | Omfang | Resultat |
|---|---|---|
| Regionfiler | 18 filer | alle er der, hele og uendret |
| Høyde, lest i 1 m | 48 høydepunkter | median 2,0 m, 95 % innenfor 4,0 m |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. En skjøt er god når spranget over den er like stort som like ved.

## Vann

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bekker og elver | 42 km | 96,9 % renner ned til havet eller ut av kartet. 0,1 % må opp én blokk, og 0,0 % mer enn det, det meste 1 blokker ved x=141 z=344 |
| Bekker som stopper | 0 vannløp | 0,0 % av lengden når ikke havet. 0 av dem ender i et vann uten utløp |
| Bekker som slutter i kartet | 3 vannløp | 3,0 % av lengden når ikke havet, men slutter der bekken gjør det i kartet. Der går den som regel i rør |
| Vann over 5 000 m² som ikke er i kartet | 1 vann | 0,01 km² til sammen. Det største er 0,5 hektar, ved x=219 z=2856 |

Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.

## Bygninger

| Kontroll | Omfang | Resultat |
|---|---|---|
| Registrerte bygninger | 463 punkter | 100,0 % har et hus innen 10 m, og 93,5 % ligger inne i huset. 0 mangler hus |
| Hus som står i vann | 494 hus | 0 har ferskvann på alle kanter |

Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50. De er brukt der laserdataene ikke har hele taket, så de viser om husene er bygget riktig, ikke om kartet stemmer.

## Veier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bilveier | 49 km | 100,0 % av lengden er vei. 2 brudd: 1 av vann, 1 av annet. Det lengste er 8 m, ved x=790 z=560 |
| Bilveier, stigning | over 100 m | 1,2 % er brattere enn 20 %. 2 steder går veien mer enn én blokk opp eller ned på én blokk |
| Bilveier, broer | 11 broer | 10 har dekke over alt vannet. Der de møter veien, er 100 % av endene innenfor én blokk, og det verste spranget er 1 |
| Stier | 28 km | 99,7 % av lengden er vei. 2 brudd: 2 av vann. Det lengste er 40 m, ved x=1196 z=1645 |
| Stier, stigning | over 100 m | 15,6 % er brattere enn 20 %. 1 steder går veien mer enn én blokk opp eller ned på én blokk |

Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.

## Trær

| Kontroll | Omfang | Resultat |
|---|---|---|
| Trær på feil sted | 146 220 trær | 0 i hus, 0 i vann, 0 midt på en bilvei og 0 midt på en sti |
| Løv på feil sted | 4 654 255 kolonner land | 0 inne i et hus. 0 har løv der det øverste jordlaget skulle vært (0,0 %) |

## Avvik i kartet

| Avvik | Målt mot | Antall |
|---|---|---|
| Vann som ikke er i kartet | N50 | 1 |
| Brudd på bilvei | Vegnett | 2 |
| Brudd på sti | N50 | 2 |
| Bro med hull | Vegnett | 1 |

## Kilder

| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |
|---|---|---|---|---|
| Terreng, kyst | nhm_dtm | 100,0 % av landet | – | 2026-12-25 |
| Dybder | emodnet | 0,0 % av sjøen | – | 2026-12-25 |
| Bilde | satellitt | 100,0 % av landet | 2017-08-17 | 2026-12-25 |
| Vann, myr, skog, jorder | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |
| Veier | vegnett | 100,0 % av kommunene | 2026-12-22 | 2026-12-25 |
| Stier | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |
| Bygningstyper | bygningspunkt | 100,0 % av kommunene | 2026-12-18 | 2026-12-25 |
| Grunnflater til store bygninger | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |

Høydene er lest i 1 m for 100,0 % av landet, og i 4 m for resten. Der dybden ikke er målt, brukes det nærmeste målte punktet. Ingen reserver ble brukt.
