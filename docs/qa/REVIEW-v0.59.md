# Release review: v0.59 (rc/v0.59 at `0d151056`, against v0.58, merge base `68377553`)

2026-12-14. **Mostly by reading.** This session had no SHARC runner, no ColdFire emulator and no toolchain, and the
private bench repository was not given to it (see "Not checked"). It did have the stock OS 1.11 file (from the owner's
project, used outside the tree and not committed), so three things below are **measured here** and marked so: the DSP
image built from this tree, a scan of the stock DSP section for references to the dropped reverb functions, and the
unit tests of the files this release touched. No cycle, no level and no screen was measured.

## 1. Headline

Nothing found that could harm a unit or lose data. The reverb core's removal holds up under a wider scan than the
tree's own test makes (D-C1). Four things a player could meet, none run by anyone yet:

1. `RETURN_MARGIN` is applied to **every** machine, on top of the quarter: a non-FASCIA voice left out for one block
   must now find 1.875 x its cost to come back on SAFE (1.25 x in v0.58). The comment, the switch's note and the scene
   it was tuned on are all FASCIA's (G-B1).
2. LOAD TO TRK from +DRIVE keeps **one** pending assignment and never drops it: a second LOAD TO TRK before the first
   lands loses the first, and a refused load leaves the assignment armed for later (L-B1). F52's longer wait widens it.
3. The three "kept strike at half" rules start a strike that does not fit and leave it to the deadline. No scene plays
   an entry where it truly does not fit, so nobody has heard what that is: a cut hit on every trig, or silence (K-B1).
4. The last commit's ColdFire change (F52) and `emu_reselect`'s change are unrun by their own commit messages, and
   five of the six new gate parts carry no negative control inside the step (T-B1).

## 2. Findings

### G-B1 (B): the return margin is on all machines and stacks on the quarter

`src/dnfw/perc/guard.py`, `budget_sounding` / `same()` (the block after `p.if_(11, "NE", 13, ... _budget_quarter, falls)`),
and the kept window's `same()` further down. Read, not run.

The `RETURN_MARGIN` block sits **after** the FASCIA / not-FASCIA branch, not inside `falls`. So for a voice whose
strikes word is not 0 (left out last block):

- FASCIA: tested at WHOLE x 1.5 (as the comment says);
- every other machine in the shared walk: `_budget_quarter` first (WHOLE x 1.25 on SAFE), then + half of that:
  **WHOLE x 1.875** on SAFE, x 1.5 on LOOSE. v0.58 asked x 1.25 and x 1.

