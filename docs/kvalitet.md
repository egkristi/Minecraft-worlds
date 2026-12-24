# Kvalitetsrapport for Rognsund

Målt 24.12.2026 på byggeversjon `67cc441c9aa4`. Lages av `kvalitet.py`.

27648 × 27136 blokker, 4690541 trær, 24296 hus og 3850 skilt. Én blokk er 4 meter.

| Kontroll | Omfang | Resultat |
|---|---|---|
| Høyde. Øyene, 1 m laserdata | 1094 høydepunkter | median 1.0 m, 95 % innenfor 3.0 m |
| Høyde. Fastlandet, grovere data | 1230 høydepunkter | median 1.0 m, 95 % innenfor 3.0 m |
| Kystlinje | 48032 punkter | median 8 m, 95 % innenfor 8 m |
| Reisemål i reiseboka | 32 steder | alle har fri plass over bakken |
| Dyr og båter i kartet | 168 merker | alle har et fritt utsiktspunkt |
| Rute: AltafjordXpressen | 15986 steg, 115 km fram og tilbake | hele skroget over sjø, minst 2 blokker vann og 25 m til land |
| Rute: Skyssbåt Rognsund | 10484 steg, 60 km fram og tilbake | over land i 102 steg, 606 m til sammen, først ved x=17725 z=14688 |
| Rute: VargsundXpressen | 25452 steg, 190 km fram og tilbake | hele skroget over sjø, minst 2 blokker vann og 16 m til land |
| Rute: Ferge Øksfjord–Hasvik | 12996 steg, 56 km fram og tilbake | hele skroget over sjø, minst 3 blokker vann og 57 m til land |
| Rute: Hurtigbåt Øksfjord–Bergsfjord | 10672 steg, 78 km fram og tilbake | hele skroget over sjø, minst 3 blokker vann og 40 m til land |
| Rute: Båt til Loppa | 7058 steg, 40 km fram og tilbake | hele skroget over sjø, minst 3 blokker vann og 34 m til land |
| Rute: Kystskip | 34968 steg, 153 km fram og tilbake | hele skroget over sjø, minst 6 blokker vann og 86 m til land |
| Skjøter mellom byggeruter, på land | 5 skjøter | høydesprang 0.56 blokker, mot 0.56 like ved |
| Skjøter mellom byggeruter, i sjøbunnen | 5 skjøter | høydesprang 1.88 blokker, mot 0.04 like ved |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. Høydepunkter over 1000 meter er utelatt, fordi fastlandstoppene er dempet for å få plass.

Båtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten.

## Kjente mangler

- Bergartene er omtrentlige soner, ikke NGUs kartgrenser.
- Overflaten følger satellittbilder fra 2016 med 10 meters oppløsning.
- Troms er ikke med. Landet slutter ved fylkesgrensen.
- Utenfor kanten i øst, der innlandet er kuttet bort, har sjøbunnen trappetrinn mellom byggerutene.
- Dyr, småbåter og oppdrettsanlegg er plassert på måfå.
