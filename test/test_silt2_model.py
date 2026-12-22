"""SILT 2's model and its DSP-exact voice (docs/silt2/DESIGN.md, Held to)"""
import numpy as np
import pytest

from dnfw.silt2 import live as L, model as M


def level(x, a=2400):
    x = np.asarray(x, float)[a:]
    return 20 * np.log10(np.sqrt(np.mean((x - x.mean()) ** 2)) + 1e-9)


@pytest.mark.parametrize("gest", M.GESTS)
@pytest.mark.parametrize("mat", M.MATS)
def test_every_gesture_sounds_on_every_material(mat, gest):
    for mode in M.MODES:
        y = L.render(M.panel(MAT=mat, GEST=gest, MODE=mode), [(0, 52, 0.9, 0.3)], 0.4)
        assert y.dtype == np.float32 and np.isfinite(y).all() and abs(y).max() <= 1.0, mode
        assert level(y) > -50 and abs(y[2400:].mean()) < 0.02, (mode, level(y), y[2400:].mean())


@pytest.mark.parametrize("mat", M.MATS)
def test_a_held_bow_speaks_at_every_pressure_and_speed(mat):
    for press in (0, 64, 127):
        for speed in (0, 64, 127):
            x = M.render(M.panel(MAT=mat, PRESS=press, SPEED=speed), [(0, 57, 0.9, 1.0)], 1.0)
            assert level(x, 24000) > -45, (press, speed, level(x, 24000))


@pytest.mark.parametrize("mat", M.MATS)
@pytest.mark.parametrize("gest", ["BOW", "FRACT"])
def test_the_dsps_voice_is_the_models(mat, gest):
    """over five notes: FRACT's strikes meet a loop's ring in phase or out of it, and the DSP's cheap tanh moves that (3.6 dB on one note)"""
    p, d = M.panel(MAT=mat, GEST=gest), []
    for note in (40, 50, 57, 64, 72):
        n = [(0, note, 0.9, 0.4)]
        d.append(level(L.render(p, n, 0.5)) - level(M.render(p, n, 0.5)))
    assert abs(np.mean(d)) < 1.2 and max(map(abs, d)) < 4.0, d


@pytest.mark.parametrize("mat", ["FIBER", "SKIN"])
def test_morph_does_not_click(mat):
    """its fragments' pitch glides: a step in a loop's length was a corner four times as sharp"""
    for morph, top in ((20, 0.4), (50, 1.2)):
        x = np.asarray(M.render(M.panel(MAT=mat, MORPH=morph), [(0, 50, 0.9, 1.4)], 1.4))[9600:]
        assert abs(np.diff(x, 2)).max() / np.sqrt(np.mean(x ** 2)) < top, morph


@pytest.mark.parametrize("mat", M.MATS)
def test_a_released_note_ends_by_itself_without_a_step(mat):
    v = M.Voice(M.panel(MAT=mat), 57, 0.9)
    for _ in range(300):
        v.block()
    v.gate, n = False, 0
    while not v.rest and n < 1500 * 8:
        last, n = v.block(), n + 1
    assert v.rest and max(map(abs, last)) < 2e-4 and n * M.SUB / M.FS > 0.3


def test_every_player_keeps_its_vibrato():
    """its phase stays inside the sine table's turn (2026-12-22: it ran past, and the DSP's players stopped after a third of a second)"""
    v = L.Voice(M.panel(MAT="FIBER", MODE="MASS", VOICES=127, VIBR=127, DRIFT=0, COHE=40, INST=0, QUAL="DEEP"), 57, 1.0)
    assert v.np == M.PLAYERS
    d = []
    for _ in range(3000):
        v.block()
        assert all(0.0 <= x <= 1.0 for x in (q.vph for q in v.pl))
        d.append([float(q.d) for q in v.pl])
    d = np.array(d)
    assert (np.ptp(d[2400:], axis=0) > 0.5 * np.ptp(d[900:1500], axis=0)).all()


@pytest.mark.parametrize("mat", M.MATS)
@pytest.mark.parametrize("note", (36, 60))
def test_a_strike_is_heard_at_once(mat, note):
    """(SKIN and FLUID were silent for the line's first period, 14 ms at note 36, until 2026-12-22)"""
    x = M.render(M.panel(MAT=mat, GEST="LEGNO"), [(0, note, 0.9, 0.2)], 0.25)
    assert max(map(abs, x[:144])) > 0.02 * max(map(abs, x))          # 3 ms: a string's way from the bow to the bridge
