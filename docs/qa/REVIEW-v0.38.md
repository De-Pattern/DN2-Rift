# Review of v0.38 TELL

`rc/v0.38` at `7405e7b`. The last released tag on the remote is `v0.35`; `REVIEW-v0.37.md` read up to
`c9b4046`. This pass read everything since: v0.37's own take-up of that review, which no review had read
(`34823ee`, `aa0e15c`, `7d86251`, `b1dedee`, `60e5218`), and v0.38's commits (`43db100`, `43831d7`, `e5fcad1`,
`82330d2`, `7405e7b`). Items are **T-A1, T-B1 ... T-B3, T-C1 ... T-C6, T-P1** (the diff) and **N-...** (Part 2,
CONTOUR).

Reviewed 2026-11-30 by a fresh session, fired at 14:09 UTC with no message; `rc/v0.38` is the newest `rc/*`
with no review.

**How it was done.** The C by reading. The Python side ran, with the stock OS 1.11 and the Digitakt, Machinedrum
and Monomachine images: the build for its sizes (`dnfw mods apply`, preflight 21/21, **not gated, not booted,
not kept**) at `c9b4046`, `65ff1d1` and `7405e7b`, and stock's label font read out of the stock image for the new
words' widths. **No ColdFire or SHARC emulator, no ColdFire C compiler, and no access to the bench repository**
(a scheduled run cannot add one; tenth review running), so no feedback report was read, no screen was drawn and
no gate step was run. Every C finding is *read*. A number is *measured* only where it says so. Nothing here is a
gate result.

## 0. Fired a second time: the same commit

The task fired again at 14:31 UTC with the build session's line: v0.38 TELL, `rc/v0.38`, `7405e7bd8`, the last
released tag `v0.35`; v0.36 and v0.37 are folded into this release and were never released on their own; v0.38's
own diff is `65ff1d1..7405e7bd8` with the harness fix `60e5218`. `rc/v0.38` has not moved and is the commit this
report is on; that diff, `60e5218` and v0.37's take-up before it are what this pass read. By the charter (one
pass a release) nothing was reviewed again. What the line changes in how to read this report (*measured* by
`git grep` / `git diff` at the tag `v0.35`):

- **T-A1 is in v0.35 as players have it** (`pools.c:618`, `:931`, `:937` there: the same -1 and the same
  adoption), so it is not a reason to hold v0.38, and v0.38 is the first chance to mend it.
- **N-B1, N-B2, N-B3 and N-C1 to N-C4 are in v0.35 too**: `src/dnfw/contour` does not differ between the tag and
  `7405e7b`.
- **Players go from v0.35 to v0.38 in one step.** Every word and refusal path of v0.36 and v0.37 reaches them
  first in this release, so T-B1, T-B2 and T-B3 are all new to them here, and the items `TAKEN-v0.36.md` and
  `TAKEN-v0.37.md` deferred "to v0.38" (T-C4) have had no release in between. The notes for v0.38 carry three
  releases' changes; this pass did not read them (`releases/v0.38.md` is not on the branch).

## 1. Headline

**One grade A item, older than this release and in every release with the pools (T-A1): a LOAD or NEW whose
first superblock write the +Drive refuses ends with the pool of the project you left written into the list of
the project you loaded.** v0.36 stopped that adoption for a refused *read* (-2); a refused *write* at the same
place answers -1 and is still adopted. It needs the device to refuse a write at a project change: the same
fault cases 10d, 10f and 10g are built for, and one this session cannot say has ever happened on a unit. No gate
case refuses the superblock.

Nothing in v0.38's own five commits could harm a unit. What a player would meet, all *read*:

- **T-B1: a list given up at a project change still has no word**, and with v0.38's back-off the list can be
  further behind when it is given up. `TAKEN-v0.37.md` named v0.38 for this word.
