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

### SILT: the per-sample map and candidates (a read of the profile, 2026-12-18; unmeasured until each is built)

The bench voice is FIBER (MATL 0), 1 player, hpch 0. `s_render` 18,978 a block; tanh 1,472 (46 a sample), sb1 684,
o_sinf 540, exp2 + recip ~500.

| asm lines | % | program.py | what |
|---|---|---|---|
| 23270-369 | 5.0 | 2250-77 mirror(True) (330 a block); 1619-46 deadline; 1588 dead test; 1522-41 | the sample's header |
| 23370-569 | 18.6 | 1717-18 -> rdc 1654-90 (x2); 1719-89 | s_fiber: a0/a1 delay reads, lp, bow, breakup, slip |
| 23570-869 | 16.1 | 1805-90 | grit, contact, crackle, wrc x2, squeal, the air |
| 25270-669 | 22.0 | 2312-2498 | s_players (rd, slp, upright, pth, stk, write) |
| 25670-869 | 22.9 | 2579-2656 | the body's 4 resonators, FORM, follower, AMP, tanh |
| 25870-969 | 4.8 | 2657-81, mirror(False) | output, NaN test, copy back |

Bit-exact candidates (estimated per block; each to be built alone, measured with fprof, and checked with `silt`):
1. body + FORM as `par` multifunction (2581-2622): ~450, ~-75 B (operand order flips are commutative: exact).
2. tanh: the leaf keeps x in F0 and loads 2.0 once (~130, FASCIA gains too), or inline in s_tail (~450, ~+200 B).
3. dead stores/reloads in s_fiber (1751, 1764/1815, 1830/1838, 1843-46; `fz(y)` 1523, `fz(exv)` 1540): ~320, ~-50 B.
4. the rd caches primed once a block (rdc 1684-85, players 2361-62): ~290 (medium risk: sample 0's r1).
5. line-base arithmetic in rdc/wrc (1668-70, 1703-05): ~256, ~-40 B.
6. the deadline test every 8 samples (4 x 8 loops): ~170 (safety path: needs the kill scene).
7. the player loop: pa in F9, `R0 = R0 - 1`, upright's PASS: ~160 a player.
8. `FLOAT Rm` without R12, PASS-tests for block-constant compares: ~220.
Together about 2,300 a block (~10 %). Bytes: the s_silt modes' 6-way unroll as a loop ~1.3-1.5 KB (costs cycles on
SILT-material voices); `FLOAT Rx BY R12` with R12 = 0 at 129 sites ~0.5-0.8 KB (FASCIA too).

### SILT step 1: `program.BODY_PAR` (2026-12-18, on)

The body's four resonators as multifunctions (`dsl.par`): the same nine float ops a mode on the same operands (two
products' factors swapped: exact), a mode's `im` and `bo += im` riding in the next mode's first two multiplies, bo in
F11. 64 instructions a sample -> 50. **Measured** (fprof SILT, ringing): 26,116 -> **25,668** a block (-448, -1.7 %).
fascia.asm 36,852 -> 36,838 instructions but **+2 bytes** (162,556: 4 free): a multifunction takes the 48-bit
encoding where a single op gets a short one. Runner: `silt` (bit for bit against live.SlotVoice, its negative control
told apart), `silt4`, `sstress`, `soak` PASS.

**Learned:** the DSL already leaves out a constant load when the register holds that constant (`dsl._const`'s
`known`), so "the same constant loaded again" (the read's candidate 2 for `_recip_body`'s 2.0) is not in the
object: built, measured 0 instructions, reverted. Any multi-destination instruction (`par`) clears `known`, so a
`par` can bring back a constant load after it; measure every change.

### SILT step 2: FIBER's dead scratch words (`FIBER_DV_REG`, `FIBER_A1_REG`, 2026-12-18, on)

