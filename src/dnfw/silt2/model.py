"""SILT 2's model (docs/silt2/DESIGN.md): one line, one friction, four materials. Plain Python (floats), so PyPy renders it quickly.

A voice is a gesture program that drives a primary (FIBER, SKIN and FLUID are the same line with other data; SILT is four modes hit by
particles) and up to four players on the same line. Coefficients are worked out once a 32-sample block. The panel is SILT 1's.

The DSP-exact voice (live.py) is this same code on another arithmetic, Voice.A: float32 and the SHARC's own exp2, sine, reciprocal. So nothing
here divides by a variable or calls libm but through A, and an expression is written in the order the DSP is to work it."""
from __future__ import annotations

import math

FS, SUB = 48000.0, 32
DT = SUB / FS
TAU = 2.0 * math.pi
CONTROLS = ("PART", "TENS", "MASS", "COHE", "VISC", "GRAIN", "DENS", "BODY", "PRESS", "SPEED", "POS", "ROSIN", "SCRAP", "SNAP", "AIR",
            "INST", "SPREAD", "VOICES", "DRIFT", "VIBR", "GLISS", "FORM", "ROUGH", "MORPH", "MAT", "GEST", "MODE", "DIST", "LOOP",
            "SHAPE", "TUNE", "QUAL")
MATS = ("FIBER", "SILT", "SKIN", "FLUID")
GESTS = ("BOW", "SCRAPE", "STACC", "TREMO", "SPICC", "LEGNO", "GLISS", "FRACT", "SWELL", "QUAKE")
MODES = ("SOLO", "MASS", "MASS-8", "SWARM")
DISTS = ("NARROW", "WIDE", "BIMODAL", "ASYM")
LOOPS = ("OFF", "1/16", "1/8", "1/4", "FREE")
SHAPES = ("SOFT", "LINEAR", "EXP", "CHAOTIC")
TUNES = ("FREE", "SCALE", "MICRO", "HARM")
QUALS = ("ECO", "NORMAL", "DEEP")
CHOICES = dict(MAT=MATS, GEST=GESTS, MODE=MODES, DIST=DISTS, LOOP=LOOPS, SHAPE=SHAPES, TUNE=TUNES, QUAL=QUALS)
DEFAULTS = dict(PART=42, TENS=66, MASS=53, COHE=70, VISC=43, GRAIN=55, DENS=28, BODY=74, PRESS=60, SPEED=64, POS=30, ROSIN=64, SCRAP=10,
                SNAP=40, AIR=10, INST=20, SPREAD=0, VOICES=64, DRIFT=20, VIBR=30, GLISS=64, FORM=40, ROUGH=10, MORPH=0, MAT=0, GEST=0,
                MODE=0, DIST=0, LOOP=0, SHAPE=1, TUNE=0, QUAL=1)
FIBER, SILT, SKIN, FLUID = range(4)
BOW, SCRAPE, STACC, TREMO, SPICC, LEGNO, GLISS, FRACT, SWELL, QUAKE = range(10)
PLAYERS = 4
LINE, PLINE = 2048, 1024                   # words of the primary's line (24 Hz) and of a player's: powers of two, whole blocks
REL = 1.0 / (1.5 * FS)                     # the release: a fade over 1.5 s under the body's own ring
AMP_ON, AMP_OFF = 1.0 - 0.99 ** SUB, 1.0 - (1.0 - REL) ** SUB    # a block's part of the way
ENV_UP, ENV_DOWN, LVL = 1.0 - 0.98 ** SUB, 1.0 - 0.9985 ** SUB, 0.999 ** SUB
E_UP, E_DOWN = 1.0 - 0.99 ** SUB, 1.0 - 0.9994 ** SUB
REST = 1e-8                                # the output's power, followed, under which a released voice rests (-80 dB)
OUT = {FIBER: 1.25, SILT: 0.5, SKIN: 0.6, FLUID: 0.35}
SUNG = {FIBER: 0.0, SILT: 1.0, SKIN: 2.0, FLUID: 2.5}       # and more while it is bowed: they were 12 to 20 dB under their strikes
RUB = {SKIN: 3.5, FLUID: 3.5}               # the friction's force into an elastic or a molten body (under 1.6 it does not sing)
SLIP = {FIBER: (0.92, 0.7), SILT: (0.92, 0.7), SKIN: (1.3, 0.4), FLUID: (1.3, 0.4)}   # how far past sticking, PRESS 0; its fall by 127
DC_R = 1.0 - TAU * 8.0 / FS
LOG2E = 1.0 / math.log(2.0)
PNORM = [1.6 / (math.sqrt(n) + 1.0) for n in range(PLAYERS + 1)]
HARM = (1200.0, 702.0, 1902.0, 2400.0)


def panel(**kw):
    p = dict(DEFAULTS)
    for k, v in kw.items():
        p[k] = CHOICES[k].index(v) if isinstance(v, str) else v
    return p


def clip(x, a, b):
    return a if x < a else b if x > b else x


class Libm:
    """the model's arithmetic: doubles and libm"""
    f, unit = float, 1.0                                    # UNIT: 1 / soft's slope at 0, for a loop
    soft, sqrt, floor, tan = math.tanh, math.sqrt, math.floor, math.tan
    exp2 = staticmethod(lambda x: 2.0 ** x)
    recip = staticmethod(lambda x: 1.0 / x)
    flq = staticmethod(lambda x: x)
    recip2 = recip                                          # (the DSP's, a step shorter: a grip to 0.02 %)
    sint = staticmethod(lambda x: math.sin(TAU * x))         # of turns

    @staticmethod
    def rot(r, x):
        """a mode's coefficients: radius R, X turns a sample"""
        return r * math.cos(TAU * x), r * math.sin(TAU * x)


def curve(A, x, shape):
    x = clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x) if shape == 0 else x * x * A.sqrt(x) if shape == 2 else x


class Rng:
    def __init__(self, seed, f=float):
        self.s, self.f = (seed & 0xFFFFFFFF) or 1, f

    def bi(self):
        s = self.s
        s ^= (s << 13) & 0xFFFFFFFF
        s ^= s >> 17
        s ^= (s << 5) & 0xFFFFFFFF
        self.s = s
        return self.f(s - 4294967296 if s & 0x80000000 else s) * 4.656612873077393e-10

    def u(self):
        return 0.5 * self.bi() + 0.5


