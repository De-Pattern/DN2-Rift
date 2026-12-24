"""FASCIA 2, the sound: the design model (docs/fascia2/DESIGN.md), float64, block-wise as the DSP will run it.

One exciter, one body (its kind fixes the cost), one colour stage, a voice. Controls 0..127 as on the panel (PAGES);
choice controls (EXCT, BODY, MATL) take an index into their tuple. `Voice(params, note, vel).render(seconds)` renders
one note (released at `gate` seconds); `render_notes` mixes several.

Everything here is chosen so the DSP code can follow it with fixed costs: per-sample work is a fixed set of two-pole
modes or one waveguide, a table nonlinearity or two, and the colour; coefficients are computed at note-on and, for
BEND, WATR and MORPH, refreshed per block (on the DSP: two modes a block). `light=True` is the Adaptive LIGHT form
(DESIGN.md section 5): fewer modes, no stiffness allpass, no sympathetic string; same pitch, same attack.
"""

from __future__ import annotations

import math

import numpy as np

RATE = 48000.0
BLOCK = 32
BOW_DRIVE = 0.05                                      # the friction's force into the modes
BOW_TILT = 1.0                                        # the low modes' lead at the bow, f^-tilt
BOW_WAVE, WAVE_K, TUBE_K = True, 1.0, 2.0                          # a STRING's or TUBE's velocity is its wave
WAVE_X = 1.0                                          # the friction's force into a guide
BLOW_X = {"BAR": 0.25, "TINE": 0.15, "STRING": 0.5, "TUBE": 1.0, "MODAL": 0.2, "COUPLED": 0.2}   # the reed's push: more pulls a low note flat
BLOW_P = {"TUBE": (0.12, 0.25), "REST": (0.62, 0.25)}  # the breath's pressure: base, and PRES's share
BLOW_LP = True                                        # False: the reed hears the raw end
# COUPLED's exchange: each way's gain is COUP_K COUP over the hearing body's own peak gain, so round the loop it is under 1
# (COUP_K^2) whatever its phase and the note must die away; body 1 hears body 2 a block late. COUP_X COUP: body 2's share of the strike,
# none of a bow's or a breath's push: they hear body 1 alone, so nothing held body 2 at its own pitch (140 times full scale, 2026-12-21)
COUP_K, COUP_X = 0.7, 0.7
# FDBK's push into a body (its modes, a line), through the exciter's gain; each block it is less the louder the body was in the last,
# and none at FB_TOP: a squeal comes up in some 20 ms and stays there. A steady push of 0.08 rang a long body to 114 times full
# scale (2026-12-21; CHAR's limit, 20 by default, hid it)
FB_MODES, FB_LINE, FB_TOP = 0.005, 0.05, 0.8
# a note's ceiling (2026-12-22): a bow's level follows its speed, the material and the note, to 6 times full scale (MODAL, CHAR 0), and FDBK, or DUST into a
# high STRING with COUP (91), went further; past 64 the walk's sanitizer ends the voice. Every body but a struck TINE (its pickup is bounded).
# Its peak (CEIL_FALL a block) over CEIL is folded under CEIL + 1 / CEIL_K, the gain eased CEIL_EASE of the way a block. Under CEIL: untouched
CEIL, CEIL_K, CEIL_FALL, CEIL_EASE = 1.0, 1.6, 0.997, 0.15      # (before LEV, which halves it)
# a held peak past this: the gain is there by the block's end, and a block that would pass it is held under it from its first sample.
# (The Stability Auditor's F116, its trial Y, 2026-12-22: the gain fell at once whenever the peak was past it, and with CEIL_FALL 0.985
# the peak fell 30% between a low note's swings: a click a swing. 34 of 144 low cells clicked; now none)
CEIL_SNAP = 2.0


def ceiling(lv: float) -> float:
    d = lv - CEIL
    return (CEIL + d / (1.0 + CEIL_K * d)) / lv if d > 0 else 1.0


