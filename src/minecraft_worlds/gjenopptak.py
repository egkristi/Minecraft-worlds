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
        filer = [(self.verden / "region" / n, byte) for n, byte, _ in self.ruter[r.navn]["filer"]]
        return all(f.exists() and f.stat().st_size == byte for f, byte in filer)

    @property
    def regioner(self) -> dict[str, str]:
        """Alle regionfilene i verdenen, med avtrykk av innholdet."""
        return {n: a for q in self.ruter.values() for n, _, a in q["filer"]}

    def merk(self, r: Rute, antall: list[int], regioner: dict[str, str], kilder: dict[str, set[str]]) -> None:
        """Ruten er ferdig. regioner er filene som ble skrevet, med avtrykk, og antall er trær, hus og skilt."""
        filer = [(n, (self.verden / "region" / n).stat().st_size, a) for n, a in regioner.items()]
        self.ruter[r.navn] = dict(antall=antall, filer=filer)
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
