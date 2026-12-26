"""The voice budget's stage 2 (the owner, 2026-12-25): when a block is full, a locked track's released note goes first, then the oldest unlocked
voice (released before held), last the oldest locked one. perc.program.mnm_ages in the DSL's run mode against that rule written out: random
notes, releases and lock changes, the walk's order on every block (the guard leaves out from its end)."""
from __future__ import annotations

import pathlib
import random
import struct
import sys

import pytest

from dnfw.perc import dsl, guard as G, program as PP
from dnfw.sampler import machines as SM
from dnfw.waverider import dsp as D

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_fair_turns import BUF, L, SCR, _set_type      # noqa: E402

SETS = D.SMP_POOL_DDR + SM.SETS_AREA


def _mem(types_):
    mem = dsl.Mem()
    for u in range(16):
        _set_type(mem, u, types_.get(u, 0))
        mem.put(PP.BUFFERS + 4 * u, BUF + 0x100 * u)
        for k in range(32):
            mem.put(BUF + 0x100 * u + 4 * k, struct.unpack("<I", struct.pack("<f", 0.5))[0])
    return mem


def _order(mem, types_, trig=0, off=0, locks=0, magic=SM.SETS_MAGIC, mode=0):
    mem.put(SETS, magic)
    mem.put(SETS + 4, mode | locks << 16)
    mem.put(PP.TRIG_WORD, trig << 16)
    mem.put(PP.OFF_WORD, off)
    if trig:
        mem.put(G.LASTBITS, trig)              # (guard.keep_triggers, before the ages)
    PP.mnm_ages(dsl.Prog("run", mem), L)
    return [u for u in (mem.get(SCR + PP.ORDER_OFF + 4 * i) for i in range(16)) if u in types_]


@pytest.mark.parametrize("seed", range(6))
def test_the_walk_is_the_owners_order(seed):
    rng = random.Random(seed)
    types_ = {u: rng.choice((18, 19, 20, 22, 25, 26, 29, 8)) for u in rng.sample(range(16), 9)}
    mem = _mem(types_)
    age, rel = dict.fromkeys(types_, 0), dict.fromkeys(types_, False)
    locks = last = 0
    for b in range(60):
        trig = sum(1 << u for u in types_ if b == 0 or rng.random() < .06)
        off = sum(1 << u for u in types_ if b and rng.random() < .08)
        if rng.random() < .1:
            locks = rng.getrandbits(16)
        got = _order(mem, types_, trig, off, locks, mode=rng.choice((0, 1, 2)))
        last = trig or last
        for u in types_:
            if trig >> u & 1:
                age[u], rel[u] = 0, False
            else:
                age[u], rel[u] = age[u] + 1, rel[u] or bool(off >> u & 1)

        def place(u):
            if age[u] == 0:
                return (-1, 0, u)
            if last >> u & 1 and not rel[u]:   # the newest note, held, takes no class (F141)
                return (0, age[u], u)
            lk = locks >> u & 1
            return ((3 if lk else 2) if rel[u] else (0 if lk else 1), age[u], u)
        assert got == sorted(types_, key=place), (b, trig, off, locks)


def test_who_goes_first():
    """four voices of one age: held locked 0, held unlocked 1, released unlocked 2, released locked 3"""
    types_ = dict.fromkeys(range(4), 18)
    mem = _mem(types_)
    _order(mem, types_, 0b1111, locks=0b1001)
    assert _order(mem, types_, 0, 0b1100, 0b1001) == [0, 1, 2, 3]


def test_a_new_note_is_never_its_own_victim():
    """F141: eleven locked notes ringing, a twelfth on an unlocked track: it stays first until another note is struck, then goes before them"""
    types_ = dict.fromkeys(range(13), 18)
    mem = _mem(types_)
    _order(mem, types_, 0x7FF, locks=0x7FF)
    for trig in (1 << 11, 0, 0, 0):
        assert _order(mem, types_, trig, locks=0x7FF)[0] == 11
    assert _order(mem, types_, 1 << 12, locks=0x7FF)[-1] == 11


def test_no_settings_yet_is_the_order_as_it_was():
    """no magic (nothing sent, or garbage): no voice is locked: held before released, the newest first"""
    types_ = dict.fromkeys(range(4), 18)
    mem = _mem(types_)
    _order(mem, types_, 0b0011, locks=0xFFFF, magic=0x1234)
    _order(mem, types_, 0b1100, locks=0xFFFF, magic=0x1234)
    assert _order(mem, types_, 0, 0b0100, 0xFFFF, magic=0x1234) == [3, 0, 1, 2]


def test_a_very_old_note_and_an_empty_slot():
    """an age at its top stays under the class bit; a slot never struck (MNM_NONE) is last whatever the locks say"""
    types_ = dict.fromkeys(range(3), 18)
    mem = _mem(types_)
    _order(mem, types_, 0b011, locks=0b010)
    mem.put(G.LASTBITS, 0)                     # (another machine's note since)
    keys = SCR + PP.MNM_KEYS_OFF
    mem.put(keys + 4, (PP.MNM_AGE_TOP << 4) | 1)          # locked, as old as a key gets
    mem.put(keys + 8, PP.MNM_NONE | 2)
    for _ in range(3):
        assert _order(mem, types_, 0, 0, 0b010) == [1, 0, 2]


def test_the_switch(monkeypatch):
    monkeypatch.setattr(G, "LOCK_ORDER", False)
    types_ = dict.fromkeys(range(4), 18)
    mem = _mem(types_)
    _order(mem, types_, 0b0001)
    _order(mem, types_, 0b1110)
    assert _order(mem, types_, 0, 0, 0b0001) == [1, 2, 3, 0]
