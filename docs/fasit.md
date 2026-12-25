# Fasit: er verdenen uendret?

En fasit er et avtrykk av innholdet i en ferdig verden, én kode per chunk. Når koden skrives om, viser den med én gang om noe ble annerledes, og hvor.

## Det som kontrolleres

| Fasit | Dekker | Tid | Kjøres |
|---|---|---|---|
| `syntetisk` | Hele Stjernøyas størrelse med oppdiktet terreng, veier, hus, skog og vann. 14 336 chunker | 4–6 minutter | På GitHub |
| `pollen-1-4`, `pollen-1-1` | Ekte kartdata, et område på to ganger to kilometer | 20 sekunder | På GitHub, når [utgivelsen med testgrunnlaget](#testgrunnlaget) finnes |
| `rognsund-30_20-30_30` | To byggeruter av Rognsund med dyr, båter, bok, kart og alle filene rundt | 15 minutter | Lokalt. Trenger hele cachen på 20 GB |

```bash
uv sync
uv run python tests/testgrunnlag.py             # henter kartdataene for Pollen, én gang
uv run pytest -m "not nett and not treg"        # avtrykket virker, og Pollen er uendret
uv run pytest                                   # også den oppdiktede øya
```

Rognsund bygges for hånd:

```bash
uv run minecraft-worlds hent rognsund --bare-mangler
uv run minecraft-worlds bygg rognsund --bare-ruter 30_20 30_30 --ut ut/prove
uv run minecraft-worlds fasit kontroller ut/prove/Rognsund_1-4_prove tests/fasit/rognsund-30_20-30_30.json.gz
```

## Når noe er ulikt

Rapporten sier hvilke chunker det gjelder, og viser blokkene hvis du har en verden å sammenligne med:

```text
Ulik fasiten: 1 chunker og 0 andre filer.
  endret: region/r.7.5.mca, x 3984..3999, z 2768..2783 (ved 70.27137, 22.72498)
1 blokker er ulike:
  /tp 3999 192 2776: andesite → tuff
```

Var endringen ventet, lages fasiten på nytt med `uv run pytest --ny-fasit`, og for Rognsund med `minecraft-worlds fasit lag … --kort`. Commiten skal si hva som er annerledes i verdenen, og hvorfor det er riktig.

## Hvor lik er lik?

Tre ting må være like for at hver chunk skal bli lik: versjonene av bibliotekene, regnemåten til numpy, og mattebiblioteket i operativsystemet. Regnemåten settes i `src/minecraft_worlds/__init__.py`, så den gjelder alle bygg og ikke bare testene. Fasiten gjelder derfor `uv.lock` på **Ubuntu 24.04 med x86-64**. Målingene står i [kilder.md](kilder.md#målt-er-bygget-likt-hver-gang).

På andre systemer kan noen få blokker bli andre steinsorter. Det er ikke en feil i koden, men da sier fasiten «ulik». Windows, macOS og ARM er ikke prøvd.

Testen ser ikke på dette:

- Regionfilenes tidsstempler, `LastPlayed` i `level.dat`, og feltene `bygget`, `generator`, `bygget_av` og `regioner` i `verden.json`.
- Om en ny chunk tilfeldigvis får samme kode som den gamle. Sjansen er én av 16 millioner per endret chunk.

## Testgrunnlaget

Kartdataene for Pollen er klippet ut av en vanlig cache med `tests/lag_testgrunnlag.py`. De er for store for git og ligger i en GitHub-utgivelse. `tests/data/testgrunnlag.json` har adressen og sjekksummene. Finnes ikke utgivelsen, hoppes testene for Pollen over med et varsel. Når den er på plass, settes `paakrevd` til `true` i samme fil. Da feiler GitHub hvis Pollen ikke kan kontrolleres. Har du zip-filene, kan de legges i `.testgrunnlag/` som `data.zip` og `verdener.zip`.
