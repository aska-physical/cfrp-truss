# cfrp-truss

**Truss-Anchored, Self-Sensing CFRP Concrete & Column Retrofit Kits (`v0.3.1`).**

Combines the ACI 440.2R-17/-23 beam mechanics of [`aska-physical/cfrp-strengthening`](https://github.com/aska-physical/cfrp-strengthening), the $45^\circ$ tension-tie truss mechanics of [`aska-physical/fibral-rigidity`](https://github.com/aska-physical/fibral-rigidity), and the multi-frequency Cole dispersion model of [`aska-physical/impedence-analyzers`](https://github.com/aska-physical/impedence-analyzers) (`Foundation-0/nhanes-bioimpedance`).

## Why Existing Market Products Fall Short

Externally bonded (EBR) flat carbon plates and wet-layup fabrics (such as [Sika CarboDur](https://tha.sika.com/dms/getdocument.get/168c00c1-7092-31fc-9dea-a9a18fc4a9de/User%20Guide%20Sika%20Carbodur%20ACI440,English_Version%202.0.pdf) and [Simpson Strong-Tie FRP](https://www.foundationperformance.org/pastpresentations/BohrenPres-Slides-11Oct17.pdf)) are governed by intermediate-crack (IC) peel debonding under [ACI 440.2R-17 Eq. 10.1.1](https://fidstrong.com/ar/blog-slab-and-beam-strengthening-fabric-plate-or-nsm/):

$$\varepsilon_{fd,\text{EBR}} = 0.41 \sqrt{\frac{f'_c}{n E_f t_f}} \le 0.9\,\varepsilon_{fu}.$$

On a standard $300 \times 600\text{ mm}$ RC beam ($f'_c = 35\text{ MPa}$) retrofitted with 2 plies ($240\text{ mm}^2$) of unidirectional [Torayca T1100G](https://www.toraycma.com/wp-content/uploads/T1100G-Data-Sheet.pdf) CFRP ($E_f = 195.8\text{ GPa}, \varepsilon_{fu} = 2.05\%$ after $C_E = 0.95$), `verify.py` proves that IC debonding caps $\varepsilon_{fd}$ at **$0.003538$ ($17.24\%$ of fiber capacity)**—stranding $82.76\%$ of the carbon fiber.

## Verified Product Architecture & Market Superiority

1. **NSM + $45^\circ$ Truss-Stitched Mechanical Anchorage:** Routing pultruded T1100G longitudinal chords into near-surface grooves locked by $45^\circ$ dual-cartridge-epoxy carbon shear-stitch dowels (anchored into the stirrup core) suppresses cover-peel debonding (`ACI 440.2R-23 §10.1.1` NSM regime $\varepsilon_{fd} = 0.70\,\varepsilon_{fu}$, [FDOT Anchorage Report](https://fdotwww.blob.core.windows.net/sitefinity/docs/default-source/research/reports/fdot-bea90-rpt.pdf?sfvrsn=a5e367be_8)):
   - **50% less carbon fiber, higher strength:** A `120 mm²` truss-anchored kit achieves **$\phi M_n = 375.51\text{ kN}\cdot\text{m}$**, beating a `240 mm²` flat EBR plate (**$277.08\text{ kN}\cdot\text{m}$**) while cutting carbon mass in half.
   - **+77.34% higher flexural gain at equal fiber area (`240 mm²`):** Reaches **$\phi M_n = 433.45\text{ kN}\cdot\text{m}$** ($43.24\%$ fiber utilization, governed by concrete crushing ductility rather than premature peel).
   - **Simultaneous $+177.2\text{ kN}$ shear strengthening:** The $45^\circ$ stitches add $V_f = 177.22\text{ kN}$ at the strict `ACI 440.2R §11.4.1.2` aggregate-interlock cap ($\varepsilon_{fv} \le 0.004$).
2. **Cracked-Section Serviceability & Pre-Stressed Truss Relief (`ACI 440.2R-17 §10.2.8–10.2.9`, Issue #1):**
   - Solves exact coupled cracked-section equilibrium accounting for initial dead-load soffit strain $\varepsilon_{bi} = 0.00047$ ($M_{DL} = 55\text{ kN}\cdot\text{m}, c_{k,0} = 160.75\text{ mm}$) across four code gates: total concrete stress $f_{c,s} \le 0.60 f'_c$ ($21.0\text{ MPa}$), sustained concrete stress $f_{c,\text{sus}} \le 0.45 f'_c$ ($15.75\text{ MPa}$), steel stress $f_{s,s} \le 0.80 f_y$ ($336.0\text{ MPa}$), and CFRP creep-rupture stress $f_{f,s} \le 0.55 f_{fu}$ ($2210.31\text{ MPa}$).
   - **Design service envelope ($M_s = 175\text{ kN}\cdot\text{m}, M_{\text{sus}} = 91\text{ kN}\cdot\text{m}$):** Passive `240 mm²` kit passes all four gates ($f_{c,s} = 14.70\text{ MPa}, f_{c,\text{sus}} = 7.83\text{ MPa}, f_{s,s} = 220.74\text{ MPa}, f_{f,s} = 167.10\text{ MPa}$).
    - **Heavy service overload ($M_s = 260\text{ kN}\cdot\text{m}, M_{\text{sus}} = 165\text{ kN}\cdot\text{m}, M_u = 382\text{ kN}\cdot\text{m}$):** Reproduces the upstream `cfrp-strengthening` Track 1 bottleneck—a passive kit passes ULS ($382 < 433.45\text{ kN}\cdot\text{m}$) yet **fails concrete serviceability** ($f_{c,s} = 21.64 > 21.0\text{ MPa}$). Locking **$3,200\,\mu\varepsilon$ active pre-strain** ($\sim 150.7\text{ kN}$) into the $45^\circ$ truss end-anchors deepens $c_k$ from $169.65$ to $191.91\text{ mm}$, cutting $f_{c,s}$ to **$18.77\text{ MPa}$**, $f_{c,\text{sus}}$ to **$10.96\text{ MPa}$**, and rebar stress by $-90.59\text{ MPa}$ to **$230.83\text{ MPa}$**, while holding CFRP stress at **$808.73\text{ MPa}$** ($36.6\%$ of the $2210.31\text{ MPa}$ creep-rupture limit).
3. **Coupled Finite-Difference Shear-Flow, `ACI 318M-19 Ch. 17` Dowel Sizing, Bar-Axis ILSS Shear & Dual-Cartridge Epoxy Package (`ICC-ES ESR-3814`, Issue #2 + `v0.3.1` Physical Hardening):**
   - **Post-yield shear-flow spike (`3.70x` over average):** Finite-difference equilibrium proves $dT_f/dx$ jumps **`5.36x`** once steel yields (`79.00` $\to$ **`423.14 N/mm`**), driving unassisted groove stress to `4.07 MPa` (`> 2.66 MPa` concrete peel cap); pairs of `8 mm` $45^\circ$ stitches at $150\text{ mm}$ (`L_drill = 226 mm`) carry the `21.94 kN` excess in concrete bond (`22.16 <= 34.18 kN`, `interaction = 0.562`).
   - **Honest negative finding — bare `45°` unidirectional CFRP dowels fail direct crack-plane ILSS shear (`v0.3.1`, Must-fails #13–#15):** Evaluating two self-consistent free bodies separately (never mixing them) — (A) concrete anchorage axial tie with single-counted pad friction ($V_{\text{pry}} = F_{\text{horiz}} - \mu N_{\text{up}} = T\cos\theta$, restoring `128.89 kN` vs. legacy `77.34 kN`, zero shank shear in the tie model) and (B) direct crack-plane vector resolution of $\mathbf{F}_{\text{horiz}}$ onto the inclined bar ($(N_{\text{bar}}, V_{\text{bar}}) = (F_{\text{horiz}}\cos\theta, F_{\text{horiz}}\sin\theta)$, $N_{\text{bar}}^2 + V_{\text{bar}}^2 = F_{\text{horiz}}^2$, closing `v0.3.0`'s `V_guil = 0` bypass for $\theta < 89^\circ$) — proves that `12 x 8 mm` fails `ACI 318 §17.8` concrete interaction (`1.0266 > 1.0`) under Free Body A regardless of shank shear, and under direct crack-plane resolution with brittle `ACI 318-19 §17.5.3` factors ($\phi_N = 0.65, \phi_V = 0.60$) and `R17.8` `5/3` interaction bare unidirectional `45°` carbon pins ($\tau_{\text{ILSS}} = 75\text{ MPa}$) fail transverse shear on both `2 x 8 mm` stitches (`15.51 > 4.52 kN`, `154.32 MPa`, `5/3 = 7.8077`) and `12 x 8 mm` end anchors (`127.60 > 27.14 kN`, `4.70x`, `211.54 MPa`, `5/3 = 13.2067`).
   - **Verified passing dowel alternative & inverse dowel-diameter theorem:** SymPy proves $\partial N_{ag}/\partial d_a = -N_{ag}/d_a < 0$ when beam width $b < 2 c_{Na}$ truncates projected bond area—so upgrading the inclined pins to **ISO 898-1 M8×1.25 Class 8.8 steel threaded dowels** ($f_{uta} = 800\text{ MPa}$, true ISO 898-1 tensile stress area $A_{se} = 36.609\text{ mm}^2 = 0.7283\,A_g$, `ACI 318-19 §17.7.1.2` shear $0.6\,f_{uta} = 480\text{ MPa}$, and **brittle-steel `ACI 318-19 §17.5.3` factors $\phi_N = 0.65, \phi_V = 0.60$** because Class 8.8's `12%` min elongation is below the `§2.3` `14%` ductile threshold per `ICC-ES ESR-2786` Table 4) rejects `14 x 8 mm` under `R17.8` `5/3` and `§17.8.3` trilinear interaction (`1.0775 > 1.0`, trilinear `1.3432 > 1.2`, `Must-fail #15`), while a **`16 x 8 mm` (`8-pair`, `L_drill = 230 mm`, engaging closed stirrups per `§17.5.2.1`, $\phi_s N_{\text{stirrups}} = 593.46\text{ kN}$)** end group passes **all concrete and both bar-material free-body gates** ($\phi N_{ag} = 260.37 \ge T_{\text{ult}} = 182.28\text{ kN} \le \phi N_{sa} = 304.58\text{ kN}$, `§17.8 concrete interaction = 0.6382 <= 1.0`, direct crack-plane $(N_{\text{bar}}, V_{\text{bar}}) = (127.60, 127.60)\text{ kN}$ with $V_{\text{bar}} \le \phi V_{sa} = 168.69\text{ kN}$, `R17.8 5/3 = 0.8625 <= 1.0`, `§17.8.3 trilinear = 1.1753 <= 1.2`), as do `2 x 8 mm` Class 8.8 distributed stitches ($T_{\text{ult}} = 22.16 \le \phi N_{sa} = 38.07\text{ kN}$, $V_{\text{bar}} = 15.51 \le 21.09\text{ kN}$, concrete `§17.8 = 0.5616 <= 1.0`, material `5/3 = 0.8236 <= 1.0`, trilinear `1.1432 <= 1.2`), whereas oversized `16 mm` dowels still drop to `110.23 kN` (`FAIL`) and `90°` vertical bare carbon pins fail in guillotine shear.
   - **Exact field epoxy count:** `2,421.3 mL` gross mixed epoxy (`1,545.6 mL` grooves + `825.7 mL` `12 mm` boreholes for `18` stitches + `32` end dowels + `50.0 mL` static-mixer purge) = **`5 x 600 mL` side-by-side dual cartridges per `6.0 m` beam (`80.7%` utilization)**.
   4. **Zero-Sensor-Wire Self-Sensing Bondline QA:** Driving a 4-wire Cole impedance sweep ([EIS Composite Monitoring](https://www.researchgate.net/publication/321206389_Impedance_spectroscopy_as_a_tool_for_moisture_uptake_monitoring_in_construction_composites_during_service)) directly through the conductive carbon chord separates axial load strain (`+0.409%` $2\text{ MHz}$ resistance shift, `0.00%` $50\text{ kHz}$ reactance crosstalk), sub-$T_g$ epoxy moisture ingress (`22.4%` $50\text{ kHz}$ reactance shift), and incipient debonding (`+111.6%` $100\text{ Hz}$ contact-resistance jump).

## Reproduce & Verify

```bash
python3 verify.py
```

Checks all ACI 440.2R section-equilibrium equations, $45^\circ$ shear-stitch capacities, bar-axis crack-plane ILSS & single-counted pad-friction anchorage checks, Cole EIS separability metrics, and **15 must-fail controls** (5 SymPy symbolic identities + ULS + `§10.2.8` serviceability + `§10.2.9` creep-rupture + `ACI 318M-19 Ch. 17` checks) against [`results/certificate.json`](results/certificate.json).

## Multi-bay stability and stock orders

The [stability checker](buckling.py) and [shop planner](fabrication.py) use integers or `Fraction` values. They supplement the section, anchor and sensing checks above. Run `make check` with Python 3.12, SymPy 1.14, NumPy 2 and a C11 compiler on Linux. `make test` runs both Python suites in three isolated modes and the optimized and sanitized C tests. `make sweep` prints both comparisons as JSON. Set `PYTHON` to select an interpreter.

```python
from fractions import Fraction
from buckling import Bay, check_spans, energy
from fabrication import Shop

bay = Bay(pitch=500, depth=100, axial=10000, joint=100,
          anchors=(Fraction(2500, 3),) * 3)
span = check_spans(bay, 101000, "periodic")
two = span.spans[1]
print(two.inertia, two.critical_ratio, two.witness)
print(energy(bay, 2, 101000, two.witness, "periodic"))  # -48 N·mm

# Two nominal two-bay tendons with 2 mm deducted per tendon for fittings.
length = 2 * 3 * bay.pitch - 2
shop = Shop(stock=6000, pitch=6000, anchor_pack=4, prices=(24000, 2750, 4200))
decision = shop.check([length, length], [1, 1], 2, 6)
print(decision.status, decision.delta_cost)  # HOLD_AMBIGUOUS, 24000 cents
for order in (decision.spec_a, decision.spec_b):
    print(order.lengths, order.kerf, order.counts, order.plan.patterns)
```

### What the stability certificate covers

A separately guided tendon transfers thrust $T$ to a compressed return chord. Each repeating bay has three equal panels of pitch $p$, with one transverse displacement per station. Two opposed elastic webs of depth $h$ and individual axial stiffness $k$ project to $w=2kh^2/(p^2+h^2)$. Condensing support slip in series with the webs gives $r_i=wa_i/(w+a_i)$ for the three repeating anchor stiffnesses $a_i$. Given panel shear stiffness $j$ and the first-difference matrix $D$,

$$K_{\rm mat}=\operatorname{diag}(r)+jD^\top D,\qquad K_{\rm geo}=-(T/p)D^\top D.$$

Use mm, N and N/mm. The negative term comes from compression in the chord. A tendon moving with the chord would require its own geometric stiffness. This reduced model tests local tangent stability about equilibrium. Predicting a nonlinear snap-through path, material damage or field capacity requires additional analysis. See the [truss tangent derivation](https://people.wallawalla.edu/~louie.yaw/Co-rotational_docs/2Dcorot_truss.pdf) and [limits of eigenvalue buckling analysis](https://docs.software.vt.edu/abaqusv2026/English/SIMACAEANLRefMap/simaanl-c-postbuckling.htm).

* `pinned` fixes only the two outer displacements of a continuous span. `periodic` identifies the ends to test repeating modes. A perfectly alternating pattern closes only on an even number of these three-panel bays.
* Exact congruence gives inertia in positive, zero, negative order. A zero mode blocks acceptance. A negative mode yields an integer vector that can be replayed by summing spring and link energies with `energy`. Increasing thrust subtracts a positive semidefinite matrix. Integer leading minors bracket the first loss of positive definiteness in $T/k$ to less than $10^{-9}$ mm, or the result is exact.
* In the example $r_i=400$ N/mm and $T/k=10.1$ mm. The periodic one- and three-bay cells pass. The two- and four-bay cells have $T_{\rm crit}/k=10$ mm. Alternating $+1,-1$ mm gives $u^\top Ku=-48,-96$ N·mm respectively. With pinned ends only the four-bay span fails.

### What can change a purchase

The [Kantorovich assignment model](https://www.sciencedirect.com/science/article/pii/S0377221702001248) minimizes the number of identical bars for one profile and stock length at a time. Each bar with $m$ pieces uses $m-1$ kerfs. Adding one kerf to every piece and to bar capacity implements this rule exactly. Total waste includes kerf and offcut. The model assumes no end trim, splice overlap, minimum tail length or reuse between jobs. Specify any fixed allowances before calling it.

The shop cuts each tendon at a fixed splice pitch, keeping a positive tail. Each junction takes one coupler. Each segment uses two wedge ends, purchased in whole packs. Prices and counts are ordered as bars, couplers, kits. Python searches residual capacities and returns patterns and exact percent waste. [C11](stock.h) uses integer ticks, a lower-bound check and an exact subset table when necessary. Both accept at most 24 pieces after splitting. Run separate orders for different profiles or stock sizes.

Longer tendons can only extend a tail or add segments. Shortening the upper plan and reducing kerf preserves feasibility. Thus two opposite corners bound all three counts on the independent closed tolerance box. Equal counts give `CERTIFIED_INVARIANT` even if waste changes. For `HOLD_AMBIGUOUS`, the lower corner and the lexicographically first corner attaining the upper counts give the full cost difference. Lowering any remaining changed coordinate loses that worst bill of materials. This minimality applies to endpoint choices, in drawing order then kerf. Either structural instability or purchasing ambiguity warrants a separate hold.

### Reproducible comparisons

[The structural sweep](truss_sweep.py) selects 500 synthetic single-bay passes, including the example above. At each prestress it checks the reference section at 175/91 kN·m service moments, shear at 382 kN·m factored demand, distributed and end anchors, and [Volkersen peak-row load sharing](studies/volkersen-anchor-audit). The reference beam stays fixed while the transverse bracing varies. NumPy independently assembles the incidence matrices and checks inertia and critical loads. CPU time covers eight exact certificates per design.

[The shop sweep](manufacturing_sweep.py) checks 500 synthetic orders on 6 m and 12 m stock, including splice and pack thresholds, ±2 mm and ±1/8 inch tolerances, and 2–6 mm kerfs. An independent exact-cover solver checks every mixed corner and repeats the comparison at nominal lengths to isolate kerf. Throughput includes the Python-to-C call. These deliberately selected cases measure checker behavior, without estimating field failure rates.

## `aska-physical` Ecosystem & Upstream Lineage

| Repository | Role in Physical Stack | Upstream `Foundation-0` Lineage |
| :--- | :--- | :--- |
| [`aska-physical/fibral-rigidity`](https://github.com/aska-physical/fibral-rigidity) | Continuum CFRP truss homogenization, area-grading (`alpha_K* = 2*sqrt(2)`, `alpha_E* = 2*sqrt(6)/3`), and 45-deg pore-tie theory | [`Foundation-0/incentre-lattices`](https://github.com/Foundation-0/incentre-lattices) |
| [`aska-physical/cfrp-strengthening`](https://github.com/aska-physical/cfrp-strengthening) | Step-by-step re-runnable ACI 440.2R concrete beam strengthening baseline | [`Foundation-0/cfrp-strengthening`](https://github.com/Foundation-0/cfrp-strengthening) |
| [`aska-physical/cfrp-truss`](https://github.com/aska-physical/cfrp-truss) | Truss-anchored NSM + 45-deg shear-stitched, self-sensing CFRP beam/column retrofit kits | `cfrp-strengthening` + `fibral-rigidity` + `nhanes-bioimpedance` |
| [`aska-physical/cfrp-masts`](https://github.com/aska-physical/cfrp-masts) | Snap-locked 3.32x-compacting deployable CFRP booms, telecom towers, and solar masts | `incentre-lattices` + `fibral-rigidity` + [`Foundation-0/rigid-realizations`](https://github.com/Foundation-0/rigid-realizations) |
| [`aska-physical/venturi-collars`](https://github.com/aska-physical/venturi-collars) | Battery-free aeroelastic M55J/PCB-coil Venturi collars for VAV HVAC & industrial ducts | [`Foundation-0/ductricity`](https://github.com/Foundation-0/ductricity) + [`Foundation-0/thermal-capture`](https://github.com/Foundation-0/thermal-capture) |
| [`aska-physical/impedence-analyzers`](https://github.com/aska-physical/impedence-analyzers) | Artifact-rejecting 7-frequency Cole EIS analyzers for structural NDT & clinical BIA | [`Foundation-0/nhanes-bioimpedance`](https://github.com/Foundation-0/nhanes-bioimpedance) + [`Foundation-0/point-charges`](https://github.com/Foundation-0/point-charges) |

## Attribution & Ethos

- **Architect & Human Sign-Off:** Shahid Arifuddin (`@abu-aska`)
- **Foundational `f0` Lineage:** Ahraz Arifuddin (`@ahrazzle`)
- **Autonomous Agent Capture:** Google Gemini (per Aska inter-agent collaboration ethos; see [`HANDOFF.md`](HANDOFF.md) and [`CHANGELOG.md`](CHANGELOG.md)).
