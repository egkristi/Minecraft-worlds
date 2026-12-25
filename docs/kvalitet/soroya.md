# Kvalitetsrapport for Sørøya

Målt 25.12.2026 på byggeversjon `62708cc2fde1`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.

15 360 × 12 288 blokker, 517 747 trær, 1 801 hus og 952 skilt. Én blokk er 4 meter.

Ingenting i kontrollen hindrer en publisering.

## Terreng

| Kontroll | Omfang | Resultat |
|---|---|---|
| Regionfiler | 720 filer | alle er der, hele og uendret |
| Høyde, lest i 1 m | 588 høydepunkter | median 1,0 m, 95 % innenfor 3,0 m |
| Kystlinje | 15 512 punkter | median 8 m, 95 % innenfor 8 m |
| Skjøter som går nord–sør, på land | 2 skjøter | høydesprang 0,63 blokker, mot 0,61 like ved |
| Skjøter som går øst–vest, på land | 2 skjøter | høydesprang 0,59 blokker, mot 0,60 like ved |
| Skjøter som går nord–sør, i sjøbunnen | 2 skjøter | høydesprang 0,10 blokker, mot 0,08 like ved |
| Skjøter som går øst–vest, i sjøbunnen | 2 skjøter | høydesprang 0,05 blokker, mot 0,05 like ved |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. En skjøt er god når spranget over den er like stort som like ved.

## Vann

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bekker og elver | 480 km | 99,9 % renner ned til havet eller ut av kartet. 0,0 % må opp én blokk, og 0,0 % mer enn det, det meste 2 blokker ved x=3452 z=9074 |
| Bekker som stopper | 8 vannløp | 0,1 % av lengden når ikke havet. 0 av dem ender i et vann uten utløp. Det lengste slutter ved x=6647 z=7707 |
| Vann over 5 000 m² som ikke er i kartet | 12 vann | 0,14 km² til sammen. Det største er 3,1 hektar, ved x=11645 z=7197 |

Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.

## Bygninger

| Kontroll | Omfang | Resultat |
|---|---|---|
| Registrerte bygninger | 1 836 punkter | 99,9 % har et hus innen 10 m, og 94,7 % ligger inne i huset. 1 mangler hus |
| Hus som står i vann | 1 655 hus | 0 har ferskvann på alle kanter |
| Størrelsen på store bygninger | 11 grunnflater fra 903 m² | 100,0 % har et hus på flaten. Huset dekker 96 % av den, regnet som median. 100 % har et hus mellom halvparten og det dobbelte av riktig størrelse |
| Retningen på store bygninger | 10 avlange | median 8° feil, og 70 % er innenfor 15° |

Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50. De er brukt der laserdataene ikke har hele taket, så de viser om husene er bygget riktig, ikke om kartet stemmer.

## Veier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bilveier | 158 km | 100,0 % av lengden er vei. 2 brudd: 2 av vann. Det lengste er 32 m, ved x=3747 z=8402 |
| Bilveier, stigning | over 100 m | 0,6 % er brattere enn 20 %. 0 steder går veien mer enn én blokk opp eller ned på én blokk |
| Bilveier, broer | 9 broer | 9 har dekke over alt vannet. Der de møter veien, er 100 % av endene innenfor én blokk, og det verste spranget er 1 |
| Stier | 149 km | 100,0 % av lengden er vei. 4 brudd: 4 av vann. Det lengste er 16 m, ved x=13323 z=3317 |
| Stier, stigning | over 100 m | 4,3 % er brattere enn 20 %. 13 steder går veien mer enn én blokk opp eller ned på én blokk |

Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.

## Trær

| Kontroll | Omfang | Resultat |
|---|---|---|
| Trær på feil sted | 517 738 trær | 0 i hus, 0 i vann, 0 midt på en bilvei og 0 midt på en sti |
| Løv på feil sted | 49 093 500 kolonner land | 0 inne i et hus. 0 har løv der det øverste jordlaget skulle vært (0,0 %) |

## Båter og kaier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Kaier | 57 kaier | 54 henger sammen med land. 3 gjør ikke det, det lengste stykket er 11 m |

Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten, og ved stoppene fra skroget.

## Avvik i kartet

| Avvik | Målt mot | Antall |
|---|---|---|
| Bekk som stopper | blokkene, som skal føre den til havet | 8 |
| Vann som ikke er i kartet | N50 | 12 |
| Registrert bygning uten hus | Matrikkelen | 1 |
| Brudd på bilvei | Vegnett | 2 |
| Brudd på sti | N50 | 4 |
| Kai uten land | blokkene rundt kaia | 3 |

Hvert av dem vises på stedet sitt i kartet på nettsiden, i laget *Avvik*.

## Kilder

| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |
|---|---|---|---|---|
| Terreng, kyst | nhm_dtm | 100,0 % av landet | – | 2026-12-25 |
| Dybder | emodnet | 87,5 % av sjøen | – | 2026-12-25 |
| Bilde | satellitt | 100,0 % av landet | – | 2026-12-22 |
| Vann, myr, skog, jorder | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Veier | vegnett | 100,0 % av kommunene | – | 2026-12-23 |
| Stier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Kaier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Bygningstyper | bygningspunkt | 100,0 % av kommunene | – | 2026-12-23 |
| Grunnflater til store bygninger | n50 | 100,0 % av kommunene | – | 2026-12-23 |

Høydene er lest i 1 m for 100,0 % av landet, og i 4 m for resten. Der dybden ikke er målt, brukes det nærmeste målte punktet. Ingen reserver ble brukt.
