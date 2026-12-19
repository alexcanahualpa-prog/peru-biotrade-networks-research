"""Contrastes aduaneros y evidencia documental de las cadenas peruanas."""

import numpy as np
import pandas as pd

from .config import CARMIN, CHINA, CORE, PRODUCTS, ROOT, TARA
from .ingest import verified_input
from io import BytesIO

MIRROR_CODE = "320300"
YEARS_COMPARED = (2023, 2024)
FIRM_SERIES = {
    "sse_cochinilla": "Carmín (HS10 3203002100)",
    "agromercado_carmin": "Cochinilla y derivados",
}

TRADE_LABELS = {
    "carmin_china": "Carmín a China",
    "carmin_otros": "Carmín a otros destinos",
    "tara_china": "Tara en polvo a China",
    "espejo_peru": "China importa desde Perú",
    "espejo_mundo": "China importa desde el mundo",
}
SPANISH_DESTINATIONS = {
    "156": "China", "380": "Italia", "76": "Brasil", "56": "Bélgica",
    "276": "Alemania", "392": "Japón", "484": "México", "364": "Irán",
    "643": "Rusia", "724": "España", "218": "Ecuador", "842": "EE. UU.",
    "840": "EE. UU.", "528": "Países Bajos", "NOR_SJM": "Noruega, Svalbard y Jan Mayen",
}


def load_documentary_inputs(root=ROOT):
    """Lee las filas citadas y verifica unicidad, alcance y referencias."""
    data_dir = root / "data/raw/evidencia_empirica"
    mirror = pd.read_csv(data_dir / "wits_china_hs320300.csv", dtype={"hs6": str})
    facts = pd.read_csv(data_dir / "indicadores_documentales.csv")
    sources = pd.read_csv(data_dir / "fuentes.csv")
    if not sources.source_id.is_unique or not facts.fact_id.is_unique:
        raise ValueError("Los identificadores de fuentes y observaciones deben ser únicos.")
    missing = (set(facts.source_id) | set(mirror.source_id)) - set(sources.source_id)
    if missing:
        raise ValueError(f"Referencias documentales faltantes: {sorted(missing)}")
    expected_keys = {(year, partner) for year in YEARS_COMPARED for partner in ("PER", "WLD")}
    keys = list(zip(mirror.year, mirror.partner))
    if len(keys) != len(expected_keys) or set(keys) != expected_keys:
        raise ValueError("WITS debe tener una fila por año y origen para PER y WLD.")
    if not mirror.reporter.eq("CHN").all() or not mirror.hs6.eq(MIRROR_CODE).all():
        raise ValueError("Los datos espejo deben corresponder a China y al HS6 320300.")
    if not (mirror[["value_thousand_usd", "quantity_kg"]] > 0).all().all():
        raise ValueError("Se necesitan valores y pesos positivos para el contraste.")
    if facts.valor.isna().any():
        raise ValueError("Hay cifras documentales faltantes.")
    return mirror, facts, sources


def compare_trade(quantity_table, mirror):
    """Mantiene la valoración FOB y la de importación en series distintas."""
    series = []
    for key, hs, scope in (
        ("carmin_china", CARMIN, "china"),
        ("carmin_otros", CARMIN, "other"),
        ("tara_china", TARA, "china"),
    ):
        annual = quantity_table[
            quantity_table.hs10.eq(hs) & quantity_table.scope.eq(scope)
            & quantity_table.year.isin(YEARS_COMPARED)
        ].sort_values("year")
        if tuple(annual.year) != YEARS_COMPARED or not annual.weight_complete.all():
            raise ValueError(f"Falta un año con peso completo en {key}.")
        if not np.isfinite(annual[["fob_usd", "net_kg"]]).all().all() or not (annual[["fob_usd", "net_kg"]] > 0).all().all():
            raise ValueError(f"Se requieren FOB y peso finitos y positivos en {key}.")
        df = annual[["year", "fob_usd", "net_kg"]].rename(columns={"fob_usd": "value_usd"})
        series.append(df.assign(series=key, reporter="PER", tariff_code=hs,
                                valuation="FOB de exportación", source_id="comtrade_tariffline"))
    for key, partner in (("espejo_peru", "PER"), ("espejo_mundo", "WLD")):
        annual = mirror[mirror.partner.eq(partner)].sort_values("year")
        df = annual[["year", "quantity_kg", "source_id"]].rename(columns={"quantity_kg": "net_kg"})
        series.append(df.assign(series=key, reporter="CHN", tariff_code=MIRROR_CODE,
                                valuation="Valor de importación",
                                value_usd=annual.value_thousand_usd * 1000))
    levels = pd.concat(series, ignore_index=True)
    levels["usd_per_kg"] = levels.value_usd / levels.net_kg
    levels["series_label"] = levels.series.map(TRADE_LABELS)
    numeric_columns = ["value_usd", "net_kg", "usd_per_kg"]
    changes = []
    for name, annual in levels.groupby("series", sort=False):
        before, after = annual.set_index("year").loc[list(YEARS_COMPARED), numeric_columns].to_numpy()
        delta = (after / before - 1) * 100
        changes.append({
            "series": name, "series_label": TRADE_LABELS[name],
            "value_change_pct": delta[0], "weight_change_pct": delta[1],
            "unit_value_change_pct": delta[2],
        })
    return levels, pd.DataFrame(changes)


def _destination_names(root):
    content, _ = verified_input(root / "data/raw/referencias/partnerAreas.json")
    partners = pd.read_json(BytesIO(content))["results"]
    names = {str(row["id"]): row["text"].strip() for row in partners}
    names.update(SPANISH_DESTINATIONS)
    return names