FASCIA's WHOLE falls 1/256 a block while it waits, so its margin wears off. The other machines' WHOLE never falls, so
theirs does not: an ORGAN, STRATA, CONTOUR, LIGATURE or SPALL voice left out once comes back only when nearly twice
its cost is free, or through the rest (whose return, the kept window's `same()`, asks the margin too). That is the
shape of Q-R-19 and Q-R-21 (ORGAN and STRATA dropped with the guard on), made stricter. The measurement behind the
switch is `grest` at K 2.5, a FASCIA pad; no scene named in the commit measures a non-FASCIA return with it.

Either is cheap: (a) move the block inside `falls` (FASCIA only, as documented; saves the load for the others), or
(b) keep it for all and show it: `jorgan` and `grest` K 1.5 / K 2 with the count of blocks a non-FASCIA voice is left
out, margin on against off. Until one is done this is a protection that may trigger needlessly, with no number.

### L-B1 (B): LOAD TO TRK's pending assignment: one, never dropped

`csrc/sampler/rec.c:93-94` (`trk_pend_k`, `trk_pend_t`), `:1942-1950` (`lrpt_poll`), `:2718-2726` (the action). Read.

- **A second one loses the first.** LOAD TO TRK on track 1 (a sample not yet in the pool), then on track 2 before the
  first copy and its delivery are done: the pair is overwritten. Sample A arrives in the pool, track 1's SAMP never
  changes, nothing says so. v0.59's F52 fix (rightly) holds the assignment until the DSP has the frames, so the window
  is now the copy **plus** the delivery.
- **A refused load stays armed.** If the copy is refused (`smp_lp_full`: no slot or no room, `link.c:2859`),
  `smp_lib_slot_of` stays -1 and `trk_pend_k` is cleared by nothing: not by the refusal, not by closing the browser,
  not by a project change. If that library entry later reaches the pool by any route (LOAD TO PROJECT, minutes later,
  another project), the old assignment fires and sets SAMP on the remembered track number.

Fix: a small queue (or refuse the second with the page's BUSY), and drop the pending pair when the load is refused,
when the project changes, and after a time. Scene for the ColdFire bench: two LOAD TO TRKs back to back on two
tracks, both SAMPs set; a refused one followed by LOAD TO PROJECT of the same entry, the track untouched.

### K-B1 (B, to run): a kept strike asked half, where it does not fit at all

`junction/program.py` `guard_expect` (`KEPT_HALF`), `fascia/program.py` `fascia_floor` (`FKEPT_HALF`),
`guard.kept_floor` (`SKEPT_HALF`). Read.

All three halve the expectation of a strike refused last block and leave an under-guess to the machine's own deadline.
`jkept`, `fsteal` and `silt4` (a) play entries where the measured strike **fits**; `silt4` (b) is the one case where it
does not, and there the cut is bounded by `DEAD_RAN_ALL`, for SILT only ("not JUNCTION's: dkept"). Nobody has played
a JUNCTION or FASCIA strike at an entry where even the measured strike does not fit. By the code, each trig is
refused, kept, asked half, started one block late, and cut by the deadline: v0.58 gave silence there, v0.59 gives a
truncated hit on every trig, and whether the next trig is refused honestly or tried again depends on what the cut
block stored. A cut cymbal on every hit may be worse to play than none. Ask: `jkept` (c) CYMBAL at an entry above its
band (TAKEN-stability names 190,000), and `fsteal` at an entry where one vibraphone does not fit: what is heard, hit
by hit, and the DEAD count.

### T-B1 (B): unrun changes, and gate parts without a control

- `1b7831af` (F52): "Not yet run in the ColdFire emulator"; TAKEN-stability: "no ColdFire bench in this container".
  `lib.c` and `link.c` gained five commands in the same release. The full gate's link steps run on the laptop, but
  no step triggers a note between the copy and the delivery, which is F52's whole case (TAKEN: "next").
- `0a215d2b` (`emu_reselect`): "Not run yet". It changes what the step judges a FASCIA pick by.
- New gate parts (`gate_sharc.GROUPS`): `fwhole` has a control in the step (the poke is seen). `jkept`'s "control" is
  a case that passed before too: it cannot fail for the right reason. `fsteal`, `silt4`, `drel` have none in the step:
  their controls were single runs with a switch off, quoted in commit messages. `deadinit`'s third check
  (`bool(dsp.dead_code_sw())`) is true by construction. CLAUDE.md asks each step to keep a control that fails. Cheap
  form: each step runs its smallest case once more with its switch off and asserts the failure count the commit quotes
  (`fsteal` 0 of 4, `jkept` 0 of 4, `silt4` 25 cut blocks).

### D-C1 (C): the dropped reverb core: the proof is narrower than the claim (the wider scan is clean)

`src/dnfw/waverider/dsp.py` `_drop_dead`; `test/test_waverider_dsp.py` `test_dead_reverb_core_has_no_caller_but_the_patched_site`.

The test searches the stock section for one operand, the core's address. The three helpers are not searched, nor any
other encoding. **Measured here** on stock section 7 (836,956 bytes, sha256 `336e340aa0cdcd34...`):

- absolute operands (`hh 00 ll ll`) naming the four entries: 0xb829f0 x 1, 0xb82a17 x 8, 0xb82c39 x 2, all at load
  addresses inside the dropped functions; 0xb82d1a x 1, at 0x20006e1a, the patched site. None elsewhere.
- the four addresses as 32-bit words (either byte order, short-word or load form): none.
- 6-byte words outside the dropped code starting `3e..` whose 24-bit relative operand lands inside it: none.
- one loose match to look at with seldump, because this scan does not decode instructions: load 0x20004f64
  (sw 0xb827b2), bytes `0081 0000 3e02`, which read as a relative operand would name 0xb829f0. The stock bytes
  around it read `... be57 0081 0000 3e02 1000 0180 ...`, and `3e02 1000 ....` stands as a six-byte word of its own
  sixteen bytes earlier, so this is most likely the end of one instruction and the start of the next. Not decoded.
- the two tests pass here; the built image is 1,044,942 bytes (the commit's figure), the four entries are
  `3e0700000000` and the rest zero.

Three smaller things:

1. **Zeros are not traps.** Only each function's first instruction is `JUMP (PC, 0)`. An entry anywhere else (a stale
   return address, a table) runs through the zeros, which as far as I know decode as NOPs (not checked in the
   emulator), and out of the zone's end into live stock code at 0x200054B6 or 0x20006776. The comment says "never
   runs on into garbage". A trap as the **last** instruction of each of the two zones (12 bytes) makes that true.
2. **`DEAD_REVERB` is no longer a switch.** Measured: with it False this tree's image is 1,048,854 bytes, 279 over
   the 1 MiB limit. The backup rule's way back (turn it off) does not build. Say so beside the switch.
3. The test should hold what the scan above found: all four entries, and the count of their references by place.

### K-C1 (C): PEEK's kept sector is never forgotten

`csrc/sampler/link.c`, cmd 36: `pk_sec` / `pk_at` are statics inside the branch. `lib.c`'s READ forgets its sector on
every `lib_wr`; PEEK's is forgotten by nothing: `image_write` and `header_write` do not reset it. A computer that
reads the same sector twice with a change between (a page polling the first 112 bytes of the directory to see whether
the project changed is the natural case) gets the old bytes for as long as it asks only for that sector. Fix: `pk_at`
at file scope, reset in `image_write` and `header_write`. Read; the page that calls PEEK lives in the other
repository and was not read.

### K-C2 (C): READ fills the reply buffer to its last byte, held by nothing

`link.c:143` `rp[132]`, `TX_MAX 160`; `lib.c` cmd 38 writes 4 + 128. Counted: 132 of 132, and 6 + 151 + 1 = 158 of
160 after `pack7`. Correct today. One `_Static_assert` tying READ's 128 and PEEK's 112 to `sizeof rp` and `TX_MAX`
keeps the next command from walking past it.

### K-C3 (C): `lib-get` on the computer

`tools/dn2samples.py:426-466`. (a) The folder path from the instrument is split on `/` and used as directories
unfiltered: `..` leaves OUT_DIR, and a character Windows refuses stops the export halfway with a traceback; the
sample's own name is cleaned, the path is not. (b) A failed check prints "(read again)" and skips the sample; nothing
reads again, and the run ends as if whole. Count the skipped ones and say so at the end. (c) 128 bytes a call: the
tool prints its rate, but nobody has written down what a full +Drive takes. Worth one line in the manual once measured.

### F-C1 (C): F52's fix does not cover a delivery that fails

`link.c:2777-2783`, `:1439-1444`. `smp_lib_delivering()` is 0 again when `slot_range` refuses the slot or the +Drive
refuses a read (the loader goes to `L_IDLE`). SAMP is then set with the DSP holding nothing: F52's silent slot, by
the failure path. Rare; the retry (`l_retry_due`) may cover part of it. Read only.

### G-C2 (C, a question for the owner's D1): what "released" means for a sequenced note

`guard.skipped`, `STEAL_RELEASED`. RELEASED is set by the slot's note-off. A sequenced note's off comes one step
after its strike, so nearly every ringing FASCIA, SILT or JUNCTION voice in a pattern is "released" for almost all of
its sound. And "left out two blocks in a row while notes are struck" reads the strikes count and `TRIGPREV`
separately: a voice already in its 32-block rest is stolen by the first strike anywhere within `STRIKE_QUIET`. Both
follow the owner's decision (the oldest voice goes, with a fade). Two things to confirm: that a stolen tail is
counted somewhere the FUNC line shows (I did not find which counter takes it), and that the held-only protection is
understood to protect live playing and held pads, not patterns. (`steal()` sets the slot's rest and nothing else:
by reading, a stolen tail has no counter of its own.)

### X-C1 (C): tidiness

- The kept-half test is written three times (JUNCTION with R13, FASCIA and SILT with R4). `kept_floor` could serve
  all three.
- `lib.c` cmd 34's comment says "24 of its 35 letters"; `LIB_NAME` is 36 and the loop sends 12 bytes a name (correct,
  the last is the terminator).
- `RETURN_MARGIN`'s note and comment say FASCIA (G-B1).
- `SILT_TRIG_ROOM` 30,000 is under the strike it lets in (33,700 at K 1.3 by its own comment) and was set from one
  note that missed by 301 cycles. It leans on SILT's deadline; say so in the constant's note, and give it a second scene.

## 3. Time and memory

**Measured here** (stock OS 1.11, this tree): the DSP image 1,044,942 of 1,048,575 bytes, **3,633 to spare** (v0.58:
173, the build session's figure). The drop saves 3,912 stream bytes (4,058 code bytes, less four block headers and
traps). Without the drop the tree does not fit (D-C1, 2). Objects from `sharc_code.json` against v0.58: `fascia`
159,610 -> 160,060 (+450), the rest unchanged; all objects 217,126 -> 217,576. So stage 2's first part and report
18's fixes cost 450 bytes of the 3,912 freed.

**No cycle was measured.** New work on every tested block that has no ledger row: WHOLE's fall (a store a block for
each FASCIA voice), the return margin's load and test (every machine), the kept-half test on every strike of three
machines, `PROBE_SILENT`'s 32-word zero on a cut try. Each is a handful of instructions; the row is still owed, with
v0.58's WATR row.

