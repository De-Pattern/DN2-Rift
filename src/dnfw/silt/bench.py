"""SILT's DSP program beside live.SlotVoice: the run mode (dnfw.silt.program) on a memory holding what the
DSP would (the frame's words, the trig and note-off masks, the tables, the lines), block for block
(test_silt_program, the SHARC runner's `silt` part)."""
from __future__ import annotations

import struct

import numpy as np

from ..fascia import bench as FB
from ..fascia import machines as FM
from ..organ import live as OL
from ..perc import guard as GD
from ..perc.dsl import Mem, flt
from . import live as LV
from . import program as P

BUF0 = FB.BUF0


def panel_knobs(**kw) -> list[int]:
    """a panel (page 4 by option name or number) as the 32 knobs a player sets"""
    out = []
    for c in LV.CONTROLS:
        v = kw.get(c, LV.DEFAULTS[c])
        if c in LV.CHOICES:
            if isinstance(v, str):
                v = LV.CHOICES[c].index(v)
            out.append(LV.option_knob(int(v), len(LV.CHOICES[c])))
        else:
            out.append(int(v))
    return out


def knobs_words(knobs: list[int]) -> list[int]:
    return [FM.word_of(ride, min(max(int(k), 0), 127)) for k, ride in zip(knobs, OL.RIDES)]


def knobs_seen(words: list[int]) -> list[int]:
    return [OL.knob_of(w, FM.SLOTS[ride][3]) for w, ride in zip(words, OL.RIDES)]


class Frame(FB.Frame):
    def silt(self, t: int, words: list[int], note: float, trig: bool, vel: int = 127, off: bool = False,
             tune: int = LV.TUNE_ZERO):
        for w, ride in zip(words, OL.RIDES):
            self.half(168 + 2 * FM.SLOTS[ride][1] + 146 * t, w)
        self.half(168 + 2 * 25 + 146 * t, tune)        # 2026-12-19: TUNE (WaveTone's record 238; live.TUNE_MOD)
        self.half(148 + 2 * t, P.TYPE)
        self.half(P.NOTE_OFFSET + 2 * t, FB.note_word(note))
        self.half(FB.P.VEL_OFFSET + 2 * t, (int(vel) & 0xFF) << 8)
        tw = self.w.get(FB.TRIG, 0)
        if trig:
            tw |= 1 << (16 + t)
        self.w[FB.TRIG] = tw
        ow = self.w.get(P.OFF_WORD, 0)
        if off:
            ow |= 1 << t
        self.w[P.OFF_WORD] = ow


def table_mem(L: P.Layout) -> dict[int, int]:
    data = P.tables_bytes()
    return {L.tables + 4 * k: struct.unpack_from("<I", data, 4 * k)[0] for k in range(len(data) // 4)}


class Dsp:
    def __init__(self, L: P.Layout | None = None, fill=None):
        self.L = L or P.layout()
        self.base = table_mem(self.L)
        for t in range(16):
            self.base[FB.P.BUFFERS + 4 * t] = BUF0 + 128 * t
        self.base[GD.LIMIT] = 400_000              # 2026-12-24: a frame with room (guard.if_crowded); crowded(True): none left, a note is LIGHT
        self.fill = fill
        self.mem = Mem(self._read)
        self.frame = {}
        self.steps = 0

    def crowded(self, on: bool) -> None:
        self.base[GD.LIMIT] = 0 if on else 400_000
        self.mem.w.pop(GD.LIMIT, None)

    def _read(self, a: int) -> int:
        if a in self.frame:
            return self.frame[a]
        if a in self.base:
            return self.base[a]
        return self.fill(a) if self.fill else 0

    def block(self, frame: Frame, slots) -> dict[int, np.ndarray]:
        self.frame = frame.w
        for a in list(frame.w):
            self.mem.w.pop(a, None)
        out = {}
        for t in slots:
            p, _ = P.run_voice(self.L, self._read, t, self.mem)
            self.steps = p.steps
            buf = BUF0 + 128 * t
            out[t] = np.array([flt(self.mem.get(buf + 4 * k)) for k in range(LV.SUB)], np.float32)
        return out


def compare(knobs_of, events: dict, blocks: int, slot: int = 0, dsp: Dsp | None = None,
            offs=(), vels: dict | None = None, stop_at_first=True, light=()):
    """slot SLOT for BLOCKS blocks; EVENTS: block -> note (a trig); OFFS: the blocks with a note-off;
    KNOBS_OF(block) -> the 32 knobs. LIGHT: the blocks that find the frame crowded. -> (dsp output, live output, first mismatching block or None)"""
    dsp = dsp or Dsp()
    v = LV.SlotVoice(slot)
    a, b, first = [], [], None
    for k in range(blocks):
        words = knobs_words(knobs_of(k))
        trig = k in events
        note = events.get(k, 60.0)
        vel = (vels or {}).get(k, 127)
        off = k in offs
        dsp.crowded(k in light)
        v.light = k in light
        f = Frame()
        f.silt(slot, words, note, trig, vel, off)
        got = dsp.block(f, [slot])[slot]
        want = v.dsp_block(knobs_seen(words), trig, FB.note_seen(note), vel, off)
        a.append(got)
        b.append(want)
        if first is None and not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
            first = k
            if stop_at_first:
                break
    return np.concatenate(a), np.concatenate(b), first
