# Review of v0.34 STEADY (the re-cut)

**This part is the review of `rc/v0.34` at `b81eee8`** (v0.34 STEADY, 2026-11-29), against the last released
tag `v0.32`. The commits up to `a1befe8` had `REVIEW-v0.32.md`, `-v0.33.md` (both passes), `-v0.35.md` and the
first `REVIEW-v0.34.md` (v0.34 TURNS at `165d333`, kept below, unchanged). This pass read the nine since the
v0.33 re-cut's pass: the review fixes (`ed6bd93`), CONTOUR's pick D (`5b04135`), SMEAR's kept note (`ca36a7d`),
CONTOUR's FDBK knob (`a7b47f3`), ASSIGN's question (`2550f8d`), the [+]/[-] hold (`dff58b7`), mixcut's LOOSE
check (`dd73da1`), the record and the manual (`f9a1c66`, `b81eee8`). Its items are **S-B1 ... S-B7, S-C1 ... S-C9**.

Reviewed 2026-11-29 by a fresh session, started at 20:05 UTC with no message. By the task's rule the newest
`rc/*` with no review is `rc/v0.31` (inside `REVIEW-v0.32.md`, released past); `rc/v0.34` had moved 33 minutes
before and nothing had read its last nine commits, so this pass took those (as the v0.33 re-cut's pass did).

**How it was done.** With the stock OS 1.11, the DT2 1.17, the Machinedrum and the Monomachine images: the file
was built in scratch for its sizes (`dnfw mods apply`, preflight PASS 21/21, sha256 251c09ed..., **not gated,
not booted, not kept**); CONTOUR's, CHORUS's and the fair turns' unit tests ran (84 passed); CONTOUR's model
(`contour/live.py`) ran for the cases in `docs/qa/v0.34/steady_contour_*.py`. **No SHARC emulator, no ColdFire
emulator, no bench repository** (no tool to add a repository in this session, sixth review running): no gate or
runner step, no cycle count, no screen drawn, no feedback report. Each item says *read*, *run* (the model) or
*measured*. Nothing here is a gate result.

## S0. Fired a second time: the same commit

The task fired again at 20:19 UTC with the build session's line: v0.34, `rc/v0.34`, `b81eee8fb`, the last released
tag `v0.32`, v0.33 gating on the laptop from source `5b04135`. `rc/v0.34` has not moved and is the commit this
report is on, and the line's base and diff are the ones this pass took, so there is no second pass (the charter:
one pass a release). One thing follows from it, *read on `5b04135`*: which findings are also in the file now in
its gate. None is new in v0.33 against a released file except CONTOUR's, and none is a reason to hold its gate.

| finding | in v0.33 (`5b04135`)? |
|---|---|
| **S-B1** CONTOUR's init patch silent with FDBK up at or below B3 | **yes**, and in every release since v0.20 (at or below B3 the model is v0.30's) |
| **S-B2** the seam at B3 / C4, S-C3 no test across it | **yes**: pick D is `5b04135` itself; v0.33 is the first file with the seam |
| S-B3, S-B4, S-C1 ASSIGN's question | no (`as_confirm` is not there; ASSIGN replaces on one press, v0.33's R-B7, as known) |
| S-B5, S-C2 the combo's hold | no (v0.33 opens on the second press with no hold, its R-B5, as known) |
| S-C4, S-C6 FDBK's line | no (`fdbk_value` is not there) |
| S-C7 a fresh note on the restrike block | yes for `guard.skipped()` (`KEPT_NOW` is there); SMEAR keeps no note at all there (R-B3, as known) |
| S-C5 handles in the public tree | yes |
| **S-B6, S-B7**, S-C8, S-C9 the loader | **yes**: `link.c` and `pools.c` are the same bytes in both, and these paths are older than RIFT's v0.32 |

## S1. Headline

**Nothing found that could harm a unit or lose saved data.** No bootstrap, updater, flash or +Drive write path
changed; the two new ColdFire words (`as_confirm`, `smp_pm_at`) are `.data`, not saved; preflight on the scratch
build passes. One thing changes what a saved sound plays, by the owner's decision and said in the manual: a
CONTOUR sound saved with FDBK above 6 has less feedback (S-C6).

What a player would meet, most important first:

1. **CONTOUR at its init patch goes silent when FDBK is turned up, on every key at or below B3** (S-B1, *run*):
   181 of 264 cases silent at C2, C3 and B3; none of 88 at C4. v0.34 spreads "the useful range" over the knob,
   and below C4 at the defaults almost none of that range sounds.
2. **CONTOUR has a seam between B3 and C4** (S-B2, *run*): two models meet there. On the owner's reference
   patch the level steps 4 to 6 dB at FDBK 6, and below the seam the tone does not follow the keys. No click
   when a held note crosses. For his ear: three renders.
3. **ASSIGN's new question says "SAME TRG:YES" and [YES] skips** (S-B3, *read*).
4. **"REPLACE TRK 16'S MACHINE?" is two characters longer than the line the box was sized for** (S-B4, *read*,
   not drawn): the gate draws track 3 only, and reads no fact from that screen.
5. **[+] and [-] pressed together no longer open the menu** (S-B5, *read*): the second key's press is the only
   moment looked at, and it wants the first held 120 ms already.
6. **A sample load that stops says EMPTY, and a slot whose frames fail their sum once is emptied for good**
   (S-B6, S-B7, *read*; Part 2, not this diff). S-B7 would be grade A if a single bad read can reach it.

## S2. Findings

### B: a player would meet it

**S-B1. CONTOUR's init patch is silent with FDBK up at or below B3.** *Run*: `docs/qa/v0.34/steady_contour_silent.py`
(the model at `machines.KNOB_DEFAULTS`: RATIO 40, DRFT 0; the last 1,600 samples of 200 blocks under 0.001 RMS;
knob 1, 2, 3, 4, 5, 6, 10, 20, 40, 80, 127).

