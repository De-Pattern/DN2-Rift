"""Print a calibration run's summary (docs/calibration.md): the page's .json export.

    python3 scripts/cal_read.py rift-cal-<time>.json
"""
from __future__ import annotations

import json
import sys


def main(path: str) -> int:
    r = json.load(open(path))
    print(f"page {r.get('page')}  link {r.get('proto')}  periods/s {r.get('period_rate_hz')}  "
          f"audio {r.get('audio', {}).get('rate')} Hz  level {r.get('level')}")
    print(f"channels T1..T4: {r.get('chmap')}  stopped early: {r.get('stopped_early')}")
    print(f"{'scene':16s} {'T1':>8s} {'T2':>8s} {'T3':>8s} {'T4':>8s} {'load%':>6s} {'headroom':>9s} kills drops skips packets settled")
    for s in r["scenes"]:
        m = s["summary"]
        ps = [(q["limit"] + q["tail"]) * 8 / 7 for q in s["polls"] if "limit" in q and q["limit"]]
        if ps:
            print(f"  frame P from LIMIT + TAIL: {min(ps):,.0f} .. {max(ps):,.0f}  (report 27: is it inside 600,000..733,000?)")
        sm = m["slot_max"]
        print(f"{s['name']:16s} " + " ".join(f"{v:8d}" for v in sm[:4])
              + f" {m['load_max'] / 10:6.1f} {str(m['headroom_min']):>9s} {m['kills']!s:>5s} {m['drops']!s:>5s} {m['skips']:#06x}"
              + f" {m.get('packets', 0):7d} {s['start'].get('settle', {}).get('settled', '-')!s:>7s}")
        # (the Stability Auditor's F76: a scene with a kill holds a kill's bumped word, about 1.5 x what ran, not a cost;
        # F75: a FASCIA scene whose notes were dropped holds the slot's idle cost, not a voice)
        if m.get("kills"):
            print(f"{'':16s} ^ {m['kills']} kill(s): T1..T4's figures here are a cut voice's bumped word (~1.5 x what ran), not a cost")
        if m.get("drops") and s["name"].startswith(("cc_", "load_", "single_F", "poly_F", "vel_F", "retrig_F")):
            print(f"{'':16s} ^ {m['drops']} FASCIA note(s) dropped: no voice was measured in this scene")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
