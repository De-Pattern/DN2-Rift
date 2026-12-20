"""Audit (report 51, 2026-12-20): SILT's controls that 0.62-t8 marks "--" (silt.machines.inert_masks), at each MODE: the
live model's render of one note with the control at every option (five values for a knob), the largest sample difference
from the first. Model only.    PYTHONPATH=src python3 scripts/audit_silt_inert_mode.py   (from a worktree's root)"""
import sys, hashlib; sys.path.insert(0,"src")
import numpy as np
from dnfw.silt import live as LV, bench as SB
def render(**kw):
    v=LV.SlotVoice(1); kn=SB.panel_knobs(**kw); h=hashlib.sha1(); pk=0.0; outs=[]
    for b in range(24+90+60):
        o=v.dsp_block(kn,b==0,60.0,100,b==24+90); outs.append(np.array(o,copy=True)); pk=max(pk,float(np.max(np.abs(o))))
    return np.concatenate([x.ravel() for x in outs]), pk
for mat,gest,ctl in (("SILT","BOW","DIST"),("SILT","BOW","QUAL"),("SKIN","BOW","POS"),("FLUID","BOW","POS")):
    for mode in LV.CHOICES["MODE"]:
        vals = range(len(LV.CHOICES[ctl])) if ctl in LV.CHOICES else (0,31,64,97,127)
        rs=[render(MAT=mat,GEST=gest,MODE=mode,**{ctl:v}) for v in vals]
        d=max(float(np.max(np.abs(r[0]-rs[0][0]))) for r in rs)
        print(f"MAT {mat:5s} GEST {gest} MODE {mode:6s}: {ctl} over {list(vals)}: largest difference from the first {d:.6f} (peak {rs[0][1]:.4f}) -> {'the same bit for bit' if d==0 else 'CHANGES THE SOUND'}", flush=True)
