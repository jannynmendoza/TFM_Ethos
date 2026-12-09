"""Profile Madrid minor contracts and evaluate temporal cost estimators."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

import madrid_contracts as madrid


FIELD_MAP = {
    "N. DE REGISTRO DE CONTRATO": (
        "registration_id",
        "Identificador de registro del contrato.",
        "Clave única; no usar como predictor.",
    ),
    "N. DE EXPEDIENTE": (
        "expediente_raw",
        "Identificador textual del expediente.",
        "Trazabilidad; no usar como predictor.",
    ),
    "CENTRO - SECCION": (
        "center_section",
        "Centro o sección municipal.",
        "Predictor categórico disponible antes de la adjudicación.",
    ),
    "ORGANO DE CONTRATACION": (
        "contracting_body",
        "Órgano municipal de contratación.",
        "Predictor categórico disponible antes de la adjudicación.",
    ),
    "OBJETO DEL CONTRATO": (
        "object_description",
        "Descripción del objeto contratado.",
        "Predictor textual.",
    ),
    "TIPO DE CONTRATO": (
        "contract_type",
        "Tipo de contrato publicado.",
        "Filtro para separar servicios; no predictor en el modelo de servicios.",
    ),
    "N. DE INVITACIONES CURSADAS": (
        "invitation_count",
        "Número de invitaciones cursadas.",
        "No usado: no necesario para el caso de uso y calidad variable.",
    ),
    "INVITADOS A PRESENTAR OFERTA": (
        "invited_suppliers_raw",
        "Relación de invitados a presentar oferta.",
        "No usar como predictor; puede contener datos de proveedores.",
    ),
    "IMPORTE LICITACION IVA INC.": (
        "tender_amount_gross_eur",
        "Importe de licitación con IVA.",
        "Excluido: el caso de uso estima antes de fijar presupuesto.",
    ),
    "N. LICITADORES PARTICIPANTES": (
        "bidder_count",
        "Número final de licitadores participantes.",
        "Excluido: conocido durante o después de la licitación.",
    ),
    "NIF ADJUDICATARIO": (
        "supplier_tax_id",
        "Identificador fiscal del adjudicatario.",
        "Excluido: dato del adjudicatario y posterior a la adjudicación.",
    ),
    "RAZON SOCIAL ADJUDICATARIO": (
        "supplier_name",
        "Razón social del adjudicatario.",
        "Excluido: dato posterior a la adjudicación.",
    ),
    "PYME": (
        "is_sme",
        "Indicador PYME publicado para el adjudicatario.",
        "Excluido: dato del adjudicatario.",
    ),
    "IMPORTE ADJUDICACION IVA INC.": (
        "award_amount_gross_eur",
        "Importe de adjudicación con IVA.",
        "Objetivo; nunca predictor.",
    ),
    "FECHA DE ADJUDICACION": (
        "award_date",
        "Fecha de adjudicación.",
        "Solo partición temporal; no predictor porque no se conoce de antemano.",
    ),
    "PLAZO": (
        "duration",
        "Plazo o duración publicada.",
        "Excluido: la documentación consultada no confirma que se conozca antes de adjudicar.",
    ),
    "FECHA DE INSCRIPCION": (
        "registration_date",
        "Fecha de inscripción del registro.",
        "Excluida: no es una fecha previa a la contratación.",
    ),
    "ORGANISMO_CONTRATANTE": (
        "contracting_organization",
        "Organismo contratante; aparece en los CSV de 2025 y 2026.",
        "Excluido del modelo común: no está en los CSV de 2023 y 2024.",
    ),
    "ORGANISMO_PROMOTOR": (
        "promoting_organization",
        "Organismo promotor; aparece en los CSV de 2025 y 2026.",
        "Excluido del modelo común: no está en los CSV de 2023 y 2024.",
    ),
}

RAW_TYPES = {
    "registration_id": "texto",
    "expediente_raw": "texto",
    "center_section": "texto",
    "contracting_body": "texto",
    "object_description": "texto",
    "contract_type": "categoría textual",
    "invitation_count": "entero",
    "invited_suppliers_raw": "texto/lista",
    "tender_amount_gross_eur": "decimal EUR con IVA",
    "bidder_count": "entero",
    "supplier_tax_id": "texto",
    "supplier_name": "texto",
    "is_sme": "categoría textual",
    "award_amount_gross_eur": "decimal EUR con IVA",
    "award_date": "fecha",
    "duration": "texto",
    "registration_date": "fecha",
    "contracting_organization": "texto",
    "promoting_organization": "texto",
}

MODEL_CATEGORICAL_FEATURES = ["contracting_body", "center_section"]
MODEL_TEXT_FEATURE = "description"
MODEL_FEATURE_COLUMNS = [
    MODEL_TEXT_FEATURE,
    *MODEL_CATEGORICAL_FEATURES,
]
REGRESSION_ALPHAS = (0.1, 1.0, 10.0, 100.0)
NEIGHBOR_COUNT = 10
MIN_NEIGHBOR_SIMILARITY = 0.1
MIN_COMPARABLE_NEIGHBORS = 3

SERVICE_GROUPS = {
    "publicidad_comunicacion_campanas": (
        r"\b(?:publicidad(?:es)?|publicitari[oa]s?|comunicacion(?:es)?|"
        r"campanas?|marketing)\b"
    ),
    "cultural_artistico": (
        r"\b(?:cultur\w*|artist\w*|teatr\w*|espectac\w*|musica\w*|"
        r"programacion)\b"
    ),
    "mantenimiento": (
        r"\b(?:manten\w*|repar\w*|conserv\w*|instal\w*)\b"
    ),
}

PRICE_BANDS = (
    ("<1000", 0.0, 1_000.0),
    ("1000-5000", 1_000.0, 5_000.0),
    ("5000-15000", 5_000.0, 15_000.0),
    (">15000", 15_000.0, math.inf),
)


def _header_and_rows(content: bytes, year: int) -> tuple[list[str], list[list[str]]]:
    decoded, _ = madrid._decode_csv(content)
    rows = list(csv.reader(io.StringIO(decoded, newline=""), delimiter=";"))
    header_index = next(
        (
            index
            for index, row in enumerate(rows[:20])
            if madrid.REQUIRED_COLUMNS.issubset({cell.strip() for cell in row})
        ),
        None,
    )
    if header_index is None:
        raise ValueError(f"No se encontró la cabecera de la distribución {year}.")
    return (
        [header.strip() for header in rows[header_index]],
        rows[header_index + 1:],
    )


def _data_dictionary(
    source_files: dict[int, Path],
) -> dict[str, dict[str, Any]]:
    entries: dict[str, dict[str, Any]] = {}
    for year, path in source_files.items():
        headers, rows = _header_and_rows(path.read_bytes(), year)
        for column_index, original_name in enumerate(headers):
            normalized_name, meaning, proposed_use = FIELD_MAP.get(
                original_name,
                (None, "Campo no documentado en el mapeo local.", "No usar."),
            )
            entry = entries.setdefault(
                original_name,
                {
                    "normalized_column": normalized_name,
                    "inferred_type": RAW_TYPES.get(
                        normalized_name or "",
                        "tipo no inferido",
                    ),
                    "meaning": meaning,
                    "proposed_use": proposed_use,
                    "available_in_source_years": [],
                    "null_percent_by_source_year": {},
                },
            )
            entry["available_in_source_years"].append(year)
            nonempty = sum(
                column_index < len(row) and bool(row[column_index].strip())
                for row in rows
            )
            entry["null_percent_by_source_year"][str(year)] = round(
                100 * (len(rows) - nonempty) / len(rows),
                2,
            ) if rows else None
    return entries


def _valid_service(record: dict[str, Any]) -> bool:
    amount = record.get("award_amount_gross_eur")
    award_date = record.get("award_date")
    return bool(
        record.get("registration_id")
        and (record.get("contract_type") or "").casefold() == "servicios"
        and award_date
        and amount is not None
        and amount > 0
        and record.get("object_description")
    )


def _amount_distribution(records: list[dict[str, Any]]) -> dict[str, Any]:
    values = sorted(
        float(record["award_amount_gross_eur"])
        for record in records
        if record.get("award_amount_gross_eur") is not None
        and record["award_amount_gross_eur"] > 0
    )
    if not values:
        return {"n": 0}
    q1, median, q3 = np.quantile(values, [0.25, 0.5, 0.75])
    return {
        "n": len(values),
        "minimum_eur": round(values[0], 2),
        "median_eur": round(float(median), 2),
        "mean_eur": round(statistics.mean(values), 2),
        "p90_eur": round(float(np.quantile(values, 0.9)), 2),
        "p95_eur": round(float(np.quantile(values, 0.95)), 2),
        "maximum_eur": round(values[-1], 2),
        "iqr_outlier_count": int(sum(
            value < q1 - 1.5 * (q3 - q1) or value > q3 + 1.5 * (q3 - q1)
            for value in values
        )),
    }


def _profile(
    raw_records: list[dict[str, Any]],
    records: list[dict[str, Any]],
    duplicates_removed: int,
    source_files: dict[int, Path],
    extracted_at: str,
) -> dict[str, Any]:
    valid_services = [record for record in records if _valid_service(record)]
    source_counts = Counter(record["source_year"] for record in raw_records)
    award_year_counts = Counter(
        record["award_date"].year
        for record in records
        if record.get("award_date")
    )
    service_source_counts = Counter(
        record["source_year"] for record in valid_services
    )
    service_award_year_counts = Counter(
        record["award_date"].year for record in valid_services
    )
    type_counts = Counter(
        record.get("contract_type") or "(vacío)"
        for record in records
    )
    service_group_counts = {}
    for group_name, pattern in SERVICE_GROUPS.items():
        matched = [
            record
            for record in valid_services
            if re.search(pattern, record["description_normalised"])
        ]
        service_group_counts[group_name] = {
            "n": len(matched),
            "by_award_year": dict(sorted(Counter(
                record["award_date"].year for record in matched
            ).items())),
            "groups_may_overlap": True,
        }
    valid_by_type: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        if record.get("award_amount_gross_eur") is not None:
            contract_type = record.get("contract_type") or "(vacío)"
            valid_by_type.setdefault(contract_type, []).append(record)
    dated_records = [
        record for record in records if record.get("award_date")
    ]
    amount_records = [
        record
        for record in records
        if record.get("award_amount_gross_eur") is not None
    ]

    return {
        "source": madrid.CATALOG_URL,
        "extracted_at_utc": extracted_at,
        "official_source_files": {
            str(year): {
                "resource_id": madrid.RESOURCE_IDS[year],
                "url": (
                    f"{madrid.CATALOG_URL}/resource/{madrid.RESOURCE_IDS[year]}"
                    f"/download/{madrid.RESOURCE_IDS[year]}.csv"
                ),
                "filename": path.name,
                "encoding": madrid._decode_csv(path.read_bytes())[1],
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "bytes": path.stat().st_size,
            }
            for year, path in source_files.items()
        },
        "source_file_rows": {
            str(year): source_counts.get(year, 0)
            for year in source_files
        },
        "source_file_unique_valid_service_rows": {
            str(year): service_source_counts.get(year, 0)
            for year in source_files
        },
        "rows_before_deduplication": len(raw_records),
        "unique_contract_registrations": len(records),
        "duplicate_registration_rows_removed": duplicates_removed,
        "missing_registration_id": sum(
            not record.get("registration_id") for record in records
        ),
        "missing_award_date": sum(
            record.get("award_date") is None for record in records
        ),
        "missing_or_nonpositive_award_amount": sum(
            record.get("award_amount_gross_eur") is None
            or record["award_amount_gross_eur"] <= 0
            for record in records
        ),
        "missing_object_description": sum(
            not record.get("object_description") for record in records
        ),
        "award_date_rows_by_year": {
            str(year): award_year_counts.get(year, 0)
            for year in sorted(award_year_counts)
        },
        "award_date_range": {
            "first": min(record["award_date"] for record in dated_records),
            "last": max(record["award_date"] for record in dated_records),
        },
        "award_date_max_by_source_year": {
            str(year): max(
                record["award_date"]
                for record in records
                if record.get("source_year") == year and record.get("award_date")
            )
            for year in source_files
        },
        "valid_services_by_award_year": {
            str(year): service_award_year_counts.get(year, 0)
            for year in sorted(service_award_year_counts)
        },
        "contract_type_counts": dict(type_counts),
        "award_currency_counts": dict(Counter(
            record.get("award_currency") or "(vacío)"
            for record in amount_records
        )),
        "positive_award_amount_distribution_by_type": {
            contract_type: _amount_distribution(type_records)
            for contract_type, type_records in sorted(valid_by_type.items())
        },
        "service_description_groups": service_group_counts,
        "valid_service_count": len(valid_services),
        "service_data_dictionary": _data_dictionary(source_files),
        "official_catalog_note": (
            "El catálogo indica que el importe se actualiza mensualmente por "
            "incidencias durante la ejecución; el objetivo es el importe "
            "publicado en la extracción, IVA incluido, no necesariamente el "
            "importe original de adjudicación."
        ),
        "structure_documentation_note": (
            "Las páginas oficiales consultadas presentan la descripción del "
            "dataset y los ficheros CSV/XLSX, pero no enlazan un diccionario "
            "de datos independiente para estas cuatro distribuciones. El "
            "diccionario se infiere de los encabezados reales, el formato y "
            "la descripción oficial del conjunto."
        ),
    }


def _frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    rows = [
        {
            "registration_id": record["registration_id"],
            "expediente_raw": record.get("expediente_raw"),
            "award_year": record["award_date"].year,
            "description": record["description_normalised"],
            "contracting_body": record.get("contracting_body") or "",
            "center_section": record.get("center_section") or "",
            "target_eur": float(record["award_amount_gross_eur"]),
        }
        for record in records
        if _valid_service(record)
    ]
    return pd.DataFrame(rows)


def _feature_transformer() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            (
                "description",
                TfidfVectorizer(
                    max_features=10_000,
                    min_df=2,
                    ngram_range=(1, 2),
                    strip_accents="unicode",
                ),
                MODEL_TEXT_FEATURE,
            ),
            (
                "organization",
                OneHotEncoder(handle_unknown="ignore"),
                MODEL_CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
    )


def _regression_model(alpha: float) -> TransformedTargetRegressor:
    pipeline = Pipeline(
        steps=[
            ("features", _feature_transformer()),
            ("ridge", Ridge(alpha=alpha)),
        ]
    )
    return TransformedTargetRegressor(
        regressor=pipeline,
        func=np.log1p,
        inverse_func=np.expm1,
        check_inverse=False,
    )


def _forest_model() -> TransformedTargetRegressor:
    pipeline = Pipeline(
        steps=[
            ("features", _feature_transformer()),
            ("reduce_text", TruncatedSVD(n_components=32, random_state=42)),
            (
                "random_forest",
                RandomForestRegressor(
                    n_estimators=120,
                    min_samples_leaf=5,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    return TransformedTargetRegressor(
        regressor=pipeline,
        func=np.log1p,
        inverse_func=np.expm1,
        check_inverse=False,
    )


def _predict(model: Any, features: pd.DataFrame) -> np.ndarray:
    return np.maximum(0.0, np.asarray(model.predict(features), dtype=float))


def _metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    absolute_errors = np.abs(actual - predicted)
    return {
        "mae_eur": round(float(np.mean(absolute_errors)), 2),
        "rmse_eur": round(float(np.sqrt(np.mean((actual - predicted) ** 2))), 2),
        "wape_percent": round(
            float(np.sum(absolute_errors) / np.sum(actual) * 100),
            2,
        ),
        "mean_bias_eur": round(float(np.mean(predicted - actual)), 2),
    }


def _paired_mae_difference(
    actual: np.ndarray,
    baseline_prediction: np.ndarray,
    model_prediction: np.ndarray,
) -> dict[str, Any]:
    differences = (
        np.abs(actual - baseline_prediction)
        - np.abs(actual - model_prediction)
    )
    rng = np.random.default_rng(42)
    bootstrap = rng.choice(
        differences,
        size=(1_000, len(differences)),
        replace=True,
    ).mean(axis=1)
    lower, upper = np.quantile(bootstrap, [0.025, 0.975])
    return {
        "mean_mae_improvement_eur_positive_favors_model": round(
            float(np.mean(differences)),
            2,
        ),
        "paired_bootstrap_95_percent_interval_eur": [
            round(float(lower), 2),
            round(float(upper), 2),
        ],
        "bootstrap_repetitions": 1_000,
        "limitation": (
            "La diferencia cuantifica ventaja estadística en MAE; no implica "
            "por sí sola utilidad operativa."
        ),
    }


def _median_baseline(
    training: pd.DataFrame,
    query: pd.DataFrame,
) -> tuple[np.ndarray, dict[str, Any]]:
    global_median = float(training["target_eur"].median())
    vectorizer = TfidfVectorizer(
        max_features=10_000,
        min_df=2,
        ngram_range=(1, 2),
        strip_accents="unicode",
    )
    training_text = vectorizer.fit_transform(training["description"])
    query_text = vectorizer.transform(query["description"])
    neighbor_count = min(NEIGHBOR_COUNT, len(training))
    neighbors = NearestNeighbors(
        n_neighbors=neighbor_count,
        metric="cosine",
        algorithm="brute",
        n_jobs=-1,
    ).fit(training_text)
    distances, indices = neighbors.kneighbors(query_text)
    predictions: list[float] = []
    matched_count = 0
    training_targets = training["target_eur"].to_numpy(dtype=float)

    for row_distances, row_indices in zip(distances, indices):
        similar_indices = [
            index
            for distance, index in zip(row_distances, row_indices)
            if 1.0 - float(distance) >= MIN_NEIGHBOR_SIMILARITY
        ]
        if len(similar_indices) >= MIN_COMPARABLE_NEIGHBORS:
            predictions.append(
                float(np.median(training_targets[similar_indices]))
            )
            matched_count += 1
        else:
            predictions.append(global_median)
    return np.asarray(predictions), {
        "global_service_median_eur": round(global_median, 2),
        "similarity_threshold": MIN_NEIGHBOR_SIMILARITY,
        "minimum_comparable_neighbors": MIN_COMPARABLE_NEIGHBORS,
        "maximum_neighbors": neighbor_count,
        "queries_with_comparable_text_coverage": matched_count,
        "query_count": len(query),
    }


def _group_metrics(
    test: pd.DataFrame,
    predictions: dict[str, np.ndarray],
) -> dict[str, Any]:
    descriptions = test["description"].tolist()
    result: dict[str, Any] = {"service_description_groups": {}, "target_amount_bands": {}}
    assigned = np.zeros(len(test), dtype=bool)
    for name, pattern in SERVICE_GROUPS.items():
        mask = np.array([re.search(pattern, text) is not None for text in descriptions])
        assigned |= mask
        if mask.any():
            result["service_description_groups"][name] = {
                "n": int(mask.sum()),
                "overlaps_other_groups": True,
                "models": {
                    model_name: _metrics(
                        test.loc[mask, "target_eur"].to_numpy(dtype=float),
                        model_predictions[mask],
                    )
                    for model_name, model_predictions in predictions.items()
                },
            }
    other_mask = ~assigned
    result["service_description_groups"]["other_or_unclassified"] = {
        "n": int(other_mask.sum()),
        "overlaps_other_groups": False,
        "models": {
            model_name: _metrics(
                test.loc[other_mask, "target_eur"].to_numpy(dtype=float),
                model_predictions[other_mask],
            )
            for model_name, model_predictions in predictions.items()
        } if other_mask.any() else {},
    }

    actual = test["target_eur"].to_numpy(dtype=float)
    for name, lower, upper in PRICE_BANDS:
        mask = (actual >= lower) & (actual < upper)
        result["target_amount_bands"][name] = {
            "n": int(mask.sum()),
            "models": {
                model_name: _metrics(
                    actual[mask],
                    model_predictions[mask],
                )
                for model_name, model_predictions in predictions.items()
            } if mask.any() else {},
        }
    return result


def _conformal_interval(
    calibration_actual: np.ndarray,
    calibration_predicted: np.ndarray,
    test_actual: np.ndarray,
    test_predicted: np.ndarray,
    coverage: float = 0.9,
) -> dict[str, Any]:
    residuals = np.abs(calibration_actual - calibration_predicted)
    quantile_level = min(
        math.ceil((len(residuals) + 1) * coverage) / len(residuals),
        1.0,
    )
    radius = float(np.quantile(residuals, quantile_level, method="higher"))
    lower = np.maximum(0.0, test_predicted - radius)
    upper = test_predicted + radius
    return {
        "calibration_year": 2025,
        "independent_test_year": 2026,
        "nominal_marginal_coverage_percent": round(coverage * 100, 2),
        "calibration_rows": len(calibration_actual),
        "absolute_error_quantile_eur": round(radius, 2),
        "test_empirical_coverage_percent": round(
            float(np.mean((test_actual >= lower) & (test_actual <= upper)) * 100),
            2,
        ),
        "test_mean_interval_width_eur": round(float(np.mean(upper - lower)), 2),
        "limitation": (
            "Banda marginal calibrada con errores absolutos de 2025; no es "
            "un intervalo condicional individual y su cobertura empírica de "
            "2026 debe mostrarse junto a la estimación."
        ),
    }


def evaluate(
    data_dir: Path | None = None,
) -> dict[str, Any]:
    extracted_at = datetime.now(timezone.utc).isoformat()
    source_files = madrid.download_distributions(data_dir)
    raw_records: list[dict[str, Any]] = []
    for year, path in source_files.items():
        parsed, _ = madrid.parse_csv(path.read_bytes(), year)
        raw_records.extend(parsed)
    unique_records, duplicates_removed = madrid.deduplicate_records(raw_records)
    profile = _profile(
        raw_records,
        unique_records,
        duplicates_removed,
        source_files,
        extracted_at,
    )

    frame = _frame(unique_records)
    train_mask = frame["award_year"] <= 2023
    validation_mask = frame["award_year"] == 2024
    fit_mask = frame["award_year"] <= 2024
    calibration_mask = frame["award_year"] == 2025
    test_mask = frame["award_year"] == 2026
    splits = {
        "model_selection_train": frame.loc[train_mask].copy(),
        "validation": frame.loc[validation_mask].copy(),
        "final_fit": frame.loc[fit_mask].copy(),
        "interval_calibration": frame.loc[calibration_mask].copy(),
        "independent_test": frame.loc[test_mask].copy(),
    }
    for name in (
        "model_selection_train",
        "validation",
        "interval_calibration",
        "independent_test",
    ):
        if splits[name].empty:
            raise ValueError(f"La partición temporal {name} está vacía.")

    reliable_expedientes = {
        name: {
            value
            for value in split["expediente_raw"].dropna().astype(str)
            if value and not re.search(r"[Ee][+-]?\d", value)
        }
        for name, split in splits.items()
    }
    periods = (
        ("model_selection_train", "validation"),
        ("model_selection_train", "interval_calibration"),
        ("model_selection_train", "independent_test"),
        ("validation", "interval_calibration"),
        ("validation", "independent_test"),
        ("interval_calibration", "independent_test"),
    )
    expediente_overlaps = {
        f"{first}_vs_{second}": len(
            reliable_expedientes[first] & reliable_expedientes[second]
        )
        for first, second in periods
    }
    scientific_expediente_rows = {
        name: int(sum(
            bool(re.search(r"[Ee][+-]?\d", value))
            for value in split["expediente_raw"].dropna().astype(str)
        ))
        for name, split in splits.items()
    }

    train = splits["model_selection_train"]
    validation = splits["validation"]
    validation_actual = validation["target_eur"].to_numpy(dtype=float)
    validation_metrics: dict[str, Any] = {}
    validation_predictions: dict[str, np.ndarray] = {}

    global_median_train = float(train["target_eur"].median())
    validation_predictions["service_median"] = np.full(
        len(validation),
        global_median_train,
    )
    validation_metrics["service_median"] = _metrics(
        validation_actual,
        validation_predictions["service_median"],
    )
    validation_predictions["nearest_description_median"], nearest_validation = (
        _median_baseline(train, validation)
    )
    validation_metrics["nearest_description_median"] = _metrics(
        validation_actual,
        validation_predictions["nearest_description_median"],
    )

    ridge_validation_results: dict[str, Any] = {}
    ridge_models: dict[float, Any] = {}
    for alpha in REGRESSION_ALPHAS:
        model = _regression_model(alpha)
        model.fit(train[MODEL_FEATURE_COLUMNS], train["target_eur"])
        predicted = _predict(model, validation[MODEL_FEATURE_COLUMNS])
        metrics = _metrics(validation_actual, predicted)
        ridge_models[alpha] = model
        ridge_validation_results[str(alpha)] = metrics
    best_alpha = min(
        REGRESSION_ALPHAS,
        key=lambda alpha: ridge_validation_results[str(alpha)]["mae_eur"],
    )
    validation_predictions["ridge"] = _predict(
        ridge_models[best_alpha],
        validation[MODEL_FEATURE_COLUMNS],
    )
    validation_metrics["ridge"] = ridge_validation_results[str(best_alpha)]

    forest_validation_model = _forest_model()
    forest_validation_model.fit(train[MODEL_FEATURE_COLUMNS], train["target_eur"])
    validation_predictions["random_forest_svd"] = _predict(
        forest_validation_model,
        validation[MODEL_FEATURE_COLUMNS],
    )
    validation_metrics["random_forest_svd"] = _metrics(
        validation_actual,
        validation_predictions["random_forest_svd"],
    )

    final_fit = splits["final_fit"]
    calibration = splits["interval_calibration"]
    test = splits["independent_test"]
    final_models = {
        "ridge": _regression_model(best_alpha),
        "random_forest_svd": _forest_model(),
    }
    for model in final_models.values():
        model.fit(final_fit[MODEL_FEATURE_COLUMNS], final_fit["target_eur"])

    actual_test = test["target_eur"].to_numpy(dtype=float)
    test_predictions: dict[str, np.ndarray] = {
        "service_median": np.full(
            len(test),
            float(final_fit["target_eur"].median()),
        )
    }
    test_predictions["nearest_description_median"], nearest_test = _median_baseline(
        final_fit,
        test,
    )
    calibration_predictions: dict[str, np.ndarray] = {
        "service_median": np.full(
            len(calibration),
            float(final_fit["target_eur"].median()),
        )
    }
    calibration_predictions["nearest_description_median"], nearest_calibration = (
        _median_baseline(final_fit, calibration)
    )
    for name, model in final_models.items():
        test_predictions[name] = _predict(
            model,
            test[MODEL_FEATURE_COLUMNS],
        )
        calibration_predictions[name] = _predict(
            model,
            calibration[MODEL_FEATURE_COLUMNS],
        )

    test_metrics = {
        name: _metrics(actual_test, predicted)
        for name, predicted in test_predictions.items()
    }
    intervals = {
        name: _conformal_interval(
            calibration["target_eur"].to_numpy(dtype=float),
            calibration_predictions[name],
            actual_test,
            test_predictions[name],
        )
        for name in test_predictions
    }

    baseline_names = ("service_median", "nearest_description_median")
    best_baseline_validation = min(
        baseline_names,
        key=lambda name: validation_metrics[name]["mae_eur"],
    )
    best_baseline_test = min(
        baseline_names,
        key=lambda name: test_metrics[name]["mae_eur"],
    )
    best_ml_validation = min(
        ("ridge", "random_forest_svd"),
        key=lambda name: validation_metrics[name]["mae_eur"],
    )
    selected_on_validation = min(
        [*baseline_names, "ridge", "random_forest_svd"],
        key=lambda name: validation_metrics[name]["mae_eur"],
    )
    validation_mae_improvement_percent = round(
        (
            validation_metrics[best_baseline_validation]["mae_eur"]
            - validation_metrics[best_ml_validation]["mae_eur"]
        )
        / validation_metrics[best_baseline_validation]["mae_eur"]
        * 100,
        2,
    )
    test_mae_improvement_percent = round(
        (
            test_metrics[best_baseline_test]["mae_eur"]
            - test_metrics[best_ml_validation]["mae_eur"]
        )
        / test_metrics[best_baseline_test]["mae_eur"]
        * 100,
        2,
    )
    ridge_vs_comparable_baseline = _paired_mae_difference(
        actual_test,
        test_predictions["nearest_description_median"],
        test_predictions["ridge"],
    )
    ridge_absolute_mae_difference = round(
        test_metrics["nearest_description_median"]["mae_eur"]
        - test_metrics["ridge"]["mae_eur"],
        2,
    )

    source_type_counts = profile["contract_type_counts"]
    valid_by_award_year = profile["valid_services_by_award_year"]
    group_predictions = {
        name: prediction
        for name, prediction in test_predictions.items()
    }
    return {
        "profile": profile,
        "quality": {
            "positive_valid_services": profile["valid_service_count"],
            "source_contract_types": source_type_counts,
            "valid_services_by_award_year": valid_by_award_year,
            "zero_or_missing_amount_rows_excluded_from_model": (
                profile["missing_or_nonpositive_award_amount"]
            ),
            "duplicate_registrations_removed": duplicates_removed,
            "exact_expediente_overlap_between_periods": expediente_overlaps,
            "scientific_notation_expediente_rows_by_period": (
                scientific_expediente_rows
            ),
            "unique_registration_id_split": True,
            "feature_policy": {
                "target": "award_amount_gross_eur; importe de adjudicación con IVA",
                "features": MODEL_FEATURE_COLUMNS,
                "service_type": (
                    "El tipo solo filtra contratos de Servicios; es constante "
                    "y no entra como predictor."
                ),
                "excluded": [
                    "importe de licitación",
                    "proveedor y NIF",
                    "número de licitadores",
                    "identificadores de contrato y expediente",
                    "fecha de adjudicación como predictor",
                    "plazo, por no confirmarse que sea previo a adjudicar",
                    "organismo contratante/promotor, ausente en 2023 y 2024",
                ],
                "cpv_column_found": False,
                "pre_award_date_found": False,
            },
            "target_limitation": (
                "El portal informa que el importe se actualiza mensualmente "
                "por incidencias de ejecución."
            ),
        },
        "temporal_evaluation": {
            "selection_train_years": "2021-2023",
            "validation_year": 2024,
            "final_fit_years": "2021-2024",
            "interval_calibration_year": 2025,
            "independent_test_year": 2026,
            "year_2026_is_partial": True,
            "rows": {
                name: {
                    "n": len(split),
                    "by_award_year": dict(sorted(Counter(
                        str(year) for year in split["award_year"]
                    ).items())),
                }
                for name, split in splits.items()
            },
            "ridge_alpha_validation": ridge_validation_results,
            "selected_ridge_alpha": best_alpha,
            "validation_metrics": validation_metrics,
            "independent_test_metrics": test_metrics,
            "comparable_baseline_coverage": {
                "validation_2024": nearest_validation,
                "calibration_2025": nearest_calibration,
                "independent_test_2026": nearest_test,
            },
            "best_baseline_validation": best_baseline_validation,
            "best_baseline_test": best_baseline_test,
            "best_ml_validation": best_ml_validation,
            "selected_by_validation_only": selected_on_validation,
            "selected_ml_beats_best_baseline_validation": (
                validation_metrics[best_ml_validation]["mae_eur"]
                < validation_metrics[best_baseline_validation]["mae_eur"]
            ),
            "selected_ml_beats_best_baseline_test": (
                test_metrics[best_ml_validation]["mae_eur"]
                < test_metrics[best_baseline_test]["mae_eur"]
            ),
            "selected_ml_mae_improvement_percent_vs_baseline": {
                "validation_2024": validation_mae_improvement_percent,
                "test_2026": test_mae_improvement_percent,
            },
            "ridge_mae_improvement_over_comparable_baseline_eur": (
                ridge_absolute_mae_difference
            ),
            "ridge_paired_mae_comparison_vs_comparable_baseline": (
                ridge_vs_comparable_baseline
            ),
            "recommended_product_method": "nearest_description_median",
            "product_recommendation_reason": (
                "Se recomienda el baseline de comparables por simplicidad: "
                f"Ridge reduce el MAE de test en {ridge_absolute_mae_difference} "
                f"EUR ({test_mae_improvement_percent}%), pero su WAPE y "
                "sesgo siguen siendo altos y no se ha demostrado una utilidad "
                "operativa suficiente para justificar reemplazarlo."
            ),
            "prediction_interval_evaluation": intervals,
            "errors_by_service_description_and_amount_group": _group_metrics(
                test,
                group_predictions,
            ),
            "selection_policy": (
                "Se selecciona por MAE de validación 2024. El test 2026 no "
                "se usa para ajustar hiperparámetros; solo comprueba si el "
                "candidato seleccionado mantiene ventaja frente al mejor "
                "baseline. La recomendación de producto también considera "
                "el tamaño absoluto de la mejora, sesgo, WAPE e incertidumbre."
            ),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        help="Directorio de caché; por defecto se usa el temporal del sistema.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        help="Guarda el informe JSON en esta ruta; por defecto imprime por stdout.",
    )
    args = parser.parse_args()
    report = evaluate(args.data_dir)
    rendered = json.dumps(report, ensure_ascii=False, indent=2, default=str)
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
