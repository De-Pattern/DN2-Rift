"""STRATA's DSP program beside live.Voice: the run mode on a memory holding what the DSP would (the
frame's words, the trig mask, the tables), block for block (test_spall_program; the SHARC runner's
`spall` part)."""
from __future__ import annotations

import struct

import numpy as np

from ..fascia import bench as FB
from ..fascia import machines as FM
from ..fascia import program as FP_
from ..organ import live as OL
from ..perc.dsl import Mem, flt
from . import live as LV
from . import machines as DM   # (STRATA's)
from . import program as P

BUF0 = FB.BUF0
RIDES = [DM.RIDES[c] for c in DM.CONTROLS]
from ..waverider import dsp as _dsp
TABLES = _dsp.STRATA_TABLES_DDR               # RIFT v0.41: over the link
F = np.float32


def panel_knobs(**kw) -> list[int]:
    d = dict(DM.KNOB_DEFAULTS)
    d.update(kw)
    return [d[c] if d[c] != int(d[c]) else int(d[c]) for c in DM.CONTROLS]


def knobs_words(knobs: list[int]) -> list[int]:
    """(a knob with a fraction, as an LFO leaves it: its 1/256 steps)"""
    return [DM.word_of(c, min(max(int(k), 0), 127)) if k == int(k) or c in ("TUNE", "SEED", "SPRD") else
            min(max(int(k * 256 * DM.SLOTS[c][3] / 127), 0), DM.SLOTS[c][3] << 8) for k, c in zip(knobs, DM.CONTROLS)]


def fine_of(w: int, top: int) -> float:
    """live.FINE: between the two whole knobs the word lies between, in proportion"""
    w = min(w & 0xFFFF, top << 8)
    a = OL.knob_of(w & 0xFF00, top)
    return a + (OL.knob_of((w & 0xFF00) + 256, top) - a) * (w & 0xFF) / 256 if w & 0xFF else a


def knobs_seen(words: list[int]) -> list[int]:
    return [fine_of(w, DM.SLOTS[c][3]) if LV.FINE and c not in ("TUNE", "SEED", "SPRD") else w & 0xFFFF if DM.STOCK_TUNE and c == "TUNE" else OL.knob_of(w, DM.SLOTS[c][3])   # (TUNE: the word, live.tune_semis)
            for w, c in zip(words, DM.CONTROLS)]


def live_knobs(seen: list[int]) -> dict:
    return dict(zip(DM.CONTROLS, seen))


class Frame(FB.Frame):
    def dd(self, t: int, words: list[int], note: float, trig: bool, vel: int = 127):
        for w, ride in zip(words, RIDES):
            self.half(168 + 2 * DM.SLOTS[DM.CONTROLS[RIDES.index(ride)]][1] + 146 * t, w)
        self.half(148 + 2 * t, P.TYPE)
        self.half(FB.P.NOTE_OFFSET + 2 * t, FB.note_word(note))
        self.half(FB.P.VEL_OFFSET + 2 * t, (int(vel) & 0xFF) << 8)
        tw = self.w.get(FB.TRIG, 0)
        if trig:
            tw |= 1 << (16 + t)
        self.w[FB.TRIG] = tw


def table_mem(L: P.Layout) -> dict[int, int]:
    data = P.tables_bytes()
    return {L.tables + 4 * k: struct.unpack_from("<I", data, 4 * k)[0] for k in range(len(data) // 4)}


class Dsp:
    def __init__(self, L: P.Layout | None = None):
        self.L = L or P.Layout(FP_.layout(), TABLES)
        self.base = table_mem(self.L)
        for t in range(16):
            self.base[FB.P.BUFFERS + 4 * t] = BUF0 + 128 * t
        self.mem = Mem(self._read)
        self.frame = {}
        self.steps = 0

    def _read(self, a: int) -> int:
        if a in self.frame:
            return self.frame[a]
        return self.base.get(a, 0)

    def block(self, frame: Frame, slots) -> dict[int, np.ndarray]:
        self.frame = frame.w
        for a in list(frame.w):
            self.mem.w.pop(a, None)
        out = {}
        for t in slots:
            p, _ = P.run_voice(self.L, self._read, t, self.mem)
            self.steps = p.steps
            buf = BUF0 + 128 * t
            out[t] = np.array([flt(self.mem.get(buf + 4 * k)) for k in range(LV.BLOCK)], np.float32)
        return out


def compare(knobs_of, events: dict, blocks: int, slot: int = 0, dsp: Dsp | None = None, vel: int = 127,
            stop_at_first=True):
    """slot SLOT for BLOCKS blocks; EVENTS: block -> note (a trig); KNOBS_OF(block) -> the 24 knobs.
    -> (dsp output, live output, first mismatching block or None)"""
    dsp = dsp or Dsp()
    v = LV.Voice()
    a, b, first = [], [], None
    for k in range(blocks):
        words = knobs_words(knobs_of(k))
        trig = k in events
        note = events.get(k, 60.0)
        f = Frame()
        f.dd(slot, words, note, trig, vel)
        got = dsp.block(f, [slot])[slot]
        want = v.block(live_knobs(knobs_seen(words)), FB.note_seen(note), trig, vel)
        a.append(got)
        b.append(want)
        if first is None and not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
            first = k
            if stop_at_first:
                break
    return np.concatenate(a), np.concatenate(b), first
