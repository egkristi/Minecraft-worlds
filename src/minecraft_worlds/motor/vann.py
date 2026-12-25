# SPDX-License-Identifier: Apache-2.0
"""Innsjøer og elver."""

import numpy as np
from scipy import ndimage as ndi

from ..logg import log
from . import bekker, bygarder
from .landskap import NOWATER
from .rutenett import dist_to
from .veier import ASFALTERTE, GRUSVEIER

INNTIL_BYGD = 0.1  # et vann som ikke er i kartet, og har mer av kanten sin enn dette mot hus og vei, er en flat tomt


def grow_water(seed, h, ok, s):
    """Vann måles med noen cm bølgestøy. Fra de helt flate delene vokser vannet til alt sammenhengende på samme nivå."""
    lab, n = ndi.label(seed & ok)
    size = np.bincount(lab.ravel())
    size[0] = 0
    seed = (size * s * s >= 150)[lab]
    del lab
    lab, n = ndi.label(((ndi.maximum_filter(h, 3) - ndi.minimum_filter(h, 3)) < 0.06 * s) & ok | seed)
    out = np.zeros(h.shape, bool)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        sd = seed[sl] & (lab[sl] == i)
        if not sd.any():
            continue
        j = ndi.distance_transform_edt(~sd, return_distances=False, return_indices=True)
        z = h[sl]
        base = ndi.median_filter(np.where(sd, z, z[tuple(j)]), 3)
        out[sl] |= (lab[sl] == i) & (np.abs(z - base[tuple(j)]) < 0.3)
    return ndi.binary_closing(out, iterations=1) & ok | out


def bygd(kart, g):
    """Der kartet har hus, bilvei, rullebane eller idrettsplass. Det er tørt der, uansett hvor flatt det er. Broer er ikke med."""
    from rasterio.features import rasterize

    m = kart.mask(["building", "rullebane", "idrettsplass"], g, touched=True)
    vei = [l.buffer(3) for l, t in kart.line if t.get("highway") in GRUSVEIER + ASFALTERTE and "bro" not in t]
    if vei:
        m |= rasterize(vei, g.shape, transform=g.tr, all_touched=True, dtype="uint8").astype(bool)
    return m


def uten_tomter(vann, kartlagt, tort):
    """Vannet uten de flate tomtene i byer og havner. Vann som finnes i kartet, beholdes alltid."""
    nr, n = ndi.label(vann)
    if not n:
        return vann
    tell = lambda m: np.bincount(nr[m], minlength=n + 1)
    kors = ndi.generate_binary_structure(2, 1)
    kant = tell(vann & ~ndi.binary_erosion(vann, kors, border_value=1))
    tomt = (tell(vann & ndi.binary_dilation(tort, kors)) > INNTIL_BYGD * kant) & (tell(vann & kartlagt) == 0)
    return vann & ~tomt[nr]


I_KARTET_M2 = 5000  # N50 har alle vann som er større enn dette
MORKT = 60  # grønt i satellittbildet, fra 0 til 255. 95 % av de kjente vannene i Finnmark er mørkere


def uten_jorder(vann, kartlagt, dyrket, annet, lys, s):
    """Vannet uten de flate jordene og myrene. lys er det grønne i bildet, og annet er skog og myr i kartet.

    Et jorde kan være like flatt som et vann. Et stort vann som kartet ikke har, er ekte bare når kartet ikke sier at det er
    noe annet der, og bildet er mørkt. Små tjern i skog og myr er ikke i kartet, og beholdes."""
    nr, n = ndi.label(vann)
    if not n:
        return vann
    tell = lambda m: np.bincount(nr[m], minlength=n + 1)
    alle = np.maximum(1, np.bincount(nr.ravel(), minlength=n + 1))
    lyst = np.bincount(nr.ravel(), lys.ravel(), n + 1) / alle > MORKT
    stort = alle * s * s > I_KARTET_M2
    feil = (tell(vann & dyrket) > alle / 2) | (stort & (lyst | (tell(vann & (dyrket | annet)) > alle / 2)))
    return vann & ~(feil & (tell(vann & kartlagt) == 0))[nr]


NAER_FLATEN_M, SLAKT = 1.5, 0.05  # et sted i et kartlagt vann er vann når det er så nær flaten, og så slakt


def hele_vann(vann, nr, antall, h, s):
    """Vann inne i et kartlagt vann, der laserdataene ikke er helt flate. nr er nummeret til vannet i kartet, og 0 på land.

    Vann gir få målepunkter, og terrenget mellom dem er regnet ut. Da heller flaten svakt. Et skjær stikker opp og er brattere."""
    inne = vann & (nr > 0)
    if not inne.any():
        return inne
    flaten = np.zeros(antall + 1, np.float32)
    med = np.unique(nr[inne])
    flaten[med] = ndi.median(h, np.where(inne, nr, 0), med)
    har = np.zeros(antall + 1, bool)
    har[med] = True
    jevnt = ndi.maximum_filter(h, 3) - ndi.minimum_filter(h, 3) < SLAKT * 2 * s
    # toppen av et skjær kan også være flat, men den henger ikke sammen med vannet
    return ndi.binary_propagation(inne, mask=inne | har[nr] & jevnt & (np.abs(h - flaten[nr]) < NAER_FLATEN_M))


