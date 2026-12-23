"""The Stability Auditor (report 63): a forecast of LOST for stage 2, on a pattern trace, and the least any rule can lose.

docs/stability/SCOREBOARD.md (the build session, 2026-12-22) counts a note LOST if it never plays or plays under 8 blocks
before its slot's next strike, and says of headroom_admit_sim.py: "It is not a forecast of LOST, and stage 2 needs one
before it is built". This is one, on the host, from the same LSOAK_TRACE file. Nothing here touches firmware.

The model, stated so it can be argued with (it is NOT headroom_admit_sim.py's delta on the trace: it is self-contained,
so a refused or stolen voice changes the blocks after it):
- each machine kind has a cost profile by age, the blocks since its strike: the median of the trace's own cost words on
  the blocks that kind ran at that age (ran: not in SKIPMASK, cost over VOICE). Ages the trace never ran: the nearest
  age it did. A kind's strike price is its profile at age 0, or --price max: the dearest strike block measured.
- a block's room for voices: HARD - ENTRY - FIXED, with HARD = P - TAIL - P/16 (budget.md), ENTRY and TAIL the trace's
  own on that block, FIXED the 95th percentile of end - ENTRY - sum(costs run) (as headroom_admit_sim.py).
- a quiet slot costs QUIET (the 5th percentile of the trace's nonzero cost words); a stolen voice costs its last cost
  for --fade blocks, then QUIET.
- stage 2: at a strike, in track order (the walk's), the strike's price and every other voice at its age must fit the
  room. If not, victims go oldest first (released before held, D1), never the strike's own slot; as few as needed; if
  all of them do not make room the strike is refused and the slot's earlier note sounds on. Then, on every block, the
  sum is held: past the room, the oldest go until it fits (--sustain's rule).
  --same-block: may a voice struck on this very block be a victim? "yes" is the rule as budget.md writes it (ties by
  track order); "no" protects them (the later strike is refused instead).
- a note's blocks played: from its admission to its steal, its slot's next admitted strike, or the trace's end.
  LOST: under TICK blocks (never: 0). A refused strike is "never".

Also printed, for any rule at all: on each strike block, the most strikes that fit together with nothing else sounding
(cheapest first, their strike prices) and, 8 blocks later, at their age-8 costs. 48 less the sum of those is the least
any admission rule can lose on that trace; and the cycles a block the engines would have to shed for all to fit.

What it cannot say: the profile is a median, so a dear panel or a strike dearer than its median is not priced; a real
guard's own cost is in FIXED only as the trace had it; today's row is pattern_heard.py's count on the trace as it ran.

Usage: audit_stage2_lost.py TRACE.json [--blocks 999] [--fade 0] [--price median|max] [--json OUT]"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics

VOICE = 1500
TICK = 8


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))] if xs else 0


def profiles(bl):
    """kind -> list by age of the median cost on blocks it ran; kind -> dearest strike block."""
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    top = collections.defaultdict(int)
    since = {}
    for b in bl:
        for t, k in b["struck"]:
            if str(t) in b["kinds"]:
                since[int(t)] = (0, k)
        for t, (age, k) in list(since.items()):
            ran = not b["skipmask"] >> t & 1 and b["cost"][t] > VOICE
            if ran:
                by[k][age].append(b["cost"][t])
                if age == 0:
                    top[k] = max(top[k], b["cost"][t])
            since[t] = (age + 1, k)
    out = {}
    for k, ages in by.items():
        n = max(ages) + 1
        med = [statistics.median(ages[a]) if ages.get(a) else None for a in range(n)]
        known = [a for a in range(n) if med[a] is not None]
        out[k] = [med[a] if med[a] is not None else med[min(known, key=lambda x: abs(x - a))] for a in range(n)]
    return out, dict(top)


def today(bl):
    at = collections.defaultdict(list)
    for i, b in enumerate(bl):
        for t, k in b["struck"]:
            if str(t) in b["kinds"]:
                at[int(t)].append(i)
    pl = []
    for t, hits in at.items():
        for i, j in zip(hits, hits[1:] + [len(bl)]):
            pl.append(sum(not b["skipmask"] >> t & 1 and b["cost"][t] > VOICE for b in bl[i:j]))
    return pl


def run(tr, bl, prof, top, fade, same_block, price, shed=0.0):
    P = tr["P"]
    ran = [[b["cost"][t] if (str(t) in b["kinds"] and not b["skipmask"] >> t & 1) else 0 for t in range(16)] for b in bl]
    FIXED = pct([b["end"] - b["entry"] - sum(r) for b, r in zip(bl, ran) if b["end"] < 0x80000000], 0.95)
    QUIET = pct([c for r in ran for c in r if c], 0.05)

    def at(k, age):
        p = prof[k]
        c = p[min(age, len(p) - 1)]
        return max(QUIET, c * (1 - shed))

    def strike_price(k):
        return max(QUIET, (top[k] if price == "max" else prof[k][0]) * (1 - shed))

    voice = {}            # track -> [kind, block struck, released, note index]
    fading = {}           # track -> (blocks left, cost)
    notes = []            # [track, kind, start, end or None, how it ended]
    res = {"strikes": 0, "refused": 0, "stolen_at_strike": 0, "stolen_same_block": 0, "stolen_on_block": 0,
           "over_room": 0, "FIXED": FIXED, "QUIET": QUIET}
    rooms = []

    def cost(u, i):
        if u in voice:
            return at(voice[u][0], i - voice[u][1])
        if u in fading:
            return fading[u][1]
        return 0

    def total(i, tracks):
        return sum(cost(u, i) if (u in voice or u in fading) else QUIET for u in tracks)

    def steal(u, i, how):
        notes[voice[u][3]][3:5] = [i, how]
        if fade:
            fading[u] = (fade, cost(u, i))
        del voice[u]

    for i, b in enumerate(bl):
        tracks = [int(t) for t in b["kinds"]]
        room = P - b["tail"] - P // 16 - b["entry"] - FIXED
        rooms.append(room)
        for t in b["offs"]:
            if t in voice:
                voice[t][2] = True
        for t, k in sorted(b["struck"]):
            if str(t) not in b["kinds"] or k not in prof:
                continue
            res["strikes"] += 1
            others = sum((cost(u, i) if (u in voice or u in fading) else QUIET) for u in tracks if u != t)
            need = others + strike_price(k) - room
            victims = []
            if need > 0:
                order = sorted((u for u in voice if u != t and (same_block or voice[u][1] != i)),
                               key=lambda u: (not voice[u][2], voice[u][1], u))
                freed = 0
                for u in order:
                    if freed >= need:
                        break
                    victims.append(u)
                    freed += cost(u, i) - (QUIET if not fade else cost(u, i))
                if freed < need:
                    victims = None
            if victims is None:
                res["refused"] += 1
                notes.append([t, k, i, i, "refused"])
                continue
            for u in victims:
                res["stolen_at_strike"] += 1
                res["stolen_same_block"] += voice[u][1] == i
                steal(u, i, "stolen at a strike")
            if t in voice:
                notes[voice[t][3]][3:5] = [i, "its slot's next strike"]
            fading.pop(t, None)
            voice[t] = [k, i, False, len(notes)]
            notes.append([t, k, i, None, None])
        while total(i, tracks) > room:                       # the sum held on every block
            order = sorted((u for u in voice if at(voice[u][0], i - voice[u][1]) > QUIET),
                           key=lambda u: (not voice[u][2], voice[u][1], u))
            if not order:
                break
            res["stolen_on_block"] += 1
            res["stolen_same_block"] += voice[order[0]][1] == i
            steal(order[0], i, "stolen on a block")
        res["over_room"] += total(i, tracks) > room
        for u in list(fading):
            n, c = fading[u]
            if n <= 1:
                del fading[u]
            else:
                fading[u] = (n - 1, c)
    played = []
    for t, k, s, e, how in notes:
        played.append((len(bl) if e is None else e) - s)
    res["never"] = sum(p == 0 for p in played)
    res["ticks"] = sum(0 < p < TICK for p in played)
    res["LOST"] = res["never"] + res["ticks"]
    res["whole"] = sum(how in (None, "its slot's next strike") for *_, how in notes)
    lost_by = collections.Counter(k for (t, k, s, e, how), p in zip(notes, played) if p < TICK)
    res["lost_by_kind"] = dict(lost_by)
    res["cut_short"] = sum(p >= TICK and how in ("stolen at a strike", "stolen on a block") for (*_, how), p in zip(notes, played))
    res["played_median_of_cut"] = (statistics.median([p for (*_, how), p in zip(notes, played) if p >= TICK and how and how.startswith("stolen")])
                                   if res["cut_short"] else None)
    return res, rooms, FIXED, QUIET


def capacity(tr, bl, prof, top, price, FIXED, QUIET, shed=0.0):
    """On each strike block: the most of its strikes that fit with nothing else sounding, at the strike and TICK later."""
    P = tr["P"]
    fit = short = n = 0
    rows = []
    for i, b in enumerate(bl):
        ks = [k for t, k in b["struck"] if str(t) in b["kinds"] and k in prof]
        if not ks:
            continue
        n += len(ks)
        idle = (len(b["kinds"]) - len(ks)) * QUIET
        best = len(ks)
        for age in (0, TICK):
            j = min(i + age, len(bl) - 1)
            room = P - bl[j]["tail"] - P // 16 - bl[j]["entry"] - FIXED - idle
            cs = sorted(max(QUIET, ((top[k] if price == "max" else prof[k][0]) if age == 0 else prof[k][min(age, len(prof[k]) - 1)]) * (1 - shed))
                        for k in ks)
            m, s = 0, 0
            for c in cs:
                if s + c + (len(cs) - m - 1) * QUIET > room:
                    break
                s += c
                m += 1
            best = min(best, m)
            if age == TICK:
                short = max(short, sum(cs) - room)
        fit += best
        rows.append((i, b["entry"], len(ks), best))
    return {"strikes": n, "fit_at_most": fit, "least_LOST": n - fit, "dearest_shortfall_at_age_8": short, "by_step": rows}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("trace")
    ap.add_argument("--blocks", type=int, default=999)
    ap.add_argument("--fade", type=int, default=0)
    ap.add_argument("--price", choices=("median", "max"), default="median")
    ap.add_argument("--json")
    a = ap.parse_args()
    tr = json.loads(pathlib.Path(a.trace).read_text())
    bl = tr["blocks"][:a.blocks]
    prof, top = profiles(bl)
    pl = today(bl)
    out = {"trace": a.trace, "blocks": len(bl), "K": tr["K"], "gmode": tr.get("gmode"),
           "today": {"strikes": len(pl), "never": sum(p == 0 for p in pl), "ticks": sum(0 < p < TICK for p in pl),
                     "LOST": sum(p < TICK for p in pl)},
           "profile": {k: {"strike_median": v[0], "strike_max": top.get(k), "age8": v[min(8, len(v) - 1)],
                           "age60": v[min(60, len(v) - 1)], "age150": v[min(150, len(v) - 1)]} for k, v in prof.items()}}
    print(f"{a.trace}: {len(bl)} blocks, K {tr['K']}, GUARD mode {tr.get('gmode')}; today: {out['today']}")
    for k, v in out["profile"].items():
        print(f"  {k:9s} {v}")
    for sb in (True, False):
        r, rooms, FIXED, QUIET = run(tr, bl, prof, top, a.fade, sb, a.price)
        out[f"stage2 same-block {'yes' if sb else 'no'}"] = r
        print(f"  stage 2, fade {a.fade}, price {a.price}, a voice struck this block may be stolen: {'yes' if sb else 'no'}: "
              + ", ".join(f"{k} {v}" for k, v in r.items()))
    cap = capacity(tr, bl, prof, top, a.price, FIXED, QUIET)
    out["any rule"] = {k: v for k, v in cap.items()}
    print(f"  any rule: {cap['strikes']} strikes, at most {cap['fit_at_most']} fit: least LOST {cap['least_LOST']}; "
          f"dearest shortfall 8 blocks after a step {cap['dearest_shortfall_at_age_8']:.0f} cycles; room median {statistics.median(rooms):.0f}, "
          f"least {min(rooms):.0f}; FIXED {FIXED}, QUIET {QUIET}")
    print("  by step (block, ENTRY, struck, fit): " + " ".join(f"({i},{e},{n},{m})" for i, e, n, m in cap["by_step"]))
    for shed in (0.1, 0.2, 0.3, 0.4, 0.5):
        c = capacity(tr, bl, prof, top, a.price, FIXED, QUIET, shed)
        r, *_ = run(tr, bl, prof, top, a.fade, False, a.price, shed)
        out[f"engines {int(shed * 100)} % lighter"] = {"least_LOST": c["least_LOST"], "stage2_LOST": r["LOST"], "cut_short": r["cut_short"]}
        print(f"  every engine {int(shed * 100)} % lighter: least LOST {c['least_LOST']}; stage 2 (same-block no) LOST {r['LOST']}, cut short {r['cut_short']}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
