"""Audition: a CZ-style phase-distortion voice riding VESSEL's own note. PD amount and SHAPE: the fundamental's
phase read through a warp (SHAPE 0: CZ saw, two slopes; SHAPE 1: CZ resonant, a window over a faster phase),
its level the note's own envelope, its index decaying faster than the note (bright on the strike, pure as it
rings). 2x oversampled, the index held under the pitch's Nyquist room."""
import sys, wave, math, numpy as np
sys.path.insert(0, "/home/claude/work/reso")
import reso_model as R
import transplant as T
FS = R.FS
def env_of(x):
    a = np.abs(x); e = np.zeros_like(a); k_up, k_dn = 1 - math.exp(-1 / (0.001 * FS)), 1 - math.exp(-1 / (0.03 * FS)); v = 0.0
    for i, s in enumerate(a):
        v += (k_up if s > v else k_dn) * (s - v); e[i] = v
    return e
def pd_voice(f0, n, amount, shape, env, idx_decay=0.35):
    os_ = 2; t = np.arange(n * os_) / (FS * os_)
    ph = (f0 * t) % 1.0
    room = min(1.0, 2500.0 / f0)                       # less warp the higher the note (aliasing)
    idx = amount * room * np.exp(-t / idx_decay)
    if shape == 0:                                     # CZ saw: two slopes, the knee at d
        d = 0.5 - 0.48 * idx
        w = np.where(ph < d, 0.5 * ph / d, 0.5 + 0.5 * (ph - d) / (1 - d))
        y = -np.cos(2 * np.pi * w)
    else:                                              # CZ resonant: a faster cosine under a falling window
        ratio = 1 + 6 * idx
        y = (1 - ph) * -np.cos(2 * np.pi * ph * ratio) + ph * 0
    y = y.reshape(-1, os_).mean(axis=1)
    return y * env
def vessel_pd(note, secs, vel, amount, shape, knobs=None, piano=False):
    knobs = knobs or dict(STRC=40, BRIT=70, DAMP=60, POS=30, EXCT=30, HIT=100, STIF=20, UNIS=0, HAMR=60)
    body = T.note(note, secs, vel) if piano else R.render(knobs, note, secs, vel)
    if amount <= 0:
        return body
    f0 = 440 * 2 ** ((note - 69) / 12)
    e = env_of(body)
    return body * (1 - 0.5 * amount) + 0.9 * amount * pd_voice(f0, len(body), amount, shape, e)
def seq(notes, L, **kw):
    out = np.zeros(int(L * FS))
    for st, n, v in notes:
        y = vessel_pd(n, L - st, v, **kw); a = int(st * FS); out[a:a + len(y)] += y[:len(out) - a]
    return out
O = "/home/claude/out-silt/vessel_pd"
low = [(0, 48, 110), (0.5, 55, 90), (1.0, 60, 100), (1.5, 51, 80), (2.25, 43, 115)]
high = [(0, 84, 90), (0.45, 88, 70), (0.9, 91, 85), (1.35, 96, 100), (2.2, 93, 60)]
for nm, ph, L in (("low", low, 4), ("high", high, 4.5)):
    for amt in (0.0, 0.5, 1.0):
        for sh in ((0,) if amt == 0 else (0, 1)):
            T.wavw(f"{O}/{nm}_pd{int(amt*100):03d}_{'saw' if sh == 0 else 'reso'}.wav", seq(ph, L, amount=amt, shape=sh))
T.wavw(f"{O}/piano_high_pd050_saw.wav", seq(high, 4.5, amount=0.5, shape=0, piano=True))
print("ok")
