import unittest
from datetime import date
from decimal import Decimal

import numpy as np
import pandas as pd

from madrid_evaluation import (
    MODEL_FEATURE_COLUMNS,
    _frame,
    _metrics,
    _paired_mae_difference,
    _median_baseline,
)


class TestMadridEvaluation(unittest.TestCase):
    def test_feature_columns_exclude_target_identifiers_and_post_award_fields(self):
        frame = _frame([{
            "registration_id": "R-1",
            "expediente_raw": "EXP-1",
            "award_date": date(2024, 1, 1),
            "description_normalised": "servicio de comunicacion",
            "object_description": "Servicio de comunicación",
            "contracting_body": "Órgano",
            "center_section": "Centro",
            "contract_type": "Servicios",
            "award_amount_gross_eur": Decimal("1234.56"),
            "supplier_name": "Proveedor",
            "supplier_tax_id": "NIF",
            "bidder_count": 2,
            "tender_amount_gross_eur": Decimal("1500.00"),
        }])

        self.assertEqual(MODEL_FEATURE_COLUMNS, [
            "description",
            "contracting_body",
            "center_section",
        ])
        self.assertEqual(frame.loc[0, "target_eur"], 1234.56)
        self.assertFalse(set(MODEL_FEATURE_COLUMNS) & {
            "registration_id",
            "expediente_raw",
            "target_eur",
            "supplier_name",
            "supplier_tax_id",
            "bidder_count",
            "tender_amount_gross_eur",
        })

    def test_metrics_use_euro_errors_and_wape(self):
        metrics = _metrics(
            np.array([1.0, 3.0]),
            np.array([2.0, 1.0]),
        )

        self.assertEqual(metrics["mae_eur"], 1.5)
        self.assertEqual(metrics["rmse_eur"], 1.58)
        self.assertEqual(metrics["wape_percent"], 75.0)
        self.assertEqual(metrics["mean_bias_eur"], -0.5)

    def test_nearest_baseline_falls_back_when_text_is_not_comparable(self):
        training = pd.DataFrame({
            "description": ["mantenimiento ascensor", "mantenimiento ascensor"],
            "target_eur": [100.0, 300.0],
        })
        query = pd.DataFrame({"description": ["traduccion literaria"]})

        predicted, coverage = _median_baseline(training, query)

        np.testing.assert_array_equal(predicted, np.array([200.0]))
        self.assertEqual(coverage["queries_with_comparable_text_coverage"], 0)

    def test_paired_mae_difference_is_positive_when_model_reduces_error(self):
        comparison = _paired_mae_difference(
            np.array([10.0, 20.0, 30.0]),
            np.array([0.0, 0.0, 0.0]),
            np.array([10.0, 20.0, 30.0]),
        )

        self.assertEqual(
            comparison["mean_mae_improvement_eur_positive_favors_model"],
            20.0,
        )
        self.assertGreater(
            comparison["paired_bootstrap_95_percent_interval_eur"][0],
            0.0,
        )


if __name__ == "__main__":
    unittest.main()