FB_R = math.exp(-2.0 * math.pi * 30.0 / 48000.0)
BOW_MODAL = True                                      # False: every body by its output's difference
VEL_K = 40.0                                          # (FASCIA 1's scale of the modes' velocity)
# the bow's speed (V x SPED, at least SLOW) and how far past sticking it slips at PRES 0 and at 127, whatever its speed: |dv x slope|
# at rest (2026-12-22). FASCIA 1's slope followed PRES alone: a slow or heavy bow stuck and was silent, a TUBE's fast one ran away
BOW_V = {"BAR": 0.2, "TINE": 0.2, "STRING": 0.2, "TUBE": 0.055, "MODAL": 0.2, "COUPLED": 0.2}
BOW_U = {"BAR": (0.85, 0.33), "TINE": (0.85, 0.33), "STRING": (0.7, 0.25), "TUBE": (0.36, 0.25), "MODAL": (0.85, 0.33), "COUPLED": (0.85, 0.33)}
BOW_SLOW, BOW_G = 0.01, (3.5, 4.5)                    # the push: at PRES 0, and PRES's share
BOW_LO, BOW_HI = 0.25 / 0.245, 1e4                    # y^4's clamps (FASCIA 1's top, 100, left a push that grew with the slip)
DC_R = math.exp(-2.0 * math.pi * 10.0 / RATE)

EXCITERS = ("MALLET", "HAMMER", "PLUCK", "BOW", "BLOW", "DUST")
BODIES = ("BAR", "TINE", "STRING", "TUBE", "MODAL", "COUPLED")
MATERIALS = ("MEMB", "PLATE", "BELL", "CHIME", "GLASS")
# each body's input gain for an impulse (MALLET, HAMMER, DUST) and a pluck, and its output gain under a driven
# exciter (BOW, BLOW: the loop's own gain left alone), so every pairing lands near a 0.5 peak (measured, CHAR 0)
IN_GAIN = {"BAR": (1.35, 0.4), "TINE": (0.6, 0.5), "STRING": (22.0, 5.0), "TUBE": (22.0, 5.0),
           "MODAL": (0.34, 0.3), "COUPLED": (0.43, 0.31)}
# a DUST grain's push into the body, whatever the exciter's gains (one sample, so a string has it as it is: through the strike's
# gain it was 9 to 13 times full scale, 2026-12-21)
DUST_IN = {"BAR": 0.4, "TINE": 0.6, "STRING": 2.0, "TUBE": 2.0, "MODAL": 0.2, "COUPLED": 0.26}
# a contact shorter than this (samples) has the energy of a longer one in a string or tube, not its area: a hard strike was 1.9
LINE_CONTACT = 28
DRIVEN_OUT = {"BAR": 3.4, "TINE": 3.4, "STRING": 1.8, "TUBE": 2.0, "MODAL": 3.6, "COUPLED": 3.6}
DRIVEN_OUT_BLOW = {"BAR": 0.7, "TINE": 1.0, "STRING": 0.55, "TUBE": 1.1, "MODAL": 0.75, "COUPLED": 0.75}

# WATR's step a block (2026-12-24, a tester on 0.62-t13: "not even a subtle effect"): 0.0006 at 127 until then, a wander of about 10 cents (one
# sigma, 0.6 %). Now LO + HI x WATR: 0.004 at 127, about 70 cents (4 %), and 20 cents at 64
WATR_LO, WATR_HI = 0.0004, 0.0036

PAGES = {
    "SYN1 EXCITE": ("EXCT", "HARD", "VEL", "PRES", "SPED", "AIR", "DUST", "CLIK"),
    "SYN2 BODY": ("BODY", "TUNE", "GEOM", "MATL", "MORPH", "POS", "DAMP", "DEC"),
    "SYN3 COUPLE": ("COUP", "FDBK", "BUZZ", "BEND", "TREM", "WATR", "SPRD", "VARY"),
    "SYN4 COLOUR": ("FOLD", "LPG", "CHAR", "ATK", "REL", "LEV"),
}
CONTROLS = tuple(c for p in PAGES.values() for c in p)
CHOICES = {"EXCT": EXCITERS, "BODY": BODIES, "MATL": MATERIALS}
DEFAULTS = {"EXCT": 0, "HARD": 70, "VEL": 64, "PRES": 64, "SPED": 64, "AIR": 20, "DUST": 0, "CLIK": 0,
            "BODY": 0, "TUNE": 64, "GEOM": 40, "MATL": 0, "MORPH": 0, "POS": 30, "DAMP": 60, "DEC": 69,
            "COUP": 0, "FDBK": 0, "BUZZ": 0, "BEND": 0, "TREM": 0, "WATR": 0, "SPRD": 64, "VARY": 0,
            "FOLD": 0, "LPG": 0, "CHAR": 20, "ATK": 0, "REL": 40, "LEV": 100}

