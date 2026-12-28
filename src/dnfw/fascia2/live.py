"""FASCIA 2 as the DSP runs it: float32, one rounding per operation, the SHARC's own arithmetic (FASCIA 1's
primitives: exp2, sinp/cosp, recip, rsqrt, tanh_r, the xorshift noise, the sine table). The DSP code
(fascia2.program, to come) equals this bit for bit; this equals the design model (fascia2.model) within a measured
likeness (test_fascia2_live: pitch, partials, decay, level).

Where it departs from the design model, on purpose (each costs the DSP less and is inaudible or chosen):
  - the noise is the voice's xorshift (XS), not numpy's generator; VARY's scatter is drawn from it at note-on;
  - the Hertzian pulse sin(pi t/n)^1.5 is s sqrt(s) on the sine table (rsqrt);
  - a mode's radius and angle come from exp2 and the half-angle sinp/cosp (cos w = 1 - 2 sin^2(w/2));
  - the waveguide is at most GUIDE_MAX samples (a STRING or TUBE under GUIDE_MIN_HZ sounds an octave up), the pick
    comb at most PICK_MAX;
  - FOLD's sine is the table's, on the turns x (1 + 6 FOLD) / 4;
  - BEND and WATR retune every mode once a block (the design model's every block too; on the DSP two modes a block
    is the cheap form, behind RETUNE_ALL);
  - every state is flushed under FLOOR, a state past SAT is held there (the voice cannot run away), and a voice whose
    block peaks under IDLE after its exciter is done ends.

Voice(params, note, vel, light, seed): params as the model's (0..127 knobs, choices by index, TUNE_W stock's word).
block() -> BLOCK float32 samples; note_off(); render(seconds, gate) for the likeness tests.
"""

from __future__ import annotations

import math

import numpy as np

from ..fascia import live as L1
from . import model as M

F = np.float32
RATE = M.RATE
BLOCK = M.BLOCK
EXCITERS, BODIES, MATERIALS = M.EXCITERS, M.BODIES, M.MATERIALS
CONTROLS, CHOICES, DEFAULTS = M.CONTROLS, M.CHOICES, M.DEFAULTS
exp2, sinp, cosp, recip, rsqrt, tanh_r, sin_t = L1.exp2, L1.sinp, L1.cosp, L1.recip, L1.rsqrt, L1.tanh_r, L1.sin_t
XS = L1.XS

FLOOR = F(1.0e-10)
SAT = F(1.0e3)
TREM_LINE = True                               # the tremolo's gain is worked out at the block's ends and is a line between them: 1,230 cycles a block less.
#                                                Within -80 dB of a true sine for 3 s, where the sample-by-sample phase drifts to -54; False: that (to 0.62-t18)
MORPH_LIVE = True                              # False: MORPH read at the strike alone (to 0.62-t16)
IDLE = F(1.0e-5)
GUIDE_MAX = 2048                           # 23.4 Hz at 48 kHz; the DSP's per-voice line
GUIDE_MIN_HZ = RATE / (GUIDE_MAX - 8)
PICK_MAX = 512
QUIET_BLOCKS = GUIDE_MAX // BLOCK
RETUNE_ALL = True
INV127 = F(1.0 / 127.0)
LOG2E = F(1.0 / math.log(2.0))
K_T60 = F(-6.907755 / RATE / math.log(2.0))     # r = 2^(K_T60 / T60)
H_SCALE = F(math.pi / RATE)                     # f -> w / 2
TWO = F(2.0)
DC_R = F(M.DC_R)


def knob(v) -> np.float32:
    return F(min(max(int(v), 0), 127)) * INV127


def log2t(t) -> tuple:
    return tuple(F(math.log2(x)) for x in t)


BAR_TUNED_L, BAR_FREE_L, VIBE_L = log2t(M.BAR_TUNED), log2t(M.BAR_FREE), log2t(M.VIBE)
MATL_L = {m: log2t(r) for m, r in M._fascia1_sets().items()}
IN_GAIN = {b: (F(a), F(p)) for b, (a, p) in M.IN_GAIN.items()}
DUST_IN = {b: F(v) for b, v in M.DUST_IN.items()}
DRIVEN_OUT = {b: F(v) for b, v in M.DRIVEN_OUT.items()}
DRIVEN_OUT_BLOW = {b: F(v) for b, v in M.DRIVEN_OUT_BLOW.items()}


def fl(x) -> np.float32:
    return F(0.0) if -FLOOR < x < FLOOR else x


FLQ = F(1.0e-5)


def flq(x) -> np.float32:
    """a line's flush, with no branch: X to a multiple of about 1e-12 (0 under half of it), so nothing decays to a denormal"""
    return (x + FLQ) - FLQ


