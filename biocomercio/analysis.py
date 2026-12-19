"""Red de destinos, márgenes y descomposiciones del comercio observado."""

import numpy as np
import pandas as pd

from .config import CARMIN, CHINA, CORE, ERROR_SCENARIOS, PRODUCTS, THRESHOLDS, YEARS


def retained(flows, codes=CORE, delta=0):
    if not np.isfinite(delta) or delta < 0:
        raise ValueError("El umbral debe ser finito y no negativo.")
    return flows.loc[flows.hs10.isin(codes) & flows.fob_usd.gt(delta)].copy()


def network_metrics(flows, codes=CORE, delta=0):
    basket = flows.loc[flows.hs10.isin(codes)]
    potential = basket.loc[basket.year.isin(YEARS), "partner"].nunique()
    universe = len(codes) * potential
    positive = basket.loc[basket.fob_usd.gt(0)]
    active = retained(flows, codes, delta)
    rows = []
    for year in YEARS:
        full_value = positive.loc[positive.year.eq(year), "fob_usd"].sum()
        links = active.loc[active.year.eq(year)]
        by_destination = links.groupby("partner").fob_usd.sum()
        total = float(by_destination.sum())
        shares = by_destination / total if total else by_destination * np.nan
        discarded = float(positive.loc[positive.year.eq(year) & positive.fob_usd.le(delta), "fob_usd"].sum())
        hhi = float((shares**2).sum()) if total else np.nan
        rows.append({
            "year": year,
            "delta": delta,
            "fob_usd": total,
            "links": len(links),
            "destinations": len(by_destination),
            "hhi": hhi,
            "effective_destinations": 1 / hhi if hhi else np.nan,
            "china_usd": float(by_destination.get(CHINA, 0)),
            "china_share": float(shares.get(CHINA, 0)) if total else np.nan,
            "density": len(links) / universe if universe else np.nan,
            "universe_destinations": potential,
            "discarded_usd": discarded,
            "discarded_pct": 100 * discarded / full_value if full_value else np.nan,
        })
    return pd.DataFrame(rows)


def product_metrics(flows, delta=0):
    frames = []
    for code, name in PRODUCTS.items():
        metrics = network_metrics(flows, (code,), delta)
        metrics.insert(0, "hs10", code)
        metrics.insert(1, "product", name)
        frames.append(metrics)
    return pd.concat(frames, ignore_index=True)


def growth_decomposition(flows, codes=CORE, y0=2020, y1=2024, delta=0):
    active = retained(flows, codes, delta)
    before = active.loc[active.year.eq(y0)].set_index(["hs10", "partner"]).fob_usd
    after = active.loc[active.year.eq(y1)].set_index(["hs10", "partner"]).fob_usd
    pairs = pd.concat([before.rename("x0"), after.rename("x1")], axis=1).fillna(0)
    persistent = pairs.x0.gt(0) & pairs.x1.gt(0)
    new = pairs.x0.eq(0)
    lost = ~persistent & ~new
    pairs["status"] = np.select([persistent, new], ["persistent", "new"], default="lost")
    pairs["change_usd"] = pairs.x1 - pairs.x0
    intensive = float(pairs.loc[persistent, "change_usd"].sum())
    entries = float(pairs.loc[new, "x1"].sum())
    exits = float(pairs.loc[lost, "x0"].sum())
    change = float(after.sum() - before.sum())
    initial_count = persistent.sum() + lost.sum()
    result = {
        "y0": y0,
        "y1": y1,
        "delta": delta,
        "change_usd": change,
        "intensive_usd": intensive,
        "entries_usd": entries,
        "exits_usd": exits,
        "extensive_net_usd": entries - exits,
        "persistent_pairs": int(persistent.sum()),
        "new_pairs": int(new.sum()),
        "lost_pairs": int(lost.sum()),
        "declining_pairs": int(pairs.change_usd.lt(0).sum()),
        "retention": float(persistent.sum() / initial_count) if initial_count else np.nan,
        "intensive_pct_of_change": 100 * intensive / change if change else np.nan,
        "identity_residual": change - intensive - entries + exits,
    }
    return result, pairs.reset_index()


def threshold_sensitivity(flows):
    return pd.concat(
        [network_metrics(flows, CORE, delta) for delta in THRESHOLDS],
        ignore_index=True,
    )


def exclusions(flows):
    results = []
    for removed in (None, *CORE):
        basket = tuple(code for code in CORE if code != removed)
        metrics = network_metrics(flows, basket).set_index("year")
        before, after = metrics.loc[2020], metrics.loc[2024]
        results.append({
            "excluded": removed or "none",
            "d_links": after.links - before.links,
            "d_destinations": after.destinations - before.destinations,
            "d_hhi": after.hhi - before.hhi,
            "d_china_pp": 100 * (after.china_share - before.china_share),
        })
    return pd.DataFrame(results)


