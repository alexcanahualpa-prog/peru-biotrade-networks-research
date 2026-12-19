"""Pruebas de dominio, identidades y casos límite sin utilizar datos reales."""
import unittest
from fractions import Fraction
import math

import numpy as np
import pandas as pd

from biocomercio.analysis import cohort_decomposition, network_metrics, retained, sign_contrasts
from biocomercio.model import adoption, concentration_example, json_ready, optimum, welfare
from biocomercio.config import CARMIN


class AuditMathTests(unittest.TestCase):
    def test_undefined_share_for_empty_year(self):
        frame = pd.DataFrame({"hs10": ["a"], "year": [2020], "partner": ["156"], "fob_usd": [2]})
        metrics = network_metrics(frame, ("a",)).set_index("year")
        self.assertTrue(math.isnan(metrics.at[2021, "china_share"]))
        self.assertTrue(math.isnan(metrics.at[2021, "hhi"]))
        self.assertEqual(metrics.at[2020, "discarded_usd"], 0)

    def test_negative_threshold_rejected(self):
        with self.assertRaises(ValueError):
            retained(pd.DataFrame(), delta=-1)

    def test_undefined_cohort_rejected(self):
        flows = pd.DataFrame({"hs10": [CARMIN, CARMIN], "year": [2020, 2024],
                              "partner": ["1", "2"], "fob_usd": [1, 2],
                              "net_kg": [1, 1], "weight_valid": [True, True]})
        with self.assertRaisesRegex(ValueError, "persistente"):
            cohort_decomposition(flows)

    def test_duplicate_destination_rejected(self):
        flows = pd.DataFrame({"hs10": [CARMIN] * 3, "year": [2020, 2020, 2021],
                              "partner": ["1"] * 3, "fob_usd": [1, 2, 3],
                              "net_kg": [1, 1, 1], "weight_valid": [True] * 3})
        with self.assertRaisesRegex(ValueError, "una sola vez"):
            sign_contrasts(flows)

    def test_model_inputs_rejected(self):
        for arguments in ((0, 1, 2, 1), (10, 0, 2, 1), (10, 1, 1, 1), (10, 1, 2, -1)):
            with self.assertRaises(ValueError):
                optimum(*arguments)
        for subsidy in (-1, 7):
            with self.assertRaises(ValueError):
                welfare(16, 1, 2, 6, subsidy)
        with self.assertRaises(ValueError):
            adoption(16, 1, 2, 3, 2, 1, -1)
        with self.assertRaises(ValueError):
            concentration_example("other")

    def test_noninteger_sigma_optimum(self):
        result = optimum(20, 2, Fraction(5, 2), 0)
        self.assertAlmostEqual(float(result["p"]), 10 / 3)
        self.assertAlmostEqual(float(result["r"]), 20 * (10 / 3) ** (-1.5))

    def test_json_missing_values(self):
        self.assertEqual(json_ready({"x": np.nan, "y": float("inf"), "n": np.int64(3)}),
                         {"x": None, "y": None, "n": 3})

    def test_adoption_inactive_baseline_differs_from_incumbent_rule(self):
        # m=2, V=4, h=1, f=10: la ganancia variable crece pero ninguna opción opera.
        result = adoption(16, 1, 2, 10, 2, 1, 1)
        self.assertFalse(result["adopt"])
        self.assertFalse(result["standard"]["active"])
