"""Audit (report 44), trial M on the model only: the follower seeded at the note (lvl = 1.0 in Voice.note), so no note
rests sooner than the follower's own fall (18,400 samples, 0.38 s). For each material and gesture, notes of 1, 4, 16,
48 blocks: peak and when it rests, LONG_TAIL on, without and with the seed.  python3 -I silt_short3.py"""
import sys; sys.path.insert(0, "src")
import numpy as np
from dnfw.silt import live as LV, bench as SB
START = 24
orig_note = LV.Voice.note
def run(seed, length, nb, **kw):
    LV.LONG_TAIL = True
    def note(self, *a, **k):
        r = orig_note(self, *a, **k)
        if seed:
            self.lvl = LV.F(1.0)
        return r
    LV.Voice.note = note
    v = LV.SlotVoice(1); kn = SB.panel_knobs(**kw); peak = 0.0
    for b in range(nb):
        out = v.dsp_block(kn, b == 0, 60.0, 100, b == START + length)
        peak = max(peak, float(np.max(np.abs(out))))
        if b > START + length and v.rest:
            return peak, b
    return peak, None
for mat, gest in (("SILT", "BOW"), ("SILT", "STACC"), ("SILT", "SWELL"), ("SKIN", "STACC"), ("FLUID", "FRACT"), ("FIBER", "SWELL"), ("FIBER", "BOW")):
    for L in (1, 4, 16, 48):
        a = run(False, L, START + L + 3000, MAT=mat, GEST=gest); b = run(True, L, START + L + 3000, MAT=mat, GEST=gest)
        f = lambda r: f"peak {r[0]:.5f}, rests {'after 2 s' if r[1] is None else f'{(r[1] - START - L) * 32 / 48:.0f} ms after the note-off'}"
        print(f"{mat:5s} {gest:6s} a {L * 32 / 48:.1f} ms note: as 306447c6: {f(a)} | seeded: {f(b)}", flush=True)
