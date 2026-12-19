"""Cotejo independiente de la instantánea y escenarios de sensibilidad.

No corrige observaciones ni pretende resolver brechas de cobertura. Reconstruye
medidas usando Decimal y estructuras básicas, al margen de los groupby de pandas.
"""
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import json

from .config import CORE, ROOT, YEARS

ZERO = Decimal(0)


def ledger(root=ROOT, *, exclude=(838, 899), drop_identical=False):
    root = Path(root)
    selections = json.loads((root / "data/raw/selections.json").read_text())
    flows = defaultdict(lambda: [ZERO, ZERO])
    counts = defaultdict(int)
    totals = defaultdict(lambda: ZERO)
    row_count = 0
    repeated = 0
    for selection in selections:
        code, year = selection["hs10"], selection["year"]
        signatures = set()
        for name in selection["selected_files"]:
            records = json.loads((root / name).read_text(), parse_float=Decimal)["data"]
            for record in records:
                row_count += 1
                signature = json.dumps(record, default=str, sort_keys=True)
                was_seen = signature in signatures
                signatures.add(signature)
                repeated += int(was_seen)
                if drop_identical and was_seen:
                    continue
                partner = int(record["partnerCode"])
                amount = Decimal(str(record["fobvalue"]))
                totals[(code, year)] += amount
                counts[(code, year)] += 1
                if partner in exclude:
                    continue
                partner = "NOR_SJM" if partner in (578, 579, 744) else str(partner)
                bucket = flows[(code, year, partner)]
                bucket[0] += amount
                if amount > 0:
                    weight = record.get("netWgt")
                    if weight is None or weight <= 0:
                        raise ValueError("Peso no válido en el cotejo independiente.")
                    bucket[1] += Decimal(str(weight))
    return flows, dict(totals), dict(counts), row_count, repeated


def basket_year(flows, year, delta=0):
    active = {key: amount for key, (amount, _) in flows.items()
              if key[0] in CORE and key[1] == year and amount > delta}
    destinations = defaultdict(lambda: ZERO)
    for (_, _, partner), fob in active.items():
        destinations[partner] += fob
    total = sum(destinations.values(), ZERO)
    if not total:
        raise ValueError("El cotejo requiere un FOB positivo.")
    hhi = sum((Fraction(value) / Fraction(total)) ** 2 for value in destinations.values())
    return {"year": year, "fob_usd": total, "links": len(active),
            "destinations": len(destinations), "hhi": float(hhi),
            "china_share": float(destinations["156"] / total), "active": active}


def margins(flows, delta=0):
    first, last = [basket_year(flows, year, delta) for year in (2020, 2024)]
    initial = {(code, partner): v for (code, _, partner), v in first["active"].items()}
    final = {(code, partner): v for (code, _, partner), v in last["active"].items()}
    common, new, lost = initial.keys() & final.keys(), final.keys() - initial.keys(), initial.keys() - final.keys()
    intensive = sum((final[key] - initial[key] for key in common), ZERO)
    entries = sum((final[key] for key in new), ZERO)
    exits = sum((initial[key] for key in lost), ZERO)
    change = last["fob_usd"] - first["fob_usd"]
    assert change == intensive + entries - exits
    return {"change_usd": change, "intensive_usd": intensive, "entries_usd": entries,
            "exits_usd": exits, "persistent_pairs": len(common), "new_pairs": len(new),
            "lost_pairs": len(lost), "growth_pct": float(100 * change / first["fob_usd"]),
            "d_hhi": last["hhi"] - first["hhi"],
            "d_destinations": last["destinations"] - first["destinations"],
            "d_china_pp": 100 * (last["china_share"] - first["china_share"])}


