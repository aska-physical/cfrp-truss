#!/usr/bin/env python3
"""Placement tolerance and lead-row margin of the end dowel group (issues #12 and #4).

Runs the repo's own `evaluate_aci318_ch17_anchor_group` while moving one input at a time.
A sideways shift is applied the way issue #12 applied it: the smallest side edge distance is
reduced by the shift. That is done by rewriting one line of the function's source in memory,
and the study stops if that line is no longer there exactly once.

This is a sensitivity of the repo's model, not an independent model.
"""

from __future__ import annotations

from fractions import Fraction
import inspect
import math
from pathlib import Path
import sys
import textwrap
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
for _p in (ROOT, HERE.parent / "volkersen-anchor-audit"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import verify
from volkersen_anchor_audit import solve_volkersen_rows_q

F_ULT_KN, F_SUS_KN = 180.45, 150.37
L_DRILL_MM, SPACING_MM = 230.0, 220.0
M8_AREA_RATIO = ((8.0 - 0.938194 * 1.25) / 8.0) ** 2
CLASS_8_8 = {
    "f_dowel_tens_MPa": 800.0, "tau_dowel_shear_MPa": 480.0, "A_se_ratio": M8_AREA_RATIO,
    "phi_N_bar": 0.65, "phi_V_bar": 0.60,
}
_EDGE_LINE = 'ca_min = finite_min(c_side, c_end_mm, "ca_min")'


def _shiftable_check() -> tuple[Callable[..., dict[str, Any]], dict[str, Any]]:
    source = textwrap.dedent(inspect.getsource(verify.evaluate_aci318_ch17_anchor_group))
    if source.count(_EDGE_LINE) != 1:
        raise RuntimeError("edge-distance line not found exactly once in verify.py; update this study")
    scope = dict(vars(verify))
    scope["_EDGE_SHIFT_MM"] = 0.0
    exec(source.replace(_EDGE_LINE, _EDGE_LINE.replace("c_side", "c_side - _EDGE_SHIFT_MM", 1)), scope)
    return scope["evaluate_aci318_ch17_anchor_group"], scope


_CHECK, _SCOPE = _shiftable_check()


def run(n: int, theta: float = 45.0, shift: float = 0.0, short: float = 0.0, scale: float = 1.0) -> dict[str, Any]:
    """Class 8.8 M8 group of n dowels, two across the width. `scale` multiplies both loads."""
    _SCOPE["_EDGE_SHIFT_MM"] = shift
    return _CHECK(
        n, 2, SPACING_MM, 140.0, 200.0, 300.0, 8.0, L_DRILL_MM - short, theta, 35.0, 9.4, 13.5,
        F_ULT_KN * scale, F_SUS_KN * scale, True, **CLASS_8_8,
    )


def failing(res: dict[str, Any]) -> list[str]:
    return [name for name, ok in res["gates"].items() if not ok]


def last_pass(fn: Callable[[float], dict[str, Any]], good: float, bad: float) -> tuple[float, list[str]]:
    """Bisect from a passing input to a failing one. No failing gate means `bad` itself passes."""
    if failing(fn(good)):
        raise ValueError("the starting point must pass")
    if not failing(fn(bad)):
        return bad, []
    for _ in range(60):
        mid = 0.5 * (good + bad)
        if failing(fn(mid)):
            bad = mid
        else:
            good = mid
    return good, failing(fn(bad))


def lead_row_margin(n: int) -> dict[str, float]:
    """Largest lead-row load over average row load that each per-dowel gate tolerates at 45 degrees."""
    res = run(n)
    return {
        "sustained_epoxy": res["sustained_0.55phiNba_cap_kN"] / res["sustained_per_anchor_kN"],
        "steel_5_3": res["dowel_material_interaction_5_3"] ** (-3.0 / 5.0),
        "steel_trilinear": 1.2 / res["dowel_material_interaction_trilinear"],
    }


def lead_row_peaking(n: int, bay_stiffness: Fraction = Fraction(1, 20)) -> Fraction:
    """Issue #4's row model on rigid concrete. 1/20 per 220 mm bay is its alpha = 1/4 over five bays."""
    bays = n // 2 - 1
    return solve_volkersen_rows_q([Fraction(220)] * bays, bay_stiffness * bays)["peaking_factor_eta"]


def main() -> int:
    for n in (12, 14, 16, 18):
        res = run(n)
        print(
            f"{n} x M8 Class 8.8: {'PASS' if not failing(res) else 'FAIL ' + ', '.join(failing(res))}\n"
            f"  concrete 5/3 {res['interaction_5_3']:.4f}, steel 5/3 {res['dowel_material_interaction_5_3']:.4f}, "
            f"steel trilinear {res['dowel_material_interaction_trilinear']:.4f} (limit 1.2)"
        )
        if failing(res):
            continue
        for label, fn, good, bad in (
            ("shallowest angle", lambda v: run(n, theta=v), 45.0, 20.0),
            ("steepest angle", lambda v: run(n, theta=v), 45.0, 75.0),
            ("sideways shift, mm", lambda v: run(n, shift=v), 0.0, 79.0),
            ("drilled short, mm", lambda v: run(n, short=v), 0.0, 100.0),
        ):
            value, gates = last_pass(fn, good, bad)
            print(f"  {label}: passes to {value:.2f}, then {', '.join(gates) or 'nothing failed in the range tried'}")
        margin = lead_row_margin(n)
        print("  lead row may carry, times the average: " + ", ".join(f"{k} {v:.3f}" for k, v in margin.items()))
        print(f"  issue #4 row model, 1/20 per bay: {float(lead_row_peaking(n)):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
