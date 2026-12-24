# SPDX-License-Identifier: Apache-2.0
"""En lokal prøvetjener som svarer som karttjenestene, med data om den oppdiktede øya.

Den kan ETag, Range og If-None-Match slik Geonorge gjør det, og husker alt den blir spurt om.
"""

import hashlib
import io
import json
import threading
import zipfile
from collections import Counter
from contextlib import contextmanager
from email.utils import format_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import oppdiktet

DATASETT = "00000000-0000-0000-0000-000000000001"


class Karttjener:
    """Adressene, dataene og det den er spurt om. Endres utgave, er kommunen oppdatert hos kilden."""

    def __init__(self, port: int, idag):
        self.adresse = f"http://127.0.0.1:{port}"
        self.idag = idag  # datetime. Nye utgaver får denne datoen
        self.utgave = {"0101": 1, "0102": 1}
        self.endret = dict.fromkeys(self.utgave, idag)
        self.feed_dato = idag
        self.hoyde_m = 0.0  # legges til alle høydene, som en ny laserskanning
        self.nede: set[str] = set()  # biter av adresser som svarer 500
        self.spurt: list[tuple[str, int, int]] = []  # adresse, kode og antall byte sendt
        self.laas = threading.Lock()

    def oppdater(self, kommune: str, dato) -> None:
        self.utgave[kommune] += 1
        self.endret[kommune] = self.feed_dato = dato

    def telling(self) -> Counter:
        """Antall svar av hvert slag, og tøm listen."""
        with self.laas:
            spurt, self.spurt = self.spurt, []
        return Counter(self._slag(*q) for q in spurt)

    @staticmethod
    def _slag(sti: str, kode: int, byte: int) -> str:
        if kode == 304:
            return "304"
        if "/fil/" in sti:
            return "én byte" if byte == 1 else f"fil {sti[-4:]}"
        if "wcs" in sti:
            return "vindu" if "width=128" in sti else "høyderute" if "hoyde" in sti else "dybder"
        return sti.split("?")[0].split("/")[1]

    def gml(self, kommune: str) -> bytes:
        x, y = 787000 + 10 * self.utgave[kommune], 7813000 + 50 * int(kommune)
        ring = f"{x} {y} {x + 100} {y} {x + 100} {y + 100} {x} {y}"
        return (
            '<gml:FeatureCollection xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:app="http://a.invalid">'
            "<gml:featureMember><app:Myr><app:omrade><gml:Surface><gml:patches><gml:PolygonPatch><gml:exterior>"
            f"<gml:LinearRing><gml:posList>{ring}</gml:posList></gml:LinearRing></gml:exterior></gml:PolygonPatch>"
            "</gml:patches></gml:Surface></app:omrade></app:Myr></gml:featureMember></gml:FeatureCollection>"
        ).encode()

    def svar(self, sti: str, data: bytes | None) -> tuple[bytes, dict[str, str]]:
        """Innholdet på en adresse, og hodene som følger med."""
        if sti == "/feed.xml":
            xml = (
                '<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Grunnkart</title>'
                f"<updated>{self.feed_dato:%Y-%m-%dT%H:%M:%S}</updated>"
                f'<link href="https://a.invalid/csw?x=1&amp;id={DATASETT}"/></entry></feed>'
            ).encode()
            return xml, {"ETag": f'"{hashlib.md5(xml).hexdigest()}"'}
        if sti.startswith("/api/capabilities/"):
            lenker = [{"rel": f"http://rel/{r}", "href": f"{self.adresse}/{r}"} for r in ("area", "order")]
            return json.dumps({"deliveryNotificationByEmail": False, "_links": lenker}).encode(), {}
        if sti == "/area":
            p = [{"code": "25833", "name": "UTM33", "codespace": "x", "formats": [{"name": "GML"}]}]
            return json.dumps(
                [{"code": n, "type": "kommune", "name": n, "projections": p} for n in self.utgave]
            ).encode(), {}
        if sti == "/order":
            nr = json.loads(data or b"")["orderLines"][0]["areas"][0]["code"]
            fil = {"status": "ReadyForDownload", "downloadUrl": f"{self.adresse}/fil/{nr}", "name": f"{nr}.zip"}
            return json.dumps({"files": [fil], "referenceNumber": "1"}).encode(), {}
        if sti.startswith("/fil/"):
            nr = sti[-4:]
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr(zipfile.ZipInfo("kart.gml"), self.gml(nr))
            return b.getvalue(), {
                "ETag": f'"{nr}-{self.utgave[nr]}"',
                "Last-Modified": format_datetime(self.endret[nr], usegmt=True),
            }
        d = oppdiktet.http(sti, data)
        if "wcs-hoyde" in sti and self.hoyde_m:
            d = _loft(d, self.hoyde_m)
        return d, {}


def _loft(d: bytes, m: float) -> bytes:
    from rasterio.io import MemoryFile

    with MemoryFile(d) as f, f.open() as r:
        return oppdiktet.tif(r.read(1) + m, r.transform, r.crs)


@contextmanager
def kjor(idag):
    """Tjeneren, mens blokken varer."""

    class Svarer(BaseHTTPRequestHandler):
        def _svar(self, data=None):
            if any(n in self.path for n in t.nede):
                self._send(500, b"nede", {})
                return
            d, hoder = t.svar(self.path, data)
            if "ETag" in hoder and self.headers.get("If-None-Match") == hoder["ETag"]:
                self._send(304, b"", hoder)
            elif self.headers.get("Range") == "bytes=0-0":
                self._send(206, d[:1], {**hoder, "Content-Range": f"bytes 0-0/{len(d)}"})
            else:
                self._send(200, d, hoder)

        def _send(self, kode, d, hoder):
            with t.laas:
                t.spurt.append((self.path, kode, len(d)))
            self.send_response(kode)
            for k, v in hoder.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(d)))
            self.end_headers()
            self.wfile.write(d)

        def do_GET(self):
            self._svar()

        def do_POST(self):
            self._svar(self.rfile.read(int(self.headers["Content-Length"])))

        def log_message(self, *a):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Svarer) as tjener:
        t = Karttjener(tjener.server_port, idag)
        threading.Thread(target=tjener.serve_forever, daemon=True).start()
        try:
            yield t
        finally:
            tjener.shutdown()
