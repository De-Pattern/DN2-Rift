"""REVIEW-v0.55 K-B1: the walk's admission rule as arithmetic (NOT the DSP, not the SHARC runner, no cycle of a unit).
A transcription of perc.guard._around_shared's test as rc/v0.55 (4c64bd47) has it, for steady blocks with no strike:
expectation = max(1.25 x last cost (held to COST_CAP), IDLE_FLOOR); left out: strikes + 1, the cost eased by a quarter
for the first EASE_AT; the rest rule (REST_HOLD, REST_KEEP, REST_ARM, RECENT, KEEP) line for line; a kept voice is
expected at nothing; a voice is not entered past HARD; FASCIA's own deadline cuts it at HARD (a kill), the machines
with none (STRATA, ORGAN, LIGATURE, CONTOUR, SPALL) run their whole block. Costs are constants a voice: assumed.
usage: restsim.py            prints a table per scene; v0.54: REST_HOLD 0; v0.55: as built; tested: the proposal (a kept
voice expected at its last whole block's cost, not eased and not grown, against HARD instead of LIMIT)."""
P = 666_667
LIMIT = 401_040                    # QA's figure of 2026-12-08 (its runner); with a tail measured LIMIT = P - TAIL - P/8
HARD = LIMIT + P // 16             # guard.tail_limit: P - TAIL - P/16
END = LIMIT + P // 8               # P - TAIL: where the stock's own tail begins
IDLE_FLOOR, COST_CAP, EASE_AT = 12_000, 200_000, 2
REST_HOLD, REST_KEEP, REST_ARM, STEAL_SHORT = 32, 64, 8, 3


def run(voices, K, rest=True, blocks=600, tested=False):
    """voices: (name, cost at K 1, has its own deadline, short stamp), in the walk's order"""
    n = len(voices)
    s = [c * K for _, c, _, _ in voices]           # block 0: all in, measured
    strikes, at, recent, keep, stopped = [0] * n, [0] * n, [0] * n, [0] * n, [False] * n
    whole = list(s)
    rows = ["x"] * n
    rows = [[r] for r in rows]
    kills = over_hard = over_end = 0
    worst = 0
    for b in range(1, blocks):
        now = 0
        for i, (name, c, dead, short) in enumerate(voices):
            if stopped[i]:
                rows[i].append("-")
                continue
            c = c * K
            e = max(min(s[i], COST_CAP) * 1.25, IDLE_FLOOR)
            t = now
            if rest and not short:
                r13 = strikes[i]
                if r13:
                    r11 = recent[i]
                    if r13 >= 2:
                        r11 = b
                    if r11:
                        d = b - r11
                        if d <= REST_ARM and d >= -REST_KEEP:
                            if b - at[i] <= REST_HOLD + 1:
                                t = max(t, 1 << 29)
                            else:
                                keep[i] = b + REST_KEEP
                                recent[i] = b + REST_KEEP
                k = keep[i] - b
                if 0 < k <= REST_KEEP:
                    e = (whole[i] - (HARD - LIMIT)) if tested else -(1 << 28)
            if now > HARD:
                t = 1 << 29
            if t + e > LIMIT:
                strikes[i] += 1
                if strikes[i] <= EASE_AT:
                    s[i] *= 0.75
                if short and strikes[i] >= STEAL_SHORT:
                    stopped[i] = True
                rows[i].append(".")
                continue
            gap = at[i] + 1 != b
            end = now + c
            if dead and end > HARD:
                kills += 1
                end = HARD
                rows[i].append("k")
            else:
                s[i] = c
                whole[i] = c
                rows[i].append("x")
            if gap and strikes[i] and b - recent[i] > 0:
                recent[i] = b
            if not short:
                strikes[i] = 0
            at[i] = b
            now = end
        worst = max(worst, now)
        over_hard += now > HARD
        over_end += now > END
    return ["".join(r) for r in rows], kills, over_hard, over_end, worst


def flips(row):
    return max(sum(1 for i in range(a + 1, a + 64) if (row[i] == ".") != (row[i - 1] == ".")) for a in range(40, len(row) - 64))


SCENES = {
    "QA's scene of 2026-12-08, the FASCIA pad last (hat 17k and cymbal 20k assumed so that it breaks even at K 1.82)":
        [("STRATA", 74_000, False, False), ("HAT", 17_000, True, True), ("CYM", 20_000, True, True), ("PAD", 109_000, True, False)],
    "the same, STRATA last (no deadline of its own)":
        [("PAD", 109_000, True, False), ("HAT", 17_000, True, True), ("CYM", 20_000, True, True), ("STRATA", 74_000, False, False)],
    "two STRATA and two FASCIA pads, a STRATA last":
        [("PAD", 109_000, True, False), ("PAD2", 109_000, True, False), ("STRATA", 74_000, False, False), ("STRATA2", 74_000, False, False)],
}
if __name__ == "__main__":
    print(f"LIMIT {LIMIT}  HARD {HARD}  the stock's tail begins {END}  P {P}")
    for title, vs in SCENES.items():
        print("\n" + title)
        print("  K     rule    last voice out  flips/64  kills  blocks past HARD  past the tail's start  worst end / P   drums stopped")
        for K in (1.0, 1.5, 1.85, 2.0, 2.25, 2.5, 3.0):
            for rest, tested in ((False, False), (True, False), (True, True)):
                rows, kills, oh, oe, worst = run(vs, K, rest, tested=tested)
                last = rows[-1]
                st = sum(1 for r in rows if "-" in r)
                print(f"  {K:<5} {('tested' if tested else 'v0.55 ') if rest else 'v0.54 '} {last.count('.') / len(last):6.0%}        {flips(last):3d}      {kills:4d}   {oh:6d}            {oe:6d}                 {worst / P:5.2f}          {st}")
            if K in (2.0,):
                print("        v0.55 last voice, blocks 40..240:", run(vs, K, True)[0][-1][40:240])
