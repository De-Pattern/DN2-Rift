"""2026-12-26 (docs/stability/idle-chain.md): write csrc/waverider/sharc/chrest.asm: two stages of stock's track chain that are left out while they do nothing.

    python scripts/gen_chrest_asm.py            # writes chrest.asm, then resolves its jump targets with selas

wr_od, at stock's two calls of a track's overdrive (CJUMP; its two pushes stay): stock works out every sample and adds it times the mix, OVER, so with OVER at 0
in this block and the last the output is the input. Then the drive's ramp is stepped as stock steps it, the block copied if it is to go elsewhere, and
stock's caller gets it back. Anything else goes to stock's code with every register as it came.
wr_sends, inside the mixer (sw 0x1c1738): the loop that adds a track to the three send effects' inputs, their gains ramped over the block. With the
three gains and their three steps 0 it adds 0: skipped, its pointer moved on as the loop leaves it.

wr_op, in the place of stock's one-pole over a block (sw 0xb80c39, 18 calls of 32 samples a block): stock's loop calls a routine for every sample. The same
sums in the same order in one loop, the last output taken back from memory as stock does: the same bits, for a sounding track as for a silent one.

Scratch: wr_op saves what it uses of the C runtime's kept registers (R5-R7, I3, I5). wr_od: R0-R2, I4 (the C runtime's), I0 saved in R1 for the copy. wr_sends: R8, which the loop loads before it reads it. M6 is 1.
"""
from __future__ import annotations

import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw.waverider import dsp  # noqa: E402

OUT = ROOT / "csrc" / "waverider" / "sharc" / "chrest.asm"


