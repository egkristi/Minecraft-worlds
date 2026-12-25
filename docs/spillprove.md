# Prøve verdenen i spillet

En liten, oppdiktet verden med dyr og båter åpnes i de offisielle Minecraft-serverne hver gang noe endres på GitHub. Da vet vi at filene ikke bare er riktige på papiret.

## Det som prøves

| Prøve | Feiler når |
|---|---|
| Datapakken lastes | En funksjon som skal virke i versjonen, ikke gjør det |
| Blokkene finnes | Versjonen ikke kjenner en av blokkene generatoren bruker |
| Alle 4096 chunkene lastes | Serveren melder en feil, eller en av 200 tilfeldige blokker er en annen enn den vi skrev |
| Dyrene og båtene er der | Antallet ikke er det samme som i filene |
| Rutebåten når ingen har vært i nærheten på over tre minutter | Den ikke er der planen sier når noen kommer, gamle deler av den blir liggende, eller den ikke forsvinner når alle har dratt |
| En hval, en rutebåt og en rein følges i 80 sekunder i spillet | En av dem står stille, eller båten ikke er på vann |
| En verden med økt byggehøyde, som i 1:1 | Den ikke åpnes, eller det ikke går an å bygge 1000 blokker opp |
| En verden med en ødelagt chunk og en ugyldig funksjon | Feilene ikke blir oppdaget |

Datapakken har noen få funksjoner i to utgaver, for kommandoene er endret mellom versjonene. De som slutter på `_ny`, virker ikke i 1.21.1, og de som slutter på `_gammel`, virker ikke alltid i nyere. Det er ventet.

Serveren har ingen spillere, så i prøven gjelder et rustningsstativ som en spiller for rutebåtene.

Prøven ser ikke hvordan verdenen ser ut for en spiller, og måler ikke bildefrekvens. Det er [AP-06](../ROADMAP.md#ap-06-prøve-i-vanlig-klient).

## Kjøre den selv

Du trenger Java 25, 3 GB ledig minne, og må godta [Mojangs vilkår](https://aka.ms/MinecraftEULA). Det gjør du ved å sette `MINECRAFT_EULA`:

```bash
export MINECRAFT_EULA=true
uv run python tests/minecraftserver.py          # henter serverne, 116 MB, én gang
uv run pytest tests/spill                       # rundt tre minutter
```

Uten den hentes ingenting, og testene blir hoppet over. På GitHub er den satt fordi eieren av repoet godtok vilkårene 25. desember 2026. Jobben kjøres derfor ikke i kopier av repoet.

## Før en verden publiseres

```bash
FERDIG_VERDEN=ut/Stjernoya_1-4 uv run pytest tests/spill -k ferdig
```

Da åpnes rundt 30 regioner fra hele kartet, og den spilleren starter i, i begge serverne. Tre tilfeldige blokker i hver sammenlignes med filene. Resten av regionene leses av `minecraft-worlds kontroller`.

## En ny versjon av Minecraft

Serverne står i [`tests/data/servere.json`](../tests/data/servere.json) med sjekksum. For en ny versjon byttes den nederste linjen. I [versjonslisten til Mojang](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json) har hver versjon en egen fil, og der står `sha1` under `downloads.server`. Den eldste, 1.21.1, er den verdenene bygges for, og blir stående.
