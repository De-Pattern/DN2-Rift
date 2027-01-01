"""CONTOUR's DSP program (run mode) is live.Voice bit for bit: every surface, MORPH on, every knob moving,
random panels, retrigs, and a negative control."""
import random

import numpy as np
import pytest

from dnfw.contour import bench as B
from dnfw.contour import ddr
from dnfw.contour import live as L
from dnfw.contour import program as P


def test_the_committed_tables_are_the_programs():
    assert ddr.tables_bytes() == P.tables_bytes()


@pytest.mark.parametrize("s", range(8))
def test_each_surface(s):
    a, b, first = B.compare(lambda k: B.panel_knobs(SURF=16 * s + 3), {1: 48.0}, 30)
    assert first is None, first
    assert np.abs(b).max() > 0.02


@pytest.mark.parametrize("s", range(8))
def test_each_surface_morphed_folded(s):
    a, b, first = B.compare(lambda k: B.panel_knobs(SURF=16 * s + 3, MORPH=70, FOLD=40, GRIT=20, FM=50, FDBK=40,
                                                    WARP=60, DRFT=90, ROT=33),
                            {1: 52.0, 15: 40.0}, 26)
    assert first is None, first


@pytest.mark.parametrize("seed", range(4))
def test_random_panels(seed):
    def kn(k):
        r = random.Random(seed * 1000 + k // 5)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(16)]
    a, b, first = B.compare(kn, {1: 40.0 + 9 * seed, 14: 72.0, 22: 60.5}, 30)
    assert first is None, first


def test_every_knob_moving():
    base = B.panel_knobs()

    def kn(k):
        return [(base[j] + 7 * k * (j + 1)) % 128 for j in range(16)]
    a, b, first = B.compare(kn, {1: 60.0, 10: 62.0, 20: 50.0}, 30)
    assert first is None, first


def test_silent_before_a_note():
    a, b, first = B.compare(lambda k: B.panel_knobs(), {12: 60.0}, 16)
    assert first is None and not np.abs(a[:12 * 32]).any() and np.abs(a[12 * 32:]).max() > 0.01


def test_the_comparison_sees_a_wrong_program():
    """negative control: live with another knob than the frame's is caught"""
    kn = B.panel_knobs()
    dsp = B.Dsp()
    v = L.Voice()
    seen = None
    for k in range(20):
        f = B.Frame()
        words = B.knobs_words(kn)
        f.dd(0, words, 60.0, k == 1)
        got = dsp.block(f, [0])[0]
        lk = B.live_knobs(B.knobs_seen(words))
        lk["SIZX"] += 1
        want = v.block(lk, B.FB.note_seen(60.0), k == 1)
        if not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
            seen = k
            break
    assert seen is not None


def test_emits():
    from dnfw.fascia import program as FP_
    p = FP_.FProg("emit", prefix="ctt")
    p.pool = {}
    p.spill = None
    L_ = P.Layout(FP_.layout(), B.TABLES)
    p.scr = (L_.scratch, L_.scratch_end, L_.base5)
    g = P.voice(p, L_)
    g.emit_rts()


def _held(knobs, note, blocks, dsp=None):
    """a held note: the frame carries NOTE every block (B.compare's other blocks read 60)"""
    dsp = dsp or B.Dsp()
    v = L.Voice()
    a, b = [], []
    words = B.knobs_words(knobs)
    for k in range(blocks):
        f = B.Frame()
        f.dd(0, words, note, k == 1)
        a.append(dsp.block(f, [0])[0])
        b.append(v.block(B.live_knobs(B.knobs_seen(words)), B.FB.note_seen(note), k == 1))
    return np.concatenate(a), np.concatenate(b)


@pytest.mark.parametrize("note", [59.0, 60.0, 66.0, 71.5, 76.0, 90.0])
def test_v020_high_notes_with_feedback(note):
    """v0.20 (owner: FDBK and FM out of key from about C4): above B3 a voice with feedback keytracks it (v0.33:
    one step a sample, the feedback centred; L.CENTRED False: 2 or 4 steps); the DSP program is live's bit for bit"""
    kn = B.panel_knobs(SURF=88, FDBK=40, FM=89, SIZX=53, SIZY=47, ROT=126, DRFT=18, MORPH=78, WARP=119,
                       FOLD=58, RATIO=95, LEV=90)
    a, b = _held(kn, note, 24)
    assert np.array_equal(a.view(np.uint32), b.view(np.uint32))
    assert np.abs(b).max() > 0.01


def test_v020_nothing_changes_at_or_below_b3_or_without_feedback(monkeypatch):
    """the owner: keep FDBK's effect exactly: at or below B3 (or FDBK 0 anywhere) every sample is v0.19's
    (the high-note path off: IXREF out of reach)"""
    cases = [(B.panel_knobs(SURF=88, FDBK=40, FM=89, RATIO=95), n) for n in (36.0, 48.0, 55.0, 59.0)]
    cases += [(B.panel_knobs(SURF=40, FM=60), n) for n in (72.0, 96.0)]
    for kn, note in cases:
        words = B.knobs_words(kn)
        lk = B.live_knobs(B.knobs_seen(words))
        v1 = L.Voice()
        new = np.concatenate([v1.block(lk, note, k == 0) for k in range(20)])
        monkeypatch.setattr(L, "IXREF", L.F(1e9))
        v2 = L.Voice()
        old = np.concatenate([v2.block(lk, note, k == 0) for k in range(20)])
        monkeypatch.undo()
        assert np.array_equal(new.view(np.uint32), old.view(np.uint32)), note



@pytest.mark.parametrize("surf", range(8))
def test_v033_centred_feedback_never_stalls_above_b3(surf):
    """RIFT v0.33 (the owner's pick D, 2026-11-29; the re-cut's review R-C3): above B3 the feedback is centred and no
    surface, note or FDBK goes silent late in the note (v0.20..v0.32: EDGE silent from FDBK 4 above B3). Negative
    control: the kept model (CENTRED False) is silent in at least one of the same cases. Live only (the DSP equals it
    bit for bit, the tests above)"""
    assert L.CENTRED

    def tail_rms(note, fd):
        k = dict(L.DEFAULTS)
        k.update(SURF=surf * 16, FDBK=fd)
        v = L.Voice()
        out = [v.block(k, note, trig=(b == 0)) for b in range(300)]
        tail = np.concatenate(out[200:])
        return float(np.sqrt(np.mean(tail * tail)))
    for note in (60.0, 84.0):
        for fd in (4, 127):
            assert tail_rms(note, fd) > 1e-3, (surf, note, fd)
    if surf == 5:                                  # EDGE: the control
        try:
            L.CENTRED = False
            assert tail_rms(72.0, 4) < 1e-3
        finally:
            L.CENTRED = True


REF = dict(SURF=80, FDBK=4, RATIO=95, FM=89, SIZX=53, SIZY=47, CNTX=64, CNTY=64, ROT=126, DRFT=18, MORPH=78,
           WARP=119, FOLD=58, GRIT=0)


@pytest.mark.parametrize("note", (36.0, 48.0, 59.0))
def test_v033_the_owners_patch_untouched_at_or_below_b3(note):
    """RIFT v0.33 (pick D): the owner's reference patch (EDGE, FDBK 4, RATIO 95, FM 89 ...), played C2 to B3, is
    v0.30's sample for sample, whatever CENTRED says"""
    def render(centred):
        L.CENTRED = centred
        try:
            k = dict(L.DEFAULTS)
            k.update(REF)
            v = L.Voice()
            return np.concatenate([v.block(k, note, trig=(b == 0)) for b in range(120)])
        finally:
            L.CENTRED = True
    assert np.array_equal(render(True).view(np.uint32), render(False).view(np.uint32))


def test_v034_fdbk_knob_exact_to_6_then_a_line_to_64():
    """RIFT v0.34 (owner, 2026-11-29: keep FDBK 1 to 5 as they are; curve the rest, gently): knob 0..6 give exactly
    v0.33's value (the same float32), 7..127 a straight line to v0.33's 64, rising"""
    for kn in range(7):
        assert L.fdbk_value(kn) == L.F(kn)
    vals = [float(L.fdbk_value(kn)) for kn in range(128)]
    assert all(b > a for a, b in zip(vals, vals[1:]))
    assert abs(vals[127] - 64.0) < 1e-4 and abs(vals[7] - 7.0) < 1e-6


@pytest.mark.parametrize("fd", range(7))
def test_v034_low_fdbk_sample_exact(fd):
    """knob 0..6 on the owner's reference patch at C3: v0.33's feedback, sample for sample (its q x 0.25)"""
    k = dict(L.DEFAULTS)
    k.update(REF, FDBK=fd)
    v = L.Voice()
    got = np.concatenate([v.block(k, 48.0, trig=(b == 0)) for b in range(60)])
    saved = L.fdbk_value
    try:
        L.fdbk_value = lambda kn: L.F(kn)       # v0.33's knob
        v2 = L.Voice()
        want = np.concatenate([v2.block(k, 48.0, trig=(b == 0)) for b in range(60)])
    finally:
        L.fdbk_value = saved
    assert np.array_equal(got.view(np.uint32), want.view(np.uint32))


def _tail(knobs, note, blocks=200):
    k = dict(L.DEFAULTS)
    k.update(knobs)
    v = L.Voice()
    y = np.concatenate([v.block(k, note, trig=(b == 0)) for b in range(blocks)])[-1600:]
    return float(np.sqrt(np.mean(y * y))), v


@pytest.mark.parametrize("surf,note,fd", ((0, 48.0, 4), (5, 48.0, 4), (2, 59.0, 6), (6, 36.0, 3)))
def test_v035_a_stalled_voice_at_or_below_b3_is_rescued(surf, note, fd):
    """RIFT v0.35 (the v0.34 STEADY review's S-B1): at a surface's defaults v0.30's model stands still at or below B3
    with FDBK up (silent); a voice whose z has stood still RESCUE_N samples takes the centred feedback and sounds.
    Negative control: RESCUE off, the same voice is silent"""
    assert L.RESCUE
    rms, v = _tail(dict(SURF=surf * 16, FDBK=fd), note)
    assert v.rs and rms > 1e-3, (rms, v.rs)
    try:
        L.RESCUE = False
        rms0, v0 = _tail(dict(SURF=surf * 16, FDBK=fd), note)
    finally:
        L.RESCUE = True
    assert not v0.rs and rms0 < 1e-3, rms0


@pytest.mark.parametrize("note", (36.0, 48.0, 59.0))
def test_v035_the_owners_patch_never_rescued(note):
    """the owner's reference patch never stands still: RESCUE on or off, it is the same, sample for sample"""
    def render(on):
        L.RESCUE = on
        try:
            k = dict(L.DEFAULTS)
            k.update(REF)
            v = L.Voice()
            return np.concatenate([v.block(k, note, trig=(b == 0)) for b in range(200)]), v
        finally:
            L.RESCUE = True
    (a, va), (b, _) = render(True), render(False)
    assert not va.rs and np.array_equal(a.view(np.uint32), b.view(np.uint32))


def test_v035_the_dsp_equals_the_model_across_a_rescue():
    """the DSP program (run mode) and live.Voice bit for bit through the stall, the rescue and after"""
    a, b = _held(B.panel_knobs(SURF=0, FDBK=4), 48, 80)
    assert np.array_equal(a.view(np.uint32), b.view(np.uint32))
    assert np.sqrt(np.mean(b[-1600:] ** 2)) > 1e-3        # (rescued inside these 80 blocks: it sounds again)


def test_v035_a_note_bent_across_b3_dsp_equals_model():
    """the v0.34 STEADY review's S-C3: a held note bent across IXREF and back (B3 / C4, a step a block), FDBK up:
    the DSP program equals live.Voice bit for bit across both flips, and no step between two samples is larger at
    the crossings than elsewhere in the render"""
    dsp = B.Dsp()
    v = L.Voice()
    words = B.knobs_words(B.panel_knobs(SURF=80, FDBK=4, RATIO=95, FM=89, SIZX=53, SIZY=47, ROT=126, DRFT=18,
                                        MORPH=78, WARP=119, FOLD=58))
    notes = [57, 58, 59, 60, 61, 62, 61, 60, 59, 58, 57] * 6
    a, b = [], []
    for k, note in enumerate(notes):
        f = B.Frame()
        f.dd(0, words, note, k == 1)
        a.append(dsp.block(f, [0])[0])
        b.append(v.block(B.live_knobs(B.knobs_seen(words)), B.FB.note_seen(note), k == 1))
    a, b = np.concatenate(a), np.concatenate(b)
    assert np.array_equal(a.view(np.uint32), b.view(np.uint32))
    d = np.abs(np.diff(b[L.BLOCK * 4:]))
    assert np.abs(b).max() > 0.01 and d.max() < 1.6


def _lfo(k):
    w = np.sin(2 * np.pi * min(k, 24) / 60)
    return B.panel_knobs(SIZX=70 + 30 * w, CNTX=64 + 40 * w, ROT=40 + 9 * w, WARP=30 + 20 * w, FM=30 + 20 * w, LEV=90 + 20 * w,
                         DRFT=max(0.0, 40 * w), MORPH=30 * w, FOLD=20 + 10 * w)


def test_glide_the_dsp_is_the_model_under_an_lfo():
    """0.62-t23 (live.GLIDE): knobs with fractions, a retrigger among them, and the blocks after they stand still again"""
    a, b, first = B.compare(_lfo, {1: 48.0, 14: 55.0}, 32)
    assert first is None, first


@pytest.mark.parametrize("seed", range(3))
def test_every_fine_read_knob_moves_on_the_dsp_as_in_the_model(seed):
    """0.62-t23 (its review's C1): all but TUNE with fractions, RATIO, SURF, GRIT and FDBK among them (a float becomes a table's index there)"""
    r = random.Random(seed)
    ph = [(r.uniform(20, 107), r.uniform(4, 40), r.uniform(0, 6.28), r.uniform(9, 50)) for _ in L.CONTROLS]

    def knobs(k):
        kn = [min(max(m + d * np.sin(f + 2 * np.pi * min(k, 24) / n), 0.0), 127.0) for m, d, f, n in ph]
        kn[L.CONTROLS.index("TUNE")] = 64
        return kn
    _a, _b, first = B.compare(knobs, {1: 48.0, 14: 55.0}, 32)
    assert first is None, first


@pytest.mark.parametrize("seed", range(3))
def test_glide_changes_nothing_while_no_knob_moves(seed, monkeypatch):
    r = random.Random(seed)
    kn = [r.randrange(128) for _ in range(16)]
    live = lambda: B.compare(lambda k: kn, {1: 45.0, 12: 60.0}, 20)[1]      # noqa: E731
    on = live()
    monkeypatch.setattr(L, "GLIDE", False)
    off = live()
    assert np.array_equal(on.view(np.uint32), off.view(np.uint32)) and np.abs(on).max() > 0


def test_glide_takes_the_steps_out(monkeypatch):
    """CNTX under a slow LFO: the third difference across a block's edge is no larger than twice that inside; as before it was hundreds of times"""
    def worst():
        v, out = L.Voice(), []
        for k in range(400):
            x = B.panel_knobs(CNTX=64 + 40 * np.sin(2 * np.pi * k / 375))
            out.append(v.block(B.live_knobs(B.knobs_seen(B.knobs_words(x))), 48.0, k == 0))
        d = np.abs(np.diff(np.concatenate(out).astype(np.float64), 3))[64:]
        edge = (np.arange(64, 64 + len(d)) + 3) % 32 < 3
        return d[edge].max() / d[~edge].max()
    assert worst() < 2
    monkeypatch.setattr(L, "GLIDE", False)
    assert worst() > 50