def shapley_composition(flows, codes=CORE, y0=2020, y1=2024):
    """Promedia los dos órdenes de sustitución de pesos y destinos."""
    active = retained(flows, codes)
    partners = sorted(active.partner.unique())
    weights = {}
    destinations = {}
    for year in (y0, y1):
        matrix = (
            active.loc[active.year.eq(year)]
            .pivot(index="hs10", columns="partner", values="fob_usd")
            .reindex(index=codes, columns=partners)
            .fillna(0)
        )
        totals = matrix.sum(axis=1)
        if totals.le(0).any():
            raise ValueError(f"Algún producto carece de un denominador positivo en {year}.")
        weights[year] = totals / totals.sum()
        destinations[year] = matrix.div(totals, axis=0)

    scenarios = []
    for weight_year, geography_year in ((y0, y0), (y1, y0), (y0, y1), (y1, y1)):
        shares = destinations[geography_year].mul(weights[weight_year], axis=0).sum(axis=0)
        scenarios.append({
            "weight_year": weight_year,
            "geography_year": geography_year,
            "hhi": float((shares**2).sum()),
            "china_share": float(shares.get(CHINA, 0)),
        })
    scenario_table = pd.DataFrame(scenarios)
    values = scenario_table.set_index(["weight_year", "geography_year"])
    parts = []
    for measure in ("hhi", "china_share"):
        h00 = values.at[(y0, y0), measure]
        h10 = values.at[(y1, y0), measure]
        h01 = values.at[(y0, y1), measure]
        h11 = values.at[(y1, y1), measure]
        composition = 0.5 * ((h10 - h00) + (h11 - h01))
        geography = 0.5 * ((h01 - h00) + (h11 - h10))
        parts.append({
            "measure": measure,
            "composition": composition,
            "geography": geography,
            "total": h11 - h00,
            "residual": h11 - h00 - composition - geography,
        })

    china = []
    for code in codes:
        weight0, weight1 = weights[y0][code], weights[y1][code]
        share0 = destinations[y0].loc[code].get(CHINA, 0)
        share1 = destinations[y1].loc[code].get(CHINA, 0)
        composition = 0.5 * (share0 + share1) * (weight1 - weight0)
        geography = 0.5 * (weight0 + weight1) * (share1 - share0)
        china.append({
            "hs10": code,
            "weight0": weight0,
            "weight1": weight1,
            "china_product_share0": share0,
            "china_product_share1": share1,
            "composition_pp": 100 * composition,
            "geography_pp": 100 * geography,
            "total_pp": 100 * (weight1 * share1 - weight0 * share0),
        })
    return scenario_table, pd.DataFrame(parts), pd.DataFrame(china)


def quantity_group(flows):
    active = flows.loc[flows.fob_usd.gt(0)]
    value = float(active.fob_usd.sum())
    complete = bool(
        active.weight_valid.all() and active.net_kg.notna().all() and active.net_kg.gt(0).all()
    )
    weight = float(active.net_kg.sum()) if complete else np.nan
    return {
        "fob_usd": value,
        "net_kg": weight,
        "unit_value": value / weight if weight > 0 else np.nan,
        "weight_complete": complete,
        "destinations": active.partner.nunique(),
        "flows": len(active),
    }


def quantities(flows):
    rows = []
    for code in PRODUCTS:
        for year in YEARS:
            annual = flows.loc[flows.hs10.eq(code) & flows.year.eq(year)]
            is_china = annual.partner.eq(CHINA)
            regions = (
                ("identified", annual),
                ("china", annual.loc[is_china]),
                ("other", annual.loc[~is_china]),
            )
            for scope, subset in regions:
                rows.append({"hs10": code, "year": year, "scope": scope, **quantity_group(subset)})
    return pd.DataFrame(rows)


def quantity_growth(totals, y0=2020, y1=2024):
    rows = []
    for (code, scope), group in totals.groupby(["hs10", "scope"], sort=False):
        annual = group.set_index("year")
        before, after = annual.loc[y0], annual.loc[y1]
        row = {"hs10": code, "scope": scope, "year0": y0, "year1": y1}
        for column in ("fob_usd", "net_kg", "unit_value"):
            row[f"change_{column}_pct"] = (
                100 * (after[column] / before[column] - 1) if before[column] > 0 else np.nan
            )
        residual = np.nan
        if before.fob_usd > 0 and before.net_kg > 0:
            value_ratio = after.fob_usd / before.fob_usd
            weight_ratio = after.net_kg / before.net_kg
            unit_ratio = after.unit_value / before.unit_value
            residual = value_ratio - weight_ratio * unit_ratio
        row["multiplicative_residual"] = residual
        rows.append(row)
    return pd.DataFrame(rows)