# the saturator: tanh to 1.1 % by a polynomial that ends flat at SOFT_TOP, no division (2026-12-21; tanh_r before it cost the
# DSP 46 instructions a call, twice a sample in a bowed note)
SOFT_TOP = F(2.6)
SOFT_C = tuple(F(x) for x in (0.955463566, -0.214788297, 0.0302415669, -0.00162130379))


def soft(x) -> np.float32:
    x = min(max(x, -SOFT_TOP), SOFT_TOP)
    x2 = x * x
    return x * (((SOFT_C[3] * x2 + SOFT_C[2]) * x2 + SOFT_C[1]) * x2 + SOFT_C[0])


def sat(x) -> np.float32:
    return SAT if x > SAT else (-SAT if x < -SAT else x)


def mode_coefs(f, t60_inv, amp):
    """(a1, a2, b): r = 2^(K_T60 / T60), w/2 = f pi / R; cos w = 1 - 2 s^2, sin w = 2 s c"""
    f = min(F(f), F(0.45 * RATE))
    h = f * H_SCALE
    s, c = sinp(h), cosp(h)
    r = exp2(K_T60 * F(t60_inv))
    cw = F(1.0) - TWO * (s * s)
    return F(TWO * r) * cw, r * r, F(amp) * (TWO * s * c)


class Modes:
    def __init__(self, f, t60_inv, amp):
        self.n = len(f)
        self.y1 = [F(0.0)] * self.n
        self.y2 = [F(0.0)] * self.n
        self.f = [F(x) for x in f]
        self.t60_inv = [F(x) for x in t60_inv]
        self.c = [mode_coefs(a, b, c) for a, b, c in zip(f, t60_inv, amp)]
        self.amp = [F(x) for x in amp]
        # bowed (model.py): a zero at DC, y the mode's velocity; the bow's share the same in force and velocity
        lo = min(self.f)
        top = recip(max(max(abs(a) for a in self.amp), F(1e-9)))
        tilt = [lo * recip(f) for f in self.f]
        self.bow_g = [a * F(0.5 * M.BOW_DRIVE) * t for a, t in zip(self.amp, tilt)]
        self.phi = [a * top * t for a, t in zip(self.amp, tilt)]
        self.x1 = self.x2 = F(0.0)
        self.vel = F(0.0)

    def retune(self, mul):
        for i in range(self.n):
            a1, a2, b = mode_coefs(self.f[i] * mul, self.t60_inv[i], self.amp[i])
            self.c[i] = (a1, self.c[i][1], self.c[i][2])

    def tick(self, x):
        """one sample, the exciter in: y = (a1 y1 - a2 y2) + b x (program.mode_drive)"""
        acc = F(0.0)
        for i in range(self.n):
            a1, a2, b = self.c[i]
            y = F(F(a1 * self.y1[i]) - F(a2 * self.y2[i])) + F(b * x)
            self.y2[i] = self.y1[i]
            self.y1[i] = y
            acc = acc + y
        return acc

    def ring(self):
        """one sample, the exciter silent (program.mode_ring)"""
        acc = F(0.0)
        for i in range(self.n):
            a1, a2, _ = self.c[i]
            y = F(a1 * self.y1[i]) - F(a2 * self.y2[i])
            self.y2[i] = self.y1[i]
            self.y1[i] = y
            acc = acc + y
        return acc

    def bound(self):
        """once a block: each state held at SAT, 0 under FLOOR"""
        for i in range(self.n):
            self.y1[i], self.y2[i] = fl(sat(self.y1[i])), fl(sat(self.y2[i]))

    def tick_bow(self, x):
        acc, vel, d = F(0.0), F(0.0), x - self.x2
        for i in range(self.n):
            a1, a2, _ = self.c[i]
            y = F(F(a1 * self.y1[i]) - F(a2 * self.y2[i])) + F(self.bow_g[i] * d)
            self.y2[i], self.y1[i] = self.y1[i], y
            acc = acc + y
            vel = vel + F(self.phi[i] * y)
        self.x2, self.x1, self.vel = self.x1, x, vel
        return acc


COUP_G = F(M.COUP_K * 2.0 * math.log(1000.0) / RATE)      # a mode's peak gain: amp / (2 (1 - r)), 1 - r = ln(1000) / (RATE T60)


def coup_gain(m) -> np.float32:
    """COUP_K over the body's peak gain at most (its modes' summed)"""
    g = F(0.0)
    for a, ti in zip(m.amp, m.t60_inv):
        g = g + a * recip(ti)
    return COUP_G * recip(g)


