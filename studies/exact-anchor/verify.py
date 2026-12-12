"""Recompute the canonical anchor, shear, confinement and sensing witnesses."""

from fractions import Fraction as Q
from math import ceil, isqrt
import sys


def pairs(*values):
    """Flatten exact rationals into lowest-term numerator, denominator pairs."""
    return tuple(k for x in values for k in (x.numerator, x.denominator))


def anchor_rows():
    # Rigid substrate. Normalize the residual chord force u only after
    # integrating backwards from the unloaded end (u[6] = 0).
    for layout, gaps in enumerate(((220,) * 5, (100, 150, 200, 250, 400))):
        u = [0] * 7
        u[5] = 1
        for i in range(5, 0, -1):
            u[i - 1] = (2 + Q(gaps[i - 1], 4400)) * u[i] - u[i + 1]
        w = [(u[i] - u[i + 1]) / u[0] for i in range(6)]
        if min(w) <= 0 or sum(w) != 1:
            raise ValueError("inconsistent row equilibrium")

        # Two 45-degree ties and one vertical strut per row. No friction.
        bond = 25 * 230 * Q(14, 5)
        strut = 1200 * 20
        peak = max(w)
        last_tie = isqrt((2 * bond**2) // peak**2)
        last_strut = strut // peak
        for load in sorted((last_tie, last_tie + 1, last_strut, last_strut + 1, 107400)):
            forces = [load * weight for weight in w]
            tie_ok = all(force**2 <= 2 * bond**2 for force in forces)
            strut_ok = max(forces) <= strut
            avg = Q(load, 6)
            equal_ok = avg**2 <= 2 * bond**2 and avg <= strut
            yield (1, layout, load, *pairs(*w), tie_ok, strut_ok, equal_ok, tie_ok and strut_ok)


def shear_rows():
    # Compare nominal steel + FRP against the reinforcement ceiling
    # BEFORE reducing the FRP contribution to nominal shear strength.
    ceiling_sq = (Q(66, 100) * 300 * 520) ** 2 * 35
    for available, steel in ((3000, 476206), (3000, 476207), (4000, 431901),
                             (4000, 431902), (5000, 431902), (5000, 610000)):
        effective = min(available, 4000)
        base = 50 * 195800 * Q(effective, 10**6) * 480 / 150
        frp_sq = 2 * base**2
        reduced_sq = Q(17, 20) ** 2 * frp_sq
        gap = ceiling_sq - steel**2 - frp_sq
        ok = gap >= 0 and gap**2 >= 4 * steel**2 * frp_sq
        yield (2, available, steel, effective, *pairs(frp_sq, reduced_sq, ceiling_sq), ok)


def confinement_rows():
    b, h, radius, rho = 300, 400, 25, Q(1, 50)
    diagonal = isqrt(b*b + h*h)
    effect = Q(55, 100) * Q(1, 100)
    concrete_peak = Q(2, 1000)
    # K = sqrt(h/b) * (effect/concrete_peak)^(9/20).
    low, high = Q(20, 11), Q(31, 17)
    k20 = Q(h, b)**10 * (effect / concrete_peak)**9
    if diagonal**2 != b*b + h*h or not low**20 < k20 < high**20:
        raise ValueError("unverified confinement constants")

    for bays in (1, 2):
        lost = Q(b, h) * (h - 2*radius)**2 / bays + Q(h, b) * (b - 2*radius)**2
        area = 1 - lost / (3 * b * h * (1 - rho))
        shape = area * Q(b, h)**2
        for plies in (1, 2, 4, 5, 6):
            pressure = 2 * 200000 * plies * Q(1, 2) * effect / diagonal
            lo, hi = (10**6 * concrete_peak * (Q(3, 2) + 12 * area * pressure / 35 * k)
                      for k in (low, high))
            if lo < 10000 < hi:
                raise ValueError("strain bound does not resolve threshold")
            pressure_ok = pressure / 35 >= Q(8, 100)
            strain_ok = hi <= 10000
            credit = Q(35)
            if pressure_ok and strain_ok:
                credit += Q(95, 100) * Q(33, 10) * shape * pressure
            yield (3, bays, plies, *pairs(pressure, area, shape, lo, hi),
                   pressure_ok, strain_ok, *pairs(credit))


def sensing_rows():
    # Gauge factor times microstrain is a relative signal in ppm.
    low, high = Q(4, 5), Q(6, 5)
    for strain, noise in ((124, 20), (125, 20), (126, 20), (3200, 512), (3200, 513)):
        snr_low, snr_high = low * strain / noise, high * strain / noise
        first = ceil(5 * noise / low)
        yield (4, strain, noise, *pairs(low, high, snr_low, snr_high), first, snr_low >= 5)


def certificate():
    # The canonical representation is unique. Comparing bounded bytes to this
    # reconstruction avoids converting any untrusted token to an integer.
    return "".join(" ".join(str(int(x)) for x in row) + "\n"
                   for rows in (anchor_rows, shear_rows, confinement_rows, sensing_rows)
                   for row in rows()).encode("ascii")


def main(args):
    expected = certificate()
    if args == ["--generate"]:
        sys.stdout.buffer.write(expected)
        return 0
    try:
        if not args:
            raise ValueError
        for path in args:
            with open(path, "rb") as stream:
                if stream.read(len(expected) + 1) != expected:
                    raise ValueError
    except (OSError, ValueError):
        print("invalid certificate", file=sys.stderr)
        return 1
    print("verified per certificate: 10 anchor, 6 shear, 10 confinement, 5 sensing cases")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
