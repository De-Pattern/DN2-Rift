# Audit (2026-12-20, report 48): print a track's blocks from an audit_strikecut.py --dump 1 --json file: python3 scripts/audit_gap_show.py FILE TRACK B0 B1
import json, sys
# per block around the retrigger: peak, first and last sample, the step into the block; the guard's counters
f, t, b0, b1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
d = json.load(open(f)); outs = d["outs"][str(t)] if isinstance(d["outs"], dict) else d["outs"][t]
prev = 0.0
for b in range(b0, b1 + 1):
    o = outs[b] or [0.0] * 32
    pk = max(abs(x) for x in o); inside = max(abs(o[i] - o[i - 1]) for i in range(1, 32))
    pb = (outs[b - 1] or [0.0] * 32)[31] if b else 0.0
    sl = d["rows"][b]["slots"][t]; w = d["rows"][b]["words"]
    print(f"  b{b:3d} ran {'y' if outs[b] is not None else 'n'} peak {pk:.5f} first {o[0]:+.5f} last {o[31]:+.5f} step in {abs(o[0]-pb):.5f} inside {inside:.5f} | on {sl['on']} pend {sl['pend']} out {sl['out']} rest {sl['rest']} SKIPS {w['SKIPS']} KILLS {w['KILLS']} KEPT {w['KEPT']:04x} END {w['END']}")
