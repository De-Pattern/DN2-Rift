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
    return dict(peak=abs(y).max(), rms=np.sqrt(np.mean(y ** 2)), low=s[f < 0.6 * f0].sum() / s.sum(), steady=s[f < 20].sum() / s.sum(), centroid=(s * f).sum() / s.sum(),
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
    assert abs(np.log(b["rms"] / a["rms"])) < 0.18, (a, b)     # 1.6 dB: the DSP's tanh (live.soft) bows a STRING up to 12 % louder


@pytest.mark.parametrize("pres,sped", [(40, 70), (70, 70), (70, 100)])
@pytest.mark.parametrize("body", ["BAR", "STRING", "TUBE"])
def test_the_bow_is_the_models_but_for_the_dsps_two_short_cuts(body, pres, sped, monkeypatch):
    """live's bow with the true tanh and the bowed line's first lap kept is the model's (2026-12-22)"""
    q = dict(EXCT=M.EXCITERS.index("BOW"), BODY=M.BODIES.index(body), PRES=pres, SPED=sped, AIR=0, CHAR=0)
    tick = L.Guide.tick_bow

    def whole(self, x, d):
        if not self.lap:
            self.buf, self.lap = [L.F(0.0)] * self.n, True
        return tick(self, x, d)
    monkeypatch.setattr(L, "soft", lambda x: L.F(np.tanh(float(x))))
    monkeypatch.setattr(L.Guide, "tick_bow", whole)
    a, b = (measure(v(q, 57, 0.8).render(0.45, gate=0.45), 57) for v in (M.Voice, L.Voice))
    assert abs(np.log(b["rms"] / a["rms"])) < 0.03 and abs(b["peak"] - a["peak"]) < 0.03, (a, b)


@pytest.mark.parametrize("body", M.BODIES)
@pytest.mark.parametrize("pres,sped", [(1, 95), (127, 40), (127, 95), (1, 40)])
def test_a_bow_speaks_at_any_pressure_and_speed(body, pres, sped):
    """an old bowed track loads at PRES 1, and a slow heavy bow stuck: both were silent (2026-12-22)"""
    q = dict(EXCT=M.EXCITERS.index("BOW"), BODY=M.BODIES.index(body), PRES=pres, SPED=sped, AIR=0, CHAR=0)
    for note in (45, 69):
        assert measure(L.Voice(q, note, 0.9).render(0.6, gate=0.6), note)["rms"] > 0.02, note


def test_the_feedback_does_not_latch():
    q = dict(EXCT=0, BODY=M.BODIES.index("COUPLED"), FDBK=110, COUP=90, DEC=110)
    for v in (M.Voice, L.Voice):          # (under 20 Hz: at 50-100 Hz are the modes' difference tones, the scream's own)
        assert measure(v(q, 52, 1.0).render(0.45), 52)["steady"] < 0.02


def test_that_check_sees_a_latch(monkeypatch):
    monkeypatch.setattr(M, "FB_R", 1.0)   # the feedback with its DC and its steady push of 0.08, as the first design
    monkeypatch.setattr(M, "FB_MODES", 0.08 * M.IN_GAIN["COUPLED"][0])
    monkeypatch.setattr(M, "FB_TOP", 1e9)
    q = dict(EXCT=0, BODY=M.BODIES.index("COUPLED"), FDBK=110, COUP=90, DEC=110)
    assert measure(M.Voice(q, 52, 1.0).render(0.45), 52)["steady"] > 0.5


class Upright(L.Voice):
    """the tube's feedback as it was, its sign not turned"""

    def _excite(self):
        now, self.fbh = self.fbh, -self.fbh
        x = super()._excite()
        self.fbh = now
        return x


def fed_back_tube(cls, fdbk):
    """(how well it repeats at the note's period, the fundamental beside the strongest partial)"""
    y = np.asarray(cls(dict(EXCT=0, BODY=M.BODIES.index("TUBE"), FDBK=fdbk, DEC=70, HARD=90), 60.0, 0.8).render(1.0), float)
    m = measure(y, 60.0)
    s = np.abs(np.fft.rfft(y[-24000:] * np.hanning(24000)))
    f0 = int(round(M.note_hz(60.0) / 2.0))
    return m["periodic"], s[f0 - 5:f0 + 6].max() / s.max()


@pytest.mark.parametrize("cls", [M.Voice, L.Voice])
@pytest.mark.parametrize("fdbk", [30, 110])
def test_a_tube_feeds_back_at_its_note(cls, fdbk):
    """upright, it whistled at 23.7 kHz (note 60) or sat an octave up: a tube's line turns the sign. (The third harmonic
    may lead for a while: the note is the period, with a real fundamental)"""
    periodic, fundamental = fed_back_tube(cls, fdbk)
    assert periodic > 0.95 and fundamental > 0.3, (periodic, fundamental)


@pytest.mark.parametrize("fdbk", [30, 110])
def test_that_check_sees_the_upright_feedback(fdbk, monkeypatch):
    monkeypatch.setattr(L, "LATE", False)             # (the loop it was a fault of)
    periodic, fundamental = fed_back_tube(Upright, fdbk)
    assert periodic < 0.95 or fundamental < 0.1, (periodic, fundamental)


@pytest.mark.parametrize("body", M.BODIES)
def test_a_hard_bow_stays_near_full_scale(body):
    """2026-12-22: the bow at full speed, CHAR 0, every material: under 1.25 of full scale (6 before model.CEIL), and still loud"""
    for matl in (0, 32, 64, 127):
        for note in (45, 60, 72):
            y = np.asarray(M.Voice(dict(EXCT=3, BODY=M.BODIES.index(body), CHAR=0, PRES=127, SPED=127, MATL=matl), note, 0.8).render(0.6, gate=1.0), float)
            assert 0.2 < abs(y[14400:]).max() < 1.25, (matl, note)


def test_no_panel_reaches_the_sanitizer():
    """the auditor's F113 (report 59): a struck high STRING with COUP and DUST went to 91, past the walk's 64, where the voice is wiped"""
    p = dict(HARD=87, VEL=15, PRES=12, SPED=107, AIR=92, DUST=60, CLIK=127, TUNE=125, GEOM=76, MORPH=24, POS=114, DAMP=106, DEC=112, COUP=116, FDBK=51, BUZZ=50,
             BEND=46, TREM=32, WATR=6, SPRD=95, VARY=57, FOLD=0, LPG=0, CHAR=0, ATK=60, REL=22, LEV=100, EXCT=1, BODY=2, MATL=0, TUNE_W=31744)
    v = L.Voice(p, 60, 0.8, seed=7)
    assert max(float(np.abs(v.block()).max()) for _ in range(900)) < 4.0


def test_the_ceiling_leaves_no_click():
    """the auditor's F116: on held low notes past the ceiling, no step at a block's first sample over the largest inside blocks x 2"""
    import numpy as np
    from dnfw.fascia2 import live as L, model as M
    for exct, body, fdbk in (("HAMMER", "COUPLED", 64), ("MALLET", "COUPLED", 127), ("HAMMER", "MODAL", 64), ("BOW", "COUPLED", 0)):
        v = L.Voice({"EXCT": M.EXCITERS.index(exct), "BODY": M.BODIES.index(body), "FDBK": fdbk, "CHAR": 0}, 36, 0.8, seed=7)
        y = np.concatenate([np.asarray(v.block(), np.float64) for _ in range(300)])
        d = np.abs(np.diff(y))
        edge = d[L.BLOCK - 1::L.BLOCK]
        inside = np.delete(d, np.s_[L.BLOCK - 1::L.BLOCK])
        assert edge.max() <= 2.0 * inside.max(), (exct, body, edge.max(), inside.max())
        assert np.abs(y).max() < 1.0
