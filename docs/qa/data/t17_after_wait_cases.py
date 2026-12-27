"""REVIEW-v0.62-t17, B2 and B3: guard.AFTER_WAIT in the DSL's run mode, beside AFTER_WAIT 0. From the repository's root:
    PYTHONPATH=src python3 docs/qa/data/t17_after_wait_cases.py
It uses test/test_guard_chord_wait.py's own helpers (skipped() and keep_triggers alone: no walk around them)."""
import sys, importlib
sys.path.insert(0, "src"); sys.path.insert(0, "test")
from dnfw.perc import guard as G
import test_guard_chord_wait as T

def run(aw):
    G.AFTER_WAIT = aw
    out = {}
    # 1. a lone held note (no other slot struck), FASCIA and JUNCTION
    for name, st in (("FASCIA", T.FASCIA), ("JUNCTION", T.JUNCTION)):
        mem = T.start((3,), st); T.strike(mem, 100, 0b1000)
        out[f"lone held {name}"] = T.stolen_after(mem, 3, st, 100, blocks=40)
    # 1b. lone, left out only from the 4th block after its strike (ran 3 blocks first: strikes counter is the test's own, so simply start later)
    mem = T.start((3,), T.FASCIA); T.strike(mem, 100, 0b1000)
    for b in (101, 102, 103): T.strike(mem, b, 0)
    out["lone held FASCIA, first left out 3 blocks after the strike"] = T.stolen_after(mem, 3, T.FASCIA, 103, blocks=40)
    # 2. chord of four, held
    for name, st in (("FASCIA", T.FASCIA), ("JUNCTION", T.JUNCTION)):
        mem = T.start((3,), st); T.strike(mem, 100, 0b1111)
        out[f"chord held {name}"] = T.stolen_after(mem, 3, st, 100, blocks=40)
    # 2b. released chord note
    mem = T.start((3,), T.FASCIA); mem.put(T.REL + 12, 1); T.strike(mem, 100, 0b1111)
    out["chord released FASCIA"] = T.stolen_after(mem, 3, T.FASCIA, 100, blocks=40)
    # 3. a strike on some slot every 8 blocks for 16 strikes: does the high half ever clear?
    mem = T.start((3,), T.FASCIA)
    b = 100
    for k in range(16):
        T.strike(mem, b, 1 << k)
        for j in range(1, 8): T.strike(mem, b + j, 0)
        b += 8
    out["high half after 16 strikes 8 blocks apart"] = hex(mem.get(G.LASTBITS) >> 16)
    mem = T.start((3,), T.FASCIA)
    b = 100
    for k in range(16):
        T.strike(mem, b, 1 << k)
        for j in range(1, 9): T.strike(mem, b + j, 0)
        b += 9
    out["high half after 16 strikes 9 blocks apart"] = hex(mem.get(G.LASTBITS) >> 16)
    # 4. an old voice (struck 7 blocks ago, in the chain) when a new note strikes: old slot 0, new slot 5
    mem = T.start((0,), T.FASCIA); T.strike(mem, 100, 0b1)
    for j in range(1, 8): T.strike(mem, 100 + j, 0)
    T.strike(mem, 108, 1 << 5)
    out["voice struck 8 blocks before the new note, left out from the new note's block"] = T.stolen_after(mem, 0, T.FASCIA, 108, blocks=40)
    return out

a, b = run(6), run(0)
for k in a: print(f"{k:85s} AFTER_WAIT 6: {a[k]!s:8s} 0: {b[k]}")
