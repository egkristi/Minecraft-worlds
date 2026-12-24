# SPDX-License-Identifier: Apache-2.0
"""Rutenett fra WCS-tjenester, versjon 1.0 og 2.0."""

import urllib.parse
from pathlib import Path

import numpy as np

from ..cache import Hentet, Kildecache
from ..lager import Del

Boks = tuple[float, float, float, float]  # vest, sør, øst, nord


def _adresse(tjener: str, sporring) -> str:
    return tjener + "?" + urllib.parse.urlencode(sporring)


def is_tiff(d: bytes) -> None:
    if d[:2] not in (b"II", b"MM"):
        raise RuntimeError("Tjenesten svarte ikke med GeoTIFF: " + d[:300].decode("utf8", "replace"))


def er_hoyder(d: bytes) -> None:
    """Høydetjenesten kan svare med et rutemønster av én og samme høyde. Slike ruter skal ikke lagres."""
    from rasterio.io import MemoryFile

    is_tiff(d)
    with MemoryFile(d) as m, m.open() as r:
        a = r.read(1)[::3, ::3]
    v = a[(a > 0.05) & (a < 3000)]
    if v.size > 2000 and len(np.unique(v)) < min(400, v.size * 0.02):
        raise RuntimeError("Høydetjenesten svarte med en ødelagt rute. Prøv igjen.")


RUTE_BYTE = 16_800_000  # så store kan rutene på 2016 x 2016 punkter bli. Medianen er 13,6 MB for terreng
VINDU = 128  # punkter. Tjenesten deler svarene i blokker på 128 x 128, så et mindre vindu sparer ingenting
LIKT_M = 0.005


class Wcs10:
    """WCS 1.0. Gir høyder i den oppløsningen det bes om."""

    LAG = frozenset(("terreng", "overflate"))

    def __init__(self, kilde, cache: Kildecache):
        self.kilde, self.cache = kilde, cache

    def rute(self, q: Boks, res: float, crs: str) -> Path:
        """En rute som GeoTIFF. q er i kartprojeksjonen crs, og res er meter per punkt."""
        navn = f"{self.kilde.cachenavn or self.kilde.navn}_{res:g}m_{q[0]:.0f}_{q[1]:.0f}.tif"
        return self.cache.fil(navn, _Hoyderute(self, navn, q, res, crs))

    def hent(self, q: Boks, bredde: int, hoyde: int, crs: str) -> bytes:
        d = self.cache.http(
            _adresse(
                self.kilde.tjener,
                dict(
                    service="WCS",
                    version="1.0.0",
                    request="GetCoverage",
                    coverage=self.kilde.dekning,
                    crs=crs,
                    bbox=",".join(f"{v:.0f}" for v in q),
                    width=bredde,
                    height=hoyde,
                    format="GeoTIFF",
                ),
            )
        )
        is_tiff(d)
        return d


class _Hoyderute:
    """Én høyderute, og kontrollen av den."""

    def __init__(self, kilde: Wcs10, navn: str, q: Boks, res: float, crs: str):
        self.kilde, self.navn, self.q, self.res, self.crs = kilde, navn, q, res, crs
        self.n = round((q[2] - q[0]) / res)

    def anslag(self) -> int:
        return round(RUTE_BYTE * (self.n / 2016) ** 2)

    def hent(self) -> Hentet:
        d = self.kilde.hent(self.q, self.n, self.n, self.crs)
        er_hoyder(d)
        return Hentet({self.navn: d})

    def kontroller(self, d: Del) -> Hentet | None:
        """Sammenligner et lite vindu med det samme stedet i ruten.

        Tjenesten oppgir verken dato eller ETag, men gir nøyaktig de samme tallene så lenge dataene er de samme. Se
        docs/kilder.md. En ny skanning som bare dekker en del av ruten, kan bli oversett."""
        import rasterio
        from rasterio.io import MemoryFile

        with rasterio.open(self.kilde.cache.stier(d)[self.navn]) as f:
            a = f.read(1)
        rad, kol = mest_land(a, VINDU)
        b = a[rad : rad + VINDU, kol : kol + VINDU]
        x, y = self.q[0] + kol * self.res, self.q[3] - rad * self.res
        vindu = (x, y - b.shape[0] * self.res, x + b.shape[1] * self.res, y)
        with MemoryFile(self.kilde.hent(vindu, b.shape[1], b.shape[0], self.crs)) as m, m.open() as r:
            nytt = r.read(1)
        return None if np.allclose(nytt, b, rtol=0, atol=LIKT_M, equal_nan=True) else self.hent()


def mest_land(a: np.ndarray, n: int) -> tuple[int, int]:
    """Øverste rad og første kolonne i blokken på n x n med mest land. Er flere like gode, brukes den nærmest midten."""
    h, b = max(1, a.shape[0] // n), max(1, a.shape[1] // n)
    land = np.array([[(a[i * n : (i + 1) * n, k * n : (k + 1) * n] > 0.5).sum() for k in range(b)] for i in range(h)])
    i, k = np.nonzero(land == land.max())
    v = int(np.argmin((i - (h - 1) / 2) ** 2 + (k - (b - 1) / 2) ** 2))
    return int(i[v]) * n, int(k[v]) * n


DYBDE_BYTE = 1_000_000  # median av 57 utsnitt i Vest-Finnmark


class Wcs20:
    """WCS 2.0. Gir et utsnitt i oppløsningen tjenesten har."""

    LAG = frozenset(("sjobunn",))

    def __init__(self, kilde, cache: Kildecache):
        self.kilde, self.cache = kilde, cache

    def utsnitt(self, g) -> list[Path]:
        """Området rundt rutenettet g som GeoTIFF, i kildens egen projeksjon."""
        from rasterio.warp import transform_bounds

        b = transform_bounds(g.proj, self.kilde.projeksjon, *g.bounds, densify_pts=50)
        m = 0.02 if self.kilde.projeksjon == "EPSG:4326" else 2000  # litt utenfor, så kanten blir jevn
        q = (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
        x, y = self.kilde.akser
        u = _adresse(
            self.kilde.tjener,
            [
                ("service", "WCS"),
                ("version", "2.0.1"),
                ("request", "GetCoverage"),
                ("coverageId", self.kilde.dekning),
                ("format", "image/tiff"),
                ("subset", f"{y}({q[1]:.4f},{q[3]:.4f})"),
                ("subset", f"{x}({q[0]:.4f},{q[2]:.4f})"),
            ],
        )
        navn = f"{self.kilde.cachenavn or self.kilde.navn}_" + "_".join(f"{v:.3f}" for v in q) + ".tif"
        return [self.cache.adresse(navn, u, is_tiff, DYBDE_BYTE)]
