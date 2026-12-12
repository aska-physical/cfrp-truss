#include "stock.h"

#include <stdlib.h>

enum { LIMIT = 1000000000 };

/* Upper bound by first fit decreasing. Among the i + 1 largest pieces,
 * at most floor(capacity / width[i]) fit on one bar. Meeting this bound
 * or the total length bound proves optimality without a subset table. */
static int first_fit(int64_t capacity, const int64_t *width, size_t n,
                     struct stock_plan *plan)
{
    size_t index[STOCK_MAX_PIECES];
    int64_t left[STOCK_MAX_PIECES];
    int64_t total = 0, lower = 1;
    for (size_t i = 0; i < n; ++i) {
        size_t j = i;
        while (j && width[index[j - 1]] < width[i]) {
            index[j] = index[j - 1];
            --j;
        }
        index[j] = i;
    }
    for (size_t i = 0; i < n; ++i) {
        int64_t x = width[index[i]];
        int64_t bound = 1 + (int64_t)i / (capacity / x);
        if (bound > lower)
            lower = bound;
        total += x;
        int64_t b = 0;
        while (b < plan->bars && left[b] < x)
            ++b;
        if (b == plan->bars)
            left[plan->bars++] = capacity;
        left[b] -= x;
        plan->bar_index[index[i]] = b;
    }
    return plan->bars == lower || plan->bars == 1 + (total - 1) / capacity;
}

/* Lay bars end to end. The next piece begins at the current offset or,
 * if it straddles a boundary, the start of the next bar. This transition
 * is nondecreasing in offset, so only the least offset per subset matters.
 * Any packing can be read bar by bar in some piece order. Placing those
 * pieces as early as possible cannot require more bars. */
static int64_t append(int64_t offset, int64_t x, int64_t capacity)
{
    int64_t left = capacity - offset % capacity;
    return offset + (x > left ? left : 0) + x;
}

static int optimal_plan(int64_t capacity, const int64_t *width, size_t n,
                        struct stock_plan *plan)
{
    if (first_fit(capacity, width, n, plan))
        return 0;

    uint64_t states = UINT64_C(1) << n;
    if (states > SIZE_MAX / sizeof(int64_t))
        return -2;
    int64_t *end = malloc((size_t)states * sizeof(*end));
    if (!end)
        return -2;
    end[0] = 0;
    for (size_t mask = 1; mask < states; ++mask) {
        int64_t best = INT64_MAX;
        for (size_t i = 0; i < n; ++i) {
            size_t bit = (size_t)1 << i;
            if (mask & bit) {
                int64_t next = append(end[mask ^ bit], width[i], capacity);
                if (next < best)
                    best = next;
            }
        }
        end[mask] = best;
    }

    size_t mask = (size_t)states - 1;
    plan->bars = 1 + (end[mask] - 1) / capacity;
    while (mask) {
        /* At least one predecessor attained the minimum. */
        for (size_t i = 0; i < n; ++i) {
            size_t bit = (size_t)1 << i;
            if ((mask & bit) && append(end[mask ^ bit], width[i], capacity) == end[mask]) {
                plan->bar_index[i] = (end[mask] - 1) / capacity;
                mask ^= bit;
                break;
            }
        }
    }
    free(end);
    return 0;
}

int cut_plan(int64_t stock, int64_t kerf, const int64_t *pieces, size_t n,
             struct stock_plan *plan)
{
    if (!pieces || !plan || !n || n > STOCK_MAX_PIECES ||
        stock < 1 || stock > LIMIT || kerf < 0 || kerf > LIMIT)
        return -1;

    /* Add a virtual trailing kerf to each bar and piece. The largest
     * offset is then 24 * (stock + kerf), well within int64_t. */
    int64_t width[STOCK_MAX_PIECES], used = 0;
    for (size_t i = 0; i < n; ++i) {
        if (pieces[i] < 1 || pieces[i] > stock)
            return -1;
        width[i] = pieces[i] + kerf;
        used += pieces[i];
    }
    struct stock_plan result = {0};
    int rc = optimal_plan(stock + kerf, width, n, &result);
    if (rc < 0)
        return rc;
    result.kerf_loss = ((int64_t)n - result.bars) * kerf;
    result.offcut = result.bars * stock - used - result.kerf_loss;
    *plan = result;
    return 0;
}