# modal bodies' ratios: the marimba's tuned bar (1 : 3.99 : 10.65, the undercut), the free bar (Euler-Bernoulli), the
# vibraphone's (1 : 4 : 10); FASCIA 1's tables for the strange ones (fascia/model.py RATIOS), first 12 modes
BAR_TUNED = (1.0, 3.99, 10.65, 20.3, 32.4, 47.0, 64.1, 83.6)
BAR_FREE = (1.0, 2.756, 5.404, 8.933, 13.345, 18.638, 24.814, 31.872)
VIBE = (1.0, 4.0, 10.0, 17.6, 27.4, 39.2, 53.0, 69.0)
TINE_RATIOS = (1.0, 6.267, 17.547)              # a cantilever (the tine), clamped at one end
TONEBAR_RATIOS = (1.0, 2.0)                       # the tonebar, tuned to the tine's fundamental and its octave


def _fascia1_sets():
    from ..fascia import model as F1          # noqa: PLC0415
    return {m: tuple(F1.RATIOS[m][:12]) for m in MATERIALS}


def knob(v) -> float:
    return min(max(float(v), 0.0), 127.0) / 127.0


def note_hz(n: float) -> float:
    return 440.0 * 2.0 ** ((n - 69.0) / 12.0)


def t60_coef(t60: float) -> float:
    """a two-pole mode's radius for a T60 in seconds"""
    return math.exp(-6.907755 / (max(t60, 1e-3) * RATE))


class Modes:
    """two-pole resonators y = a1 y1 - a2 y2 + b x, one per mode"""

    def __init__(self, f, t60, amp):
        self.n = len(f)
        self.y1 = np.zeros(self.n)
        self.y2 = np.zeros(self.n)
        self.x1 = self.x2 = 0.0
        self.set(f, t60, amp)

    def set(self, f, t60, amp):
        f = np.minimum(np.asarray(f, float), 0.45 * RATE)
        self.f = f
        w = 2.0 * math.pi * f / RATE
        r = np.array([t60_coef(t) for t in t60])
        self.a1 = 2.0 * r * np.cos(w)
        self.a2 = r * r
        self.b = np.asarray(amp, float) * np.sin(w)
        self.amp0 = np.asarray(amp, float)
        self.live = f < 0.45 * RATE - 1.0
        # bowed (2026-12-21): a zero at DC and at Nyquist, so y is the mode's velocity. The plain resonator answers a
        # steady force too (1 / (2 tan(w/2)), 58 x at 131 Hz) and the friction's slow changes came out as rumble under
        # the note. The bow's share of a mode is the same in the force and in the velocity it feels (else not passive).
        a = np.abs(np.asarray(amp, float))
        fl = np.maximum(f, 1.0)
        share = (a / max(float(a.max()), 1e-9)) * (fl.min() / fl) ** BOW_TILT
        self.bow_g = np.asarray(amp, float) * 0.5 * BOW_DRIVE * (fl.min() / fl) ** BOW_TILT * self.live
        self.phi = np.sign(np.asarray(amp, float)) * share * self.live

    def contact_vel(self) -> float:
        """the bowed body's velocity at the bow"""
        return float(np.dot(self.phi, self.y1))

    def tick_bow(self, x: float) -> float:
        y = self.a1 * self.y1 - self.a2 * self.y2 + self.bow_g * (x - self.x2)
        self.x2, self.x1 = self.x1, x
        self.y2, self.y1 = self.y1, y
        return float(np.dot(y, self.live))

    def tick(self, x: float) -> float:
        y = self.a1 * self.y1 - self.a2 * self.y2 + self.b * x
        self.y2, self.y1 = self.y1, y
        return float(np.dot(y, self.live))


class Guide:
    """a waveguide: one delay, a one-pole loss, a fractional-delay allpass (exact tune), a stiffness allpass;
    sign -1 for one closed end (TUBE: odd harmonics, the delay half the period)"""

    def __init__(self, hz, loss, bright, stiff, sign=1.0):
        period = RATE / hz * (0.5 if sign < 0 else 1.0)
        stiff_d = stiff * 0.6                   # the stiffness allpass' own delay at low frequencies, about
        d = period - 1.0 - stiff_d - 0.5        # (the loss filter's half sample)
        self.n = max(int(d), 2)
        frac = min(max(d - self.n, 0.0), 0.999)  # (|ap| < 1 always: the allpass stays stable at any pitch)
        self.ap = (1.0 - frac) / (1.0 + frac)   # first-order allpass for the fraction
        self.st = -stiff * 0.6                  # the stiffness allpass' coefficient (dispersion)
        self.buf = np.zeros(self.n + 2)
        self.i = 0
        self.loss = loss
        self.bright = bright
        self.lp = 0.0
        self.apx = self.apy = 0.0
        self.sx = self.sy = 0.0
        self.sign = sign

    def tick_bow(self, x: float, d: int) -> float:
        """bowed D samples from the end: the bow feels the wave and its inverted reflection there and pushes both, so a
        steady push cannot build up in the loop; self.vel is the string's velocity at the bow"""
        j = (self.i - d) % self.n
        self.vel = float(self.buf[self.i] - self.buf[j])
        self.buf[j] -= x
        return self.tick(x)

    def tick(self, x: float) -> float:
        out = self.buf[self.i]
        self.lp = self.lp + self.bright * (out - self.lp)          # loss: a one-pole low-pass
        v = self.lp * self.loss * self.sign
        y = self.ap * (v - self.apy) + self.apx                    # the fraction
        self.apx, self.apy = v, y
        z = self.st * (y - self.sy) + self.sx                      # the stiffness
        self.sx, self.sy = y, z
        self.buf[self.i] = z + x
        self.i = (self.i + 1) % self.n
        return out