FIBER's `dv` was stored to scratch and reloaded with F9 still holding it (the bow table and `_recip_body(11, 0, 10)`
between touch F0, F10, F11, R12 only); the other `dv` writers are other materials that set it first. `a1` (rdc's
result, F9) had one reader, `nr`: it now reads F9, and `rdc(..., keep=False)` leaves its store out. -4 instructions a
sample. **Measured:** 25,668 -> **25,540** a ringing block (-128); fascia.asm 162,556 -> **162,534 (26 free)**.
Runner: silt (bit for bit), silt4, sstress, soak PASS with each switch on (dv alone, then both).

### SILT step 3: `LINE0_SKIP` (2026-12-18, on)

`wr`, `rdc`, `wrc` and `rd_word` added `4 x line_off` to the line base even for line 0 (`R12 = 0; R7 = R12 + R7`):
left out there (integer addresses; the DSL's constant tracking is cleared at every label and jump, so a skipped load
leaves no stale assumption). **Measured:** 25,540 -> **25,412** a ringing block; fascia.asm 162,534 -> **162,498
(62 free)**. Runner: silt (bit for bit), silt4, sstress, soak PASS.

**SILT so far (steps 1-3): 26,116 -> 25,412 a ringing block (-704, -2.7 %), fascia.asm -56 bytes.**

### Step 4 (every walk engine but FASCIA): `fascia.program.IVLOOP_DEC` (2026-12-18, on)

`FP.ivloop` (the scratch-counted loop every walk engine calls: SILT, ORGAN, LIGATURE, JUNCTION, CONTOUR, SPALL,
STRATA, CONTACT, PLATEAU, DIGIDRUM) stepped its count as `R12 = 1; R0 = R0 - R12`, from before the DSL had
`R0 = R0 - 1` (`_step_down`). Same R0 and flags; R12 differs after, but the loop's jump clears the constant tracking,
so no code after relies on it. **Measured:** with the step in every engine, FASCIA included: -78 instructions,
-312 bytes, every engine's bit-exact step (fascia organ silt ligature junction contour spall strata contact chorus)
plus fstress stress soak sanitize PASS, **but fstress B's worst block 0.795 -> 0.798** (average instructions 281,972 ->
281,967: the guard admitting differently with cheaper FASCIA loops, not slower code). FASCIA's margin is not spent on
bytes, so FASCIA's own loops keep the old step (`not isinstance(self, FP)`): **fascia.asm 162,498 -> 162,230 (330
free)**, fstress A 0.517 / B 0.795 unchanged; fascia stress soak glass route mverb PASS.

**Room so far: 4 free this morning -> 330 free.**

### Step 5 (2026-12-18): SILT's six modes as one loop (`silt.program.MODES_LOOP`)

`s_silt` (SILT's sample, material 1) ran its six resonant modes as six copies inside the per-sample loop. Only the
excitation is gated (`kk < nm` and `d != 0`); every mode rotates its phasor and adds to `acc` on every sample, so the
loop runs six times with the gate inside (kk = 6 - R10). `modes_loop`: I1 walks `mc` (`ms` and `wpos` at fixed word
offsets from it, post-modified on the first load), I4 walks the voice's `md` pairs (store re post-modified, load im
post-modified), R10 counts. The walk keeps I0, I3, I5; I1 and I4 are SILT's scratch index registers (set fresh before
every other use); the body leaves R10 and R11 alone (`u1r` clobbers F0 and R12..R15). Each mode's float operations
are the copies', in their order. **Measured:** fascia.asm 162,230 -> **161,138 (1,422 free)**; a ringing SILT voice
25,412 -> **25,315** cycles a block in the runner. silt (bit for bit), silt4, sstress PASS. *Not seen by the runner:*
the loop's taken jump, 6 a sample (192 a block); if each costs a few cycles on the unit, the block is a few hundred
cycles dearer than measured, still about the morning's 26,116 or less.

**Room so far: 4 free this morning -> 1,422 free.**

## ORGAN (2026-12-18)

