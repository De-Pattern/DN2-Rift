"""SILT's DSP program (run mode) is live.SlotVoice bit for bit: every material, gesture family and
ensemble mode, notes, velocities, note-offs, moving knobs, a material change (its fade and the
lines' clear), a release to rest and a note after it. The SHARC runner's `silt` part holds the
assembled code to this run mode."""
import numpy as np
import pytest

from dnfw.silt import bench as B
from dnfw.silt import live as L
from dnfw.silt import machines as M
from dnfw.silt import program as P

CASES = {
    "fiber": dict(MAT="FIBER", VOICES=0),
    "fiber_strands": dict(MAT="FIBER", VOICES=90, SPREAD=40),
    "fiber_mass_deep": dict(MAT="FIBER", MODE="MASS", QUAL="DEEP", SPREAD=70, VOICES=127),
    "fiber_mass8_cloud": dict(MAT="FIBER", MODE="MASS-8", QUAL="NORMAL", SPREAD=70, VOICES=127, DENS=70),
    "fiber_scrape_stress": dict(MAT="FIBER", GEST="SCRAPE", PRESS=110, SCRAP=80, INST=90, GRAIN=100, DENS=60, PART=90),
    "fiber_spicc_soft": dict(MAT="FIBER", GEST="SPICC", MODE="MASS", SHAPE="SOFT"),
    "fiber_legno_free": dict(MAT="FIBER", GEST="LEGNO", MODE="MASS", LOOP="FREE", ROUGH=70),
    "fiber_gliss_wide_exp": dict(MAT="FIBER", GEST="GLISS", MODE="MASS", DIST="WIDE", GLISS=0, SHAPE="EXP"),
    "fiber_gliss_asym": dict(MAT="FIBER", GEST="GLISS", MODE="MASS", DIST="ASYM", GLISS=127),
    "fiber_swell_scale": dict(MAT="FIBER", GEST="SWELL", MODE="MASS", TUNE="SCALE", SPREAD=100),
    "fiber_quake_chaotic": dict(MAT="FIBER", GEST="QUAKE", SHAPE="CHAOTIC", TUNE="MICRO", MORPH=60),
    "fiber_fract_morph": dict(MAT="FIBER", GEST="FRACT", MODE="MASS", MORPH=50),
    "fiber_stacc_loop": dict(MAT="FIBER", GEST="STACC", LOOP="1/16"),
    "skin_stacc": dict(MAT="SKIN", GEST="STACC", SNAP=104, VISC=28, PRESS=70, TENS=40, VOICES=0, DENS=60),
    "skin_bow": dict(MAT="SKIN", GEST="BOW", VOICES=60, PART=90),
    "silt_swarm_fract": dict(MAT="SILT", MODE="SWARM", GEST="FRACT", DENS=64, COHE=100),
    "fluid_bow": dict(MAT="FLUID", GEST="BOW", DENS=56, VISC=26),
    "fluid_stacc_mass": dict(MAT="FLUID", GEST="STACC", DENS=100, MODE="MASS"),
}


@pytest.mark.parametrize("name", list(CASES))
def test_program_is_live(name):
    kn = B.panel_knobs(**CASES[name])
    a, b, first = B.compare(lambda k: kn, {26: 48.0, 66: 55.0}, 110, offs=(46, 100), vels={26: 100, 66: 60})
    assert first is None, first
    assert np.abs(b).max() > 0.001


@pytest.mark.skipif(not P.LIGHT, reason="LIGHT is off")
@pytest.mark.parametrize("name,changes", [("fiber_strands", True), ("fiber", False), ("fiber_mass_deep", True), ("skin_bow", True), ("fluid_stacc_mass", True)])
def test_a_note_struck_in_a_crowded_frame_is_light_for_its_length(name, changes):
    """2026-12-24: LIGHT is decided at the strike (block 26) and kept while the frame has room again; the note after it (block 66), struck with room,
    is what it is without LIGHT's test. And LIGHT leaves out what it should: the light note is not the full one where there is a second string"""
    kn = B.panel_knobs(**CASES[name])
    ev = {26: 48.0, 66: 55.0}
    a, b, first = B.compare(lambda k: kn, ev, 90, light=(26,))
    assert first is None, first
    full, _b, first = B.compare(lambda k: kn, ev, 90)
    assert first is None, first
    assert np.array_equal(a[:26 * 32], full[:26 * 32])
    assert np.array_equal(a[26 * 32:66 * 32], full[26 * 32:66 * 32]) != changes


