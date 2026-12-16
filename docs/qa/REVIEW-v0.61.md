# Release review: v0.61 (rc/v0.61 at `bb87b64a`, against v0.60 FIRM's source, `rc/v0.60` at `926f1039`)

Reviewer's pass of 2026-12-16, a fresh session, fired by the schedule with no message: `rc/v0.61` is the newest
`rc/*` with no review on `main` or a `qa/*` branch.

**Reviewed by reading, with one exception.** The bench repository is not attached to this scheduled run (GitHub
refused the clone), and the inputs that live beside the repo are not here: no runner scene, no generator, no cycle
count. The one thing run is the guard's left-out leaf (`guard.skipped`) in the DSL's run mode, which needs no input
beside the repo: it confirms J-B1 and carries its fix's unit test (section 5). Every number is a constant in the source, counted from a committed file, or quoted with
its source. Each finding says what to run. The users' reports were read from the owner's project copies (QA's
assessment of 2026-12-15, the Stability Auditor's report 29), not from the bench.

The tag `v0.60` sits on `main`, whose source tree is older (its `VERSION` reads 0.59), so the source diff is
`926f1039..bb87b64a`: 14 source files, 609 lines added. In it: the guard's four new rules (`FSTRIKE_SAME_WHOLE` with
the auditor's F74 sign, `WHOLE_SLEW`, `JSEED_DOWN`, `STRUCK_FORGIVE`), the driven body's rewrite (`DRIVEN_L1`,
`DRIVEN_PAR`, `DRIVEN_PIPE`), the link's TIMING command (PROTO 13), the runner's clean clock and `stress` on every
block, `fsingle`'s pair row changed.

## 1. Headline

- **Nothing found that could harm a unit.** No new rule moves a deadline or the line a voice must end by; the link's
  new command reads only, and its reply fills `rp` exactly (132 bytes, asserted). By reading.
- **`JSEED_DOWN` reads a word that is not the slot's own on most of the blocks it runs (J-B1).** On a block with no
  trigger for that slot, `JTYPE` holds another slot's tag (or FASCIA's). A JUNCTION voice left out while it sounds
  then has its measured strike record replaced by a seed under a foreign tag, and its next hit is asked the full
  table again: the fault the rule was written to end, brought on by any left-out tail block. A five-instruction fix.
- **The release has four new guard rules and no gate part or unit test for any of them (T-B1).** `jlumbre`, the only
  scene for the tester's silent SNARE, is "a probe, not a gate step", and it counts a hit as started the way
  `fsingle` stopped doing in v0.60 (any one of three blocks heard).
- **The pair row was loosened in the commit that changed the behaviour (T-B2):** a held vibraphone that falls silent
  for the whole run now passes. In v0.60 the pad was clean and the snare silent; in v0.61 the snare plays and the pad
  is gone for as long as it does. Who yields is the owner's open D1. He should hear this one before it ships.
- **One cut can silence a heavy patch that fits for a long run of notes (G-B1):** the way down that was built for
  this (`FSTRIKE_SAME_FALL`, 1/64 a strike) is off, and the mark still never clears.

## 2. Findings

### J-B1 (B, confirmed on the leaf in run mode; a fix on this branch): `JSEED_DOWN` seeds a JUNCTION slot with whatever tag `JTYPE` last held

`src/dnfw/perc/guard.py` `skipped()` (`jseed`, about line 1748); `src/dnfw/junction/program.py` `guard_expect`
(`expect`, the last lines); `src/dnfw/fascia/program.py` `fascia_floor` (line 4317). Read.

