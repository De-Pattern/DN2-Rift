// park.asm -- stability audit F48, trial AB: park a silent stock voice (written by scripts/gen_park_asm.py).
//
// Our own code, assembled with selache's `selas` (GPL-3.0, used as a tool and never linked in).
//
// = nothing is parked, the gates still followed, every count cleared), so a test can turn it off without another build.
//
//     python scripts/gen_park_asm.py            # writes park.asm, then resolves its jump targets with selas
//
// A stock voice (frame machine 0..3: FM TONE, WAVETONE, FM DRUM, SWARMER) costs stock's render on every block, sounding or not,
// until a note of another machine takes it (F4, F47: 12,620 cycles a block on a unit). wr_park runs where entry_mark.asm
// already runs, in the handler just before it calls the per-block routine sw 0x1c2712 (which copies the frame from R12 and
// unpacks it), and writes 4 (MIDI: no engine renders it) into the frame's machine word of each parked voice. So the frame
// the unpack reads says MIDI for it, and the next note on it (any trigger bit) gives it back its own machine on the very
// block of the note, as when stock itself hands a voice from one machine to another.
//
// A voice is parked when, all of these at once:
// - the frame's machine for it is a stock engine (0..3), now;
// - no trigger bit for it in this frame (the four masks at frame bytes 34, 36, 38, 40);
// - its gate is off: the gate goes on with a note bit (mask 34) and off with a release bit (mask 36; the runner, pass 18:
//   36 alone releases the amp, 40 alone does not); a frame with both leaves it on;
// - the block the chain left in its track buffer (the 32 floats after its amp, read before this block's unpack) has been
//   under 2^-16 (-96 dB, the Monomachine's rest level) for PARK_BLOCKS blocks in a row, with the gate off throughout
//   (1,500 blocks, 1 s: a released note's tail may pass through silence, a tremolo's hole or a filter shut and opened, and is
//   not over; it was 8 blocks until REVIEW-v0.62-t14 B2). A tail silent for longer than that and swelling again is still lost.
// Its page must stand still (DN2 mk2's audit F70, 2026-12-24). Stock takes a silent voice's settings on every block and smooths
// them; a parked voice's unpack sees MIDI, so a knob, an LFO or a new kit's value reached the next note as a glide from the old
// one. So the sum of the voice's page (frame slots 25..65, 41 half words) is taken every block: when it differs from the last
// block's, the voice must be still for dsp.PARK_STILL blocks before it may be parked, and a parked one is woken on that very
// block, as a trigger wakes it. A voice whose page always moves (an LFO on it) is never parked: it costs what it does on stock.
// And only where RIFT SETTINGS' words have come from the ColdFire (SETS_MAGIC) and say PARK VOICES is on: at power-on, or with
// the link dead, nothing is parked (REVIEW-v0.62-t14 B1).
// A voice's buffer is read only while it may be parked (a stock engine last block, gate off, not parked), and only up to
// its first sample at 2^-16 or over. A parked voice stays parked, its machine word rewritten every block, until a trigger bit for it, or a frame machine that
// is not a stock engine. The unpark leaves the frame alone: that block's unpack sees the voice's own machine.
//
// FM TONE's phases (dsp.PARK_PHASE, 2026-12-23): stock steps its four oscillators' phases (24 bits, voice + 0x14, + 0x98, + 0x11c,
// + 0x1a0) on every block, sounding or not, and a note restarts them only as PHASE RESET (slot 33) says. So the phases are kept on
// the quiet block before a park, their step over that block is measured as it parks (stock still renders the voice in the block
// that parks it), and each later parked block adds it: with PHASE
// RESET off the next note finds them where stock would have left them, for a voice whose pitch stood still. And stock restarts a
// voice whose machine differs from the last frame's (its copy at 0x25c48c, + 148 + 2t), so on the note that ends a park that copy
// is given the voice's machine back, if it is still the one it was parked on.
//
// Registers: R4, R8 and R12 are the call's arguments; R4 is the displaced load, done at the end; R12 is only read.
// Everything else this uses is saved first and restored (R0-R3, R5-R11, R13-R15, I0, I4). M6 is 1 (the C runtime's).
// It runs after MARK0 is stamped, so the guard's frame accounting has its time.
//
// PLACEMENT IS FIXED: this code loads at PM sw 0xbf0e00 (L2 0x200e1c00); entry_mark.asm jumps here.
// State (L2, zeros at load; zeroed again by the code until MAGIC is set): 0x200e2c00 MAGIC, 0x200e2c04 GATE (bit t: held),
// 0x200e2c08 PARKED (bit t), 0x200e2c0c voices parked this block, 0x200e2c10 blocks run, 0x200e2c40 AGE[16] (quiet blocks),
// 0x200e2d00 FM TONE's phases kept (1) or their steps known (2), a word a voice; 0x200e2d40 the four, a voice; 0x200e2e40 its machine.
// 0x200e2c80 the saved registers. PARK_BLOCKS = 1500. 0x200e2c14 OFF (nonzero: park nothing).

