# Review of v0.40 (the speed pass)

`rc/v0.40` at `ff2fb2d`. The last released tag on the remote is `v0.35`; the last commit a review read is
`5b94816` (`REVIEW-v0.39.md`, section 8). This pass read everything since: v0.39's take-up of that section
(`b317a38`, `31344a1`, `cd4c82b`, `dea9dcf`, `6b4a3b4`, `36d99e5`, `be66ef3`) and v0.40's ten commits
(`541023b` to `ff2fb2d`). Items are **V-...** (the diff) and **O-...** (Part 2, ORGAN).

Reviewed 2026-12-01 by a fresh session, fired at 01:16 UTC with no message; `rc/v0.40` is the newest `rc/*`
with no review.

**How it was done.** The DSP programs by reading (`fascia`, `organ`, `digidrum`, `ligature`, `silt`,
`sampler/program.py`, `perc/dsl.py`, the two gate scripts' diff). The Python side ran, with the stock images
from the project's files: each changed machine's DSL program as its model against `live.py`, in this tree and
in v0.39's (`be66ef3`), 48 cases, with its steps and its memory accesses by region counted (`cost.py`);
`test_fascia_program`, `test_organ_program`, `test_digidrum_program`, `test_silt_program`,
`test_ligature_program` (`-m "not slow"`); ORGAN played in `live.py`. The scripts and their output are in
`docs/qa/v0.40/`. **No SHARC or ColdFire emulator, no ColdFire C compiler, no selache, and no access to the
bench repository** (a scheduled run cannot add one; twelfth review running), so no feedback report was read, no
gate step was run, and nothing was built. Every finding says *read* or *measured*. "est" is this pass's own
estimate (the model's steps + 4 for an L2 access + 8 for a DDR one, the weights read off the plan's rows); it
is **not** `rcost` and not the unit's cycles. Nothing here is a gate result.

## 0. Fired a second time: the same commit, with the build session's line (section 8)

The task fired again at 01:42 UTC with the line: v0.40, `rc/v0.40`, `ff2fb2d`, the last released tag `v0.35`,
v0.38 and v0.39 gated next, and four things to look at (`dsl.par` / `loop_par`, the L1 copies, the return
words, LIGATURE's kept wiring). `rc/v0.40` has not moved (`git fetch`), so nothing was reviewed again. Three
of the four were this report's subject already (V-C1 to V-C4 and "Seen and found right"). The first had only
been read, so **section 8 is that one, run**, and it adds one finding (V-B2). One thing in the line does not
match the remote: it names `rc/v0.39` at `c340094` as v0.40's base, and `rc/v0.40` does not contain `c340094`
(it is cut at `be66ef3`; V-C6).

## 1. Headline

**Nothing in v0.40 could harm a unit, and nothing in it loses data.** No ColdFire C changed since `5b94816`
but two lines of `pools.c` (D-C1's mend, *read*: right).

**The speed pass is what it says, bit for bit** (*measured*): 48 cases (24 distinct outputs: ORGAN 4,
DIGIDRUM's six types, SILT, LIGATURE 4, FASCIA 9) give the same samples in v0.40 as in v0.39, and the same as
`live.py`. The five machines' program tests pass here (ORGAN 40, DIGIDRUM 15, SILT 23, LIGATURE 79, FASCIA 38;
FASCIA's 39th needs a Digitakt section this session does not have). The est. cost of a sounding block falls:
FASCIA 11 to 16 %, ORGAN 12 to 20 %, DIGIDRUM 15 to 36 %, SILT 2 % on its pulse block, LIGATURE 2 % on a held
wired block.

What a player would meet, or not get:

- **V-B1: the guard has not been told.** Its trigger-block floors are the ones set from the hooked
  measurements (36,000 for ORGAN, DIGIDRUM's light types, CONTOUR, SPALL; 62,000 for DIGIDRUM's heavy types;
  60,000 for SILT and LIGATURE). On the block a note starts, the guard still books the old cost, so the time
  this release gives back cannot be spent where notes are dropped: on the step where several voices trigger.
- **Part 2 (ORGAN, played in its model):** two knobs from the init patch the output passes full scale
  (O-B1: BRTH and MIXT at 127, peak 1.22 to 1.32; the loudest panel found 2.03) and ORGAN has no bound;
  BRTH above about 96 cuts the tone to exact silence for whole blocks, 20 times a second at TURB's default
  (O-B2); an ORGAN voice never ends (O-B3, the third engine with this).

**For the owner's ear:** five ORGAN renders (sent with the message, not in the tree): the init patch, BRTH at
64 and 127, BRTH with TURB 127, and BRTH + MIXT 127 (which clips in a 16-bit file as written). No
sound-touching optimization was made in this pass, and v0.40 makes none.

## 2. Findings

### Grade A

None. Examined for it: the return words' new place (V-C3), the three L1 copies' way out (every exit of
`render` and `impulsive` passes the copy back; no early return was found), who else writes a voice while its
copy is live (notes arrive in the block itself, `organ/program.py:357`: nothing asynchronous), and what else
lives in the L1 span (every machine asserts its words end at or under `fascia.scratch_end`, where the return
words now start).

### Grade B

**V-B1 (B, *read*; the costs are est., the left-out blocks not measured). The guard's floors are the old
numbers.** `perc/guard.py:94` (`FLOOR` 60,000), `fascia/program.py:136` (`LIGHT_FLOOR` 36,000, its comment:
"26,641, 25,400 and 28,125 cycles a block at most, **the tap's own reads counted in**"),
`digidrum/program.py:792` (`DGD_HEAVY` 62,000, from 48,798 hooked), `sampler/program.py:2020`,
`smear/stage.py:334`. None changed in this release.

- The plan's own correction (2026-11-30) is that the hooks add about 972 L2 reads twice a block: about
  12,600 of "cost" that was never the DSP's. Every floor above was fitted with that in.
- v0.40 then makes the same machines cheaper. Est., worst block, v0.39 to v0.40: ORGAN init 15,977 to 13,707,
  its heavy panel 26,780 to 23,498; DIGIDRUM BD 22,328 to 16,704, SD BASIC 19,446 to 14,846, PC 17,677 to
  13,845, SD VINTAGE 40,905 to 27,217, CP 31,483 to 20,223, CY 32,348 to 27,492.
- The floor speaks on the block that triggers a voice (`guard.py:418`). Four light drums on one step are
  booked 144,000 of a limit of 400,000 (`LIMIT_DEFAULT`); by the est. above they need under 70,000. A heavy
  drum is booked 62,000 for an est. 20,000 to 27,500.
- A held voice is not affected: its last measured cost x 1.25 speaks, so the saving does reach sustained
  notes.

This is the charter's first example (a protection that triggers with time free). The plan lists it as point 6
("re-measure the floors with `RPROF_NOHOOK=1` after the pass"); the pass is done and the branch does not have
it. **To take:** one `rprof` run with `RPROF_NOHOOK=1`, each machine's heaviest strike, the floors set to
those plus the 5 % the SMEAR floor uses; and one `rcost`-style case that counts voices left out on a step
with four DIGIDRUM hits beside a FASCIA chord, before and after. Not doing it harms nothing: it leaves the
release's gain on the table exactly where users reported drops (v0.29's "dropped out 75 % of the time" was
this floor).

**O-B1, O-B2, O-B3**: section 4.

### Grade C

**V-C1 (C, *read*, and its consequence *measured* in the model; B if the link can write inside a block,
which this pass could not settle). LIGATURE's kept wiring reads the slot's words twice.** `ligature/program.py:653-740`: `decode` reads the 25 words from
the WIRE area (DDR) into `rows`, then reads them **again** (`:722`, "wsrc again from k") into `wc`. If the ColdFire's
write of an edit lands between the two reads, `wc` holds the new words and `rows` the old wiring; the next
block's compare (`:627-651`) finds nothing changed and the voice plays the old wiring until the next edit.
Before v0.40 every block decoded, so a torn read healed a block later. The bench changes the table only
between blocks, so no test can see this.
`lig_torn.py` (added after the first push) makes the write land after decode's read in one block: v0.39 follows
`live.py` on all 40 blocks; v0.40 differs from it on every block after (27 of 40), until another edit. It
shows what follows *if* a write can land there, not that one can.
**The mend costs nothing and is simpler:** copy the 25 words into `wc` first, then decode from `wc` (one read
of DDR, and 25 fewer DDR reads on a decode block). **The case to add:** the table changed between the copy and
the decode (a bench hook); the next block must decode again. Control: the same without the change.

**V-C2 (C, *measured*, est.). The kept wiring makes LIGATURE's dearest block dearer.** `lig_wired.py`, a
wired slot, one note, one word edited at block 12:

| block | v0.39 | v0.40 |
|---|---|---|
| the strike | 58,831 | 59,729 (+1.5 %) |
| held | 53,738 | 52,777 (-1.8 %) |
| the block of an edit | 54,079 | 54,977 (+1.7 %) |

The guard budgets by the worst block, and a knob being turned on the wiring page is an edit every block. On a
factory patch (no WIRE table) nothing changes either way. The mend of V-C1 takes most of the +1.5 % back (the
second read goes).

**V-C3 (C, *measured*). FASCIA's L1 span is now full to the word.** The return words sit at `0x2e6f90` and
end at `0x2e7000`, `REGION`'s end: 28 words, 25 used. ORGAN's copy ends at `0x2e6abc`, DIGIDRUM's at
`0x2e6ad4`, SILT's words at `0x2e6f40` (80 bytes under the return words). The asserts fail the build if
anything grows (`fascia/program.py:4221`, `:655`), which is right. To know: three more routines, or one more
word in `T` or the arrays, and the return words have to move back.

**V-C4 (C, *read*). The generators' copy moves both generators always.** `fascia/program.py:1981`
(`gen_mirror`): 80 words in and 80 back on every block of a live impulsive exciter, LG's 40 also when the
exciter has no lag generator (`ex("lag")` 0, any patch with ATK at 0, the init patch among them). About 100
of the model's steps and 80 L2 accesses a block for nothing; under 1 % of a FASCIA block. Bit-exact to change
(copy LG under the same flag `_impulsive` reads). Proposed, not made.

**V-C5 (C, *read*). Items `TAKEN-v0.39.md` sent to v0.40 are not in v0.40.** H-C4's row names v0.40 for
N-B3 and S-B3 (CONTOUR's and SPALL's voices with no end, "with the note-off FASCIA now reads"), T-B2, T-B3,
T-C3, M-B2 and Y-C2; D-C4's row for the walk's cost in `live.py` and a NaN case in a sounding voice. v0.40 is
the speed pass and holds none of them. That is the owner's plan for this release; `TAKEN-v0.40.md` should
name the release each now goes to, or they are dropped without anyone deciding it. With O-B3, three engines
now wait on the same end rule.

**V-C6 (C, *read*). Two tests marked as known failures, and the note about them is not in this branch.**
`36d99e5` makes `test_fascia_live`'s two slow LFO sweeps `xfail` (`test_fascia_live.py:560`); they are not in
the gate's unit step. The explanation is `c340094` on `rc/v0.39`, which `rc/v0.40` (cut at `be66ef3`) does not
contain. `pytest.xfail()` called in the test stops it there, so a sweep that starts passing, or fails
differently, will not be noticed. Say in `TAKEN-v0.40.md` where they go.

### Seen and found right (so it is not asked again)

- **The return words in L1** (`fabd47b`): each is written by its call and read by its routine's return; only
  the address changes. Nothing else is placed in `0x2e6f90..0x2e7000` (every machine's layout printed and
  compared, section 3).
- **FASCIA's generators in `T`** (`d392019`): the strike's use of `T` (`:1636-1700`, the twin scores) is
  finished before the exciters run; `coeffs` writes `T` after both exciters, before `run_body` reads it; a
  done exciter does not enter `exc_block` (`:2457`), so a ringing voice pays nothing. The shared routines
  `gen` and `gsetup` are emitted later, with `gmir` already false, but neither calls `set_gen`: they use the
  caller's I0. Emit and run agree.
- **ORGAN's and DIGIDRUM's copies** (`a6bf7b7`, `568ccfd`): no `vbase()` inside `render` but the copy's own;
  the fade's render and the strike's go through the same pair.
- **The packed reader** (`12515e4`): the fourth word is read only in the odd branch; I1 is set again before
  its next use.
- **The gate scripts**: `sharc_dn2_fixups.py` and `sharc_waverider_m5.py` change only the probe (`rprof`); no
  step's verdict, case list or tolerance moved. `rcost` keeps its counting (conservative, as the plan says).
- **`pools.c:735`** (D-C1): the refusal is forgotten only once the owed list is written and that project has
  no list of its own.

## 3. Time and memory

*Measured* in the DSL model (`cost.py`, `cost_cmp.py`; block 20 of a held note; steps, L2, DDR; est. as
above). Every row is the same samples in both trees.

| | steps | L2 | DDR | est. a held block | est. the worst block |
|---|---|---|---|---|---|
| FASCIA init | 48,209 to 43,533 | 2,527 to 1,477 | 192 | 59,853 to 50,977 (-14.8 %) | 77,948 to 68,304 (-12.4 %) |
| FASCIA, BODA MEMB | 55,397 to 49,369 | 2,707 to 1,657 | 208 | 67,889 to 57,661 (-15.1 %) | 99,832 to 88,836 (-11.0 %) |
| FASCIA ATK 127 | 52,301 to 47,621 | 4,079 to 3,015 | 192 | 70,153 to 61,217 (-12.7 %) | 89,757 to 80,053 (-10.8 %) |
| ORGAN init | 9,955 to 9,717 | 649 to 141 | 257 | 14,607 to 12,337 (-15.5 %) | 15,977 to 13,707 (-14.2 %) |
| ORGAN heavy | 17,194 to 16,516 | 792 to 141 | 641 | 25,490 to 22,208 (-12.9 %) | 26,780 to 23,498 (-12.3 %) |
| DIGIDRUM BD | 14,543 to 15,043 | 1,776 to 245 | 64 | 22,159 to 16,535 (-25.4 %) | 22,328 to 16,704 |
| DIGIDRUM SD VINTAGE | 23,669 to 24,169 | 3,796 to 245 | 64 | 39,365 to 25,661 (-34.8 %) | 40,905 to 27,217 |
| DIGIDRUM CP | 17,632 to 18,132 | 3,184 to 245 | 64 | 30,880 to 19,624 (-36.5 %) | 31,483 to 20,223 |
| DIGIDRUM CY | 25,019 to 25,519 | 1,588 to 245 | 64 | 31,883 to 27,011 (-15.3 %) | 32,348 to 27,492 |
| SILT init | 3,240 | 9 | 640 | 8,396 (no change) | 29,083 to 28,557 (-1.8 %) |
| LIGATURE, factory patches | no change | | | no change | no change |

DIGIDRUM's steps rise by 500 (the copy in and back) while its L2 accesses fall by 1,100 to 3,500: the saving
is all in the weights. **It stands or falls with what an L2 access costs on the unit**, which this pass did
not measure; the gate's `rcost` is the judge.

Not measured: the image's and the DSP upload's bytes to spare (nothing was built; v0.39 at `5b94816`: 31,096
and 3,619). The copies, the fast loops and LIGATURE's cache all add DSP code, and the upload was the tight
one. The preflight floor asked for since v0.37 would say.

## 4. What nobody asked

**The subsystem: ORGAN**, next in turn after the v0.39 pass's SPALL (the bench's feedback could not be read,
so the choice is by turn). **Next in turn: SILT.** Read whole: `organ/live.py`, `machines.py`, the voice's
life in `program.py`. Played in `live.py` (the model the DSP is held to bit for bit), 48 kHz:
`docs/qa/v0.40/organ_play.py`, `organ_brth.py`, `organ.json`, `brth.json`. Nothing here was heard on a unit.

**O-B1 (B, *measured*). ORGAN's output passes full scale and nothing bounds it.** The init patch peaks at
0.32 to 0.37 from C1 to C8. With BRTH 127 and MIXT 127 and nothing else moved: peak 1.22 (C2), 1.27 (C4),
1.32 (C6), 53 to 89 samples past 1.0 in two seconds. The loudest panel found (GAMBA, every rank, CELESTE,
MIXT, PERC, KCLK, EDGE, BRTH at 127): 1.28, 1.69, 2.03. Without BRTH the same panel reaches 1.10 at C6.

- The cause: BRTH's flutter is a gain of `1 + 0.45 b j` with `j` up to 3 (`live.py:444`, `J_CLIP` at `:41`): up to
  x 2.35, on top of a mix that is already within 6 dB of full scale.
- FASCIA has its level guard and, since v0.39, its bound. `organ/live.py` has neither: `_check` only catches
  a non-finite sample.
- **Not checked:** what the DN2's chain after the voice does with a float past 1.0 (the track's filter,
  overdrive and the mixer are stock's). If it has headroom this is a loud patch; if it clips, it is a crackle
  two knobs from init. One run of the runner's ORGAN part with this panel, reading the track's output, would
  say.

**O-B2 (B, *measured*; by design or not is the owner's to say). High BRTH gates the tone a block at a
time.** The flutter's gain is computed once a block, applied to all 32 samples, and floored at 0
(`live.py:444-446`). C3, three seconds (4,500 blocks):

| | blocks of exact silence | sample step at a block's edge, 99th percentile | inside a block |
|---|---|---|---|
| BRTH 64, TURB 70 | 0 | 0.016 | 0.015 |
| BRTH 96, TURB 127 | 3 | 0.050 | 0.018 |
| BRTH 127, TURB 70 (TURB's default) | 61 | 0.018 | 0.017 |
| BRTH 127, TURB 127 | 23 | 0.066 | 0.020 |

Up to BRTH 64 it is a flutter. At 127 the tone is cut to zero about 20 times a second, and with TURB up the
gain moves in steps at the block rate (1.5 kHz) three times the size of the waveform's own. A ramp across the
block and a floor above 0 would keep the flutter and lose the gating; it changes the sound, so it is
**proposed, not made** (section 5). The renders are for this.

**O-B3 (B, *measured*). An ORGAN voice never ends.** One note, then 20 seconds of nothing: the voice is
still on and still rendering at -16.2 dB into whatever the track's envelope has done. `live.py:564` says so
("it plays until the next note"). Every track that has played one ORGAN note costs its whole block (est.
12,300 to 22,200) for as long as the machine stays on it, silent or not, and the guard counts it. This is
N-B3 (CONTOUR) and S-B3 (SPALL) again; see V-C5. An organ cannot end itself from its own level (it sustains),
so the rule has to come from the note-off the frame already carries plus a time, or from the track's
envelope. One rule for the three engines.

**The questions.**

- *Does stock have this and is ours weaker?* Stock has no organ. Stock's voices do end with their envelope,
  and ours do not (O-B3).
- *Is every limit measured or assumed?* The ranks' cut at 0.45 fs and the band-limited tables' crossfade are
  the source engine's and were found right here: a rank at the edge with TREM 127 or ROTR 127 steps less than
  1.3 dB block to block (the edge test with BRTH 127 only shows O-B2). The guard's floor for ORGAN is V-B1:
  measured once, with the tap's reads in, before this release.
- *The first five minutes.* The init patch is even across the keyboard (-15.1 to -16.9 dB, C1 to C8), in
  tune (the strongest partial within the FFT's 2 Hz of the note at every octave), speaks in 21 to 41 ms. A
  note over a sounding note fades one block and speaks again: no sample step larger than the waveform's own
  (ratio 0.25 to 1.1 over twelve cases), by design a 10 ms dip. On pages 3 and 4, eight of sixteen knobs do
  nothing on the init patch until another is raised (PDEC, MTUN, MCHR, RSPD, TURB, BDEP, BLOM, PVEL: each
  shapes a control that starts at 0). Stock's dependent knobs behave the same; the manual could say which
  knob wakes which.
- *What can never be seen?* A non-finite sample rests the voice and clears it (`_check`), with no sign on the
  screen; the track is silent until its next note. Every one of the 64 single-control cases (each control at
  0 and at 127) and the 45 stop and rank cases stayed finite, so no way into it was found.
- *What was never tested because the same session wrote its test?* The three L1 copies are proved by the
  tests that existed (bit-exact to `live.py`), which is the right proof, and this pass's 48 cases agree. Not
  proved by any test: V-C1's window; the saving itself (nothing in the gate fails if a later change makes the
  copy cost more than it saves; `rcost` passes any cost under its limit).
- *A simpler way?* V-C1's (one read, not two). V-C4's. For O-B3, one end rule for three engines, not three.

**The users' reports.** Not read: the bench repository is not reachable from a scheduled run (the twelfth
review to say so). No recurring complaint could be listed with its cause or as unexplained. **This part of
the charter has not been done by any review since it was written.**

## 5. Optimizations

**Done in this pass:** none. The release is itself the optimization pass, and its changes were measured here
instead (section 3).

**Proposed:**

1. **The guard's floors, measured clean** (V-B1). No sound change. An hour: one `rprof` run, six constants,
   one case.
2. **LIGATURE: one read of the slot's words** (V-C1, V-C2). Bit-exact. Under an hour with its case.
3. **FASCIA: LG's copy only with a lag generator** (V-C4). Bit-exact. Half an hour; under 1 %.
4. **One end rule for ORGAN, CONTOUR and SPALL** (O-B3, N-B3, S-B3). Changes behaviour (a voice stops
   rendering some time after its note-off); needs the owner's word on the time. Two to three hours. Est. 12,000
   to 28,000 a block given back for every such track that is not sounding.
5. **ORGAN's BRTH: the gain ramped across the block and floored above 0** (O-B2), and a bound on ORGAN's
   output (O-B1). Sound changes: the owner's ear first.

## 6. For the build session

1. V-B1: the floors, before or right after this release; say in `TAKEN-v0.40.md` which.
2. V-C1: `ligature/program.py:653-740`, the words into `wc` first, `decode` from `wc`; the case above.
3. Dead code this release left: `organ/program.py:1129` (`_i0_voice`, no caller); `organ/program.py:1258`
   on (`body(False)`'s old loop, after `return fast()`); `fascia/program.py:2905-2933` (`variant`'s branches
   for `og != 2`, after `return fast(inp, og)`: `if og == 2` is now always true).
4. V-C5 and V-C6: `TAKEN-v0.40.md` names where each deferred item and the two `xfail`s go.
5. O-B1: one runner case, ORGAN with BRTH 127 and MIXT 127, the track's output read after stock's chain.
6. The manual, ORGAN's pages 3 and 4: which knob wakes which (PERC: PDEC; MIXT: MTUN, MCHR; ROTR: RSPD;
   BRTH: TURB, BLOM; BREK: BDEP; PRES: PVEL).
7. The task itself: a scheduled run cannot add the bench repository. Until the task is made again in a chat
   that has both repositories, Part 2's third item cannot be done.

## 7. Not checked

- Anything on the SHARC runner or the ColdFire emulator: `rcost`, `rprof`, the machines' parts and stress
  parts, `hwrules`, the boot. The commits say they passed; this pass did not run them.
- The unit's cycles. Every cost here is the model's steps and accesses, and an estimate from them.
- The image and the DSP upload's sizes (nothing was built).
- `code-fresh`: whether `waverider_code.json` and `sharc_code.json` are this tree's source (no C compiler, no
  selache). VERSION is 0.40.
- `test_sampler` (44 of its tests need files this session does not have); the packed reader was read only.
- `test_fascia_program::test_the_tables_are_current` (needs a Digitakt section file).
- Whether the link can write the WIRE area while a voice's block runs (V-C1).
- What stock's chain does with a sample past 1.0 (O-B1).
- The screens: no page changed in this release.
- The users' reports (section 4).

## 8. The second firing: `dsl.par` and `loop_par`

*Measured* in run mode (`docs/qa/v0.40/par_checks.py`, 13 checks, all pass) and *read* in the emitted code.

- **The semantics the model gives them are the core's**: every operand is read before anything is written
  (`F9 = F0 * F5, F8 = F9 + F14` adds the old F9: checked), and a store in the same instruction takes its
  source's old value (checked; `loop_par`'s tail and FASCIA's `("+", 13, 13, 3), ("st", 1, 15)` lean on it).
- **A NaN, an overflow and an underflow give `fop`'s words** (all ones, infinity, zero: checked against `fop`
  side by side), so the v0.34 rule about NaN inputs holds through the new loop.
