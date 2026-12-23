# Release review: v0.62-t13 (`rc/v0.62-t13`, `7349647b`)

Reviewer's pass of 2026-12-23, before the gate. Advisory: the build session decides every item.

**How it was done: by reading only.** This session has neither the stock firmware, the emulators, selas nor the
bench (the bench repository was not given to this run; the users' reports were read from QA's assessment of
2026-12-22, referred to by id). The unit tests do not collect here (they need the files beside the repo). So no
cycle, level or count below is this review's measurement: every figure is quoted from the tree with its place, except
the object bytes in "Time and memory", which were counted from `sharc_code.json`.

The last reviewed tree is v0.61 (`35898c9c`); no 0.62 test build was reviewed. This pass read the changes since
0.62-t10 (`f2c41c92`, the last published test build) most closely, the last day's above all.

## Headline

Nothing read could harm a unit. **The last commit puts SILT 1 back on a count that compares two guard rules, not two
engines (B1), and the manual and quick page in this tree still describe SILT 2 (B2).** Both can be settled before the
gate; B2 is two generator runs.

## Findings

### A (could harm a unit or lose data)

None found. Read for it: the DDR layout around SILT's and FASCIA 2's lines (`waverider/dsp.py:260-267`: SILT's span is
sized for SILT 2's larger stride, so SILT 1's 0xC000 a slot stays inside it and under `FSC2_LINES_DDR`); the link
tables' choice by the switch (`dsp.py:649`); SLCE's new arithmetic for a write outside a sample (B/C below: none);
`ship_gate.py`'s side-by-side change for a check dropped (none dropped; C3). Not read for it: FASCIA 2's and CYMBAL 2's
loudest output (the auditor's F113, F116 cover FASCIA 2; nothing read here bounds CYMBAL 2's level beyond its tests'
names), and the loader and recorder changes of t7 to t10.

### B (a player would meet it)

**B1. SILT 1 "loses fewer notes" because the guard asks it for less, not because it costs less.** Read:
`fascia/program.py:5979-5990`, `perc/guard.py:1628-1649`, `silt2/slot.py:31,84-94`.

- SILT 1's note-on floor is `LIGHT_FLOOR` = 30,000 (`fascia/program.py:150`), **halved for a kept strike** with its
  cost word cleared (`SKEPT_HALF`, `KEPT_CLEARS`: v0.59, the auditor's F48, F53).
- SILT 2's is 40,700 / 46,400 / 59,400 by its players (`silt2/slot.py:31`, "each measured x 1.15"), through its own
  `guard_floor`, **never halved and never cleared**: F48's rule was not carried to it.
- By the tree's own figures SILT 1 is the dearer engine: ringing 30,697 against SILT 2's 23,434 on the init sound
  (`docs/silt2/DESIGN.md`, the cycles table), and 26,116 before K on the bench panel (`docs/stability/engines-lean.md`),
  which is above its own 30,000 floor once the unit's 1.28 is applied.

So on the scoreboard's patterns the cheaper engine is refused more often by a stricter question, and the dearer one is
let in on an under-ask that its deadline then has to cut. The commit's counts (12 of 48 and 28 of 72 against 17 and 33)
are probably real and still do not say SILT 1 is the better engine for the frame. What they leave out: whether any
block ends past the line with SILT 1 in (the scoreboard gives that figure for every other trial), and how many of
SILT 1's notes are cut short by its deadline rather than refused.

Asked for, before this decision stands: the same two patterns with (a) SILT 2 under SILT 1's rule (floor 30,000,
kept half, cost cleared) and (b) SILT 1 under a measured x 1.15 floor; LOST, ticks and blocks past the line for each.
If (a) loses as few as SILT 1, the build can keep SILT 2 and what it fixed (B3). The row for the build as it ships is
not in `docs/stability/SCOREBOARD.md` either: it is only in the commit message.

**B2. The manual and the quick page describe SILT 2; the build plays SILT 1.** `site/rift-manual.html` and
`site/rift-quick.html` were generated while `SILT_V1` was False and the last commit did not regenerate them (it
touched five files, none under `site/`). A player reads "QUAL: the most players outside SOLO: ECO 1, NORMAL 2, DEEP 4"
and SILT 2's account of PART, TENS, MASS, COHE, VISC; the unit has SILT 1's 2, 4 or 8 filaments.
`gen_rift_manual.py:239` follows the switch, so a rerun cures the manual. **`gen_rift_quick.py:157` does not follow
it** ("ECO / NORMAL / DEEP (players; DSP cost)" whatever the switch says): it needs the same condition.

**B3. What comes back with SILT 1.** Each is the tree's own finding, written down when SILT 2 was built
(`docs/silt2/DESIGN.md:83-88`, `docs/stability/engines-lean.md:25`):

