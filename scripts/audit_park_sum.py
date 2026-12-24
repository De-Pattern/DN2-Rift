"""PARK's page sum (park.asm, wr_ps_word; 0.62-t15 `31775e6c`: rotated a bit before each word), report 70, 2026-12-24.

Pure arithmetic, no DSP: the sum as park.asm makes it for an even track (slot 25 alone first, then 20 words of two slots, the later slot the high
half), over random pages; two slots moved by +d and -d on one block (an exchange is that). Counts the pairs whose move leaves the sum standing, for
    plain   the sum before 31775e6c
    rot     31775e6c's
    both    the rotated sum plus the plain one shifted up 8 (one more add in the loop, a shift and an add after it)
    python3 scripts/audit_park_sum.py [trials]
"""
import random, sys
M = 0xFFFFFFFF
def sums(s):                                   # s[25..65]
    r = p = s[25]
    for i in range(20):
        w = s[26 + 2 * i] | (s[27 + 2 * i] << 16)
        r = (((r << 1) | (r >> 31)) + w) & M
        p = (p + w) & M
    return p, r, (r + (p << 8)) & M
T = int(sys.argv[1]) if len(sys.argv) > 1 else 40
rng = random.Random(70)
bad = {"plain": {}, "rot": {}, "both": {}}
for a in range(25, 66):
    for b in range(a + 1, 66):
        for _ in range(T):
            s = {k: rng.choice((0, 0x4000, 0x7F00, rng.randrange(0x8000), rng.randrange(128) << 8)) for k in range(25, 66)}
            d = rng.choice((0x100, 0x200, 0x1000, rng.randrange(1, 0x4000)))
            if s[a] + d > 0xFFFF or s[b] - d < 0:
                continue
            t = dict(s); t[a] += d; t[b] -= d
            for nm, x, y in zip(("plain", "rot", "both"), sums(s), sums(t)):
                if x == y:
                    bad[nm].setdefault((a, b), 0)
                    bad[nm][(a, b)] += 1
for nm, v in bad.items():
    print(f"{nm}: {len(v)} of {41 * 40 // 2} pairs can stand; e.g. {sorted(v.items())[:12]}")
print("rot, every pair:", sorted(bad["rot"].items()))