.SECTION/PM seg_pmco;

.GLOBAL wr_park.;
wr_park.:
      DM(0x200e2c80) = R0;
      DM(0x200e2c84) = R1;
      DM(0x200e2c88) = R2;
      DM(0x200e2c8c) = R3;
      DM(0x200e2c90) = R5;
      DM(0x200e2c94) = R6;
      DM(0x200e2c98) = R7;
      DM(0x200e2c9c) = R8;
      DM(0x200e2ca0) = R9;
      DM(0x200e2ca4) = R10;
      DM(0x200e2ca8) = R11;
      DM(0x200e2cac) = R13;
      DM(0x200e2cb0) = R14;
      DM(0x200e2cb4) = R15;
      R0 = I0;
      DM(0x200e2cb8) = R0;
      R0 = I4;
      DM(0x200e2cbc) = R0;
      R0 = DM(0x200e2c00);
      R1 = 0x5041524b;
      COMP(R0, R1);
      IF EQ JUMP 0xbf0ee2;                 // -> wr_pa_ready.
      R0 = 0x0;
      DM(0x200e2c04) = R0;
      DM(0x200e2c08) = R0;
      DM(0x200e2c0c) = R0;
      DM(0x200e2c10) = R0;
      DM(0x200e2c14) = R0;
      DM(0x200e2c40) = R0;
      DM(0x200e2c44) = R0;
      DM(0x200e2c48) = R0;
      DM(0x200e2c4c) = R0;
      DM(0x200e2c50) = R0;
      DM(0x200e2c54) = R0;
      DM(0x200e2c58) = R0;
      DM(0x200e2c5c) = R0;
      DM(0x200e2c60) = R0;
      DM(0x200e2c64) = R0;
      DM(0x200e2c68) = R0;
      DM(0x200e2c6c) = R0;
      DM(0x200e2c70) = R0;
      DM(0x200e2c74) = R0;
      DM(0x200e2c78) = R0;
      DM(0x200e2c7c) = R0;
      DM(0x200e2cc0) = R0;
      DM(0x200e2cc4) = R0;
      DM(0x200e2cc8) = R0;
      DM(0x200e2ccc) = R0;
      DM(0x200e2cd0) = R0;
      DM(0x200e2cd4) = R0;
      DM(0x200e2cd8) = R0;
      DM(0x200e2cdc) = R0;
      DM(0x200e2ce0) = R0;
      DM(0x200e2ce4) = R0;
      DM(0x200e2ce8) = R0;
      DM(0x200e2cec) = R0;
      DM(0x200e2cf0) = R0;
      DM(0x200e2cf4) = R0;
      DM(0x200e2cf8) = R0;
      DM(0x200e2cfc) = R0;
      DM(0x200e2d00) = R0;
      DM(0x200e2d04) = R0;
      DM(0x200e2d08) = R0;
      DM(0x200e2d0c) = R0;
      DM(0x200e2d10) = R0;
      DM(0x200e2d14) = R0;
      DM(0x200e2d18) = R0;
      DM(0x200e2d1c) = R0;
      DM(0x200e2d20) = R0;
      DM(0x200e2d24) = R0;
      DM(0x200e2d28) = R0;
      DM(0x200e2d2c) = R0;
      DM(0x200e2d30) = R0;
      DM(0x200e2d34) = R0;
      DM(0x200e2d38) = R0;
      DM(0x200e2d3c) = R0;
      DM(0x200e2c00) = R1;
