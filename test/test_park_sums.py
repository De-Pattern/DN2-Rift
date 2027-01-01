"""PARK's sum of a parked FM TONE voice's settings (the auditor's F73, F175, 2027-01-01): no single setting may move unseen, by a knob's half step or
more. The runner's `park` scene holds the assembled code to park_pairs.sums on all sixteen tracks."""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import park_pairs as PP  # noqa: E402

STEPS = (1, 0x40, 0x80, 0x100, 0x180, 0x200, 0x1000, 0x8000)


def before(t, v):
    """the sum until 0.62-t24: the plain sum only 8 bits up"""
    s, seed = v[:41], (v[41] | (v[42] << 16)) & PP.M
    if t % 2 == 0:
        p, w, last = (seed + s[0]) & PP.M, [(s[i] | (s[i + 1] << 16)) & PP.M for i in range(1, 41, 2)], 0
    else:
        p, w, last = seed, [(s[i] | (s[i + 1] << 16)) & PP.M for i in range(0, 40, 2)], (s[40] << 16) & PP.M
    for x in w:
        p = (p + x) & PP.M
    return (PP.sums(t, v) - p) & PP.M


def missed(f):
    rng, n, out = np.random.default_rng(175), 400, set()
    for t in (0, 1):
        v = [rng.integers(0, 65536, n, dtype=np.uint64) for _ in range(43)]
        h = f(t, v)
        for a in range(43):
            for d in STEPS:
                for sign in (1, -1):
                    u = list(v)
                    u[a] = (v[a].astype(np.int64) + sign * d).astype(np.uint64) & np.uint64(0xFFFF)
                    if (f(t, u) == h).any():
                        out.add((t, a + 25 if a < 41 else a, d))
    return out


def test_no_single_setting_moves_unseen():
    assert not missed(PP.sums)


def test_the_sum_before_missed_slot_51_or_50():
    got = missed(before)
    assert any(t == 0 and slot == 51 for t, slot, _d in got) and any(t == 1 and slot == 50 for t, slot, _d in got), got
