# SPDX-License-Identifier: Apache-2.0
"""De offisielle Minecraft-serverne: henter dem, starter dem med en verden, og snakker med dem.

    MINECRAFT_EULA=true python tests/minecraftserver.py          henter serverne til .servere/

Bare den som har godtatt Mojangs vilkår, kan sette MINECRAFT_EULA. Uten den hentes ingenting, og testene hoppes over.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HER = Path(__file__).resolve().parent
MAPPE = Path(os.environ.get("MINECRAFT_SERVERE", HER.parent / ".servere"))
BESKRIVELSE = json.loads((HER / "data/servere.json").read_text(encoding="utf8"))
SERVERE = {q["versjon"]: q for q in BESKRIVELSE["servere"]}

# Advarsler som ikke handler om verdenen: innlogging hos Mojang, serveren uten innlogging, og en treg maskin
KJENTE = (
    "Yggdrasil", "yggdrasil", "minecraftservices", "Minecraft Services Discovery", "authlib", "Services are unavailable", "OFFLINE/INSECURE MODE", "will make no attempt",
    "While this makes", "To change this", "Can't keep up", "Ambiguity between arguments", "sun.misc.Unsafe",
    "DragonFight",  # level.dat sier ikke noe om dragen i The End, og da begynner den forfra
    "Failed to load function",  # telles for seg, se feilede_funksjoner
)  # fmt: skip


class Serverfeil(AssertionError):
    pass


def godtatt() -> bool:
    return os.environ.get("MINECRAFT_EULA") == "true"


def hent(versjon: str, frosset: bool = False) -> Path:
    """Serverfila, med kontrollert sjekksum. Med frosset hentes ingenting."""
    sha1 = SERVERE[versjon]["sha1"]
    fil = MAPPE / f"{versjon}-{sha1[:12]}.jar"
    if fil.exists():
        return fil
    if frosset or not godtatt():
        raise FileNotFoundError(f"Serveren for {versjon} er ikke hentet. Se docs/spillprove.md")
    with urllib.request.urlopen(BESKRIVELSE["adresse"].format(sha1=sha1), timeout=300) as r:
        b = r.read()
    if (fikk := hashlib.sha1(b).hexdigest()) != sha1:
        raise RuntimeError(f"Serveren for {versjon} har feil sjekksum: {fikk}")
    MAPPE.mkdir(parents=True, exist_ok=True)
    tmp = fil.with_suffix(".del")
    tmp.write_bytes(b)
    tmp.rename(fil)
    return fil


def java() -> str:
    """Java 25 eller nyere. GitHub har den i en egen mappe."""
    hjem = os.environ.get("JAVA_HOME_25_X64")
    return f"{hjem}/bin/java" if hjem else "java"


class Server:
    """Serveren mens blokken varer. Tiden står stille til noen starter den."""

    def __init__(self, versjon: str, verden: Path, mappe: Path, frist: float = 240, minne: str = "2500M"):
        self.jar, self.verden, self.mappe, self.frist = hent(versjon, frosset=True), verden, mappe, frist
        self.minne = minne
        self.nr = 0

    def __enter__(self) -> "Server":
        self.mappe.mkdir(parents=True)
        shutil.copytree(self.verden, self.mappe / "world")
        (self.mappe / "eula.txt").write_text(f"eula={str(godtatt()).lower()}\n")
        egenskaper = {
            "level-name": "world", "online-mode": "false", "server-ip": "127.0.0.1", "server-port": "0",
            "view-distance": "4", "max-tick-time": "-1", "pause-when-empty-seconds": "0",
        }  # fmt: skip
        (self.mappe / "server.properties").write_text("".join(f"{k}={v}\n" for k, v in egenskaper.items()))
        self.ut = self.mappe / "ut.log"
        with open(self.ut, "wb") as ut:
            self.p = subprocess.Popen(
                [java(), f"-Xmx{self.minne}", "-jar", str(self.jar), "nogui"],
                cwd=self.mappe, stdin=subprocess.PIPE, stdout=ut, stderr=subprocess.STDOUT,
            )  # fmt: skip
        try:
            self.vent(r"Done \(")
            self.kjor("tick freeze")
        except BaseException:
            self.p.kill()
            raise
        return self

    def __exit__(self, slag, *a) -> None:
        if self.p.poll() is None:
            self._skriv("stop")
        try:
            kode = self.p.wait(self.frist)
        except subprocess.TimeoutExpired:
            self.p.kill()
            raise
        if slag is None and kode:
            raise Serverfeil(f"Serveren stoppet med kode {kode}:\n{self.slutten()}")

    @property
    def logg(self) -> str:
        return self.ut.read_text("utf8", errors="replace")

    def slutten(self) -> str:
        return "\n".join(self.logg.splitlines()[-40:])

    def _skriv(self, kommando: str) -> None:
        assert self.p.stdin
        self.p.stdin.write((kommando + "\n").encode())
        self.p.stdin.flush()

    def vent(self, monster: str, fra: int = 0) -> str:
        """Loggen fra og med tegn nummer fra, når mønsteret er kommet."""
        slutt = time.monotonic() + self.frist
        while not re.search(monster, tekst := self.logg[fra:]):
            if self.p.poll() is not None:
                raise Serverfeil(f"Serveren stoppet med kode {self.p.returncode}:\n{self.slutten()}")
            if time.monotonic() > slutt:
                raise Serverfeil(f"Ventet {self.frist:.0f} s på «{monster}»:\n{self.slutten()}")
            time.sleep(0.1)
        return tekst

    def kjor(self, *kommandoer: str) -> str:
        """Det serveren skriver mens den utfører kommandoene."""
        fra = len(self.logg)
        self.nr += 1
        for k in (*kommandoer, f"say svar {self.nr}."):
            self._skriv(k)
        return self.vent(rf"svar {self.nr}\.", fra)

    def spol(self, steg: int) -> None:
        """Lar det gå så mange steg, så fort maskinen klarer. Det er tjue i sekundet."""
        fra = len(self.logg)
        self.kjor(f"tick sprint {steg}t")
        self.vent("Sprint completed", fra)

    def last(self, bredde: int, hoyde: int) -> None:
        """Laster alle chunkene fra (0, 0), og venter til de er klare. Én kommando tar høyst 256 chunker."""
        ruter = [(x, z) for x in range(0, bredde, 256) for z in range(0, hoyde, 256)]
        self.kjor(*(f"forceload add {x} {z} {x + 255} {z + 255}" for x, z in ruter))
        hjorner = [(x + a, z + b) for x, z in ruter for a in (0, 255) for b in (0, 255)]
        slutt = time.monotonic() + self.frist
        while True:
            t = self.kjor(*(f"execute if loaded {x} 0 {z} run say klar" for x, z in hjorner))
            if t.count("] klar") == len(hjorner):
                return
            if time.monotonic() > slutt:
                raise Serverfeil(f"Bare {t.count('] klar')} av {len(hjorner)} hjørner er lastet:\n{self.slutten()}")
            time.sleep(1)

    def antall(self, velger: str) -> int:
        t = self.kjor(f"execute if entity {velger}")
        m = re.search(r"Test passed\W+[Cc]ount: (\d+)", t)
        return int(m[1]) if m else 0

    def sted(self, velger: str) -> tuple[float, ...]:
        """(x, y, z) for det velgeren finner."""
        t = self.kjor(f"data get entity {velger} Pos")
        m = re.search(r"entity data: \[(\S+)d, (\S+)d, (\S+)d\]", t)
        if not m:
            raise Serverfeil(f"Fant ikke {velger}:\n{t}")
        return tuple(float(v) for v in m.groups())

    def feilede_funksjoner(self) -> set[str]:
        """Funksjonene i datapakken som denne versjonen ikke forstår."""
        return set(re.findall(r"Failed to load function (\S+)", self.logg))

    def advarsler(self) -> list[str]:
        """Linjene med feil og advarsler som kan gjelde verdenen, som en chunk som ikke kan leses."""
        return [
            l
            for l in self.logg.splitlines()
            if re.search(r"/(ERROR|WARN|FATAL)\]", l) and not any(k in l for k in KJENTE)
        ]


if __name__ == "__main__":
    if not godtatt():
        sys.exit(f"Les {BESKRIVELSE['eula']}, og sett MINECRAFT_EULA=true hvis du godtar vilkårene.")
    for v in SERVERE:
        print(hent(v))
