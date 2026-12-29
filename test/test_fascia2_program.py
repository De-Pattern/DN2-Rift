"""FASCIA 2's DSP program (run mode) is live.Voice bit for bit: every body and exciter."""
import random

import numpy as np
import pytest

from dnfw.fascia2 import bench as B
from dnfw.fascia2 import live as L

E, Y = L.EXCITERS.index, L.BODIES.index
BODIES = L.BODIES
COLOUR = dict(BUZZ=60, CLIK=70, TREM=50, FOLD=40, LPG=60, CHAR=50, ATK=20, VARY=60, BEND=50, WATR=70)


def same(params, note, blocks, least=1e-3, **kw):
    a, b, first, d = B.compare(params, note, blocks, **kw)
    assert np.isfinite(b).all() and np.abs(b).max() > least
    assert first is None, (first, a[first - 1:first + 3], b[first - 1:first + 3])
    return d


@pytest.mark.parametrize("body", BODIES)
@pytest.mark.parametrize("exct", ["MALLET", "HAMMER", "PLUCK"])
def test_each_body_and_exciter(body, exct):
    d = same(dict(EXCT=E(exct), BODY=Y(body)), 57.0, 24)
    print(f"{body} {exct}: strike set-up {d.strike_cost}, first block {d.costs[0]}, ringing {d.costs[-1]} instructions")


@pytest.mark.parametrize("body", BODIES)
def test_every_colour_and_a_release(body):
    d = same(dict(EXCT=E("MALLET"), BODY=Y(body), REL=20, **COLOUR), 64.0, 24, off=12)
    print(f"{body} every colour on: strike set-up {d.strike_cost}, worst block {max(d.costs)} instructions")


@pytest.mark.parametrize("name", list(COLOUR) + ["DUST"])
def test_each_control_alone(name):
    same(dict(EXCT=E("MALLET"), BODY=Y("BAR"), **{name: 90}), 60.0, 8)


@pytest.mark.parametrize("seed", range(6))
def test_random_panels(seed):
    r = random.Random(seed)
    q = {c: r.choice([0, 127, r.randrange(128)]) for c in L.CONTROLS if c not in L.CHOICES}
    q.update(FDBK=0, LEV=100, TUNE=64, EXCT=r.randrange(3), BODY=r.randrange(5), MATL=r.randrange(len(L.MATERIALS)))
    same(q, r.uniform(30, 90), 12, seed=seed + 1, off=8)


@pytest.mark.parametrize("body", BODIES)
@pytest.mark.parametrize("exct", ["BOW", "BLOW"])
def test_driven(body, exct):
    d = same(dict(EXCT=E(exct), BODY=Y(body), AIR=50, COUP=50, DUST=30, REL=30), 50.0, 30, off=24)
    print(f"{body} {exct}: strike set-up {d.strike_cost}, worst block {max(d.costs)} instructions")


@pytest.mark.parametrize("body", BODIES)
def test_feedback(body):
    d = same(dict(EXCT=E("PLUCK"), BODY=Y(body), FDBK=100, COUP=60, WATR=40), 48.0, 24)
    print(f"{body} FDBK: worst block {max(d.costs)} instructions")


@pytest.mark.parametrize("seed", range(20, 32))
def test_random_fed_panels(seed):
    r = random.Random(seed)
    q = {c: r.choice([0, 127, r.randrange(128)]) for c in L.CONTROLS if c not in L.CHOICES}
    q.update(LEV=100, TUNE=64, EXCT=r.randrange(6), BODY=seed % 6, MATL=r.randrange(len(L.MATERIALS)))
    same(q, r.uniform(26, 96), 14, least=-1.0, seed=seed + 1, off=11)


def test_dust_alone():
    same(dict(EXCT=E("DUST"), BODY=Y("MODAL"), DUST=127), 60.0, 40)


@pytest.mark.parametrize("sprd", [0, 60, 127])
def test_a_sympathetic_string(sprd):
    d = same(dict(EXCT=E("PLUCK"), BODY=Y("STRING"), COUP=90, SPRD=sprd, GEOM=40), 45.0, 40)
    print(f"two strings: ringing {d.costs[-1]} instructions")


def test_a_string_past_its_lowest_note():
    same(dict(EXCT=E("PLUCK"), BODY=Y("STRING")), 14.0, 80)


def test_a_bad_mode_count_cannot_lock_the_dsp():
    d = B.Dsp(dict(EXCT=E("MALLET"), BODY=Y("BAR"), BEND=60), 60.0)
    for bad in (0x7FC00000, 0xFFFFFFFF):
        d.mem.put(d.L.C["nm"], bad)
        d.block()
        assert d.costs[-1] < 30_000