class Guide:
    def __init__(self, hz, loss, bright, stiff, sign):
        hz = F(hz)
        oct_up = hz < F(GUIDE_MIN_HZ)
        if oct_up:
            hz = hz * TWO
        period = F(RATE) * recip(hz) * (F(0.5) if sign < 0 else F(1.0))
        d = period - F(1.5) - F(stiff) * F(0.6)
        self.n = min(max(int(d), 2), GUIDE_MAX - 2)
        frac = min(max(d - F(self.n), F(0.0)), F(0.999))
        self.ap = (F(1.0) - frac) * recip(F(1.0) + frac)
        self.st = F(-stiff) * F(0.6)
        self.buf = [F(np.nan)] * self.n         # never cleared on the DSP: a word is read only once written
        self.lap = False                         # the line has been written once round
        self.i = 0
        self.vel = F(0.0)
        self.loss = F(loss) * F(sign)
        self.bright = F(bright)
        self.lp = self.apx = self.apy = self.sx = self.sy = F(0.0)

    def tick_bow(self, x, d):
        """bowed D samples from the end (model.py): the wave and its inverted reflection; self.vel the velocity there"""
        j = self.i - d
        if j < 0 and not self.lap:               # the first lap: nothing there yet
            self.vel = F(0.0)
            return self.tick(x)
        if j < 0:
            j = j + self.n
        self.vel = (self.buf[self.i] if self.lap else F(0.0)) - self.buf[j]
        self.buf[j] = sat(self.buf[j] - x)
        return self.tick(x)

    def tick(self, x):
        out = self.buf[self.i] if self.lap else F(0.0)
        self.lp = flq(self.lp + self.bright * (out - self.lp))
        v = self.lp * self.loss
        y = self.ap * (v - self.apy) + self.apx
        self.apx, self.apy = v, flq(y)
        z = self.st * (self.apy - self.sy) + self.sx
        self.sx, self.sy = self.apy, flq(z)
        self.buf[self.i] = sat(self.sy + x)
        self.i += 1
        if self.i == self.n:
            self.i, self.lap = 0, True
        return out


FB_PUSH = {b: F((M.FB_LINE if b in ("STRING", "TUBE") else M.FB_MODES) * (-1.0 if b == "TUBE" else 1.0)) for b in BODIES}


# -- FDBK, late (2026-12-24, the owner: "unruly chaotic but pretty harmonic"; the third note of renders/fascia2/2026-12-24-feedback's file 5): the first
# FASCIA's loop. The body plays into a small tube (odd harmonics, a little stretched), and the tube, held by soft, into the body a block late: so each part
# is a pass over the block, and nothing runs sample by sample. The body's pitch rises with its level. Not for BOW and BLOW, whose loop is their own
LATE = True                                    # False: the push of model.FB_MODES / FB_LINE
LATE_N = 3                                     # the tube's tones: the owner's choice of 2026-12-25 (three and their levels); 5: the version of 2026-12-24
LATE_AMPS = {3: tuple(F(x) for x in (1.0, 2.9, 1.2)), 5: tuple(F(x) for x in (1.0, 3.5, 1.5, 1.0, 0.8))}
LATE_AMP = LATE_AMPS[LATE_N]
LATE_HARM = tuple(F(r * (1.0 + 0.0006 * r * r)) for r in (1.0, 3.0, 5.0, 7.0, 9.0))
LATE_T = tuple(F(math.sqrt(r)) for r in (1.0, 3.0, 5.0, 7.0, 9.0))      # 1 / T60 grows so
LATE_K = {"BAR": F(-110.0), "MODAL": F(-250.0), "COUPLED": F(-250.0), "TINE": F(-150.0), "STRING": F(-16.0), "TUBE": F(16.0)}
LATE_BD = F(0.6 / 12.0)                        # octaves at a level of 1
LATE_MIX = F(0.8)
LATE_KF = (0.0, 1.0)                           # how the loop grows with the note over 110 Hz, into the tube and into the body (powers): beside its
#                                              peak a mode answers as 1 / f, and the stretch and the level's pull set each part beside the other's
LATE_MAX = 512                                # the delay's most samples (a note of 7 Hz; what is left of a slot's lines past the pick's)
LATE_PH = F(110.0 / RATE * BLOCK)              # the loop's delay in turns of the note, note 45's with one block: a fixed delay is another phase at every
#                                              pitch, and the movement came and went with the note. Whole turns are added until it is a block or more
PK = F(RATE / (2.0 * math.log(1000.0)))        # a mode's peak gain is amp T60 PK


