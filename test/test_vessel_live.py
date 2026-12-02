"""RESONATOR's live voice: the DN2 mk2 mod's machine (dnfw.rings there) as RIFT's: it rings, its pitch
follows the note and TUNE, STRC moves its partials, DAMP its decay, it rests when quiet."""
import numpy as np

from dnfw.vessel import live as L


def render(blocks=600, notes=None, **kw):
    kn = [kw.get(c, L.DEFAULTS[c]) for c in L.CONTROLS]
    v = L.Voice(0)
    notes = notes or {0: 60.0}
    n = 60.0
    out = []
    for b in range(blocks):
        t = b in notes
        if t:
            n = notes[b]
        out.append(v.block(kn, t, n))
    return np.concatenate(out), v


def has(y, hz):
    """a partial at HZ: the spectrum's peak within 1 % of it is at least a fifth of the loudest"""
    s = np.abs(np.fft.rfft(y[:16384] * np.hanning(16384)))
    f = np.arange(len(s)) * 48000 / 16384
    near = s[(f > hz * 0.99) & (f < hz * 1.01)]
    return near.max() > 0.2 * s.max()


def test_it_rings_at_the_note():
    y, _ = render(notes={0: 69.0})
    assert has(y, 440.0) and not has(y, 415.3)
    assert 0.05 < np.abs(y).max() <= 0.9


def test_tune_is_semitones():
    y, _ = render(notes={0: 57.0}, TUNE=76)
    assert has(y, 440.0) and not has(y, 220.0 * 2 ** (1 / 12))


def test_damp_lengthens_the_ring():
    a, _ = render(DAMP=10)
    b, _ = render(DAMP=120)
    tail = slice(400 * 32, 600 * 32)
    assert np.abs(b[tail]).max() > 10 * np.abs(a[tail]).max()


def test_structure_moves_the_partials():
    a, _ = render(STRC=0)
    b, _ = render(STRC=64)
    sa = np.abs(np.fft.rfft(a[:16384]))
    sb = np.abs(np.fft.rfft(b[:16384]))
    assert np.corrcoef(sa, sb)[0, 1] < 0.9


def test_a_quiet_voice_rests():
    y, v = render(blocks=3000, DAMP=0, BRIT=0)
    assert v.on == 0 and (y[-3200:] == 0).all()


def test_the_top_note_leaves_high_modes_out():
    y, v = render(notes={0: 127.0}, TUNE=127)
    assert np.isfinite(y).all() and np.abs(y).max() > 0.0


def render_knobs(blocks, notes, knobs_of):
    v = L.Voice(0)
    out, n = [], 60.0
    for b in range(blocks):
        t = b in notes
        if t:
            n = notes[b]
        kw = knobs_of(b)
        out.append(v.block([kw.get(c, L.DEFAULTS[c]) for c in L.CONTROLS], t, n))
    return np.concatenate(out)


def rms_db(y, a, b):
    seg = y[int(a * 48):int(b * 48)]
    return 20 * np.log10(np.sqrt(np.mean(seg.astype(np.float64) ** 2)) + 1e-12)


def test_atck_leaves_no_hole_on_the_top_notes():
    """RIFT v0.43 (v0.42's review, V-B1): ATCK's hold and fade end with the bank's sample at any pitch: C8 and C9
    with ATCK 127 never fall under -45 dB in the attack's first 250 ms (silent from 50 ms before)"""
    for note in (108.0, 120.0):
        y = render_knobs(400, {0: note}, lambda b: {"ATCK": 127})
        assert min(rms_db(y, t, t + 10) for t in range(0, 250, 10)) > -45.0, note


def test_a_short_damp_does_not_cut_the_attack():
    """V-B2: DAMP 0, ATCK 127: the voice does not rest while the attack plays; when it ends, from under -50 dB"""
    for note in (90.0, 96.0):
        y = render_knobs(600, {0: note}, lambda b: {"ATCK": 127, "DAMP": 0})
        nz = np.nonzero(y)[0]
        assert len(nz) and abs(float(y[nz[-1]])) < 10 ** (-50 / 20), (note, float(y[nz[-1]]))


def test_atck_turned_up_after_the_attack_plays_nothing_new():
    """V-B3: the bank's clock runs from the strike: ATCK and HAMR turned up 300 ms into a ringing note (the bank
    done) change nothing; before, a piano strike played with no key"""
    plain = render_knobs(700, {0: 90.0}, lambda b: {})
    late = render_knobs(700, {0: 90.0}, lambda b: {"ATCK": 127, "HAMR": 127} if b >= 450 else {})
    assert np.array_equal(plain, late)