- `jseed` runs on **any** block the walk leaves a JUNCTION slot out (its comment: "any block it is left out: JTYPE is
  this block's, read by its expect").
- `JTYPE` is written by JUNCTION's `by_type`, and `expect` calls it **only on a trigger block**
  (`p.ifz(10, "NE", lambda: by_type(p))`). The only other writer is `fascia_floor`, which stores `FTAG` for every
  FASCIA slot on every block.
- So on a sounding block (no trigger) `JTYPE` is the tag of the last JUNCTION slot that was struck, on any track and
  any earlier block, or `FTAG` if a FASCIA slot was walked since.

**Run** (`guard.skipped` in the DSL's run mode, the walk's copy, slot 3 holding a measured record, tag 0x19 at
40,000 cycles, no trigger this block):

| stamp, JTYPE before | STRIKE[3] after |
|---|---|
| JUNCTION, FASCIA's FTAG | **tag 0x3fff, cost 1** |
| JUNCTION, another drum's tag (0x2d) | **tag 0x2d, cost 1** |
| JUNCTION, its own tag | tag 0x19, cost 40,000 |
| control: `JSEED_DOWN` off, FTAG | tag 0x19, cost 40,000 |
| control: a FASCIA slot, FTAG | tag 0x19, cost 40,000 |

That `JTYPE` is stale on such a block is by reading (the two writers above), not run: `junction.program` does not
import here.

What follows, by the code as written:

1. **A measured record is thrown away.** The slot's `STRIKE[t]` carries its own tag and a measured cost. Left out on
   a tail block, its tag differs from the stale `JTYPE`, so `seed()` stores `JTYPE << 18 | 1` over it. The next hit
   of that drum finds another tag and is asked the type's table (SNARE 76,000) instead of its measure x 1.25, at
   least half the table. Refused there, it is seeded properly and comes back over the next two notes (3/4, 1/2).
   Before v0.61 a left-out tail block cost that drum nothing at its next strike. JUNCTION voices are left out while
   sounding by design (`STEAL_SHORT` 3: a HAT plays on with one faded block), so this is the common case on a full
   project, not a corner.
2. **Two tracks on the same drum trade seeds.** If the stale tag happens to equal the slot's own (the same type and
   strike knobs on another track), a measured record is kept, but an unmeasured slot's seed steps down (1 to 2) with
   no note refused: half the table at once, the step the commit message says ducked the owner's jorgan chord.
3. **A JUNCTION slot can end up holding FASCIA's tag at 1 cycle.** If that track later carries FASCIA (a pattern
   whose kit has FASCIA there), `fascia_floor` reads the record as its own: `min(1, FLOOR)`, so the first strike is
   asked 1 cycle and admitted whatever the room. FASCIA's deadline is the backstop (not a unit risk), and a cut
   strike keeps no record, so it stays at 1 until a strike completes. Whether `STRIKE[t]` is cleared on a machine
   change I did not find; the tag scheme suggests it is not.

Fix, smallest: `jseed` only on a block that triggers this slot (the trigger bit `struck()` already tests in
`after()`: load, shift, mask, about 5 instructions), which is the case the commit message describes ("a refused
strike is never run"). To hold it: a guard unit test in the DSL's run mode (a JUNCTION slot with a measured record,
no trigger, left out after a FASCIA slot was walked: `STRIKE[t]` unchanged), and one `dcrush` row asserting a HAT's
record survives a faded block.

### T-B1 (B): four guard rules, no gate part, no unit test, no control

`scripts/gate_sharc.py`, `scripts/ship_gate.py`, `docs/SAFETY.md`: unchanged since v0.60. `test/`: one line
(`test_libtree.py`). No file under `test/` names `JSEED_DOWN`, `STRUCK_FORGIVE`, `WHOLE_SLEW` or
`FSTRIKE_SAME_WHOLE`.

- **`JSEED_DOWN`**: `jlumbre` is registered as "a probe, not a gate step". The shipping rule asks that a change that
  adds a harness adds it to the gate in the same commit. Its start rule is `"h" in rows[1][h:h + 3]`: one heard
  block of three is a started hit, the rule REVIEW-v0.60 T-B1 had replaced in `fsingle` (4 of 6) because a cut piece
  passes it. Its one check is a rate (after the spike as often as before), so a snare that starts one hit in three
  both before and after passes.
- **`STRUCK_FORGIVE`**: no scene at all in RIFT. The evidence is DN2 mk2's (its F33). See G-C2.
- **F74**: the auditor's report 29 named the two scenes that would hold it: `fsingle`'s light rows asserted at
  140,000 and 150,000 (v0.60 starts every note there; the tip started one), and a row with one busy frame after the
  first note. Neither is in `step_fsingle`: `FS_ALL_TO` is still 126,000, and the band where F74 bit begins at
  132,400. The fix is in the tree; nothing in the gate would notice it coming back.
- **`WHOLE_SLEW`**: held by the four "every" rows only (one patch, one entry, K as `fsingle` runs it). See G-B2 for
  what it was not run on.
- **No negative control** for any of the four (the charter: each step keeps one that fails). The cheapest here is
  the unit test for each switch off: one DSL run-mode case a rule.
