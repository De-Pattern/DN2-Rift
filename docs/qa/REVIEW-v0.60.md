# Release review: v0.60 (rc/v0.60 at `d6ed64a7`, against v0.59's source `3ea878b3`)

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
- `step_fsingle`: `FS_HEAVY` and `FS_DEBUG` are read from the environment inside a gated step. They are traced by the
  reuse cache only if the cache hashes the environment; if it does not, a pass recorded with `FS_HEAVY` set (one run
  instead of nine) could be reused as the full step. Worth one look at `gate_cache.py` (not read in this pass).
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

**Subsystem taken: the sampler's pages, lists and naming screens** (next in turn since REVIEW-v0.58; the users'
reports name nothing newer: QA's assessment of 2026-12-14, read from the owner's project copy, has no new RIFT bug).
**Still to come in this report's second commit**; this first commit was pushed for the 45 minutes with Part 1.

**The users' reports and their causes** (ids only; the bench was not readable from this run, so this is from the
tree, the last review, and the project copy of QA's assessment of 2026-12-14):

| id | complaint | cause |
|---|---|---|
| Q-R-18 | FASCIA starts no note on SAFE on one unit | named, three times over: the floor against the halfway line (v0.58), the new note refused for the old (v0.59), and now the voice before's cost refusing every strike (v0.60, this release). Each fix is the runner's; **no result from a unit yet** for any of them |
| Q-R-13 | fades on FASCIA, STRATA (SILT, SPALL at times) | named as likeliest (the guard thinning under full stock frames); waits on the owner's FUNC photos. G-B1's tick would be heard on the same projects |
| Q-R-20 | SILT notes dropped, a different track each time | named (the auditor's F48; `SKEPT_HALF`, `KEPT_CLEARS`) |
| Q-R-19, Q-R-21 | ORGAN and STRATA voices dropped with the guard on | **unexplained**; G-C2 above is a candidate to try for STRATA. Grade B by the charter, a second release running |
| the click when switching machines | named by the auditor's report 23: `FADE_ON_CHANGE` has been off since before v0.58, so the old voice is cut from its last sample. **Open in v0.58, v0.59 and v0.60**; no fix in a release tree |
| Q-R-10 | MAIN records nothing with USB attached | candidate (stock's INT TO MAIN, the auditor's F56); waits on the owner's check |
| a sample silent after CLEAR + reload | named (F52), fixed in v0.59 by reading; its trigger-during-delivery scene still deferred |
| +DRIVE previews loud; slight distortion on a sample; JUNCTION hats glitch; Q-R-14 | **unexplained** / open; nothing in this diff touches them |

## 5. Optimizations

None done (no bench, so no cost and no likeness could be measured; the charter allows none without them). None
proposed from this diff.

## 6. For the build session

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
- `gate_cache.py` (X-C1's question); `releases/v0.60.md` and `FIRMWARE.md` (not on the branch yet).
- The bench's `feedback/LATEST.md` itself: `De-Pattern/DN2-Rift-bench` was not attached to this scheduled run.
