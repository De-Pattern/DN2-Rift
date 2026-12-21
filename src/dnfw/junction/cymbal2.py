"""JUNCTION CYMBAL 2, the sound: the design model (docs/fascia2/CYMBAL.md), float64, block-wise as the DSP will run it.

Six square oscillators (SPAN, SHIM, WARP), a hysteretic junction (CHAOS), two LC band-passes (IND, CAP, TIN, RING,
COUP), a diode (DIOD), the stick and the wash (PNCH, DEC, LEAK), read where PROBE says. Every knob is read at the hit,
as JUNCTION reads its knobs. `render(secs, note, vel, light=False, **knobs)` with the knobs 0..127 by name.
"""

from __future__ import annotations

import math

import numpy as np

FS = 48000.0
SUB = 32
TIGHT = (1.0, 1.4848, 1.6164, 1.9242, 2.4697, 3.0505)     # an 808's six square oscillators, as ratios
WIDE = (1.0, 1.73, 2.41, 3.17, 4.43, 5.97)                  # wider, a gong's
DEFAULTS = {"TUNE": 64, "PNCH": 70, "DEC": 70, "TIN": 64, "SHIM": 30, "SPAN": 30, "RING": 50,
            "CHAOS": 20, "IND": 64, "CAP": 64, "WARP": 40, "COUP": 30, "DIOD": 30, "LEAK": 64, "PROBE": 64,
            "QNTY": 64, "MORPH": 0}


def _k(v) -> float:
    return min(max(float(v), 0.0), 127.0) / 127.0


class SVF:
    """a state-variable band-pass (Chamberlin), its coefficients at the hit"""

    def __init__(self, fc: float, q: float):
        fc = min(max(fc, 40.0), 0.2 * FS)
        self.f = 2.0 * math.sin(math.pi * fc / FS)
        self.q = 1.0 / max(q, 0.5)
        self.lo = self.bp = 0.0

    def tick(self, x: float) -> float:
        hi = x - self.lo - self.q * self.bp
        self.bp += self.f * hi
        self.lo += self.f * self.bp
        return self.bp


class Cymbal:
    def __init__(self, note: float = 60.0, vel: float = 1.0, light: bool = False, seed: int = 1, **kw):
        p = dict(DEFAULTS)
        p.update(kw)
        k = {c: _k(v) for c, v in p.items() if c in DEFAULTS}
        self.k = k
        self.vel = vel
        self.rng = np.random.default_rng(seed)
        semis = (p["TUNE"] - 64) if "TUNE_W" not in p else (p["TUNE_W"] - 0x4000) / 256.0
        base = 330.0 * 2 ** ((note - 60 + semis) / 12)
        base = min(max(base, 60.0), 4000.0)
        span = k["SPAN"]
        ratios = [a ** (1 - span) * b ** span for a, b in zip(TIGHT, WIDE)]
        if light:
            ratios = ratios[:4]
        self.inc = np.array([base * r / FS for r in ratios])
        self.ph = self.rng.uniform(0, 1, len(ratios))
        self.n = len(ratios)
        self.shim = k["SHIM"] * 0.004                       # alternate pairs' slow detune
        self.shim_ph = 0.0
        self.warp = k["WARP"]
        self.chaos = k["CHAOS"]
        self.state = 1.0                                     # the junction (a Schmitt trigger)
        # the two LC band-passes: f = 1 / (2 pi sqrt(L C)); IND and CAP each over two octaves
        lc = 2 ** (-2.0 * (k["IND"] - 0.5)) * 2 ** (-1.2 * (k["CAP"] - 0.5))
        q = 1.5 + 10 * k["RING"] ** 2 + (25.0 if p["RING"] > 96 else 0.0)
        self.lo = SVF(2500.0 * lc, q * (1 + 0.5 * k["CAP"]))
        self.hi = None if light else SVF(min(4800.0 * lc * (1 + 0.6 * k["TIN"]), 0.2 * FS), q)
        self.tin = 0.15 + 0.7 * k["TIN"]
        self.coup = k["COUP"]
        self.diod = k["DIOD"]
        dec = 0.06 + 1.5 * k["DEC"] ** 2 * (0.6 + 0.4 * (1 - k["QNTY"]) + 0.4 * k["QNTY"] * vel)
        self.g_lo = math.exp(-6.9 / (dec * FS))
        self.g_hi = math.exp(-6.9 / (dec * (0.25 + 0.75 * (1 - k["LEAK"])) * FS))
        self.e_lo = self.e_hi = vel
        self.pnch = k["PNCH"] * vel
        self.probe = k["PROBE"]
        self.t = 0
        self.dc = 0.0

    def tick(self) -> float:
        k = self.k
        self.shim_ph += 0.7 / FS
        det = self.shim * math.sin(2 * math.pi * self.shim_ph)
        sq = np.where(self.ph < 0.5, 1.0, -1.0)
        s = 0.0
        for i in range(0, self.n, 2):                        # pairs: the second warped by the first (an XOR-like ring)
            a = sq[i]
            b = sq[i + 1] if i + 1 < self.n else 0.0
            s += a + b * (1 - self.warp) + self.warp * a * b
        s /= self.n
        # CHAOS: a Schmitt trigger on the sum, fed back into the phases
        if self.chaos > 0:
            if self.state > 0 and s < -0.3:
                self.state = -1.0
            elif self.state < 0 and s > 0.3:
                self.state = 1.0
            fb = self.chaos * 0.02 * self.state
        else:
            fb = 0.0
        inc = self.inc * (1 + det * np.array([1 if i % 2 else -1 for i in range(self.n)])) + fb * self.inc
        self.ph = (self.ph + inc) % 1.0
        stick = 0.0
        if self.t < 144:                                    # the stick: 3 ms of noise
            stick = self.pnch * self.rng.uniform(-1, 1) * (1 - self.t / 144) * 2.0
        lo = self.lo.tick(s * self.e_lo)
        hi = self.hi.tick((s + stick) * self.e_hi + self.coup * lo) * self.tin if self.hi else stick * 0.3
        y = lo + hi
        if self.diod > 0:                                   # an asymmetric diode
            y = y + self.diod * (max(y, 0.0) ** 2 * 2.0 - 0.3 * min(y, 0.0) ** 2)
        raw = s * self.e_lo * 0.3
        pr = self.probe                                     # PROBE: the low band -> the sum -> the raw squares
        if pr < 0.5:
            out = lo * 1.5 * (1 - 2 * pr) + y * 2 * pr
        else:
            out = y * (2 - 2 * pr) + raw * (2 * pr - 1)
        self.e_lo *= self.g_lo
        self.e_hi *= self.g_hi
        self.dc += 0.002 * (out - self.dc)
        self.t += 1
        return math.tanh((out - self.dc) * 1.5) * 0.6

    def render(self, secs: float) -> np.ndarray:
        n = int(secs * FS)
        return np.array([self.tick() for _ in range(n)])


def render(secs: float = 1.0, note: float = 60.0, vel: float = 1.0, light: bool = False, **kw) -> np.ndarray:
    return Cymbal(note, vel, light, **kw).render(secs)
