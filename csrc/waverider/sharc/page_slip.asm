// page_slip.asm -- a skipped block flips the output page too (DN2 mk2's stability audit F28, ported to RIFT 0.62-t3).
//
// Our own code, assembled with selache's `selas` (GPL-3.0, used as a tool and never
// linked in).
//
// Stock's audio task loops at sw 0x1c9fe7: it takes ONE notification from the codec DMA
// (ulTaskNotifyTake removes one, not all) and runs the block only if the count it took was
// exactly 1 (`btgl R0, 0`, then `IF NOT SZ JUMP (PC, 0xa)` at sw 0x1c9ff1 to the JUMP back).
// The page the next block writes, DM(0x268a38), is flipped only at the end of a block that
// ran. So when the DSP falls a whole frame behind, the skipped pass leaves the page word one
// behind the DMA, which has moved on a page: every later block writes the page being played,
// every track sounds distorted, and nothing puts it back until a power cycle.
//
// The build makes that conditional jump `IF NOT SZ JUMP 0x16f6c0`: a skipped pass flips the
// page word as a block would, counts it in SLIPS (guard.SLIPS, 0x2de130), and goes back to
// the loop's top. A lost block is then a click, not lasting damage.
//
// It uses R8 only: the loop's next act is the `cjump` to ulTaskNotifyTake, a C call (R8 is a
// scratch register there), and nothing on the skip path reads it.
//
// PLACEMENT IS FIXED: this code loads at PM sw 0x16f6c0 (L1 block 1, byte 0x2ded80), after
// entry_mark.asm (0x2ded00, 34 bytes) in its 256-byte span.
//
// DM (byte addresses):
//   0x268a38  stock: the page the next block writes (0 / 1)
//   0x2de130  SLIPS: passes skipped, cumulative (zero at load)

.SECTION/PM seg_pmco;

.GLOBAL wr_slip.;
wr_slip.:
      R8 = DM(0x268a38);
      R8 = BTGL R8 BY 0;
      DM(0x268a38) = R8;                // the page, as the skipped block would have left it
      R8 = DM(0x2de130);
      R8 = R8 + 1;
      DM(0x2de130) = R8;                // SLIPS
      JUMP 0x1c9fe7;                    // the loop's top, as the stock skip does
.wr_slip..end:
