"""SILT 2 as the DSP runs it: the model's own code (model.Voice) on float32 and the SHARC's primitives, one rounding an operation. The DSP
code (program.py) equals this bit for bit."""
from __future__ import annotations

import math

import numpy as np

from ..fascia import live as L1
from ..fascia2 import live as L2
from ..organ import live as LO
from . import model as M

F = np.float32


class Dsp:
    f, unit = F, float(F(1.0 / float(L2.SOFT_C[0])))         # soft's slope at 0 is 0.955: a loop through it would lose 4.5 % a round
    soft, sqrt, exp2, recip, flq = map(staticmethod, (L2.soft, L1.sqrt, L1.exp2, L1.recip, L2.flq))
    tan = staticmethod(lambda x: L1.sinp(x) * L1.recip(L1.cosp(x)))      # (0 to 1.1)
    floor = staticmethod(LO.floorf)
    sint = staticmethod(L1.sin_t)

    @staticmethod
    def recip2(x):
        r = np.uint32(0x7EF311C7 - int(np.float32(x).view(np.uint32))).view(F)
        for _ in range(2):
            r = r * (F(2.0) - F(x) * r)
        return r

    @staticmethod
    def rot(r, x):
        """by the half-angle's polynomials: the sine table's error shortens a mode's ring"""
        h = x * math.pi
        s, c = L1.sinp(h), L1.cosp(h)
        return r * (1.0 - 2.0 * s * s), r * (2.0 * s * c)


class Kept:
    """every number an object keeps is a float32, as a word is"""

    def __setattr__(self, n, v):
        object.__setattr__(self, n, F(v) if type(v) is float else v)


class Line(Kept, M.Line):
    pass


class Player(Kept, M.Player):
    pass


class Wander(Kept, M.Wander):
    def step(self, k, rng):                                 # (one routine: its rate arrives in a word)
        return super().step(F(k), rng)


class Mode(Kept, M.Mode):
    pass


class Voice(Kept, M.Voice):
    A, Line, Player, Wander, Mode = Dsp, Line, Player, Wander, Mode


def render(p, notes, secs, **kw):
    return np.array(M.render(p, notes, secs, voice=Voice, **kw), dtype=F)
