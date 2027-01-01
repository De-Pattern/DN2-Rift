"""STRATA FIELD (docs/strata-field.md): the DSP program is its model, bit for bit; without the mark it is STRATA; and the program without FIELD is as it was"""
import os
import pathlib
import subprocess
import sys

import numpy as np
import pytest

from dnfw.strata import bench as B
from dnfw.strata import field as FD
from dnfw.strata import live as L
from dnfw.strata import program as P

CHECK = pathlib.Path(__file__).resolve().parent.parent / "scripts/strata_field_check.py"


@pytest.mark.parametrize("name, blocks, mode", [("zero", 60, "on"), ("erod", 60, "on"), ("busy", 300, "on"), ("bed", 60, "on"), ("settle", 200, "on"),
                                                ("late", 200, "on"), ("random", 60, "on"), ("lfo", 100, "on"), ("busy", 200, "mid"), ("random", 100, "mid"),
                                                ("erod", 60, "off"), ("discharge", 60, "off")])
def test_the_program_is_the_model(name, blocks, mode):
    r = subprocess.run([sys.executable, str(CHECK), name, str(blocks), mode], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr[-800:]


def test_off_at_build_strata_is_as_it_was():
    code = "from dnfw.strata import program as P; assert not P.FIELD and P.VOICE_WORDS == 319 + int(P.LV.LEV_LINE) and 'frng' not in P.VOICE.off"
    src = str(CHECK.parent.parent / "src")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={**os.environ, "DNFW_FIELD": "0", "PYTHONPATH": src})
    assert r.returncode == 0, r.stderr[-800:]


def test_at_erod_0_field_is_strata():
    assert L.render(0.1, 48, EROD=0).tobytes() == L.render(0.1, 48, EROD=0, field=True).tobytes()


def test_the_cheap_curves_are_near_the_prototypes():
    u = np.linspace(0, 1, 101)
    assert max(abs(float(FD.Field.wait(np.float32(x))) + np.log(1 - 0.98 * x)) for x in u) < 0.06
    assert max(abs(x * (0.36 + 0.64 * x) - x ** 1.6) for x in u) < 0.03
    q = 1 - u
    assert max(abs(x * x * (0.516 + 0.484 * x) - x ** 2.4) for x in q) < 0.02


def test_the_guards_floor_with_field():
    """FIELD's COHE does not couple: it is asked FIELD's own floor whatever COHE reads; RING or BED ask the full one, as on STRATA; an unmarked track as before"""
    assert P.FIELD
    from dnfw.fascia import bench as FB
    from dnfw.perc.dsl import Mem, Prog
    from dnfw.strata import machines as SM
    T_WORD, t = 0x5000, 5
    for mark in (0, SM.FIELD_MARK, SM.FIELD_MARK + 1):
        for on in ({}, {"COHE": 94}, {"RING": 1}, {"BED": 1}, {"COHE": 94, "BED": 3}):
            f, mem = FB.Frame(), Mem(lambda a: 0)
            for c, v in on.items():
                f.half(168 + 2 * SM.SLOTS[c][1] + 146 * t, v << 8)
            f.half(168 + 2 * SM.FIELD_SLOT + 146 * t, mark)
            for a, x in f.w.items():
                mem.put(a, x)
            mem.put(T_WORD, t)
            p = Prog("run", mem=mem)
            P.guard_floor(p, T_WORD, P.FLOOR_COUPLED)
            field = mark == SM.FIELD_MARK
            want = P.FLOOR_COUPLED if {"RING", "BED"} & set(on) or ("COHE" in on and not field) else P.FLOOR_FIELD if field else P.FLOOR_FREE
            assert p.r[13] == want, (hex(mark), on)


def _largest_step():
    """the largest change of one partial's level over a block, as a share of the note's largest level, at the block FIELD is turned on (150) and off (300)"""
    ks = dict(zip(L.CONTROLS, B.panel_knobs(EROD=100, FLOW=80, COHE=60)))
    v, events, was = L.Voice(0), FD.Field(), []
    for k in range(320):
        v.field = events if 150 <= k < 300 else None
        v.block(ks, 36.0, k == 0)
        was.append(np.array(v.amp))
    return {k: float(np.max(np.abs(was[k] - was[k - 1])) / max(x.max() for x in was)) for k in (150, 300)}


def test_a_change_of_the_choice_under_a_note_is_no_step():
    """F170: in one block the root went from an eighth of its level to all of it; every partial now goes at most a quarter of the way a block"""
    assert max(_largest_step().values()) <= 0.26


def test_off_keeps_what_safe_asks_before_hard():
    """F172 (REVIEW-v0.62-t21 B1): the word OFF's margin is read from holds SAFE's asking on every setting"""
    from dnfw.perc import guard as G
    from dnfw.perc.dsl import Mem, Prog
    for gmask, gshift in ((0xFFFFFFFF, -32), (0, -32), (0xFFFFFFFF, -2)):
        for struck, want in ((False, 12_000), (True, 30_000)):
            mem = Mem(lambda a: 0)
            for a, x in ((0x5000, 3), (G.COST_SMP + 12, 7000), (G.GMASK, gmask), (G.GSHIFT, gshift & 0xFFFFFFFF), (0x5004, (8 << 16) if struck else 0)):
                mem.put(a, x)
            p = Prog("run", mem=mem)
            G.around(p, 0x5000, G.COST_SMP, 0x254a60, lambda: None, trig=0x5004, floor=30_000, to_hard=30_000, off_ask=0x5008)
            assert mem.get(0x5008) == want, (gmask, struck, mem.get(0x5008))
