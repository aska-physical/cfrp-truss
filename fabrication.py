"""Exact cutting plans and tolerance checks for one stock size and profile.

Lengths are integer or rational millimetres. A bar with m pieces consumes
m - 1 kerfs. No end trim, splice overlap or reuse of offcuts across jobs
is assumed. Prices use a single currency unit throughout.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from math import lcm


MAX_PIECES = 24


def _quantity(value, name, *, allow_zero=False):
    if type(value) not in (int, Fraction):
        raise ValueError(f"{name} must be an int or Fraction")
    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"invalid {name}")
    return Fraction(value)


def _lengths(values):
    if type(values) not in (tuple, list) or not 1 <= len(values) <= MAX_PIECES:
        raise ValueError(f"expected 1 to {MAX_PIECES} lengths")
    return tuple(_quantity(x, "length") for x in values)


@dataclass(frozen=True)
class CutPlan:
    patterns: tuple[tuple[Fraction, ...], ...]
    kerf_loss: Fraction
    offcut: Fraction
    waste_pct: Fraction

    @property
    def bars(self):
        return len(self.patterns)


def _pack(capacity, widths):
    """Find the first feasible bar count, with widths in descending order.

    Only residual capacities matter for the remaining pieces. Store the
    chosen capacity before each placement so we can reconstruct a plan even
    when several bars have the same free space.
    """
    total = sum(widths)
    lower = max((total + capacity - 1) // capacity,
                sum(2 * w > capacity for w in widths))

    @lru_cache(maxsize=8192)
    def place(i, free):
        if i == len(widths):
            return ()
        width = widths[i]
        # The first k remaining cuts all need at least their kth width.
        # Count the available slots of that size to reject impossible
        # partial packs before exploring their permutations.
        for k, size in enumerate(widths[i:], 1):
            if sum(space // size for space in free) < k:
                return None
        for j, space in enumerate(free):
            if space < width or (j and free[j - 1] == space):
                continue
            rest = free[:j] + free[j + 1:] + (space - width,)
            tail = place(i + 1, tuple(sorted(rest)))
            if tail is not None:
                return (space,) + tail
            if space == width:
                # An exact fit dominates. Move any smaller pieces occupying
                # this space to the bar that would have received width.
                break
        return None

    for bars in range(lower, len(widths) + 1):
        choices = place(0, (capacity,) * bars)
        place.cache_clear()
        if choices is not None:
            free = [capacity] * bars
            for width, space in zip(widths, choices, strict=True):
                bar = free.index(space)
                free[bar] -= width
                yield bar
            return
    raise RuntimeError("no packing found despite feasible single-piece bars")


def cut_stock(stock, kerf, pieces) -> CutPlan:
    """Minimize identical stock bars and return exact waste including kerf."""
    stock = _quantity(stock, "stock")
    kerf = _quantity(kerf, "kerf", allow_zero=True)
    pieces = sorted(_lengths(pieces), reverse=True)
    if pieces[0] > stock:
        raise ValueError("piece exceeds stock")

    # Adding a kerf to both each piece and each bar charges only the
    # internal cuts. Clear denominators once to keep the search integral.
    scale = lcm(stock.denominator, kerf.denominator, *(x.denominator for x in pieces))
    widths = tuple(int((x + kerf) * scale) for x in pieces)
    places = _pack(int((stock + kerf) * scale), widths)
    patterns = []
    for piece, bar in zip(pieces, places, strict=True):
        if bar == len(patterns):
            patterns.append([])
        patterns[bar].append(piece)
    bought = stock * len(patterns)
    loss = kerf * (len(pieces) - len(patterns))
    waste = bought - sum(pieces)
    return CutPlan(tuple(map(tuple, patterns)), loss, waste - loss, 100 * waste / bought)


@dataclass(frozen=True)
class Order:
    lengths: tuple[Fraction, ...]
    kerf: Fraction
    plan: CutPlan
    counts: tuple[int, int, int]
    cost: Fraction


@dataclass(frozen=True)
class Decision:
    status: str
    spec_a: Order
    spec_b: Order
    upper: Order

    @property
    def delta_cost(self):
        return self.spec_b.cost - self.spec_a.cost


@dataclass(frozen=True)
class Shop:
    """One splice schedule. Counts and prices are bars, couplers, wedge kits."""
    stock: int | Fraction
    pitch: int | Fraction
    anchor_pack: int
    prices: tuple

    def __post_init__(self):
        if _quantity(self.pitch, "pitch") > _quantity(self.stock, "stock"):
            raise ValueError("splice pitch exceeds stock")
        if type(self.anchor_pack) is not int or self.anchor_pack < 1:
            raise ValueError("anchor pack must have a positive integer capacity")
        if type(self.prices) is not tuple or len(self.prices) != 3:
            raise ValueError("supply prices for stock, couplers and anchor kits")
        for price in self.prices:
            _quantity(price, "price", allow_zero=True)

    def order(self, lengths, kerf) -> Order:
        """Cut at fixed pitch, then keep any positive remainder as one segment."""
        lengths = _lengths(lengths)
        kerf = _quantity(kerf, "kerf", allow_zero=True)
        pieces = []
        for length in lengths:
            full, tail = divmod(length, self.pitch)
            if len(pieces) + full + (tail > 0) > MAX_PIECES:
                raise ValueError(f"order exceeds {MAX_PIECES} cut pieces")
            pieces.extend([self.pitch] * full)
            if tail:
                pieces.append(tail)
        plan = cut_stock(self.stock, kerf, pieces)
        # Each segment has two wedge ends, including both sides of a splice.
        kits = (2 * len(pieces) + self.anchor_pack - 1) // self.anchor_pack
        counts = (plan.bars, len(pieces) - len(lengths), kits)
        cost = sum((n * price for n, price in zip(counts, self.prices)), Fraction())
        return Order(lengths, kerf, plan, counts, cost)

    def check(self, lengths, tolerances, kerf_min, kerf_max) -> Decision:
        """Decide invariance on an independent closed box of shop dimensions.

        Increasing a length grows the final segment or adds segments. Any
        feasible upper packing can be shortened and pruned for smaller inputs
        or a thinner blade. Thus each count is monotone and just two orders
        decide the entire box, even when a price is zero.
        """
        lengths = _lengths(lengths)
        if type(tolerances) not in (tuple, list):
            tolerances = (tolerances,) * len(lengths)
        if len(tolerances) != len(lengths):
            raise ValueError("expected one tolerance per tendon")
        tol = tuple(_quantity(x, "tolerance", allow_zero=True) for x in tolerances)
        low = self.order(tuple(x - t for x, t in zip(lengths, tol)), kerf_min)
        high = self.order(tuple(x + t for x, t in zip(lengths, tol)), kerf_max)
        if low.kerf > high.kerf:
            raise ValueError("reversed kerf bounds")
        if low.counts == high.counts:
            return Decision("CERTIFIED_INVARIANT", low, low, high)

        # Lexicographically least endpoint vector retaining the full worst
        # BOM, in drawing order then kerf. Monotonicity makes each rejected
        # reduction permanent. The changed coordinates are inclusion-minimal.
        witness = high
        for i, value in enumerate((*low.lengths, low.kerf)):
            candidate = [*witness.lengths, witness.kerf]
            if candidate[i] != value:
                candidate[i] = value
                trial = self.order(candidate[:-1], candidate[-1])
                if trial.counts == high.counts:
                    witness = trial
        return Decision("HOLD_AMBIGUOUS", low, witness, high)
