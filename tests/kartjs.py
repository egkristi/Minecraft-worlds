# SPDX-License-Identifier: Apache-2.0
"""Kjører docs/kart/kartlogikk.js i Node, så det nettkartet regner ut kan prøves fra Python."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[1] / "docs"
NODE = shutil.which("node")
GPS = "const gps = (x, z) => [70.3 - z / 1e5, 22.8 + x / 1e5];"


def js(kode: str):
    """Verdien av funksjonskroppen kode, der K er kartlogikk.js."""
    if not NODE:
        assert not os.environ.get("CI"), "Node mangler på GitHub, og da ville disse testene blitt hoppet over"
        pytest.skip("trenger Node")
    program = f"const K = require({json.dumps(str(DOCS / 'kart/kartlogikk.js'))}); {GPS}"
    program += f"process.stdout.write(JSON.stringify((() => {{ {kode} }})()))"
    return json.loads(subprocess.run([NODE, "-"], input=program, capture_output=True, text=True, check=True).stdout)