| surface | C2: silent at knob | C3 | B3 | C4 |
|---|---|---|---|---|
| SINE (the init surface) | every one, 1 to 127 | 2 and up | 4 and up | none |
| FOLD | every one | 2 and up | 3 and up | none |
| CHEB | 2 and up | 3 and up | 5 and up | none |
| FM | 1 to 40 | 2 to 40 | 3 to 40 | none |
| RING | 1 to 80 | 2 to 40 | 3 to 40 | none |
| EDGE | 1 to 80 | 2 to 80 | 4 to 80 | none |
| CHAOS | 1 to 20 | 2 to 20 | 3 to 20 | none |
| BITS | none | none | none | none |

It is the stall v0.33 ended above B3 only, by the owner's pick D (at or below B3 every sample v0.30's). The cause
is known (`live.py:47`); what nobody counted is how much of the keyboard it is at the defaults: a player picks
CONTOUR, plays C3, turns FDBK (the control the v0.34 notes are about) to 2 and the voice stops, with nothing on
the screen. The manual names only "an EDGE patch at its defaults". The first five minutes, the charter's question.
*Proposed, not built (1 to 2 h with renders; the owner's ear):* a rescue that leaves every moving orbit v0.30's
exactly: at or below B3 take the centred feedback only once the orbit has stopped (z unchanged for N samples in
the note), so his patch, which never stalls there (his test, `test_v033_the_owners_patch_untouched_at_or_below_b3`),
is still sample for sample, and no FDBK setting is silent. Until then: say it in the manual for every surface,
with the two ways out it already names (RATIO off 1, DRFT up).

**S-B2. A seam at B3 / C4.** *Run*: `docs/qa/v0.34/steady_contour_seam.py`, the owner's reference patch (the test's
`REF`), held notes A3 to D4, the second half of 400 blocks.