- **T-B2: the new words take the browser's title for as long as they last, and one lasts until power-off.**
  While POOLS OFF: LIST UNREAD or LIST NOT READ: RELOAD is up the browser shows no `n SELECTED`, no folder path
  and no `ASSIGN SAMPLE > Annn`. And they are only in the browser: the player who records after a refused LOAD
  without opening it is told nothing, which was Y-B3's point.
- **T-B3: POOLS OFF: LIST UNREAD has no gate step, gives the player nothing to do, and covers one of the four
  ways the pools go off at power-on.**

**Part 2 (CONTOUR, played in its bit-exact model) found three things a player meets on the init patch:**
with FDBK up a held note is silent for the first half second and then speaks (N-B1); on the FM surface at C2
and C3 FDBK 8 to 64 is silent for good, the v0.35 rescue not seeing it (N-B2); and a CONTOUR voice has no end:
once played it costs its block until it is stolen (N-B3, *read*).

The image is where v0.37 left it: **897 bytes** under the 2 MiB limit (*measured*). The room pass
`TAKEN-v0.37.md` said v0.38 would open with is not in this branch.

## 2. Findings

### Grade A

**T-A1 (A, *read*; not this release's). A refused superblock write at a LOAD puts project A's pool in project
B's list.**

- `pools.c:657`: `apply()` answers -1 when its `sb_store()` fails, before anything of the pool has moved: the
  pool, its directory and `smp_pl_owner` are still project A's.
- `pools.c:995`: `pl_refused_act = apply(sw_kind, sw_slot) == -2 ? sw_slot : -1;` Only -2 holds the adoption.
- `pools.c:1001-1006`, the next pass: the OS's slot is B, the owner is A, `B == E`, `act != pl_refused_act`, so
  `smp_pl_owner = act; dirty = 1`. "The slot byte moved anyway ... the pool stays, and is the new slot's": right
  for SAVE AS, wrong here.
- `pools.c:1017` then `write_owner()`: `snapshot()` of A's pool, `list_write(B, ...)` into the older of B's two
  copies with the higher sequence. B's list is now A's pool. B's own list is the other copy until B's next list
  write (any recording, delete, rename, or the fill step), then it is gone, and its recordings' frames are no
  longer reserved.
- If the device is still refusing, that write is refused too and PROJECT LIST NOT SAVED comes up: the retry
  then writes A's pool over B's list as soon as the device answers. The word names the wrong danger.
- Power-off does not undo it: `sb_pend` / `sb_pslot` stay set, so power-on runs case 3, `apply(1, B)`, and reads
  B's newest copy: A's pool.
- NEW the same way: the new project owns A's pool, not an empty one.

ERASE MOD DATA's lock makes `pl_wr` answer -1 too (`pools.c:205`) and walks the same path after a LOAD, but
every later write is refused until power-off, so nothing lands; *read*, not run.

The mend is small: any answer but 0 from `apply()` that came before the pool moved holds the adoption as -2
does (and has a word). The second -1 (`pools.c`, `smp_pl_dir_commit` failing after the directory was copied) is
a different state, the pool already B's in RAM, and was not followed further. **The case to add, with its
control:** `io["refuse_w"]` = the two superblock sectors (`PL_SB`, `PL_SB + 1`) during a LOAD of 7 from 9, then
let go and three seconds of settle: project 7's list sectors unchanged and the owner still 9. Today's code fails
it. Control: the same LOAD with nothing refused switches.

### Grade B

**T-B1 (B, *read*). A list given up at a project change has no sign, and v0.38 lets it fall further behind.**
`pools.c:990`: at a switch the old project's list gets one last try; if it is refused, `smp_pl_wr_fails++` and
the switch goes on, `apply()` clears `dirty` and the word (`held(0)`, v0.37's Y-B2). Every pool change since the
last list write that went through (a recording kept, a delete, a rename) is not in that project's list when it
is loaded again. Y-B2 was "taken in part ... a word of its own for a list given up at a switch: v0.38"; there is
none in `smp_pl_word`. v0.38's back-off (`pools.c:1013`) widens what can be owed: before, the list was tried
every two seconds; now up to 64 seconds pass between tries after the device is back. **A question nobody asked:**
why does a switch go on when the old list could not be written? Refusing it as -2 does (the pool and its owner
kept, a word, load again) loses nothing; going on can lose a recording.

**T-B2 (B, *read*; Y-C4 again, larger). The words hold the browser's title, one of them until power-off; and
they are on no other page.** `smp_page.c:2345`: `plw` is drawn before `n SELECTED`, SAMPLES, +DRIVE,
`ASSIGN SAMPLE > Annn` and the folder's path. PROJECT LIST NOT SAVED now lasts as long as the device refuses
(for good, if it does); LIST NOT READ: RELOAD until the project is loaded again; POOLS OFF: LIST UNREAD until
power-off (`smp_pl_boot_case` never changes after `pl_boot`). For that time a player ticking samples cannot see
how many, cannot see which folder the list is, and cannot see which slot an assign goes to. Y-C4 was deferred to
v0.38 "with Y-B3's word on the SAMPLE page"; the word is in the browser only. Y-B3's harm was a recording made
after a refused LOAD going into the other project's list: that player is on the RECORDER or a SAMPLE page, not
in the browser. Simplest: show the word for two seconds when the browser opens and when it changes (the
`smp_fb_say` mechanism already does this), and keep one short mark elsewhere.

**T-B3 (B, *read*). POOLS OFF: LIST UNREAD: no step, no remedy, one cause of four.**
- No gate case reads it: `emu_pools.py` asks for LIST NOT READ: RELOAD (10c) and PROJECT LIST NOT SAVED (10d),
  never this word (`grep`: no match). A new screen state with no step and no control.
- The manual's line says when it shows, not what to do (power off and on). "POOLS" is not a word the player
  has met on the unit that this pass could find.
- The pools also go off at power-on, with no word, when the superblock read is refused, when the first
  `sb_store()` fails (`pools.c:802`) and when `!BLK_READY || BLK_SECTORS < PL_END` (`pools.c:779`). In all four
  `smp_pl_poll` returns at once for the whole power-on: every project shares one pool and no list is written.
  What that does to a project's list at the next power-on (the "image newer than its owner's list" rule,
  `pools.c:823`) was not followed here; it should be one case in `emu_pools.py` before the word promises anything.

### Grade C

**T-C1. The back-off's numbers are assumed, and its ceiling has no step.** Two seconds, doubling, 64 seconds:
none measured on a unit; nothing in the tree says what a refusal on a +Drive looks like or how long one lasts.
`smp_pl_wr_fails` and `smp_pl_refused` are read by the gate only (no telemetry or probe read-out names them), so
a tester cannot tell us either. 10g stops at the third try (2 s, 4 s): the `pl_wr_held > 6u ? 5u` arm of
`pools.c:1013` is never run, so a ceiling of the wrong size passes. The wait is not shortened by a new change
or by opening the browser, so after the device is back the word can stay up to 64 s; the manual says "until it
is written", which is true and slower than a player would guess. By reading the arithmetic is right for 1 to 7
refusals and above (2, 4, 8, 16, 32, 64, 64 s).

**T-C2. M-C1's sweep case runs for one pair in one direction, and nothing says it ran.**
`emu_machine_sweep.py:210`: the 2 is put only when the pick before was a synth of the three and this one is too.
In `LIST_NEW` that is LIGATURE then DIGIDRUM, once (FASCIA is followed by ORGAN). If the list's order changes
the case is gone and the step stays green: no fact counts it. "The FX machines still at one" from a synth with
a count of 2 is not run (no FX machine follows one of the three in the list). The rule in `rec.c:1250` reads
right, and `WR_ONE_SYNTH` (types 18, 21, 22) is inside `WR_ONE_VOICE`.

**T-C3. M-B1 is half taken, and its step does not go through the key.** `flex_fresh` covers BUF and FLEX REC's
settings. The other half of M-B1, a cleared ONESHOT, STRETCH, REPITCH or FLEX track's LEN (`rec.c:1196-1207`,
still tied to `was != type`), is not in the clear, and M-B2 (YES on the machine the track already has) has no
case. `emu_flexcore.py:454-463` calls `fsc_cleared` itself with BUF set by hand: it shows the routine, not that
TRK + CLEAR reaches it with the track still FLEX, nor that stock's clear leaves BUF off 01 first. `ship_gate.py`'s
v0.4 cases name TRK + CLEAR for the other machines (how they drive it was not read); FLEX wants the same door.