def test_moving_knobs_then_another_material():
    A = B.panel_knobs(MAT="FIBER", MODE="MASS")
    S = B.panel_knobs(MAT="SKIN", GEST="STACC")

    def kn(k):
        if k < 70:
            x = list(A)
            x[8], x[21], x[23] = (k * 3) % 128, (k * 5) % 128, (k * 7) % 128
            return x
        return S
    a, b, first = B.compare(kn, {26: 48.0, 70: 60.0, 110: 50.0}, 140, offs=(60, 100))
    assert first is None, first
    n = -(-L.LINE_WORDS // L.CLEAR_WAIT)
    assert n == 20                                   # 24 until 2026-12-27 (F147, F152), 16 until 0.62-t25 (F177): a waiting note clears 640 words a block
    assert (b[71 * 32:(71 + n) * 32] == 0).all() and b[(71 + n) * 32:(72 + n) * 32].any()   # the clear after the faded block, then the note


def test_a_released_voice_rests_and_wakes():
    kn = B.panel_knobs(MAT="FIBER")
    dsp, v, d, l_ = B.Dsp(), L.SlotVoice(0), [], []
    assert _run(dsp, v, kn, {26: 48.0}, 0, 40, d, l_) is None
    d, l_ = [], []
    assert _run(dsp, v, kn, {}, 40, 400, d, l_, offs=(40,)) is None
    y = np.concatenate(l_)
    assert 0.2 < np.abs(y[300 * 32:]).max() / np.abs(y[:100 * 32]).max() < 0.9   # 2026-12-19: a long natural release (1.5 s)
    # its last seconds, by hand: the level and the follower as they are 13 s on; it rests, silent, and a note wakes it
    for name, x in (("amp", 1e-5), ("lvl", 2e-8)):
        dsp.mem.put(dsp.L.state + 4 * P.VOICE[name], int(np.float32(x).view(np.uint32)))
        setattr(v, name, np.float32(x))
    d, l_ = [], []
    assert _run(dsp, v, kn, {}, 440, 200, d, l_) is None
    assert v.rest and not np.concatenate(l_)[150 * 32:].any()
    d, l_ = [], []
    assert _run(dsp, v, kn, {640: 52.0}, 640, 30, d, l_) is None
    assert np.abs(np.concatenate(l_)).max() > 0.005


def test_the_comparison_sees_a_wrong_program():
    """negative control: live with another knob than the frame's is caught"""
    kn = B.panel_knobs(MAT="FIBER")
    dsp = B.Dsp()
    v = L.SlotVoice(0)
    seen = None
    for k in range(40):
        f = B.Frame()
        words = B.knobs_words(kn)
        f.silt(0, words, 48.0, k == 26, 127, False)
        got = dsp.block(f, [0])[0]
        other = list(B.knobs_seen(words))
        other[8] += 1
        want = v.dsp_block(other, k == 26, 48.0, 127, False)
        if not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
            seen = k
            break
    assert seen is not None


def test_the_words_fit():
    L_ = P.layout()
    assert L_.words_end <= L_.fl.scratch_end
    assert 4 * P.VOICE_WORDS <= P.STRIDE


def test_the_committed_tables_are_the_programs():
    from dnfw.silt import ddr
    assert ddr.tables_bytes() == P.tables_bytes()


def _first(outs):
    return next(i for i, x in enumerate(outs) if x.any())


def _run(dsp, v, kn, notes, k0, n, out_d, out_l, offs=()):
    first = None
    for k in range(k0, k0 + n):
        words = B.knobs_words(kn)
        f = B.Frame()
        f.silt(0, words, notes.get(k, 60.0), k in notes, 127, k in offs)
        got = dsp.block(f, [0])[0]
        want = v.dsp_block(B.knobs_seen(words), k in notes, B.FB.note_seen(notes.get(k, 60.0)), 127, k in offs)
        out_d.append(got)
        out_l.append(want)
        if first is None and not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
            first = k
    return first


def test_a_cleared_slot_keeps_its_lines_through_another_machine():
    """RIFT v0.43 (v0.42's review, S-B1): the walk's type change (the slot played another machine: SILT's magic
    gone) no longer clears a slot's lines once they were cleared since power-on: the note sounds in its own
    block, not 24 blocks (16 ms) late; the DSP equals live.SlotVoice(clean, prev) bit for bit. The control: a
    slot never SILT since power-on still clears first."""
    from dnfw.perc import guard as GD
    kn = B.panel_knobs(MAT="FLUID", GEST="BOW", DENS=56, VISC=26)
    dsp, clean = B.Dsp(), [0] * 16
    v = L.SlotVoice(0, clean=clean)
    d, l_ = [], []
    assert _run(dsp, v, kn, {2: 50.0}, 0, 60, d, l_) is None
    assert clean[0] == 1 and dsp.mem.get(GD.SILT_CLEAN) & 1
    assert _first(d) == 20                                                       # its first note: the clear (1,028 words before it, the rest at 642 a block: F177; 17 at 770, 24 before F147)
    # another machine on slot 0: its state written over (the magic with it); its lines untouched
    for w in range(0, 64, 4):
        dsp.mem.put(dsp.L.state + w, 0x3F123456)
    v2 = L.SlotVoice(0, clean=clean, prev=v)
    d2, l2 = [], []
    assert _run(dsp, v2, kn, {60: 50.0}, 60, 12, d2, l2) is None
    assert _first(d2) == 0                                                       # at once
    # the control: a slot never cleared (power-on) still clears, the note 20 blocks late (16 before F177, 24 before F147)
    dsp, clean = B.Dsp(), [0] * 16
    v = L.SlotVoice(0, clean=clean)
    d, l_ = [], []
    assert _run(dsp, v, kn, {0: 50.0}, 0, 30, d, l_) is None
    assert _first(d) == 20


def _fiber_solo(seed):
    """a random FIBER in SOLO: every knob, any gesture, a high, a low and a middle note (the players' lines wrap at other places)"""
    rng = np.random.default_rng(seed)
    kn = B.panel_knobs(MAT="FIBER", MODE="SOLO")
    for i, c in enumerate(M.CONTROLS):
        if c in M.CHOICES:
            if c not in ("MAT", "MODE"):
                kn[i] = int(rng.integers(len(M.CHOICES[c])))
        else:
            kn[i] = int(rng.integers(128))
    kn[M.CONTROLS.index("VOICES")] = int(rng.choice([0, 30, 64, 100, 127]))
    return kn, {26: float(rng.integers(24, 50)), 50: float(rng.integers(50, 72)), 74: float(rng.integers(72, 108))}


@pytest.mark.parametrize("seed", range(8))
def test_fiber_solo_in_passes_is_live(seed):
    """2026-12-28 (program.SPLIT): the string's loop, then the high-passes, air, follower and players as passes over the block"""
    assert P.SPLIT
    kn, ev = _fiber_solo(seed)
    a, b, first = B.compare(lambda k: kn, ev, 100, offs=(90,))
    assert first is None, (seed, first)


def test_a_pass_that_reads_the_wrong_row_is_heard(monkeypatch):
    """the control: the players hearing y a sample late are not live's"""
    cls = next(c for c in vars(P).values() if isinstance(c, type) and "split_players" in vars(c))
    was = cls.split_players

    def off_by_a_row(self, Y, PN, SUM, at):
        was(self, Y + 4, PN, SUM, at)
    monkeypatch.setattr(cls, "split_players", off_by_a_row)
    kn = B.panel_knobs(MAT="FIBER", VOICES=90, SPREAD=40)
    _a, _b, first = B.compare(lambda k: kn, {26: 48.0}, 40)
    assert first is not None


def _cls(name):
    return next(c for c in vars(P).values() if isinstance(c, type) and name in vars(c))


def test_the_lean_string_is_taken_and_is_live_after_another_material(monkeypatch):
    """2026-12-28 (program.LEAN_STRING): SKIN moves one line's index alone; the lines' clear puts both back, so FIBER after it takes the lean loop, bit for bit"""
    cls, n = _cls("string_lean"), [0, 0]
    lean, either = cls.string_lean, cls.lean_or_not
    monkeypatch.setattr(cls, "string_lean", lambda self, pulse: (n.__setitem__(0, n[0] + 1), lean(self, pulse)))
    monkeypatch.setattr(cls, "lean_or_not", lambda self: (n.__setitem__(1, n[1] + 1), either(self)))
    kn, _ev = _fiber_solo(1)
    skin = list(kn)
    skin[M.CONTROLS.index("MAT")] = M.CHOICES["MAT"].index("SKIN")
    _a, _b, first = B.compare(lambda k: skin if k < 45 else kn, {26: 50.0, 90: 47.0, 120: 80.0}, 150, offs=(140,))
    assert first is None, first
    assert n[1] > 80 and n[0] > 0.9 * n[1], n


def test_a_lean_string_with_a_wrong_state_is_heard(monkeypatch):
    """the control: one of the string's states a ten-thousandth off after the block"""
    monkeypatch.setattr(P, "LEAN_STRING", True)
    cls = _cls("string_lean")
    was = cls.string_lean

    def wrong(self, pulse):
        was(self, pulse)
        self.set(self.V("lp"), self.V("lp") * P.k(1.0001))
    monkeypatch.setattr(cls, "string_lean", wrong)
    kn = B.panel_knobs(MAT="FIBER", VOICES=0)
    _a, _b, first = B.compare(lambda k: kn, {26: 48.0}, 40)
    assert first is not None


FAULTS = {  # 2027-01-01 (the owner: "fix those old silt elements"): panel, its switch in silt.live, the sharpest corner allowed (the second difference over its 99.9th percentile)
    "drips_overlap": (dict(MAT="FLUID", DENS=127, COHE=127, VISC=0, GRAIN=127, PRESS=127), "DRIP_FREE", 1.7),      # 1.34 with it, 2.09 without
    "drips_soft": (dict(MAT="FLUID", DENS=127, GEST="TREMO"), "DRIP_SOFT", 15.0),
    "morph": (dict(MAT="FIBER", MORPH=80), "MORPH_GLIDE", 5.0),
    "tremo": (dict(MAT="FIBER", GEST="TREMO"), "TREMO_BITE", None),
}


@pytest.mark.parametrize("name", list(FAULTS))
def test_silts_faults_are_fixed_in_the_program_too(name, monkeypatch):
    """the DSP program is the model where each fix acts, and each one acts here: without it the model plays something else"""
    panel, switch, corner = FAULTS[name]
    kn = B.panel_knobs(**panel)
    a, b, first = B.compare(lambda k: kn, {4: 48.0, 300: 55.0}, 560, offs=(280, 500), vels={4: 127, 300: 90})
    assert first is None, first
    if corner:
        d = np.abs(np.diff(np.asarray(b, dtype=np.float64), 2))
        assert d.max() < corner * np.percentile(d, 99.9)

    def model():
        v, out = B.LV.SlotVoice(0), []
        for k in range(560):
            out.append(np.array(v.dsp_block(kn, k in (4, 300), 48.0 if k < 300 else 55.0, 127 if k < 300 else 90, k in (280, 500))).reshape(-1))
        return np.concatenate(out)
    new = model()
    monkeypatch.setattr(B.LV, switch, 0)
    old = model()
    assert not np.array_equal(new, old)
    if name == "tremo":
        assert np.sqrt((new ** 2).mean()) > 8 * np.sqrt((old ** 2).mean())
