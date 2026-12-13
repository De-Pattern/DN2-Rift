"""Audit of contour.live.RESCUE_RANGE (stab/v0.58 b6f663c), in the Python model only (the DSP equals it bit for bit by
the runner's `contour` step): which notes does the new rule rescue that v0.35's did not, and were they sounding when
it took them? For each panel a note is run twice (RESCUE_RANGE on and off); a row is printed when the two differ.

    PYTHONPATH=src python3 scripts/audit_rescue_range.py [--blocks 160] [--json OUT.json] [--period]

--period tries a fix, in the model only: the new rule's count is one period of the slower phase (1 / min(ix, iy)
samples, at least 512) instead of 512.

"audible before": the old rule's output, peak to peak, over the 512 samples before the new rule's rescue, in dB re the
note's own peak to peak under the old rule. A rescue of a note that was within 40 dB of its peak is a change to a sounding note.
"""
import json, sys, itertools, pathlib
import numpy as np
sys.path.insert(0, "src")
from dnfw.contour import live as L, bench as B
args = sys.argv[1:]
NB = int(args[args.index("--blocks") + 1]) if "--blocks" in args else 160
OUT = args[args.index("--json") + 1] if "--json" in args else ""
PERIOD = "--period" in args      # try: the new rule counts stillness over one period of the slower phase (at least 512)
N0 = L.RESCUE_N


def run(kw, note, rr):
    L.RESCUE_RANGE = rr
    L.RESCUE_N = N0
    if rr and PERIOD:
        ix = float(L.note_hz(L.F(L.F(note) + L.F(L.F(L.F(kw.get("TUNE", 64)) - L.F(64.0)) * L.F(0.375))))) * float(L.DT)
        iy = ix * float(L.RATIOS[min(int(kw.get("RATIO", 40)) >> 3, 15)])
        L.RESCUE_N = L.F(max(512.0, 1.0 / min(ix, iy)))
    k = B.live_knobs(B.knobs_seen(B.knobs_words(B.panel_knobs(**kw))))
    v = L.Voice()
    out, at = [], None
    for b in range(NB):
        out.append(v.block(k, note, trig=(b == 0)))
        if at is None and v.rs:
            at = b
    return np.concatenate(out), at


rows = []
grid = itertools.product(range(0, 128, 16), (24.0, 36.0, 48.0, 57.0), (1, 3, 6, 20, 64), ((90, 90), (127, 127), (40, 40), (127, 20)), (0, 40))
n = 0
for surf, note, fdbk, (sx, sy), ratio in grid:
    kw = dict(SURF=surf, FDBK=fdbk, SIZX=sx, SIZY=sy, RATIO=ratio)
    old, at0 = run(kw, note, False)
    new, at1 = run(kw, note, True)
    n += 1
    if np.array_equal(old, new):
        continue
    pk = float(np.ptp(old)) or 1e-30           # peak to peak (a stopped voice holds a DC level: not sound)
    i = (at1 if at1 is not None else 0) * L.BLOCK
    before = float(np.ptp(old[max(0, i - 512):i + 1])) if i else 0.0
    db = 20 * np.log10(max(before, 1e-30) / pk)
    after_old = float(np.ptp(old[i:])); after_new = float(np.ptp(new[i:]))
    ro = float(np.sqrt(np.mean(np.square(old[i:], dtype=np.float64)))) or 1e-30
    rel = float(np.sqrt(np.mean(np.square((new[i:] - old[i:]).astype(np.float64))))) / ro   # the change after it, re the old rule's rms
    rows.append(dict(kw=kw, note=note, rescued_old=at0, rescued_new=at1, old_peak=pk, before_db=round(float(db), 1),
                     after_old=after_old, after_new=after_new, rel_change_after=round(rel, 3)))
    print(f"SURF {surf:3d} note {note:4.0f} FDBK {fdbk:2d} SIZ {sx},{sy} RATIO {ratio:2d}: rescue old {at0} new {at1}; old peak {pk:.4f}; "
          f"before the rescue {db:6.1f} dB re peak; after: old {after_old:.4f} new {after_new:.4f}", flush=True)
only = [r for r in rows if r["rescued_old"] is None and r["rescued_new"] is not None]
went_on = [r for r in only if r["after_old"] > 0.02]
print(f"{n} notes; {len(rows)} differ; {len(only)} are rescued by the new rule alone; {len(went_on)} of those went on sounding under "
      f"the old rule (over 0.02 peak to peak after the point where the new rule takes them)")
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(dict(notes=n, rows=rows), indent=1))
