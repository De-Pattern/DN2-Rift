"""VESSEL's voice on the SHARC's arithmetic (float32, FASCIA's `recip` for every divide, Ravel's rv_math.h
leaves): the SHARC program's contract (dnfw.vessel.program, bit-exact, test_vessel_program).

RIFT v0.43 (owner, 2026-12-02): RESONATOR's Rings-style modal voice (v0.8, unchanged as page 1) with a STRIKE and
a COLOUR page (claude/vessel-plan.md; the audition models in scripts/vessel/). This first stage adds the
controls that cost the voice little: FELT, STIF, SNAP, DROP and DTIM, SATR. HAMR, ATCK, UNIS and PD/SHPE/PDDC
follow (stage 2) and are read as 0 here.

**Page 1** (RESONATOR's): TUNE k - 64 semitones; STRC 0 string .. 0.5 bar .. 1 plate; BRIT the mallet's width
and the highs' faster death; DAMP T60 0.1 .. 12 s; POS where it is hit; EXCT MALLET <-> NOISE; HIT how hard; LEV.

**Page 2, STRIKE**: FELT f = (k/127)^2: the mallet f x 3 wider, the noise's lowpass x (1 - 0.8 f), the tilt
x (1 - 0.35 f) a mode, and mode n's damping x (1 + 5 f w_n), w_n = (n / 23)^1.5. STIF B = 0.0012 (k/127)^2: mode n's
frequency x sqrt((1 + B n^2) / (1 + B)) (n from 1). SNAP: 0 none; else an amplitude envelope from the strike,
tau = 2 s x 0.002^(k/127), applied a block at a time (its block factor once a block, a sample's factor within).
DROP: semitones 24 k/127 above the note at the strike, falling to 0 with DTIM's tau = 0.005 + 0.5 (k/127)^2 s, the
offset applied in the block's coefficients.

**Page 3, COLOUR**: SATR k = 0.9 x k/127: y = x + k x^2 / (1 + k |x|) (only even harmonics), then a 12 Hz DC
blocker; SATR 0 leaves the voice's output untouched (the blocker is bypassed).
"""
from __future__ import annotations

import numpy as np

from ..organ.live import F, recip, exp2f, expf, sin_turns, note_hz, xs_bi, DT, sqrtf

SUB = 32
MODES = 24
TOP_NOTE = F(135.0)
IDLE = F(1.0e-5)
OUT_GAIN = F(0.12)
NORM = F(0.25)
NOISE_LEN = 576                               # 12 ms
NOISE_DECAY = F(np.exp(-1.0 / (NOISE_LEN / 4)))
EXC_END = 1024                                # the exciter is silent from here (the mallet ends by 403)
MAGIC = 0x52534E21                            # 'RSN!': the voice's state was written by a strike
TRIM = F(1.0)
INV127 = F(F(1.0) / F(127.0))
INV100 = F(F(1.0) / F(100.0))
INV12 = F(F(1.0) / F(12.0))
L_DAMP0 = F(np.log2(6.91 / 4800.0))          # log2(-ln R) for a T60 of 0.1 s at 48 kHz ...
L_DAMP1 = F(np.log2(120.0))                  # ... down to 12 s
KNEE_K, KNEE_ROOM = F(0.6), F(0.6)
GUARD = F(65536.0)                            # a mode sum past this has blown up: the voice rests

from .machines import CONTROLS, KNOB_DEFAULTS as DEFAULTS     # noqa: E402
FELT_W = np.array([F((n / 23.0) ** 1.5) for n in range(MODES)], dtype=np.float32)
SNAP_L0 = F(np.log2(2.0))                      # tau = 2^(SNAP_L0 + SNAP_L1 u) s
SNAP_L1 = F(np.log2(0.002))
DC_R = F(1.0 - 2.0 * np.pi * 12.0 / 48000.0)


def anchors() -> np.ndarray:
    """3 x 24 semitone offsets of the modes: harmonic, a free bar, a plate (the old machine's)"""
    n = range(1, MODES + 1)
    harmonic = [float(k) for k in n]
    bar = [((2 * k + 1) / 3.0) ** 2 for k in n]
    bar = [b / bar[0] for b in bar]
    plate = [1.0, 1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501, 3.600, 4.060, 4.154,
             4.601, 4.832, 5.131, 5.412, 5.651, 5.937, 6.164, 6.415, 6.749, 6.976, 7.244,
             7.470, 7.735]
    return np.array([[F(12.0 * np.log2(r)) for r in a] for a in (harmonic, bar, plate)], dtype=np.float32)


ANCH = anchors()


