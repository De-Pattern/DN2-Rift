"""The owner's two-day order, item 3 (2026-12-23): the two reads of every slot's block a block, the quiet meter (perc.program)
and the blown-output check (fascia.program), answer as the loops they replace on every block: loud, quiet, at each limit,
one odd sample at each place, and (the check) infinities and NaNs."""

import random
import struct

from dnfw.fascia import program as FP
from dnfw.perc import dsl
from dnfw.perc import program as PP

BUF = 0x260000


def f(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def blocks(level: float, odd: tuple[int, ...]):
    rng = random.Random(7)
    lv = f(level)
    for w in (0, 0x80000000, lv - 1, lv, lv + 1, (lv - 1) | 0x80000000, lv | 0x80000000, f(1.0), f(-3.0), *odd):
        yield [w] * 32
        for k in range(32):
            b = [f(rng.uniform(-0.9, 0.9) * level) for _ in range(32)]
            b[k] = w
            yield b
    for _ in range(300):
        s = level * 2.0 ** rng.uniform(-3, 3)
        yield [f(rng.uniform(-s, s)) for _ in range(32)]


def words(b):
    return {BUF + 4 * k: w for k, w in enumerate(b)}


def mem_of(b):
    m = dsl.Mem()
    for a, w in words(b).items():
        m.put(a, w)
    return m


def test_quiet_leaf_answers_as_the_peak():
    seen = set()
    for b in blocks(PP.MNM_QUIET_LEVEL, ()):
        p = dsl.Prog("run", mem_of(b))
        p.iconst(0, BUF)
        PP._quiet_leaf(p)
        want = max(abs(struct.unpack("<f", struct.pack("<I", w))[0]) for w in b) < PP.MNM_QUIET_LEVEL
        assert p.r[6] == int(want)
        seen.add(want)
    assert seen == {True, False}


def test_scan_by_4_does_as_the_scan_it_replaces(monkeypatch):
    """the whole of _sanitize_slot, both ways: the same words written (the block, the last type, the counts)"""
    L = FP.layout()
    seen = set()
    for b in blocks(64.0, (0x7F800000, 0xFF800000, 0x7FC00000, 0xFFFFFFFF, 0x7F800001)):
        out = []
        for by4 in (False, True):
            monkeypatch.setattr(FP, "SCAN_BY_4", by4)
            m = mem_of(b)
            m.put(L.order_i, 3)
            m.put(PP.BUFFERS + 12, BUF)
            FP._sanitize_slot(dsl.Prog("run", m), L)
            out.append(dict(m.w))
        assert out[0] == out[1]
        seen.add(m.get(BUF + 124) == 0 and m.get(BUF) == 0 and any(b))
    assert seen == {True, False}
