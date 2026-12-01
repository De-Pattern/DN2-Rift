"""REVIEW-v0.40, Part 2: ORGAN played in live.py (the model the DSP is held to bit for bit), 48 kHz.
Nothing here was heard on a unit. usage: PYTHONPATH=<tree>/src python organ_play.py out.json"""
import sys, json
import numpy as np
from dnfw.organ import live as LV, machines as OM
TAB = LV.tables()
D = dict(OM.DEFAULTS)
def knobs(**kw):
    d = dict(D); d.update(kw); return [int(d[c]) for c in OM.CONTROLS]
def play(kn, events, blocks, slot=0):
    """events: block -> (note, vel). -> the samples, the voice"""
    v = LV.Voice(TAB, slot); out = []
    for b in range(blocks):
        k = kn(b) if callable(kn) else kn
        if b in events:
            out.append(v.block(k, True, events[b][0], events[b][1]))
        else:
            out.append(v.block(k, False, 60.0))
    return np.concatenate(out).astype(np.float64), v
db = lambda x: round(float(20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-30)), 1)
pk = lambda x: round(float(np.max(np.abs(x))), 4)
R = {}
BL = 1500                                             # blocks a second
# 1. the init patch across the keyboard: level, peak, the first partial
rows = {}
for n in (24, 36, 48, 60, 72, 84, 96, 108):
    x, v = play(knobs(), {0: (n, 127)}, BL)
    seg = x[24000:48000]
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))); f = np.fft.rfftfreq(len(seg), 1 / 48000)
    j = int(np.argmax(sp)); want = 440 * 2 ** ((n - 69) / 12)
    rows[n] = {"rms_dB": db(seg), "peak": pk(x), "strongest_Hz": round(float(f[j]), 1), "note_Hz": round(want, 1),
               "attack_ms_to_-3dB": round(1000 * next((i for i in range(0, 24000, 32) if np.sqrt(np.mean(x[i:i + 512] ** 2)) > 0.707 * np.sqrt(np.mean(seg ** 2))), -1) / 48000, 1)}
R["init by key"] = rows
# 2. every stop, every rank at 127: the peak (is it past 1.0?)
rows = {}
for s, name in enumerate(OM.STOPS):
    sk = OM.knob("STOP", OM.rep_word("STOP", s))
    full = dict(STOP=sk, R16=127, R8=127, R4=127, R223=127, R2=127, R135=127, R1=127)
    for nm, kw in (("init ranks", dict(STOP=sk)), ("all ranks 127", full), ("all + CELESTE MIXT PERC KCLK EDGE 127", dict(full, CELESTE=127, MIXT=127, PERC=127, KCLK=127, EDGE=127))):
        for n in (36, 60, 84):
            x, v = play(knobs(**kw), {0: (n, 127)}, 750)
            rows[f"{name} {nm} n{n}"] = {"rms_dB": db(x[12000:]), "peak": pk(x), "finite": bool(np.isfinite(x).all())}
R["stops and ranks"] = rows
# 3. every control at 0 and at 127 on the init patch, C3: finite, level, peak
rows = {}
for c in OM.CONTROLS:
    for val in (0, 127):
        x, v = play(knobs(**{c: val}), {0: (48, 127)}, 750)
        rows[f"{c}={val}"] = {"rms_dB": db(x[12000:]), "peak": pk(x), "finite": bool(np.isfinite(x).all()), "on": int(v.on)}
R["each control 0 and 127"] = rows
# 4. the voice's end: one note, then nothing for 20 s: is the voice still on, and what does it put out
x, v = play(knobs(), {0: (60, 127)}, 20 * BL)
R["no end"] = {"on after 20 s": int(v.on), "rms 19-20 s": db(x[-48000:])}
# 5. a note over a sounding note (the steal: one block's fade, then the strike): the step it leaves
rows = {}
for n in (36, 48, 60, 72):
    for sp in (0, 50, 127):
        x, v = play(knobs(SPEECH=sp, CHIFF=0, AIR=0), {0: (n, 127), 750: (n, 127)}, 1500)
        a = x[750 * 32 - 4800: 750 * 32]; b = x[750 * 32: 750 * 32 + 96]
        d1 = np.abs(np.diff(x))
        steady = float(np.max(d1[750 * 32 - 4800: 750 * 32 - 64]))
        at = float(np.max(d1[750 * 32 - 2: 750 * 32 + 66]))
        hole = x[750 * 32 + 32: 750 * 32 + 32 + 480]
        rows[f"n{n} SPEECH {sp}"] = {"steady rms": db(a), "the 10 ms after the fade, rms": db(hole),
                                    "largest sample step, steady": round(steady, 5), "at the retrigger": round(at, 5),
                                    "ratio": round(at / (steady + 1e-12), 2)}
R["retrigger"] = rows
# 6. a rank at the 0.45 fs edge: its rank comes and goes block by block and the level of the rest steps
rows = {}
for nm, kw in (("R8 + R1, TREM 127 TRATE 127", dict(R8=127, R4=0, R2=0, R1=127, TREM=127, TRATE=127, WIND=0, CHIFF=0, AIR=0)),
               ("R8 + R1, BRTH 127", dict(R8=127, R4=0, R2=0, R1=127, BRTH=127, WIND=0, CHIFF=0, AIR=0)),
               ("R8 + R1, ROTR 127 RSPD 127", dict(R8=127, R4=0, R2=0, R1=127, ROTR=127, RSPD=127, WIND=0, CHIFF=0, AIR=0)),
               ("R8 + R1 plain", dict(R8=127, R4=0, R2=0, R1=127, WIND=0, CHIFF=0, AIR=0))):
    for n in (99, 100, 100.3, 100.4, 100.5, 101):
        x, v = play(knobs(**kw), {0: (n, 127)}, 3000)
        y = x[48000:]
        blk = np.sqrt(np.mean(y.reshape(-1, 32) ** 2, axis=1))
        # the 8 ft rank's level a block (a 2 kHz lowpass by a 64-sample mean would smear: use the block rms of a 4-block mean)
        steps = np.abs(np.diff(20 * np.log10(blk + 1e-12)))
        rows[f"{nm} n{n}"] = {"rms_dB": db(y), "block rms min/max dB": [round(float(20 * np.log10(blk.min() + 1e-12)), 1), round(float(20 * np.log10(blk.max() + 1e-12)), 1)],
                              "largest block-to-block step dB": round(float(steps.max()), 2), "blocks stepping > 1 dB of 1500": int((steps > 1.0).sum())}
R["a rank at the edge"] = rows
json.dump(R, open(sys.argv[1], "w"), indent=1)
for k, v in R.items():
    print("==", k)
    if isinstance(v, dict):
        for a, b in v.items(): print("  ", a, b)
