"""RESONATOR, expanded (audition model, owner 2026-12-01): RESONATOR's core as RIFT shipped it until v0.9
(24 modal resonators: STRC harmonic -> bar -> plate, BRIT, DAMP, POS, EXCT mallet <-> noise, HIT, LEV; the
formulas of dnfw.rings.live, here in float64), unchanged, plus:

  HAMR  a real grand's hammer: the first 45 ms of a Kawai note (VCSL, CC0), read at the note's ratio, level 0..1
  FELT  fabric damping: a softer, wider strike, the high partials soaked up faster, a quick early loss of energy,
        and a faint irregular fuzz on the decay (the felt's fibres), the hammer dulled with it
  STIF  string stiffness: the partials stretched (a piano's inharmonicity)
  UNIS  a second string a few cents off: beating and a two-stage decay
  SNAP  a snappy amplitude envelope (0: off)
  DROP  a pitch drop on the strike, DTIM its time
  CHIM  the high grand's ping: stretched partials 2..5 (B 0.002..0.008), mostly the 2nd, at the strike, gone in
        0.1..0.35 s; strongest from C6 up, softened by FELT (measured from Salamander's C6 and F#6, Grain Piano's);
        with the hammer's plunk under it: the soundboard's low modes and a short low knock (owner 2026-12-02)
  VSNS  velocity to level and brightness
"""
from __future__ import annotations

import math
import pathlib
import wave

import numpy as np

FS = 48000
MODES = 24
VCSL = pathlib.Path("/home/claude/sgossner/vcsl/Chordophones/Zithers/Grand Piano, Kawai/Sustains")

DEFAULTS = dict(TUNE=64, STRC=0, BRIT=127, DAMP=127, POS=64, EXCT=64, HIT=100, LEV=100,
                HAMR=0, FELT=0, STIF=0, UNIS=0, SNAP=0, DROP=0, DTIM=40, VSNS=64, CHIM=0)


def anchors():
    n = np.arange(1, MODES + 1)
    harmonic = n.astype(float)
    bar = ((2 * n + 1) / 3.0) ** 2
    bar = bar / bar[0]
    plate = np.array([1.0, 1.594, 2.136, 2.296, 2.653, 2.918, 3.156, 3.501, 3.600, 4.060, 4.154,
                      4.601, 4.832, 5.131, 5.412, 5.651, 5.937, 6.164, 6.415, 6.749, 6.976, 7.244,
                      7.470, 7.735])
    return [12 * np.log2(a) for a in (harmonic, bar, plate)]


ANCH = anchors()


def _read_wav(p):
    with wave.open(str(p)) as w:
        n, ch, sw, fr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(n)
    if sw == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3)
        x = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        x = np.where(x >= 1 << 23, x - (1 << 24), x) / float(1 << 23)
    else:
        x = np.frombuffer(raw, np.int16) / 32768.0
    x = x.reshape(-1, ch).mean(axis=1)
    if fr != FS:
        t = np.arange(int(len(x) * FS / fr)) * fr / FS
        x = np.interp(t, np.arange(len(x)), x)
    return x


NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def hammer(note: float, length=0.045, fade=0.015):
    """the attack of the nearest Kawai sample (C and F# are sampled), at the note's ratio"""
    best = None
    for f in VCSL.glob("GPiano_sus_*_v4_rr1_Player.wav"):
        nm = f.name.split("_")[2]
        k, o = (nm[:2], nm[2:]) if "#" in nm else (nm[:1], nm[1:])
        n = 12 * (int(o) + 2) + NAMES.index(k)       # (VCSL names C4 the 523 Hz C: MIDI 72)
        if best is None or abs(n - note) < abs(best[0] - note):
            best = (n, f)
    x = _read_wav(best[1])
    on = np.argmax(np.abs(x) > 0.02 * np.max(np.abs(x)))
    x = x[max(0, on - 24):]
    ratio = 2 ** ((note - best[0]) / 12)
    m = int(length * FS)
    t = np.arange(m) * ratio
    y = np.interp(t, np.arange(len(x)), x, right=0.0)
    nf = int(fade * FS)
    y[-nf:] *= np.cos(np.linspace(0, np.pi / 2, nf)) ** 2
    return y / (np.max(np.abs(y)) + 1e-9), best[1]


def u(v):
    return min(max(v, 0), 127) / 127.0


