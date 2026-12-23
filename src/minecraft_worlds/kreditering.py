# SPDX-License-Identifier: Apache-2.0
"""KILDER.txt og kildelisten i verden.json, laget av kildene som faktisk ble brukt."""

from .kilder.valg import EGEN, Kildevalg
from .motor.kontrakt import LAG

PROSJEKT = "Minecraft-worlds, https://github.com/egkristi/Minecraft-worlds"
FRITT_VIDERE = ("CC-BY-4.0", "NLOD-1.0", "NLOD-2.0", EGEN)  # verdener av bare disse deles med CC BY 4.0


def lisensnavn(spdx: str) -> str:
    """CC-BY-NC-SA-4.0 blir CC BY-NC-SA 4.0."""
    if "-" not in spdx:
        return spdx
    navn, versjon = spdx.rsplit("-", 1)
    return f"{navn.replace('CC-', 'CC ', 1)} {versjon}"


def brukte(valg: Kildevalg) -> dict:
    """Kildene som ga data, i samme rekkefølge som i registeret: lagene de ga, lisensen og adressen."""
    ut = {}
    for navn, k in valg.register.items():
        if navn in valg.brukt:
            lag = [n for n in LAG if n in valg.brukt[navn]]
            ut[navn] = {"lag": lag, "lisens": k.lisens, "tjener": k.tjener or ", ".join(k.tjenere)}
    return ut


def linjer(valg: Kildevalg) -> list[str]:
    """Én linje for hver kreditering, med det den gjelder."""
    grupper: dict[tuple[str, str, str], list[str]] = {}
    for navn, q in brukte(valg).items():
        k = valg.register[navn]
        hva = grupper.setdefault((k.kreditering, k.lisens, k.merknad), [])
        hva += [LAG[n].kreditert for n in q["lag"] if n != "grenser" and LAG[n].kreditert not in hva]
    ut = []
    for (tekst, lisens, merknad), lag in grupper.items():
        if lag:
            tittel = ", ".join(lag)
            vilkaar = "" if lisens == EGEN else f", {lisensnavn(lisens)}"
            ut.append(f"{tittel[0].upper()}{tittel[1:]}: {tekst}{vilkaar}{'. ' + merknad if merknad else ''}")
    return ut


def kilder_txt(ingress: str, valg: Kildevalg, oppdiktet: str = "") -> str:
    """Innholdet i KILDER.txt. ingress er hva verdenen viser."""
    ut = [ingress, "", *linjer(valg)]
    if oppdiktet:
        ut.append(oppdiktet)
    andre = sorted({q["lisens"] for q in brukte(valg).values()} - set(FRITT_VIDERE))
    if andre:
        ut.append(
            f"Verdenen bruker data med lisensen {' og '.join(map(lisensnavn, andre))}. "
            f"Vilkårene der gjelder også når du deler den. Laget med {PROSJEKT}"
        )
    else:
        ut.append(f"Verdener publisert av Minecraft-worlds har lisensen CC BY 4.0. Krediter kildene over og {PROSJEKT}")
    return "\n".join(ut) + "\n"
