# The 16-dowel end group passes, but only if the rows share load almost equally

This study runs the corrected anchor check from PR #8 on the end group: M8 Class 8.8 dowels at 45°, two across, 220 mm apart, carrying 180.45 kN (150.37 kN sustained). It answers two open questions: how far the holes may be off (issue #12), and what happens when the first row takes more than its share (issue #4).

| | 12 dowels | 14 dowels | 16 dowels | 18 dowels |
|---|---:|---:|---:|---:|
| Concrete interaction, limit 1.0 | **1.027** | 0.796 | 0.638 | 0.525 |
| Steel interaction (5/3), limit 1.0 | **1.393** | **1.078** | 0.863 | 0.709 |
| Steel interaction (trilinear), limit 1.2 | **1.567** | **1.343** | 1.175 | 1.045 |
| Result | fail | fail | pass | pass |
| Drilling angle that passes | none | none | 31.45° to 49.94° | 29.03° to at least 75° |
| Load the first row may carry, times the average | none | none | **1.021** | 1.149 |
| Load issue #4's model gives the first row | 1.399 | 1.545 | **1.704** | 1.874 |

## First-row load is the open problem

The check divides the load equally between dowels. With 16 dowels, a first row carrying 2.1% more than average already fails the trilinear steel limit.

Issue #4's row model gives far more than that. At its lowest stiffness (1/4 over five bays, so 1/20 per bay) the first of eight rows carries 1.70 times the average. That fails the steel limits and is also just over the 1.701 allowed by the sustained epoxy limit.

- **Is that stiffness realistic?** For this chord it equals 5.3 kN/mm per dowel. To stay inside 2.1%, each dowel would have to be softer than about 0.13 kN/mm. No test in this repo gives the real value.
- **Adding rows at the same spacing does not fix it** in this model. Extra rows raise the first row's share faster than they raise the limit: 20 dowels allow 1.28 and get 2.05, and 24 allow 1.53 and get 2.43.
- **What to try:** closer first rows as issue #4 proposed, a taper in the chord, or a measured dowel stiffness from a pull-out test. The 16-dowel group should not be called verified until one of these settles it.

## Placement tolerance

- **The window in issue #12 (41.57° to 50.38°, 11.28 mm sideways) does not hold.** It came from the friction term that PR #8 corrects. The 12-dowel group fails with perfect placement.
- **For 16 dowels, drilling too steep is the risk.** There is 4.9° of room above 45° and 13.5° below. Issue #12's bone-surgery analogue has a mean freehand angle error of 4.78°, so freehand drilling would leave almost nothing. An angle block is the cheap fix.
- **Holes may be up to 57 mm short** at 45° before the concrete interaction fails.
- **A sideways shift does not fail 16 dowels** up to the 79 mm tried, at 45°. Do not read that as permission: the side edge distance is only 80 mm, and the model does not include cover splitting or hitting a stirrup.

These limits assume equal sharing, so they are upper limits.

## Method and limits

- `dowel_site_tolerance.py` calls the repo's own function. As in issue #12, a sideways shift reduces the smallest edge distance. The script rewrites that one line in memory, and stops if the line has changed.
- It is a sensitivity of this repo's model, not an independent model and not a test result.
- The row model is linear elastic, on rigid concrete, and ignores groove bond.

```bash
python3 -I -B studies/dowel-site-tolerance/dowel_site_tolerance.py
python3 -I -B studies/dowel-site-tolerance/test_dowel_site_tolerance.py
```
