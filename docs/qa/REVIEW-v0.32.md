# Review of v0.32

The frozen source `rc/v0.32` at `decd41a`, against the last released tag `v0.30` (`3e8ba58`): eight commits,
v0.31 (CONTACT phase 0, the room for it, the GUARD on LOOSE) and v0.32 (VOICES 1 when picked, the steal at 64
blocks, the CPU mark, EASE_AT). `rc/v0.31` has no review of its own and is inside this diff. Reviewed 2026-11-28
by a fresh session, started with no message; `rc/v0.32` was the newest `rc/*` with no review.

**How it was done.** This session had the stock OS 1.11, the Digitakt II 1.17 and the Machinedrum images, so
the Python side ran: the build (`dnfw mods apply`), `safety.preflight`, 99 unit tests, and the DSL's run mode
on two routines (`docs/qa/v0.32/`). It had **no SHARC emulator, no ColdFire emulator, no compilers and no
access to the bench repository**: no gate step, no runner step, no cycle count, no screen, no feedback report.
Each item says *read*, *run* (the DSL's run mode, the model) or *measured* (from the build). Nothing here is a
gate result.

## 0. Fired a second time: which findings are in v0.31

The task fired again at 23:14 UTC for the same commit (`decd41a`, "v0.32 HOLD ... v0.31 gating now"). `rc/v0.32`
has not moved, so there is no second pass (the charter: one pass a release). One thing follows from that
line: **`rc/v0.31` (`670c5b6`) is being gated without a review of its own, and it is inside this one.** *Read,
on `origin/rc/v0.31`:*

| finding | in `rc/v0.31`? |
|---|---|
| **B1** CONTACT outside the sanitizer | **yes** (`fascia/program.py:3694` there: the range ends at 26; CONTACT is in the walk) |
| **B3** VOICES 1 stays after the machine changes | **yes** (`2cdea6c`, folded into v0.31) |
| C2 CONTACT eased without end, C3 the GUARD of v0.30 forgotten once, C4, C5 | yes |
| B2 the CPU mark, B4 the steal at 64, C1 | no: `b6de70a` and `decd41a` are v0.32's |

So B1 and B3 apply to the file in the gate now. Whether they go into v0.31 or wait is the build session's.

## 1. Headline

Nothing found that could harm a unit or lose saved data. Four grade B, all in what this release adds:

- **CONTACT's output is outside the walk's sanitizer** (type 27; the range ends at 26). NaN, infinity or a
  runaway from an FX track goes on to the stock filters, sends and master: the v0.18 failure (a burst, then
  silence until a reboot) that the sanitizer exists to stop. One constant. It is the item closest to "harm":
  not to the unit, to ears and speakers.
- **The CPU mark no longer shows for the drop a player hears most**: a new note left out on its trigger
  block. That note is lost whole, and v0.32's test (the slot's last cost 8,000 or more) reads an idle slot.
- **VOICES 1 stays behind** when a track goes from FASCIA, LIGATURE or DIGIDRUM to any other machine.
- **The steal at 64 counts blocks in the whole note, not in a row**: a long held note under light, scattered
  overload is still cut out for good, only later.

Memory: the DSP upload has **1,967 bytes** left (5,013 at the v0.30 review); the image has 3,220.

## 2. Findings

**B1. CONTACT (type 27) is not sanitized.** *Run: `docs/qa/v0.32/sanitize_range.py`; the generated code read.*
`src/dnfw/fascia/program.py:3694-3695` checks "a slot our code wrote" as types 18..26, SMEAR (9) and GLASS's
filter. CONTACT was added to the walk (`:3866-3869`, `:3927-3933`) and not to this range;
`csrc/waverider/sharc/fascia.asm:4694-4699` has the same `0x12`..`0x1a`. The slot test, statement for
statement, with a block of NaN, inf, -inf and 1e30:

| type | the garbage block |
|---|---|
| 18, 19, 20, 21, 22, 24, 25, 26, 9 | zeroed (the control) |
| **27 CONTACT** | **left as it is** |

CONTACT is the one machine whose samples come from outside our code: the input converter's block or another
track's block, times up to 5.06 (`live.level` at GAIN 127, LEV 127, *run*). `live.block` on those words gives
NaN, inf, -inf, 5e30 (*run*). Two ways to get there without a broken input:

