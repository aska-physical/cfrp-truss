/* Standalone verifier for the analytical anchor study. Units: N, mm, MPa. */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef __int128 I;
typedef struct { I n, d; } Q;

static void require(bool ok)
{
    if (!ok) {
        fputs("invalid certificate\n", stderr);
        exit(1);
    }
}

/* No signed wraparound, including while accumulating decimal digits. */
static bool add_ok(I a, I b, I *out) { return !__builtin_add_overflow(a, b, out); }
static bool sub_ok(I a, I b, I *out) { return !__builtin_sub_overflow(a, b, out); }
static bool mul_ok(I a, I b, I *out) { return !__builtin_mul_overflow(a, b, out); }

static I add(I a, I b) { I v; require(add_ok(a, b, &v)); return v; }
static I sub(I a, I b) { I v; require(sub_ok(a, b, &v)); return v; }
static I mul(I a, I b) { I v; require(mul_ok(a, b, &v)); return v; }
static I sq(I a) { return mul(a, a); }

static I exact_div(I a, I b)
{
    require(b > 0 && a % b == 0);
    return a / b;
}

static I gcd(I a, I b)
{
    require(a >= 0 && b > 0);
    while (b) {
        I r = a % b;
        a = b;
        b = r;
    }
    return a;
}

static Q reduced(I n, I d)
{
    I g = gcd(n, d);
    return (Q){n / g, d / g};
}

static I integer(FILE *f, int separator)
{
    int c = fgetc(f);
    bool negative = c == '-';
    if (negative) c = fgetc(f);
    if (c == '0') {
        require(!negative && fgetc(f) == separator);
        return 0;
    }
    require(c >= '1' && c <= '9');
    I v = 0;
    do {
        v = add(mul(v, 10), negative ? '0' - c : c - '0');
        c = fgetc(f);
    } while (c >= '0' && c <= '9');
    require(c == separator);
    return v;
}

static I next(FILE *f) { return integer(f, ' '); }
static void expect(FILE *f, I v) { require(next(f) == v); }
static void last(FILE *f, I v) { require(integer(f, '\n') == v); }

static void fraction(FILE *f, I n, I d)
{
    Q expected = reduced(n, d);
    expect(f, expected.n);
    expect(f, expected.d);
}

/* Check the discrete equilibrium equations directly on the witness.
   Boundary conditions are cumulative loads 0 and 1. Positive stiffness
   makes the interior tridiagonal system strictly diagonally dominant. */
static Q peak_share(FILE *f, int layout)
{
    static const int gaps[2][5] = {
        {220, 220, 220, 220, 220}, {100, 150, 200, 250, 400}
    };
    Q w[6];
    I common = 1;
    for (int i = 0; i < 6; ++i) {
        w[i].n = next(f);
        w[i].d = next(f);
        require(w[i].n > 0 && w[i].n < w[i].d && gcd(w[i].n, w[i].d) == 1);
        common = mul(common / gcd(common, w[i].d), w[i].d);
    }
    I row[6], remaining = common;
    for (int i = 0; i < 6; ++i)
        row[i] = mul(w[i].n, exact_div(common, w[i].d));
    for (int i = 0; i < 5; ++i) {
        remaining = sub(remaining, row[i]);
        require(remaining > 0);
        require(mul(4400, sub(row[i], row[i + 1])) == mul(gaps[layout][i], remaining));
    }
    require(remaining == row[5]);
    /* Positive remaining loads imply strictly decreasing row shares. */
    return w[0];
}

static bool tie(I h, Q w)
{
    I cap = exact_div(25 * 230 * 14, 5);
    return sq(mul(h, w.n)) <= mul(2, sq(mul(cap, w.d)));
}

static bool strut(I h, Q w)
{
    return mul(h, w.n) <= mul(24000, w.d);
}

static void anchors(FILE *f)
{
    for (int layout = 0; layout < 2; ++layout) {
        for (int j = 0; j < 5; ++j) {
            expect(f, 1);
            expect(f, layout);
            I h = next(f);
            require(h > 0);
            Q w = peak_share(f, layout);
            /* Pin both adjacent integers at each monotone threshold. */
            int edge = layout ? j - 1 : j;
            if (edge < 0 || edge == 4) {
                require(h == 107400);
            } else {
                I lo = sub(h, edge % 2), hi = add(lo, 1);
                if (edge < 2) require(tie(lo, w) && !tie(hi, w));
                else require(strut(lo, w) && !strut(hi, w));
            }
            Q uniform = {1, 6};
            bool t = tie(h, w), s = strut(h, w);
            expect(f, t);
            expect(f, s);
            expect(f, tie(h, uniform) && strut(h, uniform));
            last(f, t && s);
        }
    }
}

/* Compare Vs + sqrt(v) <= sqrt(c). Isolate sqrt(c) on squaring
   Vs <= sqrt(c) - sqrt(v) and retain both sign conditions. */
static bool shear_ok(I vs, I v, I c)
{
    I k = sub(add(c, v), sq(vs));
    return c >= v && k >= 0 && sq(k) >= mul(4, mul(c, v));
}

