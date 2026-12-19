"""Normalización de las respuestas aduaneras y trazabilidad por fila."""

from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pandas as pd

from .config import PRODUCTS, ROOT, UNIDENTIFIED, YEARS


class CoverageError(ValueError):
    """Selección anual incompleta o incompatible."""


def read_selections(root=ROOT):
    path = root / "data/raw/selections.json"
    selections = json.loads(path.read_text(encoding="utf-8"))
    keys = [(entry["hs10"], entry["year"]) for entry in selections]
    if len(keys) != len(set(keys)):
        raise CoverageError("Hay selecciones duplicadas.")
    expected = {(code, year) for code in PRODUCTS for year in YEARS}
    missing, extra = expected - set(keys), set(keys) - expected
    if missing or extra:
        raise CoverageError(f"Selecciones ausentes: {sorted(missing)}; adicionales: {sorted(extra)}")
    unavailable = [key for key, entry in zip(keys, selections) if entry["state"] != "available"]
    if unavailable:
        raise CoverageError(f"Selecciones sin cobertura válida: {unavailable}")
    for entry in selections:
        files = entry.get("selected_files", [])
        if not files or len(files) != len(set(files)):
            raise CoverageError("Cada selección requiere archivos únicos y no vacíos.")
        for filename in files:
            path = Path(filename)
            if path.parent.as_posix() != "data/raw/comtrade" or path.suffix != ".json" or path.name.endswith(".meta.json"):
                raise CoverageError(f"Ruta de consulta no válida: {filename}")
    return selections


def canonical_partner(code):
    code = int(code)
    return "NOR_SJM" if code in {578, 579, 744} else str(code)


def validate_geography(codes):
    partners = set(map(int, codes))
    if 579 in partners and partners.intersection({578, 744}):
        raise CoverageError("Noruega agregada (579) se solapa con sus componentes (578/744).")


def _decimal(value):
    if value is None:
        return None
    result = Decimal(str(value))
    if not result.is_finite():
        raise CoverageError("Valor monetario o peso no finito.")
    return result


def verified_input(path):
    """Comprueba archivo y metadatos locales; no autentica la fuente remota."""
    content = path.read_bytes()
    metadata = json.loads(path.with_suffix(path.suffix + ".meta.json").read_text(encoding="utf-8"))
    if sha256(content).hexdigest() != metadata["sha256"]:
        raise CoverageError(f"La huella del archivo no coincide: {path}")
    if metadata.get("size_bytes", len(content)) != len(content):
        raise CoverageError(f"Longitud incompatible: {path}")
    if metadata.get("http_status", 200) != 200:
        raise CoverageError(f"Respuesta HTTP no válida: {path}")
    return content, metadata


def _query_partners(metadata, code, year):
    """Contrasta la consulta registrada con la selección y devuelve los socios solicitados."""
    url = urlsplit(metadata["url"])
    params = {key.lower(): values for key, values in parse_qs(url.query).items()}
    expected = {"reportercode": ["604"], "period": [str(year)], "cmdcode": [code],
                "flowcode": ["X"], "maxrecords": ["500"]}
    if (url.scheme, url.netloc, url.path) != ("https", "comtradeapi.un.org", "/public/v1/previewTariffline/C/A/HS") or any(
        params.get(key) != value for key, value in expected.items()
    ):
        raise CoverageError(f"Consulta incompatible con {code}, {year}.")
    if "partnercode" not in params:
        return None
    partners = list(map(int, params["partnercode"][0].split(",")))
    if len(partners) != len(set(partners)) or 0 in partners:
        raise CoverageError("Consulta de socios repetidos o total mundial.")
    return set(partners)


def _read_partition(root, filename, code, year):
    path = root / filename
    content, metadata = verified_input(path)
    requested = _query_partners(metadata, code, year)
    response = json.loads(content, parse_float=Decimal)
    records = response["data"]
    if response.get("error") not in (None, "") or response.get("count") != len(records):
        raise CoverageError(f"Respuesta errónea o conteo incompatible: {filename}")
    if len(records) >= 500:
        raise CoverageError(f"Respuesta posiblemente truncada: {filename}")
    rows = []
    for index, record in enumerate(records):
        observed_key = (
            str(record["cmdCode"]), int(record["period"]),
            int(record["reporterCode"]), record["flowCode"],
        )
        if observed_key != (code, year, 604, "X"):
            raise ValueError(f"Dimensiones incompatibles: {filename}:{index}")

        partner = int(record["partnerCode"])
        if partner == 0:
            raise CoverageError(f"Total mundial dentro de los registros bilaterales: {filename}")
        if requested is not None and partner not in requested:
            raise CoverageError(f"Socio no solicitado: {filename}:{index}")
        if record.get("typeCode") != "C" or record.get("freqCode") != "A":
            raise CoverageError(f"Tipo o frecuencia incompatibles: {filename}:{index}")
        value = _decimal(record.get("fobvalue"))
        weight = _decimal(record.get("netWgt"))
        if value is None or value < 0:
            raise ValueError(f"Valor FOB ausente o negativo: {filename}:{index}")
        if weight is not None and weight < 0:
            raise ValueError(f"Peso negativo: {filename}:{index}")

        # La firma identifica las repeticiones sin eliminar filas.
        serialized = json.dumps(record, sort_keys=True, ensure_ascii=False, default=str)
        rows.append({
            "source_file": filename,
            "source_row": index,
            "source_id": f"{filename}#{index}",
            "row_signature": sha256(serialized.encode("utf-8")).hexdigest(),
            "year": year,
            "hs10": code,
            "partner_original": partner,
            "partner": canonical_partner(partner),
            "identified": partner not in UNIDENTIFIED,
            "fob_decimal": str(value),
            "net_kg_decimal": "" if weight is None else str(weight),
            "weight_valid": value == 0 or (weight is not None and weight > 0),
            "classification": record.get("classificationCode"),
            "partner2": record.get("partner2Code"),
            "mot": record.get("motCode"),
            "customs": record.get("customsCode"),
            "qty_unit": record.get("qtyUnitCode"),
        })
    return rows, requested