def emit() -> str:
    o: list[str] = []
    a = o.append
    lab = lambda n: (a(f".GLOBAL {n}.;"), a(f"{n}.:"))                    # noqa: E731
    jmp = lambda cond, n: a(f"      {cond + ' ' if cond else ''}JUMP 0x0;                 // -> {n}.")   # noqa: E731
    a("// chrest.asm -- stages of stock's track chain left out while they do nothing (written by scripts/gen_chrest_asm.py).")
    a("//")
    a("// Our own code, assembled with selache's `selas` (GPL-3.0, used as a tool and never linked in).")
    a("//")
    for line in __doc__.strip().splitlines()[4:]:
        a(("// " + line).rstrip())
    a("//")
    a(f"// PLACEMENT IS FIXED: this code loads at PM sw {dsp.CHREST_SW:#x} (L2 {dsp.CHREST_L2_LOAD:#x}).")
    a("")
    a(".SECTION/PM seg_pmco;")
    a("")
    lab("wr_od")
    a("      I4 = R4;")
    a("      R2 = 0x0;")
    a("      R0 = DM(12, I4);                 // the mix at the last block's end")
    a("      COMP(F0, F2);")
    jmp("IF NE", "wr_od_stock")
    a("      R0 = DM(2, I4);                  // and this block's")
    a("      COMP(F0, F2);")
    jmp("IF GT", "wr_od_stock")
    a("      R0 = DM(1, I6);                  // the samples: 32, as the steps below take it")
    a("      R1 = 0x20;")
    a("      COMP(R0, R1);")
    jmp("IF NE", "wr_od_stock")
    a("      DM(11, I4) = R2;                 // the mix: its last value, its step and its new value")
    a("      DM(13, I4) = R2;")
    a("      DM(12, I4) = R2;")
    a("      R0 = DM(0, I4);                  // the drive: the greater of its two, at most 1")
    a("      R1 = DM(1, I4);")
    a("      F0 = MAX(F0, F1);")
    a("      R1 = 0x3f800000;")
    a("      F0 = MIN(F0, F1);")
    a("      R1 = DM(5, I4);")
    a("      DM(5, I4) = R0;")
    a("      DM(4, I4) = R1;")
    a("      F0 = F0 - F1;")
    a("      R2 = 0x3d000000;                 // 1/32")
    a("      F0 = F0 * F2;")
    a("      DM(6, I4) = R0;")
    a("      COMP(R8, R12);")
    jmp("IF EQ", "wr_od_out")
    a("      I4 = R8;                         // another block: copied")
    a("      R1 = I0;")
    a("      I0 = R12;")
    a("      R2 = 0x20;")
    lab("wr_od_copy")
    a("      R0 = DM(I4, M6);")
    a("      DM(I0, M6) = R0;")
    a("      R2 = R2 - 1;")
    jmp("IF NE", "wr_od_copy")
    a("      I0 = R1;")
    lab("wr_od_out")
    a("      I12 = DM(M7, I6);")
    a("      JUMP (M14, I12) (DB);")
    a("      RFRAME;")
    a("      NOP;")
    lab("wr_od_stock")
    a(f"      JUMP {dsp.OD_SW:#x};")
    lab("wr_sends")
    for k, (d, x, y) in enumerate(((8, 4, 1), (8, 8, 7), (8, 8, 15), (8, 8, 2), (8, 8, 0))):
        a(f"      R{d} = R{x} OR R{y};" + ("                 // three gains, three steps" if not k else ""))
    a("      R8 = LSHIFT R8 BY 1;             // (a 0 of either sign)")
    jmp("IF NE", "wr_se_go")
    a("      MODIFY(I5, 32) (NW);             // past the track's left samples, as the loop leaves it")
    a(f"      JUMP {dsp.SENDS_AFTER_SW:#x};")
    lab("wr_se_go")
    a("      R8 = 0x25b568;                   // the instruction this one's jump stands in for (I3 = 0x25b568)")
    a("      I3 = R8;")
    a(f"      JUMP {dsp.SENDS_SITE_SW + 3:#x};")
    lab("wr_op")
    a("      MODIFY(I7, -6) (NW);")
    for k, r in ((2, "I3"), (3, "I5")):
        a(f"      R2 = {r};")
        a(f"      DM(-{k}, I6) = R2;")
    for k, r in ((4, 5), (5, 6), (6, 7)):
        a(f"      DM(-{k}, I6) = R{r};")
    a("      I4 = R4;")
    a("      I5 = R8;")
    a("      I3 = R12;")
    a("      R2 = DM(1, I6);                  // the samples")
    a("      R2 = PASS R2;")
    jmp("IF EQ", "wr_op_out")
    a("      R4 = DM(0x15, I4);               // b0, b1, a1; the last input and output")
    a("      R5 = DM(0x16, I4);")
    a("      R6 = DM(0x17, I4);")
    a("      R1 = DM(0x18, I4);")
    a("      R7 = DM(0x19, I4);")
    a("      LCNTR = R2, DO .wr_op_last UNTIL LCE;")
    a("      R0 = DM(I5, M6);")
    a("      F12 = F0 * F4;")
    a("      F8 = F1 * F5;")
    a("      F8 = F8 + F12;")
    a("      F12 = F7 * F6;")
    a("      F7 = F8 - F12;")
    a("      DM(I3, M6) = R7;")
    a("      R7 = DM(-1, I3);                 // as memory keeps it, 32 bits: stock's own goes through memory each sample")
    a(".wr_op_last:")
    a("      R1 = R0;")
    a("      DM(0x18, I4) = R1;")
    a("      DM(0x19, I4) = R7;")
    lab("wr_op_out")
    for k, r in ((4, 5), (5, 6), (6, 7)):
        a(f"      R{r} = DM(-{k}, I6);")
    for k, r in ((2, "I3"), (3, "I5")):
        a(f"      {r} = DM(-{k}, I6);")
    a("      I12 = DM(M7, I6);")
    a("      JUMP (M14, I12) (DB);")
    a("      RFRAME;")
    a("      NOP;")
    a(".wr_od..end:")
    return "\n".join(o) + "\n"


def main() -> int:
    import sharc_resolve_jumps as rj
    with tempfile.TemporaryDirectory() as tmp:
        out, be, offs = rj.resolve(emit(), dsp.CHREST_SW, pathlib.Path(tmp))
    OUT.write_text(out, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(offs)} instructions, {len(be)} bytes at sw {dsp.CHREST_SW:#x}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
