"""FASCIA 2's DSP program (run mode) beside live.Voice, block for block (test_fascia2_program)."""
from __future__ import annotations

import struct

import numpy as np

from ..fascia import live as L1
from ..fascia import program as FP_
from ..perc.dsl import Mem, bits, flt
from . import live as LV
from . import machines as M2
from . import model as M
from . import program as P

F = np.float32
RINGS = 0x20090000                         # the late feedback's tube and delay: in the slot (L2)
AT, TABLES, SIN, LINES = 0x00010000, 0x81300000, 0x81310000, 0x82500000


MEM_SCALE = 0.9                    # the runner's memory clock (scripts/sharc_waverider_m5.py): instructions + this x (4 L2 + 10 DDR)


class Meter(Mem):
    """counts the DDR accesses; the words of a voice's state it wrote"""
    ddr = l2 = 0

    def __init__(self, *a):
        super().__init__(*a)
        self.wrote = set()

    def get(self, a):
        self.ddr += a >= 0x80000000
        self.l2 += RINGS <= a < RINGS + 0x1000
        return super().get(a)

    def put(self, a, v):
        self.ddr += a >= 0x80000000
        self.l2 += RINGS <= a < RINGS + 0x1000
        self.wrote.add(a)
        super().put(a, v)


class Count(FP_.FProg):
    """the run mode, counting what it executes"""
    n = 0

    def e(self, text, note=""):
        self.n += 1
        super().e(text, note)


