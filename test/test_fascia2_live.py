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


@pytest.mark.parametrize("sprd", (0, 64, 75, 127))
@pytest.mark.parametrize("coup", (15, 127))
def test_a_struck_coupled_note_dies_away(coup, sprd):
    """2026-12-21: the exchange drove itself (from COUP 15 a struck note held at -5 dB until its note-off): the DSP equalled the
    model and no test asked. It must fall as the bodies alone do: 25 dB in half a second at DEC 27"""
    v = L.Voice(dict(EXCT=M.EXCITERS.index("HAMMER"), BODY=M.BODIES.index("COUPLED"), COUP=coup, SPRD=sprd, DEC=27, BEND=0), 57, 0.9)
    y = np.concatenate([v.block() for _ in range(900)]).astype(float)
    level = lambda a: 20 * np.log10(np.sqrt(np.mean(y[a:a + 2400] ** 2)) + 1e-9)
    assert level(2400) > -45 and level(26400) < level(2400) - 25, (level(2400), level(26400))


def test_body_two_is_heard():
    q = dict(EXCT=M.EXCITERS.index("HAMMER"), BODY=M.BODIES.index("COUPLED"), SPRD=90)
    a, b = (np.concatenate([v.block() for _ in range(100)]).astype(float) for v in (L.Voice(dict(q, COUP=c), 57, 0.9) for c in (0, 90)))
    assert np.sqrt(np.mean((b - a) ** 2)) > 0.25 * np.sqrt(np.mean(a ** 2))


@pytest.mark.parametrize("exct,fdbk", (("BOW", 0), ("BLOW", 0), ("BOW", 90), ("HAMMER", 110)))
@pytest.mark.parametrize("coup,sprd,matl", ((127, 70, 1), (80, 70, 1), (127, 0, 4)))
def test_a_driven_coupled_holds_its_level(exct, fdbk, coup, sprd, matl):
    """2026-12-21: a bow's push into body 2 itself, which the bow does not hear, ran it to 140 times full scale. CHAR at 0: its
    soft limit (20 by default) hid it"""
    q = dict(EXCT=M.EXCITERS.index(exct), BODY=M.BODIES.index("COUPLED"), COUP=coup, SPRD=sprd, MATL=matl, FDBK=fdbk, DEC=110, CHAR=0)
    v = L.Voice(q, 45, 0.9)
    top = max(float(np.abs(v.block()).max()) for _ in range(700))
    assert 0.05 < top < 2.0, top


@pytest.mark.parametrize("dec", (40, 120))
@pytest.mark.parametrize("exct", ("HAMMER", "PLUCK", "BOW", "BLOW"))
@pytest.mark.parametrize("body", M.BODIES)
def test_feedback_squeals_at_a_level(body, exct, dec):
    """FDBK at full, CHAR at 0: heard to go on, and never far over full scale (it was 4 to 114 times it: 2026-12-21)"""
    q = dict(EXCT=M.EXCITERS.index(exct), BODY=M.BODIES.index(body), FDBK=127, MATL=1, COUP=60, DEC=dec, CHAR=0)
    v = L.Voice(q, 45, 0.9)
    lv = [float(np.abs(v.block()).max()) for _ in range(800)]
    assert max(lv) < 2.5 and max(lv[-60:]) > 0.1, (max(lv), max(lv[-60:]))


@pytest.mark.parametrize("exct,hard,dust", (("MALLET", 127, 0), ("HAMMER", 127, 0), ("PLUCK", 127, 0), ("DUST", 70, 127), ("MALLET", 100, 80), ("BOW", 70, 127)))
@pytest.mark.parametrize("body", M.BODIES)
def test_a_strike_and_dust_stay_near_full_scale(body, exct, hard, dust):
    """CHAR at 0: a hard strike was 1.9 on a string, DUST 9 to 13 (2026-12-21)"""
    for note in (40, 80):
        q = dict(EXCT=M.EXCITERS.index(exct), BODY=M.BODIES.index(body), HARD=hard, DUST=dust, CHAR=0, DEC=60)
        for cls in (L.Voice, M.Voice):
            v = cls(q, note, 0.9)
            y = np.concatenate([v.block() for _ in range(400)]) if cls is L.Voice else np.asarray(v.render(0.25))
            assert 0.03 < np.abs(y).max() < 2.2, (cls, note, float(np.abs(y).max()))