class Wander:
    """about +-1, leaking toward fresh noise at rate K a second"""

    def __init__(self):
        self.x = self.y = 0.0

    def step(self, k, rng):
        self.y += (rng.bi() * 1.7 - self.y) * min(1.0, 2.0 * k * DT)
        self.x += (self.y - self.x) * min(1.0, k * DT)
        return self.x


class Mode:
    """a mode of the matter or of the body: its state, its rotation, its share of the drive; RATIO and AMP its own constants"""

    def __init__(self, ratio, amp, num=0.0):
        self.re = self.im = self.cr = self.ci = self.w = self.off = 0.0
        self.ratio, self.amp, self.num = ratio, amp, num


class Line:
    """the one loop: a delay read with a fraction, a one-pole loss, a gain (its sign the octave), NAP all-passes, a DC drain, a limited
    write. TAP > 0: bowed part-way along, the friction pushing the wave and its reflection there (one line for a string's two segments)"""

    dp = 0.995                                              # the drain's pole: a loop's own offset let out (a player's: its own)

    def __init__(self, n, flq=lambda x: x):
        self.flq = flq                                      # the DSP's flush: nothing decays to a denormal
        self.b, self.n, self.w = [0.0] * n, n, 0
        self.lp = self.dx = self.dy = self.bow = self.a = self.v = 0.0
        self.ap = [0.0] * 4
        self.d = self.dd = self.c = self.g = self.k = 0.0
        self.nap, self.drain = 0, True

    def length(self, d):
        """the loop's length glides there over the block: a step in it is a click (MORPH's fragments, 2026-12-22)"""
        if not self.d:
            self.d = d
        self.dd = (d - self.d) / SUB

    def read(self):
        """what comes round, self.d samples old, through the loss, the stretch and the drain: into self.v"""
        b, n, w = self.b, self.n, self.w
        d = self.d = self.d + self.dd
        i = int(d)
        r = w - i
        if r < 0:
            r += n
        q = r - 1 if r else n - 1
        a = self.a = b[r] + (b[q] - b[r]) * (d - i)
        self.lp = self.flq(self.lp + (a - self.lp) * self.c)
        x = self.lp * self.g
        if self.nap:
            ap, k = self.ap, self.k
            for j in range(0, 2 * self.nap, 2):
                y = k * (x - ap[j + 1]) + ap[j]
                ap[j], ap[j + 1] = x, y
                x = y
        if self.drain:
            y = x - self.dx + self.dp * self.dy
            self.dx, self.dy = x, y
            x = y
        self.v = x
        return x

    def tap(self, d):
        r = self.w - d
        return r + self.n if r < 0 else r

    def write(self, x):
        self.b[self.w] = self.flq(clip(x, -2.0, 2.0))
        self.w = self.w + 1 if self.w + 1 < self.n else 0


def friction(A, dv, slope, offset):
    """RESIN's bow: 1 while it sticks, falling as the fourth power of the slip"""
    y = abs(dv) * slope + offset
    y *= y
    y *= y
    return 1.0 if y < 1.0 else A.recip(y)


def player(A, Q, U, Z, S, rub, tq, att, slope, offset, scn, touch):
    """a player's line over the block, the drive U, added to S; RUB: its bow (speed, attack, slope, offset, scratch, touch), on the noise Z.
    The bow's speed is a line over the block, its touch the block's"""
    if rub:
        Q.bow = A.flq(Q.bow)
        db, on = (tq - Q.bow) * att, min(1.0, abs(Q.bow) * touch)
    Q.dy = A.flq(Q.dy)
    for i in range(SUB):
        v = Q.read()
        x = U[i]
        if rub:
            Q.bow = Q.bow + db
            dv = Q.bow - v
            y = abs(dv) * slope + offset
            y *= y
            y *= y
            q = A.recip2(max(y, 1.0))
            x = x + (dv * q + Z[i] * scn * (1.0 - q)) * on
        Q.write(v + x)
        S[i] = S[i] + Q.a


def string(A, L, U, Z, G, Y, X, tap, tq, att, slope, offset, scn, touch, rough):
    """FIBER's line, bowed part-way along: the friction pushes the wave and its reflection there"""
    db, on = (tq - L.bow) * att, min(1.0, abs(L.bow) * touch)
    b = L.b
    for i in range(SUB):
        v = L.read()
        r = L.tap(tap)
        L.bow = L.bow + db
        dv = L.bow - v + b[r]
        y = abs(dv) * slope + offset
        y *= y
        y *= y
        q = A.recip2(max(y, 1.0)) * (1.0 + rough * Z[i])
        nv = (dv * min(q, 1.0) + G[i] * scn * (1.0 - q)) * on + U[i]
        b[r] = A.flq(clip(b[r] - nv, -2.0, 2.0))
        L.write(v + nv)
        Y[i], X[i] = -L.a, nv


def elastic(A, L, U, Z, Y, X, rub, skin, tq, att, slope, offset, scn, force, nl, nli):
    """SKIN's and FLUID's line: what comes round (SKIN: through its ceiling), the drive, the rub"""
    L.dy = A.flq(L.dy)
    for j in range(4):
        L.ap[j] = A.flq(L.ap[j])
    if rub:
        db = (tq - L.bow) * att
    for i in range(SUB):
        v = L.read()
        if skin:
            v = A.soft(v * nl) * nli
        x = U[i]
        if rub:
            L.bow = L.bow + db
            dv = L.bow - 0.5 * v
            y = abs(dv) * slope + offset
            y *= y
            y *= y
            q = A.recip2(max(y, 1.0))
            x = x + (force * dv * q + scn * Z[i] * (1.0 - q))
        L.write(v + x)
        Y[i], X[i] = L.a, x


def noise(rng, Z):
    for i in range(SUB):
        Z[i] = rng.bi()


def clear(X):
    for i in range(SUB):
        X[i] = 0.0


def scaled(U, P, g):
    for i in range(SUB):
        U[i] = P[i] * g


def grit(P, Z, g, n):
    """noise on a strike's first N samples"""
    for i in range(n):
        P[i] = P[i] + g * Z[i]


def peak(X):
    """the block's largest, its sign gone"""
    top = 0.0
    for i in range(SUB):
        top = max(top, abs(X[i]))
    return top


