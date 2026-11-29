"""The review of v0.33: what TRIG ON (the start value) does to a sound already playing when a note arrives.
A steady 220 Hz sine at 0.5 through live.Voice at the default knobs; a second note at block 300.
    python3 docs/qa/v0.33/trig_restart.py"""
import numpy as np

from dnfw.chorus import bench as B, live as LV


def run(trig_on, depth):
    v = LV.Voice()
    k = B.live_knobs(B.knobs_seen(B.knobs_words(B.panel_knobs(SRC=B.src_knob(0), TRIG=127 if trig_on else 0, DEP=depth))))
    out = []
    for b in range(340):
        n = np.arange(32) + 32 * b
        x = (0.5 * np.sin(2 * np.pi * 220.0 * n / 48000.0)).astype(np.float32)
        out.append(v.block(k, x, x, 5, b in (0, 300)))
    y = np.concatenate(out)
    d = np.abs(np.diff(y))                       # d[i]: the step from sample i to i + 1
    fade = float(d[32 * 60:32 * 68].max())       # the start-up fade's end (block 64)
    steady = float(d[32 * 100:32 * 299].max())
    at = float(d[32 * 300 - 1:32 * 302].max())   # from the last sample before the note on
    return fade, steady, at


for depth in (64, 127):
    for trig_on in (False, True):
        fade, steady, at = run(trig_on, depth)
        print(f"DEP {depth}, TRIG {'ON ' if trig_on else 'OFF'}: the largest step between samples, steady "
              f"(blocks 100..298) {steady:.4f}; at the second note {at:.4f} ({at / steady:.1f} x); "
              f"where the start-up fade ends {fade:.4f}")
