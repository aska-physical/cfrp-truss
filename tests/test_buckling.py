from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from buckling import Bay, certify, check_spans, critical_ratio, energy, stiffness, sylvester


def tangent(bay, n, force, end):
    mat, geo = stiffness(bay, n, force, end)
    return tuple(tuple(a + b for a, b in zip(x, y)) for x, y in zip(mat, geo))


class InertiaTests(unittest.TestCase):
    def test_zero_pivots_and_null_rows(self):
        for matrix, expected in [
            (((0, 0), (0, 0)), (0, 2, 0)),
            (((0, 1), (1, 0)), (1, 0, 1)),
            (((0, 1), (1, -2)), (1, 0, 1)),
            (((1, 1, 1), (1, 1, 1), (1, 1, 1)), (1, 2, 0)),
            (((1, 1, 2), (1, 1, 4), (2, 4, 0)), (2, 0, 1)),
            (((0, 0, 0), (0, -2, 1), (0, 1, -2)), (0, 1, 2)),
        ]:
            signs, u = sylvester(matrix)
            self.assertEqual(signs, expected)
            self.assertEqual(u is None, expected[2] == 0)
            if u is not None:
                self.assertLess(sum(x*y*a for x, row in zip(u, matrix) for y, a in zip(u, row)), 0)

    def test_below_float_resolution(self):
        for sign, expected in [(-1, (1, 0, 1)), (0, (1, 1, 0)), (1, (2, 0, 0))]:
            a = Q(1) + sign * Q(1, 10**80)
            self.assertEqual(sylvester(((1, 1), (1, a)))[0], expected)

    def test_malformed_or_inexact_rejected(self):
        for matrix in [(), ((1, 2),), ((1, 2), (3, 4)), ((True,),), ((1.0,),), ((float("nan"),),)]:
            with self.assertRaises(ValueError):
                sylvester(matrix)


class StabilityTests(unittest.TestCase):
    bay = Bay(500, 100, 10000, 100, (Q(2500, 3),) * 3)

    def test_exact_parity_blind_spot(self):
        report = check_spans(self.bay, 101000, "periodic")
        self.assertFalse(report.stable)
        self.assertTrue(report.odd_checks_miss_even)
        self.assertEqual([c.inertia for c in report.spans],
                         [(3, 0, 0), (5, 0, 1), (9, 0, 0), (11, 0, 1)])
        for n in (2, 4):
            result = report.spans[n-1]
            self.assertEqual(result.critical_ratio, (10, 10))
            self.assertEqual(result.witness, (1, -1) * (3*n//2))
            self.assertEqual(energy(self.bay, n, 101000, result.witness, "periodic"), -24*n)
        self.assertEqual(report.spans[0].critical_ratio, (Q(35, 3), Q(35, 3)))

    def test_continuous_pinned_span_and_direction(self):
        report = check_spans(self.bay, 101000)
        self.assertEqual([c.inertia for c in report.spans],
                         [(2, 0, 0), (5, 0, 0), (8, 0, 0), (10, 0, 1)])
        u = report.spans[3].witness
        self.assertLess(energy(self.bay, 4, 101000, u), 0)
        self.assertGreater(energy(self.bay, 4, 101000, (1,) * len(u)), 0)

    def test_singular_is_on_hold_and_load_is_exact(self):
        tiny = Q(1, 10**40)
        for offset, expected in [(-tiny, (6, 0, 0)), (0, (5, 1, 0)), (tiny, (5, 0, 1))]:
            c = certify(self.bay, 2, 100000 + offset, "periodic")
            self.assertEqual(c.inertia, expected)
            self.assertEqual(c.stable, offset < 0)
            self.assertEqual(c.witness is None, offset <= 0)
        self.assertTrue(check_spans(self.bay, 0).stable)

    def test_integer_minors_bracket_replayed_by_congruence(self):
        graded = Bay(Q(1201, 3), 91, 5700, Q(72, 5), (752, 1500, 320))
        for bay in (self.bay, graded):
            for end in ("pinned", "periodic"):
                for n in range(1, 5):
                    lo, hi = critical_ratio(bay, n, end)
                    self.assertLess(hi - lo, Q(1, 10**9))
                    self.assertLessEqual(lo, hi)
                    bottom = sylvester(tangent(bay, n, bay.axial * lo, end))[0]
                    top = sylvester(tangent(bay, n, bay.axial * hi, end))[0]
                    self.assertEqual(bottom[2], 0)
                    self.assertEqual(bottom[1] > 0, lo == hi)
                    self.assertGreater(top[1] + top[2], 0)

    def test_energy_matches_matrix_with_nonuniform_anchor_slip(self):
        bay = Bay(400, 100, 8000, 60, (700, 1200, 980))
        for end in ("pinned", "periodic"):
            a = tangent(bay, 4, 106000, end)
            u = tuple(Q(i - 3, i + 2) for i in range(len(a)))
            q = sum(x*y*k for x, row in zip(u, a) for y, k in zip(u, row))
            self.assertEqual(q, energy(bay, 4, 106000, u, end))

    def test_invalid_inputs_never_release(self):
        for args in [(0, 10, 10, 0, (1, 2, 3)), (10, True, 1, 1, (1, 2, 3)),
                     (1, 1, 1, -1, (1, 1, 1)), (1, 1, 1, 1, (1, -1, 3)),
                     (1, 1, 1, 1, (1, 2))]:
            with self.assertRaises(ValueError):
                Bay(*args)
        for n, force, end in [(True, 10, "pinned"), (5, 0, "periodic"), (2, 1, "free"),
                              (2, -1, "pinned"), (3, 1.0, "pinned")]:
            with self.assertRaises(ValueError):
                certify(self.bay, n, force, end)
        with self.assertRaises(ValueError):
            energy(self.bay, 3, 1, (1,))


if __name__ == "__main__":
    unittest.main()
