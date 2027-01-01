"""SPALL's DSP program (run mode) is live.Voice bit for bit: every particle type, every oscillator algorithm,
clumps and memory, every knob moving, random panels, retrigs, and a negative control."""
import random

import numpy as np
import pytest

from dnfw.spall import bench as B
from dnfw.spall import ddr
from dnfw.spall import live as L
from dnfw.spall import program as P


def test_the_committed_tables_are_the_programs():
    assert ddr.tables_bytes() == P.tables_bytes()


@pytest.mark.parametrize("ty", range(4))
@pytest.mark.parametrize("alg", range(3))
def test_each_type_and_algorithm(ty, alg):
    a, b, first = B.compare(lambda k: B.panel_knobs(TYPE=32 * ty + 5, ALG=43 * alg + 5, DENS=100, SIZE=70,
                                                    CLMP=60, GAP=30),
                            {1: 52.0}, 24)
    assert first is None, first
    assert np.abs(b).max() > 0.01


def test_memory_repeats_and_single_events():
    a, b, first = B.compare(lambda k: B.panel_knobs(MEM=40, DENS=110, TYPE=70), {1: 60.0, 20: 48.0}, 30)
    assert first is None, first
    a, b, first = B.compare(lambda k: B.panel_knobs(DENS=0, RING=110, MIX=127), {1: 60.0, 9: 67.0}, 16)
    assert first is None, first