- Two CONTACT tracks, each with the other as SRC (only its own track is x 0, `contact/program.py:296-298`).
  The source is the other track's block of the block before, so the pair is a loop with up to 5.06 a pass
  from CONTACT alone. *Computed, not run, and taking the tracks' own filter and amp as unity:* from 0.001 to
  64 in 7 blocks (under 5 ms), past the float's top in about 59 (40 ms). Whether the stock amp in between
  bounds it was not checked.
- Anything non-finite in a track's block that CONTACT taps (a stock machine's is never checked by us).

The runner's "garbage input" case (`scripts/sharc_waverider_m5.py`, `step_contact`) says "nothing non-finite
or past 64 leaves our code" for exactly these words. By the model that cannot hold while the voice sounds, so
either the voice is silent in that run or `rr["buffers"]` is not CONTACT's block at the walk's end. The case
has no positive control (the same frames with clean noise must give sound). `run_blocks` reads those buffers
at the end of the whole block, after the stock filter and amp (`sharc_waverider_m5.py:493`), so what the case
sees is not our code's output either. **I could not run it; the build
session should, before the gate, and not take the step's green as cover.**

Fix: `26` to `27` (`CNP.TYPE`, better: the largest of `dsp.FASCIA_TYPES`, so the next machine cannot be
missed). No extra instruction. With it a loop of two FX tracks still bursts to 64 times full scale before
each zeroing, again and again; for phase 0 a CONTACT track sourcing another CONTACT track could read x 0, as
its own does. That second part is a design choice for the build session.

**B2. A new note left out is lost whole, and v0.32 takes away its CPU mark.** *Run:
`docs/qa/v0.32/skipped_cases.py`; the trigger path read.*
`src/dnfw/perc/guard.py:644-649` flags a left-out slot only when its last cost was `AUDIBLE_COST` (8,000) or
more. On a note's trigger block the slot's last cost is the idle slot's (1,000 to 3,000 cycles, the file's own
figure at `:76-78`), or none after a machine change (the stamp). So:

| left out | SKIPS | CPU mark |
|---|---|---|
| a sounding voice, last cost 30,000 (the control) | 1 | set |
| **a new note on a slot that was idle, last cost 2,000** | 1 | **not set** |
| last cost 7,999 / 8,000 | 1 / 1 | not set / set |

