"""The Stability Auditor, report 56: what a machine's cost TARGET buys a busy pattern (host only).

The owner authorized FASCIA 2 (2026-12-21) with proposed bounds: a strike block <= 40,000 cycles, a held voice <=
12,000, a LIGHT path about half the held cost. This takes a frame-free trace (lsoak without LSOAK_UNIT: every voice's
real cost and output peak on every block; `audit_true_replay.py`'s input) and re-prices named machines at a bound:

    --set fascia=40000,12000      a FASCIA track costs min(trace, 40,000) on a block it strikes, min(trace, 12,000) after
    --scale strata=0.5            a machine's traced cost times a factor

and says, at each ENTRY (what stock's tracks and the frame's fixed part leave): what the voices ask against the room,
how many blocks fit with every voice running, how many voices of each machine alone would fit, and stage 2's admission
(audit_true_replay.replay: "+ held, the sum on every block", a same-block voice never a victim) over the re-priced
trace. A re-priced voice keeps the trace's level: the question is the room, not the sound.

It is a bound on the order of things: a target is a ceiling, so a real FASCIA 2 under it only does better; the other
machines are the trace's (their defaults, one pattern).

    python3 scripts/audit_what_if_room.py docs/audit/data/r55_tr_free_500.json --set fascia=40000,12000 [--json OUT]
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from audit_true_replay import replay  # noqa: E402

TAIL = 348_000
ENTRIES = (120_000, 150_000, 170_000, 185_000, 222_000)


def reprice(tr, sets, scales):
    out = copy.deepcopy(tr)
    for b in out["blocks"]:
        struck = {t for t, _ in b["struck"]}
        for t, kind in b["kinds"].items():
            t = int(t)
            c = b["cost"][t]
            if kind in sets and c > 1000:                   # a resting slot's walk stays as traced
                strike, held = sets[kind]
                c = min(c, strike if t in struck else held)
            if kind in scales:
                c = int(c * scales[kind])
            b["cost"][t] = c
    return out


def replay_wait(tr, ent, protect, fixed, wait):
    """Stage 2's admission with the every-block sum, and a trig that does not fit WAITING up to `wait` blocks
    (tried again each block at its strike cost) before it is refused. wait 0 is audit_true_replay's policy."""
    P, B = tr["P"], tr["blocks"]
    hard = P - TAIL - P // 16
    pk = {int(k): {int(t): v for t, v in d.items()} for k, d in tr["peaks"].items()}
    trigs = sorted({(t, i) for i, b in enumerate(B) for t, _ in b["struck"]})
    nxt = {}
    for t, i in trigs:
        later = [j for (u, j) in trigs if u == t and j > i]
        nxt[(t, i)] = min(later) if later else len(B)
    nmax = {k: max(pk.get(i, {}).get(k[0], 0.0) for i in range(k[1], e)) for k, e in nxt.items()}
    held = {}
    for b in B:
        st = {t for t, _ in b["struck"]}
        for t, kind in b["kinds"].items():
            if int(t) not in st and b["cost"][int(t)] > 1000:
                held.setdefault(kind, []).append(b["cost"][int(t)])
    held = {k: max(v) for k, v in held.items()}                                   # the worst block it rings at;     # a strike is priced at the larger of its
    snd, rel, pend = {}, set(), {}          # snd: track -> (trig block, start block); pend: track -> (trig block, strike cost)
    out = {"trigs": 0, "admitted": 0, "refused": 0, "ended": 0, "ended_within_8_blocks": 0, "late_blocks": [], "past_hard": 0}
    heard = true = 0

    def end(u, i):
        out["ended"] += 1
        out["ended_within_8_blocks"] += i - snd[u][1] < 8
        del snd[u]
        rel.discard(u)

    for i, b in enumerate(B):
        room = hard - ent[i] - fixed
        for t in b["offs"]:
            rel.add(t) if t in snd else None
        for t, _ in b["struck"]:
            out["trigs"] += 1
            if t in pend:
                out["refused"] += 1
            pend[t] = (i, max(b["cost"][t], held.get(b["kinds"][str(t)], 0)) if PRICE_HELD else b["cost"][t])
        for t in sorted(pend, key=lambda u: (pend[u][0], u)):
            n, own = pend[t]
            need = sum(b["cost"][u] for u in snd if u != t) + own - room
            victims = []
            if need > 0:
                freed = 0
                for u in sorted((u for u in snd if u != t and i - snd[u][1] >= protect), key=lambda u: (u not in rel, snd[u][1])):
                    if freed >= need:
                        break
                    victims.append(u)
                    freed += b["cost"][u] - 300
                if freed < need:
                    victims = []
            if need > 0 and not victims:
                if i - n >= wait:
                    out["refused"] += 1
                    del pend[t]
                continue
            for u in victims:
                end(u, i)
            snd.pop(t, None)
            rel.discard(t)
            snd[t] = (n, i)
            out["admitted"] += 1
            out["late_blocks"].append(i - n)
            del pend[t]
        tot = sum(b["cost"][u] for u in snd)
        if tot > room:
            for u in sorted((u for u in snd if i - snd[u][1] >= protect), key=lambda u: (u not in rel, snd[u][1])):
                if tot <= room:
                    break
                tot -= b["cost"][u] - 300
                end(u, i)
        out["past_hard"] += ent[i] + fixed + tot > hard
        for (t, n), e in nxt.items():
            if n <= i < e and pk.get(i, {}).get(t, 0.0) > 0.01 * nmax[(t, n)] > 0:
                true += 1
                heard += t in snd and snd[t][0] == n and pk.get(i - (snd[t][1] - n), {}).get(t, 0.0) > 0.01 * nmax[(t, n)]
    lb = out.pop("late_blocks")
    out["late"] = f"{sum(1 for x in lb if x)} of {len(lb)} admitted late, worst {max(lb or [0])} blocks"
    out["heard"] = f"{heard} of {true} ({100 * heard / max(1, true):.0f} %)"
    return out