- **The asserts have controls that fail**: a multiplier operand outside F0..F3 x F4..F7, an ALU operand
  outside F8..F11 and F12..F15, two writes to one register, a load into a computed register, an integer
  subtract beside a multiply, and a `loop_par` body that changes its ONE register are each refused. No test in
  `test/` exercises `par` or `loop_par` by name: these controls are worth keeping as one.
- **The emitted code**: `fascia.asm` has 16 multiply-with-ALU instructions; all 16 are inside the operand
  classes (counted from the text).
- **The four bodies of `fast()`** (`fascia/program.py:2935-3008`) read against the loop they replace: the same
  products and sums per mode, in the same order; held by the 9 distinct FASCIA outputs of section 1 (init,
  MEMB, ATK, MORPH, BUZZ, DUST, HARD, CLIK at 127), which cover the input and no-input bodies and og 1.
  MORPH's ramp keeps the old loop.

**V-B2 (B, *read*). Nothing in the gate holds "only the forms stock uses".** The plan's rule for this release
is that every new instruction form is one stock 1.11 itself uses, and `dsl.par`'s docstring gives
`docs/sharc-multifunction.md` as where that is shown. **That file is not in the tree** (nor on `main`), and no
script checks it: `gate_hwrules.py` checks loop shape, branch spacing and same-DAG transfers, not whether a
form occurs in stock; the runner is an emulator, and an emulator accepting an encoding says nothing about the
silicon (the ColdFire's `lfo4-bridge` fault was exactly that, and `check_coldfire.py` is its answer). So the
proof that the multiply-subtract and the compute-with-transfer forms are stock's rests on a note that was not
committed, and the first flash is the first test. It cannot harm a unit (a wrong form is a silent or crashed
DSP, recovered by flashing), so B, not A. **To take, before the gate if it is quick:** commit the note, and
add the SHARC twin of `check_coldfire.py` as a gate step: every opcode skeleton in our section-7 code (the
fixed bits of each instruction type, compute field included) occurs in stock's; its control, one of ours
patched to a form stock lacks, fails. Not run here (no selache).

**The other three, in one line each:** the L1 copies and what reads those words around them: section 2,
"Seen and found right" (nothing found; V-C4 is the only waste). The return words: V-C3 (right; the span is
full). LIGATURE's invalidation: the slot's number, its 25 words and `wc_ok` are all compared, a fresh voice
zeroes all three, and only `decode` writes `rows`; the hole is the second read (V-C1, run in `lig_torn.py`).

**Not checked (this firing):** the encodings themselves (no assembler here); `hwrules` on the new four-
instruction copy loops (two loads through I1 then two stores through I4, a branch every fourth instruction:
the commits say PASS); a denormal product, which the model keeps and `fop` keeps the same way (older than
this release).
