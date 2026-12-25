# SPDX-License-Identifier: Apache-2.0
"""Åpner en liten verden med dyr og båter i de offisielle serverne. Se docs/spillprove.md."""

import json
import math
import os
import re
import shutil
from datetime import timedelta
from pathlib import Path

import numpy as np
import pytest

import karttjener
import minecraftserver
import provested
from minecraft_worlds import bygger
from minecraft_worlds.kilder import oyeblikksbilde
from minecraft_worlds.minecraft import flate
from minecraft_worlds.minecraft.blokker import BLOCKS

HAV, BREDDE = 44, 1024
pytestmark = [
    pytest.mark.treg,
    pytest.mark.skipif(not minecraftserver.godtatt(), reason="MINECRAFT_EULA=true er ikke satt. Se docs/spillprove.md"),
]


@pytest.fixture(scope="module")
def verden(tmp_path_factory) -> Path:
    rot = tmp_path_factory.mktemp("spill")
    provested.lag(rot)
    with pytest.MonkeyPatch.context() as m, karttjener.kjor(provested.DAG - timedelta(days=40)) as t:
        m.setenv("no_proxy", "127.0.0.1")
        p = provested.Prosjekt(rot, t)
        _, b, feil = p.hent(verden="i_spillet")
        assert not feil
        a, o = p.oppsett("--ut", str(rot / "ut"), verden="i_spillet")
        o.data["mapper"]["nettkart"] = str(rot / "ut/kart")
        return bygger.bygg(a, o, oyeblikksbilde.Frossen(p.cache, b))[0]


def funksjonene(verden: Path) -> set[str]:
    (pakke,) = (verden / "datapacks").iterdir()
    rot = pakke / "data" / pakke.name / "function"
    return {f"{pakke.name}:{f.relative_to(rot).with_suffix('').as_posix()}" for f in rot.rglob("*.mcfunction")}


def tekst(blokk: tuple[str, dict]) -> str:
    """Blokken slik den skrives i en kommando."""
    navn, egenskaper = blokk
    return navn + (f"[{','.join(f'{k}={v}' for k, v in egenskaper.items())}]" if egenskaper else "")


def stikkprover(verden: Path, n: int) -> list[tuple[int, int, int, str]]:
    """(x, y, z, blokk) for den øverste blokken i tilfeldige kolonner, lest fra regionfilene."""
    rng, ut = np.random.default_rng(1), []
    for f in sorted((verden / "region").glob("*.mca")):
        rx, rz = (int(v) for v in f.stem.split(".")[1:])
        q = flate.les(f)
        for x, z in rng.integers(0, 512, (n, 2)).tolist():
            ut.append((rx * 512 + x, int(q.bakke[z, x]), rz * 512 + z, tekst(BLOCKS[q.dekke[z, x]])))
    return ut


@pytest.mark.parametrize("versjon", minecraftserver.SERVERE)
def test_verdenen_virker_i_spillet(verden, versjon, tmp_path):
    with minecraftserver.Server(versjon, verden, tmp_path / "server") as s:
        feilet = s.feilede_funksjoner()
        kan_ikke = minecraftserver.SERVERE[versjon]["kan_ikke"]
        assert feilet <= {f for f in funksjonene(verden) if f.endswith(kan_ikke)}, "disse skal virke i denne versjonen"
        assert "_liv" in s.kjor("datapack list enabled"), "datapakken er slått på"

        s.last(BREDDE, BREDDE)
        t = s.kjor(*(f"execute if block 0 300 0 {tekst(b)}" for b in BLOCKS))
        assert len(re.findall("Test (passed|failed)", t)) == len(BLOCKS), (
            f"en blokk finnes ikke i denne versjonen:\n{t}"
        )
        prover = stikkprover(verden, 50)
        t = s.kjor(*(f"execute if block {x} {y} {z} {b} run say treff" for x, y, z, b in prover))
        assert t.count("] treff") == len(prover), "blokkene er de vi skrev"

        s.kjor("tick unfreeze")
        hele = sum("rs_rot" in e.get("Tags", []) for e in provested.les_enheter(verden))
        assert s.antall("@e[tag=rs_rot]") == hele, "alle dyrene og båtene er lastet"

        minst = {"rs_hval": 5, "rs_rute0": 40, "rs_rein": 1}  # blokker hver av dem skal flytte seg
        steder: dict[str, list] = {m: [] for m in minst}
        for m in minst:
            s.kjor(f"tag @e[tag={m},tag=rs_rot,limit=1] add prove_{m}")
        for _ in range(8):  # 80 sekunder i spillet
            for m, q in steder.items():
                q.append(s.sted(f"@e[tag=prove_{m},limit=1]"))
            t = s.kjor(f"execute at @e[tag=prove_rs_rute0] if block ~ {HAV} ~ minecraft:water run say flyter")
            assert "] flyter" in t, f"båten er på land ved {steder['rs_rute0'][-1]}"
            s.spol(200)
        for m, q in steder.items():
            assert max(math.dist(a, b) for a in q for b in q) > minst[m], f"{m} står stille: {q}"
        assert not s.advarsler()


