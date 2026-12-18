"""Audit (2026-12-18, report 39; the port of DN2 mk2's F28, page_slip.asm): does stock's audio task loop (sw 0x1c9fe7)
hand R4 / R8 / R12 to its wait call as arguments? page_slip.asm leaves the SLIPS count in R8 on the skip path, and
report 24's measurement of the loop used whatever registers the snapshot held. One pass of the loop with each of six
register sets and 1, 2, 3 notifications waiting: what is left, whether the block ran, the page word, where it
stopped. With a fifth argument, every step of one pass (pc, R0, R4, R8, R12), which shows the routine at 0xb891fa
loading R8 = 1 and R4 = 0xFFFFFFFF itself.

    python3 scripts/audit_slip_regs.py . ../digikit-wt-sharcemu ../Digitone_II_OS1.11.syx stock|build [steps]

(the tree at argv[1] needs scripts/sharc_page_slip.py: wip/engines 9279fee1 on. "build" is section 7 as this tree
makes it from stock's.) A measurement, not a gate step; nothing is changed."""
import sys, pathlib
RIFT = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(RIFT / "scripts"))
import sharc_page_slip as S
from sharc_page_slip import R, m1, m2, m4, fx
dkp = pathlib.Path(sys.argv[2]); image = pathlib.Path(sys.argv[3]); which = sys.argv[4]
dk = m1.Digikit(dkp); fx.bind(str(dkp / "tools")); m4.IMAGE = image
runner = S.load(dk, image, None if which == "stock" else image)
tcb = m2.word(runner.state, S.CUR_TCB) or S.TCB
m2.poke(runner.state, S.CUR_TCB, tcb)
def one(count, regs, steps=False):
    m2.poke(runner.state, tcb + S.NOTIFIED, count); m2.poke(runner.state, S.PAGE, 0)
    ran = []
    f = R.fixups({S.HANDLER: lambda r: ran.append(1)})
    i7 = m2.word_reg(runner, "I7")
    r = runner.fresh_call(S.LOOP, regs={"I6": i7, "I7": i7 - 16, "MODE1": 0, **regs}, return_address=0x123456)
    if steps:
        last = None; n = 0
        while r.state.pc_sw not in (S.AFTER, S.SLIP_BACK) and n < 3000:
            pc = r.state.pc_sw
            cur = tuple(m2.word_reg(r, x) for x in ("R0", "R4", "R8", "R12"))
            print(f"     {pc:#x} R0={cur[0]:#x} R4={cur[1]:#x} R8={cur[2]:#x} R12={cur[3]:#x}")
            fx.run(r, 1, f, stop_at=[S.AFTER, S.SLIP_BACK]); n += 1
    else:
        fx.run(r, 20000, f, stop_at=[S.AFTER, S.SLIP_BACK])
    return r.state.pc_sw, m2.word(r.state, tcb + S.NOTIFIED), m2.word(r.state, S.PAGE), bool(ran)
for regs in ({"R4": 0, "R8": 0, "R12": 0}, {"R4": 0xFFFFFFFF, "R8": 1, "R12": 0}, {"R4": 0xFFFFFFFF, "R8": 7, "R12": 0},
             {"R4": 1, "R8": 0, "R12": 0}, {"R4": 0, "R8": 0, "R12": 1}, {"R4": 5, "R8": 9, "R12": 3}):
    row = []
    for count in (1, 2, 3):
        pc, left, page, ran = one(count, regs)
        row.append(f"{count} waiting: {'ran' if ran else 'skipped'}, {left} left, page {page}, at {pc:#x}")
    print(which, regs, "|", " ; ".join(row), flush=True)
if len(sys.argv) > 5:
    print("steps, 2 waiting, R4=5 R8=9 R12=3:")
    one(2, {"R4": 5, "R8": 9, "R12": 3}, steps=True)
