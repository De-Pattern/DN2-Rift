"""FASCIA 2's bow, reed and feedback (2026-12-21): each speaks at the played note on every body, without the rumble,
the whistle or the steady level the first design had, and the float32 model plays what the design model plays."""

import numpy as np
import pytest

from dnfw.fascia2 import live as L
from dnfw.fascia2 import model as M


def measure(y, note):
    y = np.asarray(y, float)[9600:]
    f0, n = M.note_hz(note), len(y)
    s = np.abs(np.fft.rfft(y * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / M.RATE)
    p = M.RATE / f0
    r = np.fft.irfft(np.abs(np.fft.rfft(y, 2 * n)) ** 2)[:n]
    lag = np.arange(int(p * 0.97), int(p * 1.03) + 2)
    return dict(peak=abs(y).max(), low=s[f < 0.6 * f0].sum() / s.sum(), steady=s[f < 20].sum() / s.sum(), centroid=(s * f).sum() / s.sum(),
                periodic=r[lag].max() / r[0] * n / (n - p))


@pytest.mark.parametrize("exct", ["BOW", "BLOW"])
@pytest.mark.parametrize("body", M.BODIES)
def test_a_driven_body_speaks_at_its_note(exct, body):
    q = dict(EXCT=M.EXCITERS.index(exct), BODY=M.BODIES.index(body), PRES=70, SPED=70, AIR=0, CHAR=0)
    a = measure(M.Voice(q, 57, 0.8).render(0.45, gate=0.45), 57)
    b = measure(L.Voice(q, 57, 0.8).render(0.45, gate=0.45), 57)
    for m in (a, b):
        assert 0.15 < m["peak"] < 0.75, m
        assert m["low"] < 0.03 and m["periodic"] > 0.9 and m["centroid"] < 6000, m
    assert abs(a["peak"] - b["peak"]) < 0.03


def test_the_feedback_does_not_latch():
    q = dict(EXCT=0, BODY=M.BODIES.index("COUPLED"), FDBK=110, COUP=90, DEC=110)
    for v in (M.Voice, L.Voice):          # (under 20 Hz: at 50-100 Hz are the modes' difference tones, the scream's own)
        assert measure(v(q, 52, 1.0).render(0.45), 52)["steady"] < 0.02


def test_that_check_sees_a_latch(monkeypatch):
    monkeypatch.setattr(M, "FB_R", 1.0)   # the feedback with its DC, as the first design
    q = dict(EXCT=0, BODY=M.BODIES.index("COUPLED"), FDBK=110, COUP=90, DEC=110)
    assert measure(M.Voice(q, 52, 1.0).render(0.45), 52)["steady"] > 0.5
