"""PARK's page sum against ONE setting moving, and against two exchanged (report 99, 2026-12-31; answers DN2 mk2's handoff of 17:45 ET:
"one fine value of one slot can leave it standing (slot 49 on even tracks)").

Pure arithmetic, no DSP. The sum as scripts/gen_park_asm.py makes it at wip/v0.62-t23 c15fddc1, both parities, MASTER TUNE and the NOTE word
included (report 70's audit_park_sum.py had the page alone, an even track, and pairs only: it never moved one slot, which is how F132's fix
went out with this hole). Every slot, every move d of 1..65535 from every start that keeps the value in 16 bits is too many; so for each slot
and each of PAGES random pages, every d from a random start (the start drawn so v and v + d both fit).
    forms   f8      today's: turned + (plain << 8)
            f16     turned + (plain << 16)               (one constant changed)
            rot16   turned + (plain turned 16)           (two instructions more)
            f8+1    turned + (plain << 8) + plain        (one instruction more, no word; AUD_EXTRA=8,9,... for other shifts)
            two     the turned and the plain sum kept apart, either moving counts (DN2 mk2's d9139551; 16 words more)
    python3 scripts/audit_park_single.py [PAGES] [PAIR_TRIALS]
"""
import sys
import numpy as np
M = np.uint32(0xFFFFFFFF)
u = np.uint32
def rot1(x):
    return ((x << u(1)) | (x >> u(31))).astype(np.uint32)
EXTRA = [int(x) for x in __import__("os").environ.get("AUD_EXTRA", "8").split(",") if x]
NAMES = ["MT", "NOTE"] + list(range(25, 66))
def sums(v, odd):
    """v: dict name -> uint32 array (16-bit values). Returns plain, turned as park.asm has them before the last lines, and the last half word."""
    r1 = (v["MT"] | (v["NOTE"] << u(16))).astype(np.uint32)
    if odd:
        r5 = r1.copy()
        words = [(v[25 + 2 * i] | (v[26 + 2 * i] << u(16))).astype(np.uint32) for i in range(20)]
        last = (v[65] << u(16)).astype(np.uint32)
    else:
        r5 = (v[25] + rot1(r1)).astype(np.uint32)
        r1 = (r1 + v[25]).astype(np.uint32)
        words = [(v[26 + 2 * i] | (v[27 + 2 * i] << u(16))).astype(np.uint32) for i in range(20)]
        last = np.zeros_like(r1)
    for w in words:
        r5 = (rot1(r5) + w).astype(np.uint32)
        r1 = (r1 + w).astype(np.uint32)
    plain = (r1 + last).astype(np.uint32)
    return plain, r5, last
def forms(v, odd):
    p, r5, last = sums(v, odd)
    t = rot1(r5)
    f8 = (t + (p << u(8)) + last).astype(np.uint32)
    f16 = (t + (p << u(16)) + last).astype(np.uint32)
    r16 = (t + ((p << u(16)) | (p >> u(16))) + last).astype(np.uint32)
    tt = (t + last).astype(np.uint32)
    out = {"f8": (f8,), "f16": (f16,), "rot16": (r16,), "two": (tt, p)}
    for sh in EXTRA:                                         # turned + plain * (2^sh + 1): the plain sum once more, unshifted
        out[f"f{sh}+1"] = ((t + (p << u(sh)) + p).astype(np.uint32),)   # (an odd track's last half word is in the plain sum: not added again)
    return out
def same(a, b):
    out = np.ones(len(a[0]), bool)
    for x, y in zip(a, b):
        out &= (x == y)
    return out
def main():
    pages = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    ptr = int(sys.argv[2]) if len(sys.argv) > 2 else 200000
    rng = np.random.default_rng(99)
    D = np.arange(1, 65536, dtype=np.uint32)
    print("ONE slot moved by d (every d of 1..65535, %d random pages a slot); a row only where a form stands" % pages)
    tot = {}
    for odd in (0, 1):
        for nm in NAMES:
            hit = {}
            for _ in range(pages):
                edge = rng.integers(0, 3)                    # a third of the pages random, a third at the ends of 16 bits (carries), a third on whole knobs
                pick = (lambda: rng.integers(0, 65536)) if edge == 0 else (lambda: rng.choice((0, 0xFFFF, 0x8000, 0x7FFF, 0xFF00, 0x00FF))) if edge == 1 \
                    else (lambda: rng.integers(0, 128) << 8)
                base = {k: np.full(len(D), u(pick()), np.uint32) for k in NAMES}
                start = (rng.integers(0, 65536, len(D)).astype(np.uint32) % (u(65536) - D)).astype(np.uint32)
                a = dict(base); a[nm] = start
                b = dict(base); b[nm] = (start + D).astype(np.uint32)
                fa, fb = forms(a, odd), forms(b, odd)
                for f in fa:
                    s = same(fa[f], fb[f])
                    if s.any():
                        hit.setdefault(f, set()).update(int(x) for x in D[s])
            for f, ds in hit.items():
                tot[f] = tot.get(f, 0) + 1
                print(f"  {'odd ' if odd else 'even'} track, slot {nm}: {f} stands for d = {sorted(hex(x) for x in ds)[:8]}{' ...' if len(ds) > 8 else ''} ({len(ds)} values)")
    print("slots (of 86: 43 a parity) with a move that stands:", {f: tot.get(f, 0) for f in ["f8", "f16", "rot16", "two"] + [f"f{sh}+1" for sh in EXTRA]})
    print(f"\nTWO slots on one block, {ptr} random trials a kind and parity: (a) their values change places; (b) +d and -d; (c) +d and -e, free")
    for odd in (0, 1):
        for kind in "abc":
            base = {k: rng.integers(0, 65536, ptr).astype(np.uint32) for k in NAMES}
            for k in NAMES:                                   # half the trials on knob-like values (whole steps of 256)
                base[k][::2] &= u(0x7F00)
            ia = rng.integers(0, len(NAMES), ptr); ib = (ia + rng.integers(1, len(NAMES), ptr)) % len(NAMES)
            va = np.zeros(ptr, np.uint32); vb = np.zeros(ptr, np.uint32)
            for j, k in enumerate(NAMES):
                va[ia == j] = base[k][ia == j]; vb[ib == j] = base[k][ib == j]
            if kind == "a":
                na, nb = vb.copy(), va.copy()
            else:
                d = rng.integers(1, 65536, ptr).astype(np.int64)
                e = d if kind == "b" else rng.integers(1, 65536, ptr).astype(np.int64)
                na = va.astype(np.int64) + d; nb = vb.astype(np.int64) - e
                ok = (na <= 0xFFFF) & (nb >= 0)
                na = np.where(ok, na, va).astype(np.uint32); nb = np.where(ok, nb, vb).astype(np.uint32)
            moved = (na != va) | (nb != vb)
            new = {k: base[k].copy() for k in NAMES}
            for j, k in enumerate(NAMES):
                new[k][ia == j] = na[ia == j]; new[k][ib == j] = nb[ib == j]
            fa, fb = forms(base, odd), forms(new, odd)
            row = {}
            for f in fa:
                s = same(fa[f], fb[f]) & moved
                row[f] = int(s.sum())
                if s.any() and kind != "c":
                    ex = sorted({(str(NAMES[ia[i]]), str(NAMES[ib[i]])) for i in np.nonzero(s)[0]})[:6]
                    row[f + "_eg"] = ex
            print(f"  {'odd ' if odd else 'even'} ({kind}) of {int(moved.sum())} moved:", row)
if __name__ == "__main__":
    main()
