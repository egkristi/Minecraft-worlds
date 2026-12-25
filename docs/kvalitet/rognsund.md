# Kvalitetsrapport for Rognsund

Målt 25.12.2026 på byggeversjon `6aa10e634bc1`, i de ferdige blokkene. Lages av `minecraft-worlds kontroller`.

27 648 × 27 136 blokker, 4 685 108 trær, 23 380 hus og 3 850 skilt. Én blokk er 4 meter.

Ingenting i kontrollen hindrer en publisering.

## Terreng

| Kontroll | Omfang | Resultat |
|---|---|---|
| Regionfiler | 2 029 filer | alle er der, hele og uendret |
| Høyde, lest i 1 m | 1 141 høydepunkter | median 1,0 m, 95 % innenfor 3,0 m |
| Høyde, lest i 4 m | 1 187 høydepunkter | median 1,0 m, 95 % innenfor 3,0 m |
| Kystlinje | 48 032 punkter | median 8 m, 95 % innenfor 8 m |
| Skjøter som går nord–sør, på land | 5 skjøter | høydesprang 0,56 blokker, mot 0,56 like ved |
| Skjøter som går øst–vest, på land | 5 skjøter | høydesprang 0,57 blokker, mot 0,57 like ved |
| Skjøter som går nord–sør, i sjøbunnen | 5 skjøter | høydesprang 1,15 blokker, mot 0,04 like ved |
| Skjøter som går øst–vest, i sjøbunnen | 5 skjøter | høydesprang 0,43 blokker, mot 0,04 like ved |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. En skjøt er god når spranget over den er like stort som like ved.

## Vann

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bekker og elver | 2 740 km | 99,7 % renner ned til havet eller ut av kartet. 0,1 % må opp én blokk, og 0,0 % mer enn det, det meste 15 blokker ved x=23850 z=18338 |
| Bekker som stopper | 22 vannløp | 0,2 % av lengden når ikke havet. 0 av dem ender i et vann uten utløp. Det lengste slutter ved x=24857 z=23554 |
| Vann over 5 000 m² som ikke er i kartet | 124 vann | 1,71 km² til sammen. Det største er 18,1 hektar, ved x=22680 z=24617 |

Vannet følges fra blokk til blokk. En bekk må nå havet eller kanten av kartet uten å gå oppover. Én blokk opp kan være avrunding.

## Bygninger

| Kontroll | Omfang | Resultat |
|---|---|---|
| Registrerte bygninger | 23 716 punkter | 99,9 % har et hus innen 10 m, og 94,5 % ligger inne i huset. 17 mangler hus |
| Hus som står i vann | 19 880 hus | 0 har ferskvann på alle kanter |
| Størrelsen på store bygninger | 321 grunnflater fra 770 m² | 100,0 % har et hus på flaten. Huset dekker 100 % av den, regnet som median. 92 % har et hus mellom halvparten og det dobbelte av riktig størrelse |
| Retningen på store bygninger | 259 avlange | median 2° feil, og 84 % er innenfor 15° |

Bygningspunktene er fra Matrikkelen, og er brukt til å plassere husene. Grunnflatene er fra N50. De er brukt der laserdataene ikke har hele taket, så de viser om husene er bygget riktig, ikke om kartet stemmer.

## Veier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Bilveier | 1 353 km | 100,0 % av lengden er vei. 17 brudd: 14 av vann, 3 av annet. Det lengste er 36 m, ved x=23835 z=7890 |
| Bilveier, stigning | over 100 m | 0,4 % er brattere enn 20 %. 18 steder går veien mer enn én blokk opp eller ned på én blokk |
| Bilveier, broer | 93 broer | 93 har dekke over alt vannet. Der de møter veien, er 99 % av endene innenfor én blokk, og det verste spranget er 5 |
| Stier | 784 km | 99,6 % av lengden er vei. 81 brudd: 79 av vann, 1 av hus, 1 av trær. Det lengste er 332 m, ved x=22644 z=24607 |
| Stier, stigning | over 100 m | 8,6 % er brattere enn 20 %. 79 steder går veien mer enn én blokk opp eller ned på én blokk |
| Stier, broer | 9 broer | 9 har dekke over alt vannet. Der de møter veien, er 100 % av endene innenfor én blokk, og det verste spranget er 1 |

Hver kartlagte vei og sti er fulgt med ett punkt for hver blokk. En bro er hel når det er dekke over alt vannet.

## Trær

| Kontroll | Omfang | Resultat |
|---|---|---|
| Trær på feil sted | 4 685 074 trær | 0 i hus, 0 i vann, 2 midt på en bilvei og 1 midt på en sti |
| Løv på feil sted | 238 911 906 kolonner land | 3 inne i et hus. 0 har løv der det øverste jordlaget skulle vært (0,0 %) |