def fold(x: float, amt: float) -> float:
    return math.sin(x * (1.0 + 6.0 * amt) * 0.5 * math.pi) if amt > 0 else x


class Voice:
    def __init__(self, params: dict, note: float, vel: float = 0.8, light: bool = False, seed: int = 1):
        p = dict(DEFAULTS)
        p.update(params)
        self.p = p
        self.k = {c: knob(p[c]) for c in CONTROLS if c not in CHOICES}
        self.exct = EXCITERS[int(p["EXCT"]) % len(EXCITERS)]
        self.body = BODIES[int(p["BODY"]) % len(BODIES)]
        self.vel = float(vel)
        self.light = light
        self.rng = np.random.default_rng(seed)
        k = self.k
        semis = (p["TUNE"] - 64) if "TUNE_W" not in p else (p["TUNE_W"] - 0x4000) / 256.0
        self.f0 = min(max(note_hz(note + semis), 8.0), 12000.0)   # (stock's TUNE reaches +-60 semitones past any note)
        self.t = 0
        self.gate = 1 << 60
        # VARY: a per-note scatter of ratios and levels (deterministic by seed)
        self.vary = k["VARY"]
        self._build()
        # exciter state
        hard = k["HARD"] * (0.5 + 0.5 * k["VEL"] * self.vel + 0.5 * (1 - k["VEL"]))
        self.contact = int(RATE * (0.004 * (0.15 / 4.0) ** hard))   # felt 4 ms -> metal 0.15 ms
        self.contact = max(self.contact, 4)
        self.fb_g = self._fb_gain()
        self.noise_n = int(RATE * (0.020 - 0.019 * k["HARD"]))
        self.pick_lp = 0.0
        self.fb = 0.0
        self.env = 0.0
        self.lpg = 0.0
        self.atk = 1.0 / max(1.0, RATE * 0.25 * k["ATK"] ** 2)
        self.rel = t60_coef(0.02 + 4.0 * k["REL"] ** 2)
        self.amp = 0.0 if k["ATK"] > 0 else 1.0
        self.released = False
        self.wander = 0.0
        self.peak_follow = 0.0
        self.dc_x = self.dc_y = 0.0
        self.body_vel = self.fb2 = self.fbh = 0.0

    # -- the bodies -------------------------------------------------------------------------------------------------
    def _ratios(self):
        k, b = self.k, self.body
        if b == "BAR":
            g = k["GEOM"]
            if g < 0.5:                              # tuned (marimba) -> vibraphone
                a, c, m = BAR_TUNED, VIBE, g * 2
            else:                                    # vibraphone -> free bar (xylophone-like, glassier)
                a, c, m = VIBE, BAR_FREE, (g - 0.5) * 2
            r = [x ** (1 - m) * y ** m for x, y in zip(a, c)]
            return r[:4] if self.light else r
        if b == "MODAL" or b == "COUPLED":
            sets = _fascia1_sets()
            i = int(self.p["MATL"]) % len(MATERIALS)
            j = (i + 1) % len(MATERIALS)
            m = k["MORPH"]
            r = [x ** (1 - m) * y ** m for x, y in zip(sets[MATERIALS[i]], sets[MATERIALS[j]])]
            n = (6 if self.light else 12) if b == "MODAL" else (4 if self.light else 8)
            return r[:n]
        return []

    def _mode_set(self, ratios, f0, base_t60):
        k = self.k
        n = len(ratios)
        jit = self.rng.uniform(-1, 1, n) * 0.02 * self.vary
        f = [f0 * r * (1 + j) for r, j in zip(ratios, jit)]
        # high modes shorter (MATL's brightness by DAMP): T60 falls with the ratio
        damp = 0.3 + 2.5 * (1 - k["DAMP"])
        t60 = [base_t60 / (r ** (damp * 0.5)) for r in ratios]
        # the strike point (POS) shapes the levels: sin(pi n pos), never quite 0
        pos = 0.03 + 0.47 * k["POS"]
        amp = [abs(math.sin(math.pi * (i + 1) * pos)) * 0.85 + 0.15 for i in range(n)]
        amp = [a / (1 + 0.15 * i) * (1 + self.rng.uniform(-0.3, 0.3) * self.vary) for i, a in enumerate(amp)]
        return f, t60, amp

    def _build(self):
        k, b = self.k, self.body
        dec = 0.08 + 12.0 * k["DEC"] ** 1.5       # (an old track's DEC, 20, rings as long as it did: DESIGN.md section 7)
        self.base_t60 = dec
        self.modes = self.modes2 = self.guide = self.guide2 = None
        self.pick = None
        if b in ("BAR", "MODAL"):
            self.ratios = self._ratios()
            self.modes = Modes(*self._mode_set(self.ratios, self.f0, dec))
        elif b == "COUPLED":
            self.ratios = self._ratios()
            self.modes = Modes(*self._mode_set(self.ratios, self.f0, dec))
            self.ratios2 = [r * 1.0 for r in self.ratios]
            f2 = self.f0 * 2 ** ((k["SPRD"] - 0.5) * 24 / 12)          # the second body, SPRD semitones away
            self.modes2 = Modes(*self._mode_set(self.ratios2, f2, dec))
            # a mode's peak gain is amp / (2 (1 - r)); COUP_K over the body's, its modes' summed
            self.g1, self.g2 = (COUP_K / float(np.sum(np.abs(m.amp0) / (2.0 * (1.0 - np.sqrt(m.a2))))) for m in (self.modes, self.modes2))
            self.back, self.cj = [0.0] * BLOCK, 0
        elif b == "TINE":
            tr = TINE_RATIOS                                # (LIGHT is the same: a mode less saves 4 %)
            f = [self.f0 * r for r in tr] + [self.f0 * r for r in TONEBAR_RATIOS]
            t60 = [dec * 1.2, dec * 0.12, dec * 0.05][:len(tr)] + [dec * 1.6, dec * 0.6]
            amp = [1.0, 0.35 * (0.3 + k["GEOM"]), 0.2 * k["GEOM"]][:len(tr)] + [0.5, 0.15]
            self.ratios = list(tr) + list(TONEBAR_RATIOS)
            self.modes = Modes(f, t60, amp)
        elif b in ("STRING", "TUBE"):
            loss = 10 ** (-3.0 / (dec * self.f0))                    # a round trip's loss for the T60
            bright = 0.15 + 0.85 * k["DAMP"]
            stiff = k["GEOM"]                                  # (LIGHT too: the DSP works the allpass either way)
            self.guide = Guide(self.f0, loss, bright, stiff, sign=-1.0 if b == "TUBE" else 1.0)
            if b == "STRING" and k["COUP"] > 0 and not self.light:  # the sympathetic string, SPRD's interval
                interval = (7, 12, 19, 24, 5, 4, 3)[int(k["SPRD"] * 6.99)]
                self.guide2 = Guide(self.f0 * 2 ** (interval / 12), loss, bright, stiff)
            self.ratios = [1.0]
            pickd = int(RATE / self.f0 * (0.05 + 0.45 * k["POS"]))
            self.pick = np.zeros(max(pickd, 1) + 1)
            self.pick_i = 0

    def _retune_block(self):
        """BEND (a drop after the strike), WATR (a slow wander): on the DSP two modes a block; here every block"""
        k = self.k
        if not self.modes or (k["BEND"] == 0 and k["WATR"] == 0):
            return
        t = self.t / RATE
        bend = k["BEND"] * 0.06 * math.exp(-t / 0.04)
        self.wander += self.rng.normal() * (WATR_LO + WATR_HI * k["WATR"]) * k["WATR"]
        self.wander *= 0.995
        for m in (self.modes, self.modes2):          # the frequencies move; the levels and decays stay as at note-on
            if m is not None:
                f = np.minimum(m.f * (1 + bend + self.wander), 0.45 * RATE)
                m.a1 = 2.0 * np.sqrt(m.a2) * np.cos(2 * math.pi * f / RATE)

    # -- the exciters -----------------------------------------------------------------------------------------------
    def _fb_gain(self) -> float:
        b, e = self.body, self.exct
        io = DRIVEN_OUT[b] if e == "BOW" else DRIVEN_OUT_BLOW[b] if e == "BLOW" else IN_GAIN[b][1 if e == "PLUCK" else 0]
        self.fb_out = self.fb_lv = self.lvh = 0.0
        self.og = DRIVEN_OUT[b] if e == "BOW" else DRIVEN_OUT_BLOW[b] if e == "BLOW" else 1.0
        self.in_gain = IN_GAIN[b][1 if e == "PLUCK" else 0]
        if self.guide is not None and e in ("MALLET", "HAMMER"):
            self.in_gain *= min(1.0, math.sqrt(self.contact / LINE_CONTACT))
            io = self.in_gain
        self.dust_g = self.vel * DUST_IN[b] / io
        return (FB_MODES if self.guide is None else FB_LINE) / io * (-1.0 if b == "TUBE" else 1.0)

    def _excite(self, body_v: float) -> float:
        k, e, t = self.k, self.exct, self.t
        v = self.vel
        x = 0.0
        if e in ("MALLET", "HAMMER"):
            n = self.contact
            if t < n:
                x = v * math.sin(math.pi * t / n) ** 1.5 / (0.72 * n)   # Hertzian: force ~ compression^1.5 (unit area)
            if e == "HAMMER" and n <= t < 2.2 * n:                   # the felt's rebound
                x = 0.25 * v * math.sin(math.pi * (t - n) / (1.2 * n)) ** 2 / (0.6 * n)
        elif e == "PLUCK":
            if t < self.noise_n:
                w = self.rng.uniform(-1, 1) * v * (1 - t / self.noise_n)
                self.pick_lp += (0.1 + 0.9 * k["HARD"]) * (w - self.pick_lp)
                x = self.pick_lp * 4.0 / math.sqrt(self.noise_n)
        # where a string or tube is picked or struck: a comb. Without it a mallet's one-sided push stayed in a STRING's
        # loop as a steady level (2026-12-21)
        if self.pick is not None and e in ("PLUCK", "MALLET", "HAMMER"):
            old = self.pick[self.pick_i]
            self.pick[self.pick_i] = x
            self.pick_i = (self.pick_i + 1) % len(self.pick)
            x = x - old
        if e == "BOW":
            if not self.released:                                # (2026-12-21: against the body's velocity, FASCIA 1's
                vt = max(BOW_V[self.body] * k["SPED"], BOW_SLOW)                 # curve; on its displacement it only pushed)
                vb = vt * min(1.0, t / (RATE * 0.05))
                dv = vb - self.body_vel
                u0, u1 = BOW_U[self.body]                          # how far past sticking it slips, whatever its speed (a
                slope = (u1 + (u0 - u1) * (1.0 - k["PRES"]) ** 2) / vt    # fixed slope left a slow heavy bow stuck: silent)
                kq = min(max(0.25 / min(max((abs(dv * slope) + 0.75) ** 4, BOW_LO), BOW_HI), 0.25 / BOW_HI), 0.245)
                x = dv * kq * (BOW_G[0] + BOW_G[1] * k["PRES"]) * v
                if BOW_WAVE and self.guide is not None:
                    x *= WAVE_X
        elif e == "BLOW":
            if not self.released:
                # (2026-12-21) the reed feels the contact velocity, as the bow. The TUBE's loop inverts: it grows where
                # the flow rises with dp (dp < 0.55); the other bodies grow where it chokes (dp past it)
                p0, p1 = BLOW_P["TUBE" if self.body == "TUBE" else "REST"]
                pres = (p0 + p1 * k["PRES"]) * min(1.0, t / (RATE * 0.03)) * (0.5 + 0.5 * v)
                dp = pres - self.body_vel
                # FASCIA 1's reed: it closes at |dp| 1 / 0.9, so the flow, and the note's level, are bounded
                x = dp * max(0.0, 1.0 - 0.9 * abs(dp)) * BLOW_X[self.body] + k["AIR"] * 0.1 * self.rng.uniform(-1, 1) * pres
        elif e == "DUST":
            pass
        if k["DUST"] > 0 and not self.released and self.rng.random() < k["DUST"] ** 2 * 0.004:
            x += self.dust_g * self.rng.uniform(0.2, 1.0)
        if k["FDBK"] > 0:                                            # the feedback path: the squeals
            # (a TUBE's line turns the sign: fed back upright it starves its own note, and whistled near 20 kHz)
            x += math.tanh(self.fbh * (1 + 30 * k["FDBK"])) * self.fb_out
        return x

    # -- the voice --------------------------------------------------------------------------------------------------
    def _mt(self, m, x: float) -> float:
        return m.tick_bow(x) if BOW_MODAL and self.exct in ("BOW", "BLOW") else m.tick(x)

    def _body(self, x: float) -> float:
        k, b = self.k, self.body
        if b in ("BAR", "MODAL"):
            y = self._mt(self.modes, x)
        elif b == "COUPLED":
            c = k["COUP"]
            j = self.cj
            self.cj = (j + 1) % len(self.back)
            y1 = self._mt(self.modes, x + c * self.g1 * self.back[j])
            cx = 0.0 if self.exct in ("BOW", "BLOW") else c * COUP_X
            y2 = self.modes2.tick(cx * x + c * self.g2 * y1)
            self.back[j] = y2
            y = y1 + y2
        elif b == "TINE":
            y = self._mt(self.modes, x)
            a = 0.2 + 2.0 * k["POS"]                                 # the pickup's offset: the bark
            y = min(max(y, -1.5), 1.5)                               # (the cubic runs away past this: a driven tine reached 1e6)
            y = y + a * y * y - 0.3 * y * y * y
        else:
            if BOW_WAVE and self.exct in ("BOW", "BLOW") and b == "STRING":
                y = self.guide.tick_bow(x, max(2, int(self.guide.n * (0.05 + 0.45 * k["POS"]))))
            else:
                y = self.guide.tick(x)
            if self.guide2 is not None:
                y += 0.3 * k["COUP"] * self.guide2.tick(0.05 * y)
        return y

    def note_off(self):
        self.released = True

    def tick(self) -> float:
        k = self.k
        if self.t % BLOCK == 0:
            om = DRIVEN_OUT[self.body] if self.exct == "BOW" else DRIVEN_OUT_BLOW[self.body] if self.exct == "BLOW" else 1.0
            self.fb_out = self.fb_g * k["FDBK"] * max(0.0, 1.0 - self.fb_lv * om / FB_TOP)
            self.lvh = max(self.fb_lv * om, self.lvh * CEIL_FALL)
            held = self.exct in ("BOW", "BLOW") or self.body != "TINE"
            tg = om * ceiling(self.lvh) if held else 1.0
            if held and self.fb_lv * self.og > CEIL_SNAP:
                self.og = CEIL_SNAP / self.fb_lv
            self.og_d = (tg - self.og) * (1.0 if self.lvh > CEIL_SNAP else CEIL_EASE) / BLOCK
            self.fb_lv = 0.0
            self._retune_block()
        if self.t >= self.gate and not self.released:
            self.note_off()
        # the feedback without its DC (it latched on a steady level: feedback_scream was all under 80 Hz), 30 Hz
        self.fbh = FB_R * (self.fbh + self.fb - self.fb2)
        body = self.fb
        if BLOW_LP and self.guide is not None:                       # the reed hears the bore after its loss (else it
            body = self.guide.lp                                     # sings at the top of the band)
        x = self._excite(math.tanh(2.0 * body) * 0.5)    # (the driven exciters see the body bounded: no runaway)
        if self.exct not in ("BOW", "BLOW"):
            x *= self.in_gain
        y = self._body(x)
        if self.exct not in ("BOW", "BLOW"):
            v = 0.0
        elif BOW_MODAL and self.modes is not None:                   # the modes' own velocity at the bow point
            v = self.modes.contact_vel()
        elif BOW_WAVE:                                               # a guide carries velocity waves
            v = (self.guide.lp if self.exct == "BLOW" else y) * TUBE_K if self.body == "TUBE" else self.guide.vel * WAVE_K
        else:                                                        # (its central difference: the old form)
            v = (y - self.fb2) * (0.5 * VEL_K)
        self.body_vel = v if self.exct == "BLOW" else math.tanh(v) * 0.5    # (the reed bounds itself)
        self.fb2 = self.fb
        self.fb = y
        self.fb_lv = max(self.fb_lv, abs(y))
        y *= self.og
        self.og += self.og_d
        if self.exct in ("BOW", "BLOW") or self.body == "TINE":      # (a pickup passes no steady level either) a driven body carries the drive's DC: a 10 Hz high-pass
            self.dc_y = y - self.dc_x + DC_R * self.dc_y
            self.dc_x = y
            y = self.dc_y
        if k["BUZZ"] > 0:                                            # a one-sided rattle
            y += k["BUZZ"] * 0.5 * max(0.0, y - 0.05 * (1 - k["BUZZ"]))
        if k["CLIK"] > 0 and self.t < 96:
            y += k["CLIK"] * self.vel * self.rng.uniform(-1, 1) * (1 - self.t / 96) * 0.5
        if k["TREM"] > 0 and self.body == "BAR":                    # the vibraphone's motor
            y *= 1 - 0.5 * k["TREM"] * (0.5 + 0.5 * math.sin(2 * math.pi * 5.5 * self.t / RATE))
        y = fold(y, k["FOLD"])
        self.peak_follow = max(abs(y), self.peak_follow * 0.9995)
        if k["LPG"] > 0:                                             # low-pass and level following the envelope
            c = 0.02 + 0.98 * min(1.0, self.peak_follow * 3) * (1 - k["LPG"]) + 0.3 * min(1.0, self.peak_follow * 3) * k["LPG"]
            self.lpg += min(c, 1.0) * (y - self.lpg)
            y = self.lpg * (1 - k["LPG"] + k["LPG"] * min(1.0, self.peak_follow * 4))
        if k["CHAR"] > 0:
            g = 1 + 8 * k["CHAR"] ** 2
            y = math.tanh(y * g) / math.tanh(g) if g > 1 else y
        if self.released:
            self.amp *= self.rel
        elif self.amp < 1.0:
            self.amp = min(1.0, self.amp + self.atk)
        self.t += 1
        return y * self.amp * (k["LEV"] / 0.787) * 0.5

    def render(self, seconds: float, gate: float | None = None) -> np.ndarray:
        n = int(seconds * RATE)
        if gate is not None:
            self.gate = int(gate * RATE)
        out = np.empty(n)
        for i in range(n):
            out[i] = self.tick()
        return out


