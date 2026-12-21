"""Audit (report 53, 2026-12-21): the marked SILT cells on the DEFAULT panel with a long held note (test_silt_inert
renders 100 blocks, 0.13 s; FLUID's bubble events fire at 0.15 a second and up). For each marked cell: the first block
at which the marked control's values give different samples, and the largest difference. Model only.

    PYTHONPATH=src python3 -I scripts/audit_silt_inert_long.py [--blocks 3000] [--extra '{"DENS": 64}']   (from a worktree's root)
"""
import sys, json
sys.path.insert(0, "src")
import numpy as np
from dnfw.silt import live as LV, bench as SB, machines as S
a = sys.argv[1:]
NB = int(a[a.index("--blocks") + 1]) if "--blocks" in a else 3000
EXTRA = json.loads(a[a.index("--extra") + 1]) if "--extra" in a else {}
def render(panel):
    v = LV.SlotVoice(1); kn = SB.panel_knobs(**panel)
    return [np.array(v.dsp_block(kn, b == 0, 60.0, 100, b == NB - 100), copy=True).ravel() for b in range(NB)]
nm, ng = len(S.CHOICES["MAT"]), len(S.CHOICES["GEST"])
for i, m_ in enumerate(S.inert_masks()):
    md, rest = divmod(i, nm * ng); ma, ge = divmod(rest, ng)
    for j, c in enumerate(S.CONTROLS):
        if not m_ >> j & 1:
            continue
        vals = list(range(len(S.CHOICES[c]))) if c in S.CHOICES else [0, 64, 127]
        rs = [render({**EXTRA, "MODE": S.CHOICES["MODE"][md], "MAT": S.CHOICES["MAT"][ma], "GEST": S.CHOICES["GEST"][ge], c: v}) for v in vals]
        first = next((b for b in range(NB) if any((r[b] != rs[0][b]).any() for r in rs)), None)
        d = max(float(np.max(np.abs(np.concatenate(r) - np.concatenate(rs[0])))) for r in rs)
        pk = float(np.max(np.abs(np.concatenate(rs[0]))))
        print(f"MODE {S.CHOICES['MODE'][md]:6s} MAT {S.CHOICES['MAT'][ma]:5s} GEST {S.CHOICES['GEST'][ge]:6s} {c:4s} over {vals}, {NB} blocks held: "
              + ("the same bit for bit" if first is None else f"DIFFERS from block {first} ({first * 64 / 48000:.2f} s), largest {d:.4f}") + f" (peak {pk:.3f})", flush=True)
