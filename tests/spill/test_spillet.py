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
from minecraft_worlds.konfigurasjon import les_oppsett
from minecraft_worlds.liv.modeller import MODELS
from minecraft_worlds.liv.seilas import seilas
from minecraft_worlds.minecraft import flate
from minecraft_worlds.minecraft.blokker import BLOCKS
from minecraft_worlds.minecraft.niva import hoydepakke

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


def med_proveperson(verden: Path, til: Path) -> Path:
    """En kopi der et rustningsstativ gjelder som en spiller for rutebåtene. Serveren har ingen spillere."""
    shutil.copytree(verden, til)
    (her,) = (til / "datapacks").glob("*/data/*/function/rute/her.mcfunction")
    t = her.read_text("utf8")
    assert t.count("@a[distance=..") == 4
    her.write_text(
        re.sub(r"@a\[distance=\.\.\d+\]", "@e[type=minecraft:armor_stand,tag=prove,distance=..2000]", t), "utf8"
    )
    return til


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
    (pakke,) = (q.name for q in (verden / "datapacks").iterdir())
    plan = seilas(verden, pakke, 0)  # stillingen for hvert steg i runden
    with minecraftserver.Server(versjon, med_proveperson(verden, tmp_path / "prove"), tmp_path / "server") as s:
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

        # Tiden går bare i spol, så ingenting flytter seg mellom to tall som skal sammenlignes
        hele = sum("rs_rot" in e.get("Tags", []) for e in provested.les_enheter(verden))
        assert s.antall("@e[tag=rs_rot]") == hele, "alle dyrene og båtene er lastet"

        poeng = lambda navn: int(re.search(rf"{navn} has (-?\d+)", s.kjor(f"scoreboard players get {navn} rs_t"))[1])  # type: ignore[index]
        s.spol(4000)  # over tre minutter uten noen i nærheten
        assert s.antall("@e[tag=rs_rute0]") == 0 and poeng("#b0_0") >= 390, "klokka går, uten at noen båter er lastet"
        vest = plan[0]
        s.kjor(f'summon minecraft:armor_stand {vest[0]:.1f} 60 {vest[1]:.1f} {{Tags:["prove"],NoGravity:1b,Marker:1b}}')
        s.spol(20)
        t, (x, _, z) = poeng("#b0_0"), s.sted("@e[tag=rs_b0_0,limit=1]")
        assert math.dist((x, z), plan[t][:2]) < 0.1, "båten er der planen sier, selv om ingen har fulgt den"
        deler = s.antall("@e[tag=rs_b0_0]")
        assert deler == s.antall("@e[tag=rs_b0_0,distance=0..]") == len(MODELS["hurtigbat"])
        t = s.kjor("execute as @e[tag=rs_b0_0] run data get entity @s block_state")
        assert t.count("minecraft:") == deler and "air" not in t, "modellen har blokkene sine i begge versjonene"
        s.kjor('summon minecraft:block_display 10 60 10 {Tags:["rs_b0_0"]}')  # en del som lå igjen fra sist
        s.spol(20)
        assert s.antall("@e[tag=rs_b0_0]") == deler, "gamle deler blir ryddet bort"
        s.kjor('summon minecraft:pig 20 60 20 {Tags:["passasjer"],NoAI:1b,Invulnerable:1b}')
        s.kjor("execute as @e[tag=rs_b0_0,tag=rs_rot] at @s run tp @e[tag=passasjer] ~ ~3 ~")
        s.kjor(f"execute as @e[tag=passasjer] run function {pakke}:ombord")
        fra = s.sted("@e[tag=passasjer,limit=1]")
        s.spol(1200)
        sete = s.sted("@e[tag=rs_b0_0_s0,limit=1]"), s.sted("@e[tag=rs_b0_0_s1,limit=1]")
        her = s.sted("@e[tag=passasjer,limit=1]")
        assert min(math.dist(her[::2], q[::2]) for q in sete) < 0.1 and math.dist(fra, her) > 10, (
            "passasjeren følger med"
        )
        s.kjor("ride @e[tag=passasjer,limit=1] dismount", "kill @e[tag=passasjer]")
        s.kjor(f"execute as @e[tag=prove] at @s run function {pakke}:avganger")
        assert poeng("#b0_0") == poeng("#klokke") % len(plan), "nettkartet regner ut avgangene av båtklokka"
        assert poeng("#timer") * 60 + poeng("#klmin") == poeng("#klokke") // 120
        assert poeng("#funnet") == 1 and 0 <= poeng("#min") <= len(plan) // 120, "avgangene vises ved stoppet"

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
        s.kjor("kill @e[tag=prove]")
        s.spol(20)
        assert s.antall("@e[tag=rs_rute0]") == 0, "båten tas bort når alle har dratt"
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
    prover = stikkprover(til, 3)  # hver chunk trekker med seg naboene, så flere gir for lite minne når serveren lagrer
    # Den nyeste serveren skriver om hver chunk når den lagrer. Det kan ta flere minutter
    with minecraftserver.Server(versjon, til, tmp_path / "server", frist=600) as s:
        kan_ikke = minecraftserver.SERVERE[versjon]["kan_ikke"]
        assert all(f.endswith(kan_ikke) for f in s.feilede_funksjoner()), "disse skal virke i denne versjonen"
        s.kjor(*(f"forceload add {x} {z}" for x, _, z, _ in prover))
        s.spol(100)
        t = s.kjor(*(f"execute if block {x} {y} {z} {b} run say treff" for x, y, z, b in prover))
        assert t.count("] treff") == len(prover) >= 3 * min(len(alle), 30), "blokkene er de vi skrev"
        assert not s.advarsler()


@pytest.mark.parametrize("versjon", minecraftserver.SERVERE)
def test_utvidet_byggehoyde_virker(verden, versjon, tmp_path):
    """Verdener i 1:1 trenger mer enn de vanlige 384 blokkene. Dimensjonen beskrives ulikt i de to versjonene."""
    shutil.copytree(verden, tmp_path / "hoy")
    hoydepakke(tmp_path / "hoy", -80, 1024, les_oppsett().versjon)
    with minecraftserver.Server(versjon, tmp_path / "hoy", tmp_path / "server") as s:
        s.kjor("forceload add 0 0")
        s.spol(100)
        assert "Changed the block at 5, 1000, 5" in s.kjor("setblock 5 1000 5 minecraft:stone")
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
