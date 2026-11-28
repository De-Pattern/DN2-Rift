"""Review of v0.32: which machine types' blocks the walk's sanitizer checks (fascia.program.sanitize).
The slot test of sanitize() (program.py:3688-3700), statement for statement, in the DSL's run mode:
slot 0's block filled with NaN, inf, -inf, 1e30 (the runner's "garbage input" words), the frame's type
word set to each machine type in turn. Printed: is the block zeroed?
Run:  PYTHONPATH=src python docs/qa/v0.32/sanitize_range.py"""
from dnfw.fascia import program as FPm
from dnfw.fascia.program import BUFFERS
from dnfw.perc import program as PP
from dnfw.perc.dsl import Mem
from dnfw.glass import program as GLP

L = FPm.layout()
BLK = 0x00300000
JUNK = [0x7FC00000, 0x7F800000, 0xFF800000, 0x7149F2CA] * 8


def slot_test(p):
    p.ld(9, L.order_i)
    PP.raw_type(p, 2)
    p.ld(9, L.order_i)
    p.iop(10, 9, "+", 9)
    PP.half(p, 4, GLP.FILTER_HDR, 10)
    p.iconst(3, 0)
    p.iconst(12, 18)
    p.if_(2, "GE", 12, lambda: (p.iconst(12, 26), p.if_(2, "LE", 12, lambda: p.iconst(3, 1), kind="i")), kind="i")
    p.iconst(12, 9)
    p.if_(2, "EQ", 12, lambda: p.iconst(3, 1), kind="i")
    p.iconst(12, 6)
    p.if_(4, "EQ", 12, lambda: p.iconst(3, 1), kind="i")
    p.ifz(3, "NE", lambda: FPm._sanitize_slot(p, L))


def run(ty, type_addrs):
    seen = []

    def read(a):
        seen.append(a)
        return 0
    mem = Mem(read)
    mem.put(L.order_i, 0)
    mem.put(BUFFERS, BLK)
    for i, w in enumerate(JUNK):
        mem.put(BLK + 4 * i, w)
    for a in type_addrs:
        mem.put(a, ty * 0x00010001)
    p = FPm.FProg("run", mem=mem)
    p.pool = {}
    p.spill = None
    p.scr = (L.scratch, L.scratch_end, L.base5)
    slot_test(p)
    zeroed = all(mem.get(BLK + 4 * i) == 0 for i in range(32))
    return zeroed, seen, p.r[2] & 0xFFFFFFFF


_, seen, _ = run(0, [])
# the first unwritten word read is the frame's type word for slot 0 (raw_type); found, not assumed:
cands = [a for a in dict.fromkeys(seen)]
taddr = None
for a in cands:
    z, _, r2 = run(26, [a])
    if r2 == 26:
        taddr = a
        break
assert taddr is not None, "the frame's type word was not found"
print(f"the frame's type word for slot 0 is read at {taddr:#x}")
for ty in (9, 17, 18, 19, 20, 21, 22, 24, 25, 26, 27, 28):
    z, _, r2 = run(ty, [taddr])
    assert r2 == ty
    print(f"  type {ty:2d}: garbage block {'zeroed' if z else 'LEFT AS IT IS (NaN, inf, 1e30 go on to the stock chain)'}")
