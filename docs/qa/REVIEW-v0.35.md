# Review of v0.35

The frozen source `rc/v0.35` at `1fb1870`, against the last released tag `v0.30` (`3e8ba58`): twenty-eight
commits. v0.31 to v0.34 had `REVIEW-v0.32.md`, `-v0.33.md` and `-v0.34.md`; this pass read the five since
`rc/v0.34`: CHORUS and CONTACT once a block a track and CHORUS's line cleared after a gap (`e5120dc`), the mono
chorus without WID (`75a64b5`), the browser's DELETE question (`570ee0a`), SMEAR's turn (`f030605`), and fair
turns switched off (`1fb1870`). Reviewed 2026-11-29 by a fresh session, started with no message: `rc/v0.35`
was the newest `rc/*` with no review.

**How it was done.** The Python side ran, with the stock OS 1.11, the Digitakt, Machinedrum and Monomachine
images: the build (`dnfw mods apply`, preflight 21/21; added in this pass's second commit), the unit tests of
CHORUS, CONTACT and fair turns (109 passed), and the DSP's programs in the DSL's run mode (the model the SHARC
runner holds the unit's code to) for the cases in `docs/qa/v0.35/`. **No SHARC emulator, no ColdFire
emulator, no access to the bench repository** (this session's GitHub scope is the public
repository only; fourth review running): no gate or runner step, no cycle count, no screen, no feedback
report. Each item says *read*, *run* (the model) or *measured*. Steps are the DSL's, never the unit's cycles.
Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 06:04 UTC with the build session's line: v0.35, `rc/v0.35`, `1fb18705`, the last
released tag `v0.30`, v0.31 skipped, v0.32 and v0.33 in their gates, v0.34 folded into v0.35. `rc/v0.35` has
not moved and is the commit this report is on, so there is no second pass (the charter: one pass a release).
The line agrees with the base and the diff this pass took. One thing follows from it, *read*: which of this
report's findings are also in the files now in their gates.

| finding | in v0.32 and v0.33 as well? |
|---|---|
| B1, B3, C3 (`once_a_block`, the line's clear, `BLOCKS`) | no: v0.35's |
| C1 (the LOOSE check, the control), C2's manual word, C4 (the DELETE question) | no: v0.35's |
| B2 (the FX voice is the one an overload leaves out, never stolen) | yes: CONTACT in v0.32, CHORUS too in v0.33 (neither has turns) |
| B4, B5, B6, C6 and section 4's list (the recorder and FLEX) | yes, and in every release that has the recorder |

None could harm a unit, so none is a reason to stop a gate.

## 1. Headline

Nothing found that could harm a unit. One thing touches saved work and is not new: **the recorder says
SAVED whatever the +Drive answered** (B6; raised as C8 in v0.33 and v0.34, regraded).

Of this release's own changes, one makes an overload worse than v0.34's did:

- **B1. A CHORUS voice the guard leaves out for one block comes back with its delay line wiped, and pays
  for the wiping on that block.** v0.35's "cleared after a gap" cannot tell a new note after a pause from a
  voice the guard skipped for 0.67 ms. *Run:* one block left out, the wet is 34 dB down for the next nine
  blocks (control without the clear: +0.5 dB), and the block it comes back costs 19,171 steps where a block
  costs 6,863: 2.8 times, on the block straight after the DSP was found full. A three-line fix (clear only on
  a note's block) is on this branch as a patch, its unit tests green. **Renders for the owner's ear.**
- **B2. Under an overload the effect track is the voice that goes.** With turns off the same voice waits
  every block, and a CHORUS or CONTACT voice whose trig is past its LEN is that voice (*run*). It is never
  stolen, so it is silent for as long as the overload lasts; CONTACT's THRU is the cheapest thing on the DSP.
- **B3. TRIG ON: a retrigger's sweep restart is lost** when the old slot is walked first (*run*).
- From Part 2 (FLEX and the recorder, *read*): **B4. a recorder trig's take ignores the pattern's scale**
  (v0.52 fixed the manual recorder only); **B5. R.LEN 1 above 150 BPM is refused, and the reason shown is NO
  ROOM**; B6 above.
- DSP code as assembled: **172 bytes smaller than v0.34 as reviewed**, 56 larger than v0.33; **1,135 bytes of
  the DSP upload to spare** (v0.33: 1,191) (*measured*).

## 2. Findings

**B1. One block left out wipes CHORUS's line, and the wipe lands on the overloaded block.** *Run:
`docs/qa/v0.35/chorus_gap.py`.* `src/dnfw/chorus/program.py:166-196`: `once_a_block` clears the line
(4,100 words of DDR) whenever the track did not render the block before. CHORUS runs under the guard
(`fascia/program.py:3943-3947`: "never stolen: left out of a block, the effect is tried again the next"), and
a block left out is a block not rendered. So the guard's mildest act, one block skipped, now also empties
the delay.

| CHORUS all wet, FB 100, a steady tone; left out on block 300 only | blocks 301-309 | 310-329 | the block it comes back |
|---|---|---|---|
| v0.35 | **-34.3 dB** | -1.3 dB | **19,171 steps** (a block: 6,863; the clear: 12,306) |
| control: the clear skipped | +0.5 dB | +0.3 dB | 6,866 steps |
| the patch (clear only on a note's block) | +0.5 dB | +0.3 dB | 6,866 steps |

Two harms. The player hears the wet drop out for the delay's length instead of one 32-sample hole. And the
guard lets the voice back in on what it cost last time (`grow=2`), while its first block back now costs 2.8
times a block in the model's steps, more on the unit where every DDR word waits on memory: the block after
an overload is the worst one to add 4,100 writes to. Under a held overload it repeats each time the voice
returns. Not measured: the cycles, and whether the frame then runs over (the runner's fstress with a CHORUS
track would say).

The v0.33 review's B3, which this change answers, was a new note playing what the line held when the voice
stopped. **The fix** (`docs/qa/v0.35/clear_on_a_note_only.patch`, three lines in `once_a_block`): clear when
the track did not render last block **and this block has a note**. `test_a_gap_in_rendering_clears_the_line`
and the other 24 CHORUS tests pass with it; `fascia.asm` must be regenerated and the runner asked. Missing
test either way: a voice left out one block with no note (the script's case).

The same clear is also on every first note after a pause in ordinary playing (+12,306 steps on a trig
block, the heaviest block there is). `rcost`'s new CHORUS line starts from silence, so the gate does see
that one; what it reports against the limit was not available here. Spreading the clear, or clearing only
the span the taps can reach, is the saving if it is tight (proposed, section 5).

**B2. The effect is the first thing an overload takes, and it stays out.** *Run (the real `mnm_ages` via
`test_fair_turns._run`): SILT and FASCIA held, CHORUS on a trig past its LEN: left out 2, 2, 2, 2, 2, 2 (the
CHORUS slot); CHORUS in slot 0, the others struck later: 0, 0, 0, ...* Read: a slot whose note-off has come is
"released" and sorts behind every held voice (`perc/program.py:153-159`, `:230-233`); CONTACT and CHORUS are
never stolen (`fascia/program.py:3937-3947`). v0.35 turns the turns off, so the voice at the back waits on
every block of the overload. For an instrument voice that ends in a steal after 43 ms; for an FX voice it
does not end: the track's effect, or with CONTACT the external input itself, is gated off block by block
until the load drops, then (B1) comes back with an empty line. Questions nobody asked:

- An FX voice's "released" means nothing (it sounds for as long as its source does). Should CONTACT and
  CHORUS sort as held, or first? They are what a player notices going.
- CONTACT's THRU costs almost nothing (not measured here: `rcost` has no CONTACT line that this pass could
  run). Leaving it out buys no time. Should it be under the guard at all?
- The CPU mark is set only for a slot whose last cost was 8,000 cycles or more (`guard.py:666-680`,
  `AUDIBLE_COST`). If CONTACT's block is under that, an input cut by the guard shows **no mark**. Read, not
  measured: the runner knows CONTACT's cycles.

**B3. TRIG ON: the new note's restart is dropped when the old slot renders the block.** *Run:
`docs/qa/v0.35/chorus_trig.py`: two slots on one track, the second struck on block 100, TRIG ON; the DSP's
output against live with the restart on block 100, on 101, or never.* Old slot walked first: equals "never".
New slot first: equals "on the note's block". `chorus/program.py:196`: the slot that finds the track
rendered is silent and its `trig` is spent; the restart lives in `render` (`:316-325`). So with VOICES above
1 on a CHORUS track, whether a note restarts the sweep depends on which slot the allocator gave it. The new
unit test (`test_two_slots...`) runs with TRIG at its default and gives live no restart, with the comment
"lost on its block": it asserts the loss. At VOICES 1 (the start value when picked) it cannot happen. Fix: the
silent slot keeps the restart owed (`pending`, CONTACT's unused word) for its first rendered block.

**B4. A FLEX recorder trig's take is counted in 1x sixteenths whatever the pattern's scale.** *Read; not
played.* `csrc/sampler/rectrig.c:396-397`: `frames = steps * frames_a_step()`, and `frames_a_step` (`:169-175`)
is 48,000 x 60 / 4 / BPM. `rec.c:199-216` carries v0.52's fix for the manual recorder ("at 2x, 64 steps took
twice the pattern's 64") by reading the pattern's scale; `rectrig.c` has no such read (no `122202`, no
ticks). So on a 2x pattern R.LEN 16 records 32 of the pattern's steps and MAX records two passes; at 1/2x,
half. `rt_late` (`:533-537`, the one-tick delay) is 1x too. `emu_rectrig.py` has no scale case. To confirm:
that harness with the pattern's scale byte at 2x and the take's frames read.

**B5. A take under a tenth of a second is refused, and the page says NO ROOM.** *Read.* `rectrig.c:406`:
`frames < 4800u` shares `refuse(track, 3)` with a real lack of room. A sixteenth is 720,000 / BPM frames: under
4,800 above 150 BPM. So R.LEN 1 on a recorder trig records at 150 BPM and never above it, and "REC REFUSED:
NO ROOM" (`smp_page.c:3131`, `:3267`) sends the player to unload samples. Is 0.1 s measured or assumed? The
comment gives no reason; the manual recorder has no such floor (`rec.c:193-217`). Either the floor goes (32
frames is the DSP's unit) or it gets its own word.

**B6. SAVED is shown before the store has run, and whatever it answers.** *Read; C8 in the v0.33 and v0.34
reviews, not recorded as taken or declined; regraded because it is about saved work.*
`smp_page.c:3408-3411`: with the DSP's state 3 the box says "SAVED n" unless `smp_rs_last == 2`. `link.c:2532-2601`:
`smp_rs_last` is the **last store's** result, set only when a store ends; the new take's store is queued
behind naming and has not begun when the line is drawn. Ways a take is not on the +Drive with SAVED on the
screen: the queue of eight is full (`:2523`, dropped, no word); no directory or store (`:2545`, dropped,
`smp_rs_last` left at the take before's 1); the library refused for a reason other than full (`:2561`, 3);
a read or write failed part-way (`:2581-2587`, 3); the end failed (`:2600`, 3). Only "full" is told. Whether a
take that stayed in the pool survives a power cycle by another road was not traced. The line should be the
store's own result for that slot: nothing until it ends, then SAVED, +DRV FULL, or NOT SAVED.

**C1. The gate lost a check and gained none for what v0.35 promises.** *Read.* `sharc_waverider_m5.py:5377-5378`:
mixcut's K3 LOOSE line is now made only while `FAIR_TURNS` is on, so it is gone. The manual's v0.35 line says
the last voice "is stopped cleanly; the others play whole". `guardmark`'s STEAL half holds the first half for
one held voice; nothing on LOOSE asserts the second (per track: blocks heard, and that exactly one was
stolen). `test_fair_turns.py:50-58`: with turns off the test and its control (`:61`) assert the same thing, so
the control controls nothing.

**C2. "Stopped cleanly."** *Read.* `guard.py:686-700`: a voice left out has its buffer zeroed from the block's
first sample, no ramp, 64 blocks before it is stolen. The stop is a step from wherever the waveform was.
v0.34's B3 asked whether a hole should have a ramp; the owner chose the stop, the question of its edge is
still open. A 32-sample ramp down from the buffer's last sample costs no engine time (proposed).

**C3. `BLOCKS` is a bare number in three files.** *Read.* `chorus/program.py:43`, `contact/program.py:36`,
`sampler/program.py:133`: 0x2DE118, "block_count.asm's counter", with nothing tying it to `block_count.asm`
or `dsp.py`. If the counter's word moves, CHORUS and CONTACT either never render twice or always think they
have: silence on every FX track, and only the runner would say. One assert in `dsp.py` beside `COUNT_DM`.
Likewise `CONTACT_RB_DDR` (`dsp.py:267`): sixteen words at `CONTACT_DDR + 0x80` with no assert that they end
inside the room; never initialised (harmless: a word equal to the counter on a track's first block is one
silent block in 2^32).

**C4. The DELETE question.** *Read; no screen here.* `smp_page.c:2433-2435`: right, and it answers v0.34's B5.
"UNLOAD 127" beside "SELECTED?" in the 59-pixel panel has not been looked at on a screen by this pass, and
no gate step draws it (`SELECTED` appears in no harness but `emu_drive_nest.py`'s MOVE). The menu row itself
still reads DELETE.

**C5. The record.** `docs/qa/` on `rc/v0.35` still ends at `TAKEN-v0.29.md` (fourth review to say so). The
commit messages do name what was taken, which is most of it: v0.34's B1, B2, C1, C2, C4 (`a107040`), B5
(`570ee0a`), C3 (`f030605`); v0.33's B1 and B3 (`e5120dc`), C5 (`75a64b5`). **Not in any commit, and nowhere
declined: v0.34's B6 (SELECT UNUSED does not look in the Sound Pool), C7 (a +Drive that did not answer
reads EMPTY), C8, C9, C10; v0.33's C1 and C8 (B6 above).**

Read or run and found sound, no finding: `once_a_block` for two slots, both walk orders (*run*: one chorus a
block, bit-equal to live; the test's own case passes); the room's word 14 is free (asserted) and is written
after `track_init` clears the room; CONTACT's word is stored before its render. WID out of the mono chorus:
`_wid` is the old lines moved, nothing in mono reads `wid`, `A`, `B` (`mfx2/chorus.py`), and kittito's
reference outputs still hold (*run*: the unit tests' sha256 cases pass). `FAIR_TURNS` off: `mnm_ages` is back
to v0.33's 1,566 steps with nothing of ours (*run*), `LASTSKIP` is neither written nor read, the turns' code
is whole behind the switch (the owner's backup rule), `guard.END`'s assert (v0.34's C4) is in. SMEAR's turn
is behind the same switch. The manual's v0.35 entry says what the code does, B1 and C2 apart. Commits all
signed De-Pattern; no owner's name in the diff.

## 3. Time and memory

No cycle count (no SHARC emulator). The file was built in scratch for its sizes only (sha256 f31d60b5...,
**not gated**, deleted after) and checked with `dnfw preflight` (PASS, 21/21).

| | v0.33 (`8c9a77f`) | v0.34 (`165d333`) | v0.35 (`1fb1870`) |
|---|---|---|---|
| our DSP code as assembled (`sharc_code.json`'s parcels, the ledger's count), *measured* | 190,264 | 190,492 (190,524 at `a107040`, the review's fixes in) | **190,320** (perc 9,296, smp 24,232, fascia 144,964, smear 6,848, mverb 3,712) |
| `mnm_ages`, steps a block, nothing of ours / sixteen of ours held, *run* | 1,566 / 6,718 | (turns: +151) | **1,566 / 6,718** |
| DSP upload, unpacked, of 1,048,575: bytes to spare, *measured* | 1,191 | not built | **1,135** (1,047,440) |
| the image, of the 2 MiB upgrade buffer: bytes to spare, *measured* | 1,301 | not built | **1,301** (2,095,851) |
| CHORUS, steps: a block / its first block / the block after one left out, *run* | | | 6,863 / 19,274 / **19,171** |

perc and smp are v0.33's again (the turns off). fascia is 56 bytes up on v0.33 as frozen: `once_a_block`
twice, the line's clear and v0.34's MARK and NaN changes, less WID's 254. So the 254 bytes `75a64b5` gave back
are spent again in the same release: the upload has 56 bytes less to spare than v0.33's, and 1,135 is about
five of CHORUS's `once_a_block`.

## 4. What nobody asked

**The subsystem: FLEX and the recorder** (next in turn after the sampler's lists; the bench could not be
read, so not chosen by the users' reports, and "each complaint with a cause" is **not met, again**).
**Read, nothing played, and only part of it**: `rec.c:1-360` and `:703-850` (the commands, R.LEN, THRES, the
poll), `rectrig.c:1-175`, `:321-450`, `:529-627`, `:662-726` (a trig's take, its refusals, the audio interrupt's
step watch, the room planned), `rec.c:520-568` (FUNC + YES), `link.c:2510-2604` (a take's store), `smp_page.c:3121-3270` in part and `:3376-3420` (the status box).
**Not read:** the trim and naming screens, MUTE/BUS, FLEX REC's knobs, the DSP's
recorder and FLEX's voice (`sampler/program.py`), QREC's boundaries beyond `rt_frame`. Next in turn: the rest
of this, then the link and the loader.

B4, B5 and B6 above are from it. Also:

- **One take at a time, for all eight buffers** (`rectrig.c:385-390`): a trig while any buffer records is
  refused, BUSY. Two FLEX tracks with a trig on step 1 and R.LEN the pattern's length: the second never
  records, every pass. The Octatrack, whose way this follows, records its recorders at once. A limit of the
  DSP's one recorder, stated nowhere in the manual that this pass found (`gen_rift_manual.py` has no line
  on it).
- **A refusal is seen only on that track's FLEX REC page, for three seconds** (`smp_page.c:3266`). On any
  other page a trig that did not record leaves the old take playing and no sign. What can never be seen.
- **A second YES while the last take is still saving does nothing and says nothing** when the RECORDER was
  closed during the take and opened again (`rec.c:259-262`: a silent return; the box still offers YES).
- **Takes are gone at a project change or a power cycle** (`rectrig.c:29-31`, by design), **and nothing asks
  first**: `rt_poll` (`rectrig.c:666-674`) empties every buffer when the project changes, and `pools.c` names
  no routine of the buffers'. Stock asks before it discards an unsaved project; a buffer with a take that
  was never saved (FUNC + YES) goes without a word.
- **FUNC + YES with no empty slot, or while a take is armed or recording, says NOTHING TO SAVE**
  (`rec.c:536-544`, `smp_page.c:3262-3263`): there is something to save; the reason is the pool or the
  recorder. (C6.)

*The questions.* **Does stock have this, and is ours weaker?** Stock has no recorder on this instrument; the
DT2's and the Octatrack's are the measure: ours has one recorder for eight buffers, and its SAVED is not a
result (B6). **Measured or assumed?** The 0.1 s floor (B5), the one-second NO LINK, the 20 s save watchdog,
0.4 s for YES YES: none carries a measurement in its comment. B5's floor triggers on every R.LEN 1 trig above
150 BPM. For the diff: "a gap" as one block (B1) was assumed to mean a pause; it triggers on every guard
skip. **The first five minutes** with CHORUS: pick it (VOICES 1), a note, the wet fades in over 64 blocks
(kittito's start-up, as the Monomachine); with a busy pattern beside it, B2 and B1. **What can never be
seen:** B2's unmarked input cut, B6, a refused trig off its page. **Never tested because its author wrote the
test:** B3's test asserts the loss; B1's gap test has a note on the block it comes back, the only case where
clearing is right. **A simpler way:** B1's patch is the smaller rule. For B2: FX voices out of the order
(always first) removes a case instead of adding one.

## 5. Optimizations and renders

**Done as commits: none.** The SHARC code is generated and this session cannot assemble or run it; the one
fix written is a patch (`docs/qa/v0.35/clear_on_a_note_only.patch`: no bytes or cycles claimed; in the model
it takes 12,306 steps off the block a skipped CHORUS voice comes back on).

Proposed:

1. The line's clear, when it is wanted (a note after a pause): only the words the taps can reach at the
   track's DEL and DEP, or 512 words a block over eight blocks under kittito's start-up fade. Up to 12,306
   steps off the heaviest trig block. An hour, with the runner.
2. A ramp at the edge of a left-out block (C2): 32 multiplies once, no sound touched otherwise.
3. Standing: `track_init`'s clear in runs (v0.33), the voice order's sort and SMEAR's scan (the ledger).

**For the owner's ear** (sent with this review's message; made by `docs/qa/v0.35/chorus_gap_render.py`): three
one-second WAVs of the DSP's CHORUS program, a two-note tone, MIX 100, FB 100, the voice left out for one
block every 0.1 s: never left out; v0.35 (the line cleared each time); the patch (the line kept). They are
the model's output, not the unit's.

## 6. For the build session

- `chorus/program.py:183-185`: the clear only on a note's block (B1; the patch). A unit case: left out one
  block, no note. A runner case: a CHORUS track in fstress or mixcut, its frame after a skip.
- `perc/program.py:230-233` or the walk: FX voices not "released", or first in the order; CONTACT's cost
  against `AUDIBLE_COST` for its mark (B2). The owner's ear decides the rule.
- `chorus/program.py:196`: the silent slot keeps its restart owed (B3); the two-slot test with TRIG ON.
- `rectrig.c:397`, `:535`: the pattern's scale, as `rec.c:204-216` (B4); a scale case in `emu_rectrig.py`.
- `rectrig.c:406`: the floor gone or its own word (B5).
- `smp_page.c:3408-3411`, `link.c:2523`, `:2545`: the take's own result on the line (B6).
- `sharc_waverider_m5.py:5377`: a LOOSE check for v0.35's rule (C1). `test_fair_turns.py:61`: a control
  that differs.
- `dsp.py:173`, `:267`: asserts for `BLOCKS` and `CONTACT_RB_DDR` (C3).
- A screen of "UNLOAD 127 / SELECTED?" in a gate step (C4).
- `rec.c:536-544`: FUNC + YES's two other reasons their own words (C6); a question, or at least a line, before
  a project change empties buffers never saved.
- `docs/qa/TAKEN-v0.30.md` to `-v0.35.md` (C5).

## 7. Not checked

- **The bench's feedback reports**: no access from this session. No recurring complaint is named or
  explained here.
- **Part 2**: read only, nothing played, and the parts section 4 lists as not read.
- Anything that needs the SHARC or ColdFire emulator: every gate and runner step, cycles (B1's cost on the
  unit, CONTACT's and CHORUS's against the guard's thresholds), the guard's real choice of voice, the
  screens, B4 on `emu_rectrig`.
- The build's file was made for its sizes and preflight only: not gated, not booted, not kept.
- The regenerated `fascia.asm`, `perc.asm`, `smp.asm` against their programs: the runner's to say.
- The 23 commits before `rc/v0.34` were not read again; the manual and the site beyond the v0.35 entry.
- How it sounds on the unit.