.GLOBAL wr_pa_ready.;
wr_pa_ready.:
      R0 = DM(0x200e2c10);
      R0 = R0 + 1;
      DM(0x200e2c10) = R0;
      R0 = 0x2c29d0;                   // R12 must be one of stock's two receive pages, or nothing is done
      COMP(R12, R0);
      IF LT JUMP 0xbf11dc;                 // -> wr_pa_out.
      R0 = 0x2c49d0;
      COMP(R12, R0);
      IF GE JUMP 0xbf11dc;                 // -> wr_pa_out.
      I0 = R12;
      R1 = DM(8, I0);                  // frame bytes 32..35: mask 34 in the high half
      R1 = LSHIFT R1 BY -16;           // note bits
      R2 = DM(9, I0);                  // bytes 36..39: mask 36 low, mask 38 high
      R3 = DM(10, I0);                 // bytes 40..43: mask 40 low
      R0 = 0xffff;
      R5 = R2 AND R0;                  // release bits
      R6 = LSHIFT R2 BY -16;
      R3 = R3 AND R0;
      R15 = R1 OR R5;
      R15 = R15 OR R6;
      R15 = R15 OR R3;                 // any trigger bit
      R7 = R5 XOR R0;                  // not released
      R14 = DM(0x200e2c04);
      R14 = R14 AND R7;
      R14 = R14 OR R1;                 // held: a note bit wins over a release in the same frame
      DM(0x200e2c04) = R14;
      R13 = DM(0x200e2c08);
      R11 = 0x0;
      R0 = DM(0x200e2c14);
      R5 = 0x8bfa3ff0;                 // RIFT SETTINGS' words from the ColdFire (link.c K_SETS)
      I0 = R5;
      R2 = DM(0, I0);
      R5 = DM(3, I0);                  // PARK VOICES: 1 on
      R3 = 0x53544652;
      COMP(R2, R3);                    // not there yet (power-on, a dead link): park nothing
      IF NE JUMP 0xbf0f3b;                 // -> wr_pa_nosets.
      R3 = 0x1;
      COMP(R5, R3);
      IF NE JUMP 0xbf0f3b;                 // -> wr_pa_nosets.
      R0 = PASS R0;
      IF EQ JUMP 0xbf0f70;                 // -> wr_pa_on.
.GLOBAL wr_pa_nosets.;
wr_pa_nosets.:
      R13 = 0x0;
      DM(0x200e2c40) = R13;
      DM(0x200e2c44) = R13;
      DM(0x200e2c48) = R13;
      DM(0x200e2c4c) = R13;
      DM(0x200e2c50) = R13;
      DM(0x200e2c54) = R13;
      DM(0x200e2c58) = R13;
      DM(0x200e2c5c) = R13;
      DM(0x200e2c60) = R13;
      DM(0x200e2c64) = R13;
      DM(0x200e2c68) = R13;
      DM(0x200e2c6c) = R13;
      DM(0x200e2c70) = R13;
      DM(0x200e2c74) = R13;
      DM(0x200e2c78) = R13;
      DM(0x200e2c7c) = R13;
      JUMP 0xbf111b;                 // -> wr_pa_store.
.GLOBAL wr_pa_on.;
wr_pa_on.:
      R0 = 0x1;                        // bit t
      R8 = 0x200e2c40;                 // AGE + 4t
      R9 = 0x25566c;                   // record t's machine type
