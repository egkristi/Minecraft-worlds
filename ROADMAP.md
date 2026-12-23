# Veikart

Det som skal gjøres, delt i arbeidspakker. Ideene bak står i [IDEAS.md](IDEAS.md), og det som er ferdig, i [CHANGELOG.md](CHANGELOG.md).

## Slik brukes filene

1. En ny idé skrives i `IDEAS.md`.
2. Når det er bestemt at den skal gjøres, blir den en arbeidspakke her, med akseptansekrav.
3. Når kravene er oppfylt, flettes endringen til `main`. Pakken slettes herfra og føres i `CHANGELOG.md` under *Ikke utgitt*.

Numrene er faste og brukes ikke om igjen. Hver pakke er én eller flere commits med nummeret i meldingen, for eksempel `AP-21: høydeprofil i kartet`. Rekkefølgen i versjonene er et forslag og kan endres.

**Størrelse:** *Liten* berører én del av koden. *Middels* berører flere, eller krever ny bygging. *Stor* bør deles opp før den startes.

**Status:** *Klar* kan startes nå. *Etter* må vente på en annen pakke. *Venter på* mangler noe utenfra. *Ikke avklart* begynner med et forsøk.

## Oversikt

| Pakke | Versjon | Størrelse | Status |
|---|---|---|---|
| [AP-01 Parameterne inn i byggemanifestet](#ap-01-parameterne-inn-i-byggemanifestet) | v2.2 | Liten | Klar |
| [AP-02 Tester for landskap, dyr og avbrutt bygging](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging) | v2.2 | Middels | Klar |
| [AP-03 Automatisk innlasting i Minecraft](#ap-03-automatisk-innlasting-i-minecraft) | v2.2 | Middels | Klar |
| [AP-04 Jevn sjøbunn mellom byggerutene](#ap-04-jevn-sjøbunn-mellom-byggerutene) | v2.2 | Liten | Klar |
| [AP-05 De tre øyene på nytt](#ap-05-de-tre-øyene-på-nytt) | v2.2 | Middels | Klar |
| [AP-06 Prøve i vanlig klient](#ap-06-prøve-i-vanlig-klient) | v2.2 | Liten | Venter på noen som spiller |
| [AP-07 Utgivelser med sjekksum](#ap-07-utgivelser-med-sjekksum) | v2.2 | Liten | Venter på eier |
| [AP-08 Passasjer på rutebåtene](#ap-08-passasjer-på-rutebåtene) | v2.3 | Middels | Klar |
| [AP-09 Hvaler og ørn med variert adferd](#ap-09-hvaler-og-ørn-med-variert-adferd) | v2.3 | Middels | Klar |
| [AP-10 Oter og fiskestimer](#ap-10-oter-og-fiskestimer) | v2.3 | Liten | Etter AP-02 |
| [AP-11 Flere fartøy](#ap-11-flere-fartøy) | v2.3 | Liten | Klar |
| [AP-12 Historisk skipstrafikk fra AIS](#ap-12-historisk-skipstrafikk-fra-ais) | v2.3 | Stor | Venter på data |
| [AP-13 Bergarter fra NGU](#ap-13-bergarter-fra-ngu) | v2.4 | Middels | Venter på data |
| [AP-14 Nyere satellittbilder](#ap-14-nyere-satellittbilder) | v2.4 | Middels | Klar |
| [AP-15 Skog, myr og elver](#ap-15-skog-myr-og-elver) | v2.4 | Middels | Venter på data |
| [AP-16 Strand og undervannslandskap](#ap-16-strand-og-undervannslandskap) | v2.4 | Middels | Klar |
| [AP-17 Kulturminner i kartet og verdenen](#ap-17-kulturminner-i-kartet-og-verdenen) | v2.4 | Liten | Klar |
| [AP-18 Vinterutgave av Rognsund](#ap-18-vinterutgave-av-rognsund) | v2.5 | Stor | Etter AP-04 |
| [AP-19 Høstutgave](#ap-19-høstutgave) | v2.5 | Middels | Etter AP-18 |
| [AP-20 Tåke, snøstorm og tidevann](#ap-20-tåke-snøstorm-og-tidevann) | v2.5 | Stor | Ikke avklart |
| [AP-21 Høydeprofil mellom to punkter](#ap-21-høydeprofil-mellom-to-punkter) | v2.6 | Liten | Klar |
| [AP-22 Vanlig kart og bilder i samme visning](#ap-22-vanlig-kart-og-bilder-i-samme-visning) | v2.6 | Middels | Klar |
| [AP-23 Pollen i 1:1](#ap-23-pollen-i-11) | v3.0 | Middels | Etter AP-01 |
| [AP-24 Reise mellom 1:4 og 1:1](#ap-24-reise-mellom-14-og-11) | v3.0 | Middels | Etter AP-23 |
| [AP-25 Resten av bygdene](#ap-25-resten-av-bygdene) | v3.0 | Stor | Etter AP-24 |
| [AP-26 Håndlagde bygninger](#ap-26-håndlagde-bygninger) | v3.0 | Stor | Venter på bilder |
| [AP-27 Offentlig server](#ap-27-offentlig-server) | v3.1 | Stor | Venter på valg |
| [AP-28 Direkte skipstrafikk og posisjoner](#ap-28-direkte-skipstrafikk-og-posisjoner) | v3.1 | Stor | Venter på valg |
| [AP-29 Kobling til rognsund.com](#ap-29-kobling-til-rognsundcom) | v3.1 | Middels | Venter på valg |
| [AP-30 En bygd før 1944](#ap-30-en-bygd-før-1944) | v4.0 | Stor | Venter på kilder |
| [AP-31 Oppdrag og fortellinger i reiseboka](#ap-31-oppdrag-og-fortellinger-i-reiseboka) | v4.0 | Middels | Klar |
| [AP-32 Utgaver for overlevelse og undervisning](#ap-32-utgaver-for-overlevelse-og-undervisning) | v4.0 | Stor | Venter på valg |
| [AP-33 Oppdeling av koden](#ap-33-oppdeling-av-koden) | Grunnarbeid | Middels | Etter AP-02 |
| [AP-34 Bygge bare det som er endret](#ap-34-bygge-bare-det-som-er-endret) | Grunnarbeid | Middels | Etter AP-01 |
| [AP-35 Hvilket som helst sted i Norge](#ap-35-hvilket-som-helst-sted-i-norge) | Grunnarbeid | Stor | Ikke avklart |

**Foreslått start:** [AP-01](#ap-01-parameterne-inn-i-byggemanifestet), [AP-02](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging) og [AP-21](#ap-21-høydeprofil-mellom-to-punkter), og et forsøk på [AP-08](#ap-08-passasjer-på-rutebåtene). Deretter [AP-05](#ap-05-de-tre-øyene-på-nytt) og [AP-23](#ap-23-pollen-i-11).

## v2.2: Trygt grunnlag

Retter det som er halvferdig, og gjør det tryggere å bygge videre.

### AP-01 Parameterne inn i byggemanifestet

**Mål:** `verden.json` skal vise nøyaktig hva en verden er bygget av.

**Størrelse:** Liten. **Status:** Klar.

**Leveranse**

- `M.manifest` tar med utsnitt, skala, kommuner og hash av rettelsene, og datoen kartdataene ble hentet.
- `gps.py` og kartet leser både gammelt og nytt format.

**Ferdig når**

- [ ] To bygg med ulikt utsnitt får ulik versjon.
- [ ] En test sammenligner manifestet med parameterne.

### AP-02 Tester for landskap, dyr og avbrutt bygging

**Mål:** Feil i terreng og plassering skal oppdages før en verden publiseres.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- Bekker: ingen renner oppover eller stopper midt i terrenget.
- Bygninger: andel av bygningspunktene i Matrikkelen som har et hus, og hvor langt unna det står.
- Dyr: ingen landdyr står inne i terrenget eller i vann.
- Et avbrutt og gjenopptatt bygg gir de samme chunkene som et uavbrutt.

**Ferdig når**

- [ ] De tre første står i `docs/kvalitet.md`, med tall.
- [ ] Gjenopptakelse er en test som kjører på GitHub.

### AP-03 Automatisk innlasting i Minecraft

**Mål:** Hver endring skal prøves i spillet, ikke bare i testene.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- GitHub Actions bygger en liten prøveverden med dyr og båter og åpner den i de offisielle serverne for 1.21.1 og nyeste støttede versjon.
- Datapakken lastes, og en hval, en rutebåt og en rein flytter seg.

**Ferdig når**

- [ ] Kjøringen feiler ved chunkfeil, eller når en funksjon som skal virke i versjonen, ikke lastes.

### AP-04 Jevn sjøbunn mellom byggerutene

**Mål:** Fjerne trappetrinnene i sjøbunnen utenfor kanten i øst.

**Størrelse:** Liten. **Status:** Klar. **Trenger:** Ny bygging av Rognsund. Tas sammen med neste pakke som krever det.

**Leveranse**

- Avstanden til land beregnes for hele kartet, ikke for hver rute.

**Ferdig når**

- [ ] Høydespranget i skjøtene i sjøbunnen er på nivå med området like ved. I 2.1.0 er det 1,88 blokker mot 0,04.

### AP-05 De tre øyene på nytt

**Mål:** Stjernøya, Seiland og Sørøya skal ha det samme som Rognsund.

**Størrelse:** Middels. **Status:** Klar. **Trenger:** Rundt 25 GB ledig disk til høydedata for Sørøya.

**Leveranse**

- Ny bygging med veier, kaier, breer og bygningstyper.
- Nye kart, bilder og zip-filer.

**Ferdig når**

- [ ] Alle tre åpner uten feil i serverne.
- [ ] Zip-filene i Drive er byttet, og README sier ikke lenger at øyene er eldre.

### AP-06 Prøve i vanlig klient

**Mål:** Se verdenen slik spilleren ser den.

**Størrelse:** Liten. **Status:** Venter på noen som spiller. **Trenger:** En spiller med Minecraft Java.

**Leveranse**

- En sjekkliste: nordlys, midnattssol, lys på båtene, hvalhopp, reisebok, rein i bratt terreng.
- Bildefrekvens ved et oppdrettsanlegg, i Alta og på Seilandsjøkelen.

**Ferdig når**

- [ ] Resultatene står i `docs/kvalitet.md`, og feil er ført opp som egne pakker.

### AP-07 Utgivelser med sjekksum

**Mål:** Én fil per verden, uten manuell flytting.

**Størrelse:** Liten. **Status:** Venter på eier. **Trenger:** Eieren av repoet må opprette utgivelsen.

**Leveranse**

- GitHub Releases med én zip per verden og SHA-256.
- Et skript som lager sjekksummer og utkast til tekst fra denne endringsloggen.

**Ferdig når**

- [ ] Forsiden lenker til siste utgivelse.

## v2.3: Levende fjorder

Mer naturlig bevegelse, og båter du kan reise med.

### AP-08 Passasjer på rutebåtene

**Mål:** Gå om bord i Alta og reise til Kvalfjord.

**Størrelse:** Middels. **Status:** Klar. **Trenger:** En spiller til siste prøve.

**Leveranse**

- Først et forsøk: kan en spiller sitte på en modell som flyttes av datapakken, i begge serverversjonene?
- Hvis ja: på- og avstigning ved kai, og ruteoversikt i reiseboka.

**Ferdig når**

- [ ] En spiller har reist med AltafjordXpressen mellom to kaier uten å falle av.
- [ ] Hvis forsøket feiler, er årsaken dokumentert og ideen flyttet til mod.

### AP-09 Hvaler og ørn med variert adferd

**Mål:** Dyrene skal ikke gjøre det samme i samme takt.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- Knølhval: ulike dykk, halefinne før dypdykk og lengre vandring.
- Spekkhoggere: formasjoner som skifter.
- Havørn: glideflukt, vingeslag, stup og hvile på fjell.

**Ferdig når**

- [ ] To hvaler av samme art følger ikke samme mønster gjennom fem minutter.
- [ ] Delene i hver modell holder sammen i begge serverversjonene.

### AP-10 Oter og fiskestimer

**Mål:** Mer liv i strandsonen og under vann.

**Størrelse:** Liten. **Status:** Etter [AP-02](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging).

**Leveranse**

- Oter som går mellom sjø og land.
- Stimer med art etter dybde og bunn.
- Måker som følger sjarkene.

**Ferdig når**

- [ ] Ingen oter eller fisk står på land der den ikke skal, målt av [AP-02](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging).

### AP-11 Flere fartøy

**Mål:** Trafikk som ligner den virkelige.

**Størrelse:** Liten. **Status:** Klar.

**Leveranse**

- Tankskip og flere fiskebåter med riktige proporsjoner i 1:4.
- Frie båter får svingete turer i stedet for rette strekninger.

**Ferdig når**

- [ ] Alle turene går utenom land, kontrollert av `kvalitet.py`.

### AP-12 Historisk skipstrafikk fra AIS

**Mål:** Spille av en virkelig dag på fjorden.

**Størrelse:** Stor. **Status:** Venter på data. **Trenger:** Nedlastede filer fra [Kystverket](https://www.kystverket.no/sjotransport-og-havn/ais/tilgang-pa-ais-data/).

**Leveranse**

- Leser for nedlastede AIS-filer, som gjør spor om til tidsplaner i `ruter.py`.
- Valg i reiseboka mellom rutetrafikk og en historisk dag.

**Ferdig når**

- [ ] Et kjent anløp i Alta skjer til riktig tid og på riktig sted.
- [ ] Vilkårene for dataene er dokumentert, og fartøyene er ikke navngitt uten at det er avklart.

## v2.4: Natur og landskap

Virkelige grenser i stedet for tilnærminger. Alt her krever ny bygging, så pakkene samles i ett bygg.

### AP-13 Bergarter fra NGU

**Mål:** Geologiske grenser i stedet for omtrentlige soner.

**Størrelse:** Middels. **Status:** Venter på data. **Trenger:** Tilgang til `nedlasting.ngu.no`, eller filene lagt inn av eieren.

**Leveranse**

- Berggrunn N50 eller N250 inn i `kartdata.py`.
- Tabell fra bergart til blokker, og bergarten som skilt på utvalgte steder.

**Ferdig når**

- [ ] Lillebukt-komplekset, peridotitten ved Bumannsfjorden og gabbroene på Sørøya følger NGUs grenser.

### AP-14 Nyere satellittbilder

**Mål:** Overflaten skal vise landskapet slik det er nå. I dag brukes bilder fra 2016.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- Nyere skyfri Sentinel-2, valgt etter hvilke vilkår som passer.
- Sammenligning av gammel og ny overflate for et prøveområde.

**Ferdig når**

- [ ] Vilkårene er avklart og står i README.
- [ ] Prøveområdet har ikke fått mer feilaktig snø eller berg.

### AP-15 Skog, myr og elver

**Mål:** Riktig vegetasjon der satellittbildet er for grovt.

**Størrelse:** Middels. **Status:** Venter på data. **Trenger:** Tilgang til `kartkatalog.nibio.no` og `nedlasting.nve.no`, eller filene lagt inn av eieren.

**Leveranse**

- AR50 fra NIBIO for skog, myr og jordbruk. AR5 er mer detaljert, men er ikke åpne data.
- ELVIS og breatlaset fra NVE, brukt der N50 mangler noe.
- Lynghei, vierkratt og fjellbjørk i flere høyder.

**Ferdig når**

- [ ] Skoggrensen følger kartet, målt i `kvalitet.py`.
- [ ] Kjente bekker renner i riktig dal.

### AP-16 Strand og undervannslandskap

**Mål:** Kysten er det første du ser fra båten.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- Svaberg, rullestein og sandstrand etter helning og bølgeutsatthet.
- Tangbelte og tareskog etter dybde.
- Bedre dybdedata enn EMODnet der åpne data finnes.

**Ferdig når**

- [ ] Fem kjente strender har riktig type.
- [ ] Bratte fjordkanter er ikke jevnet ut.

### AP-17 Kulturminner i kartet og verdenen

**Mål:** Vise hvor folk har bodd og arbeidet.

**Størrelse:** Liten. **Status:** Klar.

**Leveranse**

- Kulturminner fra Riksantikvaren via Geonorge, som egen kategori i kartet og skilt i verdenen.

**Ferdig når**

- [ ] Bare minner som er åpne for publikum, vises.

## v2.5: Årstider

Bygger videre på lysmenyen i reiseboka.

### AP-18 Vinterutgave av Rognsund

**Mål:** Snø etter høyde og frosne vann.

**Størrelse:** Stor. **Status:** Etter [AP-04](#ap-04-jevn-sjøbunn-mellom-byggerutene).

**Leveranse**

- Valg for årstid i `samlet_verden.py`: snødekke etter høyde og helning, is på innsjøer, åpen fjord.
- Dyr etter årstid. Reinen er på vinterbeite.

**Ferdig når**

- [ ] Vinterverdenen har samme terreng og koordinater som sommerverdenen.

### AP-19 Høstutgave

**Mål:** Høstfarger i bjørkeskog og lyng.

**Størrelse:** Middels. **Status:** Etter [AP-18](#ap-18-vinterutgave-av-rognsund).

**Leveranse**

- Egne blokker for løv og lyng om høsten.

**Ferdig når**

- [ ] Samme terreng og koordinater som sommerverdenen.

### AP-20 Tåke, snøstorm og tidevann

**Mål:** Finne ut hva som er mulig uten mod.

**Størrelse:** Stor. **Status:** Ikke avklart.

**Leveranse**

- Et forsøk for hver, med en kort konklusjon.

**Ferdig når**

- [ ] Det er bestemt hva som lages i datapakken, hva som krever ressurspakke eller mod, og hva som droppes.

## v2.6: Kartet

Kartet som egen attraksjon.

### AP-21 Høydeprofil mellom to punkter

**Mål:** Se hvor bratt det er før du går.

**Størrelse:** Liten. **Status:** Klar.

**Leveranse**

- En kompakt høydefil for hver verden.
- Profil i kartet når du måler avstand.

**Ferdig når**

- [ ] Profilen fra Pollen til toppen av Stjernøya treffer høyeste punkt innenfor 10 meter.
- [ ] Høydefilen er under 2 MB per verden.

### AP-22 Vanlig kart og bilder i samme visning

**Mål:** Bytte mellom Minecraft og virkeligheten.

**Størrelse:** Middels. **Status:** Klar. **Trenger:** Bilder fra lokale bidragsytere.

**Leveranse**

- Veksling til vanlig kart på samme utsnitt.
- Bilder knyttet til steder, med kilde og år.

**Ferdig når**

- [ ] Bildene er brukt med tillatelse eller fri lisens.

## v3.0: Bygdene i 1:1

Detaljerte lokalområder ved siden av oversiktsverdenen.

### AP-23 Pollen i 1:1

**Mål:** Pilot for alle de andre bygdene.

**Størrelse:** Middels. **Status:** Etter [AP-01](#ap-01-parameterne-inn-i-byggemanifestet).

**Leveranse**

- Pollen bygget med `--skala 1`, med veier, kaier, bygningstyper, vinduer og dører.
- Gjerder og steinmurer der de er kartlagt.

**Ferdig når**

- [ ] Husene har riktige mål innenfor én blokk.
- [ ] Noen som er kjent i Pollen, har gått gjennom verdenen.

### AP-24 Reise mellom 1:4 og 1:1

**Mål:** Gå inn i detaljversjonen fra oversiktsverdenen.

**Størrelse:** Middels. **Status:** Etter [AP-23](#ap-23-pollen-i-11).

**Leveranse**

- Detaljområdet som egen dimensjon i Rognsund-verdenen, med datapakke.
- Valg i reiseboka for å gå inn og ut.

**Ferdig når**

- [ ] Turen fram og tilbake virker i 1.21.1 og nyeste versjon.
- [ ] Nedlastingen av Rognsund øker med under 50 MB per bygd.

### AP-25 Resten av bygdene

**Mål:** Store og Lille Kvalfjord, Hakkstabben, Altneset, Olanes, Lillebukt og Alta sentrum.

**Størrelse:** Stor. **Status:** Etter [AP-24](#ap-24-reise-mellom-14-og-11).

**Leveranse**

- Én bygd om gangen, som egne underpakker.

**Ferdig når**

- [ ] Hver bygd oppfyller kravene i [AP-23](#ap-23-pollen-i-11).

### AP-26 Håndlagde bygninger

**Mål:** Steder folk kjenner igjen.

**Størrelse:** Stor. **Status:** Venter på bilder. **Trenger:** Bilder eller tegninger av hver bygning.

**Leveranse**

- Format for modeller med koordinat og retning, og plassering i både 1:4 og 1:1.
- Første modell: Rognsund kirke.
- Deretter Kvalfjord skole, kaiene i Store Kvalfjord, Hakkstabben og Altneset, gruveanlegget i Lillebukt, Nordlyskatedralen, havnene i Alta og Hammerfest, og kjente gårdsbruk.
- Bedre standardbygg: fjærasjå på påler, gårdsbruk og industri.

**Ferdig når**

- [ ] Modellen erstatter det automatiske huset på samme sted.
- [ ] Noen som kjenner bygningen, har godkjent den.

## v3.1: Server og rognsund.com

Fra nedlasting til et sted man kan møtes.

### AP-27 Offentlig server

**Mål:** Besøke Rognsund uten å laste ned noe.

**Størrelse:** Stor. **Status:** Venter på valg. **Trenger:** Valg av drift, kostnad og hvem som har ansvar.

**Leveranse**

- Oppsett for drift, sikkerhetskopi, moderering og beskyttelse mot ødeleggelse.

**Ferdig når**

- [ ] To spillere har reist sammen i en time uten feil.

### AP-28 Direkte skipstrafikk og posisjoner

**Mål:** Se dagens trafikk på fjorden.

**Størrelse:** Stor. **Status:** Venter på valg. **Trenger:** [AP-12](#ap-12-historisk-skipstrafikk-fra-ais) og [AP-27](#ap-27-offentlig-server).

**Leveranse**

- Program ved siden av serveren som henter AIS-posisjoner og flytter båtene.
- Skip og dyr med oppdatert posisjon i kartet.

**Ferdig når**

- [ ] Et skip i kartet ligger under to minutter etter virkeligheten.

### AP-29 Kobling til rognsund.com

**Mål:** Samle stedet, historien og spillet.

**Størrelse:** Middels. **Status:** Venter på valg. **Trenger:** Valg av løsning.

**Leveranse**

- Kart og nedlasting på rognsund.com, og lenker fra reiseboka til stedene der.

**Ferdig når**

- [ ] Det er bestemt hva som ligger hvor, uten to kopier av samme innhold.

## v4.0: Historie og læring

Bygger på dokumenterte kilder. Ingenting skal gjettes.

### AP-30 En bygd før 1944

**Mål:** Vise en bygd slik den var før evakueringen og nedbrenningen.

**Størrelse:** Stor. **Status:** Venter på kilder. **Trenger:** [AP-23](#ap-23-pollen-i-11), og dokumenterte kilder og lokale bidrag.

**Leveranse**

- Kildeliste og kart over hus, naust og kaier for én bygd.
- Verdenen som egen utgave i 1:1.

**Ferdig når**

- [ ] Hvert hus har en kilde, og usikre plasseringer er merket.
- [ ] Lokale bidragsytere har sett gjennom resultatet.

### AP-31 Oppdrag og fortellinger i reiseboka

**Mål:** En grunn til å utforske.

**Størrelse:** Middels. **Status:** Klar.

**Leveranse**

- Beskrivelser av steder, fjell og natur, med kilder.
- Besøkte steder krysses av, og oppdrag låser opp nye.
- Historiske båtruter og fiskeplasser der de er dokumentert.

**Ferdig når**

- [ ] Oppdragene kan fullføres uten andre kommandoer enn reiseboka.

### AP-32 Utgaver for overlevelse og undervisning

**Mål:** Samme landskap, ulik bruk.

**Størrelse:** Stor. **Status:** Venter på valg. **Trenger:** [AP-13](#ap-13-bergarter-fra-ngu) og [AP-31](#ap-31-oppdrag-og-fortellinger-i-reiseboka), og en fagperson for undervisningsdelen.

**Leveranse**

- Overlevelse i nordnorsk kystlandskap: malm, dyr og vær tilpasset stedet.
- Undervisning i geologi, geografi, sjøsamisk kultur og historie.

**Ferdig når**

- [ ] Opplegget er prøvd av en lærer eller elevgruppe.

## Grunnarbeid: Når det trengs

Gir ikke noe synlig alene, og tas når en annen pakke har nytte av det.

### AP-33 Oppdeling av koden

**Mål:** `bygg_oy.py` er for stor til å endres trygt.

**Størrelse:** Middels. **Status:** Etter [AP-02](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging). **Trenger:** [AP-02](#ap-02-tester-for-landskap-dyr-og-avbrutt-bygging). Bør gjøres før [AP-13](#ap-13-bergarter-fra-ngu) til [AP-16](#ap-16-strand-og-undervannslandskap).

**Leveranse**

- Egne moduler for datakilder, terreng, geologi, vegetasjon, vann, bygninger og Minecraft-formatet.
- Verdenene beskrives i konfigurasjonsfiler.

**Ferdig når**

- [ ] Den syntetiske verdenen har de samme chunkene før og etter.

### AP-34 Bygge bare det som er endret

**Mål:** En rettelse skal ikke kreve en full bygging på halvannen time.

**Størrelse:** Middels. **Status:** Etter [AP-01](#ap-01-parameterne-inn-i-byggemanifestet).

**Leveranse**

- Hver byggerute får egen hash av data og rettelser. Bare ruter med endring bygges på nytt.

**Ferdig når**

- [ ] En ny kai i `rettelser/` gir bare nye regioner i den ruten den ligger i.

### AP-35 Hvilket som helst sted i Norge

**Mål:** Generatoren uten lokale unntak.

**Størrelse:** Stor. **Status:** Ikke avklart. **Trenger:** [AP-33](#ap-33-oppdeling-av-koden).

**Leveranse**

- Kommunenummer og utsnitt inn, ferdig verden ut.

**Ferdig når**

- [ ] Tre ulike steder i landet bygges uten kodeendring.

## Ikke planlagt

| Forslag | Hvorfor |
|---|---|
| Hele Altafjorden i 1:1 | Seksten ganger så mange blokker som i dag. Bygdene i 1:1 gir det meste av verdien |
| Troms-siden av Kvænangen | Utenfor området prosjektet handler om |
