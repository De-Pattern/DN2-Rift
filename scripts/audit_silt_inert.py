"""Audit (report 51, 2026-12-20): 0.62-t8's "--" on SILT's controls (silt.machines.inert_masks, `2c4952f3`) against
SILT's live model (the one the DSP equals bit for bit). For every MAT and GEST and every other control: the note
rendered with the control at several values, on the default panel and on random panels; "inert" = every render the
same bit for bit. Printed: a control marked "--" that changes the sound (a wrong "--"), and a control that changes
nothing and is not marked (an unmarked one). Model only; nothing in the firmware is touched.

    PYTHONPATH=src python3 -I scripts/audit_silt_inert.py [--panels 3] [--hold 60] [--tail 40] [--mats SILT,SKIN] [--vel 100]
"""
import sys, hashlib, random
sys.path.insert(0, "src")
args = sys.argv[1:]
def opt(n, d):
    if n in args:
        i = args.index(n); v = args[i + 1]; del args[i:i + 2]; return v
    return d
NP, HOLD, TAIL = int(opt("--panels", "3")), int(opt("--hold", "60")), int(opt("--tail", "40"))
VEL, NOTE = int(opt("--vel", "100")), float(opt("--note", "60"))
import numpy as np
from dnfw.silt import live as LV, bench as SB, machines as SM
MATS = opt("--mats", ",".join(LV.MATS)).split(",")
GESTS = opt("--gests", ",".join(LV.GESTS)).split(",")
START = 24
def render(kw):
    v = LV.SlotVoice(1); kn = SB.panel_knobs(**kw); h = hashlib.sha1(); pk = 0.0
    for b in range(START + HOLD + TAIL):
        out = v.dsp_block(kn, b == 0, NOTE, VEL, b == START + HOLD)
        h.update(np.ascontiguousarray(out).tobytes()); pk = max(pk, float(np.max(np.abs(out))))
    return h.hexdigest(), pk
def values(c):
    return list(range(len(LV.CHOICES[c]))) if c in LV.CHOICES else [0, 31, 64, 97, 127]
masks = SM.inert_masks()
rnd = random.Random(0x51)
panels = [dict()]
for _ in range(NP - 1):
    p = {c: (rnd.randrange(len(LV.CHOICES[c])) if c in LV.CHOICES else rnd.randrange(128)) for c in LV.CONTROLS}
    p["LOOP"] = 0 if rnd.random() < 0.5 else p["LOOP"]
    panels.append(p)
wrong, unmarked = [], []
for mat in MATS:
    for gest in GESTS:
        mask = masks[LV.MATS.index(mat) * len(LV.GESTS) + LV.GESTS.index(gest)]
        dead_all = None; silent = True
        for pi, base in enumerate(panels):
            dead = set()
            for j, c in enumerate(LV.CONTROLS):
                if c in ("MAT", "GEST"):
                    continue
                hs = set()
                for val in values(c):
                    kw = dict(base); kw.update(MAT=mat, GEST=gest); kw[c] = val
                    h, pk = render(kw); hs.add(h); silent = silent and pk == 0.0
                    if len(hs) > 1:
                        break
                if len(hs) == 1:
                    dead.add(c)
            dead_all = dead if dead_all is None else dead_all & dead
            marked = {c for j, c in enumerate(LV.CONTROLS) if mask >> j & 1}
            for c in sorted(marked - dead):
                wrong.append((mat, gest, c, pi))
                print(f"    {mat} {gest}: {c} is marked and changes the sound on panel {pi}: {base or 'the default panel'}", flush=True)
        marked = {c for j, c in enumerate(LV.CONTROLS) if mask >> j & 1}
        un = sorted(dead_all - marked)
        if un:
            unmarked.append((mat, gest, un))
        print(f"{mat:5s} {gest:6s}: marked {sorted(marked)}; the same on every panel: {sorted(dead_all)}"
              f"{'  (every render silent)' if silent else ''}", flush=True)
print("a marked control that changes the sound (MAT, GEST, control, panel):", wrong or "none")
print("unmarked controls that changed nothing on any panel:", unmarked or "none")
