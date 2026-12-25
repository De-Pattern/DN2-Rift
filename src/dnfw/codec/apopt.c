/* The aPLib variant's packer with an optimal parse (Fresh Eyes 3, 2026-12-23): the stream codec/aplibpack.py writes and codec/aplib.py reads,
 * token for token the same grammar and the same limits (the window, the longest match), chosen by a forward dynamic program over every position
 * in place of greedy matching with one position of lookahead. aplibpack.py's own docstring: "the right answer in C and unreachable in Python".
 *
 * One core, no library calls, built two ways that give the same bytes (test/test_apopt.py):
 *   the host:              gcc -O2 -o apopt apopt.c                  apopt MAX_OFFSET MAX_MATCH DEPTH < content > stream
 *   the browser's patcher: scripts/gen_apopt_wasm.py -> apopt.wasm   (Pyodide has no C compiler)
 *
 * Each position keeps its K cheapest arrivals with different last offsets: a match at the last offset is written in 3 bits, not 13 or more. An arrival is
 * two words: cost << 3 | the arrival it came from; last offset << 12 | the length that led here (0: a literal). Offsets are under 2^20
 * and lengths at most 2,048 (codec.limits), costs under 2^29 bits. */
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;
#define BIAS 767u
#define FAR 3328u
#define K 6u
#define NICE 512u                       /* a match this long: only its whole length is tried */
#define NONE 0xFFFFFFFFu
#define HB 19

typedef struct { u32 c, w; } arr_t;
static const u8 *d;
static arr_t *A;

static u32 lg(u32 v) { return 31u - (u32)__builtin_clz(v); }
static u32 lcost(u32 off, u32 len)
{
    u32 base = len - 1u - (off > FAR);
    return base <= 3 ? 2 : 2 + 2 * lg(base - 2);
}
static u32 ocost(u32 off) { return 9 + 2 * lg((off + BIAS) >> 8); }

static void put(u32 at, u32 cost, u32 off, u32 fk, u32 len)
{
    arr_t *a = A + at * K;
    u32 w = K - 1, k;
    if (a[w].c != NONE && cost >= a[w].c >> 3)
        return;
    for (k = 0; k < K && a[k].c != NONE; k++)
        if (a[k].w >> 12 == off) {
            if (a[k].c >> 3 <= cost)
                return;
            w = k;
            break;
        }
    while (w > 0 && (a[w - 1].c == NONE || a[w - 1].c >> 3 > cost)) {
        a[w] = a[w - 1];
        w--;
    }
    a[w].c = cost << 3 | fk;
    a[w].w = off << 12 | len;
}

static u32 run(u32 a, u32 b, u32 cap)
{
    u32 k = 0;
    while (k + 8 <= cap) {
        u64 x, y;
        __builtin_memcpy(&x, d + a + k, 8);
        __builtin_memcpy(&y, d + b + k, 8);
        if (x != y)
            return k + ((u32)__builtin_ctzll(x ^ y) >> 3);              /* (little-endian: the host is asked, wasm is) */
        k += 8;
    }
    while (k < cap && d[a + k] == d[b + k])
        k++;
    return k;
}

static u8 *o;
static u32 on, tagp, tagb;
static void bit(u32 v)
{
    if (!tagb) { tagp = on; o[on++] = 0; tagb = 8; }
    if (v) o[tagp] |= (u8)(1u << (tagb - 1));
    tagb--;
}
static void gamma_(u32 v)
{
    for (u32 i = lg(v); i-- > 0;) { bit(v >> i & 1); bit(i == 0); }
}

/* the bytes WORK needs for N bytes of content; OUT needs 2 n + 64 */
u32 apopt_work(u32 n) { return (n + 1) * K * 8 + (n + 1) * 8 + (65536u + (1u << HB)) * 4; }

