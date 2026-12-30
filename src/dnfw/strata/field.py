"""STRATA FIELD (the owner, 2026-12-30, by the site chat's prototype, mode 2): events among STRATA's partials. With EROD up, single partials wake, and with
COHE a woken one may be answered by its seeded partner; the root steps back. Block-rate work only: twelve envelopes and pitch kicks, no added sample work.
COHE here is the answering, not the phase coupling, so FIELD always plays by the partial (RING and BED off). float32 after every operation, as live.

Two generators: the voice's own (untouched) and this one, seeded at the note from the voice's seed. Against the prototype: three curves are cheap fits
(1 - (1-q)^2.4, u^1.6, the waits' logarithm as a quotient); test_strata_field holds them to it."""
from __future__ import annotations

import math

import numpy as np

from ..organ.live import F, exp2f, recip, xs32

N = 12
FS, BLOCK = 48000, 32
BDT = F(F(BLOCK) * F(F(1.0) / F(FS)))
SEED_XOR = 0x6D2B79F5
LOG2E = math.log2(math.e)
DEC = (0.19, 0.30, 0.035)                 # a group's envelope decay, s: BODY (j % 3 = 0), FRAGMENTS, AFTERIMAGE
ATT = (0.018, 0.030, 0.0028)
KDEC = (0.05, 0.12, 0.022)                # .. its pitch kick's
KICK = (0.03, 0.02, 0.16)                 # .. and the kick's depth, octaves
LOW = (0.02, 0.09, 0.004)                 # .. its resting level, and what an event adds
HIGH = (1.1, 1.0, 1.5)
SPAN = (150.0, 90.0, 26.0)                # .. how long an answer may wait, blocks
_e = lambda tau: F(math.exp(-(32 / 48000) / tau))            # noqa: E731
FALL = tuple(_e(DEC[j % 3] * (1.25 - 0.05 * j)) for j in range(N))       # (AFTERIMAGE's also by FLOW: block())
FALL_L2 = tuple(F(-(32 / 48000) / (DEC[j % 3] * (1.25 - 0.05 * j)) * LOG2E) for j in range(N))
RISE = tuple(F(1.0 - math.exp(-(32 / 48000) / ATT[j % 3])) for j in range(N))
FALL2 = _e(DEC[2])                        # AFTERIMAGE's group envelope
DROP = F(1.0 - math.exp(-(32 / 48000) / 0.006))
KFALL = tuple(_e(KDEC[j % 3]) for j in range(N))
WAIT = (1.2848, -0.918, 1.095)            # u (a + b u) / (c - u) for -ln(1 - 0.98 u), within 0.05
Z, ONE = F(0.0), F(1.0)


def clip01(x):
    return Z if x < Z else ONE if x > ONE else x


