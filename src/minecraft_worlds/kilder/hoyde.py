# SPDX-License-Identifier: Apache-2.0
"""Høyder som ruter: terreng ("dtm") og overflate ("dom"). Hull i én kilde fylles av den neste."""

import hashlib
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from ..logg import log
from ..motor.terreng import clean_dem
from .cache import IkkeFunnet
from .protokoller.lokal_fil import LokalFil, skriv_rute
from .valg import Kildevalg

SLAG = {"dtm": "terreng", "dom": "overflate"}


class Hoyder:
    """hoyder("dtm", rute, meter per punkt) gir filen med ruten, i projeksjonen crs."""

    def __init__(self, valg: Kildevalg, andre: Sequence[Path] = ()):
        self.valg, self.andre = valg, andre  # andre er mapper med ruter som er hentet før, for andre verdener
        self.kilder = {slag: valg.kilder(lag) for slag, lag in SLAG.items()}
        self.crs = _projeksjon(self.kilder["dtm"])

    @property
    def har_overflate(self) -> bool:
        return bool(self.kilder["dom"])

    def _rute(self, k, q, res) -> Path:
        navn = f"{k.kilde.cachenavn or k.kilde.navn}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif"
        for m in self.andre:
            if (m / navn).exists():
                return m / navn
        return k.rute(q, res, self.crs)

    def __call__(self, slag: str, q, res: float) -> Path:
        funnet: list[tuple[str, Path]] = []
        a, feil = None, []
        for k in self.kilder[slag]:
            try:
                sti = self._rute(k, q, res)
            except Exception as ex:
                feil.append(ex)
                if len(self.kilder[slag]) > 1:
                    log(f"  {k.kilde.navn} ga ikke {SLAG[slag]} her: {str(ex)[:100]}")
                continue
            self.valg.noter(k, SLAG[slag])
            if k is self.kilder[slag][-1] and not funnet:
                return sti
            b, tr = _les(sti)
            a = b if a is None else np.where(np.isfinite(a), a, b)
            funnet.append((k.kilde.navn, sti))
            if np.isfinite(a).all():
                break
        if a is None:
            if not feil or not all(isinstance(f, IkkeFunnet) for f in feil):
                raise feil[-1] if feil else RuntimeError(f"Ingen kilde ga {SLAG[slag]}.")
            return self._tom(q, res)
        if len(funnet) == 1:
            return funnet[0][1]
        merke = hashlib.sha256(repr([(n, p.name) for n, p in funnet]).encode()).hexdigest()[:8]
        sti = self.valg.rot.under(self.valg.oppsett.verden).mappe / f"flettet_{slag}_{merke}_{res:g}m.tif"
        if not sti.exists():
            skriv_rute(sti, a, tr, self.crs)
        return sti

    def _tom(self, q, res: float) -> Path:
        """En rute uten data, for steder utenfor egne filer når det ikke er andre kilder."""
        from rasterio.transform import from_origin

        n = round((q[2] - q[0]) / res)
        sti = self.valg.rot.under(self.valg.oppsett.verden).mappe / f"tom_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif"
        if not sti.exists():
            skriv_rute(sti, np.full((n, n), np.nan, np.float32), from_origin(q[0], q[3], res, res), self.crs)
        return sti


def _projeksjon(kilder: list) -> str:
    """Projeksjonen rutene hentes i. Tjenestene bestemmer, for egne filer kan regnes om."""
    andre = [k.kilde.projeksjon for k in kilder if not isinstance(k, LokalFil) and k.kilde.projeksjon]
    return andre[0] if andre else kilder[0].projeksjon()


def _les(sti: Path):
    import rasterio

    with rasterio.open(sti) as d:
        return clean_dem(d.read(1), d.nodata), d.transform
