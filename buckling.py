"""Exact transverse tangent stability of a continuous, prestressed return chord.

Each bay has three equal panels. Use pinned ends for a finite span and periodic
closure to test repeating modes. Dimensions are mm, N and N/mm throughout.
"""

from dataclasses import dataclass
from fractions import Fraction as Q
from math import gcd, lcm

Scalar = int | Q
Vector = tuple[int, ...]
Matrix = tuple[tuple[Q, ...], ...]


def _rational(value: Scalar) -> Q:
    if type(value) not in (int, Q):
        raise ValueError("expected an integer or Fraction")
    return Q(value)


def _primitive(row: list[Q]) -> Vector:
    scale = lcm(*(x.denominator for x in row))
    integers = [int(x * scale) for x in row]
    factor = gcd(*integers)
    return tuple(x // factor for x in integers)


def sylvester(matrix: Matrix) -> tuple[tuple[int, int, int], Vector | None]:
    """Return (+, 0, -) and, for negative inertia, an integer direction.

    Eliminate by congruence, applying each basis change to the identity as
    well. The active rows of basis are vectors in the original coordinates.
    """
    n = len(matrix)
    if not 1 <= n <= 32 or any(len(row) != n for row in matrix):
        raise ValueError("expected a square matrix of order 1 to 32")
    a = [[_rational(v) for v in row] for row in matrix]
    if any(a[i][j] != a[j][i] for i in range(n) for j in range(i)):
        raise ValueError("matrix must be symmetric")
    basis = [[Q(int(i == j)) for j in range(n)] for i in range(n)]
    pos = neg = 0
    witness = None
    for i in range(n):
        if not a[i][i]:
            j = next((j for j in range(i + 1, n) if a[i][j]), None)
            if j is None:  # Null row in the Schur complement.
                continue
            # e_i <- e_i + s e_j. Choose s so 2s a_ij and a_jj cannot cancel.
            s = -1 if a[i][j] * a[j][j] < 0 else 1
            a[i][i] = 2 * s * a[i][j] + a[j][j]
            for k in range(i + 1, n):
                a[i][k] = a[k][i] = a[i][k] + s * a[j][k]
            basis[i] = [x + s*y for x, y in zip(basis[i], basis[j])]
        pivot = a[i][i]
        if pivot < 0:
            neg += 1
            if witness is None:
                witness = _primitive(basis[i])
        else:
            pos += 1
        active = [j for j in range(i + 1, n) if a[i][j]]
        for index, j in enumerate(active):
            factor = a[i][j] / pivot
            for k in active[index:]:
                a[j][k] = a[k][j] = a[j][k] - factor * a[i][k]
            for k, x in enumerate(basis[i]):
                if x:
                    basis[j][k] -= factor * x
    return (pos, n - pos - neg, neg), witness


@dataclass(frozen=True)
class Bay:
    """Axial stiffness per web, shear per panel, support stiffness per station.

    The three anchor values start at the left station of each repeating bay.
    """
    pitch: Scalar
    depth: Scalar
    axial: Scalar
    joint: Scalar
    anchors: tuple[Scalar, Scalar, Scalar]

    def __post_init__(self):
        if type(self.anchors) is not tuple or len(self.anchors) != 3:
            raise ValueError("expected three station stiffnesses per bay")
        for x in (self.pitch, self.depth, self.axial, *self.anchors):
            if _rational(x) <= 0:
                raise ValueError("geometry, axial and support stiffness must be positive")
        if _rational(self.joint) < 0:
            raise ValueError("joint stiffness cannot be negative")

    def restraints(self, bays: int, boundary: str) -> tuple[Q, ...]:
        if type(bays) is not int or bays not in (1, 2, 3, 4):
            raise ValueError("expected one to four bays")
        if boundary not in ("pinned", "periodic"):
            raise ValueError("expected pinned or periodic ends")
        # Project two opposed webs, then condense the support slip in series.
        web = Q(2 * self.axial * self.depth**2, self.pitch**2 + self.depth**2)
        r = tuple(web * a / (web + a) for a in self.anchors) * bays
        return r[1:] if boundary == "pinned" else r


def _compression(bay: Bay, tendon: Scalar) -> Q:
    if _rational(tendon) < 0:
        raise ValueError("tendon force cannot be negative")
    return Q(tendon, bay.pitch)


def stiffness(bay: Bay, bays: int, tendon: Scalar, boundary: str = "pinned") -> tuple[Matrix, Matrix]:
    """Assemble K_mat and K_geo with restrained DOFs removed."""
    r = bay.restraints(bays, boundary)
    compression = _compression(bay, tendon)
    n = len(r)
    material, geometric = [], []
    for i, spring in enumerate(r):
        # Each link contributes [[1,-1],[-1,1]], including both end links.
        lap = [0] * n
        lap[i] = 2
        for j in (i - 1, i + 1):
            if boundary == "periodic" or 0 <= j < n:
                lap[j % n] -= 1
        row = [Q(bay.joint) * x for x in lap]
        row[i] += spring
        material.append(tuple(row))
        geometric.append(tuple(-compression * x for x in lap))
    return tuple(material), tuple(geometric)


def energy(bay: Bay, bays: int, tendon: Scalar, u: tuple[Scalar, ...], boundary: str = "pinned") -> Q:
    """Independently evaluate uᵀKu by summing spring and link contributions."""
    r = bay.restraints(bays, boundary)
    if len(u) != len(r):
        raise ValueError("wrong number of transverse displacements")
    v = tuple(map(_rational, u))
    ends = (0, *v, 0) if boundary == "pinned" else (*v, v[0])
    differences = sum((x - y)**2 for x, y in zip(ends, ends[1:]))
    return sum(a*x*x for a, x in zip(r, v)) + (bay.joint - _compression(bay, tendon)) * differences


def _positive(springs: list[int], q: int, periodic: bool) -> bool:
    """Sylvester leading minors of diag(springs) - q DᵀD, integer scaled."""
    prev, last = 0, 1
    square = q*q
    for a in springs:
        if last <= 0:
            return False
        prev, last = last, (a - 2*q) * last - square * prev
    if periodic:
        # Corner entries affect only the full determinant. Include their
        # transposition and the two oriented cycles in the expansion.
        prev, inner = 0, 1
        for a in springs[1:-1]:
            prev, inner = inner, (a - 2*q) * inner - square * prev
        last -= square * inner + 2 * (-q)**len(springs)
    return last > 0


def critical_ratio(bay: Bay, bays: int, boundary: str = "pinned") -> tuple[Q, Q]:
    """Enclose first loss of positive definiteness in T / axial (mm)."""
    r = bay.restraints(bays, boundary)
    periodic = boundary == "periodic"
    scale = Q(bay.pitch, bay.axial)
    if periodic and len(set(r)) == 1 and (bays == 1 or bays % 2 == 0):
        # Largest cycle Laplacian eigenvalue for a triangle or an even ring.
        exact = scale * (bay.joint + r[0] / (3 if bays == 1 else 4))
        return exact, exact
    # q = T/pitch - joint. At q=0 all springs are positive. At min(r)/2
    # a diagonal vanishes. Increasing q subtracts a PSD matrix.
    upper = min(r) / 2
    width = upper * scale * 10**9
    steps = max(1, (width.numerator // width.denominator).bit_length())
    hi = 1 << steps
    lo = 0
    unit = upper / hi
    denominator = lcm(unit.denominator, *(x.denominator for x in r))
    springs = [int(x * denominator) for x in r]
    step = int(unit * denominator)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _positive(springs, mid * step, periodic):
            lo = mid
        else:
            hi = mid
    return scale * (bay.joint + lo*unit), scale * (bay.joint + hi*unit)


@dataclass(frozen=True)
class Certificate:
    inertia: tuple[int, int, int]
    critical_ratio: tuple[Q, Q]
    witness: Vector | None

    @property
    def stable(self) -> bool:
        return self.inertia[1:] == (0, 0)


def certify(bay: Bay, bays: int, tendon: Scalar, boundary: str = "pinned") -> Certificate:
    """Require positive definiteness. Either zero or negative modes block release."""
    mat, geo = stiffness(bay, bays, tendon, boundary)
    tangent = tuple(tuple(x+y for x, y in zip(m, g)) for m, g in zip(mat, geo))
    inertia, witness = sylvester(tangent)
    if witness is not None:
        alternating = tuple((-1)**i for i in range(len(tangent)))
        if energy(bay, bays, tendon, alternating, boundary) < 0:
            witness = alternating
        elif energy(bay, bays, tendon, witness, boundary) >= 0:
            raise ArithmeticError("negative direction failed energy check")
    return Certificate(inertia, critical_ratio(bay, bays, boundary), witness)


@dataclass(frozen=True)
class SpanCheck:
    """One through four bays, in order, under the same end condition."""
    spans: tuple[Certificate, ...]

    @property
    def stable(self) -> bool:
        return all(c.stable for c in self.spans)

    @property
    def odd_checks_miss_even(self) -> bool:
        one, two, three, four = self.spans
        return one.stable and three.stable and not (two.stable and four.stable)


def check_spans(bay: Bay, tendon: Scalar, boundary: str = "pinned") -> SpanCheck:
    return SpanCheck(tuple(certify(bay, n, tendon, boundary) for n in range(1, 5)))
