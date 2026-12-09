"""RIFT v0.56 MSTR DRIVE TAPE (the owner, 2026-12-09: "it sounds amazing"; from the renders jungle_tapeclip2_*): the
master overdrive knob drives airwindows' Tape into airwindows' ClipSoftly (both Chris Johnson's, MIT; THIRD-PARTY.md),
one knob for both, as a tester proposed ("tape in series with clip, grouped as 1 control"): at knob k, m = k / 127,
Tape's Slam is 6 m dB (Bump 0.5, its default) and ClipSoftly's input is raised 3 m dB. The owner's range: the full
knob is what his first render's half was (Slam 0..+12 dB, the clip 0..+6 dB).

This module holds the constants the DSP (dnfw.sampler.program.mtape) uses and the float64 reference it is measured
against (`process`). The reference is Tape's processReplacing at 48 kHz (TapeProc.cpp, the LinuxVST source) and
ClipSoftly's, sample for sample, with three deliberate differences:
  - sin()'s argument is held to +-pi/2 (Tape's sin of the input and of its head bump): past +3.9 dBFS Tape's sine
    folds back over; held, it stays at full. The master mix only gets there pushed far past full scale;
  - ClipSoftly's one sample of latency (a 44.1 kHz sample at 48 kHz) is left out: the same output a sample earlier;
  - no 32-bit dither (each plugin's last step: noise at -150 dB or so).
The DSP runs the same steps in float32 with polynomial sin, arcsin (Abramowitz and Stegun 4.4.45 with a square root
by reciprocal square root and Newton), 1 - cos and 1/x (a seed and Newton), so it equals its run mode (the model)
bit for bit and the reference within the likeness the gate measures."""
from __future__ import annotations

import math

SR = 48000.0
OVERALL = SR / 44100.0
SOFT = 0.618033988749894848204586
ROLL = (1.0 - SOFT) / OVERALL                 # the mid roller's IIR coefficient
HEAD_BUMP_FREQ = 0.12 / OVERALL
BUMP_GAIN = 0.5 * 0.1                         # Bump at its default, 0.5
SPIRAL_TOP = 1.2533141373155                  # sqrt(pi/2): Spiral's input held here
CLIP_SCALE = 0.9549925859                     # ClipSoftly's sine scaled to ClipOnly's level
SUPPRESS = 0.00013
ADC = 0.99                                    # ADClip's threshold


def _bq(f: float, q: float) -> tuple[float, float, float, float, float]:
    """Tape's biquads (band-pass, b1 0): (b0, b1, b2, a1, a2) as its [2], [3], [4], [5], [6]"""
    k = math.tan(math.pi * f)
    n = 1.0 / (1.0 + k / q + k * k)
    b0 = k / q * n
    return b0, 0.0, -b0, 2.0 * (k * k - 1.0) * n, (1.0 - k / q + k * k) * n


BQ_HEAD = _bq(0.0072 / OVERALL, 0.0009)       # the head bump's (Tape's biquadA/B)
BQ_IN = _bq(0.032 / OVERALL, 0.0007)          # the input's (biquadC/D)

# the knob: Slam's gain 10^(0.3 m) and the clip's 10^(0.15 m), polynomials in m (1 at m 0 exactly; max error 2.2e-8
# and 1.5e-10)
IG_POLY = (1.0, 0.6907755065942534, 0.23858630547311854, 0.05492750462382458, 0.009521886733531526,
           0.0012473033244949695, 0.0002037859936034602)
PG_POLY = (1.0, 0.34538776380477476, 0.059646359799077266, 0.006866979964017645, 0.0005931871884295376,
           4.051671517183034e-05, 2.7370041741579495e-06)
# 1 - cos a = t Q(t), t = a^2 <= (pi/2)^2 (error 1.8e-9)
OMC_POLY = (0.4999999992717051, -0.0416666577829098, 0.0013888636167446156, -2.4774167234774216e-05,
            2.629770998325302e-07)
# arcsin x = pi/2 - sqrt(1 - x) P(x), 0 <= x <= 1 (Abramowitz and Stegun 4.4.45, error 2e-8)
ASIN_POLY = (1.5707963050, -0.2145988016, 0.0889789874, -0.0501743046, 0.0308918810, -0.0170881256, 0.0066700901,
             -0.0012624911)


def knob_gains(k: int) -> tuple[float, float]:
    """(Tape's input gain, ClipSoftly's) at knob K (0..127), exactly"""
    m = min(max(k, 0), 127) / 127.0
    return 10.0 ** (0.3 * m), 10.0 ** (0.15 * m)


