# Kvalitetsrapport for Rognsund

Målt 25.12.2026 på byggeversjon `b209b19ca408`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.

27 648 × 27 136 blokker, 4 690 541 trær, 24 296 hus og 3 850 skilt. Én blokk er 4 meter.

Ingenting i kontrollen hindrer en publisering.

## Terreng

| Kontroll | Omfang | Resultat |
|---|---|---|
| Regionfiler | 2 029 filer | alle er hele |
| Høyde. Øyene, 1 m laserdata | 1 094 høydepunkter | median 1,0 m, 95 % innenfor 3,0 m |
| Høyde. Fastlandet, grovere data | 1 234 høydepunkter | median 1,0 m, 95 % innenfor 3,0 m |
| Kystlinje | 48 032 punkter | median 8 m, 95 % innenfor 8 m |
| Skjøter som går nord–sør, på land | 5 skjøter | høydesprang 0,56 blokker, mot 0,56 like ved |
| Skjøter som går øst–vest, på land | 5 skjøter | høydesprang 0,58 blokker, mot 0,57 like ved |
| Skjøter som går nord–sør, i sjøbunnen | 5 skjøter | høydesprang 1,88 blokker, mot 0,04 like ved |
| Skjøter som går øst–vest, i sjøbunnen | 5 skjøter | høydesprang 0,80 blokker, mot 0,04 like ved |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. Høydepunkter over 1000 meter er utelatt, fordi fastlandstoppene er dempet for å få plass. En skjøt er god når spranget over den er like stort som like ved.

## Vann

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bekker og elver | 2 858 km | 73,6 % renner ned til havet eller ut av kartet. 2,0 % må opp én blokk, og 0,2 % mer enn det, det meste 13 blokker ved x=9244 z=7439 |
| Bekker som stopper | 1 588 vannløp | 24,1 % av lengden når ikke havet. 78 av dem ender i et vann uten utløp. Det lengste slutter ved x=21024 z=13691 |
| Vann over 5 000 m² som ikke er i kartet | 188 vann | 2,59 km² til sammen. Det største er 16,5 hektar, ved x=23973 z=4833 |

Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.

## Bygninger

| Kontroll | Omfang | Resultat |
|---|---|---|
| Registrerte bygninger | 23 716 punkter | 99,9 % har et hus innen 10 m, og 95,3 % ligger inne i huset. 15 mangler hus |
| Hus som står i vann | 21 033 hus | 180 har ferskvann på alle kanter |
| Størrelsen på store bygninger | 321 grunnflater fra 770 m² | 96,6 % har et hus på flaten. Huset dekker 17 % av den, regnet som median. 16 % har et hus mellom halvparten og det dobbelte av riktig størrelse |
| Retningen på store bygninger | 245 avlange | median 37° feil, og 25 % er innenfor 15° |

Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50, og er ikke brukt.

## Veier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bilveier | 1 353 km | 97,4 % av lengden er vei. 2 557 brudd: 1 956 av vann, 598 av hus, 3 av annet. Det lengste er 372 m, ved x=24462 z=6338 |
| Bilveier, stigning | over 100 m | 0,4 % er brattere enn 20 %. 18 steder går veien mer enn én blokk opp eller ned på én blokk |
| Bilveier, broer | 93 broer | 93 har dekke over alt vannet. Der de møter veien, er 99 % av endene innenfor én blokk, og det verste spranget er 5 |
| Stier | 784 km | 94,9 % av lengden er vei. 7 009 brudd: 911 av vann, 168 av hus, 5 286 av trær, 644 av annet. Det lengste er 264 m, ved x=20550 z=26524 |
| Stier, stigning | over 100 m | 8,5 % er brattere enn 20 %. 67 steder går veien mer enn én blokk opp eller ned på én blokk |
| Stier, broer | 9 broer | 9 har dekke over alt vannet. Der de møter veien, er 100 % av endene innenfor én blokk, og det verste spranget er 1 |

Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.

## Trær

| Kontroll | Omfang | Resultat |
|---|---|---|
| Trær på feil sted | 4 690 506 trær | 0 i hus, 0 i vann, 5 midt på en bilvei og 5 838 midt på en sti |
| Løv på feil sted | 238 777 440 kolonner land | 1 029 inne i et hus. 1 768 988 har løv der det øverste jordlaget skulle vært (0,7 %) |

