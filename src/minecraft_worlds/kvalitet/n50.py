# SPDX-License-Identifier: Apache-2.0
"""Det N50 vet, som ikke er brukt til å bygge verdenen: høydepunkter, kystlinja og grunnflatene til større bygninger."""

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from ..kilder.gml import objekter
from ..kilder.protokoller.geonorge import finn_gml
from ..motor.rutenett import Grid


@dataclass
class Fasit:
    """Alt i blokker, med x mot øst og z mot sør."""

    hoyder: np.ndarray  # (x, z, moh.)
    kyst: np.ndarray  # (x, z)
    bygninger: list  # polygoner


def les(n50, kommuner: Iterable[str], G: Grid) -> Fasit:
    from pyproj import Transformer
    from shapely.geometry import Polygon

    T = Transformer.from_crs(n50.kilde.projeksjon, G.proj, always_xy=True).transform
    blokker = lambda a: np.column_stack(G.cell(*T(a[:, 0], a[:, 1])))
    hp, ky, bygg = [], [np.zeros((0, 2))], []
    for k in kommuner:
        filer = n50.hent(k)
        if filer is None:
            continue
        for _, e, g in objekter(finn_gml(filer, "Hoyde"), {"Terrengpunkt", "TrigonometriskPunkt"}):
            z = next((float(e[q]) for q in ("høyde", "hoyde") if q in e), None)
            p = next((q[1] for q in g if q[0] == "punkt"), None)
            if z is not None and p is not None:
                hp.append((*(float(v) for v in G.cell(*T(p[0], p[1]))), z))
        for _, _e, g in objekter(finn_gml(filer, "Arealdekke"), {"Kystkontur"}):
            ky += [blokker(q[1]) for q in g if q[0] == "linje"]
        for _, _e, g in objekter(finn_gml(filer, "BygningerOgAnlegg"), {"Bygning"}):
            for q in g:
                if q[0] == "flate" and len(q[1]) > 3 and (f := Polygon(blokker(q[1]))).is_valid:
                    bygg.append(f)
    return Fasit(np.array(hp).reshape(-1, 3), np.concatenate(ky), bygg)