def table(tr, label):
    B = tr["blocks"]
    P = tr["P"]
    hard = P - TAIL - P // 16
    fx = sorted(b["end"] - sum(tr0["cost"]) for b, tr0 in zip(B, ORIG["blocks"]))
    fixed = fx[int(0.95 * (len(fx) - 1) + 0.5)]
    asks = [sum(b["cost"]) for b in B]
    strike_asks = [sum(b["cost"]) for b in B if b["struck"]]
    by = {}
    for b in B:
        struck = {t for t, _ in b["struck"]}
        for t, kind in b["kinds"].items():
            c = b["cost"][int(t)]
            if c > 1000:
                by.setdefault(kind, ([], []))[int(t) in struck].append(c)
    res = {"label": label, "fixed": fixed, "ask_median": statistics.median(asks), "ask_strike_block_worst": max(strike_asks),
           "per_machine": {k: {"held_median": int(statistics.median(v[0])), "held_p95": sorted(v[0])[int(0.95 * (len(v[0]) - 1))],
                               "strike_worst": max(v[1]) if v[1] else None} for k, v in sorted(by.items())}, "entries": {}}
    print(f"\n== {label}")
    print(f"   the voices ask {res['ask_median']:,.0f} a block (median), {res['ask_strike_block_worst']:,} on the worst step block; FIXED {fixed:,}")
    print("   machine: held median / held 95th / worst strike block")
    for k, v in res["per_machine"].items():
        print(f"     {k:9s} {v['held_median']:>7,} / {v['held_p95']:>7,} / {v['strike_worst'] if v['strike_worst'] is None else format(v['strike_worst'], ','):>7}")
    print("   ENTRY | room | ask/room | blocks that fit, all running | step blocks that fit | voices of one machine alone (held 95th)"
          " | stage 2 replay: heard of audible voice-blocks; admitted/refused/ended; past HARD")
    for e in ENTRIES:
        room = hard - e - fixed
        fit = sum(1 for a in asks if a <= room)
        sfit = sum(1 for a in strike_asks if a <= room)
        alone = {k: max(0, room // v["held_p95"]) for k, v in res["per_machine"].items()}
        r, _ = replay(tr, [e] * (len(B) + 1), True, True, 1, fixed)
        res["entries"][e] = {"room": room, "ask_over_room": round(res["ask_median"] / max(1, room), 2), "blocks_fit": fit,
                             "step_blocks_fit": sfit, "step_blocks": len(strike_asks), "alone": alone, "replay": r}
        print(f"   {e:>7,} | {room:>7,} | {res['ask_median'] / max(1, room):5.2f} | {fit:>3} of {len(B)} | {sfit} of {len(strike_asks)} | "
              + " ".join(f"{k[:3]} {n}" for k, n in alone.items())
              + f" | {r['audible_voice_blocks_heard']}; {r['admitted']}/{r['refused']}/{r['ended_by_strike'] + r['ended_by_sum']}; {r['past_hard']}")
    for w in WAITS:
        for e in ENTRIES:
            r = replay_wait(tr, [e] * (len(B) + 1), PROTECT, fixed, w)
            res["entries"][e][f"wait_{w}"] = r
            print(f"   a trig waits up to {w:>2} blocks, ENTRY {e:>7,}: heard {r['heard']}; admitted {r['admitted']} of {r['trigs']}, "
                  f"refused {r['refused']}, ended {r['ended']} ({r['ended_within_8_blocks']} within 8 blocks); {r['late']}; past HARD {r['past_hard']}")
    return res


def main() -> int:
    global ORIG, WAITS, PROTECT, PRICE_HELD
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--set", action="append", default=[], help="machine=STRIKE,HELD (a ceiling on the traced cost)")
    ap.add_argument("--scale", action="append", default=[], help="machine=FACTOR on the traced cost")
    ap.add_argument("--wait", default="0,4,16", help="blocks a trig that does not fit may wait (a block is 0.67 ms)")
    ap.add_argument("--protect", type=int, default=1, help="a voice started fewer blocks ago is never a victim")
    ap.add_argument("--strike-only", action="store_true", help="price a trig at its strike block alone (budget.md as written); "
                    "default: the larger of that and its machine's worst held block, so the sum does not undo an admission")
    ap.add_argument("--json")
    a = ap.parse_args()
    ORIG = json.loads(pathlib.Path(a.trace).read_text())
    assert not ORIG["unit"] and not any(b["skipmask"] for b in ORIG["blocks"]), "wants a frame-free trace"
    WAITS = [int(x) for x in a.wait.split(",")]
    PROTECT = a.protect
    PRICE_HELD = not a.strike_only
    sets = {k: tuple(int(x) for x in v.split(",")) for k, v in (s.split("=") for s in a.set)}
    scales = {k: float(v) for k, v in (s.split("=") for s in a.scale)}
    out = [table(ORIG, "as traced")]
    if sets or scales:
        out.append(table(reprice(ORIG, sets, scales), "re-priced: " + " ".join(a.set + [f"{k} x{v}" for k, v in scales.items()])))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