.GLOBAL wr_pa_voice.;
wr_pa_voice.:
      R5 = 0x200e2c40;
      R7 = R8 - R5;                    // 4t
      R5 = LSHIFT R7 BY -3;
      R5 = LSHIFT R5 BY 2;
      R5 = R5 + R12;
      R2 = 0x94;
      R5 = R5 + R2;
      I0 = R5;                         // its frame machine word: R12 + 148 + 2t, in a 32-bit word
      R2 = DM(0, I0);
      R5 = 0x4;
      R7 = R7 AND R5;                  // t odd: the high half
      IF EQ JUMP 0xbf0f97;                 // -> wr_pa_even.
      R2 = LSHIFT R2 BY -16;
      JUMP 0xbf0f9b;                 // -> wr_pa_type.
.GLOBAL wr_pa_even.;
wr_pa_even.:
      R3 = 0xffff;
      R2 = R2 AND R3;
.GLOBAL wr_pa_type.;
wr_pa_type.:
      R1 = R15 AND R0;
      IF NE JUMP 0xbf10d4;                 // -> wr_pa_clear.
      R3 = 0x0;                        // the last machine that is parked
      COMP(R2, R3);
      IF GT JUMP 0xbf10d4;                 // -> wr_pa_clear.
      R10 = 0xa58;
      R10 = R10 + R12;
      I4 = R10;
      R1 = DM(0, I4);
      R10 = 0xffff;
      R1 = R1 AND R10;                 // MASTER TUNE
      R5 = 0x200e2c40;
      R5 = R8 - R5;
      R10 = LSHIFT R5 BY -1;           // 2t
      R10 = R10 + R12;
      R7 = PASS R7;
      IF EQ JUMP 0xbf0fcb;                 // -> wr_ps_neven.
      R6 = 0x2;
      R10 = R10 + R6;
      I4 = R10;
      R6 = DM(0, I4);
      R6 = LSHIFT R6 BY 16;
      JUMP 0xbf0fd3;                 // -> wr_ps_noted.
.GLOBAL wr_ps_neven.;
wr_ps_neven.:
      I4 = R10;
      R6 = DM(0, I4);
      R10 = 0xffff0000;
      R6 = R6 AND R10;
.GLOBAL wr_ps_noted.;
wr_ps_noted.:
      R1 = R1 OR R6;                   // the NOTE word over MASTER TUNE
      R5 = 0x200e2c40;
      R5 = R8 - R5;                    // 4t
      R6 = LSHIFT R5 BY 5;
      R10 = LSHIFT R5 BY 2;
      R6 = R10 + R6;
      R10 = LSHIFT R5 BY -1;
      R6 = R10 + R6;                   // 146t
      R6 = R12 + R6;
      R7 = PASS R7;
      IF EQ JUMP 0xbf0ff5;                 // -> wr_ps_even.
      R5 = 0xda;
      R6 = R6 + R5;
      I4 = R6;
      R5 = PASS R1;
      JUMP 0xbf100a;                 // -> wr_ps_words.
.GLOBAL wr_ps_even.;
wr_ps_even.:
      R5 = 0xd8;
      R6 = R6 + R5;
      I4 = R6;
      R6 = DM(I4, M6);
      R6 = LSHIFT R6 BY -16;           // slot 25: on MASTER TUNE's bits, so the turned sum turns once before it (DN2 mk2)
      R3 = LSHIFT R1 BY -31;
      R10 = LSHIFT R1 BY 1;
      R10 = R3 + R10;                  // (the other operand first: assembled at 32 bits, check_widths.py)
      R5 = R6 + R10;
      R1 = R6 + R1;
.GLOBAL wr_ps_words.;
wr_ps_words.:
      R10 = 0x14;                      // (F132: R1 the plain sum beside the turned one, R5)
.GLOBAL wr_ps_word.;
wr_ps_word.:
      R6 = DM(I4, M6);
      R3 = LSHIFT R5 BY -31;           // (the auditor's F128, 0.62-t15: the sum rotated by a bit before each word, so two settings
      R5 = R5 + R5;                    // exchanged on one block change it too; not ROT, which the emulator does not run)
      R5 = R5 + R3;
      R5 = R5 + R6;
      R1 = R1 + R6;
      R10 = R10 - 1;
      IF NE JUMP 0xbf100c;                 // -> wr_ps_word.
      R6 = 0x0;                        // (an even track has no word left)
      R7 = PASS R7;
      IF EQ JUMP 0xbf1023;                 // -> wr_ps_summed.
      R6 = DM(0, I4);
      R6 = LSHIFT R6 BY 16;