@pytest.mark.parametrize("seed", range(4))
def test_random_panels(seed):
    def kn(k):
        r = random.Random(seed * 1000 + k // 5)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(16)]
    a, b, first = B.compare(kn, {1: 40.0 + 9 * seed, 14: 72.0, 22: 60.5}, 28)
    assert first is None, first


def test_every_knob_moving():
    base = B.panel_knobs()

    def kn(k):
        return [(base[j] + 7 * k * (j + 1)) % 128 for j in range(16)]
    a, b, first = B.compare(kn, {1: 60.0, 10: 62.0, 20: 50.0}, 28)
    assert first is None, first


def test_silent_before_a_note():
    a, b, first = B.compare(lambda k: B.panel_knobs(), {12: 60.0}, 16)
    assert first is None and not np.abs(a[:12 * 32]).any() and np.abs(a[12 * 32:]).max() > 0.01


def test_the_comparison_sees_a_wrong_program():
    """negative control: live with another knob than the frame's is caught"""
    kn = B.panel_knobs(TYPE=70)
    dsp = B.Dsp()
    v = L.Voice()
    seen = None
    for k in range(20):
        f = B.Frame()
        words = B.knobs_words(kn)
        f.dd(0, words, 60.0, k == 1)
        got = dsp.block(f, [0])[0]
        lk = B.live_knobs(B.knobs_seen(words))
        lk["TUNE"] += 1
        want = v.block(lk, B.FB.note_seen(60.0), k == 1)
        if not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
            seen = k
            break
    assert seen is not None


def test_levels_are_sane():
    for kn in ({}, dict(TYPE=40), dict(TYPE=80, ALG=100, DENS=70), dict(TYPE=120, CLMP=80, DENS=80)):
        y = L.render(0.5, **kn)
        assert np.isfinite(y).all() and np.abs(y).max() <= 0.9 and np.abs(y).max() > 0.01


def test_emits():
    from dnfw.fascia import program as FP_
    p = FP_.FProg("emit", prefix="spt")
    p.pool = {}
    p.spill = None
    L_ = P.Layout(FP_.layout(), B.TABLES)
    p.scr = (L_.scratch, L_.scratch_end, L_.base5)
    g = P.voice(p, L_)
    g.emit_rts()


def test_fascia_asm_has_no_label_twice():
    """RIFT v0.25 (the gate's silt part): SPALL's routines were named as SILT's (s_render), so fascia.asm
    had the label twice and SILT's calls reached one of them only. Every label once."""
    import collections
    import pathlib
    asm = (pathlib.Path(__file__).resolve().parent.parent / "csrc/waverider/sharc/fascia.asm").read_text(encoding="utf-8")
    labels = [ln[:-1] for ln in asm.splitlines() if ln.endswith(":") and not ln.startswith(" ")]
    twice = [k for k, n in collections.Counter(labels).items() if n > 1]
    assert not twice, twice


def test_the_resonators_q_limit():
    """each resonator's pole held to 1 - pi w / Q_MAX: a ring's T60 is ln(1000) Q / (pi f) at most. v0.43's 700: 0.10 s at
    FRQA 127 (15.4 kHz), RING's whole travel at FRQA 32; the owner's pick of 2026-12-28 (ROUND_Q, 90): 0.013 s and 1.37 s"""
    import math
    from dnfw.spall import live as SL
    fs = 48000.0
    assert SL.Q_MAX == (90.0 if SL.ROUND_Q else 700.0)
    for knob, want in ((127, 0.0129), (32, 1.37)) if SL.ROUND_Q else ((127, 0.10), (32, None)):
        fc = 30.0 * 2 ** (knob / 127.0 * 9.0)
        w = fc / fs
        r_cap = 1.0 - math.pi * w / SL.Q_MAX
        t60 = -math.log(1e-3) / (-math.log(r_cap) * fs)
        if want is not None:
            assert abs(t60 - want) / want < 0.10, t60
        else:
            assert t60 > 5.12, t60


def test_ring_a_does_not_run_ring_b_into_the_clip():
    """0.62 (the owner: "a blown out scratchy feedback sound"): FRQB on FRQA with COUP up stays under full scale before the
    output's clip (it was 3.8 at COUP 20 and Q 90, 24 at COUP 127); without COUP_HOLD the same panel goes over (the control)"""
    from dnfw.spall import live as SL
    from dnfw.spall import machines as DM
    k = {c: v for c, v in DM.KNOB_DEFAULTS.items()}
    k.update({c: (DM.OPT_DEFAULTS[c] * 128 + 64) // len(DM.CHOICES[c]) for c in DM.OPT_DEFAULTS})
    k.update(FRQA=60, FRQB=60, COUP=127, RING=90)
    if SL.STOCK_TUNE:
        k["TUNE"] = getattr(SL._FM, "TUNE_CENTRE", k["TUNE"])
    sat, hold, worst = SL.sat, SL.COUP_HOLD, {}
    try:
        for on in (True, False):
            seen = []
            SL.sat = lambda x: (seen.append(abs(float(x))), sat(x))[1]
            SL.COUP_HOLD = on
            SL.render(0.4, **k)
            worst[on] = max(seen)
    finally:
        SL.sat, SL.COUP_HOLD = sat, hold
    assert hold and worst[True] < 1.0 < worst[False], worst


def test_fine_the_dsp_is_the_model_under_an_lfo(monkeypatch):
    """0.62-t23 (live.FINE): knobs with fractions; without them the model is another"""
    def lfo(k):
        w = np.sin(2 * np.pi * min(k, 14) / 45)
        return B.panel_knobs(FRQA=60 + 30 * w, FRQB=96 - 20 * w, RING=60 + 20 * w, COUP=20 + 15 * w, MIX=80 + 20 * w, SIZE=70 + 9 * w, GAP=40 + 30 * w,
                             EDGE=90 - 30 * w, SPRD=30 + 9 * w, LEV=100 - 20 * w, DENS=90 + 9 * w)
    a, b, first = B.compare(lfo, {1: 48.0, 11: 55.0}, 18)
    assert first is None, first
    monkeypatch.setattr(L, "FINE", ())
    v, out = L.Voice(0), []
    for k in range(18):
        out.append(v.block(B.live_knobs(B.knobs_seen(B.knobs_words(lfo(k)))), 48.0 if k < 11 else 55.0, k in (1, 11)))
    assert not np.array_equal(np.concatenate(out), b)
