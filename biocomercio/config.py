from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
YEARS = tuple(range(2020, 2025))
CHINA = "156"
CARMIN = "3203002100"
TARA = "1404902000"
UVA = "0806100000"

PRODUCTS = {
    TARA: "Tara en polvo",
    "1302391000": "Mucílagos de tara",
    "0511991000": "Cochinilla",
    CARMIN: "Colorantes de cochinilla",
    "1106201000": "Maca (harina/polvo)",
    UVA: "Uvas (comparador)",
}
CORE = tuple(code for code in PRODUCTS if code != UVA)
UNIDENTIFIED = {838, 899}
THRESHOLDS = (0, 100, 1000)
ERROR_SCENARIOS = (0, 0.01, 0.025, 0.05)