.GLOBAL wr_ps_summed.;
wr_ps_summed.:
      R10 = R1 + R6;
      R3 = LSHIFT R10 BY 8;            // rotated + (plain << 8) + plain: no pair of the 41 settings can stand (F132), and no single one (F73, F175, 2027-01-01)
      R10 = R3 + R10;                  // (in R10: a short add into R0..R7 the emulator may read wide, scripts/check_widths.py)
      R3 = LSHIFT R5 BY -31;           // turned once more: an odd track's last setting is on the bits of the one before it (slots 64 and 65
      R10 = R3 + R10;                  // exchanged always stood there until 0.62-t15)
      R3 = LSHIFT R5 BY 1;
      R5 = R3 + R10;
      R3 = 0x0;                        // the last machine that is parked again (compared below; the sum had it)
      R6 = 0x280;
      R6 = R6 + R8;
      I4 = R6;
      R10 = DM(0, I4);
      DM(0, I4) = R5;
      R6 = 0x80;
      R6 = R6 + R8;
      I4 = R6;
      R6 = DM(0, I4);                  // STILL
      COMP(R5, R10);
      IF EQ JUMP 0xbf104c;                 // -> wr_ps_same.
      R6 = 0xc1;                     // it moved: still for so many blocks from here
.GLOBAL wr_ps_same.;
wr_ps_same.:
      R6 = PASS R6;
      IF EQ JUMP 0xbf1053;                 // -> wr_ps_kept.
      R6 = R6 - 1;
      DM(0, I4) = R6;
.GLOBAL wr_ps_kept.;
wr_ps_kept.:
      R1 = R13 AND R0;
      IF EQ JUMP 0xbf105f;                 // -> wr_pa_awake.
      R6 = PASS R6;
      IF NE JUMP 0xbf10d4;                 // -> wr_pa_clear.
      JUMP 0xbf10b7;                 // -> wr_pa_write.
.GLOBAL wr_pa_awake.;
wr_pa_awake.:
      R6 = PASS R6;
      IF NE JUMP 0xbf1105;                 // -> wr_pa_zero.
      R1 = R14 AND R0;
      IF NE JUMP 0xbf1105;                 // -> wr_pa_zero.
      I4 = R9;
      R2 = DM(0, I4);                  // what rendered last block
      COMP(R2, R3);
      IF GT JUMP 0xbf1105;                 // -> wr_pa_zero.
      R5 = 0xe0171e20;
      R5 = R5 + R8;
      I4 = R5;
      R2 = DM(0, I4);
      I4 = R2;                         // its track buffer
      R5 = 0x0;                        // 0.0
      R2 = 0x37800000;                 // 2^-16
      R10 = 0x20;
.GLOBAL wr_pa_peak.;
wr_pa_peak.:
      R6 = DM(I4, M6);
      F3 = F5 - F6;
      F6 = MAX(F6, F3);                // |x|
      COMP(F6, F2);
      IF GE JUMP 0xbf1105;                 // -> wr_pa_zero.
      R10 = R10 - 1;
      IF NE JUMP 0xbf1081;                 // -> wr_pa_peak.
      I4 = R8;
      R2 = DM(0, I4);
      R2 = R2 + 1;
      R5 = 0xffff;
      R2 = MIN(R2, R5);
      DM(0, I4) = R2;
      R5 = 0x5dc;
      COMP(R2, R5);
      IF LT JUMP 0xbf110b;                 // -> wr_pa_next.
      R13 = R13 OR R0;                 // parked from this block
      R2 = DM(0, I0);                  // its machine, kept: the frame word's half
      R5 = 0x0;
      COMP(R7, R5);
      IF EQ JUMP 0xbf10ac;                 // -> wr_pa_keven.
      R2 = LSHIFT R2 BY -16;
