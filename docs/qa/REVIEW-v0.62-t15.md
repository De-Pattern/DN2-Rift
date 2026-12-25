# Release review: v0.62-t15 (`rc/v0.62-t15`, `a9eb5720`)

Reviewer's pass of 2026-12-24, before the gate. Advisory: the build session decides every item.

**Third part, 2026-12-25: the five commits after this review (`a9eb5720..516e4d52`) are reviewed at the end of this
file, "Third part".** Its headline: nothing that could harm a unit; LIGHT's new test still misjudges a chord and the
first note after a rest (B8); t14's failed gate check on CLAP was answered in the test alone (B9).

**How it was done: by reading only.** No message named the version, so the newest `rc/*` without a review was taken.
This session has neither the stock firmware, the emulators, selas nor the bench, and the bench repository was not
given to this run (the users' reports were read from QA's assessment of 2026-12-24, referred to by id). No test and
no scene was run. **Every number below is quoted from the tree or from the auditor's report 70, with its place; none
is this review's measurement.** Read: the 33 commits since `rc/v0.62-t14` (`1695ee95`; t14's own diff was reviewed on
`qa/v0.62-t14`); whole: `scripts/gen_fxrest_asm.py`, `dnfw/waverider/fxrest.py`, `docs/fx-rest.md`, `guard.py`'s diff
(`fx_spent`, `fx_expect`, `tail_limit`, `if_crowded`), `fmt.c`'s `ctrl_all_other`, `emu_mirror.py`'s `ctrlall`,
`ship_gate.py`'s and `gate_hwrules.py`'s diff, the runner's `step_fxrest`, SILT's and FASCIA 2's LIGHT, the WATR
change. Skimmed only: JUNCTION's two savings (stated bit for bit), `emacfix`, the G14 fixup, `stockval`.

## Headline

**Nothing read could damage a unit or lose saved data.** The diff touches no bootstrap, updater or flash path; the one
ColdFire change keeps a write back, it adds none.

**Three things a player would hear, the first in t14 as well:**

1. **Every FASCIA 2 note and every SILT note is struck LIGHT, however empty the frame (B1).** The auditor measured it
   (F130, report 70, on `31775e6c`); it is still in this rc, and it is not in `TAKEN-stability.md`. **By the same code
   FASCIA 2 is always LIGHT in `rc/v0.62-t14` too, which is in its full gate now** (the auditor wrote that t14 has no
   LIGHT: true of SILT, not of FASCIA 2).
2. **The send effects' rest (fxrest) is the release's new risk.** It is argued well and its scene is thorough on what
   it pokes, but no effect in it ever rests on its own from real sends, and two cases that could bring back old sound
   or cut a tail are not answered in the tree (B2). Its cost record can be held too high for ever while the effect
   rests (B3).
3. **While [TRK] is held, every write through stock's setter to another machine's track is dropped, not only
   CONTROL ALL's (B4).** Read, not run: who else calls that setter decides whether a player meets it.

## Findings

### B1. LIGHT is latched on every SILT and FASCIA 2 note (the auditor's F130), in this rc and, for FASCIA 2, in t14

`guard.py:1875` `if_crowded`, `fascia2/slot.py:295` `crowded`, `sampler/program.py:3670`, `fascia/program.py:6124`.
Both tests take `OURS_END - MARK0 + PERIOD` as "our end, cycles into the frame before". `end_mark` writes `OURS_END`
twice a frame: at the sampler's tail and at the walk's end. A strike in the walk comes between the two, so it reads
this frame's sampler end; the figure is a frame too large and the room is always far under 0. Confirmed here by
reading the order; the auditor's rows (report 70, section 1): SILT's default SOLO note 19,571 a block as struck,
24,972 in full; SILT MASS 31,539 against 41,774; FASCIA 2's `light` word 1 with 181,118 cycles left.

What the player gets on t15 as it stands: SILT SOLO never has its second string, QUAL above ECO is never heard in the
ensemble modes, FASCIA 2 always plays fewer modes and never its second string in COUPLED
(`fascia2/program.py:520,663`).

- **t14.** `git grep` on `rc/v0.62-t14`: `fascia2/slot.py:82` sets `light = "guard"`, line 448 calls `crowded()`,
  and `G.end_mark` stands at `sampler/program.py:3670`. `3953e18a` (2026-12-21) is an ancestor of the rc. So the
  build in the gate now has FASCIA 2 always LIGHT. v0.62-t13 has no such test (no `"guard"` in its `fascia2`).
  This matters for the testers' reports: three testers compared FASCIA 2 with the first engine on t13 (Q-R-43). t14 would hand them a thinner FASCIA 2 with no note saying so. **Asked of the build session:
  decide before t14 is published whether it goes out so, and say it in the post if it does.**
- **The gate did not see it and still cannot.** As the auditor wrote: step `f2`'s LIGHT cases set `OURS_END`
  themselves, every other case takes the DSP's own `light` word as its reference, and SILT's LIGHT has no walk scene.
  A scene is owed whichever fix is taken: a note struck in the walk with nothing poked but the clock, once with room
  (full) and once without (LIGHT), for both engines.
- **The figures made with it.** The scoreboard's t15 row ("first tests": 3 of 48 and 9 of 72 notes lost,
  `docs/stability/SCOREBOARD.md:23`) and the merge's "25,200 -> 19,900 cycles" were made on trees where every SILT
  and FASCIA 2 note may have been LIGHT, depending on where each scene sets its clock. Until B1 is settled they
  cannot be told apart from fxrest's own gain. They should be measured again after it.