def innsjoer(L, flat, rod):
    """Vannflater fra laserdata og kart. flat er flate områder, og rod er det røde i bildet eller den kanalen som skiller vann fra snø. Gir antallet."""
    g, s, shape, osm, h, land, ground, water = L.g, L.g.s, L.g.shape, L.kart, L.h, L.land, L.ground, L.water
    log("Innsjøer og elver")
    lake = np.zeros(shape, bool)
    wm = osm.mask(["water"], g)
    if flat is not None:
        tort = bygd(osm, g)
        malt = grow_water(flat > 0.5, h, land & (rod < 170) & ~tort, s)
        kartlagt = osm.mask(["water", "innsjo", "elv"], g, touched=True)
        malt = uten_tomter(malt, kartlagt, tort)
        # bare et kart som har alle vannene, kan si at noe ikke er vann
        if osm.poly.get("innsjo") or osm.poly.get("dyrket"):
            malt = uten_jorder(malt, kartlagt, osm.mask(["dyrket"], g), osm.mask(["wood", "wetland"], g), rod, s)
        wm |= malt
    n50 = osm.mask(["innsjo"], g) & land
    if n50.any():  # kartlagte vann som laserdataene ikke fant. Ellers er laserdataene mest nøyaktige
        lb, k = ndi.label(n50)
        a_ = np.bincount(lb.ravel(), minlength=k + 1)
        ny = np.bincount(lb.ravel(), wm.ravel(), k + 1) < 0.1 * a_
        ny[0] = False
        wm = wm | ndi.binary_erosion(ny[lb]) | hele_vann(wm, lb, k, h, s)
        del lb
    del n50
    lab, npond = ndi.label(wm & land)
    if npond:
        idx = np.flatnonzero(np.bincount(lab.ravel())[1:] * s * s >= max(150, 3 * s * s)) + 1
        ok = np.zeros(npond + 1, bool)
        ok[idx] = True
        lab[~ok[lab]] = 0
        if len(idx):
            lvl = np.full(npond + 1, NOWATER, np.int16)
            sl = ndi.find_objects(lab)
            for i in idx:
                sub = lab[sl[i - 1]] == i
                v = ground[sl[i - 1]][sub]
                q = np.percentile(v, (15, 90))
                lvl[i] = round(float(q[0]))
                if q[1] - q[0] > max(1.5, 4 / s):
                    lvl[i] = NOWATER
                    lab[sl[i - 1]][sub] = 0  # henger over flere nivåer: ikke én vannflate
            idx = idx[lvl[idx] > NOWATER]
            lvl[idx] = np.maximum(lvl[idx], L.omr.hav)
            lake = lab > 0
            flate = lvl[lab]
            dd = dist_to(~lake) * s
            ring = ndi.maximum_filter(flate, 3)
            r = land & ~lake & (ring > NOWATER)
            ground[r] = np.maximum(ground[r], ring[r])
            water[lake] = flate[lake]
            ground[lake] = (flate - np.maximum(1, np.round(np.minimum(dd * 0.18, 25) / s)).astype(np.int16))[lake]
    L.lake = lake
    return len(idx) if npond else 0


def elver(L, antall_innsjoer):
    """Kartlagte elver og bekker, og beregnede bekker der ingen er kartlagt."""
    from rasterio.features import rasterize

    g, s, shape, osm, h, land, lake, ground, water = (
        L.g,
        L.g.s,
        L.g.shape,
        L.kart,
        L.h,
        L.land,
        L.lake,
        L.ground,
        L.water,
    )
    riv = np.zeros(shape, bool)
    for k, wd in (("stream", 2), ("river", 9)):
        ls = [
            l.buffer(wd / 2) if wd > s else l for l, t in osm.line if t.get("waterway") == k and t.get("tunnel") is None
        ]
        if ls:
            riv |= rasterize(ls, shape, transform=g.tr, all_touched=wd <= s, dtype="uint8").astype(bool)
    riv |= osm.mask(["elv"], g) & land & ~lake  # store elver har kartlagt bredde
    riv &= land & ~lake
    top = np.where(water > ground, water, ground)
    bakken = top.copy()
    smale = riv & ~osm.mask(["elv"], g)
    if land.any():
        kartlagt = [l for l, t in osm.line if t.get("waterway") == "kartlagt"] if L.omr.regler.bekker == "kart" else []
        if kartlagt:
            seg = bekker.fra_kartet(kartlagt, h, g)
        else:
            seg = bygarder.uten_bekker(L, L.terskler.hent("bekker", lambda: bekker.beregn(h, land, g)))
        ny, km = bekker.tegn(L, seg, riv, top, grove=bool(kartlagt) or "bekker" in L.terskler.faste)
        riv |= ny
        smale |= ny
        log(
            f"  {antall_innsjoer} innsjøer og tjern, {km:.0f} km bekker {'fra kartet' if kartlagt else 'beregnet fra terrenget'}"
        )
    up = ndi.maximum_filter(np.where(riv | lake, top, NOWATER), 3)
    fall = np.where(riv, np.clip(up - top - 1, 0, 40), 0).astype(np.uint8)
    water[riv] = top[riv]
    ground[riv] = top[riv] - 1
    L.riv, L.fall, L.over_bekk = riv, fall, np.where(smale, bakken, NOWATER)
