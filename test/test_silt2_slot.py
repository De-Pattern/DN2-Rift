"""SILT 2's slot (silt2.slot) beside live.Voice: the frame's records, trigs and note-offs in, the slot's buffer out."""
import struct

import numpy as np
import pytest

from dnfw.fascia import bench as FB
from dnfw.fascia import live as L1
from dnfw.fascia import program as FP
from dnfw.perc.dsl import Mem, bits, flt
from dnfw.silt import machines as M1
from dnfw.silt2 import live as V
from dnfw.silt2 import model as M
from dnfw.silt2 import slot as S

F = np.float32
TABLES, LINES = 0x83000000, 0x82400000


def words(k):
    """panel K (model's) -> the frame's words"""
    out = {}
    for c, v in k.items():
        if c == "CENT":
            continue
        top, n = M1.SLOTS[c][3], len(M.CHOICES.get(c, ()))
        x = v if not n else next(x for x in range(128) if x * n >> 7 == v)
        out[c] = (x if top == 127 else next(y for y in range(top + 1) if int(y * F(127.0 / top) + F(0.502)) >= x)) << 8
    return out


def back(w):
    """the frame's words -> the panel the DSP reads"""
    k = {}
    for c, x in w.items():
        top, n = M1.SLOTS[c][3], len(M.CHOICES.get(c, ()))
        x = min(x >> 8, top)
        x = x if top == 127 else int(F(F(x) * F(127.0 / top)) + F(0.502))
        k[c] = min(x * n >> 7, n - 1) if n else x
    return k


class Ref:
    """the slot's schedule on live.Voice"""

    def __init__(self, t):
        self.v, self.next, self.seed, self.off = None, None, 0x2545F491 + t, False

    def knobs(self, v, k, cent):
        f = v.A.f
        v.k.update({c: f(k[c]) * (1.0 / 127.0) for c in M.CONTROLS[:24]}, CENT=F(cent))
        v.p.update({c: k[c] for c in M.CHOICES}, GLISS=k["GLISS"])

    def block(self, k, cent, trig, off, note, vel):
        if off:
            self.off = True
        fade = None
        if trig:
            self.next, self.off = (note, F(F(vel) * F(1.0 / 127.0))), False
            fade = self.v
        if fade is not None:
            self.knobs(fade, k, cent)
            y, g = [], F(1.0)
            for x in fade.block():
                g = F(g - F(1.0 / 32))
                y.append(F(F(x) * g))
            self.seed, self.v = fade.rng.s, None
            return y
        if self.next:
            n, vl = self.next
            self.v, self.next = V.Voice(dict(k, CENT=cent), n, vl, seed=self.seed), None
        if self.v is None:
            return [F(0.0)] * 32
        self.knobs(self.v, k, cent)
        if self.off:
            self.v.gate = False
        y = self.v.block()
        self.seed = self.v.rng.s
        if self.v.rest:
            self.v = None
        return y


class Rig:
    def __init__(self, t=3):
        self.t, self.L = t, S.Layout(FP.layout(), TABLES, LINES, S.LINES_STRIDE)
        self.L.quiet = None
        data = S.tables_bytes(self.L)
        w = {TABLES + 4 * j: x for j, x in enumerate(struct.unpack(f"<{len(data) // 4}I", data))}
        w.update({self.L.sin + 4 * j: bits(float(x)) for j, x in enumerate(L1.SIN_T)})
        w.update({FP.BUFFERS + 4 * j: FB.BUF0 + 128 * j for j in range(16)})
        self.mem = Mem(lambda a: w[a] if a in w else 0x7FC00000 | a & 0xFFFFF)      # (nothing is 0 that was not made so)
        for a in (self.L.stolen, self.L.strikes):
            self.mem.put(a + 4 * t, 0)
        self.ref, self.steps = Ref(t), []

    def block(self, k, trig, off, note, vel, semis=0.0):
        f, t, w = FB.Frame(), self.t, words(k)
        for c, x in w.items():
            f.half(168 + 2 * M1.SLOTS[c][1] + 146 * t, x)
        f.half(168 + 2 * S.TUNE_SLOT + 146 * t, S.TUNE_ZERO + int(256 * semis))
        f.half(FP.NOTE_OFFSET + 2 * t, FB.note_word(note))
        f.half(FP.VEL_OFFSET + 2 * t, vel << 8)
        for a, x in f.w.items():
            self.mem.put(a, x)
        self.mem.put(FP.TRIG_WORD, (1 << (16 + t)) if trig else 0)
        self.mem.put(FP.OFF_WORD, (1 << t) if off else 0)
        self.steps.append(S.run_voice(self.L, t, self.mem).steps)
        for a in range(self.L.kept, self.L.at, 4):         # every machine's voice shares these words
            self.mem.put(a, 0x7FC00000 | a & 0xFFFFF)
        a = np.array([flt(self.mem.get(FB.BUF0 + 128 * t + 4 * j)) for j in range(32)], F)
        b = np.array(self.ref.block(back(w), int(256 * semis) * (100.0 / 256.0), trig, off, note, vel), F)
        assert np.array_equal(a.view(np.uint32) & 0x7FFFFFFF, b.view(np.uint32) & 0x7FFFFFFF) or np.array_equal(a, b), (len(self.steps), a[:4], b[:4])
        return a


CASES = [(m, g, o) for (m, g), o in zip([(m, g) for m in M.MATS for g in ("BOW", "SPICC", "GLISS")], M.MODES * 3)]


@pytest.mark.parametrize("mat,gest,mode", CASES)
def test_a_note_struck_again_soon_and_released(mat, gest, mode):
    """the second note 9 blocks in: its lines are not all cleared yet, so the note clears the rest"""
    r, k = Rig(), M.panel(MAT=mat, GEST=gest, MODE=mode, VOICES=110, SPREAD=60, QUAL="DEEP", GLISS=90)
    a = np.concatenate([r.block(k, j in (0, 9, 60), j == 75, (45, 64, 52)[(j >= 9) + (j >= 60)], 100 if j < 9 else 70, 0.5 * (j > 30)) for j in range(100)])
    assert np.abs(a).max() > 1e-5 and np.isfinite(a).all()                  # (some are quiet at these settings)
    print(mat, gest, mode, "note", max(r.steps[0], r.steps[10], r.steps[61]), "then", max(r.steps[11:60]))


def test_the_knobs_move_while_it_sounds():
    r = Rig(12)
    for j in range(60):
        r.block(M.panel(MAT="SKIN", PRESS=2 * j, POS=127 - j, TENS=j, MORPH=2 * j, FORM=j, BODY=j), j == 0, False, 50, 110, j / 10 - 3)


def test_an_idle_slot_is_silent_and_a_released_one_rests():
    r, k = Rig(5), M.panel(MAT="SKIN", GEST="STACC")
    assert not any(r.block(k, False, j == 1, 60, 100).any() for j in range(3))
    for j in range(2500):
        r.block(k, j == 0, j == 20, 60, 100)
        if j > 30 and r.ref.v is None:
            break
    assert r.ref.v is None and r.mem.get(FP.layout().state + 5 * FP.STRIDE) == 0
    assert not r.block(k, False, False, 60, 100).any()


def test_the_words_fit():
    L = S.Layout(FP.layout(), TABLES, LINES, S.LINES_STRIDE)
    n = len(S.tables_bytes(L))
    print("free words:", (L.end - L.at) // 4, "tables:", n, "bytes")
    assert L.at <= L.end