int cut_stock(int64_t stock, int64_t kerf, const int64_t *pieces, size_t n,
              int64_t *bars)
{
    if (!bars)
        return -1;
    struct stock_plan plan;
    int rc = cut_plan(stock, kerf, pieces, n, &plan);
    if (!rc)
        *bars = plan.bars;
    return rc;
}

int order_stock(int64_t stock, int64_t kerf, int64_t pitch, int64_t anchor_pack,
                const int64_t *lengths, size_t n, int64_t *counts)
{
    if (!lengths || !counts || !n || n > STOCK_MAX_PIECES ||
        pitch < 1 || pitch > stock || anchor_pack < 1 || anchor_pack > LIMIT)
        return -1;
    int64_t pieces[STOCK_MAX_PIECES];
    size_t m = 0;
    for (size_t i = 0; i < n; ++i) {
        int64_t remaining = lengths[i];
        if (remaining < 1 || remaining > LIMIT)
            return -1;
        while (remaining) {
            if (m == STOCK_MAX_PIECES)
                return -1;
            int64_t x = remaining > pitch ? pitch : remaining;
            pieces[m++] = x;
            remaining -= x;
        }
    }
    int rc = cut_stock(stock, kerf, pieces, m, counts);
    if (rc < 0)
        return rc;
    counts[1] = (int64_t)(m - n);
    counts[2] = 1 + (2 * (int64_t)m - 1) / anchor_pack;
    return 0;
}

int witness_stock(int64_t stock, int64_t kerf_min, int64_t kerf_max,
                  int64_t pitch, int64_t anchor_pack, const int64_t *low,
                  const int64_t *high, size_t n, const int64_t *prices,
                  int64_t *delta, int64_t *spec_b)
{
    if (!low || !high || !prices || !delta || !n || n > STOCK_MAX_PIECES ||
        kerf_min > kerf_max)
        return -1;
    for (size_t i = 0; i < n; ++i)
        if (low[i] > high[i])
            return -1;
    for (size_t i = 0; i < 3; ++i)
        if (prices[i] < 0 || prices[i] > LIMIT)
            return -1;

    /* At fixed pitch, longer tendons only extend a tail or add pieces.
     * Trimming a feasible upper plan gives a feasible lower plan. */
    int64_t a[3], b[3];
    int rc = order_stock(stock, kerf_min, pitch, anchor_pack, low, n, a);
    if (rc < 0)
        return rc;
    rc = order_stock(stock, kerf_max, pitch, anchor_pack, high, n, b);
    if (rc < 0)
        return rc;
    int changed = 0;
    int64_t cost = 0;
    for (size_t i = 0; i < 3; ++i) {
        changed |= a[i] != b[i];
        cost += (b[i] - a[i]) * prices[i];
    }
    if (spec_b) {
        int64_t corner[STOCK_MAX_PIECES + 1];
        for (size_t i = 0; i < n; ++i)
            corner[i] = changed ? high[i] : low[i];
        corner[n] = changed ? kerf_max : kerf_min;
        /* Lower each coordinate when possible. Monotonicity means
         * subsequent reductions cannot rescue a rejected reduction. */
        for (size_t i = 0; i <= n; ++i) {
            int64_t original = corner[i];
            corner[i] = i == n ? kerf_min : low[i];
            if (corner[i] == original)
                continue;
            int64_t trial[3];
            rc = order_stock(stock, corner[n], pitch, anchor_pack, corner, n, trial);
            if (rc < 0)
                return rc;
            if (trial[0] != b[0] || trial[1] != b[1] || trial[2] != b[2])
                corner[i] = original;
        }
        for (size_t i = 0; i <= n; ++i)
            spec_b[i] = corner[i];
    }
    *delta = cost;
    return changed;
}

int compare_stock(int64_t stock, int64_t kerf_min, int64_t kerf_max,
                  int64_t pitch, int64_t anchor_pack, const int64_t *low,
                  const int64_t *high, size_t n, const int64_t *prices,
                  int64_t *delta)
{
    return witness_stock(stock, kerf_min, kerf_max, pitch, anchor_pack, low,
                         high, n, prices, delta, NULL);
}