- FLUID clicks by itself (a new drip overwrites one still sounding);
- MORPH steps the loop's length at each fragment: a click;
- TREMO on FIBER at the start values is at -50 dB (the bow's attack is seven times a stroke);
- bowed SKIN is mostly an offset (0.56 of its level);
- a slot's first SILT note sounds 22 blocks after its strike, while its lines clear (SILT 2: 4.7 ms at most).

The commit message gives the owner's rule (fewer lost notes) as the reason. Nothing in the tree says he was shown this
list beside the two counts. It belongs in the build session's report to him and in the release post's known issues.

**B4. KICK and TOM at half rate (`junction/live.py:41`, HALF_LOW) went in outside the charter's likeness, and
unheard.** `docs/junction2-plan.md` 1c gives: level within 0.33 dB; the worst third-octave band 1.7 dB off at 90 % of
the draws and **6.3 dB at most** (a band 33 dB down). The charter's default is 3 dB on every band within 40 dB of the
loudest, and a change outside it is proposed to the owner, not made. Not recorded at all: the first partial's pitch,
attack and decay times, the negative control, and before/after renders for his ear. The old model is kept behind the
switch, as the backup rule asks. Two more things about it, both read, neither run:

- the rate is chosen at the hit from the knobs (`top <= HALF_TOP`, 1,000 Hz with DROP). A KICK whose tune sits near
  the line changes rate, top-band colour and strike cost (36,748 or 45,163 by rprof, same note) from one hit to the
  next when TUNE or DROP is locked or modulated across it. TUNE has been an LFO destination since t10;
- `EXPECT_CAP` under-asks a full-rate KICK on its first strike by design ("its own deadline cuts what does not fit").
  That is the same kind of under-ask as B1's, chosen knowingly here; it should have a scene that shows the cut is a
  fade and not a click (dcrush asks this of CYMBAL 2 only, by its commit).

**B5. The tree that ships was first put together in its last commit.** SILT 1 beside FASCIA 2, slim STRATA, CYMBAL 2
and half-rate KICK exists from `7349647b` on, made 40 minutes after the commit before it. The runner's SILT scenes carry
thresholds per switch (`sharc_waverider_m5.py:7597, 9647, 12143-12144`: within 3 or 4, a third or a fifth, 0.70 or
0.745); SILT 1's values were set when its neighbours were FASCIA 1 and the old CYMBAL. The step-by-step rule asks every
step whose inputs changed to be run alone before the full gate; for this commit that is every SHARC part that walks
SILT (`silt`, `silt4`, `sstress`, `soak`, `lsoak`'s model check, `dstress`, the memory map against the footprint that
t12 widened for SILT 2). If those were run on `7349647b`, say so in `TAKEN`; if not, they are owed before the gate.

**B6. Lost notes remain the thing every player meets.** By the tree's own count the build as it ships loses 12 of 48
strikes on 8 RIFT tracks and 28 of 72 on 12. The cause is named (`SCOREBOARD.md`: the eight voices need about 106,600
cycles against 97,801 of room at ENTRY 150,000, and the guard's reserve of P/16), so this is not unexplained; it is
unfixed, and the release post has to say it in plain words, as the scoreboard's first line already orders.

### C (untidy, fragile, or weaker than it should be)

- **C1. SLCE's 64th slice and old projects** (`2d520271`): a saved SLCE or SLCE lock at 127 played slice 63 and now
  plays 64 (or the last, if fewer). Right from now on; it changes any pattern that used the knob's end. One line in the
  release post. In the same commit `smp_quant` (`csrc/sampler/fmt.c:488`) declares `int s` inside a function whose
  parameter is `u8 *s`: legal, and a trap for the next edit. The comment "frames < 2^25" (`sampler/program.py:1052`) is
  an assumption with no assert beside it (the product needs frames x 64 < 2^32).
- **C2. `outputs_apart` proves less than its test's name says** (`ship_gate.py`, `5b8356c9`): it compares three
  options (`--json`, `--png-dir`, `--out`). Two steps that write a default path, a snapshot or a +Drive image by a
  fixed name pass it. The gate already traces every file each step opens: after the side-by-side run, intersect the
  written sets of steps that overlapped in time and fail on any shared path. Until then `--emu-jobs 1` is the only
  order that has a history.
- **C3. Three gate steps were edited after failing on a build that was "right"** (`5c566c99` junction, `f8ee4fe2`
  siltinert, `104976bf` dstress). Each edit reads as a correction and each keeps a check that can fail; none was read
  here against a wrong build. siltinert's new reading (pages by their marker, values with SYN held) was written on
  SILT 2 and now gates SILT 1 for the first time.
- **C4. The version on RIFT SETTINGS** (`smp_page.c`, `b5f8138d`: "screen fit still to be checked"): "RIFT SETTINGS
  0.62-T13" is 22 characters centred on a 128-pixel line, and no later commit or gate step checks that it fits. The
  owner's rule is that nothing overflows or touches.
- **C5.** `docs/stability/SCOREBOARD.md` should hold a row per build as built (B1); `docs/silt2/DESIGN.md` should say
  at its top that SILT 2 is out of 0.62-t13 and why.

## Time and memory

Counted from `src/dnfw/waverider/sharc_code.json` (object bytes):

| tree | `fascia` | `smp` | all objects |
|---|---|---|---|
| v0.61 (`35898c9c`) | 161,488 | 25,070 | 218,648 |
| 0.62-t10 (`f2c41c92`) | 136,240 | 25,300 | 193,680 |
| 0.62-t13 with SILT 2 (`f8862cad`) | 122,740 | 25,308 | 180,188 |
| **0.62-t13 as it ships (`7349647b`)** | **121,706** | **25,308** | **179,154** |

39,494 bytes of objects fewer than v0.61. No cycle was measured by this review; the ledger row says so.

## What nobody asked

**Subsystem taken: SILT as it ships, under the guard**, because the release's last decision turns on it. Next in
turn: the sampler's pages, lists and naming.

- *Is every limit measured or assumed?* SILT 1's floor is FASCIA 1's light floor, borrowed in v0.59 and not measured
  on SILT; it sits under SILT 1's own ringing cost (B1). SILT 2's floors are measured. The under-ask is what the
  scoreboard rewards, so the scoreboard needs a second column that punishes it: blocks past the line and notes cut by
  their own deadline, per build.
- *What does a player meet in the first five minutes?* The first note on a SILT track 22 blocks late; a FLUID that
  clicks; a manual that describes another engine (B2, B3).
- *What can never be seen?* Whether a SILT note was refused, cut by its deadline or played is not told apart on any
  screen read here (not checked on the FUNC line: no emulator).
- *What was never tested because its author wrote the test?* The count that decided SILT 1. It was made, read and acted
  on inside one hour by one session, with no negative control (a build known to be worse that the count ranks worse).
- *Is there a simpler way?* Give SILT 2 the kept-strike rule SILT 1 has (one call: `G.kept_floor` in
  `silt2/slot.guard_floor`'s place for a kept strike) and count again, before shipping the engine with four known
  clicks and offsets.

**The users' reports and their causes** (ids only; from QA's assessment of 2026-12-22, the bench itself not read):

| id | what | cause |
|---|---|---|
| Q-R-13, Q-R-19, Q-R-21 | fades and dropped voices with the guard on | named: the sum does not fit the frame (`SCOREBOARD.md`); unfixed (B6) |
| Q-R-33 | FASCIA silent on LEAN | named and fixed in t6/t7 (the L2 table copy; the DSP's build identity) |
| Q-R-34, Q-R-35 | controls that do nothing | taken ("--"); SILT's marks now follow SILT 1 again |
| Q-R-38 | TUNE differs by machine | taken in t10. Not checked here: what a patch saved before t10 plays now |
| Q-R-39 | the version cannot be found | taken (the RIFT SETTINGS label); its fit unchecked (C4) |
| Q-R-40 | flashing sat on "preparing" for five minutes | **unexplained**: no cause recorded in this tree. Grade B by the charter |
| Q-R-41 | CONTOUR's RATIO name | taken in t12 |

## Optimizations

None made: no bench. Proposed: B1's trial (a) is also the cheapest saving on offer, since SILT 2 rings about a quarter
cheaper than SILT 1 by the tree's figures. Size: one runner session of two patterns, four builds.

## For the build session

1. Regenerate `site/rift-manual.html`; make `gen_rift_quick.py:157` follow `SILT_V1`; regenerate the quick page (B2).
2. B1's two trials, with blocks past the line; the build's row into `SCOREBOARD.md` (C5).
3. B3's list to the owner and into the release post's known issues; C1's line too.
4. B4: the missing likeness figures (pitch, attack, decay, negative control) and KICK and TOM renders, half and full
   rate, for the owner; a scene for a full-rate KICK's first strike under `EXPECT_CAP`.
5. B5: say in `TAKEN-v0.62-t13.md` which SHARC parts were run on `7349647b`.
6. C2: the traced-writes check for side-by-side steps. C4: a screen-fit check of the label in `emu_settings`.
7. Q-R-40: one line of cause, or "unexplained", in the bench's TAKEN.

## Not checked

Everything that needs a run: every cycle count, the scoreboard, the likeness figures, the screens, the gate's steps,
the unit tests (they do not collect without the files beside the repo). The bench's `feedback/LATEST.md` and its TAKEN
files (repository not given to this run). The 0.62-t1 to t10 changes line by line (the loader's `LINK_SAVE_SKIP`, the
DSP identity, the recorder's names, FASCIA 2's and slim STRATA's programs): read by their commit messages only, and
they were covered by the Stability Auditor's reports 37 to 61, which this review did not repeat. FASCIA 1 patches
opening on FASCIA 2. CYMBAL 2's sound.
