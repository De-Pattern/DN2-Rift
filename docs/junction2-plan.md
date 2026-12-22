# JUNCTION's five network types, cheaper (2026-12-22; plan, nothing built)

Why: docs/stability/SCOREBOARD.md. JUNCTION's KICK, SNARE, HAT, CLAP and TOM strike at 45,163 to 72,753 cycles and hold 25,812 to 53,871 (rprof);
two of them are 45,000 of the 123,000 cycles the 8-track pattern needs.

Measured (rprof, RPROF_HIST and RPROF_DUMP, ringing blocks 30..39): KICK 21,028 instructions a block: about 7,300 in the network (its branches 6,240, nodes 1,024)
and about 12,700 in the per-sample wrapper all five types share (JG.render: two saturations, the DC blocker, the deadline, the retrigger fade, the peak,
the sample counter, most of it through scratch words in memory).

Tried on the model and rejected: KICK as its three resonances with its one junction left out. Third-octave bands move by up to 14 dB.

Stages, each measured before the next:
1. **The wrapper in registers**, the same float operations in the same order: bit for bit today's sound. Estimate, not measured: 10,000 instructions a block
   less on each of the five types.
2. The strike block (`trig`, knobs read and scaled: KICK 45,163 against 30,466 the block after): what can move off it, bit for bit.
3. The junction edges of SNARE, HAT and CLAP (CLAP's branches: about 33,000 of its 44,319 instructions): first bit-exact; a changed model only within a
   measured likeness, the old one behind a switch, with old and new renders for the owner.
Check after each: test_junction_program (bit for bit), rprof, the two busy patterns by LOST.
