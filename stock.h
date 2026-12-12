#ifndef CFRP_STOCK_H
#define CFRP_STOCK_H

#include <stddef.h>
#include <stdint.h>

/* One stock SKU, integer ticks. Lengths, pitch and pack size are in
 * [1, 10^9], kerf and unit prices in [0, 10^9]. Up to 24 pieces after
 * splitting. All functions leave outputs untouched on negative returns
 * (-1 invalid input, -2 insufficient memory). */
enum { STOCK_MAX_PIECES = 24 };

struct stock_plan {
    int64_t bars, kerf_loss, offcut;
    int64_t bar_index[STOCK_MAX_PIECES];
};

/* Charge kerf only between pieces on the same bar. Each bar_index[i] is
 * zero-based in input order. Waste fraction = (kerf_loss + offcut) /
 * (bars * stock). Both calls return 0 on success. */
int cut_plan(int64_t stock, int64_t kerf, const int64_t *pieces, size_t n,
             struct stock_plan *plan);
int cut_stock(int64_t stock, int64_t kerf, const int64_t *pieces, size_t n,
              int64_t *bars);

/* Split each tendon at fixed pitch, then cut the remaining tail. Return 0
 * and write counts[3] in bar, splice coupler, wedge kit order. A kit
 * contains anchor_pack wedges, with two wedges needed per piece. */
int order_stock(int64_t stock, int64_t kerf, int64_t pitch, int64_t anchor_pack,
                const int64_t *lengths, size_t n, int64_t *counts);

/* Compare the two bounding orders of a closed tolerance box. prices[3]
 * follows the order above. Write the maximum cost difference to delta.
 * Return 1 for any count change (even at zero cost), 0 for invariant. */
int compare_stock(int64_t stock, int64_t kerf_min, int64_t kerf_max,
                  int64_t pitch, int64_t anchor_pack, const int64_t *low,
                  const int64_t *high, size_t n, const int64_t *prices,
                  int64_t *delta);

/* Same result as compare_stock. If spec_b is non-null, write the
 * lexicographically first corner with the upper counts (n lengths then
 * kerf) to a separate n + 1 element buffer. Pair it with low, kerf_min. */
int witness_stock(int64_t stock, int64_t kerf_min, int64_t kerf_max,
                  int64_t pitch, int64_t anchor_pack, const int64_t *low,
                  const int64_t *high, size_t n, const int64_t *prices,
                  int64_t *delta, int64_t *spec_b);

#endif
