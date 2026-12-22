"""JUNCTION CYMBAL 2, the reference: float32, a block at a time, the operations the DSP makes in their order (docs/fascia2/CYMBAL.md;
cymbal2.py is the first design model). Bit for bit the DSP's.

A hit reads the knobs. Six square oscillators are integer phases (a square is the sign bit, a pair's ring the XOR of two); CHAOS's Schmitt trigger
picks one of two sets of increments; three passes over the block's 32 samples: the oscillators, the stick with the two band-passes, the diode and the output.
"""
from __future__ import annotations

import numpy as np

from ..fascia2.live import soft
from .live import F, SUB, _q, exp2f, sin_turns, xs_bi

FS = 48000.0
N = 6
TIGHT = (1.0, 1.4848, 1.6164, 1.9242, 2.4697, 3.0505)     # an 808's six
WIDE = (1.0, 1.73, 2.41, 3.17, 4.43, 5.97)                  # a gong's
L2 = tuple(F(np.log2(x)) for x in TIGHT), tuple(F(np.log2(x)) for x in WIDE)
BASE_L2 = F(np.log2(330.0 * 2.0 ** 32 / FS))               # note 60's increment, a log
INC_TOP = F(1.9e9)                                         # under half a turn a sample, SHIM's and CHAOS's shares over it
SHIM_INC, SHIM_K = F(0.7 * SUB / FS), F(0.004)
CHAOS_K, TH = F(0.02), F(0.3)
STICK = 160                                                # samples: 3.3 ms
STICK_K = F(1.0 / STICK)
PH0 = (0x00000000, 0x5A3C1E70, 0x2F81B6D4, 0x91E4D35B, 0x6B09F2A8, 0xC4D7A913)
PROBE_OWN = F(127.0 / 100.0)                               # PROBE 100 is the cymbal's own place, the two bands' sum
REST = F(2.5e-4)
PLUNK_IN = F(0.09)                                         # its level into that band (a Q near 30)
G1, C0 = F(2.0 / N), F(1.0)                                  # (the shares' sum x 3 / 2 is 1 whatever WARP)
DC_K, OUT_G, OUT_IN = F(0.002), F(0.6), F(1.5)


class Hit:
    """a hit's words from the knobs (JUNCTION's 32, in its order), the note and the velocity"""

    def __init__(self, kn, note, vel):
        one, vel = F(1.0), F(vel)
        tune, dec = F(kn[1]), _q(kn[3])
        tin, shim, span, ring = (_q(kn[4 + j]) for j in range(4))
        chaos, ind, cap, warp, coup, diod, leak, probe = (_q(kn[8 + j]) for j in range(8))
        qnty, morph = _q(kn[16]), _q(kn[20])
        p = F(F(F(F(note) - F(60.0)) + F(tune - F(64.0))) * F(1.0 / 12.0))
        base = F(BASE_L2 + p)
        self.inc = []
        for a, b in zip(*L2):
            self.inc.append(min(exp2f(F(base + F(a + F(span * F(b - a))))), INC_TOP))
        self.shim = F(shim * SHIM_K)
        self.ch = F(chaos * CHAOS_K)
        self.g3 = F(warp * F(2.0 / N))                              # (a square is 1 less twice its sign bit)
        self.g2 = F(F(2.0 / N) - self.g3)
        lc = F(F(F(F(0.5) - ind) * F(2.0)) + F(F(F(0.5) - cap) * F(1.2)))
        fc = exp2f(F(lc + F(np.log2(2500.0 / (2.0 * FS)))))        # (as a half turn's share: f = 2 sin(pi fc / FS))
        fh = F(F(fc * F(4800.0 / 2500.0)) * F(one + F(F(0.6) * tin)))
        self.f_lo = F(F(2.0) * sin_turns(min(fc, F(0.1))))
        self.f_hi = F(F(2.0) * sin_turns(min(fh, F(0.1))))
        r2 = F(ring * ring)
        damp = F(F(1.0 / 1.5) * exp2f(F(F(-2.9) * r2)))             # 1 / Q: 1.5 to 11
        self.a_lo = F(1.0)
        if kn[7] > 96:                                             # the plunk: the low band rings at the note itself
            damp = F(damp * F(0.3))
            self.a_lo = PLUNK_IN
            self.f_lo = F(F(2.0) * sin_turns(min(F(exp2f(base) * F(2.0 ** -33)), F(0.1))))
        self.q_hi = damp
        self.q_lo = F(damp * F(one - F(F(0.33) * cap)))
        self.tin = F(F(0.15) + F(F(0.7) * tin))
        self.coup = coup
        self.dp, self.dn = F(diod * F(2.0)), F(diod * F(-0.3))
        t = F(F(F(1.0) - F(F(0.4) * qnty)) + F(F(F(0.4) * qnty) * vel))
        rate = exp2f(F(F(4.0) - F(F(5.0) * dec)))                   # 1 / seconds to -60 dB: 0.06 to 2 s
        rate = F(rate * F(F(2.0) - t))
        self.k_lo = exp2f(F(rate * F(-9.966 / FS)))
        self.k_hi = exp2f(F(F(rate * F(F(3.0) - F(F(2.0) * leak))) * F(-9.966 / FS)))      # LEAK 127: the highs as long as the lows
        self.vel = vel
        self.stick = F(F(F(kn[2]) * F(2.0 / 127.0)) * vel)
        self.keep = F(one - morph)
        u = F(probe * PROBE_OWN)
        if u <= one:
            self.p1, self.p2, self.p3 = F(F(1.5) * F(one - u)), u, F(0.0)
        else:
            w = min(F(F(u - one) * F(100.0 / 27.0)), one)
            self.p1, self.p2, self.p3 = F(0.0), F(one - w), F(F(0.8) * w)


