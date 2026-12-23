// metro.asm -- the metronome's click in its own buffer (2026-12-23).
//
// Our own code, assembled with selache's `selas` (GPL-3.0, used as a tool and never linked in).
//
// Stock's per-block routine calls its click player, sw 0x1ca84e, at sw 0x1c3093 (`CJUMP 0x1ca84e (DB)`) with R4 = the
// main mix (0x268438), R8 = the frame's click event (+0xa54), R12 = its volume (+0xa56). The build points that call here;
// this notes whether the player will write (an event, or samples left of a click: its count 0x268c94 runs to 0x40), gives
// it METRO_BUF (L 32 floats, R at + 0x80, as the mix) and goes on to it; it returns to stock's caller itself. pvmix adds
// the buffer to the mix after the recorder's MAIN tap (dnfw.sampler.program.metro).
//
// R0 and R1 only (scratch in a C call; the player loads both before it reads them).
// PLACEMENT IS FIXED: this code loads at PM sw 0xbf1580 (L2 0x200e2b00), dnfw.waverider.dsp.METRO_SW.
//
// DM: 0x200e2e80 METRO_FLAG, 0x200e2f00 METRO_BUF (64 floats).

.SECTION/PM seg_pmco;

.GLOBAL wr_metro.;
wr_metro.:
      R0 = DM(0x268c94);                // the player's count, the low half
      R1 = 0xffff;
      R0 = R0 AND R1;
      R1 = 0x40;
      R1 = R1 - R0;                     // samples left
      R1 = R1 OR R8;                    // or a new click
      DM(0x200e2e80) = R1;
      R4 = 0x200e2f00;
      JUMP 0x1ca84e;
.wr_metro..end:
