# Exact truss and jacket bounds

At **107,400 N** of horizontal load, equal sharing predicts that all twelve
ties pass. With the same ties at a uniform pitch, shear lag overloads the
leading pair and its strut. Changing just the five gaps reverses both failures
in this elastic example.

**Scope.** These are four analytical checks in N, mm and MPa with fixed
illustrative inputs. No specimens were pulled, no jackets or stitch details
were qualified and no resistance data were collected. A valid file can contain
a failing case. Acceptance means the equations and flags agree. This study
cannot establish structural safety, compliance with a complete design guide
or field detectability.

## Replay

Run from this directory with Python 3 and a C11 compiler supporting signed
128-bit integers and checked arithmetic builtins.

```sh
sha256sum -c SHA256SUMS
python3 -I -B verify.py --generate | cmp - cert.txt
python3 -I -B verify.py cert.txt
gcc -std=c11 -O3 -Wall -Wextra -Werror verify.c -o /tmp/verify-anchor
/tmp/verify-anchor --self-test
/tmp/verify-anchor cert.txt
python3 -I -B test.py
```

The test compares three stdout replays in four isolated Python modes
and two optimized C builds, one with address and undefined-behavior
sanitizers. Mutants include fictitious equal row loads, a false sensing
guarantee and arithmetic overflow. Each rejection must have status 1
and the expected diagnostic. Trust in the local hashes requires a trusted
copy of the commit.

Both verifiers take one or more paths and return status 1 on rejection. Python
recomputes the unique canonical bytes before reading at most one extra byte.
C reads the witnesses directly and checks the equations with checked arithmetic.
The ordered 31 rows use ASCII decimal integers, single spaces and a final LF
on every row. In the schemas below, each `Q` denotes two consecutive fields
giving a reduced numerator and a positive denominator. Flags use 1 for true.

## 1. End anchorage

`1 layout H Q(w1) … Q(w6) tie_ok strut_ok equal_ok both_ok`

Use the [discrete shear-lag study](../volkersen-anchor-audit/) with a rigid
substrate, stiffness parameter 1/4 and a 1,100 mm zone. Let $w_i$ be each
row's share of the horizontal demand $H$. With residual chord fraction
$u_i=1-\sum_{j=1}^i w_j$ the compatibility relation is

$$4400(w_i-w_{i+1})=\Delta_i u_i,\qquad u_0=1,\quad u_6=0.$$

Python starts with the last two residuals proportional to 1 and 0, works
backwards and normalizes. C checks the positive shares, their sum and all
five equations. The interior matrix has diagonal $2+\Delta_i/4400$ and
off-diagonals $-1$, so strict diagonal dominance ensures uniqueness.
Since every intermediate residual is positive, the first row governs.