class Voice:
    def __init__(self, slot: int = 0):
        self.on = False
        self.rng = [0x6C8E9CF5 + slot]
        self.t, self.h = 0, None
        self.start()

    def start(self):
        """from silence: the same oscillators' places at each hit"""
        self.ph = list(PH0)
        self.shp = F(0.0)
        self.lo = self.lb = self.hl = self.hb = self.dc = F(0.0)
        self.elo = self.ehi = F(0.0)
        self.st = 1

    def trig(self, kn, note, vel):
        h = self.h = Hit(kn, note, vel)
        if not self.on:
            self.start()
        self.lo, self.lb, self.hl, self.hb = (F(x * h.keep) for x in (self.lo, self.lb, self.hl, self.hb))     # MORPH chokes what still rings
        self.elo = self.ehi = h.vel
        self.t, self.on = 0, True

    def block(self, kn, trig=False, note=60.0, vel=1.0) -> np.ndarray:
        if trig:
            self.trig(kn, note, vel)
        out = np.zeros(SUB, np.float32)
        if not self.on:
            return out
        h, one = self.h, F(1.0)
        self.shp = F(self.shp + SHIM_INC)
        if self.shp >= one:
            self.shp = F(self.shp - one)
        det = F(h.shim * sin_turns(self.shp))
        sets = []
        for c in (F(one - h.ch), F(one + h.ch)):                   # the trigger down, up
            fa, fb = F(c * F(one - det)), F(c * F(one + det))
            sets.append([int(F(x * (fb if j & 1 else fa))) for j, x in enumerate(h.inc)])
        s = []
        for _ in range(SUB):                                       # pass 1: the oscillators
            a = b = x = 0
            ph = self.ph
            for j in range(0, N, 2):
                a, b, x = a + (ph[j] >> 31), b + (ph[j + 1] >> 31), x + ((ph[j] ^ ph[j + 1]) >> 31)
            y = F(F(F(C0 - F(F(a) * G1)) - F(F(b) * h.g2)) - F(F(x) * h.g3))
            if y < F(F(0.0) - TH):
                self.st = 0
            if y > TH:
                self.st = 1
            inc = sets[self.st]
            self.ph = [(p + i) & 0xFFFFFFFF for p, i in zip(ph, inc)]
            s.append(y)
        stick = [F(0.0)] * SUB
        if self.t < STICK:                                         # the stick
            for i in range(SUB):
                e = F(one - F(F(self.t + i) * STICK_K))
                stick[i] = F(F(h.stick * e) * xs_bi(self.rng))
        lo, hi, raw = [], [], []
        for i in range(SUB):                                       # pass 2: the low band
            x = F(s[i] * self.elo)
            self.elo = F(self.elo * h.k_lo)
            d = F(F(F(x * h.a_lo) - self.lo) - F(h.q_lo * self.lb))
            self.lb = F(self.lb + F(h.f_lo * d))
            self.lo = F(self.lo + F(h.f_lo * self.lb))
            raw.append(x), lo.append(self.lb)
        for i in range(SUB):                                       # pass 3: the high one
            u = F(F(F(s[i] * self.ehi) + stick[i]) + F(h.coup * lo[i]))
            self.ehi = F(self.ehi * h.k_hi)
            d = F(F(u - self.hl) - F(h.q_hi * self.hb))
            self.hb = F(self.hb + F(h.f_hi * d))
            self.hl = F(self.hl + F(h.f_hi * self.hb))
            hi.append(self.hb)
        peak = F(0.0)
        for i in range(SUB):                                       # pass 4: the diode, PROBE
            y = F(lo[i] + F(hi[i] * h.tin))
            a, b = max(y, F(0.0)), min(y, F(0.0))
            y = F(F(y + F(F(a * a) * h.dp)) + F(F(b * b) * h.dn))
            s[i] = F(F(F(lo[i] * h.p1) + F(y * h.p2)) + F(raw[i] * h.p3))
        for i in range(SUB):                                       # pass 5: its DC off, the output
            self.dc = F(self.dc + F(F(s[i] - self.dc) * DC_K))
            y = F(soft(F(F(s[i] - self.dc) * OUT_IN)) * OUT_G)
            out[i] = y
            peak = max(peak, F(abs(y)))
        self.t = min(self.t + SUB, STICK)
        if self.t >= STICK and peak < REST:
            self.on = False
        return out
