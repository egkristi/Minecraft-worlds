# SPDX-License-Identifier: Apache-2.0
"""Egne GeoTIFF-filer: høyder, dybder eller flyfoto."""

import hashlib
from pathlib import Path

import numpy as np

from ...motor.rutenett import warp_into
from ..cache import Kildecache
from ..lager import midlertidig
from ..nett import IkkeFunnet

INGEN = -9999.0


class LokalFil:
    """Én eller flere GeoTIFF-filer på denne maskinen."""

    LAG = frozenset(("terreng", "overflate", "sjobunn", "bilde"))

    def __init__(self, kilde, cache: Kildecache):
        self.kilde, self.cache = kilde, cache
        self.filer = [Path(f) for f in kilde.filer]

    def _projeksjon(self, d) -> str:
        if not (d.crs or self.kilde.projeksjon):
            raise RuntimeError(f"{d.name} mangler georeferanse. Oppgi projeksjon for {self.kilde.navn}.")
        return d.crs or self.kilde.projeksjon

    def projeksjon(self) -> str:
        """Projeksjonen til den første filen. Rutene er i meter, så den kan ikke være i grader."""
        import rasterio
        from rasterio.crs import CRS

        with rasterio.open(self.filer[0]) as d:
            crs = CRS.from_user_input(self._projeksjon(d))
        if crs.is_geographic:
            raise RuntimeError(f"{self.filer[0].name} er i grader. Legg til en kilde i meter etter den i lag.terreng.")
        return crs.to_string()

    def rute(self, q, res: float, crs: str) -> Path:
        """Filene lagt i en rute med samme form som de andre høydekildene gir."""
        import rasterio
        from rasterio.crs import CRS
        from rasterio.transform import from_origin
        from rasterio.warp import Resampling, reproject

        n = round((q[2] - q[0]) / res)
        ut, tr = np.full((n, n), np.nan, np.float32), from_origin(q[0], q[3], res, res)
        merke = hashlib.sha256()
        for f in self.filer:
            merke.update(f"{f.resolve()} {f.stat().st_size} {f.stat().st_mtime_ns};".encode())
        navn = self.kilde.cachenavn or self.kilde.navn
        sti = self.cache.avledet / f"{navn}_{merke.hexdigest()[:8]}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif"
        if sti.exists():
            return sti
        for f in self.filer:
            with rasterio.open(f) as d:
                src = self._projeksjon(d)
                grov = d.res[0] * (111_000 if CRS.from_user_input(src).is_geographic else 1) > res / 1.2
                del_ = np.full_like(ut, np.nan)
                reproject(
                    rasterio.band(d, 1),
                    del_,
                    src_crs=src,
                    dst_crs=crs,
                    dst_transform=tr,
                    dst_nodata=np.nan,
                    resampling=Resampling.bilinear if grov else Resampling.average,
                )
            ut = np.where(np.isfinite(ut), ut, del_)
        if not np.isfinite(ut).any():
            raise IkkeFunnet(f"{self.kilde.navn} dekker ikke ruten.")
        skriv_rute(sti, ut, tr, crs)
        return sti

    def utsnitt(self, g) -> list[Path]:
        """Filene slik de er. Dybder er negative tall under havflaten, som hos EMODnet."""
        return self.filer

    def bilde(self, g, near) -> np.ndarray:
        """Fargene i rutenettet g, som (3, høyde, bredde). NaN utenfor bildene."""
        import rasterio

        ut = np.full((3, *g.shape), np.nan, np.float32)
        for f in self.filer:
            with rasterio.open(f) as d:
                src = self._projeksjon(d)
                gyldig = d.dataset_mask() > 0
                for i in range(3):
                    a = d.read(i + 1).astype(np.float32)
                    a[~gyldig] = np.nan
                    warp_into(ut[i], a, d.transform, src, g, "average" if d.res[0] < g.s else "bilinear")
        return ut


def skriv_rute(sti: Path, a: np.ndarray, tr, crs: str) -> None:
    """Lagrer en rute med høyder. Den får sitt endelige navn først når alt er skrevet."""
    import rasterio

    sti.parent.mkdir(parents=True, exist_ok=True)
    tmp = midlertidig(sti)
    h, b = a.shape
    with rasterio.open(
        tmp, "w", driver="GTiff", height=h, width=b, count=1, dtype="float32", crs=crs, transform=tr, nodata=INGEN
    ) as d:
        d.write(np.nan_to_num(a, nan=INGEN).astype(np.float32), 1)
    tmp.replace(sti)
