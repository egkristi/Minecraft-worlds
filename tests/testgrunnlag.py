# SPDX-License-Identifier: Apache-2.0
"""Henter det frosne testgrunnlaget fra GitHub-utgivelsen én gang, og kontrollerer sjekksummen.

    python tests/testgrunnlag.py          henter alt til .testgrunnlag/

Filene er beskrevet i tests/data/testgrunnlag.json. Ingen kartkilde blir spurt. Har du zip-filene fra før, kan de legges i
.testgrunnlag/ som data.zip og verdener.zip. Sjekksummen kontrolleres uansett.
"""

import hashlib
import json
import os
import shutil
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HER = Path(__file__).resolve().parent
MAPPE = Path(os.environ.get("TESTGRUNNLAG", HER.parent / ".testgrunnlag"))


class Mangler(Exception):
    """Utgivelsen med testgrunnlaget finnes ikke."""


def hent(navn, frosset=False):
    """Mappen med det utpakkede arkivet. frosset: bruk bare det som er hentet før."""
    d = json.loads((HER / "data/testgrunnlag.json").read_text(encoding="utf8"))
    q = d["filer"][navn]
    ut = MAPPE / f"{navn}-{q['sha256'][:12]}"
    if ut.exists():
        return ut
    MAPPE.mkdir(parents=True, exist_ok=True)
    arkiv = MAPPE / f"{navn}.zip"
    if frosset and not arkiv.exists():
        raise Mangler(f"{q['fil']} er ikke hentet. Kjør python tests/testgrunnlag.py")
    if not arkiv.exists() or hashlib.sha256(arkiv.read_bytes()).hexdigest() != q["sha256"]:
        try:
            with urllib.request.urlopen(f"{d['adresse']}/{q['fil']}", timeout=300) as r:
                b = r.read()
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            raise Mangler(f"{d['adresse']}/{q['fil']} finnes ikke") from e
        s = hashlib.sha256(b).hexdigest()
        if s != q["sha256"]:
            raise RuntimeError(f"{q['fil']} har feil sjekksum: {s}")
        arkiv.write_bytes(b)
    tmp = ut.with_suffix(".del")
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(arkiv) as z:
        z.extractall(tmp)
    tmp.rename(ut)
    arkiv.unlink()
    return ut


if __name__ == "__main__":
    for n in json.loads((HER / "data/testgrunnlag.json").read_text(encoding="utf8"))["filer"]:
        try:
            print(hent(n))
        except Mangler as e:
            print(f"::warning::Testene for Pollen blir hoppet over: {e}")
