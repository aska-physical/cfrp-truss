"""Check 500 synthetic shop orders against an exact cover oracle and the C11 kernel."""
from __future__ import annotations

import argparse
import ctypes as ct
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fabrication import Shop, cut_stock


def jobs():
    """Five equally sized strata. Dimensions are in mm and prices in cents."""
    rng = Random(1939)
    eighth = Fraction(127, 40)
    for i in range(100):
        stock = rng.choice((6000, 12000))
        shop = Shop(stock, stock, rng.choice((4, 6, 8)), (stock * 4, 2750, 4200))
        lengths = tuple(rng.randint(400, stock - 10) for _ in range(4))
        yield shop, lengths, (2, eighth, 0, 2), 2, 6

        # Kerf alone can break the fit. A long third part always needs its own bar.
        a = rng.randint(stock // 4, stock // 2)
        b = stock - a - rng.randint(2, 5)
        yield shop, (a, b, stock - 100), (0, 0, 0), 2, 6

        # A single fixed blade, with both tolerances affecting the same pattern.
        k = rng.randint(2, 6)
        yield shop, (a, stock - a - k + rng.randint(-4, 4)), (2, eighth), k, k

        # Crossing a splice station may also open a new wedge pack.
        pitch = rng.randint(stock // 2, stock - 400)
        spliced = Shop(stock, pitch, shop.anchor_pack, shop.prices)
        station = pitch * (1 + i % 2)
        yield spliced, (station + rng.randint(-1, 1), a), (2, 0), 2, 6

        # First fit decreasing can strand a short part in these tight triples.
        x, y = 3 * stock // 5, stock // 2
        u, v = (stock // 5 + rng.randint(-30, 30) for _ in range(2))
        triples = (x, y, stock - 8 - y - u, u, v, stock - 8 - x - v)
        yield shop, triples, (0, 0, 0, 2, 0, 0), 2, 6


def ticks(value):
    scaled = value * 40
    if scaled != int(scaled):
        raise ValueError("dimension outside the sweep grid")
    return int(scaled)


def oracle(shop, spec):
    """Enumerate every feasible whole-bar pattern and minimize the exact cover."""
    stock, pitch, kerf = map(ticks, (shop.stock, shop.pitch, spec[-1]))
    pieces = []
    for length in map(ticks, spec[:-1]):
        pieces.extend(min(length - x, pitch) for x in range(0, length, pitch))
    # Bit i of each subset selects piece i, including duplicates by index.
    sums = [0]
    for part in pieces:
        sums += [s + part for s in sums]
    dp = [0]
    for mask in range(1, len(sums)):
        best = mask.bit_count()
        pattern = mask
        while pattern:
            if sums[pattern] + kerf * (pattern.bit_count() - 1) <= stock:
                best = min(best, 1 + dp[mask ^ pattern])
            pattern = (pattern - 1) & mask
        dp.append(best)
    n = len(pieces)
    counts = (dp[-1], n - len(spec) + 1, -(-2 * n // shop.anchor_pack))
    return counts, (stock, kerf, tuple(pieces))


I64 = ct.c_int64
Ptr = ct.POINTER(I64)


class Plan(ct.Structure):
    _fields_ = [("bars", I64), ("kerf_loss", I64), ("offcut", I64), ("bar_index", I64 * 24)]


def array(values):
    return (I64 * len(values))(*values)


def load_kernel(path):
    lib = ct.CDLL(str(Path(path).resolve()))
    lib.cut_plan.argtypes = [I64, I64, Ptr, ct.c_size_t, ct.POINTER(Plan)]
    lib.order_stock.argtypes = [I64, I64, I64, I64, Ptr, ct.c_size_t, Ptr]
    lib.compare_stock.argtypes = [I64, I64, I64, I64, I64, Ptr, Ptr, ct.c_size_t, Ptr, Ptr]
    lib.witness_stock.argtypes = [*lib.compare_stock.argtypes, Ptr]
    return lib


def check_box(lib, shop, lengths, tolerances, k_min, k_max):
    # Enumerate all mixed corners in lexicographic order, including the blade.
    bounds = [sorted({x - t, x + t}) for x, t in zip(lengths, tolerances)]
    reference = {s: oracle(shop, s) for s in product(*bounds, sorted({k_min, k_max}))}
    low, high = min(reference), max(reference)
    (lo, cut_lo), (hi, cut_hi) = reference[low], reference[high]
    witness = next(s for s, (counts, _) in reference.items() if counts == hi)
    delta = sum(p * (b - a) for a, b, p in zip(lo, hi, shop.prices))
    result = shop.check(lengths, tolerances, k_min, k_max)
    invariant = len({counts for counts, _ in reference.values()}) == 1
    expected_status = "CERTIFIED_INVARIANT" if invariant else "HOLD_AMBIGUOUS"
    if result.status != expected_status or result.delta_cost != delta:
        raise ValueError(f"Python decision mismatch for {low}, {high}")
    for order, spec in ((result.spec_a, low), (result.spec_b, witness), (result.upper, high)):
        expected, _ = reference[spec]
        cost = sum(p * n for p, n in zip(shop.prices, expected))
        if (*order.lengths, order.kerf) != spec or order.counts != expected or order.cost != cost:
            raise ValueError(f"Python witness or cost mismatch for {spec}")

    stock, pitch, pack = ticks(shop.stock), ticks(shop.pitch), shop.anchor_pack
    n = len(lengths)
    small, large = (array(tuple(map(ticks, s[:-1]))) for s in (low, high))
    for parts, k, expected in ((small, k_min, lo), (large, k_max, hi)):
        counts = (I64 * 3)()
        rc = lib.order_stock(stock, ticks(k), pitch, pack, parts, n, counts)
        if rc or tuple(counts) != expected:
            raise ValueError(f"C order mismatch for {low}, {high}")
    change = I64()
    args = (stock, ticks(k_min), ticks(k_max), pitch, pack, small, large, n,
            array(shop.prices), ct.byref(change))
    rc = lib.compare_stock(*args)
    if rc != int(not invariant) or change.value != delta:
        raise ValueError(f"C decision mismatch for {low}, {high}")
    spec_b = (I64 * (n + 1))()
    change.value = -1
    if (lib.witness_stock(*args, spec_b) != rc or change.value != delta
            or tuple(spec_b) != tuple(map(ticks, witness))):
        raise ValueError(f"C witness mismatch for {low}, {high}")
    changes = tuple(a != b for a, b in zip(lo, hi))
    return changes, result.status, ((cut_lo, lo[0]), (cut_hi, hi[0])), len(reference)


def benchmark(lib, cases):
    """Time the two plan APIs on identical integer inputs, including ctypes overhead."""
    def c_plan(stock, kerf, pieces):
        plan = Plan()
        if lib.cut_plan(stock, kerf, array(pieces), len(pieces), ct.byref(plan)):
            raise ValueError("C kernel rejected sweep input")
        return plan

    rates = {}
    for name, solve in (("python", cut_stock), ("c11", c_plan)):
        start = perf_counter_ns()
        plans = [solve(*args) for args, _ in cases]
        elapsed = perf_counter_ns() - start
        rates[name + "_plans_per_second"] = round(len(cases) * 1e9 / elapsed)
        for plan, ((stock, kerf, pieces), bars) in zip(plans, cases):
            gross = bars * stock
            waste = gross - sum(pieces)
            if plan.bars != bars:
                raise ValueError(f"{name} nonoptimal plan for {pieces}")
            if name == "c11":
                indices = plan.bar_index[:len(pieces)]
                patterns = [[p for p, i in zip(pieces, indices) if i == b] for b in range(bars)]
            else:
                patterns = plan.patterns
                if plan.waste_pct != Fraction(100 * waste, gross):
                    raise ValueError("Python waste mismatch")
            if plan.kerf_loss != kerf * (len(pieces) - bars) or plan.offcut + plan.kerf_loss != waste:
                raise ValueError(f"{name} waste mismatch")
            if (len(patterns) != bars or sorted(x for row in patterns for x in row) != sorted(pieces)
                    or any(not row or sum(row) + kerf * (len(row) - 1) > stock for row in patterns)):
                raise ValueError(f"{name} infeasible plan for {pieces}")
        del plans  # Keep deallocation out of the next implementation's timing.
    return rates


def run(library_path):
    lib = load_kernel(library_path)
    cases = []
    invariant = released = false_releases = jumps = detected = corners = 0
    flips = [0, 0, 0]
    for shop, lengths, tol, k_min, k_max in jobs():
        changes, status, pair, n = check_box(lib, shop, lengths, tol, k_min, k_max)
        cases.extend(pair)
        corners += n
        invariant += not any(changes)
        released += status == "CERTIFIED_INVARIANT"
        false_releases += status == "CERTIFIED_INVARIANT" and any(changes)
        for i, changed in enumerate(changes):
            flips[i] += changed
        # Isolate kerf by holding every length exactly at nominal.
        blade, status, _, _ = check_box(lib, shop, lengths, (0,) * len(lengths), k_min, k_max)
        jumps += blade[0]
        detected += blade[0] and status == "HOLD_AMBIGUOUS"
    if len(cases) != 1000 or not (0 < invariant < 500 and jumps and all(flips)):
        raise ValueError("incomplete manufacturing sweep")
    return {
        "jobs": len(cases) // 2, "oracle_corners": corners, "invariant_jobs": invariant,
        "auto_released": released, "false_invariant_releases": false_releases,
        "auto_release_pct_of_invariant": 100 * (released - false_releases) / invariant,
        "bar_changes": flips[0], "coupler_changes": flips[1], "kit_changes": flips[2],
        "kerf_jumps": jumps, "kerf_jumps_detected": detected, "kerf_detection_pct": 100 * detected / jumps,
        "plans_per_implementation": len(cases), **benchmark(lib, cases),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library_path", type=Path)
    print(json.dumps(run(parser.parse_args().library_path), indent=2, sort_keys=True))
