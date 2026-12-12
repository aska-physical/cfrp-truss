from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fabrication import Shop, cut_stock


class CuttingTests(unittest.TestCase):
    def test_first_fit_decreasing_would_buy_an_extra_bar(self):
        pieces = (11, 9, 5, 3, 3, 3)
        plan = cut_stock(19, 1, pieces)
        self.assertEqual(plan.bars, 2)
        self.assertCountEqual([x for row in plan.patterns for x in row], pieces)
        for row in plan.patterns:
            self.assertEqual(sum(row) + len(row) - 1, 19)
        self.assertEqual(plan.kerf_loss, 4)
        self.assertEqual(plan.offcut, 0)
        self.assertEqual(plan.waste_pct, Q(200, 19))

    def test_rational_boundary_and_kerf_accounting(self):
        pieces = [Q(5997, 2)] * 2
        self.assertEqual(cut_stock(6000, 3, pieces).bars, 1)
        split = cut_stock(6000, 3 + Q(1, 10**25), pieces)
        self.assertEqual((split.bars, split.kerf_loss, split.offcut), (2, 0, 6003))
        self.assertEqual(cut_stock(12000, 6, [12000] * 24).waste_pct, 0)
        self.assertEqual(cut_stock(6000, 0, [3000, 3000]).bars, 1)

    def test_many_distinct_cuts_too_large_for_triples(self):
        pieces = list(range(2010, 2034))
        self.assertEqual(cut_stock(6000, 2, pieces).bars, 12)

    def test_reject_bad_material_and_demands(self):
        for bad in (False, 0, -1, 5.0, float("nan"), "5", None):
            with self.assertRaises(ValueError):
                cut_stock(bad, 2, [1])
            with self.assertRaises(ValueError):
                cut_stock(6000, 2, [bad])
        for bad in ([], [6001], [20] * 25, (x for x in [2])):
            with self.assertRaises(ValueError):
                cut_stock(6000, 2, bad)
        for bad in (-1, True, 1.2):
            with self.assertRaises(ValueError):
                cut_stock(6000, bad, [1])


class PurchasingTests(unittest.TestCase):
    shop = Shop(6000, 6000, 4, (100, 12, 6))

    def test_kerf_only_jump(self):
        result = self.shop.check([2998, 2998], 0, 2, 6)
        self.assertEqual(result.status, "HOLD_AMBIGUOUS")
        self.assertEqual(result.spec_a.counts, (1, 0, 1))
        self.assertEqual(result.spec_b.counts, (2, 0, 1))
        self.assertEqual(result.delta_cost, 100)

    def test_splice_and_wedge_threshold_without_bar_jump(self):
        shop = Shop(6000, 3000, 2, (100, Q(25, 2), 6))
        self.assertEqual(shop.order([3000], 4).counts, (1, 0, 1))
        result = shop.check([3000], Q(127, 40), 4, 4)  # ±1/8 inch
        self.assertEqual(result.status, "HOLD_AMBIGUOUS")
        self.assertEqual(result.spec_b.counts, (1, 1, 2))
        self.assertEqual(result.delta_cost, Q(37, 2))
        self.assertEqual(shop.order([9000], 4).counts, (3, 2, 3))

    def test_minimal_joint_witness_even_with_zero_prices(self):
        shop = Shop(6000, 6000, 4, (0, 0, 0))
        result = shop.check((2998, 2998), (1, 1), 2, 6)
        self.assertEqual(result.status, "HOLD_AMBIGUOUS")
        self.assertEqual(result.delta_cost, 0)
        self.assertEqual(result.spec_a, shop.order([2997, 2997], 2))
        self.assertEqual(result.spec_b, shop.order([2997, 2999], 6))
        self.assertEqual(result.spec_b.counts, result.upper.counts)
        for lengths, kerf in [([2997, 2997], 6), ([2997, 2999], 2)]:
            self.assertEqual(shop.order(lengths, kerf).counts, result.spec_a.counts)

    def test_invariant_bom_allows_different_offcuts(self):
        result = self.shop.check([2700, 3200], (2, 1), 2, 6)
        self.assertEqual(result.status, "CERTIFIED_INVARIANT")
        self.assertEqual(result.delta_cost, 0)
        self.assertEqual(result.spec_a.counts, result.upper.counts)
        self.assertNotEqual(result.spec_a.plan.offcut, result.upper.plan.offcut)

    def test_invalid_specs_never_release(self):
        for pitch, pack, prices in [(6001, 2, (1, 2, 3)), (50, True, (1, 2, 3)),
                                    (50, 0, (1, 2, 3)), (50, 2, (-1, 1, 2)),
                                    (50, 2, (1, 2)), (50, 2, (1, 2, 3.0))]:
            with self.assertRaises(ValueError):
                Shop(6000, pitch, pack, prices)
        for args in [([1], 1, 0, 1), ([1], -1, 0, 1), ([5], [], 0, 1),
                     ([5], 0, 3, 2), ([5], False, 0, 1), ([5], 0, 1, 1.0),
                     ([24 * 6000], 1, 2, 4), ([10**100], 0, 2, 4)]:
            with self.assertRaises(ValueError):
                self.shop.check(*args)


if __name__ == "__main__":
    unittest.main()
