"""an lsoak pattern trace (LSOAK_TRACE): each strike heard or dropped. A strike is heard when its slot runs a voice (a block not left out
that costs over VOICE cycles: an idle slot's is 300 to 450, FLUID and a ring's end about 5,000) within 12 blocks of it; LATE: the blocks until then.
The skip mask alone cannot tell (2026-12-22): a strike kept KEEP_MAX blocks and then dropped leaves the mask as one that plays does"""
import collections
import json
import sys

VOICE = 1500
SAMPLES = ("oneshot", "grid", "slice", "stretch", "repitch", "flex")
SAMPLE = 3000       # 2026-12-29: a finished sample track cost 1,800 to 2,120 (so it counted as playing) and a ringing one 13,000 and more, until
#                     sampler.program.READ_BLOCK and REST_FAST. A trace that has them is read by the voice's own "on" word instead (lsoak's "son")


def ran(bl, i, t):
    """slot T's voice ran in block I. (2026-12-26: the cost word alone said so before, and a voice stolen, or left out at under AUDIBLE_COST (8,000:
    the skip mask passes it over), keeps its last cost there: a FASCIA note stolen two blocks after its strike counted as playing to its end.) Not
    stolen, and not left out: its counter, cleared at a strike, did not go up."""
    b = bl[i]
    kind = str((b.get("kinds") or {}).get(str(t), ""))
    if "son" in b and kind in SAMPLES:
        sounds = bool(b["son"][t])
    else:
        sounds = b["cost"][t] > (SAMPLE if kind in SAMPLES else VOICE)
    if b["skipmask"] >> t & 1 or not sounds or b["stolen"][t]:
        return False
    now, was = b["strikes"][t], bl[i - 1]["strikes"][t] if i else 0
    return now == 0 if any(int(u) == t for u, _ in b["struck"]) else now <= was


def heard(tr, blocks=None):
    bl = tr["blocks"][:blocks]
    got = collections.defaultdict(list)
    for i, b in enumerate(bl):
        for t, k in b["struck"]:
            if str(t) not in b["kinds"]:
                continue
            n = next((j for j in range(12) if i + j < len(bl) and ran(bl, i + j, int(t))), None)
            got[k].append(n)
    return got


TICK = 8                            # blocks (5.3 ms): a note that plays fewer is a tick, lost as surely as one never let in (2026-12-22: a rank
#                                     rule took "never sound" from 15 to 1 of 48 and made 16 ticks; count both)


def played(tr, blocks=None):
    """machine -> each strike's blocks played before the slot's next strike (0: never)."""
    bl = tr["blocks"][:blocks]
    at = collections.defaultdict(list)
    for i, b in enumerate(bl):
        for t, k in b["struck"]:
            if str(t) in b["kinds"]:
                at[int(t)].append((i, k))
    out = collections.defaultdict(list)
    for t, hits in at.items():
        for (i, k), (j, _) in zip(hits, hits[1:] + [(len(bl), None)]):
            n = 0
            for k_ in range(i, j):
                if n and bl[k_]["stolen"][t]:      # stolen: the note is over (the harness's next chunk may start the slot again: not this note)
                    break
                n += ran(bl, k_, t)
            out[k].append(n)
    return out


if __name__ == "__main__":
    for f in sys.argv[1:]:
        tr = json.load(open(f))
        g = heard(tr, 999)
        al = [x for v in g.values() for x in v]
        print(f"{f}: {len(al)} strikes, {sum(x is None for x in al)} never sound, {sum(x == 0 for x in al)} on their block")
        pl = [x for v in played(tr, 999).values() for x in v]
        print(f"  LOST {sum(x < TICK for x in pl)}: never {sum(x == 0 for x in pl)}, ticks (under {TICK} blocks) {sum(0 < x < TICK for x in pl)}; blocks played in all {sum(pl)}")
        for k, v in g.items():
            late = sorted(x for x in v if x is not None)
            print(f"  {k:9s} {len(v):2d} struck, {sum(x is None for x in v):2d} dropped, late {late}")