And that note never sounds: every machine reads its trigger from the frame's word on that block only
(`fascia/program.py:1192`, `:3641-3647`; the strike reset `new_note` is inside the voice too), and a voice left
out does not run. Nothing latches it. So "left out for one block" is true of a sounding voice; for a new note
it is the whole note, and from v0.32 it is silent on the screen as well. Before v0.32 it was flagged. This is
the charter's "what fails with no sign", made by the fix for the mark showing too often.
Fix for the mark (about six instructions in the walk's one copy): flag when the slot's trigger bit is set this
block **or** its last cost is 8,000 or more. A runner case: sixteen notes struck on one block from silence
with the clock moved; every left-out slot's bit must be in SKIPMASK; the control, an idle walk, sets none.
The larger fix is in section 5 (the trigger kept for the next block).

**B3. VOICES 1 stays on the track after the machine is changed again.** *Read; no ColdFire emulator.*
`csrc/sampler/rec.c:1189-1196` sets VOICE SETUP's VOICES to 1 when FASCIA, LIGATURE or DIGIDRUM is picked,
and nothing puts it back. Pick FASCIA, then FM TONE, ORGAN, CONTOUR or a stock machine on the same track: the
track is one voice, chords play one note, and the only sign is in VOICE SETUP. A player trying machines one
after another in MACHINE SEL meets it in the first five minutes.
The gate step cannot see it: `scripts/emu_machine_sweep.py` writes VOICES back to DYN before every pick
(`voices(track, put=0)`), then checks "every other stays at DYN". The case that matters is the one it resets
away.
Fix: on a pick that leaves a `WR_ONE_VOICE` machine for one outside the mask, VOICES back to DYN if it is
still 1 (a count the player raised is theirs). The sweep: no reset between a one-voice machine and the next
pick; its control, the present code, fails.
Also unasked: a FASCIA sound loaded from the sound browser does not pass this commit and stays on DYN, so the
same machine is one voice or many depending on how it arrived. By design ("only when picked"); is it wanted?

**B4. The steal counts 64 left-out blocks anywhere in the note.** *Run for the count; read for what clears it.*
`guard.py:84` (`STEAL_AT`) says "about 43 ms". The strikes are cleared only by the voice's own trigger
(`fascia/program.py:3591-3599`), never by a block that ran. A held note left out once in every 64 blocks
(1.6 % of them) is stolen 2.7 s in; a drone held for a minute is stolen by 64 single dropped blocks. That is
the owner's report again ("cut a SILT line out for good"), later in the note. Two ways, for the build session
to choose: clear the strikes when the voice has run for some blocks (64 in a row then means what the comment
says), or halve them every N rendered blocks.
With it, **one for the owner's ear**: until v0.31 a voice was zeroed for one block and then stolen. Now it can
be zeroed for up to 63 separate blocks in one note, each a hard edge with no fade (`guard.py:663`). The
docstring at `:377-380` already calls this "clicks" and "a crunchy flicker". On the unit it may sound worse
than a clean steal on some patches. Not something the emulator can judge.

**C1. This release's guard changes have almost no case that can fail.** *Read.*
- No runner case runs more than 48 blocks, so **nothing in the gate reaches a steal any more**: the rest
  word, `stolen_check`, the next note waking the slot are now untested code on every machine.
- `AUDIBLE_COST` has no case at all (`grep` finds it and SKIPMASK in no script).
- `mixcut` has no run in which it fails (the tree before `b6de70a` is its control: CONTOUR silent to the end).
- `EASE_AT` rests on one case's two numbers (0.96, 0.56) in a commit message; `fstress` did not change, so
  no check holds the frame's end under a figure for it.

**C2. A slot that is never stolen is still eased without end.** *Read.* `guard.py:613-615`: with no strikes
kept (CONTACT's own call, `fascia/program.py:3933`) GSTRK is 0 and the cost is eased on every left-out block,
down to the floor, which here is `IDLE_FLOOR`. That is the fault `decd41a` describes (let in on a guess near
nothing, the frame run to 0.96), left open for the one machine that is never stolen. THRU is cheap, so nothing
today; it matters the day CONTACT's body costs something (phase 1).

**C3. A GUARD chosen in v0.30 is forgotten once.** *Read.* `csrc/jump/jump.c:135`: a sector without bit 3
gives LOOSE, so a player who chose OFF in v0.30 is on LOOSE after the update, with no sign. The comment gives
the reason (v0.30 wrote SAFE on any DIRECT JUMP change). One line in the announcement would cover it.
`:147-148`: every write sets bit 3, so a DIRECT JUMP change records the current GUARD as "chosen".

**C4. The gate's skipped steps leave no trace.** *Read (the gate's whole diff).* `scripts/ship_gate.py`, `_mnm_offered()`: two step bodies now run only while MACHINE SEL offers a
Monomachine machine. Right for RIFT, but the record should say "not run: no Monomachine machine offered"
rather than nothing, so a list that loses them by accident is seen. Nothing else read as loosened.

**C5. CONTACT's GAIN text.** *Read.* `csrc/sampler/fmt.c:753`: 0 dB is written with a leading space (" 0.0");
the comment says "0.0". Whether five characters ("+12.0", "-36.8") fit the cell was not seen: no screen.

Read and found sound, no finding: the cost stamps on CONTACT's own call (`guard.py:393-398`, `:411-416`,
`:452-459`: masked, clamped 0..COST_MASK, the stamp kept by the easing); `skipped()`'s I5 set again after the
strikes and before GFLAGC is read; the settings sector (the check covers the flags word, an older build reads
bit 0 only, a bad sector leaves the default); `smp_machine_commit`'s new block (after stock's commit, only
when the type changed and took, the UI root checked); the page's early return in RIFT (`page.c:795`: every
kind RIFT lists has a page above it; a gone kind opens as FM Tone per `docs/rift.md:72`, not checked on the
emulator); `fmt.c`'s PERC and Monomachine paths behind `WR_RIFT`; CONTACT's fresh state (magic, cleared on a
machine change at `program.py:3831`), one voice a track (OWN), its own track x 0; `slide.c`'s table; LG_DAMP's
fall-through; the settings step's cases (`scripts/emu_settings.py`: each mode chosen and kept, v0.30's SAFE
and OFF without bit 3, a mode that is none, a bad check word; nothing dropped from before); the gate's diff
(two steps added to the SHARC runner, CONTACT's ColdFire step and its logo, the sweep's VOICES; nothing
loosened but C4); the unit tests (99 passed, 7 skipped for a missing image).

## 3. Time and memory

No cycle count (no SHARC emulator); the ledger's row says so. *Measured* by building this tree on the stock
image:

| | v0.30 review (`0dc29eb`) | v0.32 (`decd41a`) |
|---|---|---|
| 2 MiB image, bytes to spare | 1,200 | **3,220** (2,093,932) |
| DSP upload, bytes to spare (of 1,048,575) | 5,013 | **1,967** (1,046,608 unpacked) |
| our DSP code as assembled, v0.30 as tagged to now | 188,258 | 190,274 (fascia +1,948, smp +68) |
| the ColdFire's C chunk, v0.30 as tagged to now | 218,924 | 211,964 |

- The image got room back (the dead PERC and Monomachine tables out). Good.
- **The DSP upload is the limit now: 1,967 bytes.** CONTACT phase 0 is about 310 instructions of pass-through
  and the guard's additions took the rest. CONTACT's body does not fit; the room pass (SILT and LIGATURE's
  unrolled loops) has to land first, as planned.
- This tree's file: sha256 84989e76ee6541ec756473e339fe73105b902a4e4a84cc433a021e4ef41d13fe, preflight 21/21,
  not gated. If the build session's differs, one of the two trees is not `decd41a`.
- The build session's figures (fstress B 0.96 to 0.56, CONTACT's cost) were not measured again.

## 4. What nobody asked

**The subsystem: the guard and the voice budget**, the first in the charter's list. The bench could not be
read from this session, so it was not chosen by the feedback reports; the owner's own words in this release's
commits point at it anyway. **Next in turn: the sampler's pages, lists and naming.** Read whole:
`perc/guard.py` and the walk's use of it in `fascia/program.py`. Not played: no emulator.

*Does stock already have this, and is ours weaker?* Stock has one budget: the voice allocator (VOICES, DYN,
the oldest voice stolen with a fade). We have two that do not know of each other: stock's allocator hands out
slots, then our guard silences some of them. v0.32's VOICES 1 is the first use of stock's. Stock's steal fades
and never loses a new note; ours zeroes a block with no fade and loses the new note (B2). So yes, weaker on
both counts. The question for the plan: how much of the guard's work could a per-machine voice count in
stock's allocator do before a note is ever triggered?

*Is each limit measured or assumed?*

| limit | value | measured or assumed | when it is wrong in the safe direction |
|---|---|---|---|
| a trigger block's least cost, FLOOR | 60,000 | assumed. FASCIA's strike was measured at 112,800 (v0.27), so for it the floor is under; SILT (15,400 to 35,700) and LIGATURE (39,400) are held to it too. LIGHT_FLOOR 36,000 is measured (26,641 / 25,400 / 28,125) | a new SILT or LIGATURE note lost with 20,000 to 44,000 cycles free (less on LOOSE) |
| IDLE_FLOOR | 12,000 | assumed; an idle slot measured 1,000 to 3,000 | sixteen idle slots are each tested against 4 to 12 times their cost |
| growth, last cost x 1.25 | | from one report (FASCIA crackles, v0.23) | |
| the limit: 0.6 of the frame, less the stock's tail, less an eighth | | the tail measured on the unit each frame; **held at its peak and eased by 1/4096 a frame** (`guard.py:173-178`) | one heavy stock moment lowers the limit for seconds after it has passed (2.7 s to fall to 37 %) |
| LOOSE: three quarters of the expected cost | | chosen | |
| AUDIBLE_COST | 8,000 | assumed ("well over") | B2 |
| STEAL_AT | 64 | chosen | B4 |
| EASE_AT | 2 | from one runner case | C1 |

*How often does it trigger when it need not?* **Nobody has the number, and the charter asks for it.** The DSP
counts SKIPS but not "left out with time free". It can be had in the runner without new DSP code: for every
left-out voice in the stress steps, compare the frame's end that block (OURS_END) plus that voice's next
measured cost against the limit. Proposed as a number in `fstress`, `dstress`, `mixcut`: voices left out that
would have fitted. Until then the guard's fairness is unknown, and the default went from SAFE to LOOSE on the
owner's ear alone.

*The first five minutes.* Pick FASCIA: one voice, a chord plays one note, nothing on the page says VOICES is
1 (the manual does). Go on to another machine: still one voice (B3). Pick CONTACT: two pages, sixteen
controls, thirteen of them "--". It is a pass-through sold as "the FX machine"; the announcement should say
phase 0 does nothing but route and level, or testers will report it as broken.

*What can never be seen.* B2. And a steal itself: after strike 64 the voice is silent to the end of its note
and the mark goes out, since a resting slot is cheap. The player sees CPU stop and hears the note gone.

*What was never tested because its author wrote the test.* C1, B3's sweep, B1's garbage case.