@pytest.mark.parametrize("exct", ["PLUCK", "BOW"])
def test_a_bad_line_word_cannot_lock_the_dsp_or_write_outside_the_line(exct):
    from dnfw.fascia2 import live as LV
    assert {"gi", "gn", "hi", "hn"} <= set(__import__("dnfw.fascia2.program", fromlist=["x"]).STATE)
    for word in ("gn", "gi", "hn", "hi"):
        for bad in (0x7FC00000, 0xFFFFFFFF, 0, 0x80000000, 5000):
            d = B.Dsp(dict(EXCT=E(exct), BODY=Y("STRING"), COUP=90), 50.0)
            wrote, put = [], d.mem.put
            d.block()
            d.mem.put(d.L.C[word], bad)
            d.mem.put = lambda a, v: (wrote.append(a), put(a, v))[1]
            d.block()
            assert d.costs[-1] < 30_000, (word, hex(bad))
            out = [hex(a) for a in wrote if a >= 0x82000000 and not B.LINES <= a < B.LINES + 8 * LV.GUIDE_MAX + 4 * LV.PICK_MAX]
            assert not out, (word, hex(bad), out[:4])
            assert any(a >= B.LINES for a in wrote)


def test_the_comparison_sees_a_wrong_program(monkeypatch):
    monkeypatch.setattr(B.P, "FLOOR", np.float32(1e-3))
    assert B.compare(dict(EXCT=E("MALLET"), BODY=Y("BAR"), DEC=10), 60.0, 30)[2] is not None


def test_emits():
    from dnfw.fascia import program as FP_
    from dnfw.fascia2 import program as P
    p = FP_.FProg("emit", prefix="f2t")
    p.pool, p.spill = {}, None
    g = P.V2(p, P.Layout(B.AT, B.TABLES, B.SIN))
    g.strike()
    g.block()
    g.emit_rts()
    p.emit_subs()
    n = sum(1 for x in p.text().splitlines() if x.strip().endswith(";") or ";" in x.split("//")[0])
    print(f"{n} instructions of code, {len(g.rt_ret)} routines, {(g.L.end - g.L.base)} bytes of words")
    assert 0 < n < 5150                        # (2026-12-28: 5,132 with TREM_LINE and GRAINS, 5,043 before. MORPH live: 5,043 and under; 2026-12-25: the late feedback, 4,916; a struck note no longer has the sample-by-sample loop. 4,700 until then)


@pytest.mark.parametrize("body", BODIES)
@pytest.mark.parametrize("exct", ["HAMMER", "PLUCK", "BOW", "BLOW"])
def test_light(body, exct):
    """LIGHT (latched at the strike): bit for bit with every colour on, not the full voice, and its held block cheaper"""
    q = dict(EXCT=E(exct), BODY=Y(body), GEOM=70, COUP=70, SPRD=80, **COLOUR)
    d = same(q, 57.0, 16, light=True, off=12)
    f, _, _, full = B.compare(q, 57.0, 16, off=12)
    a, _, _, _ = B.compare(q, 57.0, 16, light=True, off=12)
    if body in ("TINE", "TUBE"):                 # (nothing worth dropping: a changed sound must buy something)
        assert np.array_equal(a, f) and d.costs == full.costs
    else:
        assert not np.array_equal(a, f) and d.cycles[8] < 0.93 * full.cycles[8]
    print(f"{body} {exct}: LIGHT {d.costs[0]}/{d.costs[8]}, full {full.costs[0]}/{full.costs[8]} instructions, cycles held {d.cycles[8]}/{full.cycles[8]}")


@pytest.mark.parametrize("body", BODIES)
@pytest.mark.parametrize("exct", ["HAMMER", "PLUCK", "DUST"])
def test_grains_after_the_strike(body, exct):
    """DUST once the strike and its comb are over (program.GRAINS), and a release: grains were heard there, and the ringing block is cheaper than the exciter's"""
    q = dict(EXCT=E(exct), BODY=Y(body), DUST=127, REL=60)
    v = L.Voice(q, 57.0)
    out = v.render(80 * 32 / 48000)
    dry = L.Voice(dict(q, DUST=0), 57.0).render(80 * 32 / 48000)
    assert np.abs(out[64 * 32:] - dry[64 * 32:]).max() > 1e-4
    same(q, 57.0, 80, off=70)


@pytest.mark.parametrize("body", BODIES)
@pytest.mark.parametrize("exct", ["MALLET", "BOW", "BLOW"])
def test_fdbk_moved_inside_a_note(body, exct):
    """REVIEW-v0.62-t19 C7: FDBK up from 0 inside a held note, down to 0 and up again (a lock, an LFO): bit for bit, finite, under the note's ceiling, and heard"""
    q = dict(EXCT=E(exct), BODY=Y(body), FDBK=0)
    at = {10: 90, 24: 0, 34: 127, 44: 20}
    d, v, still = B.Dsp(q, 48.0), L.Voice(q, 48.0, 0.8, seed=1), L.Voice(q, 48.0, 0.8, seed=1)
    differs = peak = 0.0
    for j in range(56):
        if j in at:
            d.mem.put(d.L.C["q_FDBK"], B.bits(float(L.knob(at[j]))))
            v.k["FDBK"] = L.knob(at[j])
        a, b, c = d.block(), v.block(), still.block()
        assert np.array_equal(a.view(np.uint32), b.view(np.uint32)), (j, a[:4], b[:4])
        assert np.isfinite(b).all() and np.abs(b).max() < 6.5, (j, float(np.abs(b).max()))
        if j < 10:
            assert np.array_equal(b, c)
        differs, peak = max(differs, float(np.abs(b - c).max())), max(peak, float(np.abs(c).max()))
    assert differs > 0.003 * peak > 0, (differs, peak)      # (-50 dB of the note: a bow has only begun)