def _persistent_destinations(active, y0, y1):
    before = active.loc[active.year.eq(y0)].set_index("partner")
    after = active.loc[active.year.eq(y1)].set_index("partner")
    if not before.index.is_unique or not after.index.is_unique:
        raise ValueError("Cada destino debe aparecer una sola vez por año.")
    partners = sorted(set(before.index) & set(after.index))
    before, after = before.loc[partners], after.loc[partners]
    if not all(
        group.weight_valid.all() and group.net_kg.notna().all() and group.net_kg.gt(0).all()
        for group in (before, after)
    ):
        raise ValueError(f"Peso incompleto en los destinos persistentes de {y0} a {y1}.")
    return before, after


def cohort_decomposition(flows, code=CARMIN, y0=2020, y1=2024, delta=0):
    active = retained(flows, (code,), delta)
    before, after = _persistent_destinations(active, y0, y1)
    if before.empty:
        raise ValueError("La cohorte requiere al menos un destino persistente.")
    cohort = pd.DataFrame({
        "x0": before.fob_usd,
        "x1": after.fob_usd,
        "q0": before.net_kg,
        "q1": after.net_kg,
    })
    cohort["v0"] = cohort.x0 / cohort.q0
    cohort["v1"] = cohort.x1 / cohort.q1
    cohort["alpha0"] = cohort.q0 / cohort.q0.sum()
    cohort["alpha1"] = cohort.q1 / cohort.q1.sum()
    cohort["within"] = (cohort.alpha0 + cohort.alpha1) / 2 * (cohort.v1 - cohort.v0)
    cohort["reweight"] = (cohort.v0 + cohort.v1) / 2 * (cohort.alpha1 - cohort.alpha0)
    v0 = cohort.x0.sum() / cohort.q0.sum()
    v1 = cohort.x1.sum() / cohort.q1.sum()
    increasing = cohort.v1.gt(cohort.v0)
    result = {
        "hs10": code,
        "delta": delta,
        "cohort_destinations": len(cohort),
        "increasing_uv": int(increasing.sum()),
        "coverage0": float(cohort.x0.sum() / active.loc[active.year.eq(y0), "fob_usd"].sum()),
        "coverage1": float(cohort.x1.sum() / active.loc[active.year.eq(y1), "fob_usd"].sum()),
        "increasing_initial_fob_share": float(cohort.loc[increasing, "x0"].sum() / cohort.x0.sum()),
        "unit_value0": v0,
        "unit_value1": v1,
        "growth_pct": 100 * (v1 / v0 - 1),
        "within_pp": 100 * cohort.within.sum() / v0,
        "geography_pp": 100 * cohort.reweight.sum() / v0,
        "identity_residual": (v1 - v0) - cohort.within.sum() - cohort.reweight.sum(),
    }
    return result, cohort.reset_index()


def sign_contrasts(flows, code=CARMIN, thresholds=THRESHOLDS, errors=ERROR_SCENARIOS):
    cases = []
    summary = []
    for delta in thresholds:
        active = retained(flows, (code,), delta)
        for y0, y1 in zip(YEARS[:-1], YEARS[1:], strict=True):
            before, after = _persistent_destinations(active, y0, y1)
            transition = []
            for partner in before.index:
                x0, x1 = before.at[partner, "fob_usd"], after.at[partner, "fob_usd"]
                q0, q1 = before.at[partner, "net_kg"], after.at[partner, "net_kg"]
                dx, dq = x1 - x0, q1 - q0
                opposite = bool(dx * dq < 0)
                critical = min(abs(dx) / (x1 + x0), abs(dq) / (q1 + q0))
                transition.append({
                    "hs10": code,
                    "delta": delta,
                    "year0": y0,
                    "year1": y1,
                    "partner": partner,
                    "x0": x0,
                    "x1": x1,
                    "q0": q0,
                    "q1": q1,
                    "dx": dx,
                    "dq": dq,
                    "value_growth_pct": 100 * (x1 / x0 - 1),
                    "kg_growth_pct": 100 * (q1 / q0 - 1),
                    "opposite": opposite,
                    "critical_error": critical,
                    **{f"robust_{error:g}": opposite and error < critical for error in errors},
                })
            cases.extend(transition)
            opposite_count = sum(row["opposite"] for row in transition)
            for error in errors:
                summary.append({
                    "delta": delta,
                    "year0": y0,
                    "year1": y1,
                    "error": error,
                    "persistent_pairs": len(transition),
                    "opposite_count": opposite_count,
                    "robust_opposite_count": sum(row[f"robust_{error:g}"] for row in transition),
                })
    return pd.DataFrame(cases), pd.DataFrame(summary)