def product(Y, Z, X, g):
    for i in range(SUB):
        Y[i] = Y[i] + Z[i] * X[i] * g


def hiss(A, hp, k, g, dry, Z, Y):
    """air: the noise less its slow part (DRY 1), or its slow part, added to Y at G: the slow part after"""
    hp = A.flq(hp)
    for i in range(SUB):
        hp = hp + (Z[i] - hp) * k
        Y[i] = Y[i] + g * (Z[i] - hp if dry else hp)
    return hp


def drain(A, dx, dy, Y):
    """a steady rub is an offset, not a sound (SILT 1 let it through)"""
    dy = A.flq(dy)
    for i in range(SUB):
        y = Y[i]
        dy = y - dx + DC_R * dy
        dx = y
        Y[i] = dy
    return dx, dy


def form(A, f1, f2, fg, fa, dry, wet, Y):
    f1, f2 = A.flq(f1), A.flq(f2)
    for i in range(SUB):
        y = Y[i]
        v1 = fa * (f1 + fg * (y - f2))
        v2 = f2 + fg * v1
        f1, f2 = 2.0 * v1 - f1, 2.0 * v2 - f2
        Y[i] = y * dry + wet * v1
    return f1, f2


def ceiling(A, amp, da, gain, Y, X):
    """the ceiling and the fade: the fade after, the peaks of Y and X"""
    pk = ex = 0.0
    for i in range(SUB):
        amp = amp + da
        y = A.soft(gain * Y[i]) * amp
        pk = max(pk, abs(y))
        ex = max(ex, abs(X[i]))
        Y[i] = y
    return amp, pk, ex


def steps(h, cnt, n, Z, G):
    """the noise held N samples at a time: the value held and its count after"""
    for i in range(SUB):
        cnt -= 1
        if cnt <= 0:
            h, cnt = 1.4 * Z[i], n
        G[i] = h
    return h, cnt


def strew(rng, P, Z, X, go, ga):
    """SILT's excitation: the strike, and grains at the chance GO a sample: how many"""
    n = 0
    for i in range(SUB):
        x = 0.08 * P[i]
        if rng.u() < go:                                    # a grain; COHE lets it set off others
            x = x + ga * (0.3 + 0.7 * abs(Z[i]))
            n += 1
        X[i] = x
    return n


def cloud(A, rng, c, h, Z, Y, near, up, down, k, g):
    """SWARM's cloud: noise under a level that events push up, added to Y"""
    c, h = A.flq(c), A.flq(h)
    for i in range(SUB):
        if rng.u() < near:
            c = min(1.5, c + up)
        c = c * down
        h = h + (Z[i] - h) * k
        Y[i] = Y[i] + g * h * c
    return c, h


def mix(Y, X, g, dry=1.0):
    for i in range(SUB):
        Y[i] = Y[i] * dry + X[i] * g


def bridge(A, h, hx, k, Y):
    """a one-pole high-pass (the bridge): its state after"""
    h = A.flq(h)
    for i in range(SUB):
        y = Y[i]
        h = k * (h + y - hx)
        hx = y
        Y[i] = h
    return h, hx


def opened(A, s1, s2, sa, sg, hs, Z, Y):
    """SKIN's low-pass and its air, in place: its state and the block's peak"""
    s1, s2, top = A.flq(s1), A.flq(s2), 0.0
    for i in range(SUB):
        v1 = sa * (s1 + sg * (Y[i] - s2))
        v2 = s2 + sg * v1
        s1, s2 = 2.0 * v1 - s1, 2.0 * v2 - s2
        Y[i] = 2.2 * v2 + hs * Z[i]
        top = max(top, abs(Y[i]))
    return s1, s2, top


def arch(A, Y, n0, inv, g):
    """added to Y: a parabola over 1 / INV samples, N0 of them gone (or to come), 0 outside it"""
    x, g4 = A.f(n0) * inv, 4.0 * g
    for i in range(SUB):
        Y[i] = Y[i] + g4 * max(x * (1.0 - x), 0.0)
        x = x + inv


def drop(D, inc, lv):
    D[0], D[1], D[2], D[3] = inc, lv, [lv, 0.0], 0.0


def turn(A, m0, m1, cr, ci, g, B, Y):
    """a mode over the block: driven by B at G, added to Y: its state after"""
    m0, m1 = A.flq(m0), A.flq(m1)
    for i in range(SUB):
        re = cr * m0 - ci * m1 + g * B[i]
        m1 = ci * m0 + cr * m1
        m0 = re
        Y[i] = Y[i] + m1
    return m0, m1


def mode_pass(A, m, cr, ci, g, B, Y):
    if isinstance(m, Mode):
        m.re, m.im = turn(A, m.re, m.im, cr, ci, g, B, Y)
    else:                                                   # a drip's pair
        m[0], m[1] = turn(A, m[0], m[1], cr, ci, g, B, Y)


def output(A, v, Y, X, B, body, fg, fa, dry, wet, gain):
    """the voice's end over the block: Y through the drain, the body's modes (BODY 0: none), FORM's band (0: none), the ceiling and the fade.
    What only the next block reads (the envelope of X, the level) moves once a block"""
    v.dx, v.dy = drain(A, v.dx, v.dy, Y)
    if body:
        scaled(B, Y, body)
        for m in v.body[:3]:
            mode_pass(A, m, m.cr, m.ci, m.w, B, Y)
    if wet:
        v.f1, v.f2 = form(A, v.f1, v.f2, fg, fa, dry, wet, Y)
    amp = A.flq(v.amp)
    da = ((1.0 - amp) * AMP_ON if v.gate else -amp * AMP_OFF) * (1.0 / SUB)
    v.amp, pk, ex = ceiling(A, amp, da, gain, Y, X)
    e = min(1.0, 4.0 * ex)
    v.env = v.env + (e - v.env) * (ENV_UP if e > v.env else ENV_DOWN)
    v.lvl = max(pk * pk, LVL * v.lvl)