class Voice:
    def __init__(self, params: dict, note: float, vel: float = 0.8, light: bool = False, seed: int = 1):
        p = dict(DEFAULTS)
        p.update(params)
        self.p = p
        k = self.k = {c: knob(p[c]) for c in CONTROLS if c not in CHOICES}
        self.exct = EXCITERS[int(p["EXCT"]) % len(EXCITERS)]
        self.body = BODIES[int(p["BODY"]) % len(BODIES)]
        self.vel = F(vel)
        self.light = light
        self.rng = XS(seed)
        tw = int(p["TUNE_W"]) if "TUNE_W" in p else 0x4000 + 256 * (int(p["TUNE"]) - 64)
        semis = F(min(max(tw, 4 << 8), 124 << 8) - 0x4000) * F(1.0 / 256.0)
        f0 = F(440.0) * exp2((F(note) + semis - F(69.0)) * F(1.0 / 12.0))
        self.f0 = min(max(f0, F(8.0)), F(12000.0))
        self.t = 0
        self.mo = k["MORPH"]                      # where MORPH stood when the modes were last set
        self.released = False
        self.done = False
        self.quiet = 0
        self._build()
        hard = k["HARD"] * (F(0.5) + F(F(0.5) * k["VEL"]) * self.vel + F(0.5) * (F(1.0) - k["VEL"]))
        self.contact = max(int(F(RATE * 0.004) * exp2(hard * F(math.log2(0.15 / 4.0)))), 4)
        self.c_inc = recip(F(self.contact)) * F(0.5)                  # half a turn over the contact
        self.c_gain = self.vel * recip(F(0.72) * F(self.contact))
        self.noise_n = int(F(RATE) * (F(0.020) - F(0.019) * k["HARD"]))
        self.n_inv = recip(F(max(self.noise_n, 1)))
        self.n_gain = F(4.0) * rsqrt(F(max(self.noise_n, 1)))
        self.pick_k = F(0.1) + F(0.9) * k["HARD"]
        self.pick_lp = self.fb = self.lpg = self.peak = self.wander = F(0.0)
        self.dc_x = self.dc_y = self.body_vel = self.fb2 = self.fbh = F(0.0)
        atk = k["ATK"]
        self.atk = recip(max(F(1.0), F(RATE * 0.25) * (atk * atk)))
        rt = F(0.02) + F(4.0) * (k["REL"] * k["REL"])
        self.rel = exp2(K_T60 * recip(rt))
        self.amp = F(0.0) if atk > F(0.0) else F(1.0)
        g = F(1.0) + F(8.0) * (k["CHAR"] * k["CHAR"])
        self.char_g = g
        self.char_n = recip(soft(g)) if k["CHAR"] > F(0.0) else F(1.0)
        self.out_g = k["LEV"] * F(0.5 / 0.787)
        self.trem_ph = F(0.0)
        self.trem_inc = F(5.5 / RATE)
        self.fold_s = (F(1.0) + F(6.0) * k["FOLD"]) * F(0.25)
        self.in_gain = IN_GAIN[self.body][0] if self.exct in ("MALLET", "HAMMER", "DUST") else \
            IN_GAIN[self.body][1] if self.exct == "PLUCK" else F(1.0)
        self.out_mul = DRIVEN_OUT[self.body] if self.exct == "BOW" else \
            DRIVEN_OUT_BLOW[self.body] if self.exct == "BLOW" else F(1.0)
        # FDBK's push (model.py FB_TOP): into the body, whatever the exciter's gain in and the driven gain out
        if self.guide is not None and self.exct in ("MALLET", "HAMMER"):
            c = F(self.contact) * F(1.0 / M.LINE_CONTACT)
            self.in_gain = self.in_gain * min(c * rsqrt(c), F(1.0))
        io = recip(self.in_gain * self.out_mul)
        self.fb_g = FB_PUSH[self.body] * io
        self.dust_g = (self.vel * DUST_IN[self.body]) * io
        self.fb_lv = self.fb_out = F(0.0)
        self.late = False
        self._late_knob()
        self.og, self.og_d, self.lvh = self.out_mul, F(0.0), F(0.0)      # the ceiling (model.CEIL): the gain out, its step, the peak held

    # -- the bodies --------------------------------------------------------------------------------------------------
    def _ratios(self):
        """the modes' ratios to f0, as log2"""
        k, b = self.k, self.body
        if b == "BAR":
            g = k["GEOM"]
            if g < F(0.5):
                a, c, m = BAR_TUNED_L, VIBE_L, g * TWO
            else:
                a, c, m = VIBE_L, BAR_FREE_L, (g - F(0.5)) * TWO
            r = [x + m * (y - x) for x, y in zip(a, c)]
            return r[:4] if self.light else r
        if b in ("MODAL", "COUPLED"):
            i = int(self.p["MATL"]) % len(MATERIALS)
            a, c = MATL_L[MATERIALS[i]], MATL_L[MATERIALS[(i + 1) % len(MATERIALS)]]
            m = k["MORPH"]
            r = [x + m * (y - x) for x, y in zip(a, c)]
            n = (6 if self.light else 12) if b == "MODAL" else (4 if self.light else 8)
            return r[:n]
        return []

    def _mode_set(self, logs, f0, dec_inv):
        k = self.k
        ratios = [exp2(x) for x in logs]
        vary = k["VARY"]
        f = [f0 * r * (F(1.0) + self.rng.bi() * F(0.02) * vary) for r in ratios]
        damp = (F(0.3) + F(2.5) * (F(1.0) - k["DAMP"])) * F(0.5)
        t60_inv = [dec_inv * exp2(damp * x) for x in logs]   # 1 / (T / r^d)
        pos = F(0.03) + F(0.47) * k["POS"]
        amp = []
        for i in range(len(ratios)):
            ph = L1.frac(F(i + 1) * pos * F(0.5))                   # sin(pi n pos) = sin(2 pi (n pos / 2))
            a = abs(sin_t(ph)) * F(0.85) + F(0.15)
            a = a * recip(F(1.0) + F(0.15) * F(i)) * (F(1.0) + self.rng.bi() * F(0.3) * vary)
            amp.append(a)
        return f, t60_inv, amp

    def _build(self):
        k, b = self.k, self.body
        u = max(k["DEC"], F(1e-6))
        dec = F(0.08) + F(12.0) * (u * (u * rsqrt(u)))               # u^1.5
        dec_inv = recip(dec)
        self.dec = dec
        self.modes = self.modes2 = self.guide = self.guide2 = None
        self.pick = None
        if b in ("BAR", "MODAL", "COUPLED"):
            self.modes = Modes(*self._mode_set(self._ratios(), self.f0, dec_inv))
            if b == "COUPLED":
                f2 = self.f0 * exp2((k["SPRD"] - F(0.5)) * TWO)
                self.modes2 = Modes(*self._mode_set(self._ratios(), f2, dec_inv))
                self.g1, self.g2 = coup_gain(self.modes), coup_gain(self.modes2)
                self.back, self.cj = [F(0.0)] * BLOCK, 0          # body 2's last block
        elif b == "TINE":
            tr = M.TINE_RATIOS                                # (LIGHT is the same: a mode less saves 4 %)
            f = [self.f0 * F(r) for r in tr] + [self.f0 * F(r) for r in M.TONEBAR_RATIOS]
            ti = [dec_inv * F(1 / 1.2), dec_inv * F(1 / 0.12), dec_inv * F(1 / 0.05)][:len(tr)] + \
                 [dec_inv * F(1 / 1.6), dec_inv * F(1 / 0.6)]
            amp = [F(1.0), F(0.35) * (F(0.3) + k["GEOM"]), F(0.2) * k["GEOM"]][:len(tr)] + [F(0.5), F(0.15)]
            self.modes = Modes(f, ti, amp)
            self.bark = F(0.2) + TWO * k["POS"]
        elif b in ("STRING", "TUBE"):
            loss = exp2(F(-3.0 * math.log2(10.0)) * recip(dec * self.f0))
            bright = F(0.15) + F(0.85) * k["DAMP"]
            stiff = k["GEOM"]                                  # (LIGHT too: the DSP works the allpass either way)
            sign = -1.0 if b == "TUBE" else 1.0
            self.guide = Guide(self.f0, loss, bright, stiff, sign)
            if b == "STRING" and k["COUP"] > F(0.0) and not self.light:
                interval = (7, 12, 19, 24, 5, 4, 3)[int(k["SPRD"] * F(6.99))]
                self.guide2 = Guide(self.f0 * exp2(F(interval / 12.0)), loss, bright, stiff, 1.0)
            pickd = int(F(RATE) * recip(self.f0) * (F(0.05) + F(0.45) * k["POS"]))
            self.pick = [F(0.0)] * min(max(pickd, 1) + 1, PICK_MAX)
            self.pick_i = 0
            self.bow_d = max(2, int(F(self.guide.n) * (F(0.05) + F(0.45) * k["POS"])))

    def _late_knob(self):
        """once a block, FDBK live: up from 0 the tube is built, silent; at 0 it is off; the loop's two gains"""
        fk = self.k["FDBK"]
        on = LATE and fk > F(0.0) and self.exct not in ("BOW", "BLOW")
        if on and not self.late:
            self._build_late()
        self.late = on
        if on:
            self.tb_out = ((fk * LATE_K[self.body]) * self.tb_na) * self.tb_rel
            self.tb_mix = LATE_MIX * min(F(1.0), F(4.0) * fk)

    def _build_late(self):
        """the tube, and what the loop is worth on this body: both sides brought to a peak gain of 1"""
        t = max(F(0.6), self.dec)
        ti = recip(t)
        t60_inv = [ti * x for x in LATE_T[:LATE_N]]
        amp = LATE_AMP[:LATE_N]
        self.tube = Modes([self.f0 * h for h in LATE_HARM[:LATE_N]], t60_inv, amp)
        nb = recip(sum((abs(a) * recip(x) for a, x in zip(amp, t60_inv)), F(0.0)) * PK)
        if self.modes is not None:
            na = recip(sum((abs(a) * recip(x) for a, x in zip(self.modes.amp, self.modes.t60_inv)), F(0.0)) * PK)
        else:
            na = F(0.05)
        assert LATE_KF == (0.0, 1.0)
        self.tb_rel = self.f0 * F(1.0 / 110.0)
        self.tb_in = nb * TWO
        self.tb_na = F(0.5) * na
        n = self.f0 * F((BLOCK - 0.5) / RATE) - LATE_PH                              # whole turns more, until it is a block or longer
        ph = LATE_PH + (F(int(n) + 1) if n > F(0.0) else F(0.0))
        self.tb_d = min(max(int((ph * F(RATE)) * recip(self.f0) + F(0.5)), BLOCK), LATE_MAX)
        self.tb = [F(0.0)] * self.tb_d             # the tube's last tb_d samples
        self.tb_lv = F(0.0)

    @property
    def by_block(self) -> bool:
        """the body feeds nothing back into its exciter: its modes can run one at a time over the block"""
        return self.exct not in ("BOW", "BLOW") and (LATE or not self.k["FDBK"] > F(0.0))

    def _morph_block(self) -> bool:
        """MORPH live (2026-12-25, the owner: a fix): moved since the last block, each mode goes by its own part of the way from this note's
        material to the next one, its scatter (VARY) kept; its decay and level stay as struck. True: moved, so the modes are retuned"""
        m = self.k["MORPH"]
        if not MORPH_LIVE or self.body not in ("MODAL", "COUPLED") or m == self.mo:
            return False
        d, self.mo = m - self.mo, m
        i = int(self.p["MATL"]) % len(MATERIALS)
        a, c = MATL_L[MATERIALS[i]], MATL_L[MATERIALS[(i + 1) % len(MATERIALS)]]
        for ms in (self.modes, self.modes2):
            if ms is not None:
                ms.f = [f * exp2(d * (y - x)) for f, x, y in zip(ms.f, a, c)]
        return True

    def _retune_block(self):
        k = self.k
        moved = self._morph_block()
        if self.modes is None or (k["BEND"] == F(0.0) and k["WATR"] == F(0.0) and not moved
                                  and not (self.late and self.tb_lv > F(0.0))):
            return
        t = F(self.t) * F(1.0 / RATE)
        bend = k["BEND"] * F(0.06) * exp2(t * F(-LOG2E / 0.04))
        self.wander = (self.wander + (self.rng.bi() * (F(M.WATR_LO * math.sqrt(3.0)) + F(M.WATR_HI * math.sqrt(3.0)) * k["WATR"])) * k["WATR"]) * F(0.995)
        mul = F(1.0) + bend + self.wander
        if self.late:
            mul = mul * exp2(LATE_BD * min(self.tb_lv, F(1.5)))
        for m in (self.modes, self.modes2):
            if m is not None:
                m.retune(mul)

    # -- the exciters ------------------------------------------------------------------------------------------------
    def _excite(self):
        k, e, t, v = self.k, self.exct, self.t, self.vel
        x = F(0.0)
        if e in ("MALLET", "HAMMER"):
            n = self.contact
            if t < n:
                s = sin_t(F(t) * self.c_inc)
                s = max(s, F(0.0))
                x = (s * (s * rsqrt(max(s, F(1e-20))))) * self.c_gain
            if e == "HAMMER" and n <= t < int(F(2.2) * F(n)):
                s = sin_t(F(t - n) * self.c_inc * F(1 / 1.2))
                x = F(0.25) * (s * s) * self.c_gain * F(0.72 / 0.6)
        elif e == "PLUCK":
            if t < self.noise_n:
                w = self.rng.bi() * v * (F(1.0) - F(t) * self.n_inv)
                self.pick_lp = self.pick_lp + self.pick_k * (w - self.pick_lp)
                x = self.pick_lp * self.n_gain
        if self.pick is not None and e in ("PLUCK", "MALLET", "HAMMER"):      # where it is picked or struck: a comb
            old = self.pick[self.pick_i]
            self.pick[self.pick_i] = x
            self.pick_i = self.pick_i + 1 if self.pick_i + 1 < len(self.pick) else 0
            x = x - old
        if e == "BOW":
            if not self.released:
                vt = max(F(M.BOW_V[self.body]) * k["SPED"], F(M.BOW_SLOW))
                vb = vt * min(F(1.0), F(t) * F(1.0 / (RATE * 0.05)))
                dv = vb - self.body_vel
                up = F(1.0) - k["PRES"]
                u0, u1 = M.BOW_U[self.body]
                q = abs(dv * ((F(u1) + (F(F(u0) - F(u1)) * up) * up) * recip(vt))) + F(0.75)
                q2 = q * q
                q4 = min(max(q2 * q2, F(M.BOW_LO)), F(M.BOW_HI))     # FASCIA 1's friction, clamped before the reciprocal
                x = dv * (F(0.25) * recip(q4)) * (F(M.BOW_G[0]) + F(M.BOW_G[1]) * k["PRES"]) * v
                if self.guide is not None:
                    x = x * F(M.WAVE_X)
        elif e == "BLOW":
            if not self.released:
                p0, p1 = M.BLOW_P["TUBE" if self.body == "TUBE" else "REST"]
                pres = (F(p0) + F(p1) * k["PRES"]) * min(F(1.0), F(t) * F(1.0 / (RATE * 0.03))) * (F(0.5) + F(0.5) * v)
                dp = pres - self.body_vel
                x = dp * max(F(0.0), F(1.0) - F(0.9) * abs(dp)) * F(M.BLOW_X[self.body]) + k["AIR"] * F(0.1) * self.rng.bi() * pres
        if k["DUST"] > F(0.0) and not self.released and self.rng.u01() < k["DUST"] * k["DUST"] * F(0.004):
            x = x + self.dust_g * (F(0.6) + F(0.4) * self.rng.bi())
        if k["FDBK"] > F(0.0) and not self.late:
            x = x + soft(self.fbh * (F(1.0) + F(30.0) * k["FDBK"])) * self.fb_out
        return x

    def _mt(self, m, x):
        return m.tick_bow(x) if self.exct in ("BOW", "BLOW") else m.tick(x)

    def _shape(self, y):
        """a TINE's pickup (model.py: clamped, the cubic runs away past it)"""
        if self.body != "TINE":
            return y
        y = min(max(y, F(-1.5)), F(1.5))
        y2 = y * y
        return y + self.bark * y2 - F(0.3) * (y2 * y)

    def _body(self, x):
        k, b = self.k, self.body
        if b in ("BAR", "MODAL"):
            return self._mt(self.modes, x)
        if b == "COUPLED":
            c, j = k["COUP"], self.cj
            self.cj = (j + 1) % BLOCK
            y1 = self._mt(self.modes, x + (c * self.g1) * self.back[j])
            cx = F(0.0) if self.exct in ("BOW", "BLOW") else c * F(M.COUP_X)
            y2 = self.modes2.tick(cx * x + (c * self.g2) * y1)
            self.back[j] = y2
            return y1 + y2
        if b == "TINE":
            return self._shape(self._mt(self.modes, x))
        if self.exct in ("BOW", "BLOW") and b == "STRING":
            y = self.guide.tick_bow(x, self.bow_d)
        else:
            y = self.guide.tick(x)
        if self.guide2 is not None:
            y = y + F(0.3) * k["COUP"] * self.guide2.tick(F(0.05) * y)
        return y

    def note_off(self):
        self.released = True

    def _fed_block(self) -> np.ndarray:
        """a body its exciter hears (BOW, BLOW, FDBK, COUPLED): sample by sample, then the colour over the block"""
        self._retune_block()
        t0, ys = self.t, []
        self.fb_out = (self.fb_g * self.k["FDBK"]) * max(F(0.0), F(1.0) - (self.fb_lv * self.out_mul) * F(1.0 / M.FB_TOP))
        self.fb_lv = F(0.0)
        for j in range(BLOCK):
            self.t = t0 + j
            if self.k["FDBK"] > F(0.0):                          # (2026-12-28: it stands while FDBK is 0, as the program's always has)
                self.fbh = fl(F(M.FB_R) * (self.fbh + self.fb - self.fb2))   # the feedback without its DC
                self.fb2 = self.fb
            y = sat(self._body(self._excite() * self.in_gain))
            self._heard(y)
            self.fb_lv = max(self.fb_lv, abs(y))
            ys.append(y)
        self.t = t0                                    # (_post counts it on)
        self._ceiling()
        return np.array([self._post(y) for y in ys], F)

    def _ceiling(self):
        """the gain out over this block (model.CEIL), from its peak (fb_lv): out_mul, exactly, for a note that never passed CEIL"""
        if self.body == "TINE" and self.exct not in ("BOW", "BLOW"):
            return
        self.lvh = max(self.fb_lv * self.out_mul, self.lvh * F(M.CEIL_FALL))
        t, d = self.out_mul, self.lvh - F(M.CEIL)
        if d > F(0.0):
            t = t * ((F(M.CEIL) + d * recip(F(1.0) + F(M.CEIL_K) * d)) * recip(self.lvh))
        if self.fb_lv * self.og > F(M.CEIL_SNAP):
            self.og = F(M.CEIL_SNAP) * recip(self.fb_lv)
        self.og_d = (t - self.og) * F((1.0 if self.lvh > F(M.CEIL_SNAP) else M.CEIL_EASE) / BLOCK)

    def _heard(self, y):
        """what the driven exciters and the feedback hear of the body"""
        self.fb = y
        if self.exct in ("BOW", "BLOW"):
            if self.modes is not None:
                w = self.modes.vel
            elif self.body == "TUBE":
                w = (self.guide.lp if self.exct == "BLOW" else y) * F(M.TUBE_K)
            else:
                w = self.guide.vel * F(M.WAVE_K)
            self.body_vel = w if self.exct == "BLOW" else soft(w) * F(0.5)     # (the reed bounds itself)

    def _post(self, y):
        k = self.k
        y = y * self.og
        self.og = self.og + self.og_d
        if self.exct in ("BOW", "BLOW") or self.body == "TINE":
            self.dc_y = flq(y - self.dc_x + DC_R * self.dc_y)
            self.dc_x = y
            y = self.dc_y
        if k["BUZZ"] > F(0.0):
            y = y + k["BUZZ"] * F(0.5) * max(F(0.0), y - F(0.05) * (F(1.0) - k["BUZZ"]))
        if k["CLIK"] > F(0.0) and self.t < 96:
            y = y + k["CLIK"] * self.vel * self.rng.bi() * (F(1.0) - F(self.t) * F(1.0 / 96.0)) * F(0.5)
        if k["TREM"] > F(0.0) and self.body == "BAR":
            if TREM_LINE:
                y = y * self.trem_g
                self.trem_g = self.trem_g + self.trem_d
            else:
                y = y * (F(1.0) - F(0.5) * k["TREM"] * (F(0.5) + F(0.5) * sin_t(self.trem_ph)))
                self.trem_ph = L1.frac(self.trem_ph + self.trem_inc)
        if k["FOLD"] > F(0.0):
            y = sin_t(L1.frac(y * self.fold_s))
        self.peak = max(abs(y), self.peak * F(0.9995))
        if k["LPG"] > F(0.0):
            e3 = min(F(1.0), self.peak * F(3.0))
            c = F(0.02) + F(0.98) * e3 * (F(1.0) - k["LPG"]) + F(0.3) * e3 * k["LPG"]
            self.lpg = fl(self.lpg + min(c, F(1.0)) * (y - self.lpg))
            y = self.lpg * (F(1.0) - k["LPG"] + k["LPG"] * min(F(1.0), self.peak * F(4.0)))
        if k["CHAR"] > F(0.0):
            y = soft(y * self.char_g) * self.char_n
        if self.released:
            self.amp = fl(self.amp * self.rel)
        elif self.amp < F(1.0):
            self.amp = min(F(1.0), self.amp + self.atk)
        self.t += 1
        return y * self.amp * self.out_g

    def _block_modes(self) -> np.ndarray:
        """a struck body with no feedback (program.py): the exciter's 32 samples, the modes, then the colour"""
        self._late_knob()
        self._retune_block()
        t0, xs = self.t, []
        for j in range(BLOCK):
            self.t = t0 + j
            xs.append(self._excite() * self.in_gain)
        if self.late:                                  # the tube's last block, held, into the body
            xs = [x + soft(TWO * b) * self.tb_out for x, b in zip(xs, self.tb[:BLOCK])]
        silent = not any(xs)
        out = []
        for j in range(BLOCK):
            self.t = t0 + j                            # (_post counts it on)
            if self.modes is None or self.modes2 is not None:
                y = self._body(xs[j])
            else:
                y = self._shape(self.modes.ring() if silent else self.modes.tick(xs[j]))
            out.append(sat(y))
        if self.late:
            self.tb_lv = max(abs(y) for y in out)
            new = [self.tube.tick(min(max(y, F(-1.0)), F(1.0)) * self.tb_in) for y in out]
            self.tube.bound()
            self.tb = self.tb[BLOCK:] + new
            out = [y + b * self.tb_mix for y, b in zip(out, new)]
        self.t, self.fb_lv = t0, max([abs(y) for y in out] + [F(0.0)])
        self._ceiling()
        return np.array([self._post(y) for y in out], F)

    def _trem_ends(self) -> None:
        """TREM_LINE: the gain at the block's start and its step a sample; the phase goes on a block"""
        s = F(0.5) * self.k["TREM"]
        self.trem_g = F(1.0) - s * (F(0.5) + F(0.5) * sin_t(self.trem_ph))
        self.trem_ph = L1.frac(self.trem_ph + F(BLOCK * 5.5 / RATE))
        self.trem_d = ((F(1.0) - s * (F(0.5) + F(0.5) * sin_t(self.trem_ph))) - self.trem_g) * F(1.0 / BLOCK)

    def block(self) -> np.ndarray:
        if TREM_LINE and self.k["TREM"] > F(0.0) and self.body == "BAR":
            self._trem_ends()
        if self.by_block:
            out = self._block_modes()
        else:
            out = self._fed_block()
        for m in (self.modes, self.modes2):
            if m is not None:
                m.bound()
        # over when quiet for longer than the longest line: a struck tube is silent between its pulses
        self.quiet = self.quiet + 1 if float(np.max(np.abs(out))) < IDLE else 0
        if (self.released or self.exct in ("MALLET", "HAMMER", "PLUCK", "DUST")) and self.t > 4096 \
                and self.quiet > QUIET_BLOCKS:
            self.done = True
        return out

    def render(self, seconds: float, gate: float | None = None) -> np.ndarray:
        n = int(seconds * RATE) // BLOCK
        g = int(gate * RATE) if gate is not None else 1 << 60
        out = []
        for _ in range(n):
            if self.t >= g and not self.released:
                self.note_off()
            out.append(np.zeros(BLOCK, F) if self.done else self.block())
        return np.concatenate(out)
