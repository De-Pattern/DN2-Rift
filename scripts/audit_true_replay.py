"""The Stability Auditor, report 55: stage 2's admission and every-block sum replayed over REAL costs and levels.

HEADROOM 1-F's replay runs over a trace of today's guard (SAFE), where most strikes of a busy step were left out: their
cost on the strike block is 0 or a stale word, a voice left out stalls (it does not decay), and `carry` guesses. This
one takes a trace run with the frame free (lsoak without LSOAK_UNIT, at the unit's K: ENTRY 0, no TAIL, so nothing is
left out and each voice's cost and output peak is its real one on every block) and asks what fits the unit's frame
(TAIL 348,000; ENTRY as LSOAK_UNIT draws it, or --entry).

The policy (docs/stability/budget.md at cd4c89db, "Admission"):
- a strike is admitted in turn (the order the trace lists a block's trigs): its own cost + the voices sounding so far
  must fit ROOM = HARD - ENTRY - FIXED (HARD = P - TAIL - P/16). A trig of the same block not yet decided is NOT counted
  (it has not been admitted); one already admitted is.
- victims: released first, then held (D1), oldest first, never the strike's own track; as few as needed; if the allowed
  victims do not free enough, nothing is stolen and the trig is refused (the track's earlier note keeps sounding).
  --protect N: a voice struck fewer than N blocks ago is not a victim (0: the design as written).
- --sustain: after the strikes, while the block's sum is past ROOM the oldest voices end (released first).
- a stolen voice costs QUIET (a quiet slot's walk, 300) from then on.
A voice's cost on a block is the trace's for its track (the same machine at its defaults; after a refused trig the
earlier note is priced as the trace's newer one: a limit of the replay, the costs are near equal in a pattern).

Says, for each policy: notes admitted, refused, ended by a strike, ended by the sum; how long each admitted note
sounded against its length in the trace (to its track's next trig); how loud it was when ended (its real envelope,
dB under its loudest block); the share of the trace's audible voice-blocks (above -40 dB) that are heard; blocks whose
sum is past HARD or the line. Host only.

    python3 scripts/audit_true_replay.py FREE_TRACE.json [--entry 150000] [--protect 8] [--json OUT]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import statistics

QUIET = 300


def db(x, ref):
    return 20 * math.log10(max(x, 1e-9) / max(ref, 1e-9))


def replay(tr, ent, sustain: bool, held_ok: bool, protect: int, fixed: int):
    P, B = tr["P"], tr["blocks"]
    TAIL = 348_000
    LINE = P - TAIL
    HARD = LINE - P // 16
    pk = {int(k): {int(t): v for t, v in d.items()} for k, d in tr["peaks"].items()}
    nxt_trig = {}
    last = {}
    for i, b in enumerate(B):
        for t, kind in b["struck"]:
            if t in last:
                nxt_trig[(t, last[t])] = i
            last[t] = i
    for t, s in last.items():
        nxt_trig[(t, s)] = len(B)
    nmax = {k: max(pk.get(i, {}).get(k[0], 0.0) for i in range(k[1], e)) for k, e in nxt_trig.items()}
    snd = {}                    # track -> the block its sounding note began
    rel = set()
    notes = []                  # (track, start, end block, how it ended, level dB at the end)
    out = {"trigs": 0, "admitted": 0, "refused": 0, "ended_by_strike": 0, "ended_by_sum": 0, "past_hard": 0, "past_line": 0}
    heard_vb = true_vb = 0

    def end_note(u, i, how):
        s = snd.pop(u)
        rel.discard(u)
        notes.append({"track": u, "kind": B[min(i, len(B) - 1)]["kinds"][str(u)], "start": s, "end": i, "how": how,
                      "level_db": round(db(pk.get(max(i - 1, s), {}).get(u, 0.0), nmax.get((u, s), 0.0)), 1) if i > s else 0.0,
                      "trace_len": nxt_trig.get((u, s), i) - s})

    for i, b in enumerate(B):
        room = HARD - ent[i] - fixed
        cost = lambda u: b["cost"][u] if u in snd else QUIET                         # noqa: E731
        for t in b["offs"]:
            if t in snd:
                rel.add(t)
        for t, kind in b["struck"]:
            out["trigs"] += 1
            own = b["cost"][t]
            others = sum(b["cost"][u] for u in snd if u != t)
            need = others + own - room
            victims = []
            if need > 0:
                order = sorted((u for u in snd if u != t and i - snd[u] >= protect), key=lambda u: (u not in rel, snd[u]))
                if not held_ok:
                    order = [u for u in order if u in rel]
                freed = 0
                for u in order:
                    if freed >= need:
                        break
                    victims.append(u)
                    freed += b["cost"][u] - QUIET
                if freed < need:
                    victims = []
            if need > 0 and not victims:
                out["refused"] += 1
                continue
            for u in victims:
                out["ended_by_strike"] += 1
                end_note(u, i, "strike")
            if t in snd:
                end_note(t, i, "own trig")
            out["admitted"] += 1
            snd[t] = i
        tot = sum(b["cost"][u] for u in snd)
        if sustain and tot > room:
            for u in sorted((u for u in snd if i - snd[u] >= protect), key=lambda u: (u not in rel, snd[u])):
                if tot <= room:
                    break
                if not held_ok and u not in rel:
                    continue
                tot -= b["cost"][u] - QUIET
                out["ended_by_sum"] += 1
                end_note(u, i, "sum")
        e = ent[i] + fixed + tot
        out["past_hard"] += e > HARD
        out["past_line"] += e >= LINE
        for t in range(16):
            n = max((s for (tt, s) in nxt_trig if tt == t and s <= i), default=None)
            if n is None:
                continue
            if pk.get(i, {}).get(t, 0.0) > 0.01 * nmax[(t, n)] > 0:
                true_vb += 1
                heard_vb += t in snd and snd[t] == n
    for u in list(snd):
        end_note(u, len(B), "trace end")
    cut = [n for n in notes if n["how"] in ("strike", "sum")]
    out["notes_ended_the_block_they_struck"] = sum(1 for n in cut if n["end"] == n["start"])
    out["notes_ended_within_8_blocks"] = sum(1 for n in cut if n["end"] - n["start"] < 8)
    out["heard_to_their_next_trig"] = sum(1 for n in notes if n["how"] in ("own trig", "trace end"))
    out["median_share_of_length_heard"] = round(statistics.median(
        [(n["end"] - n["start"]) / max(1, n["trace_len"]) for n in notes] or [0]), 2)
    lv = [n["level_db"] for n in cut if n["end"] > n["start"]]
    out["level_when_ended_db"] = {"above -6": sum(1 for x in lv if x > -6), "-6 to -20": sum(1 for x in lv if -20 < x <= -6),
                                  "-20 to -40": sum(1 for x in lv if -40 < x <= -20), "under -40": sum(1 for x in lv if x <= -40)}
    out["audible_voice_blocks_heard"] = f"{heard_vb} of {true_vb} ({100 * heard_vb / max(1, true_vb):.0f} %)"
    by = {}
    for n in notes:
        k = by.setdefault(n["kind"], [0, 0])
        k[0] += 1
        k[1] += n["end"] - n["start"]
    out["by_machine_notes_and_blocks_heard"] = {k: v for k, v in sorted(by.items())}
    return out, notes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--entry", type=int, default=0)
    ap.add_argument("--protect", type=int, default=0)
    ap.add_argument("--json")
    a = ap.parse_args()
    tr = json.loads(pathlib.Path(a.trace).read_text())
    B = tr["blocks"]
    assert not tr["unit"] and not any(b["skipmask"] for b in B), "wants a frame-free trace (no LSOAK_UNIT)"
    erng = random.Random(tr["seed"] + 7919)
    ent = []
    for _ in range(0, len(B) + 250, 250):
        e_c = erng.choice((120_000, 150_000, 170_000, 185_000))
        ent += [215_000 if erng.random() < 0.02 else e_c for _ in range(250)]
    if a.entry:
        ent = [a.entry] * len(ent)
    fx = sorted(b["end"] - sum(b["cost"]) for b in B)
    fixed = fx[int(0.95 * (len(fx) - 1) + 0.5)]
    P = tr["P"]
    print(f"{len(B)} blocks, K {tr['K']}, every voice run: our part alone median {statistics.median(b['end'] for b in B):.0f}, "
          f"worst {max(b['end'] for b in B)}; FIXED {fixed}; ROOM for voices at ENTRY 150,000: "
          f"{P - 348_000 - P // 16 - 150_000 - fixed}; the voices ask (median block) {statistics.median(sum(b['cost']) for b in B):.0f}")
    res = {}
    for name, sus, held in (("released only", False, False), ("+ held (D1)", False, True),
                            ("+ held, the sum on every block", True, True)):
        r, notes = replay(tr, ent, sus, held, a.protect, fixed)
        res[name] = {"counts": r, "notes": notes}
        print(f"\n{name} (protect {a.protect}):")
        for k, v in r.items():
            print(f"    {k}: {v}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