**T-C4. Rows owed.** `TAKEN-v0.37.md` sent these to v0.38 and this branch has none of them: Y-B2's word (T-B1),
Y-C2 (a step that reads the title's pixels: the words are read through `smp_pl_word`, never off the screen),
Y-C4 (T-B2), F-B1 (FASCIA, the owner's ear), M-B2, M-C4 (the room pass). Each needs a row with a named release.

**T-C5. Room (*measured*).** 897 bytes under the 2 MiB limit at `7405e7b`, the same as v0.37 as it was gated
from (`65ff1d1`); `c9b4046` was 998. Eight packets of 101. v0.38 cost no packet by the luck of the packing, not
by a room pass. The v0.36 review's proposal stands a third time: a preflight line that fails below a floor.

**T-C6. The harness's refusal sets.** `emu_waverider_menu.py:152`: a `refuse` that is not a set is now ignored
without a word. Every case in `emu_pools.py` passes a set today (`grep`); a later case passing a list or range
would refuse nothing and, where its fact is "the list untouched", pass. Fail on any other type but slicebusy's.

**T-P1. One more handle, by its look.** `src/dnfw/sampler/program.py:3500`, the name before "a tester" in the
preview's comment. The five handles Y-P1 named are gone from the tree (`git grep`, the generated chunk and
`site/` included; the CHORUS credit stays by `TAKEN-v0.32.md`).

**Read and found right:** `held()` and its callers, in order (`write_owner`'s own `held(0)` before the caller's);
`list_read`'s two early -2s (Y-A1) and that nothing after them still reads `refused`; `pc_top` cleared when no
load runs; `smp_fb_mark_unused`'s two passes (the ticks kept when nothing is found, and when the scan fails);
`rec_poll`'s 3000 frames against the draw's 3000; `fsc_clear_hook` passes every track to `fsc_cleared` with no
test of its type; `smp_pl_unsaved` has no caller left and `smp_pl_word` is in the symbols; 10d's control (2,990
frames: nothing tried) and 10e's (the older copy refused: no reason to stop). **The words fit** (*measured* from
stock's label font, the width table at `0x40291774`): LIST NOT READ: RELOAD 68 columns of glyph, 88 with a column
between letters; POOLS OFF: LIST UNREAD 73 / 94; of 128; `:` is one column.

