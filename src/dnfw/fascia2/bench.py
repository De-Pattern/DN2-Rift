"""FASCIA 2's DSP program (run mode) beside live.Voice, block for block (test_fascia2_program)."""
from __future__ import annotations

import struct

import numpy as np

from ..fascia import live as L1
from ..fascia import program as FP_
from ..perc.dsl import Mem, bits, flt
from . import live as LV
from . import program as P

F = np.float32
AT, TABLES, SIN, LINES = 0x00010000, 0x81300000, 0x81310000, 0x82500000


class Count(FP_.FProg):
    """the run mode, counting what it executes"""
    n = 0

    def e(self, text, note=""):
        self.n += 1
        super().e(text, note)


class Dsp:
    """one voice; params as live.Voice's"""

    def __init__(self, params: dict, note: float, vel: float = 0.8, seed: int = 1):
        self.L = P.Layout(AT, TABLES, SIN)
        data = P.tables_bytes()
        base = {TABLES + 4 * j: struct.unpack_from("<I", data, 4 * j)[0] for j in range(len(data) // 4)}
        base.update({SIN + 4 * j: bits(float(x)) for j, x in enumerate(L1.SIN_T)})
        self.mem = Mem(lambda a: base.get(a, 0x7FC00000))              # anything never written reads as NaN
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
        self.strike_cost = self._run(P.V2.strike)
        self.costs = []

    def _run(self, what) -> int:
        p = Count("run", mem=self.mem)
        p.pool, p.spill = {}, None
        what(P.V2(p, self.L))
        return p.n

    def note_off(self):
        self.mem.put(self.L.C["released"], 1)

    def block(self) -> np.ndarray:
        if self.mem.get(self.L.C["done"]):
            return np.zeros(LV.BLOCK, F)
        self.costs.append(self._run(P.V2.block))
        return np.array([flt(self.mem.get(self.L.sums + 4 * j)) for j in range(LV.BLOCK)], F)


def compare(params: dict, note: float, blocks: int, vel: float = 0.8, off: int | None = None, seed: int = 1):
    """(the DSP's samples, live's, the first differing sample or None, the Dsp)"""
    d, v = Dsp(params, note, vel, seed), LV.Voice(params, note, vel, seed=seed)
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
