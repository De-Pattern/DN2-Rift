"""qa v0.34: what a held voice sounds like when the guard leaves out whole 32-sample blocks of it (its buffer
zeroed, no fade: guard.skipped). NOT a render of the firmware: a 220 Hz tone (six partials) at 48 kHz with
blocks zeroed in the patterns docs/qa/v0.34/fair_turns.py printed. For the owner's ear, and one number each:
the loudest component the gating adds, against the tone's loudest partial.
Run: python3 docs/qa/v0.34/gating.py OUTDIR"""
import pathlib
import sys
import wave

import numpy as np

SR, B = 48000, 32
out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
t = np.arange(2 * SR) / SR
tone = sum(np.sin(2 * np.pi * 220 * k * t) / k for k in range(1, 7)) * 0.25
blk = np.arange(len(t)) // B
cases = {"0_whole": np.ones(len(t)),
         "1_every_other_block_out_v034_two_oldest": (blk % 2 == 0).astype(float),
         "2_one_block_in_3_out_round_robin": (blk % 3 != 0).astype(float),
         "3_one_block_in_5_out_round_robin": (blk % 5 != 0).astype(float),
         "4_silent_after_64_blocks_v033_stolen": (blk < 64 + 300).astype(float) * (blk < 364)}
win = np.hanning(SR)
ref = None
for name, g in cases.items():
    y = tone * g
    with wave.open(str(out / f"gating_{name}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    sp = np.abs(np.fft.rfft(y[:SR] * win))
    f = np.fft.rfftfreq(SR, 1 / SR)
    if ref is None:
        ref = sp
        continue
    keep = sp.copy()
    for k in range(1, 7):
        keep[np.abs(f - 220 * k) < 8] = 0
    i = int(np.argmax(keep))
    print(f"{name}: rms {20 * np.log10(np.sqrt(np.mean(y[:SR] ** 2)) / np.sqrt(np.mean(tone[:SR] ** 2))):+.1f} dB; "
          f"loudest added component {f[i]:.0f} Hz at {20 * np.log10(keep[i] / sp[np.argmin(np.abs(f - 220))]):+.1f} dB re the 220 Hz partial")
