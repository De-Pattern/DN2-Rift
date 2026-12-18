# The engine work: every walk engine lean, as FASCIA was (2026-12-18 on)

The owner, 2026-12-17: "do this same type of work on all of our engines, including SMEAR". The method is FASCIA's
(`docs/stability/fascia-lean.md`): profile first; bit-exact speed-ups first, each checked by the engine's own runner step
bit for bit; model changes only behind a switch with a measured likeness; the old code kept behind its switch.
Order (the handoff): SILT, ORGAN, JUNCTION, STRATA, SPALL, LIGATURE, CONTOUR; SMEAR (its own `smear.asm`) for DSP time.

**The two limits.** The walk's engines share `fascia.asm`'s L2 span with FASCIA: 162,554 of 162,560 bytes after F86
(6 free). DSP time: `fstress` B 0.795 against 0.8. A change that frees bytes at the cost of cycles (rolling an unrolled
loop: the DSL's loops are software loops, a decrement and a jump an iteration) is a trade to decide per engine, with its
numbers, not by default.

## The profiler

`fprof` takes `FPROF_MACH` (2026-12-18): FASCIA (default; `FPROF_PATCH`), SILT, ORGAN, LIGATURE, JUNCTION
(`FPROF_JTYPE`, default SNARE), CONTOUR, SPALL, STRATA, each one slot at its bench panel (`_prof_frames`), struck on
block 2. `FPROF_N` blocks; `FPROF_LINES=rt:NAME` the hottest labels of one routine; `FPROF_DUMP=FILE` the last block's
PC counts (sw address -> count) for offline work: `out/prof/lines.py DUMP FROM_LABEL TO_LABEL WINDOW` (in the
worktree, not committed: a 30-line helper) buckets a routine's asm lines by count.

    FPROF_MACH=SILT FPROF_N=34 FPROF_LINES=rt:s_render <pypy> scripts/sharc_waverider_m5.py ... --steps fprof

## SILT (first measured 2026-12-18, perf/engines 4159270b)

- A SILT slot's first note waits for its lines to clear: the voice starts sounding on block 24 after a strike on
  block 2 (profile 30+ blocks).
- One voice at the bench panel (`SB.panel_knobs()`, note 55): **27,725** on its first sounding block, then **26,116**
  ringing, falling to 26,052 (instructions about 22,300, L2 487, DDR 198), before K.
- By routine (block 33): `s_render` 22,798 (87.5 %), `tanh` 1,472, `sb1` 714, `o_sinf` 540, `exp2` 280, `recip` 224.
- About **700 instructions a sample**, nearly all single-op (`F6 = F4 * F2;` then `F7 = F5 * F3;` ...): none of
  SILT's per-sample code uses the multifunction form (`dsl.par`) that FASCIA's `run_body` does.
- `s_render` spans fascia.asm lines 18,670..26,097 (the `render` method: `blk_gesture`, `blk_pitch`, `blk_coefs`,
  `blk_materials`, `blk_players`, then `samples()`). The per-sample cost sits in two ranges of the asm: about
  23,270..23,870 (45 %) and 25,270..26,000 (45 %). The body's four modes (`program.py` "the body, FORM, the follower":
  16 instructions a mode, 64 a sample, about 2,050 a block) are the single hottest stretch (14 % at the bench panel).
- `par` constraints (dsl.py): a multiply's operands F0..F3 x F4..F7, an ALU op's F8..F11 and F12..F15, a transfer
  only `DM(Ii, M6)` post-modify, never through I4. The body's modes packed in place save 2 instructions a mode
  (about 256 cycles a block, 1 %): small. The larger wins are where a per-sample value is block-constant, and the
  sections' register allocation redone so muls and adds pair.

### Next for SILT

1. Map the two hot ranges to `samples()`'s sections (`compute_s`, the players, `s_silt`/`s_fluid`/`s_fiber`/`s_skin`
   per MATL, the body, FORM, the follower, AMP, the clip) with per-section counts, at two or three panels (MATL and
   MODE change the path).
2. Bit-exact: hoist block-constant products where the operation order is kept (a value computed the same way once a
   block, not reassociated), registers for words read every sample, `par` where a section's allocation allows.
3. Room: unrolled `for kk in range(...)` sections (the body's 4, the modes' 6) as loops only where the cycles allow.
4. Each step: the runner's `silt`, `sstress`, `silt4`, `soak`, `fstress`, `stress`; fascia.asm's size.
