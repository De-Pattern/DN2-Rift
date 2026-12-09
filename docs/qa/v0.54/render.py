"""REVIEW-v0.54 P-B1, for the owner's ear: the init patches held 4 s, and STRATA with DETH 127 (held).
usage: render.py TREE OUTDIR"""
import sys, wave
import numpy as np
sys.path.insert(0, sys.argv[1] + "/src")
from dnfw.strata import live as SL
from dnfw.fascia import live as FL, machines as FM
def wav(name, y, sr):
    y = np.asarray(y, float); y = np.clip(y, -1, 1)
    with wave.open(f"{sys.argv[2]}/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(sr)); w.writeframes((y * 32767).astype("<i2").tobytes())
    print(name, len(y) / sr, "s, peak", round(float(np.abs(y).max()), 3), flush=True)
wav("STRATA_default_DETH70_note60_held4s", SL.render(4.0, 60.0), SL.FS)
wav("STRATA_DETH127_note60_held4s", SL.render(4.0, 60.0, DETH=127), SL.FS)
wav("FASCIA_default_vibraphone_note60_held4s", FL.render_voice(dict(FM.DEFAULTS), 60.0, seconds=4.0), FL.RATE)