def render_notes(params: dict, events, seconds: float, gate: float = 0.5, light: bool = False) -> np.ndarray:
    """events: (time s, note, vel); each note held `gate` seconds"""
    out = np.zeros(int(seconds * RATE))
    for i, (t0, note, vel) in enumerate(events):
        v = Voice(params, note, vel, light=light, seed=1 + i)
        s = int(t0 * RATE)
        y = v.render(seconds - t0, gate=gate)
        out[s:s + len(y)] += y[:len(out) - s]
    return out


# -- old projects (DESIGN.md section 7): a FASCIA 1 track's controls, as FASCIA 2's --------------------------------
_F1_TYPES = ("STRIKE", "BLOW", "BOW", "DUST", "PULSE", "TZFM")
_F1_BODIES = ("MEMB", "PLATE", "BAR", "VIBE", "CHIME", "BELL", "GLASS", "TUBE", "STRING", "OFF")
SAME = ("HARD", "POS", "DAMP", "COUP", "FDBK", "BUZZ", "BEND", "WATR", "VARY", "FOLD", "LPG", "CHAR", "ATK", "CLIK",
        "DEC", "GEOM", "TUNE", "TUNE_W")


def _choice(v, names):
    """a FASCIA 1 choice control: an index (the model's), or a 0..127 knob over the names (the panel's)"""
    v = int(v)
    return v if v < len(names) else min(len(names) - 1, v * len(names) // 128)


def from_fascia1(p1: dict) -> dict:
    """FASCIA 1's controls -> FASCIA 2's: the same kind of instrument, not the same sound"""
    from ..fascia import model as F1           # noqa: PLC0415
    p = {**F1.DEFAULTS, **{k: v for k, v in p1.items() if not k.startswith("_")}}
    out = {c: p[c] for c in SAME if c in p}
    ta = _F1_TYPES[_choice(p.get("TYPA", 0), _F1_TYPES)]
    ba = _F1_BODIES[_choice(p.get("BODA", 0), _F1_BODIES[:-1])]
    bb = _F1_BODIES[_choice(p.get("BODB", 9), _F1_BODIES)]
    out["EXCT"] = EXCITERS.index({"STRIKE": "MALLET", "PULSE": "MALLET", "TZFM": "MALLET", "BLOW": "BLOW",
                                  "BOW": "BOW", "DUST": "DUST"}[ta])
    if ta == "TZFM":
        out["FDBK"] = max(int(out.get("FDBK", 0)), 70)
    if ba in ("BAR", "VIBE"):
        body = "BAR"
        out["GEOM"] = 64 if ba == "VIBE" else 110
    elif ba in ("TUBE", "STRING"):
        body = ba
    else:
        body = "MODAL"
        out["MATL"] = MATERIALS.index(ba)
    if bb != "OFF" and body == "MODAL":
        body = "COUPLED"
    out["BODY"] = BODIES.index(body)
    if "MORPH" in p:
        out["MORPH"] = p["MORPH"]
    return out