class Field:
    def __init__(self):
        self.note(0)

    def note(self, seed: int):
        self.r = [(seed ^ SEED_XOR) & 0xFFFFFFFF]
        self.en, self.next, self.d = ONE, F(2.0), Z
        self.ref = 0
        self.env, self.tg, self.kick = [Z] * N, [Z] * N, [Z] * N
        self.ge2, self.gt2 = Z, Z                    # AFTERIMAGE's group envelope: FRAGMENTS duck under it
        self.pd, self.ps, self.pj = [-1] * 3, [Z] * 3, [0] * 3
        self.hits = 0

    def u(self):
        self.r[0], v = xs32(self.r[0])
        return F(F(v >> 8) * F(1.0 / 16777216.0))

    @staticmethod
    def wait(u):
        return F(F(u * F(F(WAIT[0]) + F(F(WAIT[1]) * u))) * recip(F(F(WAIT[2]) - u)))

    def lift(self, j):
        """a partial's pitch kick, octaves (added to its log2 ratio)"""
        return F(F(self.d * self.kick[j]) * F(KICK[j % 3]))

    def hit(self, j, st, q, cpl, answer):
        g = j % 3
        self.hits += 1
        self.tg[j] = max(self.tg[j], st)
        if g == 2:
            self.gt2 = max(self.gt2, st)
        self.kick[j] = F(F(F(F(self.u() * F(1.4)) - F(0.4)) * st) * F(F(0.15) + F(F(0.85) * q["TURB"])))
        self.en = clip01(F(self.en - F(st * F(0.17 * 0.55 if answer else 0.17))))
        p = F(F(q["COHE"] * F(F(2.0) - q["COHE"])) * F(0.93))
        if self.u() < p and st > F(0.12):
            k = cpl[j] or 1
            h = k % 3
            u = self.u()
            curve = F(u * F(F(0.36) + F(F(0.64) * u)))
            d = 3 + int(F(F(curve * F(SPAN[h])) * F(F(0.45) + F(F(1.6) * q["SPRD"]))))
            if self.pd[h] < 0:
                self.pd[h], self.pj[h] = d, k
                self.ps[h] = F(st * F(F(0.62) + F(F(0.33) * q["COHE"])))
            else:
                self.pd[h] = min(self.pd[h], d)
                self.ps[h] = max(self.ps[h], F(st * F(0.7)))

    def block(self, q, setl, se, a0, cpl):
        """after the levels: the block's events, then the envelopes"""
        x = F(ONE - q["EROD"])
        t = F(ONE - F(F(x * x) * F(F(0.516) + F(F(0.484) * x))))
        self.d = F(self.d + F(F(t - self.d) * F(0.06)))
        on = t > Z
        if not on and self.d < F(1e-4):                 # EROD at 0 (and the way down over): STRATA as it is, and nothing to work out
            self.d = Z
            return
        act = ONE
        if setl < Z:
            act = F(ONE + F(F(setl * F(ONE - se)) * F(0.97)))
        elif setl > Z:
            act = F(F(ONE - F(F(setl * se) * F(0.9))) + F(F(setl * F(ONE - se)) * F(1.2)))
        rate = F(F(F(0.35) * exp2f(F(q["FLOW"] * F(7.2)))) * act)
        self.en = F(self.en + F(F(F(ONE - self.en) * BDT) * recip(F(F(1.5) - F(F(1.25) * q["FLOW"])))))
        if self.ref > 0:
            self.ref -= 1
        snap = list(self.pd)
        for h in range(3):
            if snap[h] > 0:
                self.pd[h] -= 1
            elif snap[h] == 0:
                self.pd[h] = -1
                s = F(clip01(self.ps[h]) * F(F(0.35) + F(F(0.65) * self.en)))
                if self.en > F(0.06) and on:
                    self.hit(self.pj[h], s, q, cpl, True)
        self.next = F(self.next - F(rate * BDT))
        if self.next <= Z:
            j = F(q["TURB"] * F(0.9))
            self.next = F(F(ONE - j) + F(j * self.wait(self.u())))
            if on and not self.ref and self.u() < F(F(0.25) + F(F(0.75) * self.en)):
                p = 1
                for _ in range(6):
                    p = 1 + int(F(self.u() * F(N - 1)))
                    if a0[p] > F(1e-4):
                        break
                self.hit(p, F(F(F(0.35) + F(F(0.65) * self.u())) * F(F(0.3) + F(F(0.7) * self.en))), q, cpl, False)
                self.ref = 3
        wide = recip(F(F(0.5) + F(F(1.6) * F(ONE - q["FLOW"]))))
        for j in range(1, N):
            fall = exp2f(F(FALL_L2[j] * wide)) if j % 3 == 2 else FALL[j]
            self.tg[j] = F(self.tg[j] * fall)
            gap = F(self.tg[j] - self.env[j])
            self.env[j] = F(self.env[j] + F(gap * (RISE[j] if gap > Z else DROP)))
            self.kick[j] = F(self.kick[j] * KFALL[j])
        self.gt2 = F(self.gt2 * FALL2)
        gap = F(self.gt2 - self.ge2)
        self.ge2 = F(self.ge2 + F(gap * (RISE[2] if gap > Z else DROP)))

    def shape(self, target, mass, log2k):
        """the partials' targets under the events (in place)"""
        d = self.d
        if d == Z:
            return
        dry = F(ONE - d)
        m85 = F((mass if mass > Z else Z) * F(0.85))
        duck = F(ONE - F(F(0.6) * self.ge2))
        most = Z
        for j in range(1, N):
            g, e = j % 3, self.env[j]
            most = max(most, e)
            low = F(F(LOW[g]) * duck) if g == 1 else F(LOW[g])
            a = F(target[j] * F(dry + F(d * F(low + F(F(HIGH[g]) * e)))))
            target[j] = F(a * F(ONE + F(d * F(exp2f(F(m85 * log2k[j])) - ONE))))
        target[0] = F(target[0] * F(ONE - F(d * F(F(0.9) + F(F(0.05) * most)))))