- The regression list in `TAKEN-stability.md` (report 29) names 16 parts. **Not in it, and each reads WHOLE or the
  rest rule the slew changes: `grest`, `qr12`, `f23`, `deadinit`, `soak`, `mswitch`.** The auditor's own list of
  what the trial was not run on had `grest` and `qr12` first, and LOOSE and OFF. The full gate will run them; a
  failure there costs the six hours. Run those two alone first.

### T-B2 (B, the owner's ear): the pair row now passes on a vibraphone that never comes back

`scripts/sharc_waverider_m5.py` `step_fsingle` (`pair_bad`, `silent`).

- v0.60's row: every vibraphone block equals its run alone (after the first strike's). v0.61's: every block is its
  run alone's **or silent**. A vibraphone silent from block 3 to the end passes, and by the auditor's trial that is
  what happens ("silent from block 3 on ... alone 0.17 to 0.26, beside the snare 0").
- The reason given is the owner's rule of 2026-12-11 (a note that does not fit takes the room, with a fade) and D1
  'keep' (a held voice is paused, never ended). The row checks neither half that a player would care about: it does
  not assert the vibraphone **returns** when the snare stops (the run ends while the snare still plays), nor that
  its leaving is a fade and not a cut (silence is tested at `1e-5`, the block before it is not looked at).
- What a player meets: v0.60, a heavy FASCIA track beside a held pad, the heavy track silent, the pad clean. v0.61,
  the heavy track plays and the pad disappears for as long as the pattern runs. Neither is wrong by the rules as
  written, but it is a change of who loses, in a release whose notes will say "fixes", and D1 is still on the
  owner's list. Say it in the announcement, and give him the two renders.
- Ask: extend the row 16 blocks past the last strike and assert the held vibraphone is heard again there; assert
  the last heard block before a pause is the fade (as `dtail` or CLICKLESS's own check does); and count the paused
  blocks in the row's printed line, so the next release shows the number moving.

### G-B1 (B, to run): after one cut, a heavy patch that fits waits on a fall of 1/256 a note

`guard.py` `own()` / `same()` (line 936 on), `cut_on()`, `killed()` (`WHOLE_BUMP`), `FSTRIKE_SAME_FALL = False`.
Read; the figures are the auditor's report 29 and the source's constants.

- A deadline cut sets `CUTFP[t] = SFP[t]` (the mark) and stores the cut block's cost half again (`WHOLE_BUMP`:
  `max(WHOLE, 1.5 x what it ran)`). The mark is cleared by nothing (the auditor's fix 2, "about 5 instructions", was
  not taken; `TAKEN-stability.md` does not decide it).