class Player(Line):
    """a player: its line, and its place in the ensemble (U: -1 to 1 across it, SGN, JIT), its detune, its lateness, its own wander"""

    def __init__(self, j, flq, wander):
        super().__init__(PLINE, flq)
        self.dp = 0.0
        self.w, self.wan, self.vph, self.off, self.late, self.u, self.fac, self.cnt = 0, wander, 0.0, 0.0, 0.0, 0.0, 0.0, 0
        self.num, self.sgn, self.jit = float(j), -1.0 if j & 1 else 1.0, 0.1 * ((3 * j) % 4) - 0.15


class Voice:
    A, Line, Player, Wander, Mode = Libm, Line, Player, Wander, Mode     # (live.py's keep float32)

    def __init__(self, p, note, vel, bpm=120.0, seed=0x2545F491):
        f = self.A.f
        self.p, self.bpm = {c: v for c, v in p.items() if c in CHOICES or c == "GLISS"}, bpm
        self.rng = Rng(seed, f)
        self.k = {c: f(p[c]) * (1.0 / 127.0) for c in CONTROLS[:24]}
        self.k["CENT"] = f(p.get("CENT", 0.0))               # TUNE as a modulation destination, cents: the block's
        self.line = self.Line(LINE, self.A.flq)
        self.pl = [self.Player(j, self.A.flq, self.Wander()) for j in range(PLAYERS)]
        self.wander = [self.Wander() for _ in range(6)]
        self.md = [self.Mode(r, 1.0, j + 1.0) for j, r in enumerate((1.0, 1.59, 2.14, 2.30))]
        self.drip = [[0.0, 0.0, [0.0, 0.0], 0.0] for _ in range(2)]      # frequency, level, its rotation, age
        self.pinv = self.pa = 0.0
        self.blocks = [[0.0] * SUB for _ in range(7)]
        self.body = [self.Mode(x / FS, y) for x, y in ((290.0, 1.0), (470.0, 0.7), (1150.0, 0.45))]
        self.E = self.Es = self.env = self.amp = self.lvl = self.hp = self.aval = self.cloud = self.chp = 0.0
        self.f1 = self.f2 = self.s1 = self.s2 = self.h1 = self.h2 = self.hx1 = self.hx2 = 0.0
        self.dx = self.dy = self.hold = 0.0
        self.hcnt = 0
        self.vib = self.qph = 0.0
        self.gate, self.rest = True, False
        self.start(note, vel)

    def start(self, note, vel):
        self.lvl = 1.0                                      # no note rests before its level has had time to fall (F98)
        p, k, rng, A = self.p, self.k, self.rng, self.A
        self.f0, self.vel = A.exp2((A.f(note) - 69.0) * (1.0 / 12.0)) * 440.0, A.f(vel)
        self.gn = clip(A.f(p["GLISS"] - 64) * (1.0 / 63.0), -1.0, 1.0)
        self.t, self.vib_env, self.gl, self.strike, self.loop_t = 0.0, 0.0, 0.0, 1.0, 0.0
        self.pi, self.pn, self.pa = 0, 0, 0.0
        self.part_t, self.burst, self.mo_c, self.mo, self.was = 0.0, 1.0, 0.0, 0.0, 0.0
        self.mat, self.gest, self.mode = int(p["MAT"]), int(p["GEST"]), int(p["MODE"])
        q = int(p["QUAL"])
        if self.mode:                                       # the ensemble; SOLO's strands ring with the primary
            self.np = max(1, int((1, 2, 4)[q] * (0.25 + 0.75 * k["VOICES"]) * (0.4 + 0.6 * vel) + 0.5))
        else:
            self.np = int((1, 1, 2)[q] * k["VOICES"] + 0.5) if self.mat in (FIBER, SKIN) else 0
        self.nm = 2 + int(2.0 * k["VOICES"] + 0.5)
        d, tn = int(p["DIST"]), int(p["TUNE"])
        for Q in self.pl[:PLAYERS]:
            u = rng.bi()
            c = (0.5 * u if d == 0 else u if d == 1 else (0.6 + 0.4 * abs(u)) * Q.sgn if d == 2 else abs(u))
            c *= 5.0 + k["SPREAD"] * 195.0
            if tn == 1 and k["SPREAD"] > 0.55:
                c = 100.0 * A.floor(c * 0.01 + 0.5)
            elif tn == 2:
                c = 50.0 * A.floor(c * 0.02 + 0.5)
            elif tn == 3:
                c = 0.2 * c + HARM[int(Q.num)] * min(1.0, 2.0 * k["SPREAD"])
            Q.off = c
            Q.late = ((0.002 + 0.035 * k["ROUGH"] + 0.02 * (1.0 - k["COHE"])) * rng.u())
            Q.u = (2.0 * Q.num * A.recip(A.f(self.np) - 1.0) - 1.0) if self.np > 1 else 0.0
        for j in range(PLAYERS):
            self.md[j].off = self.pl[j].off                 # (SILT's modes: the players' detune)
        self.loop_per = self.free_loop()

    def free_loop(self):
        k = self.k
        return (0.04 + 0.5 * (1.0 - k["SPEED"])) * (1.0 + 0.4 * (k["SCRAP"] + k["ROUGH"]) * self.rng.bi())

    # ---- the gesture: the bow's speed, the push, the strikes ----
    def gesture(self):
        A, k, rng, g, sh, t = self.A, self.k, self.rng, self.gest, int(self.p["SHAPE"]), self.t
        W = self.wander
        held = self.gate or t < 0.05
        spd = (0.04 + 0.28 * k["SPEED"]) * (0.6 + 0.4 * self.vel)
        slow, st = 1.0 - k["SPEED"], 0.03 + 0.25 * k["GRAIN"]
        tgt = push = imp = add = noisy = 0.0
        damp = entry = 1.0
        gn = self.gn
        if g in (BOW, GLISS):
            tgt = spd if held else 0.0
        elif g == SCRAPE:
            w = W[0].step(9.0, rng)
            tgt, push, noisy = (spd * (0.7 + 0.6 * w) if held else 0.0), 0.35 + 0.2 * w, 0.25
        elif g == STACC:
            tgt, push = (1.3 * spd if t < st else 0.0), 0.15
            if t >= st:
                damp = 7.0 - 6.0 * min(1.0, (t - st) * 12.5)
        elif g == TREMO:
            ph = t * (6.0 + 14.0 * k["SPEED"])
            tgt = (spd if ph - int(ph) < 0.5 else -spd) if held else 0.0
        elif g == SPICC:                                    # the bounces: each 0.82 of the last one's time
            tt, per, a, n = t, 0.09 + 0.12 * slow, A.f(1.0), 0
            while tt > per and n < 12:
                tt, per, a, n = tt - per, 0.82 * per, 0.85 * a, n + 1
            tgt = 1.4 * spd * a if n < 12 and tt < 0.6 * st else 0.0
        elif g == LEGNO:
            imp = self.strike * (0.6 + 0.4 * self.vel)
        elif g == FRACT:
            imp = self.strike
            if t < 0.05 + 0.8 * k["GRAIN"] and rng.u() < (0.15 + 0.8 * k["DENS"]) * (1.0 - t):
                imp += 0.5 * rng.u() * (1.0 - min(1.0, 1.5 * t))
        else:                                               # SWELL gathers, QUAKE comes apart
            r = curve(A, t * A.recip((0.3 if g == SWELL else 0.5) + 4.0 * slow), sh)
            if g == SWELL:
                tgt, push, add, entry = spd * (0.15 + 0.85 * r), 0.3 * r, 0.35 * r, r
            else:
                self.qph += (3.0 + 17.0 * r) * DT
                self.qph -= int(self.qph)
                w = W[0].step(6.0 + 20.0 * r, rng)
                tgt, push, add = spd * (1.0 + 0.5 * r * A.sint(self.qph)), 0.3 * r * (0.5 + 0.5 * w), 0.7 * r
            if not held:
                tgt = 0.0
        if g == GLISS:
            self.gl = 1200.0 * gn * curve(A, t * A.recip(0.4 + 3.0 * slow), sh)
        else:
            self.gl = 1200.0 * gn * (1.0 - curve(A, t * A.recip(0.03 + 0.6 * slow), sh)) if gn else 0.0
        if sh == 2 and t < 0.15:
            push += 0.3 * A.exp2(t * (-LOG2E / 0.05))
        if tgt and sh == 3:
            tgt *= 1.0 + 0.5 * W[1].step(5.0, rng)
        loose = max(0.0, (0.55 - k["COHE"]) * (1.0 / 0.55))
        if tgt and loose:
            tgt *= 1.0 + 0.45 * loose * W[2].step(2.5, rng)
        self.strike = 0.0
        return tgt, push, imp, add, noisy, damp, entry, loose, gn

    def block(self):
        A, p, k, rng, W = self.A, self.p, self.k, self.rng, self.wander
        mat, gest, mode, sh, np_ = self.mat, self.gest, self.mode, int(p["SHAPE"]), self.np
        self.t += DT
        lk = int(p["LOOP"])
        if self.gate and lk:
            if lk < 4:
                self.loop_per = 60.0 * A.recip(A.f(self.bpm)) * (0.25, 0.5, 1.0)[lk - 1]
            self.loop_t += DT
            if self.loop_t >= self.loop_per:
                self.loop_t -= self.loop_per
                self.t, self.strike = DT, 1.0
                if lk == 4:
                    self.loop_per = self.free_loop()
        t = self.t
        tens, mass, cohe, visc, grain, dens = (k[c] for c in ("TENS", "MASS", "COHE", "VISC", "GRAIN", "DENS"))
        part, press, pos, rosin, snap, inst, morph = (k[c] for c in ("PART", "PRESS", "POS", "ROSIN", "SNAP", "INST", "MORPH"))
        thin, slow = 1.0 - visc, 1.0 - k["SPEED"]
        struck = self.strike > 0.0
        tgt, push, imp, add, noisy, damp, entry, loose, gn = self.gesture()
        # STRESS: how near the matter is to losing its stable vibration, under a soft ceiling
        stress = 0.45 * press * press + 0.25 * rosin * inst + 0.5 * inst * inst + 0.3 * k["ROUGH"] + 0.25 * k["SCRAP"] + add
        if stress > 0.6:
            stress = 0.6 + 0.25 * A.soft((stress - 0.6) * 4.0)
        # MORPH: a held contact comes in bursts (its gate slews: no step), a strike splinters
        gmo = 1.0
        if morph > 0.01:
            if tgt:
                gap = 0.002 + 0.08 * (1.0 - dens)
                self.part_t -= DT
                if self.part_t <= 0.0:
                    self.part_t = gap * (0.5 + rng.u())
                    self.burst = 1.0 if rng.u() < 0.3 + 0.7 * cohe else 0.3
                on = self.part_t > 0.6 * gap
                if not on:
                    self.mo_c = 350.0 * morph * morph * rng.bi()
                gmo = 1.0 - morph + (2.0 * morph * self.burst if on else 0.0)
            elif gest in (STACC, SPICC, LEGNO, FRACT) and t < 0.05 + 0.6 * morph and rng.u() < morph * (0.1 + 0.6 * dens):
                imp += 0.5 * morph * rng.u()
        if mat == SKIN and dens > 0.25 and t < 0.05 + 0.4 * grain and rng.u() < 0.33 * (dens - 0.25):
            imp += 0.25 * (0.4 + 0.6 * rng.u())
        if mat == SKIN and tgt and not self.was and gest in (STACC, TREMO, SPICC):
            imp = max(imp, 0.3 + 0.5 * snap)
        self.was = tgt
        if imp > 0.0:
            self.pn, self.pi = max(4, int((0.00015 + 0.004 * (1.0 - snap) ** 2) * FS)), 0
            self.pinv = A.recip(A.f(self.pn))
            self.pa = imp * A.sqrt(8.0 * self.pinv)
        # the friction (FASCIA 2's: its grip is set against its own speed) and the arm's attack
        pr = min(1.0, 0.85 * press + push + 0.3 * stress * W[3].step(7.0, rng))
        v0 = abs(tgt) if abs(tgt) > 0.02 else 0.02
        slope, offset = (SLIP[mat][0] - SLIP[mat][1] * pr) * A.recip(v0), 0.92 - 0.3 * rosin
        atk = (0.004 + 0.6 * (1.0 - snap) ** 2) * (3.0 if sh == 0 else 0.3 if sh == 2 else 1.0)
        if gest == TREMO:                                   # (SILT 1's arm took 0.3 s to a stroke of 0.04: it never got going)
            atk = min(atk, 0.12 * A.recip(6.0 + 14.0 * k["SPEED"]))
        att = 1.0 - A.exp2(A.recip(atk if tgt else A.f(0.03)) * (-LOG2E / FS))
        atb = (1.0 - A.exp2(A.recip(atk if tgt else A.f(0.03)) * (-LOG2E * SUB / FS))) * (1.0 / SUB)     # a block's, for a line over it
        scr = min(1.0, 0.5 * k["SCRAP"] + noisy + 0.15 * stress)
        scr = scr if scr < 0.3 else 0.15 + 0.5 * scr
        rough = max(0.0, 1.6 * (pr - 0.7)) * 0.6
        # the pitch
        self.vib_env = min(1.0, self.vib_env + DT / 0.6)
        self.vib += (4.5 + 2.0 * inst) * DT
        self.vib -= int(self.vib)
        drift, quiver = W[4].step(0.6, rng), W[5].step(11.0, rng)
        cents = 45.0 * k["VIBR"] * self.vib_env * A.sint(self.vib) + 25.0 * k["DRIFT"] * drift + 25.0 * stress * stress * quiver
        self.mo += (self.mo_c - self.mo) * 0.08
        cents += self.mo + (0.0 if p["DIST"] == 3 and gest == GLISS else self.gl)
        if mat != SKIN:
            cents += 410.0 * snap * (0.15 + 0.6 * press) * A.exp2(t * A.recip(0.01 + 0.12 * mass) * -LOG2E)
        cents += k["CENT"]
        f = clip(self.f0 * A.exp2(cents * (1.0 / 1200.0)), 25.0, 12000.0)
        # the primary's data
        L = self.line
        E = self.E
        tap, refl, melt = 0, 1.0, 0.0
        if mat == FIBER:
            c = clip((0.32 + 0.55 * (1.0 - 0.8 * visc) * (0.55 + 0.45 * tens)) * (1.0 - 0.3 * mass) * A.recip(A.sqrt(damp)), 0.08, 0.95)
            g, fl = 0.995 - 0.4 * morph * morph, f
            stiff = max(0.0, (part - 0.33) * (1.0 / 0.67))
            nap, kk = 1, -0.9 * stiff
        elif mat != SILT:
            fl = f
            if mat == SKIN:
                fl = f * (1.0 + 2.5 * (0.03 + 0.15 * (1.0 - tens) + 0.08 * press) * max(0.0, E - self.Es))
                cut = f * (3.0 + 25.0 * tens) * (1.0 + 0.5 * E)
                ring, kk = (0.05 + 2.5 * thin * A.sqrt(thin)) * (0.5 + mass), -0.95 * part
            else:
                melt = curve(A, t * A.recip((0.4 + 4.0 * visc) * (0.5 + slow)), sh)
                fl = f * A.exp2((tens - 1.0) * melt * (160.0 / 1200.0))
                cut = fl * (2.0 + 22.0 * tens * (1.0 - 0.7 * melt))
                ring, kk = (0.3 + 2.0 * thin) * (0.5 + mass) * (1.0 - 0.5 * melt), -0.5 * part - 0.3 * melt * (0.5 + 0.5 * drift)
            c = 1.0 - A.exp2(min(cut * (1.0 - 0.5 * visc), 18000.0) * (-TAU * LOG2E / FS))
            g, nap = A.exp2(damp * A.recip(ring * (1.0 - 0.8 * morph) * fl) * (-3.0 * math.log2(10.0))), 2
        if mat != SILT:
            per = A.recip(fl) * FS
            if nap:                                         # at most an eighth of the loop in each all-pass
                m = per * 0.125
                if (1.0 - kk) > m * (1.0 + kk):
                    kk = (1.0 - m) * A.recip(1.0 + m)
            L.c, L.g, L.k, L.nap, L.drain = c, g, kk, nap, mat != FIBER
            d = per - (1.0 - c) * A.recip(c)
            if nap:
                d -= nap * (1.0 - kk) * A.recip(1.0 + kk)
            d = clip(d, 3.0, LINE - 4.0)
            L.length(d)
            if mat == FIBER:
                tap = int(clip(d * (0.96 - 0.4 * pos), 1.0, d - 1.0))
            else:
                tap = max(1, int(d * (0.03 + 0.47 * pos)))
        else:
            dk, lv = damp * A.recip((0.04 + 0.9 * thin) * (1.0 + mass) * (1.0 - 0.85 * morph)) * (-LOG2E / FS), A.f(1.0)
            for m in self.md[:self.nm]:
                r = m.ratio
                r = r + (m.num - r) * tens
                r = r * (1.0 + part * (r - 1.0))            # PART: stretched apart
                fj = min(f * r * A.exp2(m.off * k["SPREAD"] * (1.0 / 400.0)), 20000.0) * (1.0 / FS)
                rr = A.exp2(dk * (0.4 + 0.6 * m.num))
                w = 0.25 + 0.75 * abs(A.sint((0.03 + 0.47 * pos) * (0.5 * m.num)))
                m.cr, m.ci = A.rot(rr, fj)
                m.w = w * lv
                lv = lv * (1.0 - 0.5 * part)
        # the players
        lock = max(0.0, (cohe - 0.55) * (1.0 / 0.45))
        for Q in self.pl[:np_]:
            Q.vph += (4.0 + 0.37 * Q.num + 2.0 * inst) * DT
            if lock:
                e = self.vib - Q.vph
                Q.vph += 0.2 * lock * (e - A.floor(e + 0.5))
            Q.vph -= A.floor(Q.vph)             # (the sine's table is one turn)
            sc, gk = 1.0, (0.0 if gest != GLISS else self.gl)
            if gest == GLISS and p["DIST"]:
                g0 = t * A.recip(0.4 + 3.0 * slow)
                if p["DIST"] == 1:
                    gk = 1200.0 * gn * curve(A, g0 * A.recip(1.0 + 0.35 * Q.u), sh) * (1.0 + 0.15 * Q.u)
                elif p["DIST"] == 2:
                    gk = self.gl * Q.sgn * (1.0 + 0.75 * Q.u)
                else:
                    sc, gk = 1.0 + gn * curve(A, g0, sh) * (3.0 if gn > 0 else 1.0), 0.0
            elif gest != GLISS:
                gk = self.gl
            w = Q.wan.step(0.3 + 0.8 * k["DRIFT"], rng)
            ct = Q.off * sc + 60.0 * k["DRIFT"] * (w + (drift - w) * lock) * (1.0 + loose) + gk
            ct += 40.0 * k["VIBR"] * self.vib_env * A.sint(Q.vph) - 30.0 * stress * quiver * Q.sgn
            ct += k["CENT"]
            fj = clip(self.f0 * A.exp2(ct * (1.0 / 1200.0)), 25.0, 12000.0)
            Q.c = clip((0.32 + 0.55 * (1.0 - 0.8 * visc) * (0.55 + 0.45 * tens)) * (1.0 - 0.3 * mass) * A.recip(A.sqrt(damp)), 0.08, 0.95)
            Q.g = -0.996 if mode == 2 else 0.996
            Q.dp = 0.99995 if mode == 2 else 0.995          # (the turned loop, an octave down, holds no offset; the drain took its fundamental)
            Q.length(clip(A.recip(fj) * FS - (1.0 - Q.c) * A.recip(Q.c), 3.0, PLINE - 4.0))
            a = 1.0 + Q.jit * (1.0 - lock) * (1.0 + 2.0 * loose)
            Q.fac = a * (clip(entry * np_ - Q.num, 0.0, 1.0) if gest == SWELL else 1.0)
            if struck:
                Q.cnt = -int(Q.late * FS)
        simp = (0.6 + 0.4 * self.vel) * 0.5 if mode and (gest in (LEGNO, FRACT) or (mat == SKIN and gest in (STACC, SPICC))) else 0.0
        pw = max(4, int((0.00015 + 0.004 * (1.0 - snap) ** 2) * FS))
        # rates and the output's data
        pwi = A.recip(A.f(pw))
        rate = (5.0 + 2500.0 * dens * dens) * (1.0 / FS)
        over = max(0.0, (dens - 0.25) * (1.0 / 0.75))
        crack = 0.004 * over * over
        coarse = max(0.0, (grain - 0.43) * (1.0 / 0.57))
        hold = 1 + int(60.0 * coarse * coarse)
        avd = A.exp2(A.recip(0.01 + 0.08 * grain) * (-LOG2E * SUB / FS))
        b0 = A.exp2(A.recip(0.02 + 0.03 * thin) * (-LOG2E / FS))
        bf = A.exp2(-1.9 * mass)
        for m in self.body[:3]:
            m.cr, m.ci = A.rot(b0, bf * m.ratio)
            m.w = m.amp
        fg = A.tan(min(300.0 * A.exp2(k["FORM"] * (4.5 + 2.0 * self.env)), 16000.0) * (math.pi / FS))
        fa = A.recip(1.0 + fg * (fg + 1.0 / 3.0))
        sg = A.tan(min((f * (1.0 + 3.0 * tens + 30.0 * E * (0.3 + press)) + 2500.0 * snap * E) * (1.0 - 0.4 * visc), 16000.0) * (math.pi / FS))
        sk = A.recip(0.6 + 2.5 * inst)
        sa = A.recip(1.0 + sg * (sg + sk))
        reg = A.recip(1.0 + 6.0 * max(0.0, E - 0.2 - 0.5 * press))
        hpk = A.recip(1.0 + f * (TAU * 0.45 / FS))
        turns = mat == FIBER and gest in (SCRAPE, STACC, TREMO, SPICC, LEGNO, FRACT, QUAKE)
        swarm = mode == 3 or (mode and dens > 0.25)
        cl = 0.12 * (0.3 + grain) * (1.0 if mode == 3 else over)
        drate = (0.5 + 30.0 * dens * dens) * (0.3 + 0.7 * melt) * (1.0 + 2.0 * stress) * (1.0 / FS)
        dd = A.exp2(A.recip(0.01 + 0.05 * thin + 0.03 * grain) * (-LOG2E * SUB / FS))
        dd1 = A.exp2(A.recip(0.01 + 0.05 * thin + 0.03 * grain) * (-LOG2E / FS))
        pnorm = PNORM[np_]
        own, air, tgo = A.f(OUT[mat]), k["AIR"], tgt * gmo
        touch = 1e6 if tgt != 0.0 or gest in (BOW, SCRAPE, GLISS, SWELL, QUAKE) else 60.0     # (a bow at rest lies on the string or is off it)
        scn = 0.05 * scr
        nl = 1.0 + 2.0 * inst + 1.5 * stress
        nli = A.recip(nl) * A.unit
        spa = simp * A.sqrt(8.0 * pwi) if simp else 0.0
        # ---- the samples, a stage at a time over the block, each the DSP's own loop ----
        U, Z, G, Y, X, P, B = self.blocks                   # the drive, the noise, the scratch, the sound, the excitation, the strike, a copy
        noise(rng, Z)
        i0 = self.pi
        clear(P)
        if i0 < self.pn:                                    # the strike: an arch, its first samples with noise
            arch(A, P, A.f(i0) + 0.5, self.pinv, self.pa)
            if i0 == 0:
                grit(P, Z, self.pa * (0.4 * snap), min(24, self.pn))
        self.pi = min(self.pi + SUB, 8192)
        L.bow = A.flq(L.bow)
        ab = min(1.0, abs(L.bow))
        rubs = 1 if tgo != 0.0 or L.bow != 0.0 else 0
        if mat == FIBER:
            scaled(U, P, 0.9)
            if crack and rubs and rng.u() < crack * SUB:
                at = min(int(rng.u() * SUB), SUB - 1)
                U[at] = U[at] + 0.35 * over * rng.bi()
            if hold > 1:                                    # GRAIN: the scratch in steps
                self.hold, self.hcnt = steps(self.hold, self.hcnt, hold, Z, G)
            else:
                scaled(G, Z, 1.0)
            string(A, L, U, Z, G, Y, X, tap, tgo, atb, slope, offset, scr * 0.06 * (0.4 + pr), touch, rough)
            if turns:                                       # the bridge passes the string, not the bow's own motion
                self.h1, self.hx1 = bridge(A, self.h1, self.hx1, hpk, Y)
                self.h2, self.hx2 = bridge(A, self.h2, self.hx2, hpk, Y)
            if air:
                self.hp = hiss(A, self.hp, 0.25, 0.3 * air * ab, 1, Z, Y)
        elif mat == SILT:
            pk = peak(P)
            clear(Y)
            go = rate * (6.0 * ab + 40.0 * pk * pk + 30.0 * self.aval * (dens + 0.2))
            ga = 0.009 * (0.4 + press) * (1.0 + 2.0 * cohe * self.aval) * A.recip(A.sqrt(1.0 + go * 120.0))
            grains = strew(rng, P, Z, X, go, ga)
            if i0 == 0 and gest != SWELL:                   # the touch itself is a grain: the next may be 30 ms away, a short note over
                X[0] = X[0] + ga
            more = cohe * (0.25 + 0.5 * stress) * (0.5 + 0.5 * rosin)
            if not self.gate:                               # let go, a grain sets off half another at most: the avalanche runs out
                more = min(more, 0.5 * (1.0 - avd) * A.recip(rate * 30.0 * (dens + 0.2) * SUB))
            self.aval = min(1.5, self.aval + A.f(grains) * more) * avd
            lev = 0.5 * (1.0 - 0.5 * morph)
            for m in self.md[:self.nm]:
                mode_pass(A, m, m.cr, m.ci, m.w * lev, X, Y)
            nx = 2.0 * grain + 3.0 * morph
            product(Y, Z, X, nx)
            self.hp = hiss(A, self.hp, 0.3, ab * (0.12 * k["SCRAP"] + 0.06 * air) + 0.01 * air * self.aval, 0, Z, Y)
            L.bow = L.bow + (tgo - L.bow) * atb * SUB
        else:
            scaled(U, P, 1.6 if mat == FLUID else -0.8)
            if mat == SKIN and i0 < self.pn + tap:          # struck at POS: the pulse, and it again from the other side
                arch(A, U, A.f(i0 - tap) + 0.5, self.pinv, 1.3 * self.pa)
            if mat == FLUID:
                if (self.gate or t < 2.0) and rng.u() < SUB * drate * (1.0 + 4.0 * self.aval):
                    u = rng.u()
                    inc = fl * (1.0 / FS) * A.f(1 + int((u + (u * u - u) * pos) * (1.0 + 6.0 * part)))
                    lv = 0.5 * (0.3 + 0.7 * rng.u()) * (0.3 + press)
                    if self.drip[0][1] <= self.drip[1][1]:  # in the quieter one's place
                        drop(self.drip[0], inc, lv)
                    else:
                        drop(self.drip[1], inc, lv)
                    U[0] = U[0] + 0.15 * lv
                    self.aval = min(1.5, self.aval + 0.5 * cohe)
                self.aval *= avd
            elastic(A, L, U, Z, Y, X, rubs, mat == SKIN, tgo, atb, slope, offset, 0.03 * scr * reg, RUB[mat] * reg, nl, nli)
            if i0 < self.pn + tap:                          # the strike itself, heard at once (the line gives it back a period later)
                mix(Y, U, 0.5)
            if mat == SKIN:
                self.s1, self.s2, top = opened(A, self.s1, self.s2, sa, sg, 0.02 * air * ab, Z, Y)
            else:
                top = peak(Y)
                scaled(Y, Y, 0.5)
                for D in self.drip:
                    if D[1] > 1e-5:                         # a drip: a sine that rises a little and dies
                        D[3] = min(D[3] + A.f(DT), 0.03)
                        clear(B)
                        cr, ci = A.rot(dd1, D[0] * (1.0 + 3.0 * thin * D[3]))
                        mode_pass(A, D[2], cr, ci, 0.0, X, B)
                        mix(Y, B, 1.2)
                        mix(X, B, 0.1)
                        D[1] = D[1] * dd
                if air:
                    self.hp = hiss(A, self.hp, 0.08, 0.1 * air * (ab + max(self.drip[0][1], self.drip[1][1])), 0, Z, Y)
            e = min(1.0, 2.5 * top)
            self.E = self.E + (e - self.E) * (E_UP if e > self.E else E_DOWN)
            self.Es = self.Es + (self.E - self.Es) * SUB * (0.00015 + 0.0006 * (1.0 - mass))
        if np_:
            S = G                                           # the players' sum
            clear(S)
            rubbed = 1 if mode != 0 and mat in (FIBER, SILT) else 0
            for Q in self.pl[:np_]:
                if rubbed:
                    clear(U)
                elif mode == 0:                             # a strand the primary rings
                    scaled(U, Y, 0.03 * (0.4 + 1.2 * cohe))
                else:                                       # rung by what excites the primary
                    scaled(U, X, 0.3)
                if simp:                                    # its own, uneven strike
                    arch(A, U, A.f(Q.cnt + 1), pwi, spa)
                    Q.cnt = min(Q.cnt + SUB, 8192)
                player(A, Q, U, Z, S, rubbed, tgo * Q.fac, atb, slope, offset, scn, touch)
            mix(Y, S, 0.6 * k["VOICES"] if mode == 0 else pnorm, 1.0 if mode == 0 else 0.55 if mode < 3 else 0.8)
        if swarm:                                           # (its density follows the bow a block at a time)
            near = rate * (8.0 * abs(L.bow) + 0.15)
            self.cloud, self.chp = cloud(A, rng, self.cloud, self.chp, Z, Y, near, 0.5 * (0.3 + cohe), 0.9995 - 0.002 * (1.0 - cohe),
                                         0.05 + 0.4 * part, cl)
        output(A, self, Y, X, B, 0.018 * k["BODY"], fg, fa, 1.0 - 0.6 * k["FORM"], 1.8 * k["FORM"], 0.6 * own * (1.0 + A.f(SUNG[mat]) * min(1.0, 12.0 * ab)))
        if not self.gate and self.lvl < REST:
            self.rest = True
        return list(Y)


def render(p, notes, secs, bpm=120.0, seed=0x2545F491, voice=Voice):
    """notes: (time s, note, velocity, gate s); a new note replaces the last (a voice each, the old one cut)"""
    out, v, off = [], None, 0
    ev = sorted(notes)
    for b in range(int(secs * FS) // SUB):
        n = b * SUB
        while ev and ev[0][0] * FS < n + SUB:
            t, note, vel, gate = ev.pop(0)
            v, off = voice(p, note, vel, bpm, seed + int(t * 1000)), n + gate * FS
        if v and n >= off:
            v.gate = False
        out += v.block() if v and not v.rest else [0.0] * SUB
    return out
