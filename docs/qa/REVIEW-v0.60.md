# Release review: v0.60 (rc/v0.60 at `d6ed64a7`, against v0.59's source `3ea878b3`)

> **Second pass, 2026-12-15:** `rc/v0.60` moved to `1d724bf1` (`guard.FSTRIKE_SAME`) after this report. The four
> commits since are reviewed at the end of this file (2G-B1: the fix holds only for a patch whose panel stands still).

Reviewer's pass of 2026-12-15, a fresh session. **Reviewed by reading only**: no SHARC or ColdFire bench could be
set up here (the bench repository was not attached to this run, and the generators need inputs that live beside the
repo), so **nothing below was run by this review** and it writes no cycle count of its own. Where a number appears it
is counted from committed files, a constant in the source, or quoted with its source.

The diff is one commit: `guard.FSTRIKE_OWN` (7 instructions in `fascia.asm`), four more `fsingle` rows, VERSION 0.60.
The v0.59 tag sits on `main` (the announcement commit); the source diff is `3ea878b3..d6ed64a7`.

## 1. Headline

- **Nothing found that could harm a unit.** The new rule changes only what a FASCIA strike is *expected* to cost; the
  admission line (halfway between LIMIT and HARD) and FASCIA's deadline inside the block are untouched, and `fsingle`
  asserts "our part ends by P - TAIL on every block" on the new rows. By reading; the build session's run is the
  evidence, not mine.
- **Part 2 turned up one thing to check before anyone trusts SELECT UNUSED (S-B1):** it reads kits and SAMP locks, not
  preset locks from the pool; if those can carry our sample machines, it ticks a sample in use for UNLOAD.
- **The fix is right for the case it names, and it has a cost the release does not record (G-B1).** A FASCIA strike
  now ignores the slot's last cost altogether. After one refusal it is retried at half its record with nothing else
  holding it, so a strike that does not fit is started one block late and cut by the deadline: a tick per trig where
  v0.59 was silent, and the Stability Auditor measured it reaching a second track (its F61, on `arch/ahead`). F61 is
  not decided in `docs/qa/TAKEN-stability.md` on this tree.
- **The gate cannot tell a note from that tick (T-B1).** `fsingle` counts a note as started if any of its first three
  blocks is heard. The four new rows are asserted on that count.

## 2. Findings

### G-B1 (B, to run on this tree): a FASCIA strike that does not fit is now started and cut, on every trig

`src/dnfw/perc/guard.py` `_around_shared.before` (the `FSTRIKE_OWN` block, after `_floor_after_mode`);
`src/dnfw/fascia/program.py` `fascia_floor`. Read; the generated code checked against it (section 7).

Before v0.60 a FASCIA strike was expected at `max(the slot's last cost + a quarter, its record)`. Now, on a block
that strikes a FASCIA slot, `R9 = R11`: the record alone. The record is the slot's last *completed* strike, at most
FLOOR (108,000, `FSTRIKE_CAP`), and **half of that on a kept retry** (`FKEPT_HALF`). So:

1. **The kept retry is now held by nothing but the half.** In v0.59 a slot that had been sounding FASCIA kept its last
   cost in the test, so a refused strike was retried at the larger of the two. In v0.60 every refused FASCIA strike
   is asked again next block at 54,000 at most. Whenever the room is between half the record and what the strike
   really costs, the note starts a block late, does not finish its strike block, is cut by the deadline, and WHOLE
   (bumped by the cut) keeps the rest out. For a strike of about 100,000 that is a band of room about 50,000 cycles
   wide (7.5 % of the frame) in which v0.59 gave silence and v0.60 gives a cut piece of each note. Derived from the
   constants, not played.
2. **The record cannot learn a patch that never completes a strike.** It is written only by a strike the deadline did
   not meet, and capped at FLOOR. `docs/stability/edge.md` puts the heaviest audition strike at 94,510 at K 1 and the
   unit's K at 1.1 to 1.3; `fascia_floor`'s own docstring says the floor "was under nine audition strikes". For those
   patches on a unit the expectation is under the cost on every strike, kept or not.
3. **It was measured, on another tree.** The auditor's report 23 (F61; `arch/ahead` at `aac0715`, render ahead on):
   snare wires on every strike at ENTRY 118,700 plays a two-block piece of each note (peaks 0.137 and 0.0171 against
   a clean 0.521), where the rule off is silent; and with a held vibraphone on a second track each of those strikes
   costs the vibraphone two crushed blocks, where the rule off left all 80 of its blocks clean. The rule's code is
   the same leaf on this tree, so by reading the same holds here without render ahead. **Not measured on
   `stab/v0.60` by anyone I can find.**