static void shear(FILE *f)
{
    static const int input[] = {3000, 3000, 4000, 4000, 5000, 5000};
    for (int i = 0; i < 6; ++i) {
        expect(f, 2);
        expect(f, input[i]);
        I vs = next(f);
        require(vs > 0);
        I e = input[i] < 4000 ? input[i] : 4000;
        expect(f, e);
        I leg = exact_div(mul(mul(50 * 195800, e), 480), 150 * 1000000);
        I v = mul(2, sq(leg)), c = mul(35, sq(exact_div(66 * 300 * 520, 100)));
        fraction(f, v, 1);
        fraction(f, mul(sq(17), v), sq(20));
        fraction(f, c, 1);
        if (i == 5) {
            require(vs == 610000);
        } else {
            I lo = sub(vs, (i == 0 || i == 2) ? 0 : 1);
            require(shear_ok(lo, v, c) && !shear_ok(add(lo, 1), v, c));
        }
        last(f, shear_ok(vs, v, c));
    }
}

static I power(I base, int n)
{
    I p = 1;
    for (int i = 0; i < n; ++i) p = mul(p, base);
    return p;
}

static Q scale(Q a, I n, I d)
{
    return reduced(mul(a.n, n), mul(a.d, d));
}

static Q plus(I n, Q a)
{
    return reduced(add(mul(n, a.d), a.n), a.d);
}

static void confinement(FILE *f)
{
    static const int layers[] = {1, 2, 4, 5, 6};
    /* K^20 = (4/3)^10 (11/4)^9. Positive powers preserve order. */
    I kn = mul(4, power(11, 9)), kd = power(3, 10);
    require(mul(power(20, 20), kd) < mul(kn, power(11, 20)));
    require(mul(power(31, 20), kd) > mul(kn, power(17, 20)));
    require(add(sq(300), sq(400)) == sq(500));
    for (int m = 1; m <= 2; ++m) {
        /* Clear the two area deductions over a common factor 12m. */
        I gross = mul(12 * m, exact_div(3 * 300 * 400 * 49, 50));
        I loss = add(mul(9, sq(400 - 2 * 25)), mul(16 * m, sq(300 - 2 * 25)));
        Q ae = reduced(sub(gross, loss), gross);
        Q ka = scale(ae, sq(300), sq(400));
        for (int i = 0; i < 5; ++i) {
            I n = layers[i];
            expect(f, 3);
            expect(f, m);
            expect(f, n);
            Q fl = reduced(mul(2 * 200000 * 11, n), 2 * 2000 * 500);
            fraction(f, fl.n, fl.d);
            fraction(f, ae.n, ae.d);
            fraction(f, ka.n, ka.d);
            Q slope = scale(ae, mul(24000, fl.n), mul(35, fl.d));
            Q lo = plus(3000, scale(slope, 20, 11));
            Q hi = plus(3000, scale(slope, 31, 17));
            fraction(f, lo.n, lo.d);
            fraction(f, hi.n, hi.d);
            bool pressure = mul(25, fl.n) >= mul(2 * 35, fl.d);
            bool strain = hi.n <= mul(10000, hi.d);
            require(strain || lo.n >= mul(10000, lo.d));
            expect(f, pressure);
            expect(f, strain);
            Q credit = {35, 1};
            if (pressure && strain)
                credit = plus(35, scale(ka, mul(19 * 33, fl.n), mul(20 * 10, fl.d)));
            expect(f, credit.n);
            last(f, credit.d);
        }
    }
}

static void sensing(FILE *f)
{
    static const int pairs[5][2] = {
        {124, 20}, {125, 20}, {126, 20}, {3200, 512}, {3200, 513}
    };
    for (int i = 0; i < 5; ++i) {
        I strain = pairs[i][0], noise = pairs[i][1];
        expect(f, 4);
        expect(f, strain);
        expect(f, noise);
        fraction(f, 4, 5);
        fraction(f, 6, 5);
        fraction(f, mul(4, strain), mul(5, noise));
        fraction(f, mul(6, strain), mul(5, noise));
        /* Verify minimal integer sensitivity at the lower gain endpoint. */
        I first = next(f), threshold = mul(25, noise);
        require(mul(4, sub(first, 1)) < threshold && threshold <= mul(4, first));
        last(f, strain >= first);
    }
}

static void verify(const char *path)
{
    FILE *f = fopen(path, "rb");
    require(f != NULL);
    anchors(f);
    shear(f);
    confinement(f);
    sensing(f);
    require(fgetc(f) == EOF && !ferror(f));
    require(fclose(f) == 0);
}

static void self_test(void)
{
    I half = (I)1 << 126;
    I hi = add(half, sub(half, 1)), lo = sub(-half, half);
    I out;
    require(!add_ok(hi, 1, &out));
    require(!sub_ok(lo, 1, &out));
    require(!mul_ok(lo, -1, &out));
    require(!mul_ok(half, 2, &out));
    require(mul(-half, 2) == lo && add(lo, hi) == -1);
    require(shear_ok(2, 9, 25));
    require(!shear_ok(2, 25, 9) && !shear_ok(9, 9, 25));
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--self-test") == 0) {
        self_test();
        return 0;
    }
    require(argc > 1);
    for (int i = 1; i < argc; ++i) verify(argv[i]);
    puts("verified per certificate: 10 anchor, 6 shear, 10 confinement, 5 sensing cases");
    return 0;
}