def sign_counts(flows):
    rows = []
    for first, last in zip(YEARS[:-1], YEARS[1:]):
        a = {partner: (value, kg) for (code, year, partner), (value, kg) in flows.items()
             if code == "3203002100" and year == first and value > 0}
        b = {partner: (value, kg) for (code, year, partner), (value, kg) in flows.items()
             if code == "3203002100" and year == last and value > 0}
        common = a.keys() & b.keys()
        opposites = []
        for partner in common:
            (x0, q0), (x1, q1) = a[partner], b[partner]
            if (x1 - x0) * (q1 - q0) < 0:
                opposites.append(min(abs(x1 - x0) / (x0 + x1), abs(q1 - q0) / (q0 + q1)))
        rows.append({"year0": first, "year1": last, "persistent": len(common),
                     **{f"robust_{e}": sum(value > Decimal(e) for value in opposites)
                        for e in ("0", "0.01", "0.025", "0.05")}})
    return rows


def compare_with_pipeline(results, root=ROOT):
    """Contrasta cada flujo, los totales, métricas de red, márgenes y signos."""
    flows, totals, counts, rows, repeated = ledger(root)
    if rows != len(results["raw_rows"]):
        raise AssertionError("No coincide el número de filas.")
    if repeated != int(results["coverage"].repeated_extra_rows.sum()):
        raise AssertionError("No coincide el número de repeticiones.")
    actual = results["flows"].set_index(["hs10", "year", "partner"])
    if set(actual.index) != set(flows):
        raise AssertionError("No coinciden las claves de flujos.")
    from math import isclose

    def check(x, y):
        if not isclose(float(x), float(y), rel_tol=1e-12, abs_tol=1e-7):
            raise AssertionError(f"Discrepancia independiente: {x}, {y}")

    for key, (fob, kg) in flows.items():
        check(fob, actual.at[key, "fob_usd"])
        check(kg, actual.at[key, "net_kg"])
    for row in results["coverage"].itertuples():
        key = (row.hs10, row.year)
        check(totals[key], row.total_reported_usd)
        check(counts[key], row.selected_rows)
    for row in results["core_metrics"].itertuples():
        expected = basket_year(flows, row.year)
        for metric in ("fob_usd", "links", "destinations", "hhi", "china_share"):
            check(expected[metric], getattr(row, metric))
    expected = margins(flows)
    for key in ("change_usd", "intensive_usd", "entries_usd", "exits_usd",
                "persistent_pairs", "new_pairs", "lost_pairs"):
        check(expected[key], results["growth"][key])
    table = results["sign_summary"].query("delta == 0").set_index(["year0", "year1", "error"])
    for entry in sign_counts(flows):
        for error in ("0", "0.01", "0.025", "0.05"):
            line = table.loc[(entry["year0"], entry["year1"], float(error))]
            check(entry["persistent"], line.persistent_pairs)
            check(entry[f"robust_{error}"], line.robust_opposite_count)
    return {"raw_rows": rows, "flows_compared": len(flows), "repeat_extra_rows": repeated,
            "annual_core_rows": len(YEARS), "annual_sign_transitions": len(YEARS) - 1}


def sensitivity(root=ROOT):
    """Cambios hipotéticos separados de los resultados principales."""
    rows = []
    for name, exclusions, drop in (
        ("base", (838, 899), False),
        ("incluir_zonas_francas_como_entidad", (899,), False),
        ("eliminar_filas_identicas_hipoteticamente", (838, 899), True),
    ):
        flows, *_ = ledger(root, exclude=exclusions, drop_identical=drop)
        start, end = [basket_year(flows, year) for year in (2020, 2024)]
        rows.append({"scenario": name, "fob_2020": float(start["fob_usd"]),
                     "fob_2024": float(end["fob_usd"]), "destinations_2020": start["destinations"],
                     "destinations_2024": end["destinations"], "hhi_2020": start["hhi"],
                     "hhi_2024": end["hhi"], "china_share_2020": start["china_share"],
                     "china_share_2024": end["china_share"],
                     **{key: float(value) if isinstance(value, Decimal) else value
                        for key, value in margins(flows).items()}})
    return rows