.GLOBAL wr_pa_keven.;
wr_pa_keven.:
      R5 = 0xffff;
      R2 = R2 AND R5;
      R5 = 0x200;
      R5 = R5 + R8;
      I4 = R5;
      DM(0, I4) = R2;
.GLOBAL wr_pa_write.;
wr_pa_write.:
      R11 = R11 + 1;
      R2 = DM(0, I0);
      R7 = PASS R7;
      IF EQ JUMP 0xbf10c8;                 // -> wr_pa_wreven.
      R5 = 0xffff;
      R2 = R2 AND R5;
      R5 = 0x40000;
      JUMP 0xbf10ce;                 // -> wr_pa_wr.
.GLOBAL wr_pa_wreven.;
wr_pa_wreven.:
      R5 = 0xffff0000;
      R2 = R2 AND R5;
      R5 = 0x4;
.GLOBAL wr_pa_wr.;
wr_pa_wr.:
      R2 = R2 OR R5;
      DM(0, I0) = R2;                  // MIDI for the unpack
      JUMP 0xbf110b;                 // -> wr_pa_next.
.GLOBAL wr_pa_clear.;
wr_pa_clear.:
      R5 = R13 AND R0;
      IF EQ JUMP 0xbf1105;                 // -> wr_pa_zero.
      R13 = R13 XOR R5;
      R5 = 0x200;
      R5 = R5 + R8;
      I4 = R5;
      R5 = DM(0, I4);                  // the machine it was parked on
      COMP(R2, R5);
      IF NE JUMP 0xbf1105;                 // -> wr_pa_zero.
      R5 = I0;
      R5 = R5 - R12;
      R3 = 0x25c48c;
      R5 = R5 + R3;
      I4 = R5;                         // the same word in stock's copy of the last frame
      R3 = DM(0, I4);
      R7 = PASS R7;
      IF EQ JUMP 0xbf10fe;                 // -> wr_pa_ceven.
      R5 = 0xffff;
      R3 = R3 AND R5;
      R2 = LSHIFT R2 BY 16;
      JUMP 0xbf1102;                 // -> wr_pa_cwr.
.GLOBAL wr_pa_ceven.;
wr_pa_ceven.:
      R5 = 0xffff0000;
      R3 = R3 AND R5;
.GLOBAL wr_pa_cwr.;
wr_pa_cwr.:
      R3 = R3 OR R2;
      DM(0, I4) = R3;
.GLOBAL wr_pa_zero.;
wr_pa_zero.:
      R2 = 0x0;
      I4 = R8;
      DM(0, I4) = R2;
.GLOBAL wr_pa_next.;
wr_pa_next.:
      R5 = 0x4;
      R8 = R8 + R5;
      R5 = 0x234;
      R9 = R9 + R5;
      R0 = LSHIFT R0 BY 1;
      R5 = 0x10000;
      COMP(R0, R5);
      IF NE JUMP 0xbf0f78;                 // -> wr_pa_voice.
.GLOBAL wr_pa_store.;
wr_pa_store.:
      DM(0x200e2c08) = R13;
      DM(0x200e2c0c) = R11;
      // FM TONE's phases, a parked voice's stepped on
      R11 = 0x0;                       // 4t
      R14 = 0x24137c;
      R15 = 0x200e2d40;
      R7 = 0x25566c;
      R10 = 0x10;
.GLOBAL wr_pp_voice.;
wr_pp_voice.:
      R5 = 0x200e2d00;
      R5 = R5 + R11;
      I4 = R5;
      R2 = R13;
      R13 = LSHIFT R13 BY -1;
      R1 = 0x1;
      R1 = R2 AND R1;
      IF NE JUMP 0xbf1174;                 // -> wr_pp_parked.
      R0 = 0x0;
      DM(0, I4) = R0;
      R5 = 0x200e2c40;
      R5 = R5 + R11;
      I0 = R5;
      R2 = DM(0, I0);
      R5 = 0x5db;                        // the block before it may park
      COMP(R2, R5);
      IF NE JUMP 0xbf11cc;                 // -> wr_pp_next.
      I0 = R7;
      R2 = DM(0, I0);                  // what rendered last block: FM TONE is 0
      R2 = PASS R2;
      IF NE JUMP 0xbf11cc;                 // -> wr_pp_next.
      R0 = 0x1;
      DM(0, I4) = R0;
      I0 = R14;
      I4 = R15;
      R2 = DM(-50, I0);
      DM(0, I4) = R2;
      R2 = DM(-17, I0);
      DM(1, I4) = R2;
      R2 = DM(16, I0);
      DM(2, I4) = R2;
      R2 = DM(49, I0);
      DM(3, I4) = R2;
      JUMP 0xbf11cc;                 // -> wr_pp_next.
