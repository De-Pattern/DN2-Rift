"""Render-ahead vs today's per-block guard: a cost-level simulation (no DSP).
A frame gives our walk ROOM cycles (HARD - ENTRY - FIXED). Voices: a held block costs H, a voice's first block S.
today:  each block, voices in newest-first order run if now + cost <= ROOM, else left out (a hole, or a cut if
        it was admitted on a guess); we model the ideal guard (no misprediction), so holes only.
ahead L: each slot has a ring of L+1 blocks; a note heard from block n+L; each frame renders, most urgent first,
        whole blocks while now + cost <= ROOM; a slot whose block n is not rendered at frame n underruns (hole)."""
import random, statistics as st

def run(policy, L, room_of, notes, nb, H=61000, S=80000, voices=2):
    # notes: list of block indices where a note is struck (one track, VOICES voices, oldest stolen)
    slots = []          # dicts: start (block heard from), rend (next block to render), born
    holes = 0; heard = 0
    for n in range(nb):
        room = room_of(n)
        for b in [x for x in notes if x == n]:
            start = n + (L if policy == "ahead" else 0)
            if len(slots) >= voices:
                slots.sort(key=lambda s: s["born"]); slots.pop(0)      # steal the oldest
            slots.append({"start": start, "rend": start, "born": n})
        now = 0
        if policy == "today":
            for s in sorted(slots, key=lambda s: -s["born"]):
                if n < s["start"]:
                    continue
                c = S if s["rend"] == s["start"] else H
                if now + c <= room:
                    now += c; s["rend"] = n + 1; heard += 1
                else:
                    holes += 1; s["rend"] = n + 1
        else:
            # deadline first: the block due now, then ahead, one block at a time, earliest rend first
            while True:
                cand = [s for s in slots if s["rend"] <= n + L]
                if not cand: break
                s = min(cand, key=lambda s: (s["rend"], -s["born"]))
                c = S if s["rend"] == s["start"] else H
                if now + c > room: break
                now += c; s["rend"] += 1
            for s in slots:
                if n >= s["start"]:
                    if s["rend"] > n: heard += 1
                    else:
                        holes += 1; s["rend"] = n + 1      # skipped: the block is lost
    return holes, heard

nb = 6000
notes = list(range(10, nb, 187))           # a note every other 16th at 120 BPM (~0.25 s)
for name, room_of in [
        ("steady 140k", lambda n: 140000),
        ("steady 125k (2 held fit, strike over)", lambda n: 125000),
        ("alternating 150/110k", lambda n: 150000 if n % 2 else 110000),
        ("random 100-160k", (lambda r: (lambda n: r.Random(n).randint(100000, 160000)))(random)),
        ("steady 115k (two do not fit)", lambda n: 115000)]:
    row = [name]
    for pol, L in (("today", 0), ("ahead", 1), ("ahead", 2), ("ahead", 4)):
        h, k = run(pol, L, room_of, notes, nb)
        row.append(f"{pol}{L if pol=='ahead' else ''}: holes {h}")
    print(" | ".join(row))