- **What I would do.** The auditor's fix A (take `end_mark` out of the sampler's tail) makes the test right, and then
  F131 appears at once: a line on one track alternates full and LIGHT notes, which is Q-R-43 (b)'s complaint (one patch
  differing between hits) made by us. So A alone trades one audible fault for another. For t15: **LIGHT
  off in both engines** (`silt.program.LIGHT`, `fascia2.slot.LIGHT`: the auditor's C), which is what t13 plays, and A
  with F131's rule and the scene in a later build, with renders for the owner. LIGHT changes the sound of a note by
  the load at its strike; that is the owner's ear to judge, and no render of it is in the tree.

### B2. fxrest: what "silent" is judged on, and two cases with no answer in the tree

`gen_fxrest_asm.py`, `fxrest.py`. An effect rests when its input buffer and its `heard` buffer have been under 2^-25
for NEED blocks. For the reverb `heard` is the plate's own output before the mix; for the chorus and the delay it is
`out`, the buffer the engine mixes. The lines themselves are never cleared and never looked at. So the rule is safe
only if `out` under the floor for longer than the longest line means the line is empty. Two cases where it need not:

- **Is the chorus's or the delay's `out` before or after that effect's own volume?** If after: a delay with VOL at 0
  and its send to the reverb up (a common patch: echoes heard only through the reverb) has `out` silent while its
  line is full. Eleven seconds after the last input it rests with echoes still in the line (feedback high), the
  reverb loses them, and the next send wakes it with the old echoes still standing where they were. The same for a
  chorus at VOL 0 feeding the delay. If `out` is before the volume, this cannot happen. The tree does not say which;
  `step_fxrest` has every volume up (`SET`: 0x7F00). **Asked: one line in `docs/fx-rest.md` saying where `out` is
  taken, and if it is after the volume, `heard` moved before it as the reverb's is.**
- **Feedback at or over unity.** Residue under the floor is left in the line at rest. Stock, with the feedback then
  turned past 100 %, grows it back into sound; ours runs three quarters of NEED more (8 s for the delay) and rests
  again if it has not passed 2^-25 by then. A difference from stock nobody will hear often; it wants a sentence in
  "What differs from stock".

**What the scene does not do.** Inputs are poked into the three buffers, NEED is poked to 100,000 and AGE poked to
reach it; the guard's part pokes the send words. Nothing plays a track with a send through stock's own mix
(sw 0x1c1738) into an effect that then rests and wakes. So two claims rest on reading alone: that the 16 + 6 + 3 send
words `fx_expect` reads are **all** the ways sound reaches the three inputs, and that stock has written them before
our voices run in the same block. If either is wrong, an effect wakes in a block that holds no time for it. Asked: a
runner case on `cfframe`'s footing (the firmware's own frames): a track with a reverb send struck after the reverb
has rested, the wake block's TAILX holding the reverb's cost; and the same with the send coming from a p-lock on
that very step.

### B3. An effect's cost record never falls while it rests, and nothing bounds it

`gen_fxrest_asm.py:92-101`, `guard.py:625`. `R_COST` is the highest EMUCLK stretch from an effect's call to the next
effect's call, eased by 1/4096 **only on a block the effect runs**. `fx_expect` adds it whole to the tail for every
effect that runs or that any non-zero send could wake. Two consequences:

- **One long reading is held for as long as the effect rests.** Anything that lands inside the stretch on a unit (an
  interrupt, a slow DDR page) raises the record; if the effect then rests while some track's send to it is not 0, the
  guard holds that figure back on every frame until the effect has run again for seconds. There is no ceiling: TAIL
  has `max(P - TAIL - P/8, P/4)` behind it, the record has nothing. The runner has no interrupts, so no scene can
  show a high reading. Asked: a ceiling (the docs' own figure x 1.5, say 120,000 for the reverb), or easing on every
  frame the record is counted, and the three records on the FUNC line beside TAIL so a unit can show them.
- **The reverb's record ends at the plate's end** (`wr_fxrest`), not at the end of stock's function. What 0xb836bc
  does after `RESUME_SW` is in TAIL while the reverb runs, and TAIL eases it away in about 3 s of rest. On the wake
  block that part has no time held. It is probably small against P/8; the tree has no figure for it. Asked: the
  figure, from `scripts/fx_cost.py`.

**A protection that holds needlessly, by design but worth a number:** an effect's whole cost is held back on every
frame while **any** of the sixteen tracks has a send to it that is not 0, sounding or not. One silent track left with
a reverb send from an old preset costs every RIFT voice the reverb's 78,800 cycles of budget, though the reverb is
at rest and the time is free. The player cannot see which effect is being counted. Asked: how many of the testers'
kits have all three sends at 0 on all sixteen tracks; if few, the rest gives back time the guard never spends.

### B4. `ctrl_all_other` asks whether [TRK] is held, not whether CONTROL ALL is writing

`csrc/sampler/fmt.c:347-359, 369-372`. The hook sits in stock's setter (0x40037b74). It keeps back a write when the
sound is one of the kit's sixteen, is not the active track, its machine differs from the active one's with either
one ours, and the [TRK] key is down. Nothing ties the write to the knob. [TRK] is held all the time in play (track
select, mutes). If the setter is also how an incoming MIDI CC or NRPN, a sound loaded to another track, or a kit
reload reaches slots 25..65, those are silently dropped for the moment the key is down, with `ca_kept` counting and
nothing on the screen. Read only: I cannot list the setter's callers here (`dnfw fn callers 0x40037b74` on the
laptop settles it in a minute). If any caller besides the encoder path writes another track, test the caller or the
write's `id`, not the key alone.

