# Kvalitetsrapport for Oslo

Målt 25.12.2026 på byggeversjon `f41b575183dc`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.

2 048 × 2 560 blokker, 197 617 trær, 53 350 hus og 148 skilt. Én blokk er 4 meter.

Ingenting i kontrollen hindrer en publisering.

## Terreng

| Kontroll | Omfang | Resultat |
|---|---|---|
| Regionfiler | 20 filer | alle er der, hele og uendret |
| Høyde, lest i 1 m | 11 høydepunkter | median 1,0 m, 95 % innenfor 4,0 m |
| Kystlinje | 637 punkter | median 8 m, 95 % innenfor 11 m |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. En skjøt er god når spranget over den er like stort som like ved.

## Vann

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bekker og elver | 44 km | 19,0 % renner ned til havet eller ut av kartet. 0,0 % må opp én blokk, og 0,0 % mer enn det, det meste 0 blokker ved x=216 z=1033 |
| Bekker som stopper | 5 vannløp | 22,2 % av lengden når ikke havet. 3 av dem ender i et vann uten utløp. Det lengste slutter ved x=390 z=1013 |
| Bekker som slutter i kartet | 21 vannløp | 58,8 % av lengden når ikke havet, men slutter der bekken gjør det i kartet. Der går den som regel i rør |
| Vann over 5 000 m² som ikke er i kartet | 1 vann | 0,01 km² til sammen. Det største er 0,5 hektar, ved x=1170 z=976 |

Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.

## Bygninger

| Kontroll | Omfang | Resultat |
|---|---|---|
| Registrerte bygninger | 53 752 punkter | 99,9 % har et hus innen 10 m, og 92,8 % ligger inne i huset. 61 mangler hus |
| Hus som står i vann | 32 439 hus | 0 har ferskvann på alle kanter |
| Størrelsen på store bygninger | 1514 grunnflater fra 224 m² | 100,0 % har et hus på flaten. Huset dekker 98 % av den, regnet som median. 67 % har et hus mellom halvparten og det dobbelte av riktig størrelse |
| Retningen på store bygninger | 1198 avlange | median 6° feil, og 69 % er innenfor 15° |

Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50. De er brukt der laserdataene ikke har hele taket, så de viser om husene er bygget riktig, ikke om kartet stemmer.

## Veier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bilveier | 1 305 km | 100,0 % av lengden er vei. 37 brudd: 17 av vann, 19 av hus, 1 av annet. Det lengste er 48 m, ved x=922 z=2112 |
| Bilveier, stigning | over 100 m | 0,0 % er brattere enn 20 %. 68 steder går veien mer enn én blokk opp eller ned på én blokk |
| Bilveier, broer | 97 broer | 97 har dekke over alt vannet. Der de møter veien, er 98 % av endene innenfor én blokk, og det verste spranget er 3 |
| Stier | 641 km | 99,8 % av lengden er vei. 133 brudd: 110 av vann, 21 av hus, 1 av trær, 1 av annet. Det lengste er 36 m, ved x=1479 z=1472 |
| Stier, stigning | over 100 m | 0,8 % er brattere enn 20 %. 31 steder går veien mer enn én blokk opp eller ned på én blokk |
| Stier, broer | 164 broer | 157 har dekke over alt vannet. Der de møter veien, er 96 % av endene innenfor én blokk, og det verste spranget er 4 |

Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.

## Trær

| Kontroll | Omfang | Resultat |
|---|---|---|
| Trær på feil sted | 197 617 trær | 1 i hus, 0 i vann, 26 midt på en bilvei og 7 midt på en sti |
| Løv på feil sted | 4 603 709 kolonner land | 3 inne i et hus. 0 har løv der det øverste jordlaget skulle vært (0,0 %) |

## Båter og kaier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Kaier | 773 kaier | 773 henger sammen med land. 0 gjør ikke det |

Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten, og ved stoppene fra skroget.

## Avvik i kartet

| Avvik | Målt mot | Antall |
|---|---|---|
| Bekk som stopper | blokkene, som skal føre den til havet | 5 |
| Vann som ikke er i kartet | N50 | 1 |
| Registrert bygning uten hus | Matrikkelen | 61 |
| Stor bygning med feil størrelse | grunnflaten i N50 | 495 |
| Brudd på bilvei | Vegnett | 37 |
| Brudd på sti | N50 | 133 |
| Bro med hull | Vegnett | 7 |

## Kilder

| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |
|---|---|---|---|---|
| Terreng, kyst | nhm_dtm | 100,0 % av landet | – | 2026-12-25 |
| Dybder | emodnet | 78,3 % av sjøen | – | 2026-12-25 |
| Bilde | satellitt | 100,0 % av landet | 2017-08-17 | 2026-12-25 |
| Vann, myr, skog, jorder | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |
| Veier | vegnett | 100,0 % av kommunene | 2026-12-22 | 2026-12-25 |
| Stier | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |
| Kaier | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |
| Bygningstyper | bygningspunkt | 100,0 % av kommunene | 2026-12-24 | 2026-12-25 |
| Grunnflater til store bygninger | n50 | 100,0 % av kommunene | 2026-12-25 | 2026-12-25 |

Høydene er lest i 1 m for 100,0 % av landet, og i 4 m for resten. Der dybden ikke er målt, brukes det nærmeste målte punktet. Ingen reserver ble brukt.
