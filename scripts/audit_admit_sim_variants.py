"""The auditor's variants of scripts/headroom_admit_sim.py (report 54): the same replay over the same LSOAK_TRACE,
with three of its assumptions made switchable, so their size can be read off. Host only; nothing of the firmware.

  --carry      a voice the budget counts as sounding, on a block today's guard left it out (SKIPMASK, not a strike):
               headroom_admit_sim prices it at 0 (b["run"]); here at the last cost it ran at. The budget's promise is
               that a sounding voice plays every block, so its cost belongs in the sum and in the block's end.
  --recorded   admission prices the strike at its machine's dearest strike so far (what the DSP can know at the trig:
               budget.md's record) instead of the cost the trace measured on that very block (an oracle). The block's
               end still takes the measured cost.
  --defer N    the steal as budget.md first wrote it: the victim runs N more blocks at its own cost under a fade, and
               the strike starts N blocks later (KEPT), so the fade and the strike never share a block. A strike that
               would fit once the voices already fading are gone waits for them and steals nobody else.
               (headroom_admit_sim's --fade N puts both on the same blocks.)
  --opp N      (the report's proposal) the sum counts the victim as gone at once (fade 0), and the victim still runs up
               to N more blocks under a fade on each block that, as it really ends, has the victim's cost under HARD;
               the first block without that room ends it with today's line from LASTS. fade_blocks_got: steals by the
               number of real fade blocks they got (0..N).
  --fade N     as headroom_admit_sim (the victim costs its full cost N more blocks, the strike starts at once).

Run from the tree that holds headroom_admit_sim.py (its guard_today is used as is):
    python3 audit_admit_sim_variants.py TRACE.json [--json OUT]
prints the grid: fade 0 / fade 1 / fade 2 / fade 8 / defer 1 / defer 2 / opp 2 / opp 4, each plain, +carry, +carry +recorded.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))] if xs else 0


def replay(tr: dict, fade: int = 0, defer: int = 0, carry: bool = False, recorded: bool = False,
           held_ok: bool = True, opp: int = 0) -> dict:
    P = tr["P"]
    blocks = tr["blocks"]
    for b in blocks:
        ran = [int(t) for t in b["kinds"] if not b["skipmask"] >> int(t) & 1]
        b["run"] = [b["cost"][t] if t in ran else 0 for t in range(16)]
    fixed_s = [b["end"] - b["entry"] - sum(b["run"]) for b in blocks if b["end"] < 0x80000000]
    FIXED = pct(fixed_s, 0.95)
    quiet = pct([c for b in blocks for c in b["run"] if c], 0.05)
    held, released, gone = {}, set(), {}
    out = {"strikes": 0, "sounded": 0, "refused": 0, "stolen": 0, "stolen_held": 0, "over_line": 0, "carried": 0}
    oppf: dict[int, list[int]] = {}                 # --opp: victim -> [fade blocks left, blocks it got, its cost]
    got = [0] * (opp + 1)                           # --opp: steals by the number of real fade blocks they got
    worst_strike: dict[str, int] = {}
    sounded_left: set[int] = set()
    lastran = [0] * 16                              # --carry: the last cost each slot ran at
    wait: dict[int, list[int]] = {}                 # --defer: track -> [blocks left, the strike's own cost]
    LINE = tr["line"]
    worst_end = 0
    for i, b in enumerate(blocks):
        nxt = blocks[i + 1] if i + 1 < len(blocks) else b
        HARD = P - b["tail"] - P // 16
        room = HARD - b["entry"] - FIXED
        kinds = b["kinds"]
        struck_now = {t for t, k in b["struck"]}

        def cost_of(t):
            c = b["run"][t] if t not in sounded_left else max(b["cost"][t], quiet)
            if carry and c == 0 and t in held and t not in gone and str(t) in kinds and t not in struck_now:
                c = lastran[t]                      # left out today, sounding in the budget's world
            if t in wait:
                return min(quiet, c) if c else 0    # its strike has not started
            if t in gone:
                return c if gone[t] > 0 else min(quiet, c)
            return c
        for t in b["offs"]:
            if t in held:
                released.add(t)
        extra = 0
        for t in [u for u in wait if wait[u][0] == 0]:          # a deferred strike starts here
            extra += wait[t][1] - b["run"][t]          # the strike's block instead of the trace's ringing one
            del wait[t]
        for t, kind in b["struck"]:
            if kind == "stock" or str(t) not in kinds:
                continue
            out["strikes"] += 1
            left = bool((b["skipmask"] | nxt["skipmask"]) >> t & 1)
            meas = max(b["run"][t], worst_strike.get(kind, 0)) if left else b["run"][t]
            own = max(meas, worst_strike.get(kind, 0)) if recorded else meas
            if not left:
                worst_strike[kind] = max(worst_strike.get(kind, 0), b["run"][t])
            others = sum(cost_of(u) for u in range(16) if u != t)
            need = others + own - room
            victims = []
            late = False
            if need > 0 and defer:                  # the voices already fading are gone when a deferred strike starts
                need -= sum(cost_of(u) - min(quiet, cost_of(u)) for u in gone if u != t and gone[u] > 0)
                late = True
            if need > 0:
                order = sorted((u for u in held if u != t and u not in gone and u not in wait),
                               key=lambda u: (u not in released, held[u]))
                if not held_ok:
                    order = [u for u in order if u in released]
                freed = 0
                for u in order:
                    if freed >= need:
                        break
                    victims.append(u)
                    freed += cost_of(u) - (quiet if (fade == 0 or defer) else 0)
                if freed < need:
                    victims = []
            if need > 0 and not victims:
                out["refused"] += 1
                gone[t] = 0
                held.pop(t, None)
                released.discard(t)
                continue
            for u in victims:
                out["stolen"] += 1
                out["stolen_held"] += u not in released
                gone[u] = defer or fade
                if opp:
                    oppf[u] = [opp, 0, cost_of(u) if cost_of(u) > quiet else lastran[u]]
                held.pop(u, None)
                released.discard(u)
            out["sounded"] += 1
            if late:
                wait[t] = [defer, meas]
                extra -= b["run"][t] - min(quiet, b["run"][t] or quiet)     # not this block
            else:
                extra += meas - b["run"][t]
            if left:
                sounded_left.add(t)
            gone.pop(t, None)
            held[t] = i
            released.discard(t)
        delta = 0
        for t in range(16):
            c = cost_of(t)
            if carry and c and b["run"][t] == 0 and t not in sounded_left:
                out["carried"] += 1
            delta += c - b["run"][t]
        end = b["end"] + delta + extra
        for u in sorted(oppf):                      # --opp: a stolen voice runs one more block under its fade only
            f = oppf[u]                             # if this block, as it really ends, still has its cost under HARD
            if u in held or end + f[2] > HARD:      # (struck again, or no room: the line from LASTS, as today)
                got[f[1]] += 1
                del oppf[u]
                continue
            end += f[2]
            f[0] -= 1
            f[1] += 1
            if f[0] == 0:
                got[f[1]] += 1
                del oppf[u]
        worst_end = max(worst_end, end)
        out["over_line"] += end >= LINE
        for t in range(16):
            if b["run"][t]:
                lastran[t] = b["run"][t]
        for u in list(gone):
            if gone[u] > 0:
                gone[u] -= 1
        for u in wait:
            wait[u][0] -= 1
    out["worst_end"] = worst_end
    if opp:
        out["fade_blocks_got"] = got
    out["FIXED"], out["QUIET"] = FIXED, quiet
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("trace")
    ap.add_argument("--json")
    a = ap.parse_args()
    tr = json.loads(pathlib.Path(a.trace).read_text())
    sys.path.insert(0, str(pathlib.Path.cwd() / "scripts"))
    rows = {}
    try:
        import headroom_admit_sim as H              # noqa: PLC0415
        rows["today's guard"] = H.guard_today(tr)
        t2 = json.loads(pathlib.Path(a.trace).read_text())
        for i, b in enumerate(t2["blocks"]):
            b["i"] = i
        rows["theirs: fade 0 +held"] = H.replay(t2, 0, 0, True)
    except ImportError:
        pass
    for name, kw in (("fade 0", {}), ("fade 1", {"fade": 1}), ("fade 2", {"fade": 2}), ("fade 8", {"fade": 8}),
                     ("defer 1", {"defer": 1}), ("defer 2", {"defer": 2}), ("opp 2", {"opp": 2}), ("opp 4", {"opp": 4})):
        for tag, kw2 in (("", {}), (" +carry", {"carry": True}), (" +carry +recorded", {"carry": True, "recorded": True})):
            rows[name + tag] = replay(json.loads(pathlib.Path(a.trace).read_text()), **kw, **kw2)
    print(f"trace: {len(tr['blocks'])} blocks, K {tr['K']}, seed {tr['seed']}, gmode {tr['gmode']}, line {tr['line']}")
    for k, r in rows.items():
        print(f"  {k:28s} " + ", ".join(f"{m} {v}" for m, v in r.items() if m not in ("blocks", "FIXED", "QUIET")))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rows, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