## 3. Time and memory

No DSP file differs between `c9b4046` and `7405e7b` but comments (`git diff` over `csrc/waverider/sharc`,
`sharc_code.json`, `fascia`, `contour`: empty; `perc/program.py`, `sampler/program.py`, `sampler/machines.py`:
a name in a comment each). The DSP upload is the same size to the byte. No block cost was measured.

*Measured* (`dnfw mods apply` on the stock OS 1.11, `safety.preflight`'s lines; not gated, deleted):

| | v0.37 as reviewed `c9b4046` | v0.37 as gated from `65ff1d1` | v0.38 `7405e7b` |
|---|---|---|---|
| image under the 2 MiB USB limit | +998 (2,096,154) | +897 (2,096,255) | **+897 (2,096,255)** |
| DSP upload, unpacked, of 1,048,575 | 1,044,034 (4,541 to spare) | 1,044,034 | 1,044,034 (4,541) |
| DSP upload, stored | 670,344 | 670,344 | 670,344 |

## 4. What nobody asked

**The subsystem: CONTOUR**, next in turn after the v0.37 pass's FASCIA (the bench's feedback could not be read,
so the choice is by turn). **Next in turn: SPALL.** Read whole: `contour/live.py`, `machines.py`, the voice's
life in `program.py`, `test_contour*.py`'s feedback tests. Played in `live.py` (the model the DSP is held to bit
for bit), 48 kHz, every control at its default unless named; the scripts and their output's cases are in
`docs/qa/v0.38/`. Nothing here was heard on a unit or run on the SHARC emulator.

