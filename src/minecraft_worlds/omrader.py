# SPDX-License-Identifier: Apache-2.0
"""Stedene som kan bygges. Flyttes til verdener/ i AP-39.

Bergartssonene er beskrevet i motor/geologi.py. Funn er mineralfunn ved nærmeste strand.
"""

from .motor.omrade import Omrade

STJERNOYA = Omrade(
    navn="Stjernøya",
    mappe="Stjernoya",
    kommuner=("5601",),
    boks=(21.9, 70.08, 23.35, 70.52),
    punkt=(22.66, 70.3),
    areal=(190, 280),
    hav=62,
    spawn=("Pollen", 70.3414893, 22.8356359),
    berg="gabbro",
    soner=(
        (70.268, 22.612, 2050, "pyroksenitt"),
        (70.2700, 22.6000, 1000, "nefelinsyenitt"),
        (70.2790, 22.6300, 600, "karbonatitt"),
    ),
)

SEILAND = Omrade(
    navn="Seiland",
    mappe="Seiland",
    kommuner=("5601", "5603"),
    boks=(22.5, 70.15, 24.0, 70.72),
    punkt=(23.15, 70.4),
    areal=(500, 640),
    hav=44,
    spawn=("Hakkstabben", 70.27852, 23.1225),
    berg="gabbro",
    soner=((70.474, 22.985, 1900, "peridotitt"),),
)

SOROYA = Omrade(
    navn="Sørøya",
    mappe="Soroya",
    kommuner=("5616", "5603"),
    boks=(21.5, 70.3, 24.0, 70.98),
    punkt=(22.75, 70.6),
    areal=(740, 880),
    hav=62,
    spawn=("Hasvik", 70.4864, 22.1611),
    berg="kvartsitt",
    soner=(
        ([(70.4830, 22.1700), (70.5120, 22.1750)], 1500, "gabbro"),  # Hasvikgabbroen
        ([(70.5300, 22.2950), (70.5888, 22.2950), (70.6357, 22.5500)], 1300, "gabbro"),  # Breivikbotngabbroen
        ([(70.5760, 22.9000), (70.5812, 22.9612)], 2300, "gabbro"),  # Husfjordgabbroen
        (
            [(70.5421, 22.2150), (70.5687, 22.2396), (70.6000, 22.2500)],
            125,
            "haraldseng",
        ),  # Haraldsengkarbonatitten
        (70.6352, 22.5065, 450, "nefelinsyenitt"),  # Brennhaugen
        ([(70.6050, 22.1300), (70.6200, 22.1500), (70.6359, 22.1655)], 350, "marmor"),
    ),
    funn=(("Ametysthula", 70.5128, 22.125, "amethyst_block"),),
)

KODE = "omrader.py"  # det som vises som opphav til definisjonene her
OYER = {"stjernoya": STJERNOYA, "seiland": SEILAND, "soroya": SOROYA}

ROGNSUND = Omrade(
    navn="Rognsund",
    mappe="Rognsund",
    kommuner=("5601", "5603", "5614", "5616"),  # Alta, Hammerfest, Loppa, Hasvik
    boks=(20.6, 69.70, 25.2, 71.05),
    punkt=(22.95, 70.36),
    areal=(0, 1e9),
    hav=44,
    spawn=("Hakkstabben", 70.27852, 23.1225),
    berg="kvartsitt",
    soner=(
        ([(70.17, 22.20), (70.25, 22.20)], 12000, "gabbro"),  # Seiland-provinsen
        ([(70.30, 22.50), (70.30, 22.80)], 9500, "gabbro"),
        ([(70.32, 23.10), (70.45, 23.20)], 11500, "gabbro"),
        *(z for o in OYER.values() for z in o.soner),
    ),
    funn=tuple(f for o in OYER.values() for f in o.funn),
)


# Rognsund: utstrekningen i meter fra sentrum. Fra vest for Brynnilen til øst for Seiland, og sør til forbi Kåfjord
RAMME = {"vest": -72220, "ost": 38372, "sor": -52844, "nord": 55700}
FASTLAND = {"belte_m": 4500, "avrunding_m": 1000, "utelat_fylker": ["55"]}  # Troms er utenfor
HELE = ["5614"]  # Loppa er med i sin helhet
DETALJ = [{"lat": 70.3338, "lon": 21.4507}, {"lat": 70.3216, "lon": 21.7398}]  # Loppa og Silda får også 1 m data
RUTER = {"regioner": 10, "overlapp_blokker": 256}


def innebygd() -> dict[str, tuple[dict, str]]:
    """Definisjonene over på samme form som verden.yaml. Soner og funn blir med når de er filer."""

    def felles(o: Omrade) -> dict:
        navn, lat, lon = o.spawn
        return {
            "skjema": 1,
            "navn": o.navn,
            "mappe": o.mappe,
            "kommuner": list(o.kommuner),
            "start": {"navn": navn, "lat": lat, "lon": lon},
            "minecraft": {"havniva_y": o.hav},
            "geologi": {"standard": o.berg},
        }

    def oy(o: Omrade) -> dict:
        vest, sor, ost, nord = o.boks
        return felles(o) | {
            "utsnitt": {
                "type": "oy",
                "punkt": {"lat": o.punkt[1], "lon": o.punkt[0]},
                "sokeboks": {"vest": vest, "sor": sor, "ost": ost, "nord": nord},
                "margin_m": 1200,
            },
            "kontroll": {"areal_km2": {"min": o.areal[0], "maks": o.areal[1]}},
        }

    rognsund = felles(ROGNSUND) | {
        "arver": list(OYER),
        "utsnitt": {
            "type": "ramme",
            "senter": {"lat": ROGNSUND.punkt[1], "lon": ROGNSUND.punkt[0]},
            "ramme_m": RAMME,
            "full_detalj": {"oyer": list(OYER), "kommuner": HELE, "punkter": DETALJ},
            "fastland": FASTLAND,
        },
        "bygging": {"meter_per_blokk": 4, "ruter": RUTER},
    }
    return {k: (v, KODE) for k, v in {**{k: oy(o) for k, o in OYER.items()}, "rognsund": rognsund}.items()}
