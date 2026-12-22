# JUNCTION's five network types, cheaper (2026-12-22; plan, nothing built)

Why: docs/stability/SCOREBOARD.md. JUNCTION's KICK, SNARE, HAT, CLAP and TOM strike at 45,163 to 72,753 cycles and hold 25,812 to 53,871 (rprof);
two of them are 45,000 of the 123,000 cycles the 8-track pattern needs.

Measured (rprof dumps, ringing blocks 30..39; KICK less CYMBAL 2, which shares everything but the network), after stage 1: KICK alone adds 18,253 instructions
a block. Its branches 6,240, its nodes about 260, the per-sample wrapper about 6,000, the rest once a block (the rotation coefficients about 1,900).
**Corrected 2026-12-22 18:06:** this page first said 12,700 for the wrapper (60 %). That count held the idle frame's own per-sample code in the same address range.

Tried on the model and rejected: KICK as its three resonances with its one junction left out. Third-octave bands move by up to 14 dB.

Stages, each measured before the next:
1. **The saturations, DC blocker and output in registers: built** (`program.WRAP_FAST`), bit for bit (108 tests). Saves **928 instructions and 928 cycles a block** on KICK,
   SNARE and CLAP alike (KICK 45,163 -> 44,235 at the strike, 25,812 -> 24,884 held). The estimate had been 10,000.
1b. The rest of the wrapper and the linear branches (39 instructions each a sample), still bit for bit. No estimate until one is measured.
2. The strike block (`trig`, knobs read and scaled: KICK 45,163 against 30,466 the block after): what can move off it, bit for bit.
3. The junction edges of SNARE, HAT and CLAP (CLAP's branches: about 33,000 of its 44,319 instructions): first bit-exact; a changed model only within a
   measured likeness, the old one behind a switch, with old and new renders for the owner.
Check after each: test_junction_program (bit for bit), rprof, the two busy patterns by LOST.
