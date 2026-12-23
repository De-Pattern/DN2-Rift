"""JUNCTION CYMBAL 2 (junction.cym2_program) beside its reference (cym2_live): bit for bit, in the voice as the walk runs it."""
import numpy as np
import pytest

from dnfw.junction import bench as B
from dnfw.junction import live as LV

PANELS = [dict(), dict(RING=120), dict(CHAOS=127, WARP=127, SHIM=127, SPAN=127), dict(PROBE=127, DIOD=127, COUP=0), dict(PROBE=0, LEAK=0, TIN=127),
          dict(DEC=0, PNCH=127, IND=0, CAP=0), dict(DEC=127, TUNE=124, SPAN=127, CHAOS=127, SHIM=127, IND=0, CAP=0, TIN=127, COUP=127, WARP=127, MORPH=0)]


@pytest.mark.parametrize("kw", PANELS)
def test_program_is_live(kw):
    kn = B.panel_knobs("CYMBAL", **kw)
    _a, b, first = B.compare(lambda k: kn, {1: 60.0, 40: 48.0, 43: 72.0}, 60)
    assert first is None, first
    assert 0.2 < np.abs(b).max() <= 0.62


def test_random_panels_are_live():
    rnd = np.random.default_rng(5)
    for _ in range(12):
        kn = [int(x) for x in rnd.integers(0, 128, 32)]
        kn[0] = B.panel_knobs("CYMBAL")[0]
        _a, b, first = B.compare(lambda k: kn, {1: float(rnd.integers(24, 100)), 15: 72.0}, 24, vel=int(rnd.integers(1, 128)))
        assert first is None, (kn, first)
        assert np.all(np.isfinite(b)) and np.abs(b).max() < 0.7


@pytest.mark.parametrize("other", ["KICK", "HAT", "SNARE"])
def test_a_cymbal_and_the_network_take_turns(other):
    """one slot, the type changed between hits (a lock on TYPE): neither engine reads the other's words"""
    cy, ot = B.panel_knobs("CYMBAL", MORPH=0), B.panel_knobs(other, MEM=127)
    seq = {1: ot, 12: cy, 24: ot, 30: ot, 36: cy, 40: cy, 48: ot}

    def at(b):
        return seq[max(j for j in seq if j <= max(b, 1))]
    _a, _b, first = B.compare(at, {j: 60.0 for j in seq}, 60)
    assert first is None, first


def test_the_comparison_sees_a_wrong_program():
    dsp, v = B.Dsp(), LV.Voice(0)
    kn = B.panel_knobs("CYMBAL")
    f = B.Frame()
    words = B.knobs_words(kn)
    f.dd(0, words, 60.0, True, 127)
    assert not np.array_equal(dsp.block(f, [0])[0], v.block(B.knobs_seen(words), True, 63.0, np.float32(1.0)))


def test_decay_follows_dec_and_a_quiet_voice_rests():
    def secs(dec):
        v, kn = LV.Voice(0), B.panel_knobs("CYMBAL", DEC=dec)
        for b in range(4000):
            v.block(kn, b == 0, 60.0, 1.0)
            if not v.on:
                return b * 32 / 48000
        return 9.0
    a, b = secs(0), secs(64)
    assert 0.01 < a < 0.15 < b < 1.0, (a, b)


@pytest.mark.parametrize("slot", (0, 7, 15))
def test_the_guards_floor_is_the_cymbals_own(slot):
    from dnfw.junction import program as P
    from dnfw.perc.dsl import Mem, Prog
    for ty in LV.TYPES:
        f = B.Frame()
        f.dd(slot, B.knobs_words(B.panel_knobs(ty)), 60.0, True)
        mem = Mem(lambda a: f.w.get(a, 0))
        mem.put(0x2F0000, slot)
        p = Prog("run", mem=mem)
        P.guard_floor(p, 0x2F0000, 53_000)
        assert p.r[13] == (P.EXPECT["CYMBAL"] if ty == "CYMBAL" or P.OWN_FLOOR else 53_000), ty   # (2026-12-22: OWN_FLOOR)
