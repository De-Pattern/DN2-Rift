"""MORPH during a note (live.MORPH_LIVE; the owner, 2026-12-25: a fix): the modes go to the next material and back with the control, the DSP
bit for bit with the model; a MORPH that stands still changes nothing."""
import numpy as np
import pytest
from dnfw.fascia2 import bench as B
from dnfw.fascia2 import live as LV
from dnfw.fascia2.live import F
from dnfw.perc.dsl import bits


def play(params, path, blocks, light=False, dsp=True):
    p = {**params, "MORPH": path(0)}
    d = B.Dsp(p, 57, .8, 1, light=light) if dsp else None
    v = LV.Voice(p, 57, .8, seed=1, light=light)
    a, b = [], []
    for j in range(blocks):
        m = LV.knob(path(j))
        v.k["MORPH"] = F(m)
        b.append(v.block())
        if d:
            d.mem.put(d.L.C["q_MORPH"], bits(float(m)))
            d.mem.put(d.L.C["matl"], 99)       # (a work word: another voice's by now)
            a.append(d.block())
    return (np.concatenate(a) if d else None), np.concatenate(b), v, d


def panel(ex, body, matl=1, **kw):
    return {"EXCT": LV.EXCITERS.index(ex), "BODY": LV.BODIES.index(body), "MATL": matl, **kw}


@pytest.mark.parametrize("body", ("MODAL", "COUPLED"))
@pytest.mark.parametrize("ex,kw", (("MALLET", {}), ("PLUCK", {"FDBK": 60}), ("BOW", {}), ("MALLET", {"BEND": 50, "WATR": 40, "VARY": 60})))
def test_bit_for_bit(ex, kw, body):
    for light, matl in ((False, 1), (True, len(LV.MATERIALS) - 1)):
        a, b, _, _ = play(panel(ex, body, matl, **kw), lambda j: min(127, 5 * j), 34, light)
        assert np.array_equal(a.view(np.uint32), b.view(np.uint32)), (ex, body, light)


def test_goes_where_a_strike_would_and_back():
    _, _, v, _ = play(panel("MALLET", "COUPLED"), lambda j: min(127, 2 * j), 80, dsp=False)
    fresh = LV.Voice({**panel("MALLET", "COUPLED"), "MORPH": 127}, 57, .8, seed=1)
    for got, want in ((v.modes, fresh.modes), (v.modes2, fresh.modes2)):
        assert np.allclose(got.f, want.f, rtol=2e-5)
    _, _, v, _ = play(panel("MALLET", "MODAL"), lambda j: int(64 + 63 * np.sin(j / 3)) if j < 3000 else 64, 3010, dsp=False)
    fresh = LV.Voice({**panel("MALLET", "MODAL"), "MORPH": 64}, 57, .8, seed=1)
    assert np.allclose(v.modes.f, fresh.modes.f, rtol=2e-4)          # (a third of a cent after 3,000 moves)


def test_still_is_as_before(monkeypatch):
    for body in ("MODAL", "BAR", "TINE"):
        _, on, _, _ = play(panel("MALLET", body), lambda j: 40, 40, dsp=False)
        monkeypatch.setattr(LV, "MORPH_LIVE", False)
        _, off, _, _ = play(panel("MALLET", body), lambda j: 40, 40, dsp=False)
        monkeypatch.setattr(LV, "MORPH_LIVE", True)
        assert np.array_equal(on, off)


def test_a_jump_does_not_click():
    """from 0 to 127 in one block: no sample steps further than the same note's largest without the move, by half again"""
    for body in ("MODAL", "COUPLED"):
        _, move, _, _ = play(panel("MALLET", body), lambda j: 127 if j >= 60 else 0, 100, dsp=False)
        _, end, _, _ = play(panel("MALLET", body), lambda j: 127, 100, dsp=False)
        _, start, _, _ = play(panel("MALLET", body), lambda j: 0, 100, dsp=False)
        at = slice(59 * 32, 64 * 32)
        step = lambda x: np.abs(np.diff(x[at])).max()          # noqa: E731
        print(body, step(move), step(start), step(end))
        assert step(move) <= 1.5 * max(step(start), step(end))