def knee(x):
    a = F(abs(x))
    if a <= KNEE_K:
        return F(x)
    o = min(F(a - KNEE_K), KNEE_ROOM)
    y = F(KNEE_K + F(o - F(F(o * o) * F(F(0.5) / KNEE_ROOM))))
    return y if x > 0 else F(-y)


class Controls:
    __slots__ = ("pitch", "frac", "a0", "l0", "kexp", "pos", "mix", "hit", "lev", "tilt_g", "minc", "mnorm",
                 "nlp_a", "felt", "stif_b", "stif_n", "snap_on", "snap_k", "drop0", "drop_k", "satr")


def controls(knobs, note) -> Controls:
    k = {c: int(v) for c, v in zip(CONTROLS, knobs)}
    c = Controls()
    tun = F(k["TUNE"] - 64)
    c.pitch = min(max(F(F(note) + tun), F(0.0)), F(127.0))
    st = F(F(k["STRC"]) * INV127)
    b = F(F(0.15) + F(F(0.8) * F(F(k["BRIT"]) * INV127)))
    kd = F(F(k["DAMP"]) * INV127)
    c.l0 = F(L_DAMP0 - F(kd * L_DAMP1))
    c.kexp = F(F(F(F(1.0) - b) * F(1.3)) + F(0.2))
    c.pos = F(F(0.02) + F(F(0.48) * F(F(k["POS"]) * INV127)))
    c.mix = F(F(k["EXCT"]) * INV127)
    c.hit = F(F(k["HIT"]) * INV100)
    c.lev = F(F(k["LEV"]) * INV100)
    if st <= F(0.5):
        c.frac, c.a0 = F(st * F(2.0)), 0
    else:
        c.frac, c.a0 = F(F(st * F(2.0)) - F(1.0)), 1
    c.tilt_g = F(F(0.6) + F(F(0.4) * b))
    d = F(F(1.0) - b)
    width = F(F(0.0004 * 48000) + F(F(0.008 * 48000) * F(d * d)))
    rw = recip(width)
    c.minc = F(F(0.5) * rw)                   # the mallet's phase a sample, in turns (half a turn long)
    c.mnorm = min(F(F(24.0) * rw), F(1.0))
    c.nlp_a = min(F(F(F(F(b * b) * F(12000.0)) + F(300.0)) * F(F(6.28318530717958647692) * DT)), F(1.0))
    uf = F(F(k["FELT"]) * INV127)
    c.felt = F(uf * uf)
    width = F(width * F(F(1.0) + F(F(3.0) * c.felt)))
    rw = recip(width)
    c.minc = F(F(0.5) * rw)
    c.mnorm = min(F(F(24.0) * rw), F(1.0))
    c.nlp_a = F(c.nlp_a * F(F(1.0) - F(F(0.8) * c.felt)))
    c.tilt_g = F(c.tilt_g * F(F(1.0) - F(F(0.35) * c.felt)))
    us = F(F(k["STIF"]) * INV127)
    c.stif_b = F(F(0.0012) * F(us * us))
    c.stif_n = recip(F(F(1.0) + c.stif_b))
    c.snap_on = k["SNAP"] > 0
    tau = exp2f(F(SNAP_L0 + F(SNAP_L1 * F(F(k["SNAP"]) * INV127))))
    c.snap_k = expf(F(F(0.0) - F(DT * recip(tau))))          # a sample's factor
    c.drop0 = F(F(24.0) * F(F(k["DROP"]) * INV127))
    ud = F(F(k["DTIM"]) * INV127)
    dtau = F(F(0.005) + F(F(0.5) * F(ud * ud)))
    c.drop_k = expf(F(F(0.0) - F(F(F(SUB) * DT) * recip(dtau))))   # a block's factor
    c.satr = F(F(0.9) * F(F(k["SATR"]) * INV127))
    return c


def coefs(c: Controls, drop=F(0.0)):
    """[(a1, a2, b0)] of each mode that sounds, low to high, and the sum of their |amp|; DROP the block's pitch
    offset in semitones"""
    out = []
    asum = F(0.0)
    tilt = F(1.0)
    for n in range(MODES):
        lo, hi = ANCH[c.a0][n], ANCH[c.a0 + 1][n]
        semi = F(lo + F(c.frac * F(hi - lo)))
        q = F(F(c.pitch + drop) + semi)
        if q >= TOP_NOTE:
            break
        nn = F(n + 1)
        ft = F(note_hz(q) * DT)               # w in turns ...
        if c.stif_b > F(0.0):                   # ... stretched by STIF (exactly RESONATOR's at 0)
            ft = F(ft * sqrtf(F(F(F(1.0) + F(c.stif_b * F(nn * nn))) * c.stif_n)))
        if ft >= F(0.45):
            break
        cw, sw = sin_turns(F(ft + F(0.25))), sin_turns(ft)
        L = F(c.l0 + F(c.kexp * F(semi * INV12)))
        a_ = F(exp2f(L) * F(F(1.0) + F(F(F(5.0) * c.felt) * FELT_W[n])))
        R = expf(F(F(0.0) - a_))
        amp = F(sin_turns(F(F(F(n + 1) * c.pos) * F(0.5))) * tilt)
        out.append((F(F(2.0) * F(R * cw)), F(R * R), F(amp * sw)))
        asum = F(asum + F(abs(amp)))
        tilt = F(tilt * c.tilt_g)
    return out, asum