.GLOBAL wr_pp_parked.;
wr_pp_parked.:
      R2 = DM(0, I4);
      R2 = PASS R2;
      IF EQ JUMP 0xbf11cc;                 // -> wr_pp_next.
      R0 = 0x2;
      DM(0, I4) = R0;
      I0 = R14;
      I4 = R15;
      R5 = 0xffffff;
      COMP(R2, R0);
      IF EQ JUMP 0xbf11ac;                 // -> wr_pp_add.
      R2 = DM(-50, I0);
      R3 = DM(0, I4);
      R2 = R2 - R3;
      R2 = R2 AND R5;
      DM(0, I4) = R2;                // its step over one block
      R2 = DM(-17, I0);
      R3 = DM(1, I4);
      R2 = R2 - R3;
      R2 = R2 AND R5;
      DM(1, I4) = R2;                // its step over one block
      R2 = DM(16, I0);
      R3 = DM(2, I4);
      R2 = R2 - R3;
      R2 = R2 AND R5;
      DM(2, I4) = R2;                // its step over one block
      R2 = DM(49, I0);
      R3 = DM(3, I4);
      R2 = R2 - R3;
      R2 = R2 AND R5;
      DM(3, I4) = R2;                // its step over one block
      JUMP 0xbf11cc;                 // -> wr_pp_next.
.GLOBAL wr_pp_add.;
wr_pp_add.:
      R2 = DM(-50, I0);
      R3 = DM(0, I4);
      R2 = R2 + R3;
      R2 = R2 AND R5;
      DM(-50, I0) = R2;
      R2 = DM(-17, I0);
      R3 = DM(1, I4);
      R2 = R2 + R3;
      R2 = R2 AND R5;
      DM(-17, I0) = R2;
      R2 = DM(16, I0);
      R3 = DM(2, I4);
      R2 = R2 + R3;
      R2 = R2 AND R5;
      DM(16, I0) = R2;
      R2 = DM(49, I0);
      R3 = DM(3, I4);
      R2 = R2 + R3;
      R2 = R2 AND R5;
      DM(49, I0) = R2;
.GLOBAL wr_pp_next.;
wr_pp_next.:
      R0 = 0x4;
      R11 = R11 + R0;
      R0 = 0x240;
      R14 = R14 + R0;
      R0 = 0x10;
      R15 = R15 + R0;
      R0 = 0x234;
      R7 = R7 + R0;
      R10 = R10 - 1;
      IF NE JUMP 0xbf112e;                 // -> wr_pp_voice.
.GLOBAL wr_pa_out.;
wr_pa_out.:
      R0 = DM(0x200e2cb8);
      I0 = R0;
      R0 = DM(0x200e2cbc);
      I4 = R0;
      R0 = DM(0x200e2c80);
      R1 = DM(0x200e2c84);
      R2 = DM(0x200e2c88);
      R3 = DM(0x200e2c8c);
      R5 = DM(0x200e2c90);
      R6 = DM(0x200e2c94);
      R7 = DM(0x200e2c98);
      R8 = DM(0x200e2c9c);
      R9 = DM(0x200e2ca0);
      R10 = DM(0x200e2ca4);
      R11 = DM(0x200e2ca8);
      R13 = DM(0x200e2cac);
      R14 = DM(0x200e2cb0);
      R15 = DM(0x200e2cb4);
      R4 = 0x268438;                   // the load entry_mark's JUMP displaced
      JUMP 0x1c9fbc;                   // back to the call
.wr_park..end:
