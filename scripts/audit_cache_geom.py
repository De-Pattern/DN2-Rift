"""The Stability Auditor (report 88, F154): one block's L2 and DDR accesses (a trace made with AUD_CS_DUMP=BLOCK in a scratch
tree carrying `data/r88_harness.diff`) played through data caches of several shapes, cold at our entry, and split by walk slot.

    audit_cache_geom.py TRACE.json BLOCK [--k 1.28] [--unit TRACK=UNITS ...]

For each shape: every slot's instructions, DDR accesses, DDR lines touched and DDR misses; with --unit (the owner's FUNC
line for that track's voice), the price of a DDR miss that makes it. The shapes are guesses at the unit's cache, none is known.
"""
from __future__ import annotations

import argparse
import json

SHAPES = (("16 KB, 2 ways, 64-byte lines", 128, 2, 6), ("16 KB, 2 ways, 32-byte lines", 256, 2, 5), ("16 KB, 1 way, 64", 256, 1, 6),
          ("16 KB, 4 ways, 64", 64, 4, 6), ("128 KB, 2 ways, 64", 1024, 2, 6), ("no cache: every access", 0, 0, 2))


def slots(x: dict, k: float) -> dict:
    ck, cand = x["clk"], {}
    for t, c in enumerate(x["cost"]):
        if c < 2000:
            continue
        cand[t] = [(i, j) for i in range(len(ck)) for j in range(i + 1, len(ck)) if abs(int(k * ck[j][2]) - int(k * ck[i][2]) - c) <= 2]
    out, used = {}, []
    for t in sorted(cand, key=lambda t_: len(cand[t_])):            # the slots with one candidate first; no two overlap
        for i, j in cand[t]:
            if all(j <= a or i >= b for a, b in used):
                out[t] = (i, j)
                used.append((i, j))
                break
    return out


def play(addr: list, sets: int, ways: int, shift: int, ddr_only: bool = False) -> list:
    """-> for every access, 1 a miss / 0 a hit"""
    res, st = [], {}
    for _ix, a in addr:
        if not sets:
            res.append(1)
            continue
        if ddr_only and a < 0x80000000:
            res.append(0)
            continue
        ln = a >> shift
        ws = st.setdefault(ln % sets, [])
        if ln in ws:
            ws.remove(ln)
            ws.append(ln)
            res.append(0)
            continue
        ws.append(ln)
        if len(ws) > ways:
            ws.pop(0)
        res.append(1)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("trace")
    ap.add_argument("block", type=int)
    ap.add_argument("--k", type=float, default=1.28)
    ap.add_argument("--unit", action="append", default=[], help="TRACK=UNITS: the unit's FUNC figure for that track's voice")
    ap.add_argument("--ddr-only", action="store_true", help="L2 is not behind the cache")
    ap.add_argument("--json")
    a = ap.parse_args()
    unit = {int(u.split("=")[0]): float(u.split("=")[1]) for u in a.unit}
    x = json.loads(open(a.trace).read())["blocks"][a.block]
    addr, ck = x["addr"], x["clk"]
    sl = slots(x, a.k)
    res = {}
    for name, sets, ways, shift in SHAPES:
        miss = play(addr, sets, ways, shift, a.ddr_only)
        rows = {}
        for t, (i, j) in sorted(sl.items()):
            mine = [(ad, m) for (ix, ad), m in zip(addr, miss) if i < ix <= j]
            d = [(ad, m) for ad, m in mine if ad >= 0x80000000]
            l2 = [(ad, m) for ad, m in mine if ad < 0x80000000]
            r = {"kind": x["kinds"].get(str(t)), "cost": x["cost"][t], "instr": ck[j][2] - ck[i][2], "l2": len(l2), "ddr": len(d),
                 "ddr_lines": len({ad >> 6 for ad, _ in d}), "ddr_miss": sum(m for _, m in d), "l2_miss": sum(m for _, m in l2)}
            if t in unit and r["ddr_miss"]:
                r["miss_price"] = round((unit[t] - a.k * r["instr"]) / r["ddr_miss"], 1)
            rows[t] = r
        res[name] = rows
        print(name + (" (DDR only)" if a.ddr_only else ""))
        for t, r in rows.items():
            print(f"  {t:2d} {r['kind']:9s} cost {r['cost']:6d} instr {r['instr']:6d} l2 {r['l2']:4d} (miss {r['l2_miss']:3d}) ddr {r['ddr']:4d} lines {r['ddr_lines']:3d} "
                  f"miss {r['ddr_miss']:4d}" + (f"  -> {r['miss_price']} a DDR miss" if "miss_price" in r else ""))
    if a.json:
        open(a.json, "w").write(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
