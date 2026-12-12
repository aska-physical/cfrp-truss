"""Reproduce the local checks, parity example and 500-design stability sweep."""

from fractions import Fraction as Q
from functools import lru_cache
import json
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import process_time_ns

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "studies" / "volkersen-anchor-audit"))

from buckling import Bay, check_spans, energy
import verify
from volkersen_anchor_audit import evaluate_anchor_receiving_gate_q

BOUNDARIES = ("pinned", "periodic")
SPANS = (1, 2, 3, 4)


@lru_cache(maxsize=8)
def local_checks(tendon):
    """Check the reference beam at each distinct prestress before varying its bracing."""
    area, modulus = 240, 195800
    strain = tendon / (area * modulus)
    initial = verify.solve_unstrengthened_cracked_eps_bi(
        55, 300, 520, 590, 35, 1500, 200000
    )["eps_bi"]
    section = (300, 520, 590, 35, 1500, 420, 200000, area, modulus)
    service = verify.solve_cracked_serviceability(
        175, 91, *section, 0.95 * 4230.25, initial, strain
    )
    # Use the reference 382 kN·m demand and its section factor at every load.
    beam = verify.solve_rc_cfrp_beam(
        300, 520, 600, 35, 1500, 420, 200000, area, modulus, 0.70 * 0.95 * 4230.25 / modulus,
    )
    shear = verify.solve_chord_shear_flow_fd(382 / beam["phi"], 2000, 40, *section, initial, strain)
    excess = shear["qf_excess_carried_by_stitches_N_per_mm"] * 0.150
    distributed = verify.evaluate_aci318_ch17_anchor_group(
        2, 2, 150, 140, 300, 300, 8, 226, 45, 35, 9.4, 13.5, excess, 0
    )
    end = verify.evaluate_aci318_ch17_anchor_group(
        12, 2, 220, 140, 200, 300, 8, 230, 45, 35, 9.4, 13.5,
        1.2 * tendon / 1000, tendon / 1000, True
    )
    # Resolve the 45 degree group tension before sharing it between rows.
    # 99/98 > sqrt(2)/1.4 and 16 kN is below the reference 16.14 kN cap.
    rows = evaluate_anchor_receiving_gate_q(
        [220] * 5, anchors_per_row=2, hole_diam_mm=12, alpha_total=Q(1, 4),
        substrate_ratio=0, total_sustained_kN=Q(99 * tendon, 98000),
        per_anchor_creep_cap_kN=16, min_net_ligament_fraction=Q(9, 10),
    )
    return (beam["phi_Mn_kNm"] >= 382 and service["all_serviceability_gates_pass"]
            and distributed["all_ch17_gates_pass"]
            and end["all_ch17_gates_pass"] and rows["receiving_gate_pass"])


def designs():
    """Accept a conservative single-bay envelope, without testing any longer span."""
    rng = Random(20261212)
    yield Bay(500, 100, 10000, 100, (Q(2500, 3),) * 3), 101000
    accepted = 1
    while accepted < 500:
        pitch = rng.randrange(400, 751, 10)
        depth = rng.randint(80, 160)
        axial = rng.randint(7000, 15000)
        joint = rng.randint(20, 130)
        anchors = tuple(rng.randint(550, 1500) for _ in range(3))
        tendon = rng.choice((66000, 82000, 101000, 116000, 132000))
        # The largest eigenvalue of both one-bay difference operators is 3.
        softest = 1 / (Q(1, min(anchors)) + Q(pitch**2 + depth**2, 2 * axial * depth**2))
        if softest > 3 * (Q(tendon, pitch) - joint):
            yield Bay(pitch, depth, axial, joint, anchors), tendon
            accepted += 1


def reference(bay, n, tendon, boundary):
    """Rebuild link incidence and project the webs separately in float64."""
    panels = 3 * n
    nodes = np.eye(panels + 1)
    links = np.diff(nodes, axis=0)
    if boundary == "periodic":
        links[:, 0] += links[:, -1]
        links = links[:, :-1]
        anchors = bay.anchors * n
    else:
        links = links[:, 1:-1]
        anchors = (bay.anchors * n)[1:]
    sine = np.sin(np.arctan2(bay.depth, bay.pitch))
    springs = 1 / (1 / np.array(anchors, dtype=float) + 1 / (2 * bay.axial * sine**2))
    material = np.diag(springs) + bay.joint * links.T @ links
    gradient = links.T @ links / bay.pitch
    eigen = np.linalg.eigvalsh(material - tendon * gradient)
    tol = 1e-11 * max(1, np.max(np.abs(eigen)))
    signs = (int(sum(eigen > tol)), int(sum(abs(eigen) <= tol)), int(sum(eigen < -tol)))
    # Generalized critical load from the largest eigenvalue of L^-1 G L^-T.
    factor = np.linalg.cholesky(material)
    scaled = np.linalg.solve(factor, np.linalg.solve(factor, gradient).T)
    ratio = 1 / (np.linalg.eigvalsh(scaled)[-1] * bay.axial)
    return signs, ratio


def run():
    elapsed = []
    missed = {end: 0 for end in BOUNDARIES}
    false_safe = failures = parity = comparisons = agreed = 0
    for bay, load in designs():
        if not local_checks(load):
            raise ValueError(f"reference service or anchor checks failed at {load} N")
        start = process_time_ns()
        checks = {end: check_spans(bay, load, end) for end in BOUNDARIES}
        elapsed.append((process_time_ns() - start) / 1e6)
        reports = {(end, n): checks[end].spans[n-1] for end in BOUNDARIES for n in SPANS}
        unsafe = {end: False for end in BOUNDARIES}
        for (end, n), result in reports.items():
            signs, critical = reference(bay, n, load, end)
            comparisons += 1
            agreed += result.inertia == signs
            unsafe[end] |= signs[1:] != (0, 0)
            lo, hi = result.critical_ratio
            if not (0 <= hi - lo < Q(1, 10**9) and float(lo) - 1e-11 <= critical <= float(hi) + 1e-11):
                raise ValueError(f"critical bracket mismatch for {bay}, {end}, {n}")
            if signs[2] and (result.witness is None or energy(bay, n, load, result.witness, end) >= 0):
                raise ValueError(f"invalid buckling witness for {bay}, {end}, {n}")
        false_safe += any(unsafe[end] and checks[end].stable for end in BOUNDARIES)
        failures += any(c.inertia[2] for c in reports.values())
        for end in BOUNDARIES:
            if not reports[end, 1].stable:
                raise ValueError("single-bay precondition failed")
            missed[end] += any(reports[end, n].inertia[2] for n in (2, 3, 4))
        parity += (checks["periodic"].odd_checks_miss_even and
                   all(reports["periodic", n].inertia[2] > 0 for n in (2, 4)))
    if (not all(missed.values()) or not parity or false_safe or agreed != comparisons
            or len(elapsed) != 500):
        raise ValueError("incomplete sweep or disagreement with the reference eigensolver")
    return {
        "single_bay_passes": len(elapsed), "multibay_failures": missed,
        "designs_failing_either": failures,
        "periodic_three_missed_both_even": parity,
        "false_safe_designs": false_safe, "inertia_matches": agreed, "matrices": comparisons,
        "cpu_ms_per_design_median": round(median(elapsed), 3),
        "cpu_ms_per_design_p95": round(sorted(elapsed)[474], 3),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
