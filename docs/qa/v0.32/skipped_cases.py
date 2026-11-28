"""Review of v0.32: the guard's "left out" (perc.guard.skipped) as the shared walk calls it
(fascia.program:3937), in the DSL's run mode. What the CPU mark (SKIPMASK) and the strikes do for:
  a) a sounding voice left out (its last cost 30,000 cycles)                      -- the control: marked
  b) a NEW NOTE on a slot that was idle (its last cost 2,000), left out on its trigger block
  c) the same after a machine change (a cost another machine stamped reads as it is here: 30,000)
  d) one held note left out on 64 blocks that are NOT in a row (63 rendered blocks between each)
Run:  PYTHONPATH=src python docs/qa/v0.32/skipped_cases.py"""
from dnfw.fascia import program as FPm
from dnfw.fascia.program import BUFFERS
from dnfw.perc import guard as G
from dnfw.perc.dsl import Mem

L = FPm.layout()
T = 3
BLK = 0x00300000


def left_out(mem):
    p = FPm.FProg("run", mem=mem)
    p.pool = {}
    p.spill = None
    p.scr = (L.scratch, L.scratch_end, L.base5)
    mem.put(L.C["t"], T)
    mem.put(BUFFERS + 4 * T, BLK)
    G.skipped(p, L.C["t"], L.cost, BUFFERS, rests=L.stolen, rest_blocks=1, strikes=L.strikes,
              steal_at=G.STEAL_AT, stamped=True)


def fresh(cost):
    mem = Mem()
    mem.put(L.cost + 4 * T, (1 << G.STAMP_SHIFT) | cost)
    return mem


for name, cost in (("a) sounding voice, last cost 30,000", 30_000),
                   ("b) new note on an idle slot, last cost 2,000", 2_000),
                   ("   ... last cost 7,999", 7_999),
                   ("   ... last cost 8,000", 8_000)):
    mem = fresh(cost)
    left_out(mem)
    print(f"{name}: SKIPS {mem.get(G.SKIPS)}, CPU mark bit {'SET' if mem.get(G.SKIPMASK) >> T & 1 else 'not set'}")

# the cost word over repeated strikes (EASE_AT), and the strike that steals
mem = fresh(100_000)
costs = []
stolen_at = None
for n in range(1, 70):
    left_out(mem)
    costs.append(mem.get(L.cost + 4 * T) & G.COST_MASK)
    if stolen_at is None and mem.get(L.stolen + 4 * T):
        stolen_at = n
print(f"cost word after strikes 1..4: {costs[:4]} (of 100,000); stolen at strike {stolen_at}")

# d) strikes are per note, not in a row: nothing between two left-out blocks clears them but a trigger
mem = fresh(100_000)
n = 0
while not mem.get(L.stolen + 4 * T):
    left_out(mem)                       # one block left out ...
    n += 1
    # ... then 63 blocks rendered: the voice's code touches the strikes only at a trigger
    #     (fascia.program._voice: new_note on the trig bit), so nothing to do here
print(f"d) a held note left out once every 64 blocks: stolen after {n} left-out blocks, "
      f"{n * 64 / 1500:.1f} s into the note ({n} of {n * 64} blocks, {100 * n / (n * 64):.1f} % left out)")
