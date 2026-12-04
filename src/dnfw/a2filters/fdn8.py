# SPDX-License-Identifier: AGPL-3.0-or-later
"""RIFT v0.45: the one leaf of w0ts's dnfw.fdn8.program (dn2-wishes, AGPL-3.0) the filter pass calls: exp2 (F0 = 2^F0,
the fraction by a polynomial, EXP2_C as dnfw.fdn8.ref's). Clobbers R0..R3, R12."""
from __future__ import annotations

from .dsl import Prog
from .models import EXP2_C


def _poly(p: Prog, d: int, t: int, c, tmp: int) -> None:
    p.fconst(d, c[-1])
    for k in range(len(c) - 2, -1, -1):
        p.fop(d, d, "*", t)
        p.fconst(tmp, c[k])
        p.fop(d, d, "+", tmp)


def _exp2(p: Prog) -> None:
    p.fconst(1, -100.0)
    p.fop(0, 0, "MAX", 1)
    p.trunc(1, 0)                                # n, toward 0
    p.iconst(2, 0)
    p.float_(2, 1, 2)

    def down():                                  # floor
        p.iconst(3, 1)
        p.iop(1, 1, "-", 3)
        p.fconst(3, 1.0)
        p.fop(2, 2, "-", 3)
    p.if_(2, "GT", 0, down)
    p.fop(2, 0, "-", 2)                          # the fraction
    _poly(p, 0, 2, EXP2_C, 3)
    p.iconst(12, 127)
    p.iop(1, 12, "+", 1)
    p.lsh(1, 1, 23)                              # 2^n
    p.fop(0, 0, "*", 1)


def exp2(p):
    p.call("exp2", lambda: _exp2(p))


def exp2_ref(x):
    """the reference (w0ts's dnfw.fdn8.ref.exp2): 2^x for -100 <= x <= 7, numpy float32, in exp2's order"""
    import math
    import struct
    import numpy as np
    F = np.float32
    x = max(F(x), F(-100.0))
    n = int(math.trunc(float(x)))
    if F(n) > x:
        n -= 1
    f = x - F(n)
    p = F(EXP2_C[-1])
    for k in range(len(EXP2_C) - 2, -1, -1):
        p = p * f
        p = p + F(EXP2_C[k])
    return p * F(struct.unpack("<f", struct.pack("<I", ((n + 127) << 23) & 0xFFFFFFFF))[0])