**N-B1 (B, *measured*). With FDBK up, a note on the init patch is silent for its first half second.** A held
note, RMS in each 100 ms (`contour_fdbk_timeline.py`); FDBK 0 is -11 dB throughout:

| note, FDBK | 0 to 500 ms | from | then |
|---|---|---|---|
| C3, 32 | -39, -31, -45 dB for 300 ms | 300 ms | -17 dB |
| C3, 64 | -44, -50, -34, -50, -50 dB | 600 ms | -19 dB |
| C2, 32 | -45, -51, -32, -51, -51, -51 dB | 700 ms | -19 dB |
| C4, 127 | -45, -49, -36, -49, -49 dB | 600 ms | -19 dB |
| C3, 127 | -49 to -55 dB for 1.1 s | 1.2 s | -21 dB |
| C5, 127 | -22, -16, -24 dB | at once | -18 dB |

Six of the eight surfaces do it at C3, FDBK 64 (`contour_fm_surface.py`): the first 500 ms against the last
third of a second: SINE -40 / -19 dB, FOLD -42 / -19, EDGE -40 / -19, RING -45 / -18, FM -45 / silent (N-B2),
CHEB -28 / -21; CHAOS and BITS start at their level. A sequenced note is shorter than this: on a pattern the
track is silent, and held on the keys it comes in late. Every such voice at or below B3 is already rescued
(`rs` set) and still takes this long; above B3 the centred model does it alone (C4, FDBK 112 and 127). When it
does come in, FOLD and RING peak at 1.23 and 1.25 where the init patch peaks at 0.49. **Why no test saw it:**
the rescue's test (`test_contour`, `_tail`) reads the last 33 ms of a 133 ms note against 0.001 (-60 dB), and
v0.33's "never stalls" reads late in the note: "not silent at the end" passes a note that is 30 dB down for
half a second. v0.34's curve kept this part of the knob because the owner liked 1 to 5; by the scan in
`contour_tune_fdbk.py` (the last third of half a second) this is the knob from 24 at C2, from 64 at C3 and from 112
at B3 and C4, and C3 is already 300 ms late at 32. The cause was not traced past "the orbit stands still, then lets go".

**N-B2 (B, *measured*). The FM surface at C2 and C3: FDBK 8, 16, 32 and 64 are silent for good.** Last third of
a second: -108 to -131 dB, `rs` 0, z standing at a constant (`contour_fm_surface.py`). FDBK 2, 4 and 127 sound;
B3, C4 and C5 sound at every FDBK tried. This is S-B1 (v0.34) again on a surface the rescue's test does not
have (it runs SINE, EDGE, CHEB and CHAOS at FDBK 3 to 6). The rescue asks for z within 2^-20 of the last for
512 samples; the v0.35 review tightened it from 2^-12 (K-B1). On this surface the stopped orbit does not hold
that still, by its look (`rs` 0 with z the same to three places at the end; not traced), so the watch never fires. A limit set for one case and not swept: the charter's "measured or
assumed". The test wanted: every surface x C2, C3, B3 x FDBK 2, 8, 32, 64, 127, the first 250 ms and the last,
each within a stated distance of FDBK 0's level.

