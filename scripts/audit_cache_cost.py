"""The Stability Auditor (report 88): what a walk voice asks of the data cache a block (F154: the owner's unit reads a ringing
SILT voice at 56K to 61K where the runner's clocks say 17K and 25K, and a FASCIA voice at 12K as the runner).

Reads traces of the runner's lsoak step made in a scratch tree with `data/r88_harness.diff` (AUD_MEMCLK=1 AUD_CSIM=1
AUD_MEMW=l2,ddr,ddrmiss,l2miss): every read of the clock in a block is logged with the instructions, the L2 and DDR accesses,
and the misses of a modelled data cache (AUD_CS_SETS x AUD_CS_WAYS lines of 2^AUD_CS_SHIFT bytes, 128 x 2 x 64 = 16 KB by
default, cold at our entry). The model is the auditor's, not the unit's: see the report for what is known of the cache.

CAUTION: "the voice" here is the longest stretch between two clock reads, which is wrong for a machine whose passes read the
clock themselves (SILT). Use audit_cache_geom.py for a slot's own figures; this tool's "walk" columns are right.

    audit_cache_cost.py voice TRACE.json --track 4 [--from 44 --to 58]     # the slot's own stretch (between the two clock reads around it)
    audit_cache_cost.py fit   --k 1.28 --unit 58000 TRACE.json --track 4   # the price of a DDR miss that makes the unit's figure
"""
from __future__ import annotations

import argparse
import json
import statistics as st

F = ("pc", "instr", "l2", "ddr", "l2miss", "ddrmiss", "l2lines", "ddrlines", "evict")


def stretches(blk: dict) -> list[dict]:
    """every stretch between two clock reads of a block: the deltas, and the cost words that changed are not known here, so the
    caller picks the stretch by its size"""
    out = []
    ck = blk.get("clk") or []
    for a, b in zip(ck, ck[1:]):
        d = {F[i - 1]: b[i] - a[i] for i in range(2, len(F) + 1)}
        d["pc0"], d["pc1"] = a[1], b[1]
        out.append(d)
    return out


def voice(tr: dict, track: int, a: int, z: int) -> list[dict]:
    rows = []
    for i in range(a, min(z, len(tr["blocks"]))):
        blk = tr["blocks"][i]
        ss = stretches(blk)
        if not ss:
            continue
        big = max(ss, key=lambda d: d["instr"])
        ck = blk["clk"]
        tot = {F[j - 1]: ck[-1][j] - ck[0][j] for j in range(2, len(F) + 1)}
        rows.append({"block": i, "cost": blk["cost"][track], "voice": big, "walk": tot, "reads": len(ck)})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("voice", "fit"))
    ap.add_argument("trace")
    ap.add_argument("--track", type=int, default=4)
    ap.add_argument("--from", dest="a", type=int, default=44)
    ap.add_argument("--to", dest="z", type=int, default=58)
    ap.add_argument("--k", type=float, default=1.28)
    ap.add_argument("--unit", type=float, default=58000.0)
    a = ap.parse_args()
    tr = json.loads(open(a.trace).read())
    if isinstance(tr.get("blocks"), dict):
        tr["blocks"] = [tr["blocks"][k] for k in sorted(tr["blocks"], key=int)]
    rows = voice(tr, a.track, a.a, a.z)
    if a.cmd == "voice":
        print("block cost | the voice's stretch: instr l2 ddr l2miss ddrmiss | the walk from our entry: instr l2 ddr l2miss ddrmiss l2lines ddrlines evict")
        for r in rows:
            v, w = r["voice"], r["walk"]
            print(f"{r['block']:4d} {r['cost']:6d} | {v['instr']:6d} {v['l2']:5d} {v['ddr']:5d} {v['l2miss']:4d} {v['ddrmiss']:4d} | "
                  f"{w['instr']:6d} {w['l2']:5d} {w['ddr']:5d} {w['l2miss']:4d} {w['ddrmiss']:4d} {w['l2lines']:4d} {w['ddrlines']:4d} {w['evict']:4d}")
    med = lambda k: st.median(r["voice"][k] for r in rows)                      # noqa: E731
    i_, l2, dd, m2_, md = (med(k) for k in ("instr", "l2", "ddr", "l2miss", "ddrmiss"))
    print(f"median of {len(rows)} blocks, the voice: instr {i_:.0f}  l2 {l2:.0f}  ddr {dd:.0f}  l2miss {m2_:.0f}  ddrmiss {md:.0f}")
    print(f"  K x instr = {a.k * i_:,.0f};  dlall's clock = {a.k * (i_ + 0.95 * (4 * l2 + 10 * dd)):,.0f}")
    if a.cmd == "fit" and md:
        left = a.unit - a.k * i_
        print(f"  the unit {a.unit:,.0f}: {left:,.0f} over K x instr = {left / md:,.1f} a DDR miss ({left / a.k / md:,.1f} x K), "
              f"or {left / dd:,.1f} a DDR access, or {left / (md + m2_):,.1f} a miss of either memory")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