First profile (`FPROF_MACH=ORGAN`, its bench panel, 40 blocks): **16,990 cycles a sounding block**: `o_rank` 8,965
(53 %: six sounding ranks; 5,317 instructions and 384 DDR table reads, about 3,650 cycles of it), `o_render` 5,968
(36 %: the sample loop, about 160 instructions a sample, most of it the expression compiler storing and reloading
the noise SVF's words), `obi` 627, `half` 365, `o_exp2` 361.

### Step 1: the sample's core in registers (`organ.program.CORE_REG`)

`core_reg`: the noise SVF (v3, v1, v2, ic1, ic2), the air low-pass and the mix (y + chiff + air, x tot x TRIM) with
the same operations in the same order, the intermediates in F1..F11 instead of tmp0/tmp1/g/lv. Those four words are
not stored: every later reader sets them first (post_sample's edge and mix_pipe, the next block's ranks). The
switch off generates the earlier fascia.asm byte for byte (render split into core_words / bound_out / _render_end).
**Measured:** 16,990 -> **16,414** a block (-576, -3.4 %); fascia.asm 161,138 -> **161,060 (1,500 free)**; organ
(every case max |dsp - live| 0) PASS.

Candidates next (unmeasured): the ranks' per-rank setup (about 250 instructions a rank through the compiler, six
ranks); the three sample pointers stepped in memory (12 instructions a sample; one pointer and two block deltas:
about 6); the table reads: two DDR reads a sample a rank (a 257th guard word per table would drop the wrap's AND and
one address, about 5 instructions a sample a rank, but the tables' stride and the image's room are against it).

### Step 2: a 257th word in each pipe table (`organ.program.TAB_GUARD`)

Each of the fifteen 256-word pipe tables (5 stops x 3) carries a copy of its first word after its last
(`TAB_STRIDE` 257; the tables over the link grow 60 bytes). A sample's second read, at (i0 + 1) & 255, becomes the
word after i0's: the same value, so bit-exact, without the wrap's AND and a second address (5 instructions a sample a
sounding rank, in both the plain and the crossfade loop). The tables' offsets are x 1028 (`_tab_off`: x 1024 + x 4).
The mixture pipes still read with the mask (into the 257-stride tables: the same words). The switch off generates the
earlier fascia.asm byte for byte. **Measured:** 16,414 -> **15,535** a block (-879, -5.4 %; o_rank 8,999 -> 8,112);
fascia.asm 161,060 -> 161,040. ORGAN today: 16,990 -> 15,535 (-8.6 %).

(test_organ_program's `test_the_tables_are_current_and_shipped` (its last line: FASCIA's tables before ORGAN's, true
until v0.49 moved them) and `test_garbage_state_starts_clean` fail on the base tree too; that file is not in the
gate's unit list (the runner's `organ` step is ORGAN's check). To fix separately.)