- With F74's sign a marked patch's strike is tested as its sounding voice: entry + WHOLE against HARD. For a note
  whose voice has ended, WHOLE does not fall between notes; report 29 measured it falling 1/256 on each refused
  strike, and the 1/64 fall written for exactly this (`014842a`, DN2 mk2's v1.06 lesson: "a figure refusal cannot
  lower is a lock-out for good") is now off, "with WHOLE_SLEW: WHOLE no longer takes the overlap spike".
- The slew removes one way WHOLE gets above the truth (the overlap block). The cut's bump is another, and the slew
  does not touch it. A patch cut once on a busy frame carries a WHOLE up to half again its cost; where the true cost
  fits and the bumped one does not, each strike is refused and lowers it 0.4 %: by arithmetic about 100 refused
  notes from 1.5 x, about 47 from 1.2 x. At sixteenths at 120 BPM that is 6 to 12 seconds of a track silent after
  one busy frame, with time free. For snare wires (103,900 a block, the report's figure) the band of entries where
  this holds is up to 52,000 cycles wide (7.8 % of the frame).
- The auditor's busy-frame row passed for the **vibraphone** (61,369; its bumped WHOLE still fits at 160,000). The
  heavy patch was not run.

Ask: the busy-frame row on snare wires at an entry where it fits (114,000): first strike, one block at 262,000,
then count notes started. If it reads as above, either the 1/64 fall back on for a marked patch (its bytes were the
reason it went), or the mark cleared on a block the voice runs whole (fix 2), which is smaller and also ends G-C1.

### G-B2 (B, to run): the slew caps what is written to the strike record, and what a returning voice is believed to cost

`guard.py` `after()` (`slew`, line 1186), before `struck()`/`keep()` and before the WHOLE store.

1. **The strike record.** `keep()` stores `min(R8, STRIKE_COST)` after the cap, so a FASCIA strike on a slot whose
   last WHOLE was a lighter patch's is **recorded** at 1.25 x that WHOLE, not at what it cost. Snare wires struck on
   a slot that last held the vibraphone: recorded 76,700 (1.25 x 61,369) for a strike the report puts at 111,295.
   That record is the whole of the next strike's expectation when the patch differs from the one last cut
   (`FSTRIKE_OWN`). So the note after a patch change is asked about 34,000 cycles under its cost: REVIEW-v0.60 G-B1's
   band (admitted, then cut: a tick), reopened for that one note. The comment says "before anything reads R8"; the
   strike record is a reader the trial's description did not name.
2. **A voice back from a long rest.** WHOLE falls 1/256 a tested block while a voice is left out. Once it has fallen
   more than a fifth (about 57 blocks, 38 ms), the first whole block back is stored at 1.25 x the fallen figure,
   under its true cost, and the next two or three blocks are admitted on that. Before the slew the first block back
   measured the truth and the next block was left out cleanly (a fade). Now it can be started and cut, and
   `PROBE_SILENT` silences only the try itself (the strikes word is 0 again on the block after). `grest` at K 2.5 is
   the scene that counts this, and it is not in the regression list.
3. **`SLEW_MIN` 16,384** is, in the auditor's words, "a guess of mine". The charter asks whether each threshold is
   measured: this one is not. What is the lightest sounding FASCIA voice on the unit's model, and is it over it?
4. **TIMING reports the capped figure.** The slots' cost words are what the idle packet carries, so a calibration run
   on v0.61 reads a FASCIA overlap block at 1.25 x WHOLE where the unit spent 148,423. `docs/calibration.md` says
   "the DSP side is unchanged"; from v0.61 a slot's cost is no longer the measure. One line there, or keep the
   uncapped figure in the word TIMING reads.

Ask: `fsingle`'s heavy-after-light on one slot (a vibraphone note, then snare wires on every strike, same track) and
`grest` K 2.5 with KILLS counted against v0.60. If (1) shows a tick, cap only what goes into WHOLE and the cost word
and let `keep()` see the uncapped R8 (the register is free until then: save it in R13 before `cap`, about 2
instructions).

### G-C1 (C): a patch whose fingerprint is 0 is "the patch last cut" on every slot from power-on

`fascia/program.py` `panel_fp`; `CUTFP` zeroed at load (`docs/memmap-footprint.json`). The fingerprint is six
4-bit options and six on-bits. STRIKE into MEMB on both bodies, CTYP SNAP, XMOD EXCITE, DUST/TZFM/CLIK/FDBK/BUZZ/WATR
at 0 gives 0: a plain membrane drum, a patch a player will make. For it `FSTRIKE_OWN` never applies and every strike
takes the same-patch test, with no cut ever having happened. With F74's sign that is mild (the sounding test). One
constant ORed into FPW (bit 30) makes 0 unreachable; 2 instructions.

### G-C2 (C, a question): what does a held sample sound like now under a steady, slight overload?

`guard.py` `perc_limit` (`STRUCK_FORGIVE`). Before: a sample voice left out twice in one note is stopped. Now the
bit is cleared every 64 blocks, so a voice left out once in each 43 ms window is never stopped: a dropout up to 23
times a second for as long as the load lasts, where v0.60 went silent until the next note. That may well be the
better sound (DN2 mk2 chose it), but RIFT has not heard or run it. Two things to establish: is the single left-out
block faded both ways for the sample machines, and does the sample's position move on a left-out block (if not, a
beat-sliced loop slips 0.67 ms late per dropout)? The window is also aligned to a global counter, so two left-out
blocks one apart are forgiven across a boundary and stopped inside one.

### L-C1 (C): TIMING

`csrc/sampler/link.c` `timing_reply`, `smp_tdm`. Read.

- "Read only" is true of the project and the DSP, but the command clears `smp_tv_max` and `smp_tv_acc`. Two
  readers (the calibration page and any other tool polling 40) spoil each other's maxima. Fine for one page; say so
  in `docs/calibration.md`.
- `smp_tv_max[t]` and the six words are read then cleared in `timing_reply` while `smp_tdm` writes them. If
  `smp_tdm` can run between the read and the clear, one packet's maximum is lost. Calibration data only.
- The reply reads 16 bytes at `0x8000487C + 153 t` in stock's RAM on every call, on a shipped build, for any USB
  host. Harmless as a read; it makes a stock address part of the link's contract (PROTO 13). `site/index.html`
  tests `proto` only with `<` and `>=`, so the sample tool is not locked out by 13 (the DN2 mk2 site's pages I could
  not read).
- `smp_tdm` gains a 30-word copy and 16 compares on every idle packet. Not counted in cycles.

### X-C1 (C): tidiness

- `same()`'s comment says "R8 and R10 are live here: R12, R13 only", and the F74 lines under it load R11. R11 is
  free there (both budget branches load their own), so it is right, but the comment now says otherwise.
- `same()` shifts `HARD - LIMIT` with `lsh` where `budget_strike` uses `ash` for the same quantity, and drops the
  MAX "since HARD is never under LIMIT". `budget_strike`'s own comment says HARD is not yet set on the first blocks.
  I followed it through: a negative difference shifted logically becomes about 2^31, R12 goes far negative and the
  MAX leaves R9 alone, so the rule is simply off on those blocks. Safe by accident of the arithmetic; an `ash` and a
  line of comment would make it safe by intent.
- `same()` reads WHOLE without checking its stamp (the auditor noted it); a slot that carried another machine
  between two FASCIA notes of the marked patch lends that machine's WHOLE.
- `guard_expect`'s comment says "a record of 1..3 cycles"; the code tests `<= 2`.
- `STRIKE_SILENT`, `FSTRIKE_SKIPCUT`, `FSTRIKE_SAME_FALL`: three switches off, each with its code. Kept by the
  backups rule; `docs/stability/budget.md` names none of the v0.60 or v0.61 rules.
- `main`'s `VERSION` reads 0.59 at the tag `v0.60`. Nothing builds from `main`, but a reader will trip on it.
- Promised in `TAKEN-stability.md` with F72 and not in the tree: the unit test that hook accesses on the clock are
  zero; `chords`, `cost`, `rcost`, `fcost` read again on the clean clock (T-C1).

### T-C1 (C): the clean clock makes every memory-clock line easier, and the lines were not set again

`sharc_waverider_m5.py` `_count_memory` (`nohook` by default). The runner's own hooks were 13 to 46 % of a frame in
`stress` (the auditor's F72), so taking them off the clock is right. It also means every step that compares a cost
with a line set on the old clock now passes with that much more room: in effect the gate is looser than v0.60's on
those steps until each line is read again (`stress`'s 0.8 was: 0.795 on the worst block). TAKEN lists the four steps
"before their lines are trusted"; no commit on this branch does it. Before the full gate, or as a known gap in the
release's notes.

## 3. Time and memory

Counted from `csrc/waverider/sharc/*.json` (`instruction_offsets`), `926f1039` against `bb87b64a`:

| object | v0.60 | v0.61 | |
|---|---|---|---|
| `fascia` | 36,415 instructions, last offset 161,006 | 36,534, 161,530 | +119 instructions, +524 bytes |
| `perc` | 2,364, 10,632 | 2,370, 10,660 | +6, +28 (`STRUCK_FORGIVE`) |
| `smp` | 5,760, 25,066 | the same | |

The image's room was not counted (the preflight is the build session's). **No cycle was measured by the review.**
The driven body's saving is the auditor's figure (report 28: 8,218 cycles a block, one bowed voice), quoted in
`TAKEN-stability.md`. `fascia/live.py` is unchanged in the diff, so if the `fascia` part still holds the DSP to it
bit for bit, the rewrite is the same sound as v0.60's and needs no renders; the build session's `fascia` PASS is the
evidence. The ledger row is in `docs/qa/LEDGER.md`.

## 4. What nobody asked

**Subsystem taken: JUNCTION under the guard**, because that is where the users' reports are this week (a tester's
SNARE silent unless GUARD OFF; Q-R-25 on the CLAP; the hats that glitch). The sampler's pages, taken in part by
REVIEW-v0.60, stay unfinished and are **next**, then FLEX and the recorder. Read: `junction/program.py`
`guard_expect`, the `EXPECT` tables and their history, `LAYER_EXPECT`, `STRIKE_KNOBS`; `guard.py` `skipped()`,
`after()`'s strike record; `junction/tables.py` and `live.py` for the CLAP's controls. Not read: the voice itself,
the page, METAL. Nothing was played.

**The questions.**

- *Is each limit measured or assumed, and how often does the protection trigger needlessly?* The tables are
  measured strikes on the heaviest panel, scaled by each type's worst panel ratio, then "a seventh over". So a
  default drum is asked for its type's worst case: SNARE 76,000, where the v0.61 commit itself puts the tester's
  snare at "about 40,000". That is 36,000 cycles (5.4 % of the frame) in which a first SNARE hit was refused with
  time free, and before v0.61, refused for good, since a refused strike is never measured. The same shape for every
  type: KICK 53,000, CLAP 91,000, CYMBAL 113,000, TOM 61,000 against a default panel well under it. `JSEED_DOWN`
  bounds the damage to two notes; it does not make the first ask right. A table per type at the **default** panel,
  with the knob hash already in the tag deciding when the heavy figure applies, would ask the right amount the
  first time. Proposed, not sized.
- *What fails with no sign on the screen?* A drum refused by its table shows as DRP on the FUNC line of RIFT
  SETTINGS only. The tester found his by switching GUARD OFF. Nothing on the JUNCTION page or the track says "this
  hit was left out". Since v0.30 the page has a CPU flag for skipped slots (`skipped()`'s last lines); whether a
  refused **strike** raises it, I did not trace. Worth one emulator case.
- *What does a player meet in the first five minutes?* Two JUNCTION tracks and one FM track, and the snare is gone:
  the report. After v0.61, by reading: the first one or two snare hits are missing after power-on or a kit change,
  then it plays. With J-B1, also after any block its tail is left out.
- *What was never tested because the session that built it wrote the test?* `jlumbre`: one K (1), one tail, one
  entry, one spike; KICK and SNARE only; never a type whose table is close to its cost (HAT: table 70,000, and the
  v0.49 heavy-panel strike was 80,463 before two optimizations: is half the table under a HAT's real strike by
  enough to let it in where it cannot finish?). Never two tracks on the same drum (J-B1 point 2). Never K 2, where
  the half "ducked the owner's jorgan chord".
- *Does stock have this?* Stock has no per-voice admission; it has fixed polyphony. Nothing to borrow.
- *A simpler way?* Three mechanisms now decide what a JUNCTION strike is asked: the table, the measured record, and
  the seed with its two steps. The seed exists only because the table is the worst case. Right tables (above) would
  let the seed go.

**The users' reports and their causes** (ids only):

| id | complaint | cause |
|---|---|---|
| (2026-12-16, a tester) | SNARE silent unless GUARD OFF | **named**: the type's table (76,000) asked of an unmeasured strike, which refusal never lowers. Fixed by `JSEED_DOWN` in the runner's `jlumbre` (a probe); J-B1 puts it back on tail blocks |
| Q-R-24 | FASCIA at VOICES 2: distortion at each note's start on SAFE and LOOSE, crackle throughout on OFF | **candidate, not confirmed**: the overlap block (the old voice's tail and the new strike, 148,423 against 103,900 for snare wires) is the dearest thing a FASCIA track does; with the slew it now **runs on every retrigger**, past HARD by up to 8,600 (report 29). v0.61 does not make this cheaper (Q1, ending the old voice with the guard's fade, is deferred), so expect the same test to read the same on v0.61, or more so. OFF's constant crackle says two voices do not fit that unit at all: no guard rule fixes that |
| Q-R-25 | CLAP: REBD does nothing at 64 and below, a clear change at 65 | **named, by design, with a step to check**: REBD drives two things. Over the whole range it scales one node's leak and the jitter (`tables.py`: `leak` mask `0b1`, `jit`), which is slight; from 65 it fades in the hands layer (`live.py`, v0.46). Whether the layer's level at 65 starts from nothing was not read. Either make the lower half do something audible or start the layer from 1 |
| Q-R-18 | FASCIA starts no note on SAFE (VOICES 1) | confirmed fixed on a unit at v0.58 (QA, 2026-12-15) |
| Q-R-13 | fades on FASCIA, STRATA | named as likeliest (the guard under full stock frames); still waits on the FUNC photos |
| Q-R-19, Q-R-21 | ORGAN and STRATA voices dropped with the guard on | **unexplained, a third release running**. REVIEW-v0.60 G-C2's STRATA scene was "taken as a test" and then deferred to v0.61; it is not in this tree. Grade B by the charter |
| (open bugs) | the click when switching machines | named (FADE_ON_CHANGE off); open in v0.58 to v0.61 |
| (open bugs) | JUNCTION hats and cymbals glitch | **unexplained**. A candidate from this pass: a HAT is the type most often left out for one faded block (`STEAL_SHORT`), and its table (70,000) is the only one that may sit under its heavy strike. Not established |
| Q-R-10, Q-R-14, +DRIVE previews loud, slight distortion on a sample | | unexplained or waiting, as REVIEW-v0.60; nothing in this diff touches them |

## 5. Fixes and optimizations

**One fix, commit `J-B1` on this branch (source and test only; the objects are NOT regenerated, the generators need
the inputs beside the repo):** `guard.JSEED_STRUCK` (default on): `jseed` runs only on a block that triggers the
slot. `skipped()` emits 229 lines against 221 (+8 instructions in `fascia.asm` by count; its span is tight, so the
build session measures whether it fits). `test/test_guard_jseed.py`, 9 cases in run mode, all pass here: a sounding
block keeps the record under each of the three JTYPE values; a refused strike seeds at 1; a seed steps once to 2 and
a measure is left; another slot's trigger does not seed this one; a FASCIA slot is never seeded; and the **negative
control**, the switch off, replaces the record (v0.61 as first built). Not proven by it: the walk as a whole
(`dcrush`, `jorgan`, `jlumbre` again on regenerated objects).

No optimization done: no bench, so no cost and no likeness could be measured, and the charter allows none without them.
Proposed: the default-panel tables for JUNCTION (section 4); small in code (six constants and a second column), but
it needs `rprof` at the default panel for each type and `dcrush`, `jorgan` at K 2 and 3 again. About two hours of
session time with the bench up.

## 6. For the build session

1. J-B1: `jseed` on a trigger block of this slot only; the unit test.
2. T-B1: `grest` and `qr12` alone before the full gate; `jlumbre`'s start rule as `fsingle`'s (4 of 6) and the step
   in `gate_sharc.py`; F74's two scenes in `fsingle`.
3. T-B2: the pair row asserts the return and the fade; the owner told, with renders.
4. G-B1: the busy-frame row on snare wires; then the fall or the clear.
5. G-B2: heavy after light on one slot; `keep()` on the uncapped cost.
6. G-C1 (the constant bit), G-C2 (a scene for `STRUCK_FORGIVE`), L-C1 and X-C1 (comments, `ash`, the calibration
   note), T-C1 (the lines on the clean clock).
7. Known issues for the notes if not fixed: Q-R-24 is not expected to change; a held voice beside a heavy FASCIA
   track now yields.

## 7. Not checked, and what was examined

Examined: `git diff 926f1039 bb87b64a` for every source file (the guard, JUNCTION's expect, FASCIA's program, the
link, the runner, the menu emulator's `link16` case, `modversion`, `bootanim`); `guard.py` `before()`, `own()`,
`same()`, both budget branches, `after()` through `killed()`, `skipped()`'s new blocks, `perc_limit`'s end;
`fascia_floor`; every writer and reader of `JTYPE` and `STRIKE`; the walk's call sites for `floor_code` and
`expect`; `gate_sharc.py`'s groups; `TAKEN-stability.md` and `TAKEN-v0.60.md`; REVIEW-v0.60; the auditor's report
29 and QA's assessment of 2026-12-15 (input, checked against the source where quoted). `dnfw.fascia.machines`
imported, to read the choices and the defaults for G-C1.

Not checked:

- **No runner scene was run.** G-B1 and G-B2 are derived from the code and the constants; each needs the run named.
  J-B1 was run on its leaf only (section 2).
- Whether `fascia.asm` and `perc.asm` regenerate unchanged from this source, and whether `waverider_code.json` is
  this `link.c` compiled (the gate's `code-fresh` and `rebuild`).
- The multifunction lines of `DRIVEN_PAR` / `DRIVEN_PIPE` against the SHARC's register rules: read once, they look
  legal (the assembler and `fascia`'s bit-compare are the proof), and F73's skip is there. The poke scene TAKEN
  promised "with v0.61" in `fascia`'s runaway part: not found in the runner's diff.
- The image's room; any cycle; the screens (no page changed); the manuals (the quick guide's diff is markup only).
- LOOSE and OFF for every new rule: read for SAFE's path only.
- The bench's `feedback/LATEST.md` and `RESUME.md`: the bench was not attached to this run.
- `releases/v0.61.md` and `FIRMWARE.md`'s entry: not on the branch.
