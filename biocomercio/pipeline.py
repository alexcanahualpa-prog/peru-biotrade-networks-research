"""Cálculo y exportación de las tablas y figuras."""

import json
from pathlib import Path

import pandas as pd

from . import analysis, evidence, evidence_outputs
from .config import ROOT, THRESHOLDS
from .ingest import normalize
from .model import all_examples, json_ready
from .sunat import extract_sunat, monetary_controls


def run(root=ROOT, figures=True, *, save=True):
    """Ejecuta el análisis completo; con save=False no escribe archivos."""
    root = Path(root).resolve()
    raw, flows, coverage = normalize(root, save=save)
    controls = monetary_controls(coverage, extract_sunat(root))
    growth, growth_pairs = analysis.growth_decomposition(flows)
    shapley_scenarios, shapley_components, china_contributions = analysis.shapley_composition(flows)
    quantities = analysis.quantities(flows)
    cohort, cohort_destinations = analysis.cohort_decomposition(flows)
    sign_cases, sign_summary = analysis.sign_contrasts(flows)
    product_metrics = analysis.product_metrics(flows)

    results = {
        "raw_rows": raw,
        "flows": flows,
        "coverage": coverage,
        "controls": controls,
        "core_metrics": analysis.network_metrics(flows),
        "product_metrics": product_metrics,
        "growth": growth,
        "growth_pairs": growth_pairs,
        "threshold_sensitivity": analysis.threshold_sensitivity(flows),
        "exclusions": analysis.exclusions(flows),
        "shapley_scenarios": shapley_scenarios,
        "shapley_components": shapley_components,
        "china_contributions": china_contributions,
        "quantities": quantities,
        "quantity_growth": analysis.quantity_growth(quantities),
        "cohort": cohort,
        "cohort_destinations": cohort_destinations,
        "sign_cases": sign_cases,
        "sign_summary": sign_summary,
        "cohort_sensitivity": pd.DataFrame([
            cohort if delta == 0 else analysis.cohort_decomposition(flows, delta=delta)[0]
            for delta in THRESHOLDS
        ]),
        "theoretical_examples": all_examples(),
        "evidence": evidence.analyze(flows, quantities, product_metrics, root),
    }
    if save:
        _export(results, root, figures)
    return results


def _export(results, root, figures):
    tables = root / "outputs/tables"
    tables.mkdir(parents=True, exist_ok=True)
    results["controls"].to_csv(root / "data/processed/coverage_controls.csv", index=False)
    for name, value in results.items():
        if name in {"raw_rows", "flows", "coverage", "evidence"}:
            continue
        if isinstance(value, pd.DataFrame):
            value.to_csv(tables / f"{name}.csv", index=False)
        else:
            content = json.dumps(json_ready(value), ensure_ascii=False, indent=2, allow_nan=False)
            (tables / f"{name}.json").write_text(content, encoding="utf-8")

    if figures:
        from .figures import generate

        generate(results, root)
    evidence_outputs.write(results["evidence"], root, figures)