4. **The last review asked this and the answer did not cover the band.** REVIEW-v0.59 K-B1 ("a kept strike asked
   half, where it does not fit at all") was checked at ENTRY 240,000 and 262,000 for a vibraphone, where even the
   half does not fit: refused cleanly. The band between the half and the cost was not played, and v0.60 widens it.

What a player meets: on a full project, a FASCIA track that used to drop a note now ticks on that step, and a held
note on another track roughens at each tick. Silence reads as "too much for the machine"; a tick on every step reads
as a bug.

Ask, before the gate, smallest first:

- Run on this tree: `FS_PATCH=20_snare_wires FS_E=118700 FS_DEBUG=1 FS_ALL_TO=0` on `fsingle` (the auditor's
  reproduction), and a vibraphone at an ENTRY between its half and its strike. If each note is a one or two block
  piece, the finding stands here.
- The auditor's fix 1 (a strike block the deadline cut is silenced, PROBE_SILENT's zeroing widened to "or this block
  struck", about 6 instructions) removes the tick and keeps the bell's fix. The neighbour's two blocks remain; that
  part (its fix 2, a "last strike was cut" bit) is larger and can follow.
- If neither is taken into v0.60: decide F61 in `TAKEN-stability.md`, and name the tick in the release's known issues,
  since a tester will hear it as new.

### T-B1 (B): `fsingle` passes on a tick; the new rows have no control inside the step

`scripts/sharc_waverider_m5.py` `step_fsingle` (`started = sum(1 for s_ in judged if any(heard_b[s_:s_ + 3]))`).

- A note cut after two blocks counts as started. The auditor's run reads "7 of 8" for the every-strike snare wires
  above. The four rows this release adds (100,000 and 118,000 were there; **118,700 and 125,000 after a heavy
  strike** are new) are asserted on this count, so the gate would pass a v0.60 in which the bell after the snare were
  itself only a tick. v0.59 tightened `silt4` for exactly this (the auditor's F54: heard on s+1..s+3 and still heard
  at s+8); `fsingle` was left. Proposed: the same rule here (or the auditor's "four of the first six blocks"), which
  by its report leaves every passing row passing.
- The proof that the new rows fail without the rule is the commit message (0 of 7 on v0.59). The step runs only with
  `FSTRIKE_OWN` on, and `gate_sharc.py` has no part for the rule off. The charter asks that each step keep a negative
  control that fails; here it would be one heavy run at 118,700 on objects generated with `FSTRIKE_OWN = False`
  (expected 0 of 7), or, cheaper, the runner poking the slot's cost word to the cut voice's cost with FASCIA's stamp
  before the first bell and asserting the notes still start (it fails on v0.59's rule and needs no second object).
- No scene has a second track beside the struck one, so the cost in G-B1 (3) is outside every gate part.
- The heavy first strike is always snare wires (`FS_FIRST` default) and the note after it always the bell. A heavy
  patch after a heavy patch, and a light patch whose record was written by a heavy one on the same slot, are not
  played.

### G-C1 (C): SAFE and LOOSE are now the same thing on a FASCIA strike

`_floor_after_mode` eases the last cost by the GUARD setting and never the floor. With the last cost gone from a
FASCIA strike, LOOSE and SAFE test a strike identically (both the record); the setting now acts on FASCIA's sounding
blocks only. Not wrong, but the manual's description of LOOSE ("starts notes sooner") no longer holds for FASCIA's
notes, and a tester comparing the two on Q-R-18's case will find no difference. One line in the manual or the notes.

### G-C2 (C, a question): the lock-out this release fixes is still the rule for the other six walk machines

The rule is behind `GSTAMP == FSTAMP`. For STRATA and the rest a strike is still expected at the slot's last cost
grown, and nothing lowers that word while the strike is refused (the fall, `WHOLE_FALLS`, is FASCIA's and WHOLE's).
"Refused, kept, refused again, for good" is therefore still reachable wherever a slot's last cost is higher than the
next note needs. STRATA shares FASCIA's floor (108,000) and has the widest spread between its modes; Q-R-19 and
Q-R-21 (ORGAN and STRATA voices dropped with the guard on) were listed unexplained in REVIEW-v0.59. Whether those
machines can leave a high cost on a slot the way a cut FASCIA voice does, I could not establish by reading. Ask: the
`fsingle` heavy-then-light scene on STRATA (DETH 127, then its lightest setting) at the same entries. If it starts 0
of 7 there, Q-R-21 has a candidate cause.

### V-C1 (C, explained; no action): the ColdFire chunk differs from v0.59's in 22,356 bytes

`src/dnfw/mods/waverider_code.json` `c_chunk`: same load address, same length (238,644 bytes), 22,356 bytes
different, for a change of two digits. Cause found: v0.59's string pool held a separate `"0"`; with `RIFT v0.60`
ending in `0` the compiler shares that literal with the version string's tail, the pool is two bytes shorter, and
every data address after it (and every reference to one) moves down by two. Benign. Two consequences worth knowing:
the ColdFire steps cannot reuse v0.59's passes (the cache will run them, as it should), and v0.61 will move
everything back. Nothing in `scripts/`, `src/` or `test/` holds a chunk data address as a literal (only the three
page bases in `waverider/pages.py`).

### N-C1 (C): two trees answer to "0.60"

`arch/ahead` carries VERSION `0.60-t1` (render ahead); `rc/v0.60` is v0.59 plus one rule, without render ahead. A
report from someone running the test build will read as a report on the release, and the auditor's F62 and F63
(render ahead only) do **not** apply to v0.60 (`rc/v0.60` has no `ahead.py`). Suggest the test line takes the next
number once this ships, and the announcement says in a line that v0.60 is not the render-ahead build.

### X-C1 (C): tidiness

- `guard.py` `budget_strike`'s comment still says a strike's expectation is "the machine's floor, or its last cost
  grown"; `_around_shared`'s docstring and `fascia_floor`'s (`FSTRIKE_GROW`'s x 1.25, off since v0.58) likewise
  describe the rule before this one.
- The `FSTRIKE_OWN` comment cites "render ahead's fsingle", a tree a reader of `stab/v0.60` does not have.
- `step_fsingle`: `FS_HEAVY` and `FS_DEBUG` are read from the environment inside a gated step, and `gate_cache.py`
  has no mention of the environment (`environ`, `getenv`: none). If the gate's own inputs do not carry these
  variables some other way, a standalone pass recorded with `FS_HEAVY` set (one run instead of nine) would be reused
  as the full step. Worth confirming where `FS_*`, `FS_ALL_TO` above all, enter the step's record.
- No `docs/` file mentions `FSTRIKE_OWN`; `docs/stability/budget.md` still describes a strike's expectation as
  before.

## 3. Time and memory

Counted from `sharc_code.json` (`object_parcels_be`), `3ea878b3` against `d6ed64a7`: `fascia` 160,076 -> 160,104
bytes (+28, the rule's 7 instructions); every other object unchanged; all objects 217,208 -> 217,236. The ColdFire
chunk 238,644 bytes, unchanged in length. The image's room was not counted here (the auditor's 4,761 bytes free is
`arch/ahead`'s, another tree). **No cycle was measured by the review.** The rule adds a load, a constant, a compare
and a branch to every tested slot of the walk on every block, and three more instructions on a FASCIA strike: by
count 4 instructions a slot a block, 16 slots.

## 4. What nobody asked

**Subsystem taken: the sampler's pages, lists and naming screens, in part.** Next in turn since REVIEW-v0.58; the
users' reports name nothing newer (QA's assessment of 2026-12-14, read from the owner's project copy, has no new RIFT
bug). Read, from the player's seat: the browser's SAMPLE ACTION menu and what each action takes (`smp_page.c`
`smp_fb_action`, `lib_actions`, `smp_fb_delete`, `smp_fb_delete_count`, `smp_fb_load_project`, the tick words),
SELECT UNUSED end to end (`smp_fb_unused_scan`, `smp_fb_mark_unused`, its branch in `rec.c`), and the SAMP list's
names (`slot_name`, `name_len`, `fit_name`). **Not read**: the list's and the browser's drawing, the marquee, the
NAME screen's glue in `rec.c`, `pools.c`, `slice.c`, `tune.c`. So this subsystem is **not finished and stays next**;
then FLEX and the recorder. Nothing here was played in the emulator.

#### S-B1 (B, to check; A if it holds): SELECT UNUSED does not look at preset locks

`csrc/sampler/smp_page.c` `smp_fb_unused_scan`. Read.

A slot counts as used if a pattern's kit has a sample machine (types 8 to 13) with that SAMP, or a SAMP parameter
lock on that pattern's track names it. That is all it reads: 128 kits and 128 lock tables. The stock instrument can
also lock a whole preset from the project's pool to a step. If a pool preset holding one of our sample machines can
be locked that way on RIFT, its sample is named only inside the pool, which the scan never opens: SELECT UNUSED ticks
it, the question reads `UNLOAD n?`, and YES unloads a sample a pattern plays. A recording not yet saved to the +DRIVE
is then gone. No file in `csrc/` or `docs/` mentions preset locks or the pool beside this scan, and the gate's
`unused` step is the builder's own five-sample case. I did not establish where the pool sits in the project, or
whether our machine types survive a preset lock at all (if they do not, that is its own finding: a stock feature
silently dead on our machines). Ask: one emulator case (a pool preset on a sample machine with SAMP n, locked to a
step, slot n otherwise unused: `smp_fb_mark_unused` must not tick n), or the pool added to the scan. Until then the
manual's line for SELECT UNUSED should say what it reads.

#### S-C1 (C): SELECT UNUSED's own guard is the menu table

`smp_fb_mark_unused` ticks slot numbers 0 to 127 through `smp_fb_mark`, which, when the +DRIVE store is open, ticks
*library entries* of those numbers instead. Today that cannot happen: action 8 is only in the PROJECT RAM lists
(`ram_s`, `ram_f`), not in `lib_actions`. But the next step after it is DELETE asked, on the +DRIVE a real delete of
unrelated samples, and the only thing between is a table two functions away. One line (`if (smp_fb_store == 1)
return -1;`) makes the routine safe by itself.

#### S-C2 (C): weaker than stock: no RENAME on the +DRIVE

`lib_actions` offers LOAD TO PROJ, LOAD TRK, SELECT ALL, MOVE, DELETE, CREATE FOLDER. A sample on the +DRIVE can be
renamed only by loading it, renaming it in RAM and saving it again; the Digitakt II renames in place. Unasked so far
in the reports I could read; noted for after the freeze (it is a feature).

**The questions, for what was read.**

- *Does stock have it, and is ours weaker?* The NAME screen is stock's since v0.54 (the charter's own example,
  taken), with our own screen kept as the fallback: two mechanisms for one job; when the fallback is ever reached on
  a unit was not read. RENAME on the +DRIVE: S-C2. SELECT UNUSED follows the DT2's wording ("not used in any
  pattern"); whether the DT2 counts preset locks I do not know: S-B1.
- *Measured or assumed?* The scan's layout constants (pattern and kit sizes, the lock table's offsets) are from
  `dn2_111.h` and guarded by one consistency test (the playing pattern and the live kit must give one index, else
  `CAN'T TELL WHAT'S USED`). That is a good refusal with a sign. Lock records are capped at 80 (`LK_RECS`) by
  assumption of stock's table; an index beyond it is skipped, which errs toward "unused": the unsafe direction for
  this feature. One line would err the other way (an unreadable index marks nothing unused on that track).
- *The first five minutes.* An empty slot reads `---`, a nameless one `SAMPLE`, the recorder's four slots `---` while
  it is on: a player cannot tell the recorder's reserved slots from empty ones in the SAMP list.
- *What can never be seen.* S-B1's case (a tick on a sample in use looks like any other tick). A long name's
  extension is dropped only for WAV, AIF(F), MP3 and FLAC, so two files differing only in another extension look
  alike: cosmetic.
- *Never tested because the builder wrote the test.* The `unused` step (five unused of a made-up project). No case
  with locks beyond the first records, with a damaged index, or with the +DRIVE store open.
- *A simpler way?* S-C1's one line. For the scan, reading "used" from the DSP's own slot references would not be
  simpler; the project walk is right, it is only short of the pool.

**The users' reports and their causes** (ids only; the bench was not readable from this run, so this is from the
tree, the last review, and the project copy of QA's assessment of 2026-12-14):

| id | complaint | cause |
|---|---|---|
| Q-R-18 | FASCIA starts no note on SAFE on one unit | named, three times over: the floor against the halfway line (v0.58), the new note refused for the old (v0.59), and now the voice before's cost refusing every strike (v0.60, this release). Each fix is the runner's; **no result from a unit yet** for any of them |
| Q-R-13 | fades on FASCIA, STRATA (SILT, SPALL at times) | named as likeliest (the guard thinning under full stock frames); waits on the owner's FUNC photos. G-B1's tick would be heard on the same projects |
| Q-R-20 | SILT notes dropped, a different track each time | named (the auditor's F48; `SKEPT_HALF`, `KEPT_CLEARS`) |
| Q-R-19, Q-R-21 | ORGAN and STRATA voices dropped with the guard on | **unexplained**; G-C2 above is a candidate to try for STRATA. Grade B by the charter, a second release running |
| (CLAUDE.md, open bugs; the auditor's F11) | the click when switching machines | named by the auditor's report 23: `FADE_ON_CHANGE` has been off since before v0.58, so the old voice is cut from its last sample. **Open in v0.58, v0.59 and v0.60**; no fix in a release tree |
| Q-R-10 | MAIN records nothing with USB attached | candidate (stock's INT TO MAIN, the auditor's F56); waits on the owner's check |
| (CLAUDE.md, open bugs) | a sample silent after CLEAR + reload | named (F52), fixed in v0.59 by reading; its trigger-during-delivery scene still deferred |
| (CLAUDE.md, open bugs), Q-R-14 | +DRIVE previews loud; slight distortion on a sample; JUNCTION hats glitch; VOLUME before or after the drive | **unexplained** / open; nothing in this diff touches them |

## 5. Optimizations

None done (no bench, so no cost and no likeness could be measured; the charter allows none without them). None
proposed from this diff.

## 6. For the build session

0. S-B1 (Part 2): SELECT UNUSED and preset locks: one emulator case, or the pool in the scan. S-C1: the one-line guard.
1. G-B1: run the two scenes on `stab/v0.60`; take the silenced cut strike block or record the tick as known.
2. T-B1: `fsingle`'s started count as `silt4`'s; a control for the 118,700 row; one two-track row.
3. Decide F61 in `docs/qa/TAKEN-stability.md` (F62 and F63 are render ahead's: not this release's).
4. G-C2: the heavy-then-light scene on STRATA.
5. X-C1: the stale comments; `FS_HEAVY` / `FS_DEBUG` and the reuse cache.
6. G-C1, N-C1: one line each in the notes.

## 7. Not checked, and what was examined

Examined, to say what is said above:

- `git diff 3ea878b3 d6ed64a7` whole. `fascia.asm` old against new with addresses and comments removed: the only
  change besides label numbers is seven instructions, placed after the floor's MAX in the walk's `before` leaf:
  `R12 = DM(GSTAMP); R13 = 1; COMP(R12, R13); IF NE JUMP; R10 = PASS R10; IF EQ JUMP; R9 = PASS R11;`. That is what
  the source emits. R10 (the slot's note bit) is kept for the budget's test after it; R12 and R13 are free there
  (`_floor_after_mode` clobbers both, and each budget branch loads its own). In OFF the floor is masked to 0 before
  the rule, so OFF is unchanged (R9 was 0 there already).
- `guard._around_shared`, `_floor_after_mode`, `fascia_floor`, the flags' block; `docs/stability/edge.md`;
  `TAKEN-stability.md`, `TAKEN-v0.59.md`, REVIEW-v0.59; the auditor's report 23 (input, checked against the source
  where it is quoted).
- Both ColdFire chunks byte by byte (V-C1). Object sizes from `sharc_code.json`.

Not checked:

- **Nothing was run**: not `fsingle`, not the unit tests, not `gen_fascia_asm.py` (it stops for want of an input
  beside the repo), so I did not confirm that `fascia.asm` regenerates unchanged or that `sharc_code.json`'s object
  is that source assembled. The gate's `code-fresh`, `rebuild` and `dsp-identity` steps do.
- G-B1 on this tree (the measurement is the auditor's, on `arch/ahead`).
- The image's room; any cycle count; the screens (no ColdFire source changed); the manuals.
- How the reuse cache records a step's environment (X-C1; only searched for the words); `releases/v0.60.md` and `FIRMWARE.md` (not on the branch yet).
- Part 2's unread files (listed in section 4); nothing of Part 2 was played.
- The bench's `feedback/LATEST.md` itself: `De-Pattern/DN2-Rift-bench` was not attached to this scheduled run.

---

## Second pass: rc/v0.60 at `1d724bf1` (`guard.FSTRIKE_SAME`), against the first pass's `d6ed64a7`

Reviewer's pass of 2026-12-15, a fresh session, fired at 16:26 UTC. The build session's message ("second look ... please
review the new rule") reached the session only after the pass was pushed; the pass had taken the same four commits,
`d6ed64a7..1d724bf1`, on its own reading of the firing. It is bounded to them and does not redo Part 2. Its items carry
a leading 2 (2G-B1) so they do not collide with the first pass's.

**Reviewed by reading only.** The bench repository is not attached to this scheduled task (GitHub refused it), and
the generators do not import here (`dnfw.md.rom` wants the files that live beside the repo). **Nothing below was run
by this review**; every number is counted from committed files or quoted with its source. Each finding says what to
run.

The diff: `guard.FSTRIKE_SAME` with `fascia.program.panel_fp` (38 instructions more in `fascia.asm`), the words CUTFP
and FPW with their footprint entry, `guard.STRIKE_SILENT` (off), `fsingle`'s start rule and its "every" row, `fprof`
(a probe), `TAKEN-v0.60.md`.

### 1. Headline

- **Nothing found that could harm a unit.** The new code reads 84 bytes of the frame copy inside the slot's own track
  record (in bounds for track 16 too) and writes CUTFP[t] and FPW, both inside the footprint entry
  `0x200a7400..0x200a7444`. Admission's line and FASCIA's deadline are untouched. By reading.
- **The fix holds only for a patch whose panel stands still (2G-B1).** The fingerprint is taken from the frame, and
  the frame carries the values *after* LFOs, p-locks, slides and the performance modulators
  (`docs/engine-state.md`: "the DSP never hears the word LFO"). A heavy patch with any of those on any FASCIA control
  has a different fingerprint at its next strike than at its cut, is taken for "another patch", and is struck and cut
  again: G-B1 / F61 back, for the players most likely to have a full project. `fsingle`'s new row cannot see it: it
  strikes the same static panel every time.
- **The fingerprint also takes in words that are not FASCIA's (2G-B2):** slot 66 (Filter Type), slot 65, and slot 67
  on even tracks or slot 25 on odd ones. Anything moving there breaks the match the same way.
- **Two things `TAKEN-v0.60.md` says were built or taken are not in the tree (2T-B1):** the two-track row (a held
  vibraphone beside the snare, F61's second half) and G-C2's STRATA scene.

### 2. Findings

#### 2G-B1 (B, to run on this tree): a modulated heavy patch is "another patch" on every note

`src/dnfw/fascia/program.py` `panel_fp` (line 4137), called every block before `G.around` (line 4565);
`src/dnfw/perc/guard.py` `own()` (line 876) and `cut_on()` (about line 1248). Read; the generated code checked against it
(`fascia.asm` lines 204 to 223, 41768 to 41778, 42164 to 42170).

FPW is the sum of the 21 words at `FRAME + 220 + 146 t` (aligned down), this block. CUTFP[t] is FPW on the block the
slot's FASCIA voice was cut. A strike is held to v0.59's rule only when the two are equal. `TAKEN-v0.60.md` records
that the cut lands on the block *after* the strike block, so the two sums are always taken on different blocks.

What the frame holds: `docs/engine-state.md` ("What the frame is, measured") and `docs/STATUS.md` line 64: modulation
is generated and applied on the ColdFire, and the frame carries the modulated values of indices 25 to 99.
`fascia/machines.py` lines 6 to 7: FASCIA's controls are "p-lockable, LFO destinations, slid"; 29 of the 32 are LFO
destinations (`NO_LFO` names the other three). So, for a patch whose strike does not fit:

1. **An LFO on any FASCIA control** (or velocity, mod wheel, aftertouch routed to one): the sum differs block to
   block. Every strike sees a fingerprint that is not CUTFP's: `FSTRIKE_OWN`, struck and cut, a tick on every note,
   and by F61 two crushed blocks of a voice held on another track. Exactly `d6ed64a7`'s behaviour.
2. **A parameter slide, or a knob being turned** while the pattern plays: the same, for as long as it moves.
3. **P-locks that differ between trigs**: each change of the locked panel is one tick (the cut then stores the new
   fingerprint). Two alternating locks tick on every note; one accented step in sixteen gives two ticks a bar (the
   accent, and the first plain note after it).

Not measured by anyone: `fsingle`'s "every" row passes `pnl = (first, 60.0, 1.0)`, the same panel on every strike
(`sharc_waverider_m5.py` line 6355). **To run:** that row with one continuous control stepped by 1 each block (an
LFO), and again with the control alternating between two values strike to strike (locks). By reading, both give 7 cut
pieces of 7, and the first should also be run with a held vibraphone beside it.

Against v0.59 this is a regression only for a heavy, modulated patch on a full frame (v0.59 was silent there); against
`d6ed64a7` it is strictly better. It is graded B because that player is the one the rule was written for.

A way out, for the build session to judge (not built here): the rule does not need to know the patch, only **whether
this strike weighs what the cut one did**. Fingerprint what decides the weight and nothing that an LFO sweeps
smoothly: the decoded choices (TYPA, TYPB, BODA, BODB, CTYP, XMOD as `(knob * n) >> 7`, so a wobble inside one option
does not move it) and, if `fprof` shows stages that switch on from 0, one bit each for "this control is not 0". Six
halves instead of 21 words, so it is cheaper too (2G-C1). Whether those controls do decide a strike's cost is the
thing to measure first; `fprof` is the tool, and I could not run it.

#### 2G-B2 (B, by reading; the cause of a miss nobody would find): the window is wider than the panel

`panel_fp` sums words, not the 32 controls: `PANEL_LO` to `PANEL_HI` is slots 26 to 64, rounded out to whole words,
plus one word. With `146 t` odd tracks are 2 bytes off a word boundary. Counted from `fascia.asm` (base `0x25c568`,
count `0x15`):

| track | frame bytes summed | slots |
|---|---|---|
| even t | 220 to 303 | 26 to 67 |
| odd t | 218 to 301 | 25 to 66 |

Inside it and not FASCIA's: slots 27, 31, 33, 37, 39, 46, 61 (machine records FASCIA does not use), 65 (no group owns
it, `docs/fx-master-modulation.md` line 2468), 66 (Filter Type, same file line 2478), 67 (a filter word; the filters
sit at 66 to 68, line 2437; I did not establish which control it is) and 25 on odd tracks. If any of them moves on a
FASCIA track (a filter control under an LFO would be the common one, if 67 is one), the patch reads as changed with
its 32 knobs untouched, and only on even tracks. **To check:** what slots 25 and 67 carry on a FASCIA track. Summing
the 32 slot halves, or the choices of 2G-B1, ends the question either way.

#### 2T-B1 (B): the release's own record says two tests exist that the tree does not have

`docs/qa/TAKEN-v0.60.md`:

- The design's runner list ends "a two-track row (a held vibraphone beside the snare) every vibraphone block clean".
  "Built" reports the bell rows and the "every" row only. `fsingle` has no second track (`git diff d6ed64a7 1d724bf1
  -- scripts/sharc_waverider_m5.py`: the only new row is `(118_700, "every")`). F61's measured harm to the *other*
  track, the worse half, is fixed by inference from "0 cut pieces", not by a row.
- G-C2 is "taken as a test: fsingle's heavy-then-light scene on STRATA, with the next rule". The next rule is built;
  there is no STRATA scene in the diff. It reads as taken; it is deferred.
- The "every" row asserts `ticks == 0` and nothing else: it does not say whether the notes are silent or started,
  and it has no control inside the step (`FSTRIKE_SAME` off must give cut pieces; today that is a line in TAKEN, 7 of
  8 before the fix, not something the gate runs). The charter's "each step keeps a negative control that fails".

#### 2G-C1 (C): the fingerprint is paid by every FASCIA slot on every block, and it is 98 instructions, not 25

`TAKEN-v0.60.md`: "~25 instructions a FASCIA slot a block". That is the count of lines. Executed, from `fascia.asm`
lines 204 to 223: 13 to set up, 21 passes of 4 (load, add, count, jump), 1 store to L2: **98 instructions and one L2
write a FASCIA slot a block**, voice or no voice, 16 slots at worst about 1,570 instructions a frame. Counted, not
measured as cycles. It is read on two occasions only: a block that strikes the slot (`own`) and a block that cuts it
(`cut_on`). Computed there instead (a leaf called from both), an idle or ringing slot pays nothing. With 2G-B1's
smaller fingerprint it is about a dozen instructions on a strike. Small against a frame of 666,667; it is listed
because this release is about notes that miss by 114 cycles.

#### 2G-C2 (C): a sum cannot tell two panels that trade a value

Words added, so two patches that differ by +k on one control and -k on another in the same half of a word (slots
of the same parity: DEC 40 and CLIK 44 are, DEC 40 and SHIFT 45 are not) have one fingerprint. The miss is in the safe
direction (the second patch is held to v0.59's rule: refused, where it might have started), and rare by hand. One
more instruction a pass (rotate the sum before adding) makes it order-sensitive. Moot if 2G-B1's fingerprint is taken.

#### 2G-C3 (C, a question): CUTFP is never cleared, where the design cleared it

The design: "A completed whole block clears CUTFP[t] (the patch fits now)". Built: "no clearing". Nothing in TAKEN
says why. By reading it costs little for the patch itself (once it plays, its cost word is its own again), but it
means one cut, from any cause, puts that panel on that slot under v0.59's rule until another panel is cut there:
through a project load, a machine change and back, and a held voice's silent probe (`PROBE_SILENT`), which also
writes CUTFP. **To run:** the bell alone, cut once by a one-block peak from another track, the peak gone, ENTRY
118,700: do its next seven notes start? If its cost word after the cut is its own whole cost they will; if it is
what DEAD_RAN floored it to, this is v0.59's lock-out again for a light patch, and the reason to clear.

#### 2X-C1 (C): tidiness

- `guard.STRIKE_SILENT` ("tried: no effect here") stays as 12 lines in `killed()` behind a False switch. It is not a
  previous implementation of anything shipped (the backups rule); a line in TAKEN holds the result.
- `TAKEN-stability.md` at `1d724bf1` has no row for F61, which this commit's message says it fixes (F62 and F63 are
  render ahead's and not this tree's).
- `guard.py`'s comment on `FSTRIKE_SAME` and the footprint entry both say "REVIEW-v0.60 G-B1"; neither says the
  fingerprint is of modulated values. Whoever reads it next will assume a patch.

### 3. Time and memory

Counted from committed files, `d6ed64a7` to `1d724bf1`: `fascia.json` 36,226 to 36,264 instructions (+38), the
object's last offset 160,100 to 160,272 (**+172 bytes**); no other object changed (`sharc_code.json`: only
`fascia`'s hash and parcels differ). L2: 17 words (CUTFP 16, FPW 1) in the walks' bookkeeping, zeroed at load by the
footprint's note (not checked by me). The image's room after this: not counted. No cycle measured; 2G-C1's count is
instructions.

### 4. What nobody asked (the charter's questions, for this diff only)

- **Does stock have this?** No: stock has no admission by cost. Nothing of stock's to use instead.
- **Measured or assumed?** The rule was measured on one scene with a still panel. That a patch *is* its panel sum is
  assumed, and the frame says otherwise (2G-B1, 2G-B2).
- **What does the player meet?** The owner's own way of working an Elektron: locks and LFOs on a busy project. A
  FASCIA snare that ticks only on the bars where its LFO is on, or only on even tracks, will be reported as random.
- **What can never be seen?** Which of the two rules a strike got. A refused note and a cut one look the same on the
  CPU mark. A count of "strikes taken as another patch" on the FUNC line's debug words would have shown 2G-B1 on the
  first photo.
- **Never tested because the builder wrote the test?** The "every" row was written to the fix: same panel, one
  track. See 2T-B1.
- **A simpler way?** 2G-B1's: compare what decides the weight, six halves, on the strike block only.

Part 2's subsystem was not taken again. The first pass took the sampler's pages; the next in the charter's turn is
FLEX and the recorder. The users' reports were not read: the bench is not attached to this task (the first pass said
the same; the task needs `De-Pattern/DN2-Rift-bench` added to it).

### 5. Optimizations

None done (no bench: no saving could be measured, so none is claimed). Proposed: 2G-C1, about 98 instructions a
FASCIA slot a block given back on every block that neither strikes nor cuts; an hour of session time with its runs.

### 6. For the build session

1. Run 2G-B1's two rows before the gate. If they tick, the choice is yours: hold v0.60 for a fingerprint of the
   weight, or ship it as "fixed for a still panel" and say so in the known issues.
2. 2G-B2: find what slots 25 and 67 hold on a FASCIA track, or stop summing them.
3. 2T-B1: the two-track row and a control inside the "every" row; correct TAKEN's G-C2 line to deferred.
4. 2G-C3: say in TAKEN why CUTFP is not cleared, or run its scene.
5. 2X-C1: F61's row in `TAKEN-stability.md`; the comment on what the fingerprint is.

### 7. Not checked, and what was examined

Examined: the four commits' diffs in `guard.py`, `fascia/program.py`, `sharc_waverider_m5.py`,
`docs/memmap-footprint.json`, `sharc_code.json`, `TAKEN-v0.60.md`; the three generated sites in `fascia.asm` against
their generators (registers: `panel_fp` clobbers R8 to R13 and I1 before GSTAMP is set and before `fascia_floor`
fills R13; `own()` uses R12, R13, I4 after the floor is in R11; `cut_on()` uses R9, R10, R13, I4 after `killed()` has
its cost in R8 and before KILL0 is stored from R11: no live value lost, by reading); the window's bounds for tracks 1
to 16; that only FASCIA's `around` carries stamp 1; the frame's contents in `docs/engine-state.md`, `docs/STATUS.md`
and `docs/fx-master-modulation.md`; the auditor's twenty-third report for F61 to F63.

Not checked: anything by running (no runner, no assembler, no emulator here); that `fascia.asm` is what the
generator emits at `1d724bf1` (the generator does not import here); the image's size; M6 being 4 in the walk where
`panel_fp` runs (assumed, as every `ldpost` there); the zeroing of `0x200a7400..` at load; whether the type and body
choices decide a strike's cost (2G-B1's proposal rests on it); the ColdFire side (unchanged in this diff); the
bench's feedback.