## 4. What nobody asked

**Subsystem taken: the sampler's +DRIVE side, from the player's seat**: LOAD TO TRK from the browser through the copy,
the delivery and the assignment (`rec.c`, `link.c` `lp_poll` / `lp_step` / `smp_lib_*`), and the library's link
commands old and new (`lib.c` `smp_lib_rx`). It was next in turn, the release touches it, and it holds an open bug
(the silent sample after CLEAR + reload) and the one request users repeated (getting samples back off the +Drive). The
sampler's pages, lists and naming screens were **not** read: they are still next. Then: FLEX and the recorder.

- **Does stock have this?** The Digitone II has no samples; the model is the Digitakt II, where LOAD TO TRACK shows
  its progress and the track plays the sample when it returns. Ours returns at once and assigns in the background:
  quicker, but the wait has no sign (below). For the export, Elektron's Transfer moves whole files; ours answers 128
  bytes a call. Weaker in speed, enough for kits; unmeasured.
- **Measured or assumed?** READ's 128 and PEEK's 112: counted against the buffers (K-C2). The pending assignment has
  no timeout at all (L-B1). `LPQ`, the copy queue's length, was not checked against how many LOAD TO TRKs a player can
  fire.
- **The first five minutes.** Open +DRIVE, LOAD TO TRK, play the track at once: silence until the copy and the
  delivery are done (by design since F52, and right), then the next trig plays. A player who presses the trig key
  during the wait hears nothing and has no way to know whether it is loading or failed.