## Dyr og reisemål

| Kontroll | Omfang | Resultat |
|---|---|---|
| Dyr på land | 363 dyr | alle står riktig |
| Fisk og delfiner | 1 817 dyr | alle står riktig |
| Reisemål i reiseboka | 32 steder | alle har fri plass. Lengste vei ned er 25 blokker |
| Utsiktspunkter for dyr og båter | 215 steder | alle har fri plass. Lengste vei ned er 11 blokker |

Et dyr på land skal ha fast grunn under seg, og ikke stå inne i en blokk eller i vann. Et reisemål må ha plass til en spiller.

## Båter og kaier

| Kontroll | Omfang | Resultat |
|---|---|---|
| Oppdrettsanlegg | 52 anlegg, 553 merder | median 4 m fra midtpunktet i registeret, 90 % innenfor 76 m. 2 merder er utelatt, for de ligger ved land, på grunt vann eller i kanten av kartet |
| Rute: AltafjordXpressen | 16 749 steg, 117 km fram og tilbake | hele skroget over sjø, minst 1 blokker vann og 11 m til land, 125 m til nærmeste merd |
| Rute: Skyssbåt Rognsund | 11 033 steg, 61 km fram og tilbake | hele skroget over sjø, minst 1 blokker vann og 8 m til land, 243 m til nærmeste merd |
| Rute: VargsundXpressen | 25 833 steg, 191 km fram og tilbake | hele skroget over sjø, minst 2 blokker vann og 18 m til land, 131 m til nærmeste merd |
| Rute: Ferge Øksfjord–Hasvik | 13 723 steg, 59 km fram og tilbake | hele skroget over sjø, minst 1 blokker vann og 11 m til land, 3 560 m til nærmeste merd |
| Rute: Hurtigbåt Øksfjord–Bergsfjord | 11 339 steg, 81 km fram og tilbake | hele skroget over sjø, minst 1 blokker vann og 8 m til land, 2 598 m til nærmeste merd |
| Rute: Båt til Loppa | 8 045 steg, 44 km fram og tilbake | hele skroget over sjø, minst 1 blokker vann og 11 m til land, 591 m til nærmeste merd |
| Rute: Kystskip | 35 387 steg, 155 km fram og tilbake | hele skroget over sjø, minst 3 blokker vann og 64 m til land, 2 697 m til nærmeste merd |
| Kaier | 439 kaier | 434 henger sammen med land. 5 gjør ikke det, det lengste stykket er 11 m |
| Stopp på båtrutene | 22 stopp | 21 har en kai innen 50 m, median 9 m fra skroget. 1 har bare en strand så nær. Du kommer i land fra alle |

Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten, og ved stoppene fra skroget.

## Avvik i kartet

| Avvik | Målt mot | Antall |
|---|---|---|
| Bekk som stopper | blokkene, som skal føre den til havet | 22 |
| Vann som ikke er i kartet | N50 | 124 |
| Registrert bygning uten hus | Matrikkelen | 17 |
| Stor bygning med feil størrelse | grunnflaten i N50 | 25 |
| Brudd på bilvei | Vegnett | 17 |
| Brudd på sti | N50 | 81 |
| Kai uten land | blokkene rundt kaia | 5 |

Hvert av dem vises på stedet sitt i kartet på nettsiden, i laget *Avvik*.

## Kilder

| Kartlag | Kilde | Dekker | Dato hos kilden | Hentet |
|---|---|---|---|---|
| Terreng, kyst | nhm_dtm | 100,0 % av landet | – | 2026-12-25 |
| Dybder | emodnet | 80,2 % av sjøen | – | 2026-12-23 |
| Bilde | satellitt | 100,0 % av landet | 2017-08-17 | 2026-12-23 |
| Vann, myr, skog, jorder | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Veier | vegnett | 100,0 % av kommunene | – | 2026-12-23 |
| Stier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Kaier | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Båtruter | n50 | 100,0 % av kommunene | – | 2026-12-23 |
| Bygningstyper | bygningspunkt | 100,0 % av kommunene | 2026-12-18 | 2026-12-23 |
| Grunnflater til store bygninger | n50 | 100,0 % av kommunene | – | 2026-12-23 |

Høydene er lest i 1 m for 44,7 % av landet, og i 4 m for resten. Der dybden ikke er målt, brukes det nærmeste målte punktet. Ingen reserver ble brukt.

## Kjente mangler

- Bergartene er omtrentlige soner, ikke NGUs kartgrenser.
- Overflaten følger satellittbilder fra 2016 med 10 meters oppløsning.
- Troms er ikke med. Landet slutter ved fylkesgrensen.
- Utenfor kanten i øst, der innlandet er kuttet bort, har sjøbunnen trappetrinn mellom byggerutene.
- Dyr og småbåter er plassert på måfå.
