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
1c. **KICK and TOM at half rate: built** (`live.HALF_LOW`; False: as before), as HAT's network since v0.53, when none of the hit's rotations passes 1,000 Hz with its DROP
   (faster hits keep the full rate), the DC blocker's pole kept at 25 Hz. The DSP equals the model bit for bit (136 tests).
   Likeness to the full rate, 141 random settings that take the half rate: level within 0.33 dB; the worst third-octave band within 40 dB of the loudest off by 0.6 dB (KICK) and
   0.5 dB (TOM) at the median, 1.7 dB at 90 %, 6.3 dB at most, on a band 33 dB down. In that draw 22 of 90 KICKs and 17 of 90 TOMs keep the full rate and its cost.
   Found on the way: the half rate's sample history put a click (up to 0.43 of full scale) past the retrigger's fade; cured, and the retrigger test now looks at the first five samples.
   rprof, strike / held: KICK 45,163/29,856 -> 36,748/21,220; TOM 50,792/33,871 -> 40,603/23,387 (stage 1 included).
   SNARE and CLAP tried the same way and rejected: the worst band moves by about 7 dB at their defaults (CLAP's own spread from hit to hit is 3 dB).
1d. **The branch rotation packed: built**, bit for bit: KICK 240, SNARE 672, CLAP 768 cycles a block less. KICK now 36,508 at the strike, 20,980 to 18,968 held.
   None of 1 to 1d changes the notes lost on the busy patterns (SCOREBOARD.md). **Not the strike block either** (2026-12-23): a kick struck again with the same knobs costs 14,800 to 18,000 on its first block. The guard's reserve is what refuses it.
1e. **The random draw only where it counts: built** (`live.LAZY_DRAW`, 2026-12-24; False: as before). A junction branch drew a random number every sample; a conducting one never used it and one under its lower
   threshold passes nothing. Left out on 94 to 100 % of them. Instructions a block at the defaults (the model's run mode): SNARE 15,982 -> 14,594, HAT 16,070 -> 14,525, CLAP 17,547 -> 14,615; KICK 8,251 -> about 8,100,
   TOM about the same. The DSP equals the model bit for bit. Only the random sequence differs from the old engine: 20 of 25 random settings identical in every third-octave band, the rest within the old engine's own spread from seed
   to seed (CLAP at its default over 8 seeds: median band 0.26 dB, worst 1.9 dB; two old seeds differ by up to 4.7 dB).
1f. **A hit with the last hit's knobs and another note or velocity: built** (`program.RENOTE`, `live.TUNE_LAST`, 2026-12-24; False: as before). Only the branches' rates and the injection are worked out again; the note's
   pitch now multiplies after the knobs' rows (the same product but for its rounding). Strike, instructions (run mode, defaults): KICK 17,977 -> 10,955, SNARE 26,547 -> 18,711, CLAP 28,246 -> 21,831. A moved knob still costs
   the whole hit (about 450 more than before). Checked bit for bit over 45 random panels with other notes, velocities, a knob moved and put back, and KICK and TOM notes across the half-rate line.
(Low priority since 2026-12-23: matters only when the knobs or the note change between hits.)
2. The strike block (`trig`, knobs read and scaled: KICK 45,163 against 30,466 the block after): what can move off it, bit for bit.
3. The junction edges of SNARE, HAT and CLAP (CLAP's branches: about 33,000 of its 44,319 instructions): first bit-exact; a changed model only within a
   measured likeness, the old one behind a switch, with old and new renders for the owner.
Check after each: test_junction_program (bit for bit), rprof, the two busy patterns by LOST.
1g. **A ringing drum writes back only the words that change: built**, bit for bit (`program.BACK_LEAN`, 2026-12-27; False: as before). Of a voice's 230 words, 132 are the hit's constants (edges, rates, thresholds), copied back to L2 unchanged on
   every block. fprof, held: KICK 11,895 -> 11,001 cycles a block, HAT 19,129 -> 18,235 (894 each: 392 instructions, 132 L2 writes). The shared walk around a voice was 4,160 of KICK's cycles, most of it these copies.
   The 64-bit copy (`dsl.LW_COPY`) stays off: Analog's manual was asked for again and its server did not answer.
1h. **The copies two words a turn: built** (`program.COPY_TWO`, 2026-12-27; False: one). fprof, held: KICK 11,001 -> 10,759, HAT 18,235 -> 17,993, CYMBAL 2 6,263. Bit for bit in run mode (143 tests); the runner's `junction` scene had no
   mismatch up to HAT's page 3 when its time ran out, to be run whole.