def render(knobs: dict, note: float, seconds: float, vel: int = 110, seed: int = 1) -> np.ndarray:
    k = dict(DEFAULTS)
    k.update(knobs)
    rng = np.random.default_rng(seed)
    n = int(seconds * FS)
    pitch = min(max(note + (k["TUNE"] - 64), 0), 127)
    st = k["STRC"] / 127.0
    b = 0.15 + 0.8 * u(k["BRIT"])
    kd = u(k["DAMP"])
    l0 = math.log2(6.91 / 4800.0) - kd * math.log2(120.0)
    kexp = (1 - b) * 1.3 + 0.2
    pos = 0.02 + 0.48 * u(k["POS"])
    mix = u(k["EXCT"])
    hit = k["HIT"] / 100.0
    lev = k["LEV"] / 100.0
    felt = u(k["FELT"]) ** 1.2
    vel_ = vel / 127.0
    vs = u(k["VSNS"])
    vgain = (1 - vs) + vs * vel_ ** 1.5
    if st <= 0.5:
        frac, a0, a1_ = st * 2, 0, 1
    else:
        frac, a0, a1_ = st * 2 - 1, 1, 2
    semi = ANCH[a0] + frac * (ANCH[a1_] - ANCH[a0])
    # STIF: a piano's stretch, n sqrt(1 + B n^2) / sqrt(1 + B)
    B = 0.0012 * u(k["STIF"]) ** 2
    nn = np.arange(1, MODES + 1)
    semi = semi + 12 * np.log2(np.sqrt(1 + B * nn ** 2) / np.sqrt(1 + B))
    tilt = (0.6 + 0.4 * b) ** np.arange(MODES)
    tilt = tilt * (1 - felt * 0.85 * (np.arange(MODES) / (MODES - 1)) ** 0.8)        # the felt: a softer strike
    tilt = tilt * (vel_ ** (vs * 0.08 * np.arange(MODES)))                             # VSNS: brighter when harder
    amp = np.sin(np.pi * nn * pos) * tilt
    lr = semi / 12.0
    L = l0 + kexp * lr
    alpha = 2.0 ** L                                       # -ln R a sample
    alpha = alpha * (1 + felt * 5.0 * (np.arange(MODES) / (MODES - 1)) ** 1.5)          # the felt soaks up the highs
    # UNIS: each mode twice, the second a few cents off (more for the higher ones)
    cents = 0.0 if k["UNIS"] == 0 else u(k["UNIS"]) * 6.0
    sets = [(semi, amp, 1.0)] + ([(semi + cents / 100 * (1 + 0.05 * nn), amp, 1.0)] if cents else [])
    # the exciter (rings.live's: a half-cosine mallet, a 12 ms noise burst through a one-pole)
    d = 1 - b
    width = (0.0004 * FS + 0.008 * FS * d * d) * (1 + 3 * felt)
    exc = np.zeros(n)
    m = int(width)
    exc[:m] = np.sin(np.pi * np.arange(m) / width) * min(24 / width, 1.0)
    nz = rng.uniform(-1, 1, 576) * np.exp(-np.arange(576) / 144)
    a_lp = min((b * b * 12000 + 300) * (1 - 0.8 * felt) * 2 * math.pi / FS, 1.0)
    lp, nlp = 0.0, np.zeros(576)
    for i in range(576):
        lp += a_lp * (nz[i] - lp)
        nlp[i] = lp
    exc[:576] = (1 - mix) * exc[:576] + mix * 0.5 * nlp
    exc *= hit * vgain
    # the hammer (HAMR): direct, and a little into the strings
    hm = np.zeros(n)
    if k["HAMR"] > 0:
        h, _src = hammer(pitch)
        if felt > 0:                                       # felt: dulled and quieter
            lpk, a = 0.0, 1 - felt * 0.85
            for i in range(len(h)):
                lpk += a * (h[i] - lpk)
                h[i] = lpk
            h *= 1 - 0.5 * felt
        hm[:len(h)] = h[:n] * u(k["HAMR"]) * vgain
        exc[:len(h)] += 0.02 * hm[:len(h)]
    # DROP: the pitch falls DROP (0..24 semitones) to the note over DTIM
    drop = 24 * u(k["DROP"]) ** 1.3
    tau_d = 0.002 * 2 ** (u(k["DTIM"]) * 8)
    out = np.zeros(n)
    blk = 32
    for sem, amp_s, g in sets:
        y1 = np.zeros(MODES)
        y2 = np.zeros(MODES)
        for b0 in range(0, n, blk):
            t = b0 / FS
            q = pitch + sem + (drop * math.exp(-t / tau_d) if drop > 0 else 0.0)
            hz = 440 * 2 ** ((q - 69) / 12)
            live = hz < 0.45 * FS
            w = 2 * np.pi * np.minimum(hz, 0.45 * FS) / FS
            a_t = alpha
            if felt > 0:                                   # the early loss: the felt takes energy in the first 40 ms
                a_t = alpha * (1 + felt * 6 * math.exp(-t / 0.04))
            R = np.exp(-a_t)
            c1, c2, cb = 2 * R * np.cos(w), R * R, amp_s * np.sin(w) * live
            x = exc[b0:b0 + blk]
            for i in range(len(x)):
                y = c1 * y1 - c2 * y2 + cb * x[i]
                y2, y1 = y1, y
                out[b0 + i] += g * y.sum()
    asum = np.abs(amp).sum() * len(sets)
    gain = lev * 0.12 / (1 + 0.25 * asum) * 2 ** ((pitch - 60) / 24) * 4.0
    out = out * gain
    if felt > 0:                                           # the fibres: a faint, slow, irregular grain on the decay
        env = np.abs(out)
        sm = np.convolve(env, np.ones(480) / 480, mode="same")
        nz2 = rng.normal(0, 1, n)
        lpz, z = 0.0, np.zeros(n)
        az = 2 * math.pi * 1200 / FS
        for i in range(n):
            lpz += az * (nz2[i] - lpz)
            z[i] = lpz
        out = out * (1 + felt * 0.10 * np.convolve(rng.normal(0, 1, n), np.ones(2400) / 2400 * 40, mode="same"))
        out = out + felt * 0.03 * sm * z
    if k["CHIM"] > 0:                                      # CHIM: the high grand's ping
        c = u(k["CHIM"])
        tt = np.arange(n) / FS
        f0 = 440 * 2 ** ((pitch - 69) / 12)
        Bc = 0.002 + 0.006 * c
        reg = min(max((pitch - 60) / 24.0, 0.0), 1.0) ** 0.7     # strongest from C6 (84) up, faint at C4
        w_ = (0.15 + 0.85 * reg) * c * (vel_ ** 1.2) * (1 - 0.8 * felt)
        # the note's own decay: the smoothed envelope of the modes, so the ping follows DAMP and the felt
        env = np.sqrt(np.convolve(out ** 2, np.ones(240) / 240, mode="same")) * math.sqrt(2)
        ch = np.zeros(n)
        # (measured on Salamander's C6 and F#6: the 2nd within a few dB of the fundamental all through, growing a
        # little against it as the note goes on; the 3rd swelling to about -14 dB by 80 ms; the 4th about -25 dB)
        for nn_, a_, rise, fall in ((2, 0.80, 0.25, 0.0), (3, 0.10, 0.03, 0.4), (4, 0.03, 0.0, 0.10), (5, 0.012, 0.0, 0.06)):
            fn = f0 * nn_ * math.sqrt(1 + Bc * nn_ * nn_) / math.sqrt(1 + Bc)
            if fn >= 0.45 * FS:
                continue
            g = np.full(n, a_)
            if nn_ == 2:
                g = a_ * (0.65 + 0.35 * (1 - np.exp(-tt / rise)))   # the 2nd grows against the fundamental
            elif rise > 0:
                g = g * (1 - np.exp(-tt / rise))
            if fall > 0:
                g = g * np.exp(-tt / fall)
            ch += g * np.sin(2 * np.pi * fn * tt + rng.uniform(0, 2 * np.pi))
        out = out + ch * env * w_
        # the plunk behind the ping (owner 2026-12-02: "too chimy ... doesnt have the heavier plunk of the hammer"):
        # the hammer's knock through the soundboard, under the note. Measured on Grain Piano's C6 and F#6
        # (Salamander): 40..800 Hz holds 7..9 dB more of the strike's first 30 ms than the ping alone, and stays
        # 20..40 dB above it to 120 ms and on (the board's low modes ringing). A few damped board modes and a
        # short low noise thump, struck with the note, at the note's velocity; the felt softens it less than
        # the ping (it is the hammer's mass, not its surface).
        pk = c * (vel_ ** 1.0) * (0.35 + 0.65 * reg) * (1 - 0.3 * felt)
        thump = np.zeros(n)
        for fb_, ab_, tb_ in ((92.0, 1.0, 0.30), (147.0, 0.8, 0.22), (231.0, 0.6, 0.16), (338.0, 0.5, 0.12),
                              (517.0, 0.55, 0.10), (611.0, 0.45, 0.09), (742.0, 0.45, 0.08), (883.0, 0.35, 0.06)):
            thump += ab_ * np.exp(-tt / tb_) * np.sin(2 * np.pi * fb_ * tt + rng.uniform(0, 2 * np.pi))
        nz = rng.normal(0, 1, n)
        lp, kn_ = 0.0, np.zeros(min(n, int(0.06 * FS)))
        al = 2 * math.pi * 350 / FS
        for i in range(len(kn_)):
            lp += al * (nz[i] - lp)
            kn_[i] = lp
        thump[:len(kn_)] += 2.5 * kn_ * np.exp(-np.arange(len(kn_)) / FS / 0.012)
        att = 1 - np.exp(-tt / 0.0015)                     # no click on the first sample
        rms_note = math.sqrt(float(np.mean(out[:int(0.03 * FS)] ** 2))) + 1e-9
        thump = thump * att / (math.sqrt(float(np.mean(thump[:int(0.03 * FS)] ** 2))) + 1e-9) * rms_note
        out = out + thump * pk * 0.55
    out = out + hm * lev * 0.5
    if k["SNAP"] > 0:                                      # the snappy envelope: 2 s at 1 -> 4 ms at 127
        tau = 2.0 * 2 ** (-u(k["SNAP"]) * 9)
        out = out * np.exp(-np.arange(n) / FS / tau)
    return np.tanh(out * 1.2) / 1.2
