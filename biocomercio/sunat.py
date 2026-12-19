"""Cotejo por subpartida y año con el cuadro G9 de SUNAT."""

from io import BytesIO

import numpy as np
import pandas as pd

from .config import PRODUCTS, ROOT, YEARS
from .ingest import verified_input


def extract_sunat(root=ROOT):
    path = root / "data/raw/referencias/cdro_G9.xlsx"
    controls = []
    content, _ = verified_input(path)
    with pd.ExcelFile(BytesIO(content)) as workbook:
        for year in YEARS:
            sheet = workbook.parse(str(year), header=None)
            for index, row in sheet.iterrows():
                raw_code = row.iloc[3]
                if pd.isna(raw_code):
                    continue
                try:
                    code = str(int(float(raw_code))).zfill(10)
                except (ValueError, TypeError, OverflowError):
                    continue
                if code in PRODUCTS:
                    row_number = int(index) + 1
                    # El libro almacena los importes en dólares.
                    controls.append({
                        "hs10": code,
                        "year": year,
                        "sunat_usd": float(row.iloc[7]),
                        "sheet": str(year),
                        "excel_row": row_number,
                        "code_cell": f"D{row_number}",
                        "value_cell": f"H{row_number}",
                        "description": str(row.iloc[4]),
                    })
    result = pd.DataFrame(controls)
    if len(result) != len(PRODUCTS) * len(YEARS) or result.duplicated(["hs10", "year"]).any():
        raise ValueError("El cuadro G9 requiere un control por subpartida y año.")
    if not np.isfinite(result.sunat_usd).all() or result.sunat_usd.le(0).any():
        raise ValueError("Los totales de control deben ser finitos y positivos.")
    return result


def monetary_controls(coverage, sunat):
    controls = coverage.merge(sunat, on=["hs10", "year"], how="left", validate="one_to_one")
    if controls.sunat_usd.isna().any():
        raise ValueError("Faltan controles de SUNAT.")
    controls["gap_usd"] = controls.total_reported_usd - controls.sunat_usd
    controls["gap_pct"] = 100 * controls.gap_usd / controls.sunat_usd
    # Medio centavo por fila y media milésima de dólar para el total.
    controls["precision_tolerance_usd"] = controls.selected_rows * 0.005 + 0.0005
    controls["precision_flag"] = controls.gap_usd.abs() > controls.precision_tolerance_usd
    return controls