def market_profiles(flows, product_table, root=ROOT):
    """Principales destinos por valor del mismo panel utilizado por el artículo."""
    names = _destination_names(root)
    profiles = []
    for hs, product in PRODUCTS.items():
        m = product_table[product_table.hs10.eq(hs)].set_index("year")
        annual = flows[flows.hs10.eq(hs) & flows.year.eq(2024) & flows.fob_usd.gt(0)]
        leading = annual.sort_values(["fob_usd", "partner"], ascending=[False, True]).head(3)
        profiles.append({
            "hs10": hs, "product": product, "fob_2024_usd": m.at[2024, "fob_usd"],
            "markets_2020": int(m.at[2020, "destinations"]), "markets_2024": int(m.at[2024, "destinations"]),
            "hhi_2020": m.at[2020, "hhi"], "hhi_2024": m.at[2024, "hhi"],
            "main_markets_2024": ", ".join(names.get(p, p) for p in leading.partner),
        })
    return pd.DataFrame(profiles)


def destination_shares(flows, root=ROOT):
    """Cuotas de los destinos identificados de las cinco subpartidas en 2024."""
    names = _destination_names(root)
    rows = []
    for hs in CORE:
        annual = flows.loc[flows.hs10.eq(hs) & flows.year.eq(2024) & flows.fob_usd.gt(0)]
        shares = annual.set_index("partner").fob_usd / annual.fob_usd.sum()
        for partner, share in shares.items():
            rows.append({
                "hs10": hs,
                "product": PRODUCTS[hs],
                "partner": partner,
                "destination": names.get(partner, partner),
                "share": share,
            })
    return pd.DataFrame(rows)


def firm_entries(root=ROOT):
    """Cuenta primeros registros positivos y reingresos dentro de cada fuente."""
    path = root / "data/raw/evidencia_empirica/actividad_empresarial.csv"
    activity = pd.read_csv(path)
    if set(activity.source_id) != set(FIRM_SERIES) or activity.duplicated(["source_id", "fila"]).any():
        raise ValueError("Las filas empresariales deben ser únicas dentro de las dos fuentes.")

    rows = []
    for source_id, group in activity.groupby("source_id", sort=False):
        annual = group.loc[:, group.columns.str.fullmatch(r"\d{4}")].dropna(axis=1, how="all")
        if not np.isfinite(annual).all().all() or (annual < 0).any().any():
            raise ValueError(f"Hay celdas sin dato dentro de la ventana de {source_id}.")
        observed = pd.Series(False, index=annual.index)
        last_year = observed.copy()
        for index, column in enumerate(sorted(annual.columns)):
            active = annual[column].gt(0)
            rows.append({
                "source_id": source_id,
                "serie": FIRM_SERIES[source_id],
                "year": int(column),
                "active_firms": int(active.sum()),
                "first_observed": int((active & ~observed).sum()) if index else None,
                "observed_returns": int((active & ~last_year & observed).sum()) if index else None,
            })
            observed |= active
            last_year = active
    return pd.DataFrame(rows).astype({"first_observed": "Int64", "observed_returns": "Int64"})


def evidence_summary(flows, facts, changes):
    """Calcula razones y umbrales. Las observaciones originales quedan en facts."""
    val = facts.set_index("fact_id").valor
    bilateral = flows[flows.partner.eq(CHINA) & flows.hs10.isin(CORE)]
    total = bilateral.groupby("year").fob_usd.sum()
    powder = bilateral[bilateral.hs10.eq(TARA)].set_index("year").fob_usd
    grades = changes.set_index("series")
    return {
        "ecoparaiso_share_tara_china_2024_pct": 100 * val["ecoparaiso_fob"] / powder.loc[2024],
        "tara_share_basket_china_2024_pct": 100 * powder.loc[2024] / total.loc[2024],
        "tara_share_bilateral_basket_growth_2020_2024_pct":
            100 * (powder.loc[2024] - powder.loc[2020]) / (total.loc[2024] - total.loc[2020]),
        "cr3_carmine_2021_pct": float(val[["pronex_share", "frutarom_share", "imbarex_share"]].sum()),
        "tariff_example_sigma": 3,
        "tariff_example_revenue_break_even_usd": float(3 * val["tarifa_cu"]),
        "sierra_norte_sic_spent_pen": float(val[["sic_ruta1", "sic_ruta2", "sic_ruta3"]].sum()),
        "sierra_norte_apt_contribution_pen": float(
            val[["sic_apt_ruta1", "sic_apt_ruta2", "sic_apt_ruta3"]].sum()
        ),
        "mirror_and_bilateral_carmine_same_signs": bool(
            grades.loc["carmin_china", "value_change_pct"] > 0
            and grades.loc["espejo_peru", "value_change_pct"] > 0
            and grades.loc["carmin_china", "weight_change_pct"] < 0
            and grades.loc["espejo_peru", "weight_change_pct"] < 0
        ),
    }


def analyze(flows, quantity_table, product_table, root=ROOT):
    mirror, facts, sources = load_documentary_inputs(root)
    levels, changes = compare_trade(quantity_table, mirror)
    return {
        "levels": levels, "changes": changes,
        "markets": market_profiles(flows, product_table, root),
        "destinations": destination_shares(flows, root),
        "firm_entries": firm_entries(root),
        "facts": facts, "sources": sources,
        "summary": evidence_summary(flows, facts, changes),
    }