- **What can never be seen.** The wait itself; a lost first assignment (L-B1); a stale one firing later (L-B1); a
  delivery that failed (F-C1). `smp_lp_full` reaches the screen (NO ROOM / NO FREE SLOT); the others reach nothing.
- **Never tested because the builder wrote the test.** The `lib` scenario reads two samples back and checks refusals;
  the unit tests run `lib-get` on a fake link. Nobody has run READ while the sequencer plays sample tracks, while a
  preview loads, or against a library entry whose index is damaged (frames beyond its sectors: `lib_rd`'s range check
  bounds it to the library, so it would read a neighbour's audio, never write).
- **A simpler way?** One "this slot is with the DSP" flag per pool slot, set by the delivery, would serve F52, F-C1
  and the page's sign at once, in place of inferring it from `one_due` and the loader's state.

**The users' reports and their causes** (from the owner's project copy of QA's assessment of 2026-12-13; the bench
itself was not readable here, ids only):

| id | complaint | cause |
|---|---|---|
| Q-R-18 | FASCIA starts no note on SAFE on one unit | named: the strike asked the floor against the halfway line (v0.57/v0.58), then the new note refused in favour of the old (v0.59 `FKEPT_HALF`, `STEAL_RELEASED`). Not confirmed on a unit |
| Q-R-20 | SILT notes dropped, a different track each time | named: F48, the last-walked strike refused for good (`SKEPT_HALF`); TAKEN-stability keeps one case open (a re-struck sounding slot) |
| Q-R-19, Q-R-21 | ORGAN and STRATA voices dropped with the guard on | **unexplained** in the tree; G-B1 makes their way back stricter in v0.59. Grade B by the charter |
| Q-R-13 | fades on FASCIA, STRATA (SILT, SPALL at times) | named as likeliest (the guard thinning under full stock frames); awaiting the owner's FUNC photos |
| (CLAUDE.md, open bugs) | a sample silent for a while after CLEAR + reload | named: F52. Fixed by reading; unrun (T-B1) |
| Q-D-20 | samples back off the +Drive | answered by `lib-get` and link 12 in this release (the owner's word of 2026-12-13, by the commit). Not yet run against a unit |
| (CLAUDE.md, open bugs), Q-R-10, Q-R-14 | click when switching; JUNCTION hats glitch; +DRIVE previews loud; MAIN records nothing with USB; VOLUME before or after the drive | **unexplained** / open; nothing in this diff touches them |

## 5. Optimizations

None done: no runner here to measure a cost or a likeness. Proposed, small: `RETURN_MARGIN` inside `falls` removes
four instructions from every non-FASCIA sounding block (G-B1 a); one `kept_floor` for three machines (X-C1) gives
back a few dozen image bytes.

## 6. For the build session

1. G-B1: move the margin inside `falls`, or measure it on `jorgan` / `grest` for the other machines.
2. L-B1: drop `trk_pend_k` on a refused load and a project change; queue or refuse a second LOAD TO TRK.
3. K-B1: `jkept` (c) and an `fsteal` case where the strike does not fit; listen to the result.
4. T-B1: run F52 and `emu_reselect` on the laptop before the gate; a control inside `fsteal`, `silt4`, `drel`, `jkept`.
5. D-C1: a trap at each zone's end; the test widened to the four entries; disassemble 0x20004f64; note that
   `DEAD_REVERB = False` no longer fits.
6. K-C1: reset `pk_at` in `image_write` and `header_write`.
7. K-C2: the `_Static_assert`. K-C3: clean the folder path, count skipped samples. F-C1: assign only on a delivery
   that happened. X-C1: the comments.

## 7. Not checked

- Anything that needs the SHARC runner or the ColdFire emulator: every scene, every cycle, every screen. The bench
  repository (`De-Pattern/DN2-Rift-bench`) was not in this session's access, so `feedback/LATEST.md`, `RESUME.md` and
  the emulators' setup were not read; the users' reports came from the project copy of one day's assessment.
- `scripts/sharc_waverider_m5.py`'s new steps were read by their docstrings and checks' names, not line by line.
- `fascia.asm` (regenerated, 22,000 lines changed) was not compared with a regeneration: no selas here.
- `waverider_code.json` (the ColdFire chunk) was not rebuilt or checked against `csrc/`.
- The patcher page's use of commands 34 to 36 (the other repository).
- Four of `test_waverider_dsp.py`'s tests could not run here (they need a Digitakt section beside the tree); the
  other 39 in the four touched test files passed.
- G-B1, L-B1, K-B1, K-C1 and F-C1 are readings. Each names the scene that would settle it.
