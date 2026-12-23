# Kvalitetsrapport for Rognsund

Målt 23.12.2026 på byggeversjon `67cc441c9aa4`. Lages av `kvalitet.py`.

27648 × 27136 blokker, 4690541 trær, 24296 hus og 3850 skilt. Én blokk er 4 meter.

| Kontroll | Omfang | Resultat |
|---|---|---|
| Høyde. Øyene, 1 m laserdata | 1094 høydepunkter | median 1.0 m, 95 % innenfor 3.0 m |
| Høyde. Fastlandet, grovere data | 1230 høydepunkter | median 1.0 m, 95 % innenfor 3.0 m |
| Kystlinje | 48032 punkter | median 8 m, 95 % innenfor 8 m |
| Reisemål i reiseboka | 32 steder | alle har fri plass over bakken |
| Dyr og båter i kartet | 168 merker | alle har et fritt utsiktspunkt |
| Rute: AltafjordXpressen | 172 punkter | går bare over sjø |
| Rute: Skyssbåt Rognsund | 104 punkter | går bare over sjø |
| Rute: VargsundXpressen | 174 punkter | går bare over sjø |
| Rute: Ferge Øksfjord–Hasvik | 64 punkter | går bare over sjø |
| Rute: Hurtigbåt Øksfjord–Bergsfjord | 90 punkter | går bare over sjø |
| Rute: Båt til Loppa | 67 punkter | går bare over sjø |
| Rute: Kystskip | 158 punkter | går bare over sjø |
| Skjøter mellom byggeruter, på land | 5 skjøter | høydesprang 0.56 blokker, mot 0.56 like ved |
| Skjøter mellom byggeruter, i sjøbunnen | 5 skjøter | høydesprang 1.88 blokker, mot 0.04 like ved |

Høydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. Høydepunkter over 1000 meter er utelatt, fordi fastlandstoppene er dempet for å få plass.

## Kjente mangler

- Bergartene er omtrentlige soner, ikke NGUs kartgrenser.
- Overflaten følger satellittbilder fra 2016 med 10 meters oppløsning.
- Troms er ikke med. Landet slutter ved fylkesgrensen.
- Utenfor kanten i øst, der innlandet er kuttet bort, har sjøbunnen trappetrinn mellom byggerutene.
- Dyr, småbåter og oppdrettsanlegg er plassert på måfå.
