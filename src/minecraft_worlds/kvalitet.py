# SPDX-License-Identifier: Apache-2.0
"""Måler en ferdig verden mot uavhengige kartdata og skriver en rapport. Gjelder verdener som bygges i ruter.

    minecraft-worlds kontroller <verden>

Høydepunktene og kystlinja i N50 er ikke brukt til å bygge verdenen, så de er en ekte kontroll. Båtene i rute kontrolleres steg
for steg, slik kommandoene i den ferdige datapakken flytter dem.
"""

import argparse
import json
import math
import time

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from shapely.geometry import box

from . import samlet as S
from .kilder import oyeblikksbilde
from .kilder.gml import objekter
from .kilder.oyeblikksbilde import HELE
from .kilder.protokoller.geonorge import finn_gml
from .konfigurasjon import Konfigurasjonsfeil, Oppsett
from .liv import modeller
from .liv.definisjon import Innhold
from .liv.seilas import seilas, skrog
from .motor.rutenett import dist_to, til_lokal
from .valg import legg_til, oppsett_fra


def les(n50, kommuner, G):
    """Høydepunkter (x, z, moh.) og kystpunkter (x, z) fra N50, i blokker."""
    from pyproj import Transformer

    T = Transformer.from_crs(n50.kilde.projeksjon, G.proj, always_xy=True).transform
    hp, ky = [], []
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
            for q in g:
                if q[0] == "linje":
                    x, y = T(q[1][:, 0], q[1][:, 1])
                    ky.append(np.column_stack(G.cell(x, y)))
    return np.array(hp), np.concatenate(ky)