class Channel:
    """one channel's state, as Tape and ClipSoftly keep it (A: odd samples, B: even)"""

    def __init__(self) -> None:
        self.r = [0.0, 0.0]                   # the mid rollers B, A
        self.h = [0.0, 0.0]                   # the head bumps B, A
        self.bh = [[0.0, 0.0], [0.0, 0.0]]    # head-bump biquad states B, A
        self.bi = [[0.0, 0.0], [0.0, 0.0]]    # input biquad states D, C
        self.last = 0.0                       # ADClip's
        self.cs = 0.0                         # ClipSoftly's


def _biquad(c, s, x):
    t = x * c[0] + s[0]
    s[0] = x * c[1] - t * c[3] + s[1]
    s[1] = x * c[2] - t * c[4]
    return t


def sample(ch: Channel, x: float, n: int, ig: float, pg: float) -> float:
    """Tape then ClipSoftly on X, the channel's sample number N (its parity picks A or B), float64"""
    ph = n & 1
    hp = math.pi / 2
    dry = x
    ch.r[ph] = ch.r[ph] * (1.0 - ROLL) + x * ROLL
    hi = x - ch.r[ph]
    h = ch.h[ph] + x * 0.05
    h -= h * h * h * HEAD_BUMP_FREQ
    h = math.sin(max(-hp, min(hp, h)))
    h = math.asin(max(-1.0, min(1.0, _biquad(BQ_HEAD, ch.bh[ph], h))))
    ch.h[ph] = h
    y = math.sin(max(-hp, min(hp, x)))
    y = math.asin(max(-1.0, min(1.0, _biquad(BQ_IN, ch.bi[ph], y))))
    ground = dry - y
    y *= ig
    a = min(abs(hi) * 1.57079633, 1.57079633)
    a = 1.0 - math.cos(a)
    if hi > 0:
        y -= a
    if hi < 0:
        y += a
    y = max(-SPIRAL_TOP, min(SPIRAL_TOP, y))
    y = math.sin(y * abs(y)) / (abs(y) if y != 0.0 else 1.0)
    sup = (1.0 - abs(y)) * SUPPRESS
    for k in (0, 1):
        if ch.h[k] > sup:
            ch.h[k] -= sup
        if ch.h[k] < -sup:
            ch.h[k] += sup
    y += ground
    y += (ch.h[0] + ch.h[1]) * BUMP_GAIN
    L = ch.last
    if L >= ADC:
        L = ADC * SOFT + y * (1.0 - SOFT) if y < ADC else ADC
    if L <= -ADC:
        L = -ADC * SOFT + y * (1.0 - SOFT) if y > -ADC else -ADC
    if y > ADC:
        y = ADC * SOFT + L * (1.0 - SOFT) if L < ADC else ADC
    if y < -ADC:
        y = -ADC * SOFT + L * (1.0 - SOFT) if L > -ADC else -ADC
    ch.last = y
    y = max(-ADC, min(ADC, y))
    s = y * pg
    sp = 1.0 if abs(s) < 1.0 else 1.0 / abs(s)
    s = max(-1.57079633, min(1.57079633, s))
    s = math.sin(s) * CLIP_SCALE
    s = s * sp + ch.cs * (1.0 - sp)
    ch.cs = s
    return s


def process(x, knobs, block: int = 32):
    """the reference on a stereo float array X (n x 2), KNOBS a knob a block (or one for all), the gains gliding from
    the last block's to this one's over each block as the DSP's do (the first block starts at its own)"""
    import numpy as np
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    nb = (n + block - 1) // block
    if isinstance(knobs, int):
        knobs = [knobs] * nb
    chs = [Channel(), Channel()]
    out = np.zeros_like(x)
    prev = None
    for b in range(nb):
        ig, pg = knob_gains(knobs[b])
        g0 = prev if prev is not None else (ig, pg)
        prev = (ig, pg)
        for c in (0, 1):
            gi, gp = g0
            di, dp = (ig - g0[0]) / 64.0, (pg - g0[1]) / 64.0
            if c == 1:                         # the DSP glides over the block's 64 words, L then R
                gi, gp = gi + 32 * di, gp + 32 * dp
            for j in range(block):
                i = b * block + j
                if i >= n:
                    break
                gi += di
                gp += dp
                out[i, c] = sample(chs[c], x[i, c], j, gi, gp)
    return out
