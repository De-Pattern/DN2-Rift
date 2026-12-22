"""HEADROOM 1-F (docs/roadmap/headroom/README.md): the fixed budget's admission replayed on the host, over a trace of the
runner's long soak (sharc_waverider_m5.py lsoak with LSOAK_TRACE=FILE), against what today's guard did on the same blocks.

The trace holds, per block as it ended: ENTRY (the stock's work before ours), our voices' end, TAIL, each track's walk cost
(the cost words the guard measures, fascia.program layout().cost), SKIPMASK (the slots the guard left out), KILLS, and the
tracks struck that block with their machines (docs/stability/budget.md is the design replayed).

The model, stated so it can be argued with:
- a block's end: the trace's own end, moved by what the policy changed (a voice it refused or stole costs QUIET; a
  strike today's guard left out but the budget sounds costs its machine's dearest strike so far, budget.md item 1).
  Admission itself reckons with FIXED (the walk's own overhead and the stock's work inside our span), measured from the
  trace as end - ENTRY - sum(cost), its 95th percentile.
- a track's cost on a block is what the trace measured there; a voice the budget would not have struck (refused) or
  would have stolen costs QUIET from then on (its walk still runs, as a quiet slot's: the trace's own quiet floor).
- admission at a RIFT strike (budget.md, Stage 1 revised): the strike's own cost (the trace's cost on that block) plus
  every other track's last cost must fit HARD - ENTRY - FIXED (HARD = P - TAIL - P/16), ENTRY this block's own. If not,
  victims free room: released voices first, oldest first, then held ones (the owner's D1, 2026-12-19: yes), never the
  strike's own track; steal only if the strike then fits (F24), as few as needed; otherwise the strike is refused.
- a stolen voice's fade: --fade N blocks during which it still costs its last cost (0: frees at once; today's steal is
  0: guard.fade_lasts ends it with a one-block line from its last sample, report 54).
- a refused trig leaves the track's earlier note sounding at its last cost (report 54 note 3; v1 ended it for free).
- carry (default, report 54 note 1): a voice the budget keeps sounding costs, on a block today's guard left it out,
  the last cost it ran at (the budget promises it plays every block). --no-carry: v1's 0.
- --recorded (report 54 note 2): every strike priced at its machine's dearest strike so far.

Counts per policy: RIFT strikes intended, sounded, refused, voices stolen, blocks predicted past HARD. Today's guard on
the same blocks: strikes left out (SKIPMASK's bit on the strike's block or the next), KILLS, blocks past the line.

What it cannot say: a refused strike changes the blocks after it (the voice the trace measured never existed); the
replay takes the trace's costs as they were and only removes what the policy refuses or steals. Read it as a bound on
the order of what admission changes, not a measurement; the runner's own BUDGET scene is the measurement.

Usage: headroom_admit_sim.py TRACE.json [--fade 8] [--margin 0] [--no-held] [--json OUT]"""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))] if xs else 0