**N-B3 (B, *read*; its cost not measured). A CONTOUR voice never ends.** `contour/program.py:163-170`: `on` is
set by a trigger; the only place it is cleared is `stolen_check` (`:177-184`). There is no end test (FASCIA has
one before its VCA, LIGATURE counts quiet blocks, DIGIDRUM ends). The orbit is a steady tone, so after the
track's amp envelope has closed the voice still renders its whole block, every block, in every slot that has
played, until the guard steals it or the track's machine changes. The ledger's last measured figure is 25,400
cycles a block for one step (the v0.27 tree; not measured since) against about 250,000 free in a frame: a
chromatic run over ten slots would hold the frame's free time with nothing sounding, and the guard then leaves
out voices that are sounding. The owner's "CONTOUR is having a very hard time playing more than 1 voice"
(2026-11-25) was answered in the guard's expectation; nobody asked what the voices that are not sounding cost.
`claude/contour-feedback-finding` (2026-11-29) put the question ("how many voices one chromatic run leaves
rendering") and no review or TAKEN file answers it. Not read: whether the frame around the voice has an end of
its own that this pass missed; the runner's `rcost` after a run of notes would say in one step. If it holds,
the mend needs the amp envelope's state or a rule (no note held and N blocks since release), and a likeness
run, so it is a proposal, not a cleanup.

**N-C1 (C, *measured*). TUNE cannot set a fifth, a fourth or a semitone.** TUNE rides a record of 0..120 that
the DSP stretches to the knob's 0..127 (`program.py`, `read_knobs`, and `guard_expect`'s own comment), 0.375 semitones a knob step: 113 steps of
37.5 cents and 7 of 75 (knob values 9, 27, 45, 63, 82, 100, 118 are never reached). Exact: the octaves and
every third semitone. A fifth is 12.5 cents sharp or 25 flat, a semitone 12.5 off, and the top is +23.625
where the bottom is -24 (`contour_tune_fdbk.py`). What the screen shows for it was not drawn; if it shows -60 to
+60 the octave is at 30 and 31. Stock's own tunes are in semitones with a fine part. Simplest: 0.4 of a
semitone a record step (+-24 exactly, every second semitone and the fifths within reach), or semitones.

**N-C2 (C, *measured*). Two surfaces start every note with a step.** The first sample out at C3: FM +0.49 of a
peak of 0.64, RING -0.51 of 0.87 (C5: +0.52, -0.58); WARP 127 on SINE -0.37. The phases start at 0 and those
surfaces are not 0 there. With the track's attack at 0 that is a click on each note; whether stock's amp
envelope hides it on the unit is the owner's ear. CHAOS is +0.39 at C5; the others start within 0.17.

**N-C3 (C, *measured*). The surfaces are 5.5 dB apart at the init patch**, so SURF and MORPH are also a level
control: CHEB -12.2 dB, SINE -11.3, BITS -10.9, FM -8.1, EDGE -7.8, FOLD -7.7, CHAOS -7.0, RING -6.7 (C3). One
gain a surface would level them; a sound change, the owner's.

**N-C4 (C, *measured*). SIZX at 0 is silence on the init patch** (the orbit has no width; SINE is 0 on that
line); SIZY at 0 is not (-6.1 dB). By the model's design, but it is one knob, an LFO or a p-lock away from a
dead track, and nothing says so. LEV 0 is silence as it should be. **The bottom octaves are thinner:** -12.8 dB
at C1 and -14.8 at C0 against -11.1 from C4 up (the DC blocker at 0.995, about 38 Hz).