Also on this change:

- **`ctrlall` has no negative control in the gate** (charter, Part 1 item 3). `ship_gate.py` runs one command and
  takes rc 0. The scenario has a `--stock` form and the commit says the fault was reproduced 15 of 15, but neither
  is run by the step. A build with `CTRL_ALL_KEEP 0`, or the `reached` list forced non-empty, has to fail it.
- **It covers one direction of one machine**: SMEAR's first page active, FM TONE behind. Not run: FM TONE active
  with RIFT tracks behind (the same hook, the other branch of `a > 4 || b > 4`), two different RIFT machines, a
  page other than the first, and `follows` needs only 5 of 8 knobs.
- **The values already moved stay moved.** Projects saved on 0.62-t4 to t14 after a [TRK] turn carry FM TONE tracks
  with slots 25, 28, 43 changed (ERR on RATIO B). The fix stops new damage and repairs nothing. The post should say
  how a player puts such a track right (reload the sound).

### B5. PARK's rotated sum still misses nine pairs (the auditor's F132)

`gen_park_asm.py`. Report 70: slots 25/57, 26/59, 27/58, 28/61, 29/60, 30/63, 31/62, 32/65, 33/64 exchanged on one
block leave the sum standing; two of three tried on the DSP stayed parked. Small, and the auditor would not hold t15
for it; its fix is three instructions. Not in the rc and not yet in TAKEN. Listed so it is decided, not lost.

### C1. WATR: seven times the wander at 127, and it is random from hit to hit

`fascia2/model.py` `WATR_LO, WATR_HI`. Right to bring it back (Q-R-43 c). Two things for the post and the owner's
ear: a t13 project with WATR turned up to hear anything now wanders about 70 cents one sigma at 127; and the wander
is a free-running walk, so with WATR up the pitch of the same patch differs from hit to hit by design, which is the
second half of Q-R-43 (b). No render of the new range is in the tree. The commit
states "no DSP time"; `program.py` adds a multiply and an add a block.

### C2. `cfframe` leaves the gate without a word if its script is missing

`ship_gate.py`: `if (ROOT / "scripts/emu_cf_frame.py").exists():`. An unchecked gate is a failed gate: a missing
file should fail the step, not remove it.

### C3. The gate's reuse change: read, nothing loosened

`fe5002b5`. Files a command names are hashed after the step as well as before; a file changed under a step that is
not its `--out` keeps no record; the `--out` record is stored as written. No input is hashed less than before, and
`gate_cache.lookup` still holds every recorded input. `test_gate_out_reuse.py` is in the unit list. `gate_hwrules`
now covers mverb, page_slip, park, metro and fxrest and their sites: a widening of what is checked.

### C4. fxrest's rest path, read for registers and state: nothing found

Entered as the effects are (R4, R8, R12 saved and put back; I0 saved and put back on all three exits); the rest
path returns as a C function does; a NaN counts as loud; AGE only grows on a block the effect ran silent, an input
at the floor clears it; settings and tempo are compared on quiet blocks only (a move during sound shows as a move
on the first quiet block: harmless). State loads as zeros with the records' constants (`test_waverider_dsp`).

## Time and memory

Not measured here. From the tree: `docs/fx-rest.md` gives the three effects about 170,000 of 666,667 cycles a frame
on the runner's clock, given back when nothing is sent to them; SILT's longest stretch without a deadline check
14,044 -> 9,048 (`TAKEN-stability.md`, F126); JUNCTION KICK's strike 17,977 -> 10,955 instructions with the last
hit's knobs (`67123c18`); PARK's sum 60 instructions a watched voice a block (was 20). The image's bytes to spare
are not stated in the diff: preflight prints them. See B1 on why this build's SILT and FASCIA 2 figures need
measuring again.

## What nobody asked

**Subsystem taken: FASCIA 2, from the player's seat**, out of turn (t14 named the sampler's pages next), because it
is where the testers' reports are this week (Q-R-43, three testers). Read whole: `fascia2/model.py` (the voice, its
exciters, feedback, ceiling, release, the FASCIA 1 conversion), `machines.py` (pages, defaults, the "--" tables),
`slot.py`'s strike and LIGHT; `program.py` only where it clears state at a strike. Not played: no emulator here.
**Next: the sampler's pages, lists and naming.**

### B6. FDBK is a level-holder that is not tied to the note: the cause of Q-R-43 (a)

`model.py:396-398, 439`. The feedback's push is `tanh(fbh (1 + 30 F)) x fb_g x F x max(0, 1 - level / FB_TOP)`. It
runs whether the note is held or released and whatever the exciter. Its small-signal gain rises as F (1 + 30 F): at
knob 14 (F 0.11) it is 0.47 against 31 at 127, and that is where the tester found the edge: nine tenths of the
knob's travel lie past it. Past the edge the loop holds the body at about
`FB_TOP` (0.8) for as long as the gate is open, and the tree's own comment says so: "comes up in some 20 ms and
stays there". Under the edge it is regeneration: the body's decay is DEC / (1 - loop gain), so any FDBK lengthens
the decay, most just under the edge. Both halves of (a) are the design, not a stray gain.