def _seilas(p, modell: str, sjo, g, w, til_land, s: float) -> tuple[str, str, bool]:
    """Omfang og resultat for hele seilasen til en båt, og om skroget er over land. p er (x, z, retning) for hvert steg."""
    lengde, bredde = modeller.storrelse(modell)
    celle = lambda v: tuple((v[..., k] // 2).astype(int) for k in (1, 0))
    paa_land = (~sjo[celle(skrog(p, lengde, bredde))]).any(axis=1)
    midt = celle(p)
    meter = np.hypot(*np.diff(p[:, :2], axis=0).T).sum() * s
    omfang = f"{len(p)} steg, {meter / 1000:.0f} km fram og tilbake"
    if paa_land.any():
        k = np.flatnonzero(paa_land)
        x, z = p[k[0], :2]
        borte = np.hypot(*np.diff(p[:, :2], axis=0).T)[k[:-1]].sum() * s
        return omfang, f"over land i {len(k)} steg, {borte:.0f} m til sammen, først ved x={x:.0f} z={z:.0f}", True
    dyp = (w[midt].astype(int) - g[midt]).min()
    return omfang, f"hele skroget over sjø, minst {dyp} blokker vann og {til_land[midt].min():.0f} m til land", False


def _oppdrett(anlegg, kilder, G, sjo) -> tuple[str, str, list[str]]:
    """Måler anleggene mot midtpunktene i Akvakulturregisteret. De er ført for seg, og er ikke brukt til å plassere noe."""
    T = til_lokal(G.proj)
    steder = S.lokaliteter(kilder)
    midt = {p["loknr"]: G.cell(*T.transform(*g["coordinates"][:2])) for p, g in steder}
    avstand = [math.dist(np.mean(a["merder"], axis=0), midt[a["nr"]]) * G.s for a in anlegg if a["nr"] in midt]
    i_land = [a["navn"] for a in anlegg if not all(sjo[int(z) // 2, int(x) // 2] for x, z in a["merder"])]
    n, ventet = sum(len(a["merder"]) for a in anlegg), sum(a["ventet"] for a in anlegg)
    svar = f"median {np.median(avstand):.0f} m fra midtpunktet i registeret, 90 % innenfor {np.percentile(avstand, 90):.0f} m"
    if ventet > n:
        svar += f". {ventet - n} merder er utelatt, for de ligger ved land, på grunt vann eller i kanten av kartet"
    if i_land:
        svar += f". På land: {', '.join(i_land)}"
    return f"{len(anlegg)} anlegg, {n} merder", svar, i_land


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="minecraft-worlds kontroller", description="Måler en ferdig verden mot N50.")
    ap.add_argument("verden", help="navnet på en mappe i verdener")
    legg_til(ap, "ut", "cache")
    a = ap.parse_args(argv)
    return kontroller(oppsett_fra(a, a.verden))


def kontroller(o: Oppsett) -> int:
    """Måler verdenen og skriver rapporten. Gir 1 når noe er feil."""
    if o["utsnitt.type"] != "ramme":
        raise Konfigurasjonsfeil(f"{o['navn']} bygges i ett stykke. Kontrollen virker bare for verdener i ruter ennå.")
    ut, rot = o.mappe("ut"), oyeblikksbilde.apne(o, HELE, siste=None)
    R = S.Ramme.fra(o)
    G, hav = R.rutenett(), R.omr.hav
    kilder, finn = S.kildene(o, R, rot)
    W, H = G.W, G.H
    tmp = ut / S.arbeidsmappe(o)
    g, w = (np.load(tmp / f"o_{k}.npy", mmap_mode="r") for k in ("ground", "water"))
    d = json.loads((tmp / "kart.json").read_text(encoding="utf8"))
    n50 = kilder.objekter.get("n50")
    if n50 is None:
        raise Konfigurasjonsfeil(f"{o['navn']}: kontrollen måler mot n50, som ikke er med i lag.")
    boks = kilder.sted
    assert boks
    kommuner = o.data.get("kommuner") or kilder.krev("grenser", lambda k: k.kommuner_i(box(*boks)))
    hp, ky = les(n50, kommuner, G)
    r = []
    feil = []
    P = S.plan(o, R, kilder, finn)
    cg, taper, fin = P[0], P[4], P[6]
    inn = lambda a, m=8: a[(a[:, 0] > m) & (a[:, 1] > m) & (a[:, 0] < W - m) & (a[:, 1] < H - m)]
    c = lambda lag, a: lag[
        np.clip(((cg.n - (G.n - a[:, 1] * G.s)) / cg.s).astype(int), 0, cg.H - 1),
        np.clip(((G.w + a[:, 0] * G.s - cg.w) / cg.s).astype(int), 0, cg.W - 1),
    ]
    hp = inn(hp)
    hp = hp[(c(taper, hp) > 0.99) & (hp[:, 2] < 1000)]
    i, j = (hp[:, 1] // 2).astype(int), (hp[:, 0] // 2).astype(int)
    hoy = np.max([g[i + a, j + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], axis=0)
    av = (hoy - hav) * G.s - hp[:, 2]
    paa = c(fin, hp) > 0
    for navn, m in (("Øyene, 1 m laserdata", paa), ("Fastlandet, grovere data", ~paa)):
        a = np.abs(av[m])
        r.append(
            (
                f"Høyde. {navn}",
                f"{m.sum()} høydepunkter",
                f"median {np.median(a):.1f} m, 95 % innenfor {np.percentile(a, 95):.1f} m",
            )
        )
    ky = inn(ky)
    ky = ky[(c(taper, ky) > 0.99)][::3]
    sjo = np.asarray(w) == hav
    kant = sjo ^ ndi.binary_erosion(sjo)
    til_land = dist_to(kant) * 2 * G.s
    a = til_land[(ky[:, 1] // 2).astype(int), (ky[:, 0] // 2).astype(int)]
    r.append(
        ("Kystlinje", f"{len(ky)} punkter", f"median {np.median(a):.0f} m, 95 % innenfor {np.percentile(a, 95):.0f} m")
    )
    del kant
    b = [n for n, x, y, z in d["steder"] if y <= max(g[z // 2, x // 2], w[z // 2, x // 2]) + 1]
    feil += b
    r.append(
        (
            "Reisemål i reiseboka",
            f"{len(d['steder'])} steder",
            "alle har fri plass over bakken" if not b else "står i bakken: " + ", ".join(b),
        )
    )
    b = [q[0] for q in d["liv"] if q[4] <= max(g[q[5] // 2, q[3] // 2], w[q[5] // 2, q[3] // 2]) + 1]
    feil += b
    r.append(
        (
            "Dyr og båter i kartet",
            f"{len(d['liv'])} merker",
            "alle har et fritt utsiktspunkt" if not b else "feil: " + ", ".join(b),
        )
    )
    if d.get("oppdrett"):
        omfang, svar, i_land = _oppdrett(d["oppdrett"], kilder, G, sjo)
        feil += i_land
        r.append(("Oppdrettsanlegg", omfang, svar))
    slag = {q.navn: q.modell for q in Innhold.fra(o).ruter}
    merder = [m for a in d.get("oppdrett", []) for m in a["merder"]]
    for nr, q in enumerate(d["ruter"]):
        p = seilas(ut / o.verdensmappe, f"{o.verden}_liv", nr)
        omfang, svar, over_land = _seilas(p, slag[q["navn"]], sjo, g, w, til_land, G.s)
        if merder:
            lengde, bredde = modeller.storrelse(slag[q["navn"]])
            fra = (cKDTree(merder).query(skrog(p, lengde, bredde).reshape(-1, 2))[0]).min() * G.s
            svar += f", {fra:.0f} m til nærmeste merd"
            over_land |= bool(fra < 25)  # en merd er rundt 50 meter bred
        feil += [q["navn"]] * over_land
        r.append((f"Rute: {q['navn']}", omfang, svar))
    del til_land
    D = np.abs(np.diff(g[::4].astype(np.int32), axis=1))
    land = ~sjo[::4]
    land = land[:, 1:] & land[:, :-1]
    s = np.arange(R.rute * 256, W // 2, R.rute * 256) - 1
    ved = np.r_[s - 9, s + 9]
    for navn, m in (("på land", land), ("i sjøbunnen", ~land)):
        r.append(
            (
                f"Skjøter mellom byggeruter, {navn}",
                f"{len(s)} skjøter",
                f"høydesprang {D[:, s][m[:, s]].mean():.2f} blokker, mot {D[:, ved][m[:, ved]].mean():.2f} like ved",
            )
        )
    v = json.loads((ut / o.verdensmappe / "verden.json").read_text(encoding="utf8"))
    an = v["antall"]
    t = (
        f"# Kvalitetsrapport for {o['navn']}\n\nMålt {time.strftime('%d.%m.%Y')} på byggeversjon `{v['generator']}`. Lages av `kvalitet.py`.\n\n{W} × {H} blokker, {an['trær']} trær, {an['hus']} hus og {an['skilt']} skilt. Én blokk er {G.s:g} meter.\n\n| Kontroll | Omfang | Resultat |\n|---|---|---|\n"
        + "".join(f"| {' | '.join(q)} |\n" for q in r)
    )
    t += "\nHøydene og kystlinja er sammenlignet med N50, som ikke er brukt til å bygge terrenget. N50 er selv tegnet for målestokk 1:50 000, så noe av avviket i kystlinja ligger der. Høydepunkter over 1000 meter er utelatt, fordi fastlandstoppene er dempet for å få plass.\n\nBåtene i rute er fulgt gjennom hele runden, ett steg for hvert halve sekund, slik kommandoene i datapakken flytter dem. Avstanden til land er målt fra midten av båten.\n"
    if mangler := o.innhold("tekster").get("kjente_mangler"):
        t += "\n## Kjente mangler\n\n" + "".join(f"- {m}\n" for m in mangler)
    (o.mappe("dokumentasjon") / "kvalitet.md").write_text(t, encoding="utf8")
    print(t)
    return int(bool(feil))


if __name__ == "__main__":
    main()
