#include "../stock.h"

#include <stdio.h>

#define CHECK(condition) do { \
    if (!(condition)) { \
        fprintf(stderr, "stock test failed at line %d: %s\n", __LINE__, #condition); \
        return 1; \
    } \
} while (0)

int main(void)
{
    struct stock_plan plan;
    /* First fit needs three bars. An optimal plan uses (11,3,3)
     * and (9,5,3) plus two ticks of kerf on each. */
    int64_t pieces[] = {11, 9, 5, 3, 3, 3};
    CHECK(cut_plan(19, 1, pieces, 6, &plan) == 0);
    CHECK(plan.bars == 2 && plan.kerf_loss == 4 && plan.offcut == 0);
    int64_t used[2] = {0};
    for (size_t i = 0; i < 6; ++i) {
        int64_t b = plan.bar_index[i];
        CHECK(b >= 0 && b < 2);
        used[b] += pieces[i] + 1;
    }
    CHECK(used[0] == 20 && used[1] == 20);

    int64_t pair[] = {2998, 2998};
    CHECK(cut_plan(6000, 4, pair, 2, &plan) == 0);
    CHECK(plan.bars == 1 && plan.kerf_loss == 4 && plan.offcut == 0);
    CHECK(cut_plan(6000, 5, pair, 2, &plan) == 0);
    CHECK(plan.bars == 2 && plan.kerf_loss == 0 && plan.offcut == 6004);
    CHECK(plan.bar_index[0] != plan.bar_index[1]);
    int64_t prices[] = {500, 90, 50}, counts[3], delta;
    CHECK(compare_stock(6000, 2, 4, 6000, 2, pair, pair, 2, prices, &delta) == 0);
    CHECK(delta == 0);
    CHECK(compare_stock(6000, 4, 5, 6000, 2, pair, pair, 2, prices, &delta) == 1);
    CHECK(delta == 500);
    int64_t larger[] = {2999, 2999}, witness[3];
    CHECK(witness_stock(6000, 4, 5, 6000, 2, pair, larger, 2, prices, &delta, witness) == 1);
    CHECK(witness[0] == 2998 && witness[1] == 2998 && witness[2] == 5 && delta == 500);
    CHECK(witness_stock(6000, 1, 2, 6000, 2, pair, larger, 2, prices, &delta, witness) == 0);
    CHECK(witness[0] == 2998 && witness[1] == 2998 && witness[2] == 1 && delta == 0);

    int64_t lo = 4000, hi = 4001;
    CHECK(order_stock(6000, 2, 4000, 2, &hi, 1, counts) == 0);
    CHECK(counts[0] == 1 && counts[1] == 1 && counts[2] == 2);
    CHECK(compare_stock(6000, 2, 2, 4000, 2, &lo, &hi, 1, prices, &delta) == 1);
    CHECK(delta == 140);
    CHECK(witness_stock(6000, 2, 3, 4000, 2, &lo, &hi, 1, prices, &delta, witness) == 1);
    CHECK(witness[0] == hi && witness[1] == 2 && delta == 140);
    prices[1] = prices[2] = 0;
    CHECK(compare_stock(6000, 2, 2, 4000, 2, &lo, &hi, 1, prices, &delta) == 1);
    CHECK(delta == 0);

    int64_t many[STOCK_MAX_PIECES];
    for (size_t i = 0; i < STOCK_MAX_PIECES; ++i)
        many[i] = 1000000000;
    CHECK(cut_plan(1000000000, 1000000000, many, STOCK_MAX_PIECES, &plan) == 0);
    CHECK(plan.bars == STOCK_MAX_PIECES && plan.offcut == 0 && plan.kerf_loss == 0);
    CHECK(cut_plan(6000, INT64_MAX, pair, 2, &plan) < 0);
    CHECK(cut_plan(6000, 1, NULL, 1, &plan) < 0);
    CHECK(cut_plan(6000, 1, pair, SIZE_MAX, &plan) < 0);
    CHECK(cut_stock(100, 1, pair, 2, &delta) < 0);
    CHECK(cut_stock(6000, 1, pair, 2, NULL) < 0);
    CHECK(order_stock(6000, 2, 1, 1, many, 1, counts) < 0);
    CHECK(order_stock(6000, 2, 0, 1, pair, 2, counts) < 0);
    CHECK(order_stock(6000, 2, 1, 0, pair, 2, counts) < 0);
    CHECK(compare_stock(6000, 2, 2, 4000, 2, &hi, &lo, 1, prices, &delta) < 0);
    CHECK(compare_stock(6000, 4, 2, 4000, 2, &lo, &hi, 1, prices, &delta) < 0);
    prices[1] = INT64_MAX;
    CHECK(compare_stock(6000, 2, 2, 4000, 2, &lo, &hi, 1, prices, &delta) < 0);
    hi = INT64_MAX;
    prices[1] = 90;
    CHECK(compare_stock(6000, 2, 2, 4000, 2, &lo, &hi, 1, prices, &delta) < 0);
    CHECK(delta == 0);
    puts("C11 stock checks passed");
    return 0;
}
