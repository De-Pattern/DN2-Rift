"""REVIEW-v0.39: what a bounded FASCIA voice sounds like (live.py, the model the DSP is held to).
usage: PYTHONPATH=<tree>/src python fsc_runaway.py <tag> <outdir>
The gate's runaway patch and the manual's three, C4, velocity 127: held 1 s then released (and one 20 ms note).
Per case: when the state first passes 1e3, the output's level before / while bounded / after the release, the
bounded part's strongest partial against the note's pitch, and the size of the step the scaling makes at a
block's edge (the state's growth in one block). Writes 48 kHz mono 16-bit WAVs (peak as rendered, no gain)."""
import sys, json, wave
import numpy as np
tag, outdir = sys.argv[1], sys.argv[2]
from dnfw.fascia import live as LV, bench as B, machines as FM
D = dict(FM.DEFAULTS)
CASES = {
    "gate_runaway": ({**D, "BEND": 127, "COUP": 127, "POS": 64, "FDBK": 32}, 1500),
    "gate_runaway_short": ({**D, "BEND": 127, "COUP": 127, "POS": 64, "FDBK": 32}, 30),
    "bend127": ({**D, "BEND": 127}, 1500),
    "damp0_fdbk127_coup127": ({**D, "DAMP": 0, "FDBK": 127, "COUP": 127}, 1500),
    "trade_fdbk64_coup127": ({**D, "XMOD": FM.CHOICES["XMOD"].index("TRADE") if "TRADE" in FM.CHOICES["XMOD"] else 0, "FDBK": 64, "COUP": 127}, 1500),
}
N = 2400
def st(v):
    m = 0.0
    for bd in (v.a, v.b):
        if bd is not None:
            m = max(m, float(np.max(np.abs(bd.y))), float(np.max(np.abs(bd.d))))
    return m
res = {}
for name, (p, off) in CASES.items():
    v = LV.Voice(seed=1); v.note_on(B.note_seen(60), B.vel_seen(1.0)); seen = B.panel_seen(p)
    out = []; states = []; satb = None; endb = None
    for k in range(N):
        if k == off and hasattr(v, "note_off"):
            v.note_off()
        z = np.asarray(v.block(seen), np.float32); out.append(z)
        s = st(v) if v.on else 0.0; states.append(s)
        if satb is None and getattr(v, "sat", False): satb = k
        if endb is None and not v.on: endb = k
    x = np.concatenate(out); states = np.array(states)
    def db(a): 
        a = float(np.sqrt(np.mean(np.square(a.astype(np.float64))))) if len(a) else 0.0
        return round(20 * np.log10(a), 1) if a > 0 else None
    r = {"sat_block": satb, "sat_ms": None if satb is None else round(satb * 32 / 48, 1), "end_block": endb,
         "faults": v.faults, "peak": float(np.max(np.abs(x))), "rms_first_100ms": db(x[:4800]),
         "state_max": float(states.max())}
    if satb is not None:
        a0, a1 = 32 * (satb + 5), 32 * min(off if off > satb + 40 else N, N)
        seg = x[a0:a1]
        r["rms_bounded"] = db(seg)
        if len(seg) >= 8192:
            w = seg[:16384] if len(seg) >= 16384 else seg[:8192]
            sp = np.abs(np.fft.rfft(w * np.hanning(len(w)))); f = np.fft.rfftfreq(len(w), 1 / 48000)
            top = np.argsort(sp)[-1]
            r["bounded_strongest_hz"] = round(float(f[top]), 1)
            tot = float(np.sum(sp ** 2))
            # energy within +-30 Hz of multiples of the block rate (1500 Hz)
            m = np.zeros(len(f), bool)
            for h in range(1, 16):
                m |= np.abs(f - 1500.0 * h) < 30
            r["bounded_energy_at_block_rate_multiples_db"] = round(10 * np.log10(float(np.sum(sp[m] ** 2)) / tot), 1)
            # spectral flatness (1 = noise, 0 = a tone)
            pw = sp[1:] ** 2 + 1e-30
            r["bounded_flatness"] = round(float(np.exp(np.mean(np.log(pw))) / np.mean(pw)), 4)
        # the step at a block's edge against the step inside a block, while bounded
        e = np.abs(x[32 * (satb + 5):32 * (satb + 205)].reshape(-1, 32))
        if len(e) > 2:
            xx = x[32 * (satb + 5):32 * (satb + 205)]
            dd = np.abs(np.diff(xx))
            edge = dd[31::32]; inner = np.delete(dd, np.arange(31, len(dd), 32))
            r["edge_step_mean"] = float(edge.mean()); r["inner_step_mean"] = float(inner.mean())
        if off < N:
            r["rms_after_off_0_100ms"] = db(x[32 * off:32 * off + 4800]); r["rms_after_off_300_400ms"] = db(x[32 * off + 14400:32 * off + 19200])
    res[name] = r
    with wave.open(f"{outdir}/fascia_{name}_{tag}.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(48000)
        wv.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
json.dump(res, open(f"{outdir}/runaway_{tag}.json", "w"), indent=1)
print(json.dumps(res, indent=1))
