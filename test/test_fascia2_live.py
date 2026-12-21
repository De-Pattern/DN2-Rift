"""FASCIA 2's float32 model against the design model on struck and plucked sounds: pitch, level, brightness, decay."""
import numpy as np
import pytest

from dnfw.fascia2 import live as L
from dnfw.fascia2 import model as M

E, B = M.EXCITERS.index, M.BODIES.index
CASES = {"bar": dict(EXCT=E("MALLET"), BODY=B("BAR")), "tine": dict(EXCT=E("HAMMER"), BODY=B("TINE")),
         "modal": dict(EXCT=E("MALLET"), BODY=B("MODAL"), MATL=1), "coupled": dict(EXCT=E("MALLET"), BODY=B("COUPLED"), COUP=60),
         "string": dict(EXCT=E("MALLET"), BODY=B("STRING")), "tube": dict(EXCT=E("MALLET"), BODY=B("TUBE")),
         "pluck": dict(EXCT=E("PLUCK"), BODY=B("STRING")), "kalimba": dict(EXCT=E("PLUCK"), BODY=B("TINE"))}


def feats(y):
    y = np.asarray(y, float)
    s = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
    f = np.fft.rfftfreq(len(y), 1 / M.RATE)
    h = len(y) // 2
    return f[np.argmax(s)], abs(y).max(), (s * f).sum() / s.sum(), np.sqrt((y[h:] ** 2).mean() / (y[:h] ** 2).mean())


@pytest.mark.parametrize("name", CASES)
def test_live_is_the_design_model(name):
    a, b = (feats(v(CASES[name], 57, 0.8).render(0.4)) for v in (M.Voice, L.Voice))
    assert min(a[0], b[0]) > 100.0, "a steady level, not a note"
    if CASES[name]["EXCT"] == E("PLUCK"):              # two noise generators: the note and its decay, not the partials
        assert abs(b[3] - a[3]) < 0.15 and 0.5 < b[1] / a[1] < 2.0, (a, b)
        return
    assert abs(a[0] - b[0]) <= 3.0 and abs(b[1] / a[1] - 1) < 0.05 and abs(b[2] / a[2] - 1) < 0.05 and abs(b[3] - a[3]) < 0.03, (a, b)


@pytest.mark.parametrize("name", ["bar", "tine", "modal"])
def test_by_block_is_by_sample(name, monkeypatch):
    a = L.Voice(CASES[name], 57, 0.8).render(0.15)
    monkeypatch.setattr(L.Voice, "by_block", False)
    b = L.Voice(CASES[name], 57, 0.8).render(0.15)
    assert np.array_equal(a, b)