FERDIG = os.environ.get("FERDIG_VERDEN")


@pytest.mark.skipif(not FERDIG, reason="FERDIG_VERDEN er ikke satt. Se docs/spillprove.md")
@pytest.mark.parametrize("versjon", minecraftserver.SERVERE)
def test_en_ferdig_verden_aapnes(versjon, tmp_path):
    """Før en verden publiseres: rundt 30 regioner fra hele kartet, og den spilleren starter i. kontroller leser resten."""
    fra, til = Path(FERDIG or ""), tmp_path / "verden"
    x, _, z = json.loads((fra / "verden.json").read_text("utf8"))["start"]
    alle = sorted(f.name for f in (fra / "region").glob("*.mca"))
    valgt = {f"r.{x >> 9}.{z >> 9}.mca", *alle[:: max(1, len(alle) // 30)]}
    utenom = lambda mappe, navn: [n for n in navn if n.endswith(".mca") and n not in valgt]
    shutil.copytree(fra, til, ignore=utenom)
    prover = stikkprover(til, 8)
    with minecraftserver.Server(versjon, til, tmp_path / "server") as s:
        kan_ikke = minecraftserver.SERVERE[versjon]["kan_ikke"]
        assert all(f.endswith(kan_ikke) for f in s.feilede_funksjoner()), "disse skal virke i denne versjonen"
        s.kjor(*(f"forceload add {x} {z}" for x, _, z, _ in prover))
        s.spol(100)
        t = s.kjor(*(f"execute if block {x} {y} {z} {b} run say treff" for x, y, z, b in prover))
        assert t.count("] treff") == len(prover) >= 8 * min(len(alle), 30), "blokkene er de vi skrev"
        assert not s.advarsler()


def test_feil_i_verdenen_blir_oppdaget(verden, tmp_path):
    """Uten dette vet vi ikke om prøven over ville sagt fra."""
    skadet = tmp_path / "skadet"
    shutil.copytree(verden, skadet)
    f = skadet / "region/r.0.0.mca"
    b = bytearray(f.read_bytes())
    sted = int.from_bytes(b[:3], "big") * 4096
    b[sted + 5 : sted + 200] = bytes(195)  # den første chunken kan ikke pakkes ut
    f.write_bytes(b)
    (pakke,) = (skadet / "datapacks").iterdir()
    (pakke / "data" / pakke.name / "function/steg.mcfunction").write_text("dette er ingen kommando\n")
    with minecraftserver.Server(list(minecraftserver.SERVERE)[-1], skadet, tmp_path / "server") as s:
        assert f"{pakke.name}:steg" in s.feilede_funksjoner()
        assert not s.advarsler()
        s.kjor("forceload add 0 0 255 255")
        s.spol(100)
        assert any("chunk" in l.lower() for l in s.advarsler()), s.slutten()