class Dsp:
    """one voice; params as live.Voice's"""

    def __init__(self, params: dict, note: float, vel: float = 0.8, seed: int = 1, strike: bool = True, light: bool = False):
        self.L = P.Layout(AT, TABLES, SIN)
        data = P.tables_bytes()
        base = {TABLES + 4 * j: struct.unpack_from("<I", data, 4 * j)[0] for j in range(len(data) // 4)}
        base.update({SIN + 4 * j: bits(float(x)) for j, x in enumerate(L1.SIN_T)})
        self.base = base
        self.mem = Meter(lambda a: base.get(a, 0x7FC00000))              # anything never written reads as NaN
        p = dict(LV.DEFAULTS)
        p.update(params)
        C, put = self.L.C, self.mem.put
        for c in P.KNOBS:
            put(C["q_" + c], bits(float(LV.knob(p[c]))))
        put(C["exct"], int(p["EXCT"]) % len(LV.EXCITERS))
        put(C["body"], int(p["BODY"]) % len(LV.BODIES))
        put(C["matl"], int(p["MATL"]) % len(LV.MATERIALS))
        tw = int(p["TUNE_W"]) if "TUNE_W" in p else 0x4000 + 256 * (int(p["TUNE"]) - 64)
        put(C["note"], bits(float(F(note))))
        put(C["semis"], bits(float(F(min(max(tw, 4 << 8), 124 << 8) - 0x4000) * F(1.0 / 256.0))))
        put(C["vel"], bits(float(F(vel))))
        put(C["rng"], L1.XS(seed).s)
        put(C["line"], LINES)
        put(C["rl"], RINGS)
        put(C["light"], int(light))
        if not strike:
            return
        self.strike_cost = self._run(P.V2.strike)
        self.strike_cycles = self.last
        self.costs, self.cycles = [], []

    def _run(self, what) -> int:
        m = self.mem
        m.ddr, m.l2, m.wrote = 0, 0, set()
        p = Count("run", mem=m)
        p.pool, p.spill = {}, None
        what(P.V2(p, self.L))
        # an estimate: the work and the voice's state in L1, the state copied in from L2 and what changed copied out (an L2
        # access and its L1 store or load a word), the lines and tables in DDR as they are now, the code's fetches not counted
        n = m.get(self.L.C["nm"])
        state = len(P.STATE) + P.MODE_WORDS * (2 * n if m.get(self.L.C["body"]) == P.COUPLED else n)
        out = sum(1 for a in m.wrote if self.L.base <= a < self.L.state_end)
        self.last = int(p.n + MEM_SCALE * (10 * m.ddr + 4 * m.l2) + (state + out) * (2 + MEM_SCALE * 4))
        return p.n

    def note_off(self):
        self.mem.put(self.L.C["released"], 1)

    def block(self) -> np.ndarray:
        if self.mem.get(self.L.C["done"]):
            return np.zeros(LV.BLOCK, F)
        self.costs.append(self._run(P.V2.block))
        self.cycles.append(self.last)
        return np.array([flt(self.mem.get(self.L.sums + 4 * j)) for j in range(LV.BLOCK)], F)


def compare(params: dict, note: float, blocks: int, vel: float = 0.8, off: int | None = None, seed: int = 1, light: bool = False):
    """(the DSP's samples, live's, the first differing sample or None, the Dsp)"""
    d, v = Dsp(params, note, vel, seed, light=light), LV.Voice(params, note, vel, seed=seed, light=light)
    a, b = [], []
    for j in range(blocks):
        if j == off:
            d.note_off()
            v.note_off()
        a.append(d.block())
        b.append(np.zeros(LV.BLOCK, F) if v.done else v.block())
    a, b = np.concatenate(a), np.concatenate(b)
    diff = np.nonzero(a.view(np.uint32) != b.view(np.uint32))[0]
    return a, b, (int(diff[0]) if len(diff) else None), d


# -- a slot in the walk (fascia2.slot): what the frame carries, and the model playing it ----------------------------
IDX = {"EXCT": M.EXCITERS, "BODY": M.BODIES, "MATL": M.MATERIALS}


def panel(**kw) -> dict:
    """0..127 a control (TUNE: stock's word), a choice by its name"""
    k = {c: v for c, v in LV.DEFAULTS.items()}
    k.update(EXCT="MALLET", BODY="BAR", MATL="MEMB", TUNE=0x4000)
    k.update(kw)
    return {c: M2.knob_of(c, v) if c in M2.CHOICES else v for c, v in k.items()}


def words(k: dict) -> dict:
    out = {}
    for c, v in k.items():
        top = M2.SLOTS[c][3]
        out[c] = v if c == "TUNE" else min(range(top + 1), key=lambda w: abs(w * 127 / top - v)) << 8
    return out


def seen(w: dict) -> dict:
    """what live.Voice is given for the frame's words"""
    p = {}
    for c, x in w.items():
        top = M2.SLOTS[c][3]
        v = min(x >> 8, top)
        v = v if top == 127 else (v * 254 + top) // (2 * top)
        if c in M2.CHOICES:
            p[c] = IDX[c].index(M2.CHOICES[c][M2.option(c, v)])
        elif c == "TUNE":
            p["TUNE_W"] = x
        else:
            p[c] = v
    return p


def _state(real, s):
    x = real(1)
    x.s = s
    return x


class SlotRef:
    """a slot as live.Voice plays it: the frame's words, trig, note-off, note and velocity (0..127) in, 32 samples out"""

    def __init__(self, t: int):
        self.seed, self.voice, self.pend, self.fading = 0x2545F491 + t, None, None, False

    def block(self, w: dict, trig: bool, off: bool, note: float, vel: int, light: bool = False) -> np.ndarray:
        p = seen(w)
        if off and self.voice and not trig:
            self.voice.note_off()
        if trig:
            self.pend, self.fading = (note, vel), self.voice is not None
        v = self.voice
        if v is not None:
            v.k = {c: LV.knob(p[c]) for c in v.k if c in p} | {"TUNE": v.k["TUNE"]}
        if self.fading:
            y = v.block() * np.array([1.0 - (j + 1) / LV.BLOCK for j in range(LV.BLOCK)], F)
            self.seed, self.voice, self.fading = v.rng.s, None, False
            return y
        if self.pend:
            real = LV.XS                         # (the slot's own noise goes on from note to note)
            LV.XS = lambda _s, s=self.seed: _state(real, s)
            try:
                v = LV.Voice(p, self.pend[0], F(self.pend[1]) * LV.INV127, light=light)
            finally:
                LV.XS = real
            self.voice, self.pend = v, None
        if v is None:
            return np.zeros(LV.BLOCK, F)
        y = v.block()
        self.seed = v.rng.s
        if v.done:
            self.voice = None
        return y
