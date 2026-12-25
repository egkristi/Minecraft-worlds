# SPDX-License-Identifier: Apache-2.0
"""Husker hvilke byggeruter som er ferdige, så et avbrutt bygg fortsetter der det slapp."""

import json
import shutil
from pathlib import Path

from .motor.ruter import Rute


class Halvferdig:
    """En verden i ruter mens den bygges. Den ligger i en egen mappe, og får sitt endelige navn når alt er ferdig.

    Det som er lagret, brukes bare når versjon er den samme. Den må endres når noe som avgjør terrenget, er endret."""

    def __init__(self, verden: Path, arbeid: Path, versjon: str):
        self.verden, self.arbeid = verden, arbeid
        fil = arbeid / "stat.json"
        self.st = json.loads(fil.read_text(encoding="utf8")) if fil.exists() else {}
        if self.st.get("versjon") != versjon:  # annen kode eller annet utsnitt: begynn på nytt
            shutil.rmtree(verden, ignore_errors=True)
            shutil.rmtree(arbeid, ignore_errors=True)
            self.st = {"versjon": versjon, "ruter": {}}
        (verden / "region").mkdir(parents=True, exist_ok=True)
        arbeid.mkdir(parents=True, exist_ok=True)

    @property
    def ruter(self) -> dict[str, dict]:
        return self.st["ruter"]

    @property
    def kilder(self) -> dict[str, list[str]]:
        """Kildene de ferdige rutene er laget av, og lagene de ga."""
        return self.st.get("kilder", {})

    def ferdig(self, r: Rute) -> bool:
        """Er ruten bygd, og er alle regionfilene like store som da de ble skrevet?"""
        if r.navn not in self.ruter:
            return False
        filer = [(self.fil(x, z), n) for x, z, n in self.ruter[r.navn]["filer"]]
        return all(f.exists() and f.stat().st_size == n for f, n in filer)

    def fil(self, x: int, z: int) -> Path:
        return self.verden / "region" / f"r.{x}.{z}.mca"

    def merk(self, r: Rute, antall: list[int], regioner: list[tuple[int, int]], kilder: dict[str, set[str]]) -> None:
        """Ruten er ferdig. regioner er de som ble skrevet, og antall er trær, hus og skilt."""
        self.ruter[r.navn] = dict(antall=antall, filer=[(x, z, self.fil(x, z).stat().st_size) for x, z in regioner])
        self.st["kilder"] = {k: sorted(v) for k, v in kilder.items()}
        self.lagre()

    def lagre(self) -> None:
        (self.arbeid / "stat.json").write_text(json.dumps(self.st), encoding="utf8")

    @property
    def antall(self) -> list[int]:
        """Trær, hus og skilt i alle rutene."""
        return [sum(q["antall"][i] for q in self.ruter.values()) for i in range(3)]

    def slutt(self) -> None:
        """Verdenen er ferdig. Det neste bygget begynner på nytt."""
        (self.arbeid / "stat.json").unlink()
