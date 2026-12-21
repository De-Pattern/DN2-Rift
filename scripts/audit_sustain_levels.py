"""The Stability Auditor, report 55: how loud is a voice when stage 2's sum ends it?

HEADROOM 1-F's replay (scripts/headroom_admit_sim.py, `--sustain`) counts the voices the every-block sum would end
(72 in the busy bar) but not what a player would hear of it. This runs the build session's own replay, unchanged but
for a log line at each steal, over a trace that also holds each track's output peak a block (the scratch runner's
"peaks": {block: {track: peak}}, added in the auditor's worktree only), and says for every voice ended:

- when: blocks since its strike, released or held;
- how loud: its slot's output peak on the block before, against that note's own loudest block (dB);
- and the same for today's guard on the same trace: each run of blocks a sounding voice is left out (SKIPMASK), by the
  level it had when the run began (today's thinning: the Q-R-13 fades), and the notes whose strike was left out.

A trace taken with GUARD OFF (LSOAK_GMODE=2) holds every voice's real cost and level on every block (nothing is left
out, so nothing stalls and `carry` has nothing to guess); a SAFE trace holds what today's guard did. Host only.

    python3 scripts/audit_sustain_levels.py TRACE.json --sim PATH/headroom_admit_sim.py [--json OUT] [--first N]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import statistics


def load_replay(sim_path: str):
    src = pathlib.Path(sim_path).read_text()
    a = "            for u in victims:\n                out[\"stolen\"] += 1\n"
    b = "                end -= cost_of(u) - quiet\n"
    assert src.count(a) == 1 and src.count(b) == 1, "headroom_admit_sim.py changed: read it again"
    src = src.replace(a, a + "                AUDIT_LOG.append((i, u, 'strike', u in released, held[u], cost_of(u)))\n")
    src = src.replace(b, "                AUDIT_LOG.append((i, u, 'sustain', u in released, held[u], cost_of(u)))\n" + b)
    ns = {"AUDIT_LOG": [], "__name__": "sim"}
    exec(compile(src, sim_path, "exec"), ns)
    return ns


def db(x: float, ref: float) -> float:
    return 20 * math.log10(max(x, 1e-9) / max(ref, 1e-9))


def bands(xs):
    e = (-6, -12, -20, -40, -60)
    out = {f"> {e[0]} dB": sum(1 for x in xs if x > e[0])}
    for hi, lo in zip(e, e[1:]):
        out[f"{hi} to {lo}"] = sum(1 for x in xs if lo < x <= hi)
    out[f"<= {e[-1]}"] = sum(1 for x in xs if x <= e[-1])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--sim", required=True)
    ap.add_argument("--first", type=int, default=0, help="only the first N blocks")
    ap.add_argument("--no-held", action="store_true")
    ap.add_argument("--unit-from-free", action="store_true", help="a frame-free trace put on the unit's TAIL and ENTRY")
    ap.add_argument("--entry", type=int, default=0, help="with --unit-from-free: one ENTRY on every block")
    ap.add_argument("--json")
    a = ap.parse_args()
    tr = json.loads(pathlib.Path(a.trace).read_text())
    if a.first:
        tr["blocks"] = tr["blocks"][:a.first]
    blocks = tr["blocks"]
    if a.unit_from_free:
        # a trace taken with the frame free (no LSOAK_UNIT: ENTRY 0, no TAIL, so the guard leaves nothing out and every
        # voice's cost and level is its real one on every block) put on the unit's figures as lsoak's LSOAK_UNIT draws
        # them (TAIL 348,000; ENTRY a chunk from its own stream, seed + 7919): what the frame would have to hold
        import random
        assert not any(b["skipmask"] for b in blocks), "the free trace left a voice out"
        erng = random.Random(tr["seed"] + 7919)
        ent = []
        for c0 in range(0, len(blocks) + 250, 250):
            e_c = erng.choice((120_000, 150_000, 170_000, 185_000))
            ent += [215_000 if erng.random() < 0.02 else e_c for _ in range(250)]
        if a.entry:
            ent = [a.entry] * len(ent)
        for i, b in enumerate(blocks):
            b["entry"], b["tail"], b["end"] = ent[i], 348_000, b["end"] + ent[i]
        tr["line"] = tr["P"] - 348_000
        over = sum(1 for b in blocks if b["end"] >= tr["line"])
        hard = sum(1 for b in blocks if b["end"] >= tr["line"] - tr["P"] // 16)
        print(f"every voice run on every block, the unit's figures: {over} of {len(blocks)} blocks would end past the line, "
              f"{hard} past HARD; ENTRY {sorted(set(ent[:len(blocks)]))}")
    for i, b in enumerate(blocks):
        b["i"] = i
    peaks = {int(k): {int(t): v for t, v in d.items()} for k, d in tr.get("peaks", {}).items()}
    pk = lambda i, t: peaks.get(i, {}).get(t, 0.0)                                   # noqa: E731

    # each RIFT note of the trace: (track, start block, end block = the track's next strike or the trace's end)
    notes = {}
    last = {}
    for i, b in enumerate(blocks):
        for t, kind in b["struck"]:
            if kind == "stock" or str(t) not in b["kinds"]:
                continue
            if t in last:
                notes[(t, last[t])] = i
            last[t] = i
    for t, s in last.items():
        notes[(t, s)] = len(blocks)
    note_max = {k: max([pk(i, k[0]) for i in range(k[1], e)] or [0.0]) for k, e in notes.items()}

    def note_of(t, i):
        s = max((s for (tt, s) in notes if tt == t and s <= i), default=None)
        return None if s is None else (t, s)

    ns = load_replay(a.sim)
    res = {"trace": {"blocks": len(blocks), "gmode": tr.get("gmode"), "K": tr.get("K"), "P": tr["P"], "line": tr["line"],
                     "notes": len(notes)}}
    for name, sustain in (("budget + held", False), ("budget + held, the sum on every block", True)):
        ns["AUDIT_LOG"].clear()
        r = ns["replay"](json.loads(json.dumps(tr)), 0, 0, not a.no_held, True, False, sustain)
        rows = []
        for i, u, why, rel, since, cost in ns["AUDIT_LOG"]:
            n = note_of(u, i)
            ref = note_max.get(n, 0.0)
            lvl = max(pk(i - 1, u), pk(i, u))
            rows.append({"block": i, "track": u, "kind": blocks[i]["kinds"].get(str(u)), "why": why, "released": rel,
                         "age": i - since, "cost": cost, "level_db": round(db(lvl, ref), 1), "peak": lvl, "note_max": ref,
                         "blocks_left": (notes.get(n, i) - i) if n else 0})
        res[name] = {"counts": {k: v for k, v in r.items() if k != "blocks"}, "steals": rows}
        print(f"\n{name}: " + ", ".join(f"{k} {v}" for k, v in r.items() if k != "blocks"))
        for why in ("strike", "sustain"):
            xs = [x for x in rows if x["why"] == why]
            if not xs:
                continue
            lv = [x["level_db"] for x in xs if x["note_max"] > 1e-6]
            print(f"  ended at a {why}: {len(xs)} (released {sum(x['released'] for x in xs)}); age median "
                  f"{statistics.median(x['age'] for x in xs):.0f} blocks; silent notes {len(xs) - len(lv)}; level against "
                  f"the note's loudest block: {bands(lv)}")
            by = {}
            for x in xs:
                by.setdefault(x["kind"], []).append(x["level_db"])
            print("    by machine (count, median dB): " + ", ".join(f"{k} {len(v)} {statistics.median(v):.0f}" for k, v in sorted(by.items())))
            print(f"    blocks the note had left before its track's next strike: median "
                  f"{statistics.median(x['blocks_left'] for x in xs):.0f}")

    # today's guard on the same trace: runs of blocks a sounding voice is left out, and strikes left out
    runs, left_notes = [], 0
    for (t, s), e in notes.items():
        nxt = blocks[min(s + 1, len(blocks) - 1)]
        left_notes += bool((blocks[s]["skipmask"] | nxt["skipmask"]) >> t & 1)
        i = s
        while i < e:
            if blocks[i]["skipmask"] >> t & 1:
                j = i
                while j < e and blocks[j]["skipmask"] >> t & 1:
                    j += 1
                lvl = pk(i - 1, t) if i > s else 0.0
                runs.append({"track": t, "kind": blocks[i]["kinds"].get(str(t)), "block": i, "len": j - i,
                             "level_db": round(db(lvl, note_max[(t, s)]), 1), "at_strike": i == s,
                             "audible": note_max[(t, s)] > 1e-6})
                i = j
            else:
                i += 1
    aud = [x for x in runs if x["audible"] and not x["at_strike"]]
    res["today"] = {"voice_blocks_left_out": sum(x["len"] for x in runs), "runs": len(runs), "strikes_left_out": left_notes,
                    "silent_notes": sum(1 for v in note_max.values() if v <= 1e-6), "runs_detail": runs}
    print(f"\ntoday's guard on this trace (gmode {tr.get('gmode')}): {sum(x['len'] for x in runs)} voice-blocks left out in "
          f"{len(runs)} runs (median length {statistics.median([x['len'] for x in runs] or [0]):.0f}, longest "
          f"{max([x['len'] for x in runs] or [0])}); strikes left out {left_notes} of {len(notes)}; notes never heard "
          f"{res['today']['silent_notes']}")
    print(f"  a sounding voice's run began at level (against the note's loudest block): {bands([x['level_db'] for x in aud])}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