**Found right (earned, *measured*):** no NaN in any of the 200 or so renders; the pitch of the init patch
within about 1 cent (the FFT's reach) from C2 to C8 with FDBK 0; every control but SIZX, LEV and FDBK at 0 and at 127 sounds, within
-16.7 to -5.9 dB; GRIT, DRFT, ROT and the centres do not move the level.

The charter's questions, for CONTOUR and for the diff:

- **Stock's equivalent?** Stock tells the player nothing of a +Drive refusal either, that this pass knows; not
  checked in stock's code. The title line is ours.
- **Measured or assumed?** Every number of the refusal family is assumed (T-C1), and the fault itself has no
  sighting this session can point to. If it never happens on a unit, v0.36 to v0.38 spent three releases on
  it; if it does, T-A1 is its worst case and has no step. Either way one
  read-out of `smp_pl_wr_fails` and `smp_pl_refused` on a tester's unit would settle what to build next.
- **No sign on the screen?** T-A1, T-B1, three of T-B3's four. A CONTOUR voice rendering unheard (N-B3) shows only as
  other voices left out.
- **Never tested?** CONTOUR's first half second of a note, and the FM surface under the rescue (N-B1, N-B2:
  the session that built the rescue wrote its four cases). The superblock refused (T-A1); POOLS OFF's word and what a pools-off power-on does to the
  lists (T-B3); the back-off's ceiling (T-C1); TRK + CLEAR through the key on FLEX (T-C3).
- **A simpler way?** One rule for every refused read or write at a switch: no switch, the pool kept, one word
  (T-A1, T-B1). One two-second word instead of a held title (T-B2).

**The users' reports and their causes: not done.** The bench could not be read (tenth review). By the charter
that leaves every recurring complaint in the bench unexplained by this pass.

## 5. Optimizations

None done. None from the diff (it has no DSP change). **Proposed, not started (the owner's word first):**

- **An end for a CONTOUR voice (N-B3).** Expected saving: a whole block (25,400 cycles at one step by the
  ledger's last measured figure) for every slot that has played and is no longer heard; first the one `rcost`
  run that says whether it holds. Size: two to three hours with the SHARC runner (the rule, the model, the
  program, the likeness run: a released note's tail must not change).
- **N-B1 and N-B2 are sound changes** (how fast a stopped orbit lets go; the rescue's reach): the owner's ear
  first, with renders. None was made here: this pass did not write a mend to render against.

## 6. For the build session

1. T-A1: hold the adoption for every non-zero answer of `apply()` that comes before the pool moves
   (`pools.c:995`, `:657`); the superblock case in `emu_pools.py`, with its control.
2. T-B1: a word for a list given up at a switch, or no switch (the question above).
3. T-B2: the word for two seconds at the browser's opening and at each change, not held; a mark on the SAMPLE
   or RECORDER page.
4. T-B3: a case that reads POOLS OFF: LIST UNREAD (power-on with a list refused) and one that follows the lists
   through a pools-off power-on; the manual's line says what to do.
5. T-C1: 10g run to the eighth refusal (64 s, then 64 s again).
6. T-C2: a fact that the 2-kept case ran at least once; the same from FASCIA.
7. T-C3: TRK + CLEAR by its keys on a FLEX track; LEN on the four sample machines after a clear; M-B2's case.
8. T-C4: the six rows. T-C6: the harness fails on a `refuse` of another type. T-P1: the comment.
10. CONTOUR: the feedback test over every surface, C2 / C3 / B3 / C4, FDBK 2 to 127, reading the first 250 ms as
    well as the last (N-B1, N-B2: `docs/qa/v0.38/` has the cases); one `rcost` run after ten notes on ten slots
    (N-B3); rows for N-C1 to N-C4.
9. The v0.38 notes should not say more of TRK + CLEAR than "BUF 01 and FLEX REC's settings".

## 7. Not checked

- Nothing was run on an emulator: no screen, no key, no gate step. Whether the C chunk in
  `waverider_code.json` is the C in `csrc/` (no compiler here; the gate's `code-fresh` says).
- The bench's feedback reports.
- Any DSP cost.
- `apply()`'s second -1 (`smp_pl_dir_commit`) and the lists after a pools-off power-on, past what is said above.
- The manual and quick guide as PDFs (their generator's lines were read, not the pages).
- CONTOUR on the unit or the SHARC emulator: every N figure is the model's. N-B3's cost. CONTOUR's pages (what
  TUNE and RATIO show), its LFO and p-lock behaviour, its saved data, and the guard's handling of it.
- T-A1 was not reproduced: it is a reading of four places in `pools.c`, to be confirmed by the case in item 1.
