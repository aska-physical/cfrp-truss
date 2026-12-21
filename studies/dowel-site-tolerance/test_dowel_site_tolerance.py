#!/usr/bin/env python3
"""Regression tests for the dowel placement and lead-row study."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import dowel_site_tolerance as study

STEEL = "dowel_material_strength_and_interaction"
CONCRETE = "tension_shear_interaction_17.8"


class TestDowelSiteTolerance(unittest.TestCase):
    def test_zero_shift_reproduces_the_unpatched_function(self) -> None:
        ref = study.verify.evaluate_aci318_ch17_anchor_group(
            16, 2, 220.0, 140.0, 200.0, 300.0, 8.0, 230.0, 45.0, 35.0, 9.4, 13.5, 180.45, 150.37, True,
            **study.CLASS_8_8,
        )
        self.assertEqual(study.run(16), ref)

    def test_shift_reaches_the_bond_edge_factor(self) -> None:
        self.assertLess(study.run(16, shift=5.0)["phi_Nag_bond_group_kN"], study.run(16)["phi_Nag_bond_group_kN"])

    def test_group_sizes_at_nominal(self) -> None:
        self.assertEqual(study.failing(study.run(12)), [CONCRETE, STEEL])
        self.assertEqual(study.failing(study.run(14)), [STEEL])
        self.assertEqual(study.failing(study.run(16)), [])

    def test_sixteen_dowel_angle_window(self) -> None:
        low, low_gate = study.last_pass(lambda v: study.run(16, theta=v), 45.0, 20.0)
        high, high_gate = study.last_pass(lambda v: study.run(16, theta=v), 45.0, 75.0)
        self.assertAlmostEqual(low, 31.45, places=2)
        self.assertAlmostEqual(high, 49.94, places=2)
        self.assertEqual((low_gate, high_gate), ([CONCRETE], [STEEL]))

    def test_window_must_start_from_a_passing_design(self) -> None:
        with self.assertRaises(ValueError):
            study.last_pass(lambda v: study.run(12, theta=v), 45.0, 20.0)

    def test_lead_row_margin_matches_scaling_the_load(self) -> None:
        limit = min(study.lead_row_margin(16).values())
        self.assertAlmostEqual(limit, 1.0210, places=4)
        self.assertEqual(study.failing(study.run(16, scale=limit - 1e-3)), [])
        self.assertEqual(study.failing(study.run(16, scale=limit + 1e-3)), [STEEL])

    def test_row_model_matches_issue_4_and_exceeds_the_margin(self) -> None:
        self.assertAlmostEqual(float(study.lead_row_peaking(12)), 1.399, places=3)
        self.assertGreater(float(study.lead_row_peaking(16)), study.lead_row_margin(16)["sustained_epoxy"])
        for n, share in ((20, 2.05), (24, 2.43)):
            self.assertAlmostEqual(float(study.lead_row_peaking(n)), share, delta=0.005)
            self.assertGreater(share, study.lead_row_margin(n)["steel_trilinear"])
        self.assertGreater(study.lead_row_peaking(16, Fraction(1, 500)), Fraction(1021, 1000))


if __name__ == "__main__":
    unittest.main()
