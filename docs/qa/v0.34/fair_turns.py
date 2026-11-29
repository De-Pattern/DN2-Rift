"""qa v0.34: perc.program.mnm_ages (the real routine, the DSL's run mode) with a stand-in for the guard:
of the slots that are ours, the LAST in ORDER is left out each block (room for all but one) and its bit set in
guard.LASTSKIP, as guard.skipped() does. The order is the firmware's; which voice does not fit is this
script's stand-in, not the guard's cost arithmetic. Run: PYTHONPATH=src python3 docs/qa/v0.34/fair_turns.py"""
import struct
import types

from dnfw.perc import dsl, guard as G, machines as M, program as PP

SCR = PP.MNM_SCRATCH
L = types.SimpleNamespace(md=types.SimpleNamespace(mnm=types.SimpleNamespace(scratch=SCR)))
BUF = 0x300000


def set_type(mem, u, typ):
    a = M.FRAME + 148 + 2 * u
    w = mem.get(a & ~3)
    w = (w & 0x0000FFFF) | (typ << 16) if a & 2 else (w & 0xFFFF0000) | typ
    mem.put(a & ~3, w)


def run(types_, blocks, released=(), stale=0, fair=True):
    mem = dsl.Mem()
    for u in range(16):
        set_type(mem, u, types_.get(u, 0))
        mem.put(PP.BUFFERS + 4 * u, BUF + 0x100 * u)
        for k in range(32):
            mem.put(BUF + 0x100 * u + 4 * k, struct.unpack("<I", struct.pack("<f", 0.5))[0])
    left, orders = [], []
    for b in range(blocks):
        mem.put(PP.TRIG_WORD, (sum(1 << u for u in types_) << 16) if b == 0 else 0)
        mem.put(PP.OFF_WORD, sum(1 << u for u in released) if b == 1 else 0)
        if b == 2 and stale:
            mem.put(G.LASTSKIP, mem.get(G.LASTSKIP) | stale)
        if not fair:
            mem.put(G.LASTSKIP, 0)
        p = dsl.Prog("run", mem)
        PP.mnm_ages(p, L)
        order = [mem.get(SCR + PP.ORDER_OFF + 4 * i) for i in range(16)]
        ours = [u for u in order if u in types_]
        assert mem.get(G.LASTSKIP) == 0
        out = ours[-1] if b >= 2 else None        # two blocks to settle, then one voice too many
        if out is not None:
            mem.put(G.LASTSKIP, 1 << out)
        left.append(out)
        orders.append(order)
    return left, orders


three = {0: 20, 1: 18, 2: 25}                     # SILT, FASCIA, CONTOUR (the runner's mixcut K3)
for label, kw in (("held, fair turns (v0.34)", {}),
                  ("held, no LASTSKIP (the control: v0.33's order)", {"fair": False}),
                  ("all three released at block 1 (a sequenced note past its length)", {"released": (0, 1, 2)}),
                  ("slot 2 released, 0 and 1 held", {"released": (2,)})):
    left, _ = run(three, 14, **kw)
    print(f"{label}: left out, blocks 2..13: {left[2:]}")
five = {u: 18 for u in range(5)}
left, _ = run(five, 22)
print(f"five held: left out, blocks 2..21: {left[2:]}")
left, orders = run(three, 4, stale=1 << 9)        # a bit for slot 9, which is not ours (a stock machine)
print(f"a stale LASTSKIP bit on a stock slot 9: ORDER at block 2 = {orders[2]}")


def run_keyed(types_, blocks):
    """the proposal: put() stores its word to the kept key too (keys, not only sorts), so after its turn the
    voice stays ahead of the voices that have not waited yet. Done here after the call, for the slots the
    loop moved (held, their bit in LASTSKIP): the same words put() would have stored"""
    mem = dsl.Mem()
    for u in range(16):
        set_type(mem, u, types_.get(u, 0))
    left = []
    for b in range(blocks):
        mem.put(PP.TRIG_WORD, (sum(1 << u for u in types_) << 16) if b == 0 else 0)
        moved = mem.get(G.LASTSKIP)
        PP.mnm_ages(dsl.Prog("run", mem), L)
        for u in range(16):
            if moved >> u & 1:
                assert mem.get(SCR + PP.SORTS_OFF + 4 * u) == (1 << 4 | u)
                mem.put(SCR + PP.MNM_KEYS_OFF + 4 * u, 1 << 4 | u)
        ours = [u for u in (mem.get(SCR + PP.ORDER_OFF + 4 * i) for i in range(16)) if u in types_]
        out = ours[-1] if b >= 2 else None
        if out is not None:
            mem.put(G.LASTSKIP, 1 << out)
        left.append(out)
    return left


print(f"proposal, three held: left out, blocks 2..13: {run_keyed(three, 14)[2:]}")
print(f"proposal, five held: left out, blocks 2..21: {run_keyed(five, 22)[2:]}")
