/* REVIEW-v0.62-t17, B5: pools.c fx_add as it stands (cut out by awk, see the report), on the host against a map of sectors.
 * gcc -fsanitize=address,undefined; arguments: seed, entries, longest entry in bytes. The pool here is 96 MB, a round figure, not the unit's. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned int u32; typedef unsigned char u8;
#define D_
#ifndef FX_MAX
#define FX_MAX 448u
#endif
static u32 FXLO[FX_MAX + 4], FXHI[FX_MAX + 4];
static u32 fx_n = 0;
static void fx_add(u32 lo, u32 hi)
{
    u32 i = 0;
    while (i < fx_n && FXHI[i] < lo)
        i++;
    if (i < fx_n && FXLO[i] <= hi) {            /* meets the i-th (and maybe the ones after it) */
        if (lo < FXLO[i])
            FXLO[i] = lo;
        if (hi > FXHI[i])
            FXHI[i] = hi;
        u32 j = i + 1;
        while (j < fx_n && FXLO[j] <= FXHI[i]) {
            if (FXHI[j] > FXHI[i])
                FXHI[i] = FXHI[j];
            j++;
        }
        u32 d = j - i - 1u;
        if (d)
            for (u32 k = j; k < fx_n; k++) {
                FXLO[(k - d)] = FXLO[k];
                FXHI[(k - d)] = FXHI[k];
            }
        fx_n -= d;
        return;
    }
    if (fx_n == FX_MAX) {                       /* full: the least gap closed, then again (one fewer) */
        u32 b = 1, bg = 0xFFFFFFFFu;
        for (u32 k = 1; k < fx_n; k++) {
            u32 g = FXLO[k] - FXHI[(k - 1)];
            if (g < bg) {
                bg = g;
                b = k;
            }
        }
        FXHI[(b - 1)] = FXHI[b];
        for (u32 k = b + 1; k < fx_n; k++) {
            FXLO[(k - 1)] = FXLO[k];
            FXHI[(k - 1)] = FXHI[k];
        }
        fx_n--;
        fx_add(lo, hi);
        return;
    }
    for (u32 k = fx_n; k > i; k--) {
        FXLO[k] = FXLO[(k - 1)];
        FXHI[k] = FXHI[(k - 1)];
    }
    FXLO[i] = lo;
    FXHI[i] = hi;
    fx_n++;
}
#define POOLB (96u << 20)
static u8 *cover;   /* one bit per 512 B */
int main(int argc, char **argv)
{
    unsigned seed = argc > 1 ? atoi(argv[1]) : 1; int n = argc > 2 ? atoi(argv[2]) : 3000; u32 maxlen = argc > 3 ? atoi(argv[3]) : 200000;
    srand(seed);
    u32 secs = POOLB / 512; cover = calloc(secs, 1);
    for (int k = 0; k < n; k++) {
        u32 lo = ((u32)rand() * 977u + (u32)rand()) % (POOLB - maxlen - 1024), len = 1 + (u32)rand() % maxlen;
        u32 a = lo & ~511u, b = (lo + len + 511u) & ~511u;
        fx_add(a, b);
        for (u32 s = a / 512; s < b / 512; s++) cover[s] = 1;
        if (fx_n > FX_MAX) { printf("FAIL: fx_n %u over FX_MAX\n", fx_n); return 1; }
    }
    /* sorted, apart, and every covered sector inside an extent */
    for (u32 k = 0; k < fx_n; k++) {
        if (FXLO[k] >= FXHI[k]) { printf("FAIL: empty extent %u\n", k); return 1; }
        if (k && FXLO[k] <= FXHI[k - 1]) { printf("FAIL: order/touch at %u: %u..%u after ..%u\n", k, FXLO[k], FXHI[k], FXHI[k-1]); return 1; }
    }
    u32 miss = 0, extra = 0, k = 0;
    for (u32 s = 0; s < secs; s++) {
        while (k < fx_n && FXHI[k] <= s * 512) k++;
        int in = k < fx_n && FXLO[k] <= s * 512;
        if (cover[s] && !in) miss++;
        if (!cover[s] && in) extra++;
    }
    printf("seed %u n %d maxlen %u: extents %u, sectors missed %u, kept beyond what was named %u (%.1f MB)\n", seed, n, maxlen, fx_n, miss, extra, extra * 512.0 / 1048576);
    return miss != 0;
}