| FDBK | A3 | A#3 | B3 | C4 | C#4 | D4 |
|---|---|---|---|---|---|---|
| 4: level, dB | -8.2 | -7.8 | -7.8 | -7.4 | -7.4 | -7.4 |
| 6 | -13.3 | -13.8 | -11.2 | -7.4 | -7.5 | -7.3 |
| 20 (v0.33's 13.2) | -11.9 | -12.1 | -11.9 | -8.4 | -8.4 | -8.5 |

The period an autocorrelation finds (a rough measure on these tones, an indication only): at FDBK 2 the keys
A3, A#3, B3 give notes 21.0, 37.2, 38.2 and C4, C#4, D4 give 48.0, 49.0, 50.0: above the seam a semitone a key,
below it the orbit's own tones. That is the character he chose to keep below B3 and the "in key" he chose above;
the finding is that a line or a chord across B3 / C4 plays two instruments, 4 to 6 dB apart at FDBK 6, and
nobody has listened there (his four renders were of the patch "where he plays it"). A held note bent across the
seam (59 to 60 and back, a step a block): the largest step between two samples at the crossing block is no larger
than elsewhere in the same render (1.04 against 1.26, FDBK 4), so **no click**; on the init patch the bent note
comes to life above the seam (-11 dB) and is at -57 dB after it comes back. **Renders for his ear** (the model,
not the unit): G3 to E4 on the reference patch at FDBK 4 and 6, and on the init patch at FDBK 4.

**S-B3. ASSIGN's question reads "SAME TRG:YES  NO:SKIP", and [YES] skips.** *Read*: `smp_page.c:3001`, `rec.c:1955`
(`code == K_NO || code == K_YES`: both clear `as_confirm` and go back to the RECORDER, nothing assigned). The line
means "the same [TRIG] is yes"; a player reads the word YES and presses the key. The take is in the pool, on no
track, with no sign. Either let [YES] assign to `as_confirm` while the question is up, or say `TRG AGAIN:REPLACE`.

**S-B4. The question's width was never drawn for tracks 10 to 16.** *Read, arithmetic, not drawn*:
`"REPLACE TRK %d'S MACHINE?"` is 24 characters for tracks 1 to 9 and 25 for 10 to 16, centred in the box whose
inner frame is x 5..122 (`smp_page.c:2997`); the line it replaces, `ASSIGN SAMPLE TO TRACK?`, is 23. The label
font's capitals are "about 5 px" (`docs/HANDOFF-second-firmware.md:158`): 23 characters is the box's width already.
The gate's `recflow` taps track 3 and saves the screen as `a2`, and no fact reads `a2` (S-C1). The owner's rule
(nothing overflows or touches) is unchecked here; `REPLACE TRK 16?` fits whatever the font does.

**S-B5. [+] and [-] together: only a held-then-pressed pair opens the menu.** *Read*: `rec.c:2158`: the test runs
once, on the second key's press, and wants the first down 180 frames (120 ms) by then. Two fingers put down
"together" (the word the manual's v0.33 entry and the settings step use) land some tens of ms apart: nothing
opens, nothing is shown, and the octave has gone down and up. v0.33's R-B5 deferred the hold "for the owner's ear
on the feel"; it went in without it, and 120 ms is assumed, not tried on a unit. *Simpler and kinder:* decide in
the poll, not on the edge: open when both keys have been down 120 ms (a roll lets the first go before that; a
press together opens 120 ms later; hold-then-press still opens).

### C: untidy, fragile, or weaker than it looks

**S-C1. `recflow` has no negative control for the question.** *Read*: `ship_gate.py:983`: `tap:27,wait:5,png:a2,tap:27`,
then the phase and the type are read once, after the second tap. v0.33's one-press code gives the same facts
(ONESHOT, phase 0). Add between the taps: `rec_phase` still 3, the type byte unchanged, `as_confirm` 2, `a2`
differs from `a1`; and one run on a track above 9 for S-B4, and NO after the first press leaving the machine.

**S-C2. The quick-roll control cannot fail.** *Read*: `emu_settings.py:142`: the emulator's frame counter does not
move ("no audio periods"), so "[+] about 40 ms after [-]" stays shut at any spacing, a second included; the
positive case moves the counter by hand, +300. Move it in the control too (+60: shut; +179: shut; +180: open), so
the step holds `PM_HOLD` and not only that a compare exists. That 1,500 frames are a second on the unit is the
comment's (`rec.c:60`), measured by no step.

**S-C3. Nothing tests a CONTOUR note crossing B3.** *Read, and run once (S-B2)*: `hi` is decided a block
(`live.py:147`), `zm` is neither updated nor cleared while `hi` is off, so a note that goes up, down and up again
starts from an old mean. No step larger than elsewhere on the two patches run; a unit test with a bend across
IXREF (bounded step, the DSP equal to the model across the flip) would hold it.

**S-C4. FDBK's line has a corner at 6.5 for anything that moves it.** *Read*: `program.py:326`: the map is applied
to the effective value, so an LFO or a lock sweep across 6.5 changes slope from 1 to 0.475 there. By design (0..6
exact); said here so the first report of "the LFO on FDBK is uneven" has its cause.

**S-C5. R-C7 is "taken", and handles are still in the public tree.** *Read* (`git grep`, names not repeated here):
`csrc/sampler/rec.c:236, 352, 847`, `rectrig.c:7, 469`, `smp_page.c:3141`, `docs/HANDOFF-2026-11-07-rec-trigs.md:53,
114, 150, 162, 168, 308`, `docs/ROADMAP.md:79, 110`, `docs/organ.md:71`, `docs/user-reports.md:61, 66`,
`docs/HANDOFF-second-firmware.md:15`, and `FIRMWARE.md:40, 151, 380, 422, 461, 465, 697, 740`, `README.md:24`
(credits there may be meant: the owner's call). Quoted Discord messages stay as quotes under "a tester"; the rule
names messages too. History keeps all of it either way.

**S-C6. A saved FDBK means a third thing.** *Read*: v0.20's curve, v0.26 back to the first, v0.34's line: sounds,
locks and LFO depths saved above 6 play with less feedback (knob 64 gives what 34 gave), with no conversion on
load. The manual says so. The owner's reference patch (FDBK 4) is untouched (`test_v034_...` holds 0..6 exact).

**S-C7. A new note on the block a kept note is struck again is not kept** (`guard.py:695`, `smear/stage.py:261`:
`KEPT_NOW` cannot tell the kept strike from a fresh one on the same slot). Lost as before v0.33, with the CPU
mark. By design ("once"); no test names the case.

Read and found right: `rectrig.c:423` (the floor on R.LEN's own length, then the room's cut, `NO ROOM` for a take
cut under the floor); `chorus/program.py:187` (clear only when the room's last block + 2 is before now; a gap of
one keeps the line; its unit test); `guard.py:121, 695` (`KEPT_NOW` taken before `KEPT` is cleared; the assert
places both inside the zeroed block); `smear/stage.py:255` (R10 is the slot's bit there, R8 and R11 are free: R11
is loaded again before its next use); `smp_page.c:3419` (`IN POOL` when no store answers for this take);
`mixcut`'s LOOSE check for the rule with turns off; `test_fair_turns`' control with turns switched on.

## S3. Time and memory

*Measured* on the scratch build (not gated): no cycle count (no SHARC emulator).

| | v0.33 (8c9a77f) | v0.35 (1fb1870) | **v0.34 STEADY (b81eee8)** |
|---|---|---|---|
| DSP upload, unpacked, of 1,048,575: bytes to spare | 1,191 | 1,135 | **4,739** (1,043,836) |
| the image, of the 2 MiB upgrade buffer: bytes to spare | 1,301 | 1,301 | **1,604** (2,095,548) |
| our DSP code as assembled (perc / smp / fascia / smear / mverb) | 190,264 | 190,320 | **186,676** (9,334 / 24,272 / 141,202 / 6,888 / 3,712, and the small stages) |
| the ColdFire's C chunk | 215,772 | not counted | **216,652** |

LIGATURE's rows by loops (`a69c0d5`) are the room; SMEAR's kept note is +40 bytes, CONTOUR's `hi` and the knob's
line are inside fascia's net.

## S4. What nobody asked

**The subsystem taken: the link and the loader** (in turn after the v0.33 re-cut's naming and assign), *read*
from the player's seat: `csrc/sampler/link.c`'s loader (`smp_boot`, `smp_load`, `load_poll`, `slot_done`,
`smp_pl_bad_fix`), what `smp_page.c` and `pools.c` make of its state, and the platform loader's notes
(`mods/platform.py`; its code is the gate's boot from reset, not read here). Not played: no emulator. **Next in
turn: saved data and project changes.** S-B1 and S-B2 above are this part's questions put to the diff.

**S-B6. A load that stops says nothing, and takes LIGATURE's wiring and RIFT's settings with it.** *Read*: every
way a load ends badly sets `smp_lstate = L_IDLE`, the state of "nothing to do": the +Drive refusing a read
(`link.c:1291, 1321, 1327`), seven chunks wrong or unanswered (`link.c:1393`, which also sets `fast_on = 0`). The
sample page then draws **EMPTY** for a named slot whose frames never arrived (`smp_page.c:1154`: LOADING only
while the state is neither 0 nor 4), the same word as a slot with nothing in it. And with `fast_on` 0 the pushes
that ride the loader stop without a word until something calls `smp_load` again: a wiring edited on LIGATURE's
page and RIFT SETTINGS' GUARD choice (`link.c:2155`: `wire_due() && fast_on`, which `smp_sets_push` rides too), a
slot's entry (`:2168`), the count (`:2173`): the screen shows the edit, the DSP never hears it. Only the host tool's STATUS shows the truth (`link.c:2927`). What can never be seen, the charter's
question. *Simpler:* a state of its own (L_FAILED), `LOAD FAILED` where EMPTY is drawn, and one more try at the
next project change or on YES.

**S-B7. A slot whose frames fail their sum once is emptied for good, with no question and no sign.** *Read*:
`slot_done` (`link.c:953`) marks it, `pools.c:920` calls `smp_pl_bad_fix` as soon as the loader is idle or done,
and that zeroes the slot's entry and writes the directory (`link.c:2766`: "emptied (their names kept)"). The sum
is over the bytes as the +Drive returned them this once; nothing reads them a second time first. The count
(`smp_pl_mismatch`) is read by the gate's pools step only, never by a screen. By design it keeps another
project's frames from playing under this slot's name ("silent, never wrong"), and that is right; the questions
are the ones nobody put: can one bad read do it; and what of a take that is **IN POOL** only (v0.34's own new
word, `smp_page.c:3419`: no copy in +DRIVE > RECORDED), whose only reference this removes. **Graded B; it is A if
a read fault, not only a foreign overwrite, can reach it**: it would lose a recording. One second read before the
entry is zeroed, and a line on the screen (`n SAMPLES LOST THEIR FRAMES`), would settle both.

**S-C8. The DSP's RAM check can fail without a word.** *Read*: `smp_boot` (`link.c:2648`): no verdict in 6,000
periods (four seconds) is taken as failed, and the pool is held to 128 MB of 400 for this power-on; `smp_ram` is
read by the host tool's replies only (`link.c:2901, 2932`). Samples placed above 128 MB are then EMPTY (S-B6's
word again). Is "four seconds" measured against the check's "about 0.7 s", or assumed? How often has a unit
answered late? No step or note found says.

**S-C9. The loader's waits are constants with comments, not measurements.** *Read*: six periods "for the last
packets to land" (`link.c:1359`), 1,500 "for the DSP to answer" (`:1388`), seven tries, then the link is set
aside for the session (`fast_on = 0`). The DSP adds up 1,024 words a block for a VERIFY: what happens to that
answer while the guard is leaving voices out, a player playing sixteen voices over LOADING 40 %? No gate step
found loads the pool under voices (a search of `ship_gate.py`, not a full read). Wrong in the safe direction
costs a retry; wrong seven times costs every sample not yet loaded, silently (S-B6).

**The questions' other answers.** *Does stock have this:* the DN2 has no pool; the DT2's own loader is not ours
to call. *First five minutes:* how long a pool takes to load at power-on, and what a sample track plays
meanwhile, is in no step or document found (`docs/sampler.md:412` gives the other direction, about 170 KB a
second); LOADING n % is the only sign, and only on a sample track's own page. *Never tested by another hand:*
the failure paths above: the pools step makes one mismatch (`emu_pools.py:588`) and checks it is silent; nothing
makes a refused read, a seventh wrong chunk, or a late RAM verdict and looks at the screen.

**The users' reports: not read.** The bench repository cannot be added in this session. Every recurring
complaint is therefore *unexplained by this pass*, for the sixth review running: that is itself the finding. The
build session reads `feedback/LATEST.md`; its issue IDs in the firing message would let a review start there.

## S5. Optimizations

None done. Proposed: S-B1's rescue (1 to 2 h; no saving, a defect's fix; needs his ear); S-B6's failed state
(under an hour with its screen step).

## S6. For the build session

- S-B3: `rec.c:1955`, [YES] while `as_confirm >= 0`; or the wording, `smp_page.c:3001`.
- S-B4, S-C1: `recflow`'s facts between the taps; a track above 9 drawn.
- S-B5, S-C2: the combo decided in the poll; the control moving the frame counter.
- S-B1: the manual's line for every surface, if the rescue waits.
- S-C5: the lines listed.
- S-B6, S-B7: a failed state of its own and its word on the page; a second read before a slot is emptied.

## S7. Not checked

No gate step, no runner step (guardmark's SMEAR case, mixcut, the settings and recflow steps were read, not
run), no cycle count, no screen, no boot, no unit. CONTOUR's numbers are the model's (the DSP equals it by the
runner, which this session does not have). The pitch figures in S-B2 are an autocorrelation's on inharmonic
tones. The label font's width is from a note, not a drawing. The bench's feedback was not read.

---

# Review of v0.34

The frozen source `rc/v0.34` at `165d333`, against the last released tag `v0.30` (`3e8ba58`): twenty-three
commits. Eighteen of them (v0.31, v0.32, v0.33) had `REVIEW-v0.32.md` and `REVIEW-v0.33.md`; this pass read
the five since `rc/v0.33`: fair turns (`ff690a0`), the runner's guardmark step (`f9ef2c5`), v0.33's review
fixes (`16c4053`: CONTACT and CHORUS at VOICES 1, CHORUS's room set up afresh on a NaN) and the two
regenerations. Reviewed 2026-11-29 by a fresh session, started with no message: `rc/v0.34` was the newest
`rc/*` with no review.

**How it was done.** This session had the stock OS 1.11, the Machinedrum and the Monomachine images, so the
Python side ran: CHORUS's and CONTACT's unit tests (104 passed, the new NaN test among them), and the DSL's
run mode on the real `perc.program.mnm_ages` (`docs/qa/v0.34/fair_turns.py`). It had **no SHARC emulator, no
ColdFire emulator, no build of the file and no access to the bench repository** (this session's GitHub scope
is the public repository only): no gate step, no runner step, no cycle count, no screen, no feedback report.
Each item says *read*, *run* (the model) or *measured*. Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 02:34 UTC with the build session's line: v0.34 TURNS, `rc/v0.34`, `165d333d`, the last
released tag `v0.30`, v0.32 and v0.33 reviewed and in their gates. `rc/v0.34` has not moved and is the commit
this report is on, so there is no second pass (the charter: one pass a release). The line agrees with what the
first pass took as its base and as its diff (fair turns and the guardmark step on top of v0.33). One thing
follows from it, *read*: which of this report's findings are also in the files now in their gates.

| finding | in v0.32 and v0.33 as well? |
|---|---|
| B1, B2, B3, C2, C4, C5 (fair turns, `LASTSKIP`) | no: v0.34's |
| C1 (the MARK check) | no: the guardmark step is v0.34's |
| B4 (two slots on an FX track when VOICES is not 1) | yes, wherever CONTACT (v0.31 on) or CHORUS (v0.33) is; it is v0.33's B1 |
| C3 (SMEAR's leave-out path has no "had sound to make" test for its mark) | yes, since v0.32's rule |
| B5, B6, C7 to C10 (the sampler's lists) | yes, and in every release that has the browser |

None could harm a unit, so none is a reason to stop a gate; whether B5 and B6 wait for v0.34 is the build
session's.

## 1. Headline

Nothing found that could harm a unit or lose saved data. The release's one feature does not do what its
name and its manual line say:

- **B1. Fair turns are two voices' turns.** With more held voices than fit, the same **two** (the last two
  in the order) are left out on alternate blocks, each silent every other 0.67 ms, and the others never
  wait. Run on the real order routine: three held voices give left-out slots 2, 1, 2, 1, ...; five give
  4, 3, 4, 3, ... One more store (the turn kept in the voice's key) gives 2, 1, 0, 2, 1, 0 and
  4, 3, 2, 1, 0: a turn each.
- **B2. A released voice gets no turn at all**, by the code's own rule. A sequenced note past its length is
  a released voice, so on a playing pattern the oldest tail is still left out block after block and stolen
  after 43 ms, exactly as in v0.33. The manual's v0.34 line promises otherwise.
- **B3. A held overload no longer ends.** A block the voice runs clears its strikes, and the two voices now
  run every other block, so neither reaches 64 in a row: nothing is stolen, and both are gated at 750 Hz for
  as long as the notes are held. **For the owner's ear** (section 5: illustrations, not firmware renders).
- **B4. v0.33's B1 is fixed for a machine picked in MACHINE SEL only.** The DSP still lets two slots of one
  track render CHORUS or CONTACT in one block; VOICES 1 is a start value the player can raise.
- The gate's new MARK check passes on a mask of all ones (C1); fair turns have no unit test and their only
  check passes at one block heard in two (C2).
- DSP code: **+228 bytes** as assembled (measured); v0.33 had 1,191 bytes of upload left.
- From Part 2 (the sampler's lists, read only): **B5. DELETE on a row deletes a sample ticked in another
  folder instead**, and with one tick the question is a bare "DELETE?". **B6. SELECT UNUSED does not look in
  the Sound Pool.**

## 2. Findings

**B1. The turns go round two voices.** *Run: `docs/qa/v0.34/fair_turns.py`: the real `mnm_ages` in the DSL's
run mode; which voice does not fit is the script's stand-in (the last of ours in ORDER, room for all but one),
not the guard's cost arithmetic.* `src/dnfw/perc/program.py:241-272`: a held slot with its bit in `LASTSKIP`
gets the sort key of age 1 for **one block**; its kept key (`keys`) is untouched, so after the block it ran it
is back at its real age, last again, behind the voice that was left out while it ran.

| case (notes struck together, then held) | slot left out, block by block |
|---|---|
| three voices, v0.34 | 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1 |
| three voices, no `LASTSKIP` (the control: v0.33's order) | 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2 |
| five voices, v0.34 | 4, 3, 4, 3, 4, 3, 4, 3, ... (slots 0, 1, 2 never) |
| **proposal**, three voices | 2, 1, 0, 2, 1, 0, 2, 1, 0, 2, 1, 0 |
| **proposal**, five voices | 4, 3, 2, 1, 0, 4, 3, 2, 1, 0, ... |

So "the voices left out take turns" (`guard.py:68-70`, the manual) holds for two of them. What those two get
is a 32-sample hole every second block. The mixcut check that carries the feature (`sharc_waverider_m5.py:5377`,
"each heard again in the last 16 blocks") passes on it, as it would on one block heard in sixteen.
The proposal, as run: the voice left out takes the newest age in its **kept** key, not only in the sort copy
(in `put()`, the same word stored to `keys + 4 * u` as well: one store; then it ages from there, stays ahead
of the voices that have not waited, and the most recent to wait is the first of them). With different costs
on the unit the pattern will differ; the runner's mixcut and fstress print who was left out on which block,
and that list is the thing to look at before and after.

**B2. Released voices are outside it.** *Run (same script) and read.* `program.py:250-266`: the turn is given
only when the slot's RELEASED word is 0. Three voices released: 2, 2, 2, 2, ... ; slot 2 released and the
others held: 2, 2, 2, 2, ... A released voice is one whose note-off has come (`program.py:153-159`), which on
the sequencer is every note past its LEN: a SILT line, a pad's tail, CONTOUR ringing out. The owner's v0.32
report (a FASCIA hit cutting a SILT line out for good) is this case whenever the SILT note is a trig and not
a held key; it still ends at `STEAL_AT` (64 blocks, about 43 ms) with the voice stolen. That released voices
give way first is v0.11's rule and a sound one; what is wrong is the claim. `gen_rift_manual.py:815`:
"so every track keeps being heard instead of the same one waiting until the load drops". Mixcut K3 holds
FASCIA and CONTOUR for the whole run (`:5311`), so the gate never puts a released voice at the back.
Either the manual says "held notes", or released voices take turns among themselves (the same key change,
behind every held voice): the build session's choice, then the owner's ear.

**B3. With held notes nothing is stolen any more, and the overload stays.** *Read; the pattern is B1's run.*
`guard.py:563-572` (v0.32's B4): a block the voice runs clears its strikes. Under v0.34's order the two
voices at the back run every other block, so their strikes never pass 1 and `STEAL_AT` is never reached.
Until v0.33 one voice was left out 64 blocks and then stolen: one voice gone, the rest clean, the load
down. Now: two voices each silent half the time, with hard edges (the buffer is zeroed, `guard.py:683-692`,
no ramp), for as long as the keys are down; the CPU mark is on throughout. Which is better to hear is not a
reviewer's call. Measured on a 220 Hz tone with the same block patterns (`docs/qa/v0.34/gating.py`; a tone
gated by a script, **not** the firmware's output):

| pattern | level | the loudest component added, against the 220 Hz partial |
|---|---|---|
| every other block out (v0.34's two voices) | -3.0 dB | 530 Hz at -3.9 dB |
| one block in 3 out (the proposal, three voices) | -1.8 dB | 280 Hz at -7.7 dB |
| one block in 5 out (the proposal, five voices) | -1.0 dB | 80 Hz at -12.6 dB |

A true round robin is quieter in its damage per voice but puts it in every voice. Questions nobody asked:
should a voice that comes back keep its place for a few blocks (fewer, longer holes); should a hole have a
ramp at each edge; and should a held overload still end in a steal after some time (stock's allocator ends
an overload by taking one voice, cleanly)?

**B4. Two slots can still run one track's FX machine in a block.** *Read.* `16c4053` puts CONTACT and CHORUS
in `ONE_VOICE_TYPES` (`pages.py:1312-1316`), so `rec.c:1189-1196` sets VOICES 1 when the machine is **picked
in MACHINE SEL**. The comment there says the rest: "Only when the machine is picked: a loaded kit keeps its
VOICES, and the menu raises them." The DSP is as it was (`chorus/program.py`, `HG.voice`: a slot renders
while `OWN[track]` is itself, and learns it lost the track a block late), so v0.33's B1 (the track's block at
0.56 where one chorus gives 0.24; CONTACT x 2 for 32 samples) is still there on any CHORUS or CONTACT track
whose VOICES is not 1: raised in VOICE SETUP, or the machine brought onto a DYN track by a route that is not
MACHINE SEL's pick. Which routes do that (a sound loaded from the browser, a track pasted, a kit from a
v0.31 to v0.33 test build) was **not played**. No unit test or runner case has a second slot on the track
yet. v0.33's fix (b), a last-rendered-block word in the track's room, closes it on the DSP whatever VOICES
says, and gives v0.33's B3 (the line plays the last sound at the next note, **still open**) its test.

**C1. The MARK check cannot fail on a mask that is too wide.** *Read.* `sharc_waverider_m5.py:6737-6740`: every
slot left out on the strike block must have its bit in `SKIPMASK`. A `SKIPMASK` of 0xFFFF passes. The control
(the same tracks never struck: mask 0) has no load at all, so it does not tell "a bit for each slot left out"
from "every bit whenever anything is left out". Ask for equality: the mask is exactly the slots left out
(a slot that sounded has no bit). The STEAL half has a real control.

**C2. Fair turns have no test below the runner.** *Read.* No unit test calls `mnm_ages`; the feature's only
check is mixcut's K3 LOOSE line, which needs the SHARC emulator and asks one thing (heard in the last 16
blocks). `fair_turns.py` runs the routine alone in under a second and shows the order: it, or its like in
`test/`, would have shown B1 before the runner did not. The check worth having on the runner: per track, the
blocks heard of the last 16 and the longest run left out, held to numbers.

**C3. SMEAR is outside the turns.** *Read.* `smear/stage.py:238-254`: SMEAR's own leave-out path sets
`SKIPMASK` and not `LASTSKIP` (it does not go through `guard.skipped`). A SMEAR voice left out is not
moved up. It is also the one path whose mark has no "had sound to make" test (v0.32's rule).

**C4. The guard's words are used up, with nothing to say so.** *Read.* `guard.py:71-72`: `LASTSKIP` is
`GUARD + 0xFC` and `END` is now `GUARD + 0x100` = 0x2DE100, which is `IDLE_STATE_DM` (`waverider/dsp.py:172`).
`END` is read nowhere in the tree: the next word added to the guard lands on idle_load's state with no
assert to stop it. One line: `assert END <= dsp.IDLE_STATE_DM`.

**C5. A bit for a slot that is no longer ours.** *Run (`fair_turns.py`, last case).* The turn loop tests the
bit and the RELEASED word, not whether the slot is ours this block: a stale bit on slot 9 (left out, then its
track's machine changed to a stock one) puts slot 9 first in ORDER for a block, its `MNM_NONE` sort key
overwritten. Harmless if both walks test the type before the guard (they are said to; not traced). The same
holds for whatever `LASTSKIP` holds at power-on: it is read on the first block before anything wrote it.

**C6. The record.** `docs/qa/` on `rc/v0.34` still ends at `TAKEN-v0.29.md`: no `TAKEN-v0.30`, `-v0.32` or
`-v0.33`, so declined cannot be told from forgotten (v0.33's C6, again). Read from the diff: of v0.33's
report, B1 is taken in part (B4 above) and B2 taken; **B3, C1 (the easing of a never-stolen machine with a
cost; CHORUS's cycles against its 12,000 floor), C3, C5 and the sampler's B4, C7, C8, C9 are not in this
release** and nothing says whether they are deferred. `rec.c:1183-1199`: the comments still name three
machines ("outside the three"); there are five.

Read and found sound, no finding: CHORUS's NaN reset (`chorus/program.py:255-263`, `live.py:68-76`): the
low pass is a one-pole on the wet, the wet is three linear taps of a line held to +-1 times 1/3, so its state
cannot pass 2 on a healthy track and the reset cannot trigger needlessly; a NaN in the line reaches the low
pass when a tap reads it and the room is cleared on the next block; the model clears the line as the DSP
does; the new unit test compares the DSP's program with live bit for bit through the NaN and asks for the wet
back (run: passed). The turn loop's registers (R9 to R13, I1, R0; `loop`'s counter word is `RANK_N`, free
between its other two uses). `LASTSKIP` is cleared after the order is made and before any walk, and both
walks that leave voices out (FASCIA's and the sampler's) read the one ORDER. The mark's bit and the turn's
bit are the same word (`guard.py:676-681`), so idle slots get no turn. The STEAL case and its control. The
gate's diff: `guardmark` added to `gate_sharc.py`'s groups and the runner's default steps; nothing loosened.
Commits all signed De-Pattern; no owner's name in the diff.

## 3. Time and memory

No cycle count (no SHARC emulator) and no build of the file in this pass.

| | v0.33 (`8c9a77f`) | v0.34 (`165d333`) |
|---|---|---|
| our DSP code as assembled (`sharc_code.json`'s parcels), *measured* | 190,264 | **190,492** (+228: perc +138, fascia +76, smp +14) |
| DSP upload, bytes to spare | 1,191 | not rebuilt |
| `mnm_ages`, the DSL's steps a block, nothing of ours on / sixteen of ours, *run* | 1,566 / 6,734 | **1,717 / 6,885** (+151 on every block; 1,925 / 7,093 with sixteen left out) |

The turn loop runs its sixteen passes on every block, left-out voices or none. One test of `LASTSKIP`
before it (zero: skip the loop) gives the 151 steps back on every block that left nothing out, which is
nearly all of them (proposed, section 5; the DSL's steps, not the unit's cycles).

## 4. What nobody asked

**The subsystem: the sampler's pages and lists**, the part `REVIEW-v0.33.md` did not reach (added in this
pass's second commit). The bench could not be read, so it is by turn, not by the feedback reports, and "each
complaint with a cause" is again not met. **Read, nothing played**: `smp_page.c:1340-2468` (names in a row, the
marquee, the SAMP list, the browser's two stores, marks, DELETE, LOAD TO PROJECT, SELECT UNUSED, the SAMPLE
ACTION menu, the browser's draw) and `rec.c:2462-2500` (its keys). About 1,150 of the file's 3,675 lines:
**the machine pages' cells and widgets (`:1-1340`), the waveform and SMEAR's cloud, and the recorder's, trim's
and LIGATURE's screens (`:2470-3675`) were not read.** Next in turn: FLEX and the recorder, which takes those
screens with it.

**B5. DELETE does not delete the row it is asked on when something is ticked somewhere else.** *Read.*
`smp_page.c:1870-1876`, `:1879-1911`, `rec.c:2478-2480`: DELETE takes the ticked samples if there are any, else
the row's. Ticks are kept while the player walks from folder to folder inside a store (`smp_fb_unmark_all`
runs on a store change, on closing, after a delete or a load: `rec.c:2465-2474`). So: tick one sample in
folder A, walk to folder B, RIGHT on a sample there, DELETE. The menu says "DELETE" and the question says
"DELETE?" (`:2431-2434`, `:2458-2461`: the count is shown only when it is more than one), YES, and the sample
in A is gone from the +Drive while the row asked on stays. The only sign is the title, "1 SELECTED", in place
of the folder's name. With two or more ticked the question does say "DELETE 2?", still not which. In PROJECT
RAM the same holds for UNLOAD. Ticks have to outlive the folder for MOVE SELECTED and MOVE HERE (`rec.c:2556`
enters a folder and keeps them, by design), so the fix is in the words: the menu row and the question say
when ticks decide, always with the count ("DELETE 1 SELECTED?"), or DELETE on a row that is not itself
ticked asks about that row.

**B6. SELECT UNUSED does not look in the Sound Pool.** *Read; not played.* `smp_page.c:1720-1759`: a slot counts
as used when a pattern's kit has a sample machine with it on SAMP, or a SAMP lock of that pattern names it.
A sample named only by a pool sound that a trig plays through a sound lock is in neither place: it is ticked
as unused and "UNLOAD n?" takes it out of the project. If the sample was a recording whose store on the +Drive
failed (v0.33's C8: it says SAVED either way), nothing else holds it. To confirm on the emulator: a pool
sound on a sample machine, sound-locked on one trig, then SEL UNUSED. The scan's other edge is handled well
(the project's base must agree from two pointers or nothing is ticked).

**C7. The browser never reads the library's state.** *Read.* `lib.c:107`: 0 not read, 1 no library, 2 ready,
-1 the device refused. `smp_page.c` and `rec.c` do not name `smp_lib_state`; every count is 0 unless it is 2
(`lib.c:946`), so a +Drive that refused, or was not read yet, draws as "+DRIVE EMPTY" (`:2341`). A player who
sees an empty library where his samples were has no way to tell a fault from a loss.

**C8. SEL UNUSED says nothing when it cannot tell, or when nothing is unused.** *Read.* `rec.c:2496`: the scan's
-1 (the project's base not found) and 0 both just close the menu.

**C9. The +DRIVE menu on a sample has six rows in a space for five and a bit.** *Read.* `:2125-2138`: LOAD TO
PROJ, LOAD TRK, SELECT ALL, MOVE SELECT, DELETE, NEW FOLDER; row six is at y 1 and its selection box runs
from y -1 (`:2440`, `:2465`). Whether stock's pixel setter (0x40113B90) clips a negative row was not looked
up; if it does, the box on NEW FOLDER has no bottom edge, and the owner's rule (nothing overflows or
touches) is not met either way. The SAMP list's title, "YES:OK NO:X FN+YES:D" (`:1557`), is twenty characters
in a bar 101 pixels wide: to look at on the gate's screen.

**C10. Testers' names in this file's comments**: `smp_page.c:1602`, `:1701`, `:1893`, `:1973` (v0.33's C9; the
lines only).

Read and found sound: `fit_name` and every buffer it writes (`nm[19]` for 14, `FB_W + 3` for 21, 11 and 21,
`t[FB_TITLE_W + 3]`); the marquee's clock and its key; the list comes up only on a turn of SAMP and closes by
itself after 20 s keeping the value; the scroll bars; the +Drive delete's order (samples, then folders
deepest first, each refused while it holds anything; the browser moved up when its folder went);
`lb_list`'s 16,384 entries in the mirror; SELECT UNUSED is offered in PROJECT RAM only, so its slot numbers
never reach the library's ticks; the sample machines' types 8..13 are the whole set that reads a slot (SMEAR
is 9; FLEX's 17 reads buffers).

*The questions, for the lists.* Stock has no sample list on this instrument; the Digitakt's is the measure,
and ours follows it closely. Where it is weaker: no sign of the library's state (C7), and ticks that outlive
the list they were made in (B5). *What can never be seen:* which sample a DELETE takes (B5), why SEL UNUSED
did nothing (C8), a +Drive that did not answer (C7). *Never tested:* whether any gate step deletes with a
tick in another folder was not looked for. *The first five minutes:* an empty PROJECT RAM says NO SAMPLES and
nothing about how samples get in; the manual's to answer.

For the diff, the charter's questions:

*Does stock already have this, and is ours weaker?* Stock ends an overload in its allocator: one voice is
taken, once, cleanly. Ours now has three mechanisms on top of each other (leave out, turns, steal), and for
held notes the third no longer fires (B3).

*Measured or assumed?* `STEAL_AT` 64 and `EASE_AT` 2 are v0.32's, chosen; the turn's "age 1" is chosen. None
has a figure from the unit behind it. What the player loses when the turn is wrong: B1's table.

*What can never be seen?* Which voices are being gated: the CPU mark says a voice was left out, not that the
same two are left out every other block. B4's double block. A turn that was never given (B2, C3).

*Never tested because its author wrote the test?* C1, C2: the feature's check was written to the number the
feature produced ("heard again").

*A simpler way?* B1's proposal is one store and removes nothing. Simpler still, to weigh: no sort override at
all, the left-out voice's kept key set to age 0 in `guard.skipped` (then `LASTSKIP`, its word and the loop go:
about 138 bytes of perc back). It moves a released voice up within the released ones too (B2), since the bias
is added after the key.

## 5. Optimizations and renders

**Done as commits: none** (the SHARC code is generated; this session cannot assemble or run it).

Proposed:

1. The turn loop skipped when `LASTSKIP` is 0: about 150 of `mnm_ages`'s steps on every quiet block (C-grade
   saving, no sound touched).
2. B1's key store, or the simpler way above (a behaviour change under overload only; the runner's mixcut and
   fstress lists before and after are its proof).
3. Standing: v0.33's list (WID's work out of the mono chorus: `docs/qa/v0.33/wid_mono.patch` on `qa/v0.33`;
   `track_init`'s clear in runs), and the older ones in the ledger.

**For the owner's ear**: five two-second WAVs sent with this review's message (made by
`docs/qa/v0.34/gating.py`: a 220 Hz tone whole, every other block out, one in 3 out, one in 5 out, and
silent after 64 blocks as v0.33's steal). They are illustrations of the block patterns, not renders of the
firmware.

## 6. For the build session

- `perc/program.py:259-266` `put()`: the turn kept in `keys` too (B1); then mixcut's and fstress's left-out
  lists read block by block. A unit test on `mnm_ages` alone (C2; `docs/qa/v0.34/fair_turns.py` is a start).
- `gen_rift_manual.py:815`: "held notes", or turns among released voices (B2).
- The owner's answer on B3 before the announcement says "fair".
- `chorus/program.py` / `contact`: the last-rendered-block word (B4, and v0.33's B3); a two-slot case.
- `sharc_waverider_m5.py:6737`: MARK's mask equal to the slots left out (C1). `:5377`: K3's check as blocks
  heard and the longest gap (C2).
- `smear/stage.py:249-254`: `LASTSKIP` beside `SKIPMASK`, or SMEAR through `guard.skipped` (C3).
- `guard.py:72`: `assert END <= dsp.IDLE_STATE_DM` (C4).
- `program.py:247`: no loop when `LASTSKIP` is 0; the bit ANDed with "ours" (C5).
- `docs/qa/TAKEN-v0.30.md`, `-v0.32.md`, `-v0.33.md` (C6); `rec.c:1183-1199`'s comments.
- `smp_page.c:2431-2434`, `:2458-2461`: the question and the menu row say when ticks decide, always with the
  count (B5). `:1720`: the Sound Pool in the scan, once confirmed (B6). `:2341`: a text for a library that is
  not ready (C7). `rec.c:2496`: a text for "none" and for "cannot tell" (C8). The six-row menu (C9). The
  names in `smp_page.c`'s comments (C10).

## 7. Not checked

- **The bench's feedback reports**: no access from this session (third review running).
- **Part 2's subsystem**: read only, nothing played, and about a third of `smp_page.c` (section 4 says which).
- Anything that needs the SHARC or ColdFire emulator: every gate and runner step (guardmark and mixcut K3
  LOOSE among them), the guard's real choice of which voice does not fit, cycles, which slot stock gives a
  retrigger at VOICES 1, the screens.
- The build: the file was not built, so the upload's and the image's bytes to spare are not known here.
- The regenerated `fascia.asm`, `perc.asm`, `smp.asm` against their programs: the runner's to say.
- The manual and the site beyond the v0.34 and v0.33 entries.
- How it sounds on the unit.
