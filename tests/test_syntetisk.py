"""Kjører generatoren mot falske karttjenester (uten nett) og kontrollerer høydene i den ferdige verdenen.

Øya her er oppdiktet: formen er kjent, så fasiten er kjent.   python tests/test_syntetisk.py
"""
import sys, io, json, struct, tempfile, zlib, urllib.parse
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bygg_oy as M
from pyproj import Transformer
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from PIL import Image
inv=Transformer.from_crs(M.LOCAL,"EPSG:4326",always_xy=True); fwd=lambda c:Transformer.from_crs(c,M.LOCAL,always_xy=True)
def R(th): return 1+.10*np.sin(3*th+1)+.06*np.sin(7*th)
AX,AY=12200,6000
def rr(x,y): return np.hypot(x/AX,y/AY)/R(np.arctan2(y/AY,x/AX))
def height(x,y):
    r=rr(x,y); return np.where(r<1,np.clip(960*(1-r**2.2)*(.62+.38*np.cos(x/900)*np.cos(y/800)),1.2,None),0)
def tif(a,tr,crs):
    with MemoryFile() as m:
        with m.open(driver="GTiff",height=a.shape[0],width=a.shape[1],count=1,dtype="float32",crs=crs,transform=tr) as d: d.write(a.astype("float32"),1)
        return m.read()
def ll(x,y):
    lo,la=inv.transform(x,y); return [dict(lon=float(a),lat=float(b)) for a,b in zip(np.atleast_1d(lo),np.atleast_1d(la))]
calls=[]
def http(u,data=None,*a,**k):
    calls.append(u)
    if "interpreter" in u: raise RuntimeError("ingen OSM i testen")
    if "stedsnavn" in u: return json.dumps({"navn":[dict(stedsnummer=1,stedstatus="aktiv",navneobjekttype="Fjell",representasjonspunkt=dict(zip(("øst","nord"),inv.transform(3000,500))),stedsnavn=[dict(navnestatus="hovednavn",skrivemåte="Testfjellet",språk="Norsk",skrivemåtestatus="godkjent")])]}).encode()
    if "eox" in u:
        z,y,x=[int(v) for v in u[:-4].split("/")[-3:]]; S=20037508.342789244; ts=2*S/2**z; c=(np.arange(256)+.5)*ts/256
        X,Y=fwd("EPSG:3857").transform(*np.meshgrid(x*ts-S+c,S-y*ts-c)); h=height(X,Y); v=np.clip(1-h/450+.2*np.sin(X/170)*np.sin(Y/210),0,1)[...,None]
        im=np.array([70,95,45])*v+np.array([118,112,108])*(1-v); im[h<=0]=[12,28,48]; im[h>850]=[245,246,250]
        b=io.BytesIO(); Image.fromarray(im.astype("uint8")).save(b,"JPEG",quality=92); return b.getvalue()
    p=urllib.parse.parse_qsl(u.split("?")[1]); q=dict(p)
    if "geonorge" in u: b=[float(v) for v in q["bbox"].split(",")]
    else: s={v.split("(")[0]:[float(n) for n in v.split("(")[1][:-1].split(",")] for k,v in p if k=="subset"}; b=[s["Long"][0],s["Lat"][0],s["Long"][1],s["Lat"][1]]; q["crs"]="EPSG:4326"
    if "geonorge" in u: w,h=int(q["width"]),int(q["height"]); assert w<=2160 and h<=2160; rx,ry=(b[2]-b[0])/w,(b[3]-b[1])/h
    else: rx=ry=1/960; w,h=int((b[2]-b[0])/rx),int((b[3]-b[1])/ry)
    X,Y=fwd(q["crs"]).transform(*np.meshgrid(b[0]+(np.arange(w)+.5)*rx,b[3]-(np.arange(h)+.5)*ry))
    a=height(X,Y) if "geonorge" in u else np.where(rr(X,Y)<1,50,-np.clip((rr(X,Y)-1)*2500,5,460))
    return tif(a,from_origin(b[0],b[3],rx,ry),q["crs"])
M.http = http


def solid(region, x, z):
    """Høyeste terrengblokk i en søyle, pakket ut uavhengig av skrivekoden."""
    import nbtlib
    b = region.read_bytes(); i = ((z >> 4 & 31) * 32 + (x >> 4 & 31)) * 4; p = (struct.unpack(">I", b[i:i + 4])[0] >> 8) * 4096
    n = struct.unpack(">I", b[p:p + 4])[0]; c = nbtlib.File.parse(io.BytesIO(zlib.decompress(b[p + 5:p + 4 + n]))); best = -999
    skip = {"air", "water", "short_grass", "fern", "birch_leaves", "birch_log", "oak_sign"}
    for s in c["sections"]:
        P = [str(q["Name"])[10:] for q in s["block_states"]["palette"]]; bits = max(4, (len(P) - 1).bit_length()); per = 64 // bits; D = s["block_states"].get("data")
        for y in range(16):
            k = y * 256 + (z & 15) * 16 + (x & 15); v = P[0] if D is None else P[int(D[k // per]) % (1 << 64) >> k % per * bits & (1 << bits) - 1]
            if v not in skip: best = max(best, int(s["Y"]) * 16 + y)
    return best


def main():
    tmp = Path(tempfile.mkdtemp()); G = []; init = M.Grid.__init__
    M.Grid.__init__ = lambda self, *a: (init(self, *a), G.append(self))[0]
    sys.argv = ["bygg_oy.py", "stjernoya", "--ut", str(tmp / "ut"), "--cache", str(tmp / "cache"), "--prosesser", "1"]; M.main(); g = G[-1]
    rng = np.random.default_rng(1); err = []
    while len(err) < 150:
        x, z = int(rng.integers(g.W)), int(rng.integers(g.H)); h = float(height(g.w + (x + .5) * g.s, g.n - (z + .5) * g.s))
        if h > 5: err.append(solid(tmp / f"ut/Stjernoya_1-4/region/r.{x >> 9}.{z >> 9}.mca", x, z) - M.SEA - h / g.s)
    e = np.abs(err); print(f"høydeavvik i blokker: median {np.median(e):.2f}, 95 % {np.percentile(e, 95):.2f}, maks {e.max():.2f}")
    assert np.percentile(e, 95) <= 1.0, "terrenget treffer ikke fasiten"


if __name__ == "__main__": main()
