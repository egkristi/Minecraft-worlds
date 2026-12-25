# Kvalitetsrapport for Grimstad

Målt 25.12.2026 på byggeversjon `f41b575183dc`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.

2 048 × 1 536 blokker, 113 052 trær, 9 145 hus og 122 skilt. Én blokk er 4 meter.

Ingenting i kontrollen hindrer en publisering.

## Terreng

| Kontroll | Omfang | Resultat |
|---|---|---|
| Regionfiler | 12 filer | alle er der, hele og uendret |
| Høyde, lest i 1 m | 65 høydepunkter | median 1,0 m, 95 % innenfor 3,0 m |
| Kystlinje | 1 632 punkter | median 8 m, 95 % innenfor 8 m |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. En skjøt er god når spranget over den er like stort som like ved.

## Vann

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bekker og elver | 11 km | 64,7 % renner ned til havet eller ut av kartet. 0,8 % må opp én blokk, og 0,0 % mer enn det, det meste 1 blokker ved x=1036 z=115 |
| Bekker som stopper | 1 vannløp | 7,4 % av lengden når ikke havet. 1 av dem ender i et vann uten utløp. Det lengste slutter ved x=866 z=13 |
| Bekker som slutter i kartet | 2 vannløp | 27,1 % av lengden når ikke havet, men slutter der bekken gjør det i kartet. Der går den som regel i rør |
| Vann over 5 000 m² som ikke er i kartet | 0 vann | alle finnes i kartet |

Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.

## Bygninger

| Kontroll | Omfang | Resultat |
|---|---|---|
| Registrerte bygninger | 9 246 punkter | 100,0 % har et hus innen 10 m, og 92,2 % ligger inne i huset. 3 mangler hus |
| Hus som står i vann | 7 301 hus | 0 har ferskvann på alle kanter |
| Størrelsen på store bygninger | 123 grunnflater fra 493 m² | 100,0 % har et hus på flaten. Huset dekker 100 % av den, regnet som median. 84 % har et hus mellom halvparten og det dobbelte av riktig størrelse |
| Retningen på store bygninger | 91 avlange | median 5° feil, og 75 % er innenfor 15° |

Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50. De er brukt der laserdataene ikke har hele taket, så de viser om husene er bygget riktig, ikke om kartet stemmer.

## Veier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bilveier | 257 km | 100,0 % av lengden er vei. 5 brudd: 5 av vann. Det lengste er 8 m, ved x=1759 z=522 |
| Bilveier, stigning | over 100 m | 0,1 % er brattere enn 20 %. 1 steder går veien mer enn én blokk opp eller ned på én blokk |
| Bilveier, broer | 17 broer | 17 har dekke over alt vannet. Der de møter veien, er 100 % av endene innenfor én blokk, og det verste spranget er 0 |
| Stier | 71 km | 100,0 % av lengden er vei. 3 brudd: 3 av vann. Det lengste er 4 m, ved x=1850 z=422 |
| Stier, stigning | over 100 m | 1,2 % er brattere enn 20 %. 2 steder går veien mer enn én blokk opp eller ned på én blokk |
| Stier, broer | 11 broer | 11 har dekke over alt vannet. Der de møter veien, er 100 % av endene innenfor én blokk, og det verste spranget er 0 |

Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.

## Trær

| Kontroll | Omfang | Resultat |
|---|---|---|
| Trær på feil sted | 113 051 trær | 0 i hus, 0 i vann, 7 midt på en bilvei og 1 midt på en sti |
| Løv på feil sted | 2 050 194 kolonner land | 3 inne i et hus. 0 har løv der det øverste jordlaget skulle vært (0,0 %) |

## Båter og kaier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Kaier | 186 kaier | 186 henger sammen med land. 0 gjør ikke det |

Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten, og ved stoppene fra skroget.

## Avvik i kartet

| Avvik | Målt mot | Antall |
|---|---|---|
| Bekk som stopper | blokkene, som skal føre den til havet | 1 |
| Registrert bygning uten hus | Matrikkelen | 3 |
| Stor bygning med feil størrelse | grunnflaten i N50 | 20 |
| Brudd på bilvei | Vegnett | 5 |
| Brudd på sti | N50 | 3 |

## Kilder

| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |
|---|---|---|---|---|
| Terreng, kyst | nhm_dtm | 100,0 % av landet | – | 2026-12-25 |
| Dybder | emodnet | 60,8 % av sjøen | – | 2026-12-25 |
| Bilde | satellitt | 100,0 % av landet | 2017-08-17 | 2026-12-25 |
| Vann, myr, skog, jorder | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |
| Veier | vegnett | 100,0 % av kommunene | 2026-12-22 | 2026-12-25 |
| Stier | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |
| Kaier | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |
| Bygningstyper | bygningspunkt | 100,0 % av kommunene | 2026-12-16 | 2026-12-25 |
| Grunnflater til store bygninger | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |

Høydene er lest i 1 m for 100,0 % av landet, og i 4 m for resten. Der dybden ikke er målt, brukes det nærmeste målte punktet. Ingen reserver ble brukt.
