"""SILT 2's slot (silt2.slot) beside live.Voice: the frame's records, trigs and note-offs in, the slot's buffer out."""
import struct

import numpy as np
import pytest

from dnfw.fascia import bench as FB
from dnfw.fascia import live as L1
from dnfw.fascia import program as FP
from dnfw.perc import guard as G
from dnfw.perc.dsl import Prog, Mem, bits, flt
from dnfw.silt import machines as M1
from dnfw.silt2 import model as M
from dnfw.silt2 import slot as S
from dnfw.silt2.bench import Ref, back, words

F = np.float32
TABLES, LINES = 0x83000000, 0x82400000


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
        self.blocks, self.gap = 1000, False

    def left_out(self, n):
        """the guard leaves the slot out of N blocks"""
        self.blocks, self.gap = self.blocks + n, n > 0 or self.gap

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
        self.blocks += 1
        self.mem.put(G.BLOCKS, self.blocks & 0xFFFFFFFF)
        self.steps.append(S.run_voice(self.L, t, self.mem).steps)
        for a in range(self.L.kept, self.L.at, 4):         # every machine's voice shares these words
            self.mem.put(a, 0x7FC00000 | a & 0xFFFFF)
        a = np.array([flt(self.mem.get(FB.BUF0 + 128 * t + 4 * j)) for j in range(32)], F)
        b = np.array(self.ref.block(back(w), int(256 * semis) * (100.0 / 256.0), trig, off, note, vel, self.gap), F)
        self.gap = False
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


@pytest.mark.parametrize("every", (4, 8, 15, 30))
def test_a_fast_roll_goes_on_sounding(every):
    """2026-12-22 (the scene mixcut): a note every 2.7 ms to 20 ms. The note before sounds until the new one's lines are clear; before that the slot
    faded, waited and was struck again: nearly silent every 8 blocks"""
    r, k = Rig(), M.panel()
    heard = [float(np.abs(r.block(k, j % every == 0, False, 45 + j // every % 5, 110)).max()) > 1e-5 for j in range(120)]
    gap = max(len(g) for g in "".join("x" if h else "." for h in heard[24:]).split("x"))
    assert gap <= 3 and sum(heard[24:]) > 0.7 * len(heard[24:]), (gap, sum(heard[24:]))


@pytest.mark.parametrize("since,out", [(40, 2), (40, 1), (4, 2), (12, 30)])
def test_a_note_after_a_gap_does_not_bring_the_old_one_back(since, out):
    """the auditor's F117: the guard left the slot out, then a trig: silence until the new note, no block of the one before (it came back at full level)"""
    r, k = Rig(), M.panel()
    for j in range(since):
        last = r.block(k, j == 0, False, 48, 110)
    assert since < 12 or np.abs(last).max() > 1e-3
    r.left_out(out)
    ys = [r.block(k, j == 0, False, 60, 110) for j in range(30)]
    first = next(j for j, y in enumerate(ys) if np.abs(y).max() > 0)
    assert first <= 9 and np.abs(ys[first][:2]).max() < 2e-3 and max(np.abs(y).max() for y in ys) > 1e-3, (first, ys[first][:4])


def test_a_note_that_waits_through_a_gap():
    """struck, its lines not clear yet, then left out: the same"""
    r, k = Rig(), M.panel()
    for j in range(40):
        r.block(k, j in (0, 36), False, 48 + j // 36, 110)
    r.block(k, True, False, 60, 110)
    r.left_out(3)
    ys = [r.block(k, False, False, 60, 110) for _ in range(20)]
    first = next(j for j, y in enumerate(ys) if np.abs(y).max() > 0)
    assert first >= 1 and np.abs(ys[first][:2]).max() < 2e-3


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


def test_the_guards_floor_follows_the_players():
    T_WORD, t = 0x5000, 5
    for mode in M.MODES:
        for qual in M.QUALS:
            w, f, mem = words(M.panel(MODE=mode, QUAL=qual)), FB.Frame(), Mem(lambda a: 0)
            for c, x in w.items():
                f.half(168 + 2 * M1.SLOTS[c][1] + 146 * t, x)
            for a, x in f.w.items():
                mem.put(a, x)
            mem.put(T_WORD, t)
            p = Prog("run", mem=mem)
            S.guard_floor(p, T_WORD)
            assert p.r[13] == (S.FLOOR_SOLO if mode == "SOLO" else S.FLOOR if qual == "DEEP" else S.FLOOR_PAIR), (mode, qual)
            assert M.panel(MODE=mode, QUAL=qual)["MODE"] == back(w)["MODE"]
