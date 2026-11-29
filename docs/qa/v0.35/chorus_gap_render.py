"""The v0.35 review, for the owner's ear: CHORUS (the DSP's program in the DSL's run mode: the model the SHARC
runner holds the unit's code to) on a 220 Hz + 331 Hz tone, MIX and FB up, with the voice left out for one block
every 150 blocks (0.1 s), as the guard does under an overload. Three files: never left out; v0.35 (the line
cleared each time it comes back); the review's patch (the line kept). Run: python3 docs/qa/v0.35/chorus_gap_render.py OUTDIR"""
import sys, pathlib, wave
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))
import numpy as np
from dnfw.chorus import bench as B, program as P

BLOCKS = 1500


def src(b):
    n = b * 32 + np.arange(32)
    s = (0.35 * np.sin(2 * np.pi * 220 * n / 48000) + 0.2 * np.sin(2 * np.pi * 331 * n / 48000)).astype(np.float32)
    return {"in": [s, s]}


def render(gaps, clear=True):
    keep = P.HG.line_clear
    if not clear:
        P.HG.line_clear = lambda self: None
    knobs = B.panel_knobs(SRC=B.src_knob(1), DEL=64, DEP=64, MIX=100, FB=100)
    d, out = B.Dsp(), []
    for b in range(BLOCKS):
        if gaps and b > 200 and b % 150 == 0:
            d.block(B.Frame(), [], src(b))
            out.append(np.zeros(32, np.float32))
            continue
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b == 0, track=5)
        out.append(d.block(f, [2], src(b))[2])
    P.HG.line_clear = keep
    return np.concatenate(out)


out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
a = render(False); b_ = render(True); c = render(True, clear=False)
g = 0.9 / max(float(np.max(np.abs(x))) for x in (a, b_, c))
for name, x in (("1_never_left_out", a), ("2_v0.35_line_cleared_on_return", b_), ("3_patch_line_kept", c)):
    with wave.open(str(out / f"chorus_{name}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes((np.clip(x * g, -1, 1) * 32767).astype("<i2").tobytes())
    print(name, "rms", float(np.sqrt(np.mean(x.astype(np.float64) ** 2))))
