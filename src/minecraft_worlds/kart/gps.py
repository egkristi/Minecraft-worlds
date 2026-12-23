# SPDX-License-Identifier: Apache-2.0
"""Regner mellom GPS-koordinater og Minecraft-koordinater.

uv run minecraft-worlds gps ut/Stjernoya_1-4 70.3415 22.8356        -> blokk og /tp-kommando
uv run minecraft-worlds gps ut/Stjernoya_1-4 --blokk 5079 1818      -> breddegrad og lengdegrad
"""

import argparse
import json
from pathlib import Path


class Verden:
    def __init__(self, path):
        from pyproj import Transformer

        p = Path(path)
        self.d = json.loads((p / "verden.json" if p.is_dir() else p).read_text(encoding="utf8"))
        self.T = Transformer.from_crs("EPSG:4326", self.d["projeksjon"], always_xy=True)

    def til_blokk(self, lat, lon):
        x, y = self.T.transform(lon, lat)
        w, n = self.d["nordvest"]
        s = self.d["meter_per_blokk"]
        return int((x - w) // s), int((n - y) // s)

    def til_gps(self, x, z):
        w, n = self.d["nordvest"]
        s = self.d["meter_per_blokk"]
        lon, lat = self.T.transform(w + (x + 0.5) * s, n - (z + 0.5) * s, direction="INVERSE")
        return lat, lon


def main(argv=None):
    ap = argparse.ArgumentParser(prog="minecraft-worlds gps", description="GPS til Minecraft og tilbake")
    ap.add_argument("verden")
    ap.add_argument("a", type=float)
    ap.add_argument("b", type=float)
    ap.add_argument("--blokk", action="store_true", help="tallene er x og z i spillet")
    q = ap.parse_args(argv)
    v = Verden(q.verden)
    if q.blokk:
        print("{:.6f}, {:.6f}".format(*v.til_gps(q.a, q.b)))
    else:
        x, z = v.til_blokk(q.a, q.b)
        W, H = v.d["storrelse"]
        print(f"x={x} z={z}\n/tp @s {x} 318 {z}" if 0 <= x < W and 0 <= z < H else f"x={x} z={z} (utenfor verdenen)")


if __name__ == "__main__":
    main()