## Dyr og reisemål

| Kontroll | Omfang | Resultat |
|---|---|---|
| Dyr på land | 380 dyr | alle står riktig |
| Fisk og delfiner | 1 817 dyr | alle står riktig |
| Reisemål i reiseboka | 32 steder | alle har fri plass. Lengste vei ned er 25 blokker |
| Utsiktspunkter for dyr og båter | 215 steder | alle har fri plass. Lengste vei ned er 24 blokker |

Et dyr på land skal ha fast grunn under seg, og ikke stå inne i en blokk eller i vann. Et reisemål må ha plass til en spiller.

## Båter og kaier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Oppdrettsanlegg | 52 anlegg, 553 merder | median 4 m fra midtpunktet i registeret, 90 % innenfor 76 m. 2 merder er utelatt, for de ligger ved land, på grunt vann eller i kanten av kartet |
| Rute: AltafjordXpressen | 16 020 steg, 116 km fram og tilbake | hele skroget over sjø, minst 2 blokker vann og 43 m til land, 116 m til nærmeste merd |
| Rute: Skyssbåt Rognsund | 10 514 steg, 60 km fram og tilbake | hele skroget over sjø, minst 2 blokker vann og 49 m til land, 117 m til nærmeste merd |
| Rute: VargsundXpressen | 25 476 steg, 190 km fram og tilbake | hele skroget over sjø, minst 2 blokker vann og 43 m til land, 132 m til nærmeste merd |
| Rute: Ferge Øksfjord–Hasvik | 12 996 steg, 56 km fram og tilbake | hele skroget over sjø, minst 3 blokker vann og 57 m til land, 3 295 m til nærmeste merd |
| Rute: Hurtigbåt Øksfjord–Bergsfjord | 10 672 steg, 78 km fram og tilbake | hele skroget over sjø, minst 3 blokker vann og 40 m til land, 2 580 m til nærmeste merd |
| Rute: Båt til Loppa | 7 060 steg, 40 km fram og tilbake | hele skroget over sjø, minst 3 blokker vann og 47 m til land, 544 m til nærmeste merd |
| Rute: Kystskip | 34 968 steg, 153 km fram og tilbake | hele skroget over sjø, minst 6 blokker vann og 86 m til land, 2 603 m til nærmeste merd |
| Kaier | 441 kaier | 436 henger sammen med land. 5 gjør ikke det, det lengste stykket er 11 m |
| Stopp på båtrutene | 22 stopp | 7 har en kai innen 50 m, median 26 m fra skroget. Det er 64 m til land som median, og 720 m på det meste, ved Sør-Tverrfjord. Uten kai: Hammerfest, Kvalfjord, Loppa, Nuvsvåg, Pollen, Sandland, Storekorsnes, Sør-Tverrfjord, Øksfjord |

Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten, og ved stoppene fra skroget.

## Kilder

| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |
|---|---|---|---|---|
| Terreng, kyst | nhm_dtm | 100,0 % av landet | – | 2026-12-22 |
| Dybder | emodnet | 80,2 % av sjøen | – | 2026-12-23 |
| Bilde | satellitt | 100,0 % av landet | 2017-08-17 | 2026-12-23 |
| Vann, myr, skog, jorder | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Veier | vegnett | 100,0 % av kommunene | – | 2026-12-23 |
| Stier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Kaier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Båtruter | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Bygningstyper | bygningspunkt | 100,0 % av kommunene | 2026-12-18 | 2026-12-23 |

Høydene er lest i 1 m for 44,7 % av landet, og i 4 m for resten. Der dybden ikke er målt, brukes det nærmeste målte punktet. Ingen reserver ble brukt.

## Kjente mangler

- Bergartene er omtrentlige soner, ikke NGUs kartgrenser.
- Overflaten følger satellittbilder fra 2016 med 10 meters oppløsning.
- Troms er ikke med. Landet slutter ved fylkesgrensen.
- Utenfor kanten i øst, der innlandet er kuttet bort, har sjøbunnen trappetrinn mellom byggerutene.
- Noen store bygninger og flate tomter er blitt vann, og en fjerdedel av bekkene stopper før havet. Det er rettet i koden, og blir borte når verdenen bygges på nytt.
- Dyr og småbåter er plassert på måfå.
