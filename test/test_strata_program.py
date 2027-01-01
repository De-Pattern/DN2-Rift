"""STRATA's DSP program (run mode) is live.Voice bit for bit: the materials, every mechanism on its own,
random panels, every knob moving, retrigs, velocity, and a negative control."""
import random

import numpy as np
import pytest

from dnfw.strata import bench as B
from dnfw.strata import ddr
from dnfw.strata import live as L
from dnfw.strata import program as P


def test_the_committed_tables_are_the_programs():
    assert ddr.tables_bytes() == P.tables_bytes()


def test_init_and_a_retrig():
    a, b, first = B.compare(lambda k: B.panel_knobs(), {1: 60.0, 9: 67.0}, 14, vel=100)
    assert first is None, first
    assert np.abs(b).max() > 0.01


@pytest.mark.parametrize("scan", (0, 30, 63, 100, 127))
def test_each_material(scan):
    a, b, first = B.compare(lambda k: B.panel_knobs(SCAN=scan, SIZE=90, DENS=127), {1: 48.0}, 8)
    assert first is None, first


@pytest.mark.parametrize("kn", [dict(COHE=90), dict(RING=80), dict(BED=100), dict(BLUR=110), dict(DRV=90),
                                dict(EROD=100, DENS=127), dict(MRPH=60, FLOW=90), dict(WARP=10), dict(WARP=120, SEED=7),
                                dict(SETL=0, TURB=100), dict(SETL=127, TURB=60), dict(FORM=20), dict(FORM=110),
                                dict(SHFT=0, TUNE=100), dict(SHFT=127), dict(BRTH=60, SPRD=90), dict(DETH=0),
                                dict(DETH=127, MASS=127, VELS=127), dict(TUNE=127, SIZE=127, DENS=127, SCAN=127)])
def test_each_mechanism(kn):
    a, b, first = B.compare(lambda k: B.panel_knobs(**kn), {1: 55.0}, 10, vel=70)
    assert first is None, first