class Voice:
    """one slot's VESSEL voice, block by block (a trig strikes it: the modes keep ringing, as a struck
    bar does; FASCIA's walk fades a stolen voice)"""

    def __init__(self, slot: int = 0):
        self.slot = slot
        self.y1 = np.zeros(MODES, dtype=np.float32)
        self.y2 = np.zeros(MODES, dtype=np.float32)
        self.on = 0
        self.exc = 0
        self.nenv = F(0.0)
        self.nlp = F(0.0)
        self.rng = [0x2545F491 + slot]
        self.note = F(0.0)                      # the note, latched at the trig
        self.env = F(1.0)                       # SNAP's envelope
        self.drop = F(0.0)                      # DROP's offset, semitones
        self.dcx = F(0.0)                       # SATR's DC blocker: last in, last out
        self.dcy = F(0.0)

    def block(self, knobs, trig: bool, note: float, vel: int = 127) -> np.ndarray:
        c = controls(knobs, F(note) if trig else self.note)
        if trig:
            self.on, self.exc, self.nenv, self.nlp = 1, 0, F(1.0), F(0.0)
            self.note = F(note)
            self.env = F(1.0)
            self.drop = c.drop0
        if not self.on:
            return np.zeros(SUB, dtype=np.float32)
        x = np.zeros(SUB, dtype=np.float32)
        for i in range(SUB):
            if self.exc >= EXC_END:
                break
            ph = F(F(self.exc) * c.minc)
            mal = F(sin_turns(ph) * c.mnorm) if ph < F(0.5) else F(0.0)
            nz = xs_bi(self.rng)
            if self.exc < NOISE_LEN:
                nz = F(nz * self.nenv)
                self.nenv = F(self.nenv * NOISE_DECAY)
            else:
                nz = F(0.0)
            self.nlp = F(self.nlp + F(c.nlp_a * F(nz - self.nlp)))
            xx = F(F(F(F(1.0) - c.mix) * mal) + F(c.mix * F(F(0.5) * self.nlp)))
            x[i] = F(xx * c.hit)
            self.exc += 1
        acc = np.zeros(SUB, dtype=np.float32)
        cf, asum = coefs(c, self.drop)
        self.drop = F(self.drop * c.drop_k)
        for m, (a1, a2, b0) in enumerate(cf):
            y1, y2 = self.y1[m], self.y2[m]
            for i in range(SUB):
                y = F(F(F(a1 * y1) - F(a2 * y2)) + F(b0 * x[i]))
                y2, y1 = y1, y
                acc[i] = F(acc[i] + y)
            self.y1[m], self.y2[m] = y1, y2
        for m in range(len(cf), MODES):         # a mode past the top rests
            self.y1[m] = self.y2[m] = F(0.0)
        if not all(-GUARD < a < GUARD for a in acc):     # blown up (or not finite): the voice rests
            self.__init__(self.slot)
            return np.zeros(SUB, dtype=np.float32)
        tilt_p = exp2f(F(F(c.pitch - F(60.0)) * F(1.0 / 24.0)))
        g = F(F(F(c.lev * OUT_GAIN) * recip(F(F(1.0) + F(NORM * asum)))) * tilt_p)
        out = np.zeros(SUB, dtype=np.float32)
        for i, a in enumerate(acc):
            y = F(a * g)
            if c.snap_on:
                y = F(y * self.env)
                self.env = F(self.env * c.snap_k)
            if c.satr > F(0.0):
                ay = F(abs(y))
                y = F(y + F(F(F(c.satr * y) * y) * recip(F(F(1.0) + F(c.satr * ay)))))
                hp = F(F(y - self.dcx) + F(DC_R * self.dcy))
                self.dcx, self.dcy = y, hp
                y = hp
            out[i] = knee(y)
        peak = F(0.0)
        for a in acc:
            peak = max(peak, F(abs(a)))
        if self.exc >= EXC_END and peak < IDLE:
            self.on = 0
            self.y1[:] = 0
            self.y2[:] = 0
        return out