## JUNCTION's profile (2026-12-19, the fresh-eyes lead 1; nothing changed)
`FPROF_MACH=JUNCTION FPROF_JTYPE=CYMBAL FPROF_JHEAVY=1` (rprof's heavy panel): strike 92,436, ringing ~64,800 a block:
`j_render` 51,000 (79 %), `recip` 7,168 (11 %: `sat()`'s x(27+x^2)/(27+9x^2), ~7 calls a sample, data-dependent: an
exact division, bit-exact to the model, cannot leave the loop without a model change), the walk's glue 5,900.
`FPROF_LINES=rt:j_render`: one loop (`wr_fs_loop_2787`, the networks' scattering, already register code) is 19,200
instructions a block (600 a sample); its xorshift builds each XOR from three instructions because the stock corpus has
no XOR form (dsl.xor). Next, if taken: a cheaper saturation behind a switch with a measured likeness (one RECIPS seed +
one Newton step), or the scattering loop's per-junction loads hoisted. Not started: JUNCTION stays as it is for 0.62.

## HEADROOM (2026-12-20)
The owner's roadmap for capacity and reliability: `docs/roadmap/headroom/README.md`; its measured results go in
`docs/roadmap/headroom/RESULTS.md`. Engine work here counts against its measure (intended notes that sound).

## 2026-12-28: SILT's output passes in L1 (`silt.program.TAIL_L1`)
TAIL_PASS (2026-12-23) made the output stage passes over the block, but in the slot's buffer, which is in DDR: 320 of a ringing block's 550 DDR accesses. They now work on a row of 32 words in L1 and the last
one writes the buffer. The same words, bit for bit. `fprof` SILT, block 29: 23,083 -> 20,045 cycles (instructions 16,346 -> 16,348, DDR 518 -> 198). `FPROF_MEM=DDR` (or `L2`) now names the lines that wait.
A trap in `fprof`: it subtracts an idle slot's frame, and an idle SILT clears its lines for its first 24 blocks: read a SILT's cost after block 24 only.

## 2026-12-28: SILT's sample loop in passes (built: `silt.program.SPLIT`, `LEAN_STRING`)
FIBER in SOLO with one player: 15,438 instructions a block in `s_render`, of them about 9,900 in one loop of 32 turns (310 a sample) that loads and stores every state each sample and tests settings that are the
block's. The string is the only part with feedback inside the block. Nothing after it (the four high-passes, the air, the players, the mix, the follower) feeds it, so each can be a pass over the block:
1. the string alone, its rows out: y (a0), nz, exv, bow (four rows of 32; about 130 words of L1 are free after TAIL_L1);
2. the high-passes and the air, states in registers. hx2, hx3, hx4 always equal h1, h2, h3 after a sample (live.py 713..), so five states, not eight: about 14 instructions a sample for 35;
3. each player over the block (loops exchanged). They read only yprev or exv, never each other; sacc is summed in the same player order into a row, so the bits hold;
4. then the string itself with its two line pointers, bow, lp and the slope and offset in registers.
Left on the loop of today: SWARM and the ensemble modes, `crk` over 0 and the squeal (they share a noise stream, or read the line back), and SKIN, SILT and FLUID.
To settle first: the deadline's looks at 8, 16 and 24 samples. They bound what runs past HARD, so the passes run on 8 samples at a time, or each pass gets its own look (dlall and dtail judge it).
Judged by both clocks: `fprof` (memory charged) and lsoak's (instructions only).
**Built (steps 1 to 3), FIBER in SOLO with any number of players:** the squeal and `crk` stay in the string's loop, so they need no exception. The deadline is looked at in the string's loop as before and once after
all passes; the passes themselves run unlooked, over the samples kept (dlall and dtail judge that). `fprof` SILT, block 39: 20,045 -> **18,121** cycles, instructions 16,348 -> **14,424**. Bit for bit: SILT's own
cases, 8 random patches in the unit step, 60 more once.
**Step 4 (`LEAN_STRING`):** nothing in the noise, the bow, the grit, the pulse or the crackle hears the string, so they are passes before it; the string keeps lp, f_ax, f_ay and its lines' last reads in registers and
runs to the next deadline look (8, 16, 24) or line end without a test. Two conditions became arithmetic that is exact: the breakup x (1 + 0 nz) and the contact min(1, |bow| 60 + 1). Left on the general loop: a block with the
squeal, or with a crackle and a pulse at once (2 to 3 % of blocks over random patches). The lines' clear now puts both write indices at 0 (SKIN and FLUID move one alone), which silent lines do not hear.
`fprof` SILT, block 39: 18,121 -> **16,064** cycles, instructions 14,424 -> **12,367** (this morning 20,045 and 16,348). Bit for bit: SILT's cases, 105 random patches, FIBER after each other material.

## 2026-12-28: STRATA's EROD in a slow attack (`strata.live.ERO_HOLD`; REVIEW-v0.62-t18 D1)
0.62-t18 let a partial slew only past its attack, so on a slow BRTH every erosion switch in the swell still clicked. Now a partial may slew from the block its erosion changes until its level has arrived, wherever that
falls. The model's energy above 6 kHz against 0.62-t17, note 60: EROD 110 in a 0.76 s attack -15.1 dB (0.62-t18: 0), in a 1.86 s one -14.0 (0), EROD 60 -6.6 (0); past the attack as 0.62-t18's; the level within 0.05 dB.
An attack with no switch in it is the same to the bit. Renders: the bench's `renders/2026-12-28-strata-erod-swell/`. Two words a partial (ew, es).
