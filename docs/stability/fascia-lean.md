# FASCIA lean: one voice at a fraction of today's cost (2026-12-16)

Owner, 2026-12-16: "what do we need to do in order to determine the cause of the single fascia voice size and how to
trim that down? ... test a full rewrite with cpu in mind ... you have permission ... if its close enough in sound, you
can even push it in the normal build ... back everything up and keep good notes of EVERYTHING."

Branch `perf/fascia-lean` (from `stab/v0.61` `c802c79f`). Every change sits behind a switch whose default keeps
today's engine until the change is measured; the old code is never deleted (CLAUDE.md: "a feature replaced keeps its
previous implementation behind a switch").

## Why one voice is so dear (measured)

The owner's unit (calibration 2026-12-16): a ringing vibraphone voice 60,440 cycles a block, its strike 79,000; the
runner agrees (K 1.28). On his unit ENTRY = 20,700 + 12,620 x stock slots, so with 12+ stock slots a FASCIA strike
never fits (auditor report 30, F78).

`fprof` (the runner, 03_vibraphone, note 60; instructions + memory, before K), block 3..5 (ringing, exciter still on):

| routine | cycles | share | what |
|---|---|---|---|
| run_body | 11,658 | 21 % | 32 modes (VIBE 16 + TUBE 16) x 32 samples, already in the SHARC's multifunction form |
| coeffs (+ exp2 3,040, cosp 660, expm1 640, tab ~1,400) | ~14,300 | 26 % | every mode's frequency, decay, shape, gain, every block |
| run | 7,066 | 13 % | the voice's own glue (jloops) |
| gen + ggauss + exc_block | ~12,000 | 22 % | the exciters, for their first ~79 blocks (DEC 20: (4 x 0.0106 + 0.01) s) |
| post, tanh, wr_fsc, vbi... | ~6,000 | 11 % | the post stage, the frame's write |

Total about 54,000 a block (x 1.28 on the unit). The coefficients are recomputed for every mode every block because
VARY's drift and BEND's glide move every mode a little every block, and the coefficients live in the block's scratch,
not in the voice.

## Stage 1: LEAN coefficients (`live.LEAN`, `program.LEAN`)

- Every block, every mode: its frequency (rg x (1 + drift) x f0 x bend), sin, cos (s2, sw), k from the kept q, b from
  the kept amp. BEND's glide and the chirp stay exact every block.
- A quarter of the modes a block (mode i when (i + block) % 4 == 0): the drift (4 blocks at once: x 0.995^4, one
  draw x 2) and the decay q (MATL, LPG's loss).
- Kept from the last full block: rg = 2^(GEOM L), amp = shape x gain.
- Full (every mode, as today) on: the strike, a retune (TUNE/GEOM moved), MORPH on, a driven exciter running (BOW,
  BLOW), and every block of a split body (MEMB, PLATE, CHIME, BELL, GLASS, STRING: their twins use offs and mult).
- The DSP keeps rg, q and amp in the mode record's offs, mult and og words, which a non-split body with MORPH off
  never reads (the full path treats offs as 0 and mult as 1 for a non-split body).

Likeness (model, `scripts/fascia_lean_likeness.py`, log-spectral distance over 2 s, notes 48/60/72):

| | today seed 1 vs today seed 2 | LEAN vs today, same seed |
|---|---|---|
| vibraphone 48 | 7.93 dB | 1.59 dB |
| vibraphone 60 | 6.10 dB | 1.65 dB |
| vibraphone 72 | 3.69 dB | 0.97 dB |

LEAN differs from today far less than two notes of today's engine differ from each other (VARY's own randomness).
A first try (frequency staggered too) decayed up to 8 dB faster: the two bodies' tuning against each other is what
the vibraphone's sustain rests on, so the frequency stays every block. Recorded so nobody tries it again.

### Stage 1 measured (the runner's fprof, 03_vibraphone note 60, `perf/fascia-lean`)