/* DATA[N] -> OUT; the stream's length, or 0 for limits this cannot hold */
u32 apopt_pack(const u8 *data, u32 n, u32 maxoff, u32 maxlen, u32 depth, u8 *out, void *work)
{
    if (!n || n > 1u << 23 || maxoff >= 1u << 20 || maxlen > 2048)
        return 0;
    d = data;
    A = (arr_t *)work;
    int *prev = (int *)(A + (n + 1) * K), *prev3 = prev + n + 1, *head = prev3 + n + 1, *head3 = head + 65536;
    for (u32 i = 0; i < (n + 1) * K; i++) A[i].c = NONE;
    for (u32 i = 0; i < 65536; i++) head[i] = -1;
    for (u32 i = 0; i < 1u << HB; i++) head3[i] = -1;
    A[0].c = 0;
    A[0].w = 1u << 12;
    for (u32 i = 0; i < n; i++) {
        const arr_t *a = A + i * K;
        u32 left = n - i < maxlen ? n - i : maxlen;
        for (u32 k = 0; k < K && a[k].c != NONE; k++) {
            u32 cost = a[k].c >> 3, off = a[k].w >> 12;
            put(i + 1, cost + 9, off, k, 0);
            if (off <= i && off <= maxoff) {
                u32 m = run(i - off, i, left), lo = off > FAR ? 3 : 2;
                for (u32 l = m >= NICE ? m : lo; l <= m; l++)
                    put(i + l, cost + 3 + lcost(off, l), off, k, l);
            }
        }
        if (i + 2 > n) continue;
        /* the nearest offset of each length, near and far apart (a far match counts its length one shorter) */
        u32 c0 = a[0].c >> 3, h2 = d[i] | (u32)d[i + 1] << 8, bn = 1, bf = 2, w = depth;
        int q = head[h2];
        while (q >= 0 && i - (u32)q <= FAR && i - (u32)q <= maxoff && w--) {                /* near: by 2 bytes */
            u32 off = i - (u32)q, m = run((u32)q, i, left);
            if (m > bn) {
                for (u32 l = m >= NICE ? m : bn + 1; l <= m; l++)
                    put(i + l, c0 + ocost(off) + lcost(off, l), off, 0, l);
                bn = m;
                if (m >= left) break;
            }
            q = prev[q];
        }
        prev[i] = head[h2];
        head[h2] = (int)i;
        if (i + 3 > n) continue;
        u32 h3 = ((h2 | (u32)d[i + 2] << 16) * 2654435761u) >> (32 - HB);
        q = head3[h3];
        w = depth;
        while (q >= 0 && i - (u32)q <= maxoff && w--) {                                     /* far: by 3 */
            u32 off = i - (u32)q;
            if (off > FAR) {
                u32 m = run((u32)q, i, left);
                if (m > bf) {
                    for (u32 l = m >= NICE ? m : bf + 1; l <= m; l++)
                        put(i + l, c0 + ocost(off) + lcost(off, l), off, 0, l);
                    bf = m;
                    if (m >= left) break;
                }
            }
            q = prev3[q];
        }
        prev3[i] = head3[h3];
        head3[h3] = (int)i;
    }
    /* back from the end (the way kept in prev, its work done), then out */
    u32 *way = (u32 *)prev, cn = 0, at = n, k = 0;
    while (at) {
        arr_t x = A[at * K + k];
        u32 len = x.w & 0xFFF;
        way[cn++] = x.w;
        k = x.c & 7;
        at -= len ? len : 1;
    }
    u32 last = 1, p = 0;
    o = out;
    on = tagp = tagb = 0;
    while (cn--) {
        u32 len = way[cn] & 0xFFF, off = way[cn] >> 12;
        if (!len) { bit(1); o[on++] = d[p++]; continue; }
        bit(0);
        if (off == last) gamma_(2);
        else { gamma_((off + BIAS) >> 8); o[on++] = (u8)(off + BIAS); last = off; }
        u32 base = len - 1 - (off > FAR);
        if (base <= 3) { bit(base >> 1); bit(base & 1); }
        else { bit(0); bit(0); gamma_(base - 2); }
        p += len;
    }
    bit(0);
    gamma_(0x1000002u);
    o[on++] = 0xFF;
    return on;
}

#ifndef __wasm__
#include <stdio.h>
#include <stdlib.h>
int main(int c, char **v)
{
    if (c != 4) return 2;
    u32 n = 0, cap = (1u << 23) + 1;
    size_t got;
    u8 *in = calloc(cap + 16, 1);
    if (!in) return 3;
    while (n < cap && (got = fread(in + n, 1, cap - n, stdin)) > 0) n += (u32)got;
    u8 *out = malloc((size_t)n * 2 + 64);
    void *work = malloc(apopt_work(n));
    if (!out || !work) return 3;
    u32 m = apopt_pack(in, n, (u32)atoi(v[1]), (u32)atoi(v[2]), (u32)atoi(v[3]), out, work);
    return m && fwrite(out, 1, m, stdout) == m ? 0 : 4;
}
#endif