@pytest.mark.parametrize("seed", range(3))
def test_random_panels(seed):
    def kn(k):
        r = random.Random(seed * 1000 + k // 4)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(24)]
    a, b, first = B.compare(kn, {1: 40.0 + 9 * seed, 9: 72.0, 15: 60.5}, 18, vel=90)
    assert first is None, first


def test_every_knob_moving():
    base = B.panel_knobs()

    def kn(k):
        return [(base[j] + 7 * k * (j + 1)) % 128 for j in range(24)]
    a, b, first = B.compare(kn, {1: 60.0, 8: 62.0}, 14)
    assert first is None, first


def test_silent_before_a_note():
    a, b, first = B.compare(lambda k: B.panel_knobs(), {6: 60.0}, 10)
    assert first is None and not np.abs(a[:6 * 32]).any() and np.abs(a[6 * 32:]).max() > 0.001


def test_the_comparison_sees_a_wrong_program():
    """negative control: live with another knob than the frame's is caught"""
    kn = B.panel_knobs(SCAN=70)
    dsp = B.Dsp()
    v = L.Voice()
    seen = None
    for k in range(10):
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
    for kn in ({}, dict(COHE=127, RING=127, DENS=127, MASS=127), dict(BED=127, DRV=127, BLUR=127), dict(SCAN=127, DENS=127)):
        y = L.render(0.3, **kn)
        assert np.isfinite(y).all() and np.abs(y).max() < 0.95 and np.abs(y).max() > 0.01


def test_emits():
    from dnfw.fascia import program as FP_
    p = FP_.FProg("emit", prefix="stt")
    p.pool = {}
    p.spill = None
    L_ = P.Layout(FP_.layout(), B.TABLES)
    p.scr = (L_.scratch, L_.scratch_end, L_.base5)
    g = P.voice(p, L_)
    g.emit_rts()


def test_v041_a_decayed_voice_ends_and_stays_finite():
    """the release review's S-C1: DETH short with COHE on, long past its last sound: the voice ends by itself
    (its own end rule), bit for bit, and nothing is ever not finite"""
    kn = B.panel_knobs(DETH=0, COHE=64)
    a, b, first = B.compare(lambda k: kn, {1: 60.0}, 1700, stop_at_first=True)
    assert first is None, first
    assert np.isfinite(b).all() and not np.abs(a[-32 * 100:]).any()
    v = L.Voice()
    k_ = B.live_knobs(B.knobs_seen(B.knobs_words(kn)))
    for blk in range(1700):
        v.block(k_, 60.0, blk == 1)
    assert not v.on


def test_v041_late_partials_are_not_cut():
    """the second review's 2-S1: DETH 0 with SPRD 127 (the partials born over 3 s) and COHE on: the DSP equals the
    model on every block, the note still sounds after block 400 (before the mend it ended at block 309: the silence
    between two births read as the end), stays finite (no reciprocal of a denormal), and has ended by the last block.
    The control: the old rule (t > 0) ends the same note before block 400."""
    kn = B.panel_knobs(DETH=0, SPRD=127, COHE=64)
    a, b, first = B.compare(lambda k: kn, {1: 60.0}, 1700, stop_at_first=True)
    assert first is None, first
    assert np.isfinite(b).all()
    assert np.abs(a[32 * 400:32 * 1700]).any()                  # sound after block 400
    v = L.Voice()
    k_ = B.live_knobs(B.knobs_seen(B.knobs_words(kn)))
    for blk in range(4700):                                      # (the end waits for SPRD's spread and the attack:
        v.block(k_, 60.0, blk == 1)                              # about 3 s, 4,500 blocks, at SPRD 127)
    assert not v.on
    # the control: a copy of the model with the old rule (the end from the note's first block on, the coupling's
    # reciprocal of any amax over 0) ends the same note before block 400
    import inspect, textwrap, types
    meth = "_block" if hasattr(L.Voice, "_block") else "block"   # (2026-12-20, F96: block() is RETRIG_FADE's wrapper)
    src = textwrap.dedent(inspect.getsource(getattr(L.Voice, meth)))
    assert "self.t > F(sprd + atk)" in src and "amax >= END_LEVEL" in src
    old = src.replace("self.t > F(sprd + atk)", "self.t > F(0.0)").replace("amax >= END_LEVEL", "amax > F(0.0)")
    ns = dict(vars(L))
    exec(old, ns)
    OldVoice = type("OldVoice", (L.Voice,), {meth: ns[meth]})
    x = OldVoice()
    ended_at = None
    for blk in range(400):
        x.block(k_, 60.0, blk == 1)
        if blk > 1 and not x.on and ended_at is None:
            ended_at = blk
    assert ended_at is not None and ended_at < 400, ended_at
    y = L.Voice()
    for blk in range(400):
        y.block(k_, 60.0, blk == 1)
    assert y.on                                                  # the mended rule: still on at block 400


def test_v041_form_keeps_the_level():
    """the review's S-B1: FORM at its ends no longer takes the level away (at least 0.2 of it stays)"""
    base = np.abs(L.render(0.3, FORM=64)).max()
    for f in (0, 8, 127):
        assert np.abs(L.render(0.3, FORM=f)).max() > 0.2 * base


def test_v041_garbage_state_starts_clean():
    import random
    rng = random.Random(7)
    trash = {}
    d = B.Dsp()
    base_read = d._read

    lo, hi = d.L.state, d.L.state + P.STRIDE      # power-on garbage in the slot's voice state (slot 0)

    def read(a):
        if lo <= a < hi:
            return trash.setdefault(a, rng.getrandbits(32))
        return base_read(a)
    d.mem = B.Mem(read)
    a, b, first = B.compare(lambda k: B.panel_knobs(), {3: 64.0}, 12, dsp=d)
    assert first is None, first


def test_the_guards_floor_follows_the_coupling():
    """2026-12-22: a panel without COHE, RING and BED (partials one at a time) is asked the smaller floor; any of the three on, the full one"""
    from dnfw.fascia import bench as FB
    from dnfw.perc.dsl import Mem, Prog
    from dnfw.strata import machines as SM, program as P
    T_WORD, t = 0x5000, 5
    for on in ({}, {"COHE": 1}, {"RING": 1}, {"BED": 1}, {"COHE": 127, "RING": 127, "BED": 127}, {"DENS": 127, "DRV": 127}):
        f, mem = FB.Frame(), Mem(lambda a: 0)
        for c, v in on.items():
            f.half(168 + 2 * SM.SLOTS[c][1] + 146 * t, v << 8)
        for a, x in f.w.items():
            mem.put(a, x)
        mem.put(T_WORD, t)
        p = Prog("run", mem=mem)
        P.guard_floor(p, T_WORD, P.FLOOR_COUPLED)
        assert p.r[13] == (P.FLOOR_COUPLED if {"COHE", "RING", "BED"} & set(on) else P.FLOOR_FREE), on


@pytest.mark.parametrize("brth", (30, 64))
def test_erosion_in_a_slow_attack(brth):
    """2026-12-28 (live.ERO_HOLD, REVIEW-v0.62-t18 D1): the switches of EROD in a swell, their slew and its end, bit for bit"""
    a, b, first = B.compare(lambda k: B.panel_knobs(EROD=110, BRTH=brth, DENS=127, SPRD=20), {1: 60.0, 70: 48.0}, 110, vel=110)
    assert first is None, first


def test_an_attack_nothing_switches_in_is_not_softened(monkeypatch):
    """B5 of the same review: EROD 1 with BRTH 0 leaves the onset as it was without any slew"""
    kn = dict(EROD=1, BRTH=0)
    got = L.render(0.02, 60.0, 110, **kn)
    monkeypatch.setattr(L, "ERO_SLEW", False)
    was = L.render(0.02, 60.0, 110, **kn)
    assert np.array_equal(got[:96], was[:96]) and np.abs(got[:96]).max() > 0.001


def _lfo(k):
    w = np.sin(2 * np.pi * min(k, 12) / 45)
    return B.panel_knobs(SCAN=60 + 50 * w, SIZE=64 + 20 * w, SHFT=64 + 9 * w, WARP=64 + 30 * w, MRPH=30 + 20 * w, FORM=64 - 30 * w, DENS=90 + 30 * w,
                         COHE=20 + 20 * w, TURB=30 + 20 * w, EROD=max(0.0, 30 * w), FLOW=20 + 9 * w, LEV=100 - 20 * w, BED=20 + 9 * w, RING=20 + 9 * w)


def test_fine_the_dsp_is_the_model_under_an_lfo():
    """0.62-t23 (live.FINE): knobs with fractions, SCAN's on its 0..120 record"""
    seen = [B.knobs_seen(B.knobs_words(_lfo(k)))[B.DM.CONTROLS.index("SCAN")] for k in range(12)]
    assert sum(s != int(s) for s in seen) >= 9
    a, b, first = B.compare(_lfo, {1: 48.0, 9: 55.0}, 16)
    assert first is None, first


@pytest.mark.parametrize("seed", range(4))
def test_every_fine_read_knob_moves_on_the_dsp_as_in_the_model(seed):
    """0.62-t23 (its review's C1): every knob moving, all but TUNE, SEED and SPRD (whole on the DSP) with fractions"""
    import random
    r = random.Random(seed)
    cs = B.DM.CONTROLS
    ph = [(r.uniform(20, 100), r.uniform(4, 30), r.uniform(0, 6.28), r.uniform(9, 50)) for _ in cs]

    def knobs(k):
        kn = [min(max(m + d * np.sin(f + 2 * np.pi * min(k, 12) / n), 0.0), 119.0) for m, d, f, n in ph]
        kn[cs.index("TUNE")], kn[cs.index("SEED")] = 64, 5
        return kn
    _a, _b, first = B.compare(knobs, {1: 48.0, 9: 55.0}, 16)
    assert first is None, first


def _lev_lfo(extra):
    def knobs(k):
        return B.panel_knobs(LEV=64 + 38 * np.sin(2 * np.pi * k / 225), **extra)      # 6.7 Hz
    return knobs


@pytest.mark.parametrize("extra", ({}, dict(DRV=60), dict(BLUR=70, RING=40), dict(COHE=80, BED=50)))
def test_a_moving_lev_runs_in_a_line_over_the_block(extra):
    """0.62-t24 (live.LEV_LINE; the review of 0.62-t23, B2): bit for bit the model, a retrigger among the blocks"""
    _a, b, first = B.compare(_lev_lfo(extra), {1: 48.0, 20: 55.0}, 30)
    assert first is None and np.abs(b).max() > 0, first


def test_a_moving_lev_takes_the_step_out_and_a_standing_one_changes_nothing(monkeypatch):
    def play(knobs):
        v, out = L.Voice(), []
        for k in range(240):
            kn = knobs(k)
            out.append(v.block(dict(zip(B.DM.CONTROLS, B.knobs_seen(B.knobs_words(kn)))), 48.0, trig=k == 0, vel=110))
        return np.concatenate(out)

    def edge(y):
        d = np.abs(np.diff(y.astype(float)[32 * 40:], 3))
        at = np.arange(len(d)) % 32
        return d[at >= 29].max() / d[at < 29].max()
    still = lambda k: B.panel_knobs(LEV=90)          # noqa: E731
    on, on_still = play(_lev_lfo({})), play(still)
    monkeypatch.setattr(L, "LEV_LINE", False)
    off, off_still = play(_lev_lfo({})), play(still)
    assert np.array_equal(on_still.view(np.uint32), off_still.view(np.uint32))
    print("edge", edge(off), edge(on))
    assert edge(off) > 4 and edge(on) < 1.3


def test_fine_scan_runs_through_its_whole_knobs(monkeypatch):
    """SCAN's words in order never step back, and a whole word gives the knob it always gave"""
    i = B.DM.CONTROLS.index("SCAN")
    ws = [0] * len(B.DM.CONTROLS)

    def seen(w):
        ws[i] = w
        return B.knobs_seen(ws)[i]
    v = [seen(w) for w in range(0, 0x7800, 16)]
    assert all(0 <= y - x < 0.2 for x, y in zip(v, v[1:]))
    whole = [seen(w << 8) for w in range(121)]
    monkeypatch.setattr(L, "FINE", False)
    assert whole == [seen(w << 8) for w in range(121)]