| block | before (c802c79f) | LEAN | |
|---|---|---|---|
| strike (block 2) | 72,137 | 73,652 | +1,515 (keeping rg, q, amp) |
| ringing (blocks 4..7) | 53,835 | 44,229 | **-9,606 (-18 %)** |

coeffs + its leaves: about 14,300 -> 5,600 a ringing block. The DSP equals the model bit for bit with LEAN on and off
(`test_fascia_program.py::test_lean_both_ways_bit_exact`, and the whole file with LEAN on: 39 + the new ones pass).

**Code room.** fascia.asm grew 1,062 bytes (162,550; the span was 161,792 with 256 to keep). Two changes made room:
- `dsp.FSC_L2_LOAD` 0x200BB800 -> 0x200BB400 and `SMEAR_LANE0_L2` (mverb's L2 lines) 0x200B7800 -> 0x200B7400 with it;
  mverb's save area follows (0x200B7300); perc.asm's end + 128 B is 0x200B722A, under it. +1 KB for fascia.asm.
- MATL's a1/a2 computed once in `coeffs` for both paths (`matl_a`): -106 bytes.
fascia.asm is 162,444 bytes, 372 free of the new span (256 to keep).

## Stage 2: QUIET_STRIKE (`live.QUIET_STRIKE`, `program.QUIET_STRIKE`)

STRIKE's contact noise decays as en x cn (time constant DEC x 0.25) but was drawn until the float flushed (1e-10)
and the exciter ran to its n_end (DEC x 4 + 10 ms: 79 blocks at DEC 20). Now en is set to 0 once en x cn < CFLOOR
(1e-6, -114 dB under OUT), and a STRIKE (no ATK window, no TZFM burst) past its pulse with en 0 is done at the end of
that block. The vibraphone's exciter ends after 40 blocks instead of 78; the likeness above is unchanged (it is in it).

| fprof, 03_vibraphone note 60 | before | stages 1 + 2 |
|---|---|---|
| strike block | 72,137 | 74,089 |
| blocks 1..40 (27 ms) | 53,835 | 44,615 |
| from block 41 (the long ring) | ~40,000 (exciter to block 78 at ~53,800) | **30,170** |

fascia.asm 162,558 bytes: 258 free (256 to keep). The room is the next limit: see "Code room" above.

## Stage 3: FAST_GLUE (`program.FAST_GLUE`; bit for bit, the model unchanged)

The block's glue loops were the compiler's jloops (a scratch-word counter, 4 to 5 instructions an iteration, and
every operand through scratch). As register loops (`rloop`: I1/I2 read, I4 write, R10 the count; I0, I3, I5 never
moved, the walk's rule): B's input (XB = X (+ BZ/2)), its coupling (one loop: XB = (1 - coup) XB + (coup clip(OA))
0.5 and any OA != 0), ob_prev, Y = OA + OB (+ BZ), the DC block (x1, y1 in registers). The flush and the walk for the
largest |y|, |d| as a record scan (`mscan`, no mloop overhead, magnitudes as bits). fascia.asm got 366 bytes
smaller (162,082: 734 free).

| fprof, 03_vibraphone note 60 | before | stages 1 + 2 + 3 |
|---|---|---|
| strike block | 72,137 | 71,722 |
| blocks 1..40 | 53,835 | 42,250 |
| the long ring | ~40,000 | **27,803** |

### Stage 3b (bit for bit)

- `read_frame` (the 32 knobs every block) in registers: SLOT through I4, QOFF through I2 (put back), k146 in R8.
- The output's soft clip: the tanh leaf's operations inline in a register loop (no call, no scratch spills).
- run_body loads og and og_prev only when MORPH's weights are on (ramp != 0).

## Stage 4: L2_TABLES (`program.L2_TABLES`; bit for bit)

FASCIA's tables (299 words: LOG2R, KIND, SLOT, QOFF...) and the walk's sine (322 words) were read from DDR (10 cycles
an access on the cost model: 64 a block for the knobs, 192 on a strike for the modes' shapes). They are copied once,
on the walk's first block with the link's tables in, into `dsp.FSC_TABLES_L2` (0x200A6000, the Monomachine scratch's
free, zero-loaded room after the DT2 reader's copy; the flag word after them, 0x200A69B4, holds TABLE_MAGIC); the
walk's not-ready path clears the flag. `Layout.tables` / `.sin` point at the copy, so every reader in fascia.asm (all
the walk machines that read the sine) reads L2. The leaf `ftl2` does the copy (one copy, called from the FASCIA
dispatch's `tables_in(copy=True)`).

| fprof, 03_vibraphone note 60 | before (c802c79f) | stages 1..4 |
|---|---|---|
| strike block | 72,137 | **68,352** |
| blocks 1..40 | 53,835 | **40,379** |
| the long ring | ~40,000 | **26,296** |

fascia.asm 162,288 bytes (528 free of the span, 256 to keep).

## Stage 5: FAST_STRIKE (+ FAST_STRIKE_RNG) and INC_ONE (bit for bit)

- **FAST_STRIKE.** A STRIKE exciter with no ATK window and no TZFM burst (the default vibraphone, most struck
  patches) is generated by `strike_fast`: one register loop over the block's samples up to n_end, the generator's
  words read once and written once (no L1 mirror of its 80 words), the pulse's cos_t through the tab leaf for its
  first pn samples, the contact noise and its QUIET_STRIKE floor inline. The old per-sample path (`impulsive`,
  `gen_sample`) stays for ATK, TZFM bursts and the other kinds. Per-sample cost of the exciter: ~250 -> ~45.
- **FAST_STRIKE_RNG.** The contact noise's ggauss inline (two xorshift draws and the sum, as the leaf), its state
  in R11 for the block (the loop's count steps down by itself, so R11 is free).
- **INC_ONE.** In fascia.asm (FProg.iop): `Rd = R<1> + Rb`, with R<1> known to hold 1, is emitted as `Rd = Rb + 1`
  and the load of the 1 just before it is dropped (R<1> forgotten). -418 bytes of code; one instruction fewer per
  increment everywhere in the walk (every RIFT machine in fascia.asm, not only FASCIA).

| fprof, 03_vibraphone note 60 | before (c802c79f) | stages 1..5 | |
|---|---|---|---|
| strike block | 72,137 | **59,986** | -17 % |
| blocks 1..40 (27 ms) | 53,835 | **32,336** | -40 % |
| the long ring | ~40,000 | **26,271** | -34 % |

fascia.asm 162,322 bytes (494 free of the span, 256 to keep).

### Stage 5b (bit for bit): the post stage's loops

The VCA's envelope (P1), the mix (Z = W, and the fade with its ramp made in the loop: FLOAT (j + 1) BY -5, RJ's own
bits), the VCA stage when its setting is still (a = 1 - t/2 and b = t/2 once a block), and the soft clip's constants
held in registers across its loop. fprof: strike 59,015; blocks 1..40 31,365; the long ring **25,300**.
test_fascia_program 44 passed; the runner's fascia step PASS (every audition patch bit for bit).

### Stage 5c (bit for bit)

body_init's eps and aj draws in registers (the voice's xorshift in R11; the vbi/vgauss leaves' order), and only the
body's own n mode records zeroed at the strike. fprof strike **55,233**.

## Stage 6: the deadline's tail (2026-12-16/17; fstress at K 3 fixed)

**What fstress showed.** Traced per block (the trace patch is kept in the session backup as
`patches/fstress-trace-debug.patch`; not committed to the runner): on the last block a voice met the deadline
(max(HARD, LIMIT) = 0.75 P) and our part still ran to 0.845 (A) / 0.812 (B). Not the strike's set-up (STRIKE_DEFER,
a check before the strike, changed nothing: kept in the source, **off**). The time after the deadline was:

- the dead voice going on with work whose output died() throws away: BUZZ (a noise draw a sample), body B (its mode
  loop only skipping), the click, the flushes, the DC block and level guard, and in WATR's post stage the output knee;
- then every one of the 14 slots left: gbefore's whole expectation (~160 instructions), FASCIA tested after nine other
  machine types (~44), and fade_lasts' loop counting in an L2 word (~128).

c802c79f never got there: at K 3 its voices were too dear to be let in at all (300 of 300 left out, end 0.555).

**What changed** (each behind its own switch; the model is untouched: every new branch is emit-only, on the
deadline's verdict, which the model's clock never reaches):

| switch | where | what |
|---|---|---|
| `program.DEAD_SKIP` | `run_block`, `post` | `alive()`: on a met block, BUZZ (dead_gate), body B (dead_gate), the flushes, the click, the DC block + level guard, the output knee are skipped |
| `guard.LATE_FAST` | `guard.before` (gbefore leaf), `fade_lasts` | already past max(HARD, LIMIT): "now" far out, nothing expected, the rest of gbefore not run; fade_lasts counts in R10, four samples a pass (same samples) |
| `program.FSC_FIRST` | the walk's dispatch | FASCIA's type is compared first (every FASCIA slot, every block: ~27 instructions less) |
| `program.STRIKE_DEFER` | `voice()` | tried, no effect: **False** |

fstress after: A **0.784**, B **0.793** (limit 0.8): PASS. fascia.asm 162,536 bytes (about 280 free in its span: the
binding limit for anything more). test_fascia_program + guard tests: 60 passed.

## Open (2026-12-17, 04:00 UTC)

1. **fsingle** pair (snare wires struck every 9 blocks beside a held vibraphone, ENTRY 118,700): FAILed on stage 5c
   and 6 with blocks 11-16. Read (FS_DEBUG2, both trees): on c802c79f the snare was cut at its first strike and then
   refused for good (SKIPS +1 every block, the snare silent all run), so the vibraphone was never paused again and
   the one-lag test passed. On lean the snare plays every strike, and the vibraphone is left out (not killed: KILLS 0)
   on each strike block: a fade from its last sample, then back one block later with the CLICKLESS fade-in. The test
   allowed one pause only. The runner now (`PAIR_PAUSES`) allows a pause per strike: a pause is silence or a pure
   linear fade to 0, the lag grows by one, the block after may be a fade-in within the run alone's; every other block
   must equal the run alone's. PASS. **For the owner / auditor:** at this load a held vibraphone dips for one block
   (0.7 ms, faded) on each snare strike, where v0.61 kept it whole by never playing the snare. It is the owner's
   rule (the new note takes the room; a held voice pauses), but it is a sound change.
2. The whole runner list again on stage 6 (`/home/claude/lean/l2.sh`, sum `l2.sum`): every step is re-run, since
   gbefore, fade_lasts and the walk's dispatch changed.
3. fkeep: fixed by its K steps (f8d5dd6a). silt S-B1: fixed (fbee4ec4).

Also tried and dropped: **WINDOW** (T out of the scratch to 0x2e4b00 and the I5 window recounted: 29 constants):
-494 bytes of code, test_fascia_program passes, but the SHARC runner's fascia step FAILs (the DSP run does not end
cleanly). Cause not found; branch `perf/fascia-lean-2` keeps it.

## Where things are, how to undo

- Switches: `src/dnfw/fascia/live.py` `LEAN` and `program.py` `LEAN` (False = today's engine, bit for bit); stage 6's
  `DEAD_SKIP`, `FSC_FIRST` (program.py) and `LATE_FAST` (guard.py) each False = the walk before it. On this
  branch both are True. The L2 move (dsp.py) is independent of the switch; revert those two lines to undo it.
- Backups: `archive/pre-stabilization-*`, `baseline/engines-v0.60`; this branch starts at `c802c79f` (stab/v0.61).