Each pin-jointed row has two axial ties inclined at 45° and a vertical
compression strut. The horizontal tie components add to $H w_i$ and the
strut balances the equal vertical resultant. Thus one tie carries
$P_i^2=(H w_i)^2/2$ and the strut carries $H w_i$. Assume a 25 mm effective
perimeter, 230 mm bond length and 2.8 MPa average resistance, giving a
pull-out bound of 16,100 N by the [average bond stress definition, §10.2](https://www.jsce.or.jp/committee/concrete/e/newsletter/newsletter01/recommendation/frp-bar/test.pdf#page=33).
The assumed strut bound is $1200\times20=24{,}000$ N. Both bounds must hold.
The equal-sharing control substitutes $1/6$ for every share.

| Layout and gaps (mm) | Peak share | Last H for ties (N) | Last H for struts (N) |
|---|---|---:|---:|
| 0, five gaps of 220 | 5891381/25262601 | 97634 | 102913 |
| 1, 100, 150, 200, 250, 400 | 136801801/646308293 | 107569 | 113385 |

Rows are ordered by layout then load. Each threshold and the next integer
are checked. Monotone force growth makes the first failing load minimal.
A higher tie tensile strength alone cannot move the pull-out threshold.
The interface must transfer the entire tie force through its bonded area.
Even an exact average-stress check leaves the local traction distribution
and fracture resistance unknown.

The axial tie idealization excludes pad friction, dowel bending and shear,
group breakout, creep, local bond slip and nodal failure. Those require
separate models and validation.

## 2. Shear ceiling

`2 available Vs effective Q(Vf²) Q((ψf Vf)²) Q(C²) ok`

Use the [beam example](../../verify.py) with the U-wrap factors from
[ACI 440.2R-17 Chapter 11 as summarized in Appendix A](https://doi.org/10.3390/app14198654).
Applying them to inclined stitches is an analogy. The 50 mm² is the
total effective shear area per spacing, independent of the end-anchor
pair. Assume the available strain already reflects bond and rupture limits,
including $0.75\varepsilon_{fu}$.
For microstrain input $a$, $e=\min(a,4000)$ and

$$V_f^2=2(50\cdot195800\cdot e\cdot10^{-6}\cdot480/150)^2,
\quad C^2=35(0.66\cdot300\cdot520)^2.$$

The factor 2 comes from squaring $\sin45°+\cos45°$. Nominal shear uses
$\psi_f V_f=0.85V_f$. The reinforcement ceiling checks **unreduced**
$V_s+V_f\le C$. Python requires $G=C^2-V_s^2-V_f^2\ge0$ and
$G^2\ge4V_s^2V_f^2$. C instead squares $V_s\le C-V_f$ with sign checks.
At 3,000 and 4,000 microstrain the last integer $V_s$ values are 476,206
and 431,901 N respectively. The rows check each and its successor, then
5,000 input with 431,902 and 610,000 N. No credit is authorized by a
failed ceiling, even if using the reduced contribution would appear to pass.

## 3. Rectangular confinement

`3 m n Q(fl) Q(area) Q(κa) Q(low) Q(high) pressure_ok strain_ok Q(credit)`

Follow [the confinement equations, Eqs. 14–21](https://doi.org/10.1007/s40091-019-0225-5)
for an axial confinement screen with $b=300$, $h=400$, corner radius 25,
steel ratio 1/50, $f'_c=35$,
$E_f=200000$, 0.5 mm per ply and $\varepsilon_{fe}=0.55(0.01)$.
The 0.55 strain efficiency is an assumed input.
Use nominal gross area $bh$ and the exact 500 mm diagonal. Lateral pressure is
$f_l=2E_fn(0.5)\varepsilon_{fe}/500=11n/5$.
For $m=1$ then $2$, check $n=1,2,4,5,6$ plies in order. The area ratio is

$$A=1-\frac{(3/4)350^2/m+(4/3)250^2}{3(300)(400)(49/50)},\quad
\kappa_a=A(3/4)^2.$$

Only $m=1$ represents the ordinary jacket. For $m=2$ assume perfect
intermediate restraint on each long face. Splitting a clear span $w$ into
$m$ bays changes the summed loss from $w^2$ to $m(w/m)^2=w^2/m$.
Halving the span quarters the loss per bay and halves it per face.
The restraint assumption needs testing.

For a peak unconfined strain of 0.002 the uncapped ultimate strain in
microstrain is $3000+24000 A(f_l/35)K$. Here
$K=\sqrt{h/b}(\varepsilon_{fe}/0.002)^{9/20}$. Integer powers verify

$$(20/11)^{20}<K^{20}=(4/3)^{10}(11/4)^9<(31/17)^{20}.$$

The two rational endpoints give the recorded open strain interval.
The [minimum pressure ratio of 0.08](https://pmc.ncbi.nlm.nih.gov/articles/PMC6432285/)
requires at least two plies. The upper strain limit of 10,000 microstrain
is first exceeded at six plies for one bay and five for two bays.
Both expressions increase with $n$. Only where both checks pass does this
screen record $35+0.95(3.3)\kappa_a f_l$. Otherwise it records 35, withholding
all gain. No post-limit stress curve or axial load capacity is inferred.

## 4. Strain readout

`4 strain noise Q(gmin) Q(gmax) Q(SNRmin) Q(SNRmax) first detectable`

Assume a linear [gauge factor](https://pmc.ncbi.nlm.nih.gov/articles/PMC11397957/)
$g=(\Delta R/R_0)/\varepsilon$ in $[4/5,6/5]$. For positive strain $x$ in
microstrain and a specified noise amplitude $N$ in ppm, the amplitude
ratio is $gx/N$. Its worst case reaches 5 at
$x=\lceil25N/4\rceil$ on the integer grid. At 20 ppm the checked strains
are 124, 125 and 126. At 3,200 microstrain, 512 ppm meets the threshold
and 513 fails the worst-case guarantee. These assumed bounds need gauge,
contact, temperature, drift and bandwidth calibration. They do not verify
the impedance spectrum or identify a physical debond.