*Is there a simpler way?* One: **keep the trigger of a voice that was left out, for the next block.** In
`skipped()`, a slot whose trigger bit is set this block sets a bit in a "missed" word; `read_note` on each
machine ORs it in and clears it. The note then starts 0.67 ms late for each block it waits, in place of never.
That turns "notes left out" (the owner's report behind the LOOSE default) into a delay nobody hears, and makes
B2's mark a question of taste. The note and velocity words must still hold on the later block (the header
keeps them; to be checked for a trig whose note changes the block after). Proposed, two to three hours with
its runner case; not written here (it changes `fascia.asm` and this session cannot assemble or run it).

*The users' reports.* The bench's `feedback/LATEST.md` could not be read (no access from this session), so the
list below is only what the owner's quotes in this release's commits give, and **the charter's "each with a
cause" is not met for the testers' reports**:

| complaint | cause named in the source | state |
|---|---|---|
| SAFE leaves out far too many notes | the guard's test on a trigger block; the note is then lost, not delayed (B2, the proposal above) | default changed to LOOSE; the cause stands |
| CPU shows constantly, even on LOOSE | idle slots left out and flagged | fixed by AUDIBLE_COST, with B2 as its price |
| FASCIA cut a SILT line out for good | the steal at the second strike | 64 now; B4 |
| CONTOUR's FDBK past 2 cuts out every RIFT voice | named as the same steal; `mixcut` shows it only with the clock moved at three times the instructions | **not explained**: no figure shows FDBK raising CONTOUR's cost that far on the unit, and "all audio" going is also what a non-finite block does. CONTOUR's cost against FDBK on `rcost` would settle it |

## 5. Optimizations

**Done: none.** Each needs its cost on the unit's model before and after, and its proof on the runner; this
session had neither.

**Proposed** (none changes a sound):

1. The sanitizer's range to CONTACT (B1): no cost. Before this gate.
2. The CPU mark on a trigger block (B2): about six instructions a left-out voice. Before this gate.
3. The trigger kept for the next block (section 4): two to three hours. Next release.
4. DSP room: 1,967 bytes left. The room pass before any new DSP code.
5. Still standing: SMEAR's fades kept until they run (v0.30 review); the reverb's line addresses (v0.28).

## 6. For the build session

- `src/dnfw/fascia/program.py:3695`: `26` to the largest FASCIA type (B1). `step_contact`'s garbage case: a
  positive control, and find out why it passes today.
- `src/dnfw/perc/guard.py:644-649`: the trigger bit beside the cost (B2), with a runner case and its control.
- `csrc/sampler/rec.c:1189`: VOICES back to DYN when leaving a one-voice machine (B3);
  `scripts/emu_machine_sweep.py`: no reset between a one-voice machine and the next pick.
- `guard.py:84` and `fascia/program.py:3591`: strikes in a row, or eased (B4); the comment either way.
- A runner case of 70 blocks or more that reaches a steal and the note after it (C1); `mixcut`'s control.
- `fascia/program.py:3933`: CONTACT's easing bounded before phase 1 (C2).
- The announcement: a GUARD set in v0.30 goes to LOOSE once (C3); CONTACT phase 0 is a pass-through.
- `ship_gate.py`: the skipped Monomachine steps recorded as not run (C4).
- `fmt.c:753`: the space before "0.0" (C5).
- `csrc/sampler/rec.c:1188` (new in this release), `src/dnfw/perc/guard.py:56` and
  `src/dnfw/fascia/program.py:3741`: comments that name a person. The v0.29 review's cleaning missed the two
  older ones.
- `rc/v0.32` branches from `01e7a03` and does not have `main`'s seven later commits (`docs/QA.md`, the
  ledger, `releases/v0.25` to `v0.30`, the review's section of `CLAUDE.md`): to be merged, not overwritten.

## 7. Not checked

- **The bench's feedback reports**: the repository could not be added or cloned from this session.
- Anything that needs the SHARC or ColdFire emulator: every gate and runner step, cycle counts, the ledger's
  time row, the screens (CONTACT's pages and logo, DAMP's icon, the CPU mark), the settings step, the sweep.
- B1's loop of two FX tracks through the stock filter and amp: computed from the model's gain only.
- B3 on the emulator; whether stock's setter at `0x40029094` does anything else when called from the commit.
- The manual and quick guide generators, the site, `scripts/gen_logos.py`.
- How any of it sounds. B4's clicks are for the owner's ear.