def replay(tr: dict, fade: int, margin: int, held_ok: bool, carry: bool = True, recorded: bool = False,
           sustain: bool = False) -> dict:
    P = tr["P"]
    blocks = tr["blocks"]
    for b in blocks:                                # a slot's cost word is its LAST cost: only the RIFT tracks that ran
        ran = [int(t) for t in b["kinds"] if not b["skipmask"] >> int(t) & 1]
        b["run"] = [b["cost"][t] if t in ran else 0 for t in range(16)]
    fixed_s = [b["end"] - b["entry"] - sum(b["run"]) for b in blocks if b["end"] < 0x80000000]
    FIXED = pct(fixed_s, 0.95)
    quiet = pct([c for b in blocks for c in b["run"] if c], 0.05)          # the trace's quiet floor (a quiet slot's walk)
    held = {}                                       # track -> the block its note began (sounding, held or released)
    released = set()
    gone = {}                                       # track -> blocks of fade left (stolen or refused: costs QUIET after)
    out = {"strikes": 0, "sounded": 0, "refused": 0, "stolen": 0, "stolen_held": 0, "over_line": 0, "blocks": len(blocks),
           "FIXED": FIXED, "QUIET": quiet}
    worst_end = 0
    worst_strike = {}                               # machine -> its dearest strike seen so far (budget.md, item 1)
    extra = {}
    last_ran = {}
    kept_old = {}                                   # track -> the cost its earlier note keeps after a refused trig
    sounded_left = set()                            # voices the budget sounds that today's guard left out (their cost: the last word)
    LINE = tr["line"]
    for i, b in enumerate(blocks):
        nxt = blocks[i + 1] if i + 1 < len(blocks) else b
        HARD = P - b["tail"] - P // 16 - margin
        room = HARD - b["entry"] - FIXED
        kinds = b["kinds"]

        for t in range(16):
            if b["run"][t]:
                last_ran[t] = b["run"][t]

        def cost_of(t):
            if t in kept_old and t not in gone:
                return kept_old[t]
            c = b["run"][t] if t not in sounded_left else max(b["cost"][t], quiet)   # a voice the budget kept, today's left out
            if carry and not c and t in held and t not in gone:   # (report 54, note 1) sounding under the budget: it plays
                c = last_ran.get(t, 0)                            # every block, at the last cost it ran at
            if t in gone:
                return c if gone[t] > 0 else min(quiet, c)
            return c
        for t in b["offs"]:
            if t in held:
                released.add(t)
        for t, kind in b["struck"]:
            if kind == "stock" or str(t) not in kinds:
                continue
            out["strikes"] += 1
            left = bool((b["skipmask"] | nxt["skipmask"]) >> t & 1)  # today's guard left it out: its cost here is not a strike's
            own = max(b["run"][t], worst_strike.get(kind, 0)) if (left or recorded) else b["run"][t]
            if not left:
                worst_strike[kind] = max(worst_strike.get(kind, 0), b["run"][t])
            out["unmeasured"] = out.get("unmeasured", 0) + left
            others = sum(cost_of(u) for u in range(16) if u != t)
            need = others + own - room
            victims = []
            if need > 0:
                order = sorted((u for u in held if u != t and u not in gone), key=lambda u: (u not in released, held[u]))
                if not held_ok:
                    order = [u for u in order if u in released]
                freed = 0
                for u in order:
                    if freed >= need:
                        break
                    victims.append(u)
                    freed += cost_of(u) - (quiet if fade == 0 else 0)
                if freed < need:
                    victims = []
            if need > 0 and not victims:
                out["refused"] += 1
                if t in held and t not in gone and last_ran.get(t):   # (report 54, note 3) a refused trig leaves the
                    kept_old[t] = last_ran[t]                         # track's earlier note sounding, at its last cost
                else:
                    gone[t] = 0
                    held.pop(t, None)
                    released.discard(t)
                continue
            kept_old.pop(t, None)
            for u in victims:
                out["stolen"] += 1
                out["stolen_held"] += u not in released
                gone[u] = fade
                kept_old.pop(u, None)
                held.pop(u, None)
                released.discard(u)
            out["sounded"] += 1
            extra["now"] = extra.get("now", 0) + own - b["run"][t]
            if left:
                sounded_left.add(t)
            gone.pop(t, None)
            held[t] = b.get("i", 0)
            released.discard(t)
        end = b["end"] + sum(cost_of(t) - b["run"][t] for t in range(16)) + extra.pop("now", 0)
        if sustain and end >= P - b["tail"] - P // 16 - margin:
            # (2026-12-21, the pattern traces) the sum held on every block, not only the strike's: past HARD, the oldest
            # voices go (released first, then held if allowed) until the block's end is under it again
            order = sorted((u for u in held if u not in gone and cost_of(u) > quiet),
                           key=lambda u: (u not in released, held[u]))
            if not held_ok:
                order = [u for u in order if u in released]
            for u in order:
                if end < P - b["tail"] - P // 16 - margin:
                    break
                end -= cost_of(u) - quiet
                out["stolen_sustain"] = out.get("stolen_sustain", 0) + 1
                gone[u] = 0
                kept_old.pop(u, None)
                held.pop(u, None)
                released.discard(u)
        out["carried"] = out.get("carried", 0) + (end >= LINE and b["end"] + extra.get("now", 0) < LINE)
        worst_end = max(worst_end, end)
        out["over_line"] += end >= LINE
        for u in list(gone):
            if gone[u] > 0:
                gone[u] -= 1
    out["worst_end"] = worst_end
    return out


def guard_today(tr: dict) -> dict:
    P = tr["P"]
    blocks = tr["blocks"]
    left_out = strikes = 0
    for i, b in enumerate(blocks):
        nxt = blocks[i + 1] if i + 1 < len(blocks) else b
        for t, kind in b["struck"]:
            if kind == "stock" or str(t) not in b["kinds"]:
                continue
            strikes += 1
            left_out += bool((b["skipmask"] | nxt["skipmask"]) >> t & 1)
    line = tr["line"]
    return {"strikes": strikes, "left_out": left_out, "kills": blocks[-1]["kills"] - blocks[0]["kills"],
            "over_line": sum(1 for b in blocks if line <= b["end"] < 0x80000000),
            "worst_end": max(b["end"] for b in blocks if b["end"] < 0x80000000)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("trace")
    ap.add_argument("--fade", type=int, default=8)
    ap.add_argument("--margin", type=int, default=0)
    ap.add_argument("--no-held", action="store_true")
    ap.add_argument("--no-carry", action="store_true", help="v1's pricing: a voice today's guard left out costs 0 (report 54, note 1)")
    ap.add_argument("--sustain", action="store_true", help="steal on any block past HARD, not only at a strike")
    ap.add_argument("--recorded", action="store_true", help="a strike priced at its machine's dearest so far (report 54, note 2)")
    ap.add_argument("--json")
    a = ap.parse_args()
    tr = json.loads(pathlib.Path(a.trace).read_text())
    for i, b in enumerate(tr["blocks"]):
        b["i"] = i
    today = guard_today(tr)
    rows = {"today's guard": today}
    for fade in sorted({0, a.fade}):
        for held_ok in ((False, True) if not a.no_held else (False,)):
            rows[f"budget fade {fade}{' +held' if held_ok else ''}"] = replay(tr, fade, a.margin, held_ok,
                                                                              not a.no_carry, a.recorded, a.sustain)
    ends = [b["end"] for b in tr["blocks"] if b["end"] < 0x80000000]
    print(f"trace: {len(tr['blocks'])} blocks, K {tr['K']}, seed {tr['seed']}, unit {tr['unit']}; ends median "
          f"{statistics.median(ends):.0f}, worst {max(ends)}; line {tr['line']}")
    for name, r in rows.items():
        print(f"  {name:28s} " + ", ".join(f"{k} {v}" for k, v in r.items() if k != "blocks"))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rows, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
