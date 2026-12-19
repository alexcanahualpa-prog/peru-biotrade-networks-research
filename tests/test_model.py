from fractions import Fraction
import unittest

import numpy as np

from biocomercio.model import (
    adoption,
    aggregate,
    concentration_example,
    information_project,
    optimum,
    welfare,
)


class ModelTests(unittest.TestCase):
    def test_exact_optimum(self):
        decision = optimum(16, 1, 2, 3)
        actual = tuple(decision[key] for key in ("p", "q", "r", "V", "profit"))
        self.assertEqual(actual, (2, 4, 8, 4, 1))

    def test_optimum_dominates_neighbor_prices(self):
        for A, c, sigma in ((200, 2, 3), (16, 1, 2), (40, 3, 4)):
            price = float(optimum(A, c, sigma, 0)["p"])
            profit = (price - c) * A * price ** (-sigma)
            for ratio in (0.7, 0.9, 1.1, 1.4):
                other_price = price * ratio
                other_profit = (other_price - c) * A * other_price ** (-sigma)
                self.assertGreater(profit, other_profit)

    def test_tie_no_export(self):
        self.assertFalse(optimum(16, 1, 2, 4)["active"])

    def test_fixed_cost_preserves_incumbent_choice(self):
        before = optimum(16, Fraction(2, 5), 2, 6)
        after = optimum(16, Fraction(2, 5), 2, 3)
        for key in ("p", "q", "r"):
            self.assertEqual(before[key], after[key])

    def test_selection_can_raise_unit_value(self):
        costs = [Fraction(2, 5), 1, 1, 1, 1, 1]
        before = aggregate(16, costs, 2, 6)
        after = aggregate(16, costs, 2, 3)
        self.assertEqual(before["unit_value"], Fraction(4, 5))
        self.assertEqual(after["unit_value"], Fraction(4, 3))
        self.assertGreater(after["Q"], before["Q"])
        self.assertGreater(after["X"], before["X"])

    def test_concentration_counterexamples(self):
        a0, a1 = concentration_example("A")
        b0, b1 = concentration_example("B")
        self.assertGreater(a1["hhi"], a0["hhi"])
        self.assertLess(b1["hhi"], b0["hhi"])
        self.assertEqual((a1["degree"], b1["degree"]), (3, 3))

    def test_fixed_resource_bill_can_rise(self):
        before = aggregate(100, [1, 5, 5, 5], 2, 10)
        after = aggregate(100, [1, 5, 5, 5], 2, 4)
        self.assertEqual((before["fixed_resources"], after["fixed_resources"]), (10, 16))

    def test_subsidy_and_real_saving(self):
        subsidy = welfare(16, 1, 2, 6, 3)
        saving = welfare(16, 1, 2, 3)
        self.assertEqual((subsidy["partial_international"], saving["partial_international"]), (6, 9))
        self.assertEqual((subsidy["exporter_plus_fiscal"], saving["exporter_plus_fiscal"]), (-2, 1))

    def test_consumer_surplus_numerical_integral(self):
        # El cambio de variable q = t² elimina la singularidad en cero.
        t = np.linspace(0, 2, 10001)
        integral = np.trapezoid(np.full_like(t, 8.0), t)
        self.assertAlmostEqual(integral - 2 * 4, float(welfare(16, 1, 2, 3)["foreign_cs"]))

    def test_efficient_entry_rejected_privately(self):
        result = welfare(16, 1, 2, 6)
        self.assertFalse(result["active"])
        self.assertTrue(result["efficient_active"])
        self.assertEqual(result["efficient_variable_surplus"] - 6, 10)

    def test_standard_adoption_selection(self):
        self.assertTrue(adoption(16, Fraction(2, 5), 2, 3, 2, 1, 5)["adopt"])
        self.assertFalse(adoption(16, 1, 2, 3, 2, 1, 5)["adopt"])

    def test_joint_change_opposite_signs(self):
        result = adoption(16, 1, 2, 3, 3, 2, 1)
        self.assertTrue(result["adopt"])
        self.assertEqual((result["standard"]["r"], result["standard"]["q"]), (12, 3))

    def test_information_project_balances(self):
        result = information_project()
        balances = tuple(result[key] for key in ("g", "B", "private_net", "collective_net"))
        self.assertEqual(balances, (3, 5, -3, 2))
        self.assertEqual((result["foreign_cs_increment"], result["international_increment"]), (40, 42))

    def test_transfer_preserves_collective_surplus(self):
        result = information_project()
        sponsor = result["sponsor_after_transfer"]
        follower = result["follower_after_transfer"]
        self.assertEqual(result["budget_balance"], 0)
        self.assertEqual(sponsor + 5 * follower, result["collective_net"])
        self.assertGreater(sponsor, 0)
        self.assertGreater(follower, 0)

    def test_isolated_shocks_have_same_signed_aggregates(self):
        costs = [Fraction(1, 4), Fraction(1, 2), 1, 2, 4]
        baseline = aggregate(16, costs, 2, 3)
        alternatives = (
            aggregate(16, costs, 2, 1),
            aggregate(16, costs, 2, 6),
            aggregate(32, costs, 2, 3),
            aggregate(8, costs, 2, 3),
            aggregate(16, [c / 2 for c in costs], 2, 3),
            aggregate(16, [c * 2 for c in costs], 2, 3),
        )
        for result in alternatives:
            self.assertGreaterEqual(
                (result["X"] - baseline["X"]) * (result["Q"] - baseline["Q"]), 0,
            )
