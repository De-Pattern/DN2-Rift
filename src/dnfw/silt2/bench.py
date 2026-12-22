"""SILT 2's slot as live.Voice plays it (the tests' and the runner's reference), and the frame's words of a panel."""
from __future__ import annotations

import numpy as np

from ..silt import machines as M1
from . import live as V
from . import model as M

F = np.float32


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
        from . import slot as S
        self.v, self.next, self.seed, self.off = None, None, 0x2545F491 + t, False
        self.S, self.dirty = S, S.SET_WORDS

    def knobs(self, v, k, cent):
        f = v.A.f
        v.k.update({c: f(k[c]) * (1.0 / 127.0) for c in M.CONTROLS[:24]}, CENT=F(cent))
        v.p.update({c: k[c] for c in M.CHOICES}, GLISS=k["GLISS"])

    def block(self, k, cent, trig, off, note, vel, gap=False):
        """GAP: the guard left out the block before this one"""
        y = self.sound(k, cent, trig, off, note, vel, gap)
        self.dirty = max(0, self.dirty - self.S.CLEAR)
        return y

    def sound(self, k, cent, trig, off, note, vel, gap=False):
        if off:
            self.off = True
        if trig:
            self.next, self.off = (note, F(F(vel) * F(1.0 / 127.0))), False
        if gap and self.S.GAP and self.next and self.v is not None:      # the note before was silent already: it does not come back
            self.seed, self.v = self.v.rng.s, None
        fade = self.v if self.next else None
        if fade is not None and self.dirty:                 # the note before sounds on until the new one's lines are clear
            self.dirty = max(0, self.dirty - self.S.CLEAR_HELD)
        elif fade is not None:
            self.knobs(fade, k, cent)
            y, g = [], F(1.0)
            for x in fade.block():
                g = F(g - F(1.0 / 32))
                y.append(F(F(x) * g))
            self.seed, self.v = fade.rng.s, None
            return y
        elif self.next:
            self.dirty = max(0, self.dirty - self.S.CLEAR_NOW)
            if self.dirty:                       # its lines are not clear yet: it waits
                return [F(0.0)] * 32
            self.dirty = self.S.SET_WORDS
            n, vl = self.next
            self.v, self.next = V.Voice(dict(k, CENT=cent), n, vl, seed=self.seed), None
            self.seed = self.v.rng.s                 # set up in a silent block, heard from the next
            return [F(0.0)] * 32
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
