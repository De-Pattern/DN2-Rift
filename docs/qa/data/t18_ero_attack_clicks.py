"""REVIEW-v0.62-t18 (second pass), D1: EROD's clicks inside and after a STRATA note's attack, by the model (strata.live), three rules:
off (0.62-t17: no slew), rc (9469311: a partial past its attack), toggled (a sketch, not a proposal's code: a partial from the block its erosion changes until its level has arrived).
The measure: the output's energy above 6 kHz (the default material's twelve partials of note 60 should lie under it, not checked one by one; a level switched in one block spreads above it), Hann-windowed,
in the note's attack and after it, against the rule 'off'. Run from the repository's root: python3 docs/qa/data/t18_ero_attack_clicks.py (about a minute),
in the rc's tree (94693113): the rule 'toggled' is an edit of that tree's strata/live.py, made in memory."""
import sys, types, pathlib
sys.path.insert(0, "src")
import numpy as np
import dnfw.strata.live as LV0
SRC = pathlib.Path(LV0.__file__).read_text()
def variant(name, edit):
    m = types.ModuleType("dnfw.strata.live_" + name)
    m.__file__ = LV0.__file__
    m.__package__ = "dnfw.strata"
    src = edit(SRC)
    exec(compile(src, name, "exec"), m.__dict__)
    return m
def toggled(s):
    a = "                slew[j] = te > atk\n"
    assert a in s
    # slew from the block the erosion's verdict changes (kept on the voice) until the level has arrived, or past the attack as rc
    b = ("                st = getattr(self, '_ero_st', None)\n"
         "                if st is None:\n"
         "                    st = self._ero_st = [[False, False] for _ in range(N)]\n"
         "                now = bool(u <= thr)\n"
         "                if now != st[j][0] and te >= F(0.0):\n"
         "                    st[j][1] = True\n"
         "                st[j][0] = now\n"
         "                if abs(F(F(a - self.amp[j]) * INV_BLOCK)) <= ERO_LIM:\n"
         "                    st[j][1] = False\n"
         "                slew[j] = bool(te > atk) or st[j][1]\n")
    return s.replace(a, b)
V = {"off": variant("off", lambda s: s.replace("ERO_SLEW = True", "ERO_SLEW = False", 1)),
     "rc": variant("rc", lambda s: s),
     "toggled": variant("toggled", toggled)}
assert V["off"].ERO_SLEW is False and V["rc"].ERO_SLEW is True
FS = 48000
def hf(x):
    x = x.astype(np.float64)
    if len(x) < 256:
        return float("nan")
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / FS)
    return float(np.sqrt(X[f >= 6000.0].sum() / len(x)))
def db(a, b):
    return 20 * np.log10(a / b) if a > 0 and b > 0 else float("nan")
print("EROD BRTH attack_s | above 6 kHz in the attack, dB against off: rc, toggled | after the attack: rc, toggled | level in the attack, dB against off: rc, toggled")
for ero, brth in ((110, 8), (110, 64), (60, 64), (110, 100)):
    atk = 0.002 + 3.0 * (brth / 127.0) ** 2
    secs = min(atk + 0.5, 1.3) if brth < 100 else 1.0
    na = int(min(atk, secs) * FS)
    r = {}
    for n, m in V.items():
        x = m.render(secs, 60.0, 110, EROD=ero, BRTH=brth)
        r[n] = (hf(x[:na]), hf(x[na:]), float(np.sqrt(np.mean(x[:max(na, 1)].astype(np.float64) ** 2))), x)
    print(ero, brth, round(atk, 3), "|", f"{db(r['rc'][0], r['off'][0]):+.1f} {db(r['toggled'][0], r['off'][0]):+.1f}",
          "|", f"{db(r['rc'][1], r['off'][1]):+.1f} {db(r['toggled'][1], r['off'][1]):+.1f}", "|", f"{db(r['rc'][2], r['off'][2]):+.2f} {db(r['toggled'][2], r['off'][2]):+.2f}", flush=True)
    if (ero, brth) == (110, 64):
        x = r["off"][3]
        print("control (off, the same output 2 dB down):", f"{db(hf(x[:na] * 10 ** (-2 / 20)), hf(x[:na])):+.2f} dB")
a, b, c = (V[n].render(0.2, 60.0, 110, EROD=0, BRTH=0) for n in V)
print("EROD 0, the three the same to the bit:", bool((a == b).all() and (a == c).all()))
a, b, c = (V[n].render(0.05, 60.0, 110, EROD=1, BRTH=0) for n in V)
print("EROD 1, BRTH 0, the first 2 ms as off to the bit: rc", bool((a[:96] == b[:96]).all()), "toggled", bool((a[:96] == c[:96]).all()))