def _read_annual(root, selection, partner_universe):
    code = selection["hs10"]
    year = int(selection["year"])
    selected = []
    seen_partners = set()
    requested_partners = set()
    partitioned = len(selection["selected_files"]) > 1
    for filename in selection["selected_files"]:
        rows, requested = _read_partition(root, filename, code, year)
        if partitioned:
            if requested is None or requested_partners.intersection(requested):
                raise CoverageError(f"Solicitudes de socios solapadas o incompletas: {code}, {year}")
            requested_partners.update(requested)
        elif requested is not None:
            raise CoverageError(f"Una selección única requiere consulta de todos los socios: {code}, {year}")
        partners = {row["partner_original"] for row in rows}
        if seen_partners.intersection(partners):
            raise CoverageError(f"Particiones de socios solapadas: {code}, {year}")
        seen_partners.update(partners)
        selected.extend(rows)

    if partitioned and requested_partners != partner_universe:
        raise CoverageError(f"Particiones no cubren el catálogo de socios: {code}, {year}")
    if not seen_partners.issubset(partner_universe):
        raise CoverageError(f"Socios fuera del catálogo: {code}, {year}")
    if len(selected) != selection.get("selected_rows"):
        raise CoverageError(f"El conteo de filas no coincide con la selección: {code}, {year}")

    validate_geography(
        row["partner_original"] for row in selected if Decimal(row["fob_decimal"]) > 0
    )
    signatures = Counter(row["row_signature"] for row in selected)
    total = sum((Decimal(row["fob_decimal"]) for row in selected), Decimal(0))
    unidentified = sum(
        (Decimal(row["fob_decimal"]) for row in selected if not row["identified"]),
        Decimal(0),
    )
    coverage = {
        "hs10": code,
        "year": year,
        "available": True,
        "selected_rows": len(selected),
        "repeated_extra_rows": sum(count - 1 for count in signatures.values()),
        "total_reported_usd": float(total),
        "unidentified_usd": float(unidentified),
        "identified_usd": float(total - unidentified),
        "method": selection["method"],
        "selected_files": len(selection["selected_files"]),
        "classifications": ",".join(sorted({str(row["classification"]) for row in selected})),
        "missing_weight_positive_rows": sum(not row["weight_valid"] for row in selected),
    }
    return selected, coverage


def _aggregate_flows(rows):
    groups = defaultdict(list)
    for row in rows:
        if row["identified"]:
            key = (row["hs10"], row["year"], row["partner"])
            groups[key].append(row)

    flows = []
    lineage = []
    for (code, year, partner), group in sorted(groups.items()):
        flow_id = f"{code}:{year}:{partner}"
        fob = sum(Decimal(row["fob_decimal"]) for row in group)
        complete = all(row["weight_valid"] for row in group)
        weight = sum(
            (Decimal(row["net_kg_decimal"]) for row in group
             if row["net_kg_decimal"] and Decimal(row["fob_decimal"]) > 0),
            Decimal(0),
        )
        partner_codes = sorted({row["partner_original"] for row in group})
        flows.append({
            "flow_id": flow_id,
            "hs10": code,
            "year": year,
            "partner": partner,
            "fob_usd": str(fob),
            "net_kg": str(weight) if complete else None,
            "weight_valid": complete,
            "raw_rows": len(group),
            "original_partner_codes": ",".join(map(str, partner_codes)),
        })
        lineage.extend({"flow_id": flow_id, "source_id": row["source_id"]} for row in group)

    panel = pd.DataFrame(flows)
    for column in ("fob_usd", "net_kg"):
        panel[column] = pd.to_numeric(panel[column])
    return panel, pd.DataFrame(lineage)


def normalize(root=ROOT, save=True):
    """Agrega el FOB y valida el peso de los flujos con un destino identificado."""
    selections = read_selections(root)
    content, _ = verified_input(root / "data/raw/referencias/partnerAreas.json")
    catalogue = json.loads(content)["results"]
    partner_universe = {int(entry["id"]) for entry in catalogue if not entry["isGroup"] and int(entry["id"]) != 0}
    rows = []
    coverage = []
    for selection in selections:
        selected, summary = _read_annual(root, selection, partner_universe)
        rows.extend(selected)
        coverage.append(summary)

    flows, lineage = _aggregate_flows(rows)
    raw = pd.DataFrame(rows)
    coverage_table = pd.DataFrame(coverage).sort_values(["hs10", "year"])
    if save:
        directory = root / "data/processed"
        directory.mkdir(parents=True, exist_ok=True)
        raw.to_csv(directory / "selected_rows.csv", index=False)
        flows.to_csv(directory / "flows.csv", index=False)
        lineage.to_csv(directory / "lineage.csv", index=False)
        coverage_table.to_csv(directory / "coverage.csv", index=False)
    return raw, flows, coverage_table

