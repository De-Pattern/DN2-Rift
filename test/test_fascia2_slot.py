"""FASCIA 2's slot (fascia2.slot) beside live.Voice: the frame's records, trigs and note-offs in, the slot's buffer out."""
import struct

import numpy as np
import pytest

from dnfw.fascia import bench as FB
from dnfw.fascia import live as L1
from dnfw.fascia import machines as FM
from dnfw.fascia import program as FP
from dnfw.fascia2 import live as LV
from dnfw.fascia2 import machines as M2
from dnfw.fascia2 import model as M
from dnfw.fascia2 import program as P
from dnfw.fascia2 import slot as S
from dnfw.perc.dsl import Mem, bits, flt

TABLES = 0x83000000                                   # (this test's own place for them)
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


class Rig:
    def __init__(self, t=3):
        self.t, self.L = t, S.Layout(FP.layout(), TABLES, 0x82500000, 0x5000)
        self.L.quiet = None
        data = S.tables_bytes()
        self.w = {TABLES + 4 * j: struct.unpack_from("<I", data, 4 * j)[0] for j in range(len(data) // 4)}
        self.w.update({self.L.sin + 4 * j: bits(float(x)) for j, x in enumerate(L1.SIN_T)})
        self.w.update({S.BUFFERS + 4 * j: FB.BUF0 + 128 * j for j in range(16)})
        self.mem = Mem(lambda a: self.w.get(a, 0))
        self.seed, self.voice, self.pend, self.fading = 0x2545F491 + t, None, None, False

    def frame(self, w, trig, off, note, vel):
        f, t = FB.Frame(), self.t
        for c, x in w.items():
            f.half(168 + 2 * M2.SLOTS[c][1] + 146 * t, x)
        f.half(FP.NOTE_OFFSET + 2 * t, FB.note_word(note))
        f.half(FP.VEL_OFFSET + 2 * t, vel << 8)
        for a, x in f.w.items():
            self.mem.put(a, x)
        self.mem.put(FP.TRIG_WORD, (1 << (16 + t)) if trig else 0)
        self.mem.put(FP.OFF_WORD, (1 << t) if off else 0)

    def dsp(self):
        S.run_voice(self.L, self.t, self.mem)
        at = FB.BUF0 + 128 * self.t
        return np.array([flt(self.mem.get(at + 4 * j)) for j in range(32)], np.float32)

    def live(self, w, trig, off, note, vel):
        p = seen(w)
        if off and self.voice and not trig:
            self.voice.note_off()
        if trig:
            self.pend, self.fading = (note, vel), self.voice is not None
        v = self.voice
        if v is not None:
            v.k = {c: LV.knob(p[c]) for c in v.k if c in p} | {"TUNE": v.k["TUNE"]}
        if self.fading:
            y = v.block() * np.array([1.0 - (j + 1) / 32 for j in range(32)], np.float32)
            self.seed, self.voice, self.fading = v.rng.s, None, False
            return y
        if self.pend:
            v = LV.Voice(p, self.pend[0], np.float32(self.pend[1]) * LV.INV127)
            # (the slot's own noise goes on from note to note: struck again with its state)
            real = LV.XS
            LV.XS = lambda _s, s=self.seed: _state(real, s)
            try:
                v = LV.Voice(p, self.pend[0], np.float32(self.pend[1]) * LV.INV127)
            finally:
                LV.XS = real
            self.voice, self.pend = v, None
        if v is None:
            return np.zeros(32, np.float32)
        y = v.block()
        self.seed = v.rng.s
        if v.done:
            self.voice = None
        return y


def _state(XS, s):
    x = XS(1)
    x.s = s
    return x


def play(steps, t=3):
    """STEPS: (panel, trig, off, note, vel) a block"""
    r, a, b = Rig(t), [], []
    for k, trig, off, note, vel in steps:
        w = words(k)
        r.frame(w, trig, off, note, vel)
        a.append(r.dsp())
        b.append(r.live(w, trig, off, note, vel))
    a, b = np.concatenate(a), np.concatenate(b)
    d = np.nonzero(a.view(np.uint32) != b.view(np.uint32))[0]
    assert not len(d), (int(d[0]), a[d[0]], b[d[0]])
    return a


def test_the_builds_tables_are_the_programs(monkeypatch):
    from dnfw.waverider import dsp
    one = dsp._fsc_tables()
    monkeypatch.setattr(FM, "FASCIA_V1", False)
    assert dsp._fsc_tables() == S.tables_bytes() != one            # (stale: scripts/gen_fascia_asm.py writes tables.json)


def test_the_tables_fit_fascia_1s_room():
    assert S.TABLE_WORDS <= FP.TABLE_WORDS, (S.TABLE_WORDS, FP.TABLE_WORDS)
    assert S.layout().end <= FP.layout().rets


@pytest.mark.parametrize("body", M.BODIES)
@pytest.mark.parametrize("exct", ("MALLET", "BOW"))
def test_a_note_struck_again_and_released(body, exct):
    k = panel(BODY=body, EXCT=exct, VARY=60, CHAR=40)
    a = play([(k, j in (0, 9), j == 14, 57 if j < 9 else 64, 100 if j < 9 else 70) for j in range(18)])
    assert np.abs(a[:288]).max() > 1e-3 and np.isfinite(a).all()          # (a string is first heard a period in: 218 samples)


def test_the_knobs_move_while_it_sounds():
    ks = [panel(BODY="MODAL", FDBK=f, LPG=g, FOLD=o, TREM=r, LEV=100) for f, g, o, r in
          ((0, 0, 0, 0), (60, 0, 0, 0), (60, 80, 0, 50), (0, 80, 60, 50), (0, 0, 60, 0))]
    play([(ks[j // 2], j == 0, False, 52, 110) for j in range(10)])


def test_an_idle_slot_is_silent_and_reads_nothing():
    a = play([(panel(), False, j == 1, 60, 100) for j in range(3)], t=12)
    assert not a.any()