- **The edge is not a fixed knob value.** `fb_g` is a constant over the exciter's gain (`FB_MODES` 0.005, `FB_LINE`
  0.05), not over the body's own peak gain. COUPLED's exchange is divided by the body's summed peak gain so its loop
  stays under 1 "whatever its phase" (`model.py:300-301`); FDBK is not. So the knob value where sustain starts moves
  with DEC, MATL, GEOM, the note and VARY (the auditor's F129). A player cannot learn where it is.
- **It does end**: after note-off the output is faded by REL (at most 4 s, `model.py:242`), so a released note
  always frees its slot. With a held key or a trig of length INF it never does, and the budget counts it for ever.
- **Old projects.** `from_fascia1` copies FASCIA 1's FDBK value across unchanged (`SAME`, `model.py:523`) and sets
  it to at least 70 for a TZFM patch (`:544`). On FASCIA 1's scale those were colours; on this one anything over
  about 14 is a held level. A FASCIA 1 project's tracks with FDBK up become sustained notes on load. If this
  conversion is what a unit runs for an old project (DESIGN.md section 7), it wants its own row in the post, or the
  value scaled on the way over.
- **Suggested** (the rework already waits for the owner's ears; these are its inputs): `fb_g` over the body's peak
  gain as COUP's is, so the knob's edge stands still; the push scaled by the note's own envelope after note-off, or
  by a decay of its own for struck exciters, so a struck note always dies; the first eighth of the knob given to the
  range under the edge.

### B7. Q-R-43 (b), one patch differing between hits: two causes named, one part unexplained

- With FDBK up: the edge above moves with VARY's per-note scatter (F129), so one hit is under it (a short hit) and
  the next over it (a held level). That is the "short hit, then a sustained note" the report describes, if FDBK was
  not 0 in that patch.
- From t14 on: LIGHT (B1, and F131 once B1 is fixed).
- With WATR up: the pitch, by design (C1).
- **Unexplained: the same report on t13 with FDBK, VARY and WATR at 0**, if that is what the tester had; the
  assessment does not say. Read for carried state: the strike clears the modes' `Y1`, `Y2` and `fb`, `fb2`, `fbh`
  (`program.py:385, 516-517`), and `_fb_gain` clears the levels. I found no state that a strike leaves standing,
  but I did not read the guide's (STRING, TUBE) lines at a strike, nor `og`/`lvh`'s start on the DSP. **Asked: the
  runner scene QA proposed (one patch struck 16 times, VARY 0, the renders compared), for one modal body and one
  line body.** It settles this in one run and holds F131 later.

### The questions

- **Does stock have this, and is ours weaker?** Stock's machines read their controls while the note sounds; FASCIA 2
  reads them at the strike (Q-R-43 i, and the cause of j: a parameter slide between trigs moves values a sounding
  FASCIA 2 note never reads, so slide trigs do nothing a player can hear inside a note). This is the limit testers
  name most, across JUNCTION, SILT and FASCIA 2. Weaker than stock, by design, and nothing on the page says so.
- **Limits measured or assumed.** `LIGHT_SPARE` 60,000 is derived (a heaviest strike's floor and a quarter more) and
  its test was wrong by a frame (B1): a protection that triggered on every note. `FB_TOP`, `CEIL`, `CEIL_SNAP` are
  measured against named faults (their comments carry the cases). BLOW is silent under PRES about 66 and BOW under
  about 20 (Q-R-43 e): half of BLOW's PRES knob does nothing; the "--" tables are measured per exciter and body, but
  a dead half of a live knob is not shown.
- **What can never be seen.** A note struck LIGHT (no sign anywhere; the FUNC line could carry a count); the ceiling
  folding a note; a voice ended by the walk's sanitizer past 64; `ca_kept` (B4).
- **The first five minutes.** The init patch has FDBK, COUP, WATR at 0: safe. DEC (page 2) is the body's ring and
  REL (page 4) fades everything after note-off, so with the default trig length a long DEC is cut by a short REL
  (Q-R-43 h): the manual should say which one a player turns for a longer struck note. VEL only sets how much
  velocity hardens a mallet, so "--" for PLUCK is right (d) and the name misleads. TREM is BAR's alone (g).
- **Never tested because its builder wrote the test.** LIGHT in the walk (B1); the same patch struck repeatedly
  (B7); a FASCIA 1 project converted with FDBK up (B6).
- **A simpler way.** LIGHT decided per track at pattern load, or by the kit's count of sounding RIFT tracks, not per
  note from the last frame's clock: no alternation (F131), no per-note difference, nothing to latch.

### The users' reports and their causes

| report | cause |
|---|---|
| Q-R-43 a, FDBK sustains from about 14 | B6: the loop holds a level and is not tied to the note; its edge is not normalized |
| Q-R-43 b, one patch differs between hits | B7: FDBK's edge with VARY (F129); LIGHT from t14; **partly unexplained** |
| Q-R-43 c, WATR does nothing | fixed in this rc (`dadf3165`); C1 |
| Q-R-43 d, PLUCK's VEL reads "--" | by design: VEL is the mallet's velocity-to-hardness share; the name |
| Q-R-43 e, DUST clicks, BLOW and BOW silent low | thresholds of the driven exciters; DUST's clicks not read |
| Q-R-43 f, LPG does less | not read |
| Q-R-43 g, TREM only on BAR | by design (`model.py`, the vibraphone's motor) |
| Q-R-43 i, j, nothing moves after the strike; slides | controls are read at the strike |
| FM TONE's ERR on untouched tracks | fixed for new turns (`287482dc`); B4 for what the fix also keeps back |
| Q-R-13 fades, the v0.48 machine-switch video, the sample after CLEAR, Q-R-10, Q-R-14 | not re-examined in this pass; as the last reviews left them |

## Optimizations

None done (no bench). Proposed: none beyond B3's question whether the guard can stop holding a resting effect's cost
for a track that is not sounding.

## For the build session

1. B1: LIGHT off in SILT and FASCIA 2 for t15, or fix A with F131's rule and a walk scene; t14's post.
   B6, B7: the 16-strike scene; FDBK carried over from FASCIA 1.
2. B2: where `out` is taken for the chorus and the delay; a rest and wake from real sends.
3. B3: a ceiling on `R_COST`; the reverb's time after `RESUME_SW`.
4. B4: the setter's callers; `ctrlall`'s control and its other direction.
5. B5 / F132: decide.
6. C2: `cfframe` fails when its script is missing.
7. TAKEN-stability: F130, F131, F132 have no row yet.

## Not checked

Everything that needs a run: every gate step, every scene, the screens (no picture seen), the image's size, old
projects loading, the patcher. JUNCTION's `j_renote` cache after a machine change away and back (the auditor did not
read it through either). `stockval`'s scenario beyond its gate lines. The G14 runner repair's effect on older
scenes' verdicts. The bench's own feedback folder (not given to this run).

---

# Third part (2026-12-25): the five commits after the first two parts, `a9eb5720..516e4d52`

**Why a third part.** This task fired again; its message (it reached the session after the pass: "second look", `rc/v0.62-t15` at `516e4d52`, these changes only) asked for exactly this. At the start no message was to hand. Every `rc/*` has a report, so by the
letter there was nothing to review. But `rc/v0.62-t15` moved on five commits after the report above (`8e91bc22`,
`6d674025`, `7f8c9192`, `d3096da2`, `516e4d52`: the answers to that report and to t14's failed gate), and nobody
outside the build session has read them. They are read here. `gate-status` still shows t14's failed run, so this
is taken to be before t15's gate.

**By reading only, again.** No stock firmware, emulators or selas here; `pytest test/test_fascia2_slot.py` stops at
collection (it wants a file beside the repository). The bench repository could not be attached (this session has no
tool for it); the users' reports are QA's assessment of 2026-12-24, as in the second part. **The one thing measured
here:** all 24 objects in `csrc/waverider/sharc/*.json` carry `object_parcels_be` and `instruction_offsets`
(counted from the files), so `check_widths.py` skips none today. Every other number is the tree's, with its place.
Read: the whole source diff of the five commits (`guard.if_crowded`, `fascia2/slot.py`, `fascia2/program.py` `met`
and `block`, `silt/program.py`, `sampler/program.py`'s tail, `gen_park_asm.py`, `gen_fxrest_asm.py`, `fmt.c`
`ctrl_all_other` and `rec.c` `smp_ui_pop`, `check_widths.py`, `gate_hwrules.py`, `gate_sharc.py`, `ship_gate.py`,
the runner's `step_lights` and `step_dlall` diff, `emu_mirror.py`'s `ctrlall`, the unit test, `TAKEN-v0.62-t15.md`,
`TAKEN-stability.md`'s and the scoreboard's new rows); every reader of `OURS_END`; the walk's branches to its end
mark. Not read: the regenerated objects themselves (26,000 changed lines of `fascia.asm` and its JSON).

## Headline

**Nothing read could harm a unit or lose saved data.** The one ColdFire change narrows our own guard (more writes
go through, as stock sends them); it adds no write. The DSP changes are in two strike paths, one fade, PARK's sum
and a ceiling on a record.

**Taking `end_mark` out of the sampler's tail is safe for the guard** (checked, since it is the one change here
that touches every frame): `tail_limit` (`guard.py:652`) reads `OURS_END` at the next frame's entry, when the walk's
end had overwritten the sampler's mark anyway; WORST is a minimum and the sampler's reading was always the larger
headroom; every branch of the walk goes to `nxt` and so to `fascia/program.py:6124`. No reader is left a frame
behind.

**What a player would still meet:**

1. **LIGHT is now right for the one case its scene plays and wrong, on the unsafe side, for two that players play
   more (B8):** a chord, and the first note after a rest.
2. **A CLAP is still refused where every other engine's strike is let in (B9).** t14's gate failed on it; the
   answer was 40,000 more cycles of room in the scene, for CLAP alone. The firmware's behaviour is as it was.
3. **A deadline cut on FASCIA 2 is a 32-sample ramp now** (C5): 16 times smaller than the step before, by the
   tree's own arithmetic, and still a tick on a low sustained note. Nobody has heard it; no render is in the tree.

## Findings

### B8. LIGHT asks about one note, with a cost the slot may not have spent: a chord and a first note are judged with room that is not there

`guard.py:1876-1898` `if_crowded`, `fascia2/slot.py:295-298`, `silt/program.py:808`. The test is
`LIMIT - (last frame's end - this slot's COST word) < LIGHT_SPARE + FULL_NOTE`. Three things it takes for granted:

- **That the slot ran in the last frame.** The cost word is written only when the voice runs (`around`'s
  `after()`, `guard.py:1380-1590`); a slot that has ended, or that the guard left out, keeps its last figure. The
  guard itself does not trust the word blindly: `before()` reads a cost with another machine's stamp as none
  (`guard.py:1049-1053`). `if_crowded` masks the stamp off and subtracts whatever is there. So the first note
  after a rest on a track (every note of a sparse line whose notes die between hits), a track just switched from
  another RIFT machine, and a slot the guard skipped in the last frame are all credited with a cost nobody spent:
  about one block of the old note. By the figures the first part quoted from the auditor's report 70 that is
  24,972 for SILT SOLO and 41,774 for SILT MASS, out of a LIGHT_SPARE of 60,000 that the comment in t14 derived as
  "a heaviest strike's FLOOR and a quarter more", that is, already spoken for by the strike block.
- **That it is the only note struck in this frame.** Each strike asks whether one full note fits, against the same
  last frame. Six notes struck together on six tracks (a chord across tracks; a pattern's downbeat) each get the
  answer for one. With 100,000 cycles of room all six are full: 6 x 24,972 a block for SILT SOLO, against the
  100,000, and the strike blocks dearer still. This is the case LIGHT was ordered for, and it is the one it does not
  see. The deadline then cuts voices on the following frames, which is what LIGHT is there to avoid.
- **That `FULL_NOTE` is the note's cost.** SILT's is SOLO's 25,000 for every mode (MASS in full: 41,774, the same
  source). FASCIA 2's 20,000 carries no measurement in the tree; its own strike floors add up to 44,000 for a
  COUPLED, fed, coloured body (`slot.py:27-29`). For F131 this does not matter (a line stays all one way whatever
  the constant, as the test's `own` rows show); for "would a full note fit" it does: MASS is asked 16,800 short.

Taken together, for a SILT MASS note struck after a rest: 60,000 less 41,774 less 16,774 leaves about 1,500 of
LIGHT_SPARE. By reading, not run.

**Why the scene and the test pass.** `step_lights` plays one track, six notes, "each replacing the last": the slot
always ran in the frame before and is always alone. `test_light_by_the_last_frames_spare_time` always writes the
cost word with stamp 5 and treats it as spent. Neither has a silent slot, a foreign stamp or a second strike in
the frame.

**Suggested, small:** (1) count the slot's cost only if its stamp is the machine's now and the slot ran last frame
(the walk knows: its ON word before the strike), else 0; (2) one word cleared at the frame's entry, to which every
note judged full adds its FULL_NOTE, and which `if_crowded` adds to the last frame's end: the third note of a chord
then sees the first two; (3) FULL_NOTE by mode for SILT and FASCIA 2's measured, with the figure's
source in the comment. And the scene's missing rows: six tracks struck on one block at the edge; a note after 20
silent blocks; a track switched from STRATA.

### B9. t14's gate failed on a CLAP that was not heard; the answer is in the test alone, and the cause is not named

`sharc_waverider_m5.py` `step_dlall` (`ease`), commits `7f8c9192`, `d3096da2`; `gate-status`: "dlall: ... check 1 of
1: the next note heard". The scene loads the frame to BUSY before the walk and leaves a struck block some room so
its strike is let in. That room was 70,000 for every engine. It is now 110,000 for JUNCTION CLAP and 70,000 for the
rest, because with 70,000 "the guard kept it out", and with 110,000 for all the scene's own jump was booked as the
voice's cost.

- **This moves the check to where the firmware passes it.** The charter's item 3 ("nothing widened or loosened")
  is met only if the 70,000 was the scene's mistake. The tree does not argue that; it says CLAP "needs more".
- **What it says about CLAP, from the scene's own constants** (an inference by reading; the run would print it):
  BUSY 440,000, LIMIT 400,000 with no TAIL, HARD 625,000, a strike let in to halfway, 512,500. Refused with 70,000
  left out and let in with 110,000 puts the guard's expectation for a CLAP strike between about 142,000 and 182,000
  cycles: a fifth to a quarter of a frame for one clap.
- **And it is the wrong drum to be the dearest.** The ledger's last JUNCTION rows have CLAP's strike under HAT's
  and CYMBAL's (47,952 steps against 53,991 and 61,138, `LEDGER.md`), and those two are let in with 70,000. So
  either CLAP's strike has grown since (this rc's two JUNCTION savings change what a strike computes:
  `04dc8667`, `67123c18`), or its expectation is not its cost (its floor, its TYPE's last strike, `dstrike`'s rule).
  Whichever it is, a player with a busy frame loses claps that would have fitted, or loses them rightly and nobody
  can say which. "JUNCTION hats/cymbals glitch" is on the open list with no cause; this is the same family and the
  first time the gate has shown one.

**Asked:** the guard's expectation and the measured cost of each JUNCTION type's strike printed in dlall's row (the
scene has both to hand), and one line in `TAKEN-stability.md` saying why CLAP's is where it is. If the expectation
is well over the cost, that is a protection triggering needlessly, and the fix belongs in the guard, with `ease`
back at 70,000 for all.

### C5. The cut block's line: right, with three things about how it is held

`fascia2/program.py:1749-1766`. Read: the line starts one step under the last sample out and ends at 0 after the
block's 32 samples; `block()` then stores that end as the new `yl` (`:1790-1791`), so a second cut block in a row is
silence, not a new ramp from a stale level. Good.

- **dlall's click bound was rewritten round the new fade, for every engine that has the check.** `own_step` is
  now at least `0.55 x peak / 32`, and the bound is twice that: 1.1 of a full-scale line's own slope. FASCIA 1,
  STRATA, CONTOUR, SPALL, ORGAN and the rest pass through the same line of the scene; any of them that passed the
  bound as it was now has a looser one for no reason of its own. As with `ease`: narrow it to FASCIA 2.
- **No control is kept.** `MET_LINE = False` must fail that check, and nothing runs it so (`grep MET_LINE test
  scripts`: nothing). `gate-status` shows t14 failing a different check of dlall, so the tree holds no record that
  the halving ever failed this one.
- **For the owner's ear, not the gate's:** 32 samples is under a millisecond. On a low held note at full level
  that is still a tick, once per cut. A render of one cut FASCIA 2 note, before and after, would let him judge it;
  none is in the tree.

### C6. `check_widths.py`: a good catch, held loosely

`scripts/check_widths.py`, `gate_hwrules.py:63-68`. The first form of F132's fix halted the emulator on even tracks
because the emulator reads two 16-bit adds as one 32-bit compute. The answer (combine in R10; hold every object to
the assembler's widths in `hwrules`) is the right kind.

- **It compares lengths only.** Two instructions misread as two others of the same lengths pass. The emulator
  chooses by looking ahead where the chip decides from the opcode alone, so the gate runs a guess wherever the two
  encodings overlap. Comparing the decoded type against the assembler's own listing for each instruction would
  close it; the listing is already in each JSON's neighbourhood (`*.asm`).
- **No negative control** (charter, item 3). `8e91bc22`'s `park.json` is one, ready made: the step must fail on it.
- **An object with no boundaries recorded is printed and passed** (`:65-67`). All 24 have them today (counted
  here); an unchecked object should fail the step, by this repository's own rule.
- **The question behind it, for the owner's list:** the first form was never on a unit, and "nothing on the chip is
  known to be wrong with it". True, and it also means the emulator's decoder has now been wrong once about code the
  assembler wrote. Every bit-for-bit claim rests on that decoder. Has it been run against stock's own code at the
  assembler's boundaries (stock's objects have none recorded, but selas can disassemble stock's sections)?

### C7. CONTROL ALL's guard now asks for a fresh knob turn: read, right, two cases not run

`fmt.c:352-362`, `rec.c:2333-2337`. The knob's time is set in `smp_ui_pop`, before stock handles the item, so the
first detent of a turn is already fresh; `ctrlall` runs both directions and has its control (`ca_on` 0). Left:

- "A MIDI write passes" is by reading; the scene sends none. And a CC that arrives within 100 ms of a knob turned
  with [TRK] held is still dropped. Rare; one sentence in the manual's note is enough.
- Two different RIFT machines (TAKEN says so), and a page other than a machine's first.

### C8. `lights`' control is not in the gate

The control (the double mark put back, `guard.END_MARK_TWICE`) was run once and is described in
`TAKEN-stability.md`; the step itself runs no control, because it needs the objects built the other way. A cheaper
one that fits inside the step: poke `OURS_END` forward by one PERIOD in the "with room" line and require six LIGHT.

### C9. The scoreboard's t15 row is the best case, and says so in a bracket

`docs/stability/SCOREBOARD.md`: "loses 0 of 48 and 1 of 72 ... nothing sent to the effects, so they rest ... A
project that uses the effects has up to 170,000 cycles less and will lose more: to be measured." Most of what the
testers play has a reverb send. If the post quotes the row, it should quote the bracket; better, the row measured
again with the three effects running before the post is written. Also: in these patterns "the frame is crowded, so
SILT and FASCIA 2 notes struck there may be LIGHT": how many of the 120 were, is the number that says what the 0
and the 1 cost in sound.

### Read for registers and state: nothing found

- PARK's sum (`gen_park_asm.py:216-240`): R1 carries the plain sum and is next written, not read, at `wr_ps_kept`;
  R10 is the loop's counter, spent before it is reused, and reloaded from the record after; R6 is 0 on an even
  track before the flags are set by `PASS R7`. The new sum is `rotated + R6 + ((plain + R6) << 8)`.
- fxrest's ceiling (`gen_fxrest_asm.py:100-101`): applied to the reading after SPENT has taken it raw, so this
  frame's spend stays true and only the record is bounded; R1 is free there.
- `if_crowded` now clobbers I1 in both strikes. I could not follow I1 through the 29,315 instructions of the walk
  by reading; the bit-for-bit scenes (`silt`, FASCIA 2's) and the unit test's `array_equal` cover it, if they were
  run again after `8e91bc22`.
- The gate: dlall first is order only; `lights` is in `GROUPS` and in the runner's default steps; `cfframe` now
  fails when its script is missing (C2 of the first part); VERSION reads 0.62-t15.

## Time and memory

Not measured. From the tree: PARK's sum 80 cycles a watched voice a block more (`TAKEN-stability.md`, F132);
`if_crowded` about ten instructions more at a SILT or FASCIA 2 strike; `met` one multiply more on a cut block. The
image's bytes to spare: preflight's to print.

## What nobody asked, for these five commits

(The subsystem pass for this release is the second part's, FASCIA 2. A first slice of the next one, the sampler's
naming, is at the end of this part. **Next: the sampler's pages and lists.**)

- **Measured or assumed?** `FULL_NOTE` 20,000 (FASCIA 2): assumed. `COST_MOST` 160,000: twice the runner's figure
  for the reverb; the unit's own has never been read (the first part asked for the records on the FUNC line).
  `KNOB_FRESH` 100 ms: borrowed from `func_turn`, fits. CLAP's 110,000: found by trying (B9).
- **What can never be seen?** A note struck LIGHT, still. With B8 open, a count of LIGHT notes on the FUNC line
  would also be the cheapest way for a tester's unit to show whether chords are being judged full in full frames.
- **Never tested because its builder wrote the test?** The chord and the rested slot (B8); every engine's click
  bound but FASCIA 2's after its loosening (C5).
- **A simpler way?** The first part's stands: LIGHT decided for the frame, once (crowded or not, from the last
  frame's end and the notes this frame brings), not per note per slot. One word, one test at the walk's entry, no
  per-slot arithmetic, and a chord is all one way by construction.

## The sampler's naming, from the player's seat (a slice of the next subsystem)

Taken because it has been "next" since t13 and was passed over twice. Read whole, on `516e4d52`: `rec.c:1385-1700`
(the stock NAME screen's use, `name_start`, `rec_default_name`, `name_done`, `name_cancel`, `sn_poll`, CREATE
FOLDER, RENAME), `link.c:2057-2125` and `3085-3125` (`smp_name_set`, `smp_rec_store_named`), `lib.c:588-700`
(folder making, `link_rename`'s rule). Not read: the browser's lists, the pages, `stem7`, `smp_lib_put_begin`.
Not played.

**Does stock have this, and is ours weaker?** Answered in v0.54: stock's NAME screen is used, ours is the fallback
when `sn_open` returns 0. Good. What is left of the question:

- **C10. Nobody can say whether our own naming screen is ever shown any more.** `sn_opens` counts the times
  stock's opened; nothing counts the times it did not (`rec.c:1446-1453`: another screen on top, no memory, a name
  already open). If the count is always 0 on a unit, our screen (the letter stepper, its grid, its keys) is dead
  code to retire: one mechanism instead of two. Asked: a counter beside `sn_opens`, read by the gate's naming step
  and shown on the FUNC line once.
- **B11. CREATE FOLDER says nothing when no folder is made.** `rec.c:1628-1633`: `smp_lib_folder_make_in`'s answer
  is thrown away. It is -1 when the folder table is full, past the depth limit (the comment beside the call knows:
  "none past the depth limit"), or when the +Drive refuses the write (`lib.c:604-621`). The player types a name,
  presses YES, and is back in the browser with no folder and no word. By reading; I did not find a message
  elsewhere, and did not read the browser's redraw. A failure with no sign on the screen.
- **C11. A folder's name may carry a '/' that the rest of the firmware says it must not.** Our own character set
  has none (`NM_SET`, `rec.c:135`); the stock screen's answer is taken as it comes, any character from space to
  '~' (`sn_invoke`, `rec.c:1397-1411`). `link_rename` refuses a '/' in a folder's name "which a path could not
  name" (`lib.c:672-690`), and link 17 reads '/' as a level (`folder_path`). `name_done` hands the name to
  `smp_lib_folder_make_in` with no such test. **Asked: does stock's NAME screen offer '/'?** If it does, a folder
  made on the unit as "A/B" is one the desktop transfer app (announced 2026-12-24) will take for B inside A. One
  line in `sn_invoke` or `name_done` closes it either way. The same for a space first, which `link_rename` also
  refuses and `name_done` does not trim.
- **C12. The fix for "six files named REC005" holds only once the library is read.** `rec_default_name`
  (`rec.c:1531-1562`) looks for the highest RECnnn in +DRIVE > RECORDED only when `smp_lib_state == 2`; before
  that, or with the library unreadable (-1), it has this session's counter alone, which starts at 0 at power-on. A
  take saved in that window gets the slot's number again. How long the window is on a unit with a full library is
  not in the tree. Asked: the figure; and if it is more than a moment, the default name held back until the
  library is in.
- **Limits, measured or assumed.** `sn_poll` gives the stock screen 3,000 ticks to appear before it cancels the
  naming (`rec.c:1693`); if the view is up but `sn_up` does not find it (it walks at most 32 of the screen's
  nodes), the name the player then types is dropped at YES without a word (`:1681-1682`). No report of it; assumed
  numbers both.
- **The first five minutes.** Record, YES: the stock screen with REC + a number, upper case forced, 35 characters;
  NO keeps the name and goes on to ASSIGN (Q-R-44: YES or NO both skip assigning, which the tester likes; it is
  not written down anywhere in `docs/` that I found, as QA asked).

## For the build session

1. B8: the slot's cost only when it ran, and a running word for the notes struck this frame; the scene's three rows.
2. B9: dlall prints each JUNCTION strike's expectation and cost; why CLAP; `ease` back to one figure if the guard
   is the cause.
3. C5: the slope allowance for FASCIA 2 only; a control with `MET_LINE` off; one render for the owner.
4. C6: `check_widths` compares types, fails on an object without boundaries, and has `8e91bc22`'s `park.json` as
   its control.
5. C8, C9: a control inside `lights`; the scoreboard's row with the effects running, and the count of LIGHT notes.
6. The naming slice: B11 (CREATE FOLDER's answer shown), C10 (a counter for our own screen), C11 ('/' and a first
   space), C12 (the default name before the library is in).

## Not checked

Everything that needs a run. The regenerated objects against their generators (`code-fresh` does that). Whether
the step-by-step runs after `d3096da2` included the bit-for-bit scenes for SILT and FASCIA 2. The bench's feedback
folder. Anything outside the five commits and the functions they call.
