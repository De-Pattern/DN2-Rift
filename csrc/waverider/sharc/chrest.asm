// chrest.asm -- stages of stock's track chain left out while they do nothing (written by scripts/gen_chrest_asm.py).
//
// Our own code, assembled with selache's `selas` (GPL-3.0, used as a tool and never linked in).
//
// wr_od, at stock's two calls of a track's overdrive (CJUMP; its two pushes stay): stock works out every sample and adds it times the mix, OVER, so with OVER at 0
// in this block and the last the output is the input. Then the drive's ramp is stepped as stock steps it, the block copied if it is to go elsewhere, and
// stock's caller gets it back. Anything else goes to stock's code with every register as it came.
// wr_sends, inside the mixer (sw 0x1c1738): the loop that adds a track to the three send effects' inputs, their gains ramped over the block. With the
// three gains and their three steps 0 it adds 0: skipped, its pointer moved on as the loop leaves it.
//
// wr_op, in the place of stock's one-pole over a block (sw 0xb80c39, 18 calls of 32 samples a block): stock's loop calls a routine for every sample. The same
// sums in the same order in one loop, the last output taken back from memory as stock does: the same bits, for a sounding track as for a silent one.
//
// Scratch: wr_op saves what it uses of the C runtime's kept registers (R5-R7, I3, I5). wr_od: R0-R2, I4 (the C runtime's), I0 saved in R1 for the copy. wr_sends: R8, which the loop loads before it reads it. M6 is 1.
//
// PLACEMENT IS FIXED: this code loads at PM sw 0xbf1480 (L2 0x200e2900).

.SECTION/PM seg_pmco;

.GLOBAL wr_od.;
wr_od.:
      I4 = R4;
      R2 = 0x0;
      R0 = DM(12, I4);                 // the mix at the last block's end
      COMP(F0, F2);
      IF NE JUMP 0xbf14d0;                 // -> wr_od_stock.
      R0 = DM(2, I4);                  // and this block's
      COMP(F0, F2);
      IF GT JUMP 0xbf14d0;                 // -> wr_od_stock.
      R0 = DM(1, I6);                  // the samples: 32, as the steps below take it
      R1 = 0x20;
      COMP(R0, R1);
      IF NE JUMP 0xbf14d0;                 // -> wr_od_stock.
      DM(11, I4) = R2;                 // the mix: its last value, its step and its new value
      DM(13, I4) = R2;
      DM(12, I4) = R2;
      R0 = DM(0, I4);                  // the drive: the greater of its two, at most 1
      R1 = DM(1, I4);
      F0 = MAX(F0, F1);
      R1 = 0x3f800000;
      F0 = MIN(F0, F1);
      R1 = DM(5, I4);
      DM(5, I4) = R0;
      DM(4, I4) = R1;
      F0 = F0 - F1;
      R2 = 0x3d000000;                 // 1/32
      F0 = F0 * F2;
      DM(6, I4) = R0;
      COMP(R8, R12);
      IF EQ JUMP 0xbf14ca;                 // -> wr_od_out.
      I4 = R8;                         // another block: copied
      R1 = I0;
      I0 = R12;
      R2 = 0x20;
.GLOBAL wr_od_copy.;
wr_od_copy.:
      R0 = DM(I4, M6);
      DM(I0, M6) = R0;
      R2 = R2 - 1;
      IF NE JUMP 0xbf14c2;                 // -> wr_od_copy.
      I0 = R1;
.GLOBAL wr_od_out.;
wr_od_out.:
      I12 = DM(M7, I6);
      JUMP (M14, I12) (DB);
      RFRAME;
      NOP;
.GLOBAL wr_od_stock.;
wr_od_stock.:
      JUMP 0x1cdb56;
.GLOBAL wr_sends.;
wr_sends.:
      R8 = R4 OR R1;                 // three gains, three steps
      R8 = R8 OR R7;
      R8 = R8 OR R15;
      R8 = R8 OR R2;
      R8 = R8 OR R0;
      R8 = LSHIFT R8 BY 1;             // (a 0 of either sign)
      IF NE JUMP 0xbf14e5;                 // -> wr_se_go.
      MODIFY(I5, 32) (NW);             // past the track's left samples, as the loop leaves it
      JUMP 0x1c18ac;
.GLOBAL wr_se_go.;
wr_se_go.:
      R8 = 0x25b568;                   // the instruction this one's jump stands in for (I3 = 0x25b568)
      I3 = R8;
      JUMP 0x1c1881;
.GLOBAL wr_op.;
wr_op.:
      MODIFY(I7, -6) (NW);
      R2 = I3;
      DM(-2, I6) = R2;
      R2 = I5;
      DM(-3, I6) = R2;
      DM(-4, I6) = R5;
      DM(-5, I6) = R6;
      DM(-6, I6) = R7;
      I4 = R4;
      I5 = R8;
      I3 = R12;
      R2 = DM(1, I6);                  // the samples
      R2 = PASS R2;
      IF EQ JUMP 0xbf1536;                 // -> wr_op_out.
      R4 = DM(0x15, I4);               // b0, b1, a1; the last input and output
      R5 = DM(0x16, I4);
      R6 = DM(0x17, I4);
      R1 = DM(0x18, I4);
      R7 = DM(0x19, I4);
      LCNTR = R2, DO .wr_op_last UNTIL LCE;
      R0 = DM(I5, M6);
      F12 = F0 * F4;
      F8 = F1 * F5;
      F8 = F8 + F12;
      F12 = F7 * F6;
      F7 = F8 - F12;
      DM(I3, M6) = R7;
      R7 = DM(-1, I3);                 // as memory keeps it, 32 bits: stock's own goes through memory each sample
.wr_op_last:
      R1 = R0;
      DM(0x18, I4) = R1;
      DM(0x19, I4) = R7;
.GLOBAL wr_op_out.;
wr_op_out.:
      R5 = DM(-4, I6);
      R6 = DM(-5, I6);
      R7 = DM(-6, I6);
      I3 = DM(-2, I6);
      I5 = DM(-3, I6);
      I12 = DM(M7, I6);
      JUMP (M14, I12) (DB);
      RFRAME;
      NOP;
.wr_od..end:
