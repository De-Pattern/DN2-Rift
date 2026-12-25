"""The Stability Auditor (report 74): each machine's cost by age on a soak trace, for stage2.md's question 1.

stage2.md prices a slot struck on this block at its machine's STEADY cost and asks whether the next block can then run past
the line. This prints, from an LSOAK_TRACE file (the runner's step lsoak, LSOAK_UNIT=1), for each machine kind: the cost
words on the blocks it ran at age 0 (the strike block), 1, 2, 3, 4-7, 8-15 and 16 on (age: blocks since its strike), as
median / 95th percentile / highest, and how far the blocks after the strike stand over a steady figure:
  steady  = the median at age 8-15 (what a table entry measured on a ringing note would hold)
  over1   = the highest cost at age 1 less steady;  over1_95 the 95th percentile's
  over_any = the highest cost at any age from 1 on, less steady (a moving setting, a lock on alternate steps: F89)
Host only; nothing here touches firmware. Cost words are the guard's own (cycles at the trace's K).

    python3 scripts/audit_age_profile.py TRACE.json [--json OUT.json]
"""
import argparse, collections, json, pathlib, statistics
VOICE = 1500
BANDS = (("0", 0, 0), ("1", 1, 1), ("2", 2, 2), ("3", 3, 3), ("4-7", 4, 7), ("8-15", 8, 15), ("16+", 16, 10**9))


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))] if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--json")
    a = ap.parse_args()
    tr = json.loads(pathlib.Path(a.trace).read_text())
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    since = {}
    for b in tr["blocks"]:
        for t, k in b["struck"]:
            if str(t) in b["kinds"]:
                since[int(t)] = (0, k)
        for t, (age, k) in list(since.items()):
            if not b["skipmask"] >> t & 1 and b["cost"][t] > VOICE:
                by[k][age].append(b["cost"][t])
            since[t] = (age + 1, k)
    out = {}
    print(f"trace: K {tr['K']} gmode {tr['gmode']} unit {tr['unit']} blocks {len(tr['blocks'])}")
    print("kind | " + " | ".join(f"age {n}" for n, _, _ in BANDS) + " | steady | over1_95 | over1 | over_any (age)")
    for k in sorted(by):
        row, cells = {}, []
        for n, lo, hi in BANDS:
            xs = [c for ag, cs in by[k].items() if lo <= ag <= hi for c in cs]
            row[n] = None if not xs else {"n": len(xs), "median": int(statistics.median(xs)), "p95": pct(xs, 0.95), "max": max(xs)}
            cells.append("-" if not xs else f"{row[n]['median']:,} / {row[n]['p95']:,} / {row[n]['max']:,} (n {len(xs)})")
        st = (row["8-15"] or row["4-7"] or row["16+"] or {}).get("median")
        late = [(c, ag) for ag, cs in by[k].items() if ag >= 1 for c in cs]
        top = max(late) if late else None
        r1 = row["1"]
        row.update(steady=st, over1_95=None if not (r1 and st) else r1["p95"] - st, over1=None if not (r1 and st) else r1["max"] - st,
                   over_any=None if not (top and st) else top[0] - st, over_any_age=top and top[1])
        out[k] = row
        print(f"{k} | " + " | ".join(cells) + f" | {st} | {row['over1_95']} | {row['over1']} | {row['over_any']} ({row['over_any_age']})")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))


main()
