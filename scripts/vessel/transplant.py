"""Audition: Salamander's own attack (Grain Piano's samples) for the first ATT seconds, crossfaded into VESSEL's
resonator for the tail. Answers: is it the source, not the resonator, that makes the high note?"""
import sys, wave, numpy as np
sys.path.insert(0, "/home/claude/work/reso")
import reso_model as R
z = np.load("/home/claude/work/vessel/gp/gp_notes.npz"); SR = int(z["sr"])
NOTES = [int(k) for k in z.files if k != "sr"]
PIANO = dict(STRC=0, BRIT=55, DAMP=80, POS=14, EXCT=0, HIT=100, STIF=60, UNIS=12, HAMR=0)
def sal(note, secs):
    near = min(NOTES, key=lambda m: abs(m - note))
    x = z[str(near)].astype(float); x = x[max(0, np.argmax(np.abs(x) > 0.02 * np.max(np.abs(x))) - 20):]
    ratio = 2 ** ((note - near) / 12) * SR / R.FS
    t = np.arange(int(secs * R.FS)) * ratio
    return np.interp(t, np.arange(len(x)), x, right=0.0)
def note(n, secs, vel, att=0.25, xf=0.12):
    body = R.render(PIANO, n, secs, vel)
    a = sal(n, secs) * (vel / 127) ** 1.3
    i0, i1 = int((att - xf) * R.FS), int(att * R.FS)
    ra = np.sqrt(np.mean(a[i0:i1] ** 2)) + 1e-9; rb = np.sqrt(np.mean(body[i0:i1] ** 2)) + 1e-9
    body = body * ra / rb
    w = np.ones(len(a)); w[i0:i1] = np.cos(np.linspace(0, np.pi / 2, i1 - i0)) ** 2; w[i1:] = 0
    return a * w + body * (1 - w)
def seq(notes, L, **kw):
    out = np.zeros(int(L * R.FS))
    for st, n, v in notes:
        y = note(n, L - st, v, **kw); a = int(st * R.FS); out[a:a + len(y)] += y[:len(out) - a]
    return out
def wavw(path, x, sr=R.FS):
    r = np.sqrt(np.mean(x ** 2)) + 1e-12; x = x * (0.1 / r); pk = np.max(np.abs(x)); x = x * (0.89 / pk) if pk > 0.89 else x
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
O = "/home/claude/out-silt/vessel_transplant"
ph = [(0, 84, 90), (0.45, 88, 70), (0.9, 91, 85), (1.35, 96, 100), (2.2, 93, 60), (2.9, 89, 75)]
wavw(f"{O}/01_C6_attack250ms_then_resonator.wav", seq([(0, 84, 110)], 3))
wavw(f"{O}/02_Fs6_attack250ms_then_resonator.wav", seq([(0, 90, 110)], 3))
wavw(f"{O}/03_phrase_attack250ms_then_resonator.wav", seq(ph, 6))
wavw(f"{O}/04_phrase_attack600ms_then_resonator.wav", seq(ph, 6, att=0.6, xf=0.25))
wavw(f"{O}/05_phrase_resonator_only_for_contrast.wav", seq(ph, 6, att=0.0005, xf=0.0004))
wavw(f"{O}/06_reference_grain_piano_C6.wav", z["84"][: 2 * SR].astype(float), SR)
print("ok")
