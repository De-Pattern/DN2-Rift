# Review of v0.44 (track routing: ROUTE AUDIO TO, after kittito's fork; on v0.43's reviewed tree)

`rc/v0.44` at `29aa89d4`, against the last released tag `v0.42`. v0.43 (JUNCTION, SPALL's Q) is not on `builds`
and was reviewed on `qa/v0.43`; its items are in `docs/qa/TAKEN-v0.43.md`. So this pass read what v0.43's did
not: `3ca34f17..29aa89d4`, the routing (34 files). No message came with the firing; `rc/v0.44` is the newest
`rc/*` with no review.

**How it was done.** By reading, plus three things run here: `test_route_layout` and `test_route_program`
(14 pass; the two CONTACT / CHORUS bit-exact tests need the Machinedrum file, which this session does not
have), the screen's layout solver compiled natively (the FULL numbers), and the zero routine in the model's run
mode (step counts). **No emulator, no SHARC runner, no bench repository**: this scheduled run was given
`DN2-Rift` only, so `DN2-Rift-bench` (the users' reports, the pinned emulators) could not be read. Every
number below says how it was got; cycles on the unit's cost model were not measured at all.

## 1. Headline

Nothing found that could harm a unit or lose data. The routing's DSP part is careful (every register saved,
the record checked every block, two controls in the runner). What a player will meet is on the screen: **it
accepts and draws routes that do nothing** (to a track with no FX machine, or to an FX track not yet
triggered) with no sign (R-B1). One thing for the owner to know before he turns it up: **an FX machine's SRC
knob can close a loop the screen's LOOP check never sees**, and CONTACT's gain reaches x 5.06 (R-B2: read, not
run). The routes' storage on the +Drive has no test at all (R-B3).

## 2. Findings

### R-B1 (B, read). The screen takes routes that do nothing, and shows them like the ones that work

`route.c` came from a fork where every track could take a route. In RIFT only a track playing CONTACT or
CHORUS does, and only once its voice has run (`route/program.py` `zero`: `m[s] & (SINK | PREV)`;
`docs/routing.md`: "a route to a track that is not playing an FX machine changes nothing", "the FX track has
to have been triggered once"). The screen knows none of this: `toggle_` (`route.c:214`) takes 1 > 2 with FM
Tone on track 2, the bus is drawn, the [TRIG] lights, the title says ROUTE 1 TO 2, and nothing is heard to
change. The first five minutes:

- a player routes a track to a non-FX track: no change, no sign;
- he routes it to a CHORUS track after power-on or a project load: dry until that track's first trig, then it
  jumps to the effect (a level and tone step in the middle of playing);
- the FX track's machine is changed later: the route stays drawn and lit, and does nothing again.

The ColdFire knows each track's machine. Cheapest: draw the boxes of FX tracks differently (filled corner, a
dot, anything) so the picture says where a route can land; or say `NO FX` for a second, as MAX 5 and LOOP do,
and still take the route. The manual says it; the screen should.
`route.c:1-20`'s header still describes the fork's DSP ("the source is then heard only through its targets",
`dnfw.mfx2.program`, the order): wrong for RIFT, and the next reader will believe it.

### R-B2 (B, read, then run in CONTACT's model: second commit). SRC closes a loop the LOOP check cannot see

`reaches()` (`route.c:85`) walks `ro_mask` only. An FX machine also has SRC, which can name a track
(`contact/live.py:57`: only its **own** track is x 0). So: track 1 CONTACT with SRC = TRK 2; track 2 CHORUS or
CONTACT; route 1 > 2 (accepted: no route leads back). Track 2 adds track 1's block, track 1 reads track 2's
block, one block each way. `live.level`: GAIN 96 LEV 100 is x 1.00, GAIN 127 LEV 127 is **x 5.06**, GAIN 110
LEV 127 x 2.37. With both above unity the loop grows every 1.3 ms until the non-finite wipe. Two FX tracks
naming each other in SRC looks possible before v0.44 too (not checked on v0.42); routing makes the shape one
a player builds on purpose (an FX chain) and SRC is a knob, lockable, so the screen cannot refuse it at
toggle time. It is not harm to the unit; it is a full-scale burst into monitors.

**Run in the model (second commit).** Two `contact.live.block`s: track 1 with SRC = TRK 2, track 2 with SRC = IN
(silent) and track 1 routed to it; one sample at -60 dBFS to start; each track's block taken as its FX output
times a fixed gain (the track's own amp and pan are not in the model: that gain is the assumption).

| both tracks' GAIN, LEV | level | track gain | full scale after | non-finite after |
|---|---|---|---|---|
| 96, 100 | x 1.00 | 1.0 | never (holds at -60 dBFS) | never |
| 100, 110 | x 1.32 | 1.0 | 25 blocks (17 ms) | 349 blocks |
| 110, 127 | x 2.37 | 1.0 | 8 blocks (5 ms) | 110 blocks |
| 127, 127 | x 5.06 | 1.0 | 4 blocks (3 ms) | 59 blocks |
| 127, 127 | x 5.06 | 0.5 | 7 blocks (5 ms) | 103 blocks |

So it holds: any setting with the loop's gain over one runs to full scale in milliseconds and stays there for
tens of blocks before the wipe. v0.42's `contact/live.py` has the same rule (only the FX track's own track is
x 0), so two FX tracks naming each other in SRC already loop without any route; routing adds a second way in
and makes chains of FX tracks the normal use. The DSP side is where it can be closed: `fx_side` could leave out a routed
source whose own SRC names this track (one compare a source), or the FX sum could be clamped.

### R-B3 (B, read). The routes on the +Drive: written by new code, tested by nothing

`tune.c` now writes `'R' 'T'` and 16 masks at bytes 256..289 of each project's tuning record (`store`,
`load`, `is_default`, `reset`). `RO_AT`, `ro_load` and `tn_touch` appear in no test and no script: the
`tunerec` step and `test_tunings.py` do not know them, and `emu_route_screen.py` checks the routes over NO and
YES only (RAM). Never exercised: a route made, the 2 s settle, the sector written; power off and on, the routes
back and the DSP's record sent; a project with routes left for one without (the record emptied on the DSP); a
v0.42 record with no `RT` (none); SAVE AS carrying them.

Read and found right: the static assert keeps 256..289 between the user tunings and the check; `load(p, 0)`
returns before the routes are touched (SAVE AS and NEW do not pull in another slot's routes); `reset()` empties
them before every load; `valid()` drops a self route, a sixth target and a loop from a record. But this is
saved data, and "read and found right" by a reviewer is what the charter says is not enough. Proposed: one
part in `tunerec` (make 1 > 2 through `ro_load` or the keys, run the clock past 3,000 ticks, read the sector:
`RT` and the mask; cold boot on that drive image: `ro_mask` and a record with the mask in `ro_words`; control:
the same sector with `RT` cleared and the sum redone loads none).

Also the player's side, unsaid anywhere: **the routes are written 2 s after a change, without SAVE PROJECT**,
as tunings are. A player who tries routes on a saved project and reloads it gets his sounds back and the new
routes kept. Either the manual says so, or the routes ride the project's save.

### R-C1 (C, read). The empty record is sent three times and never again

`link.c:68`: the half-second resend runs `&& !ro_none()`. After the last route is taken away the DSP gets
three packets; if it takes none of them (its sum check drops a damaged packet; `link.c:41` itself says "one
may be lost") it keeps the old routes for good: a track silent or still through the effect with an empty
screen, until some route is toggled. Dropping `&& !ro_none()` costs one packet in 750 periods and closes it,
and also overwrites a record left in DDR by anything else.

### R-C2 (C; steps counted in the model's run mode, not cycles). wr_rz inverts the whole route table every block, on every unit

`zero()` runs at stock's routing every block whether or not a route exists. Steps of the program in run mode
(`Prog.steps`, the save and restore's 44 loads and stores not counted):

| record | steps a block |
|---|---|
| none valid (never the case after power-on: `reset()` sends an empty one) | 163 |
| valid, no route (**every player, always**) | 545 |
| one route, its FX running | 1,516 |
| fifteen tracks into one FX track | 8,222 |

Plus `fx_side`'s add in the FX voice (32 samples a routed track). The record changes only when a key is
pressed. See optimization O1. Whether 545 steps matter is for the runner's `rcost` to say; they are in stock's
tail, which the guard measures (TAIL), so nothing is assumed there.

### R-C3 (C, read). What the runner's `route` part does not reach

One shape: CONTACT on track 1, track 2 into it, voice v playing track v. Not in the runner (the model's unit
test has some): CHORUS as the target on the DSP itself; two sources into one target; a target that stops (PREV:
the lanes must come back on the second block, not the first and not never); a voice whose track is not its
index; a route to a non-FX track on the DSP (lanes kept). "A target that stops" is the one worth a case: it is
the only state in the routine that carries over a block, and its control is the same run with the FX track
still playing.

### R-C4 (C, read). Leftovers from the fork

- The record's order (words 9..12) and stop count (13) are built every time (`build()`, about 800 steps on the
  ColdFire) and read by nothing on RIFT's DSP. `ro_busy`, `ro_stops`, `ro_pat_redraws`, `watch_pat` and the
  `pat` branch of `ro_watch` guard a per-pattern follow that was not ported. Kept for parity with the fork, or
  cut: the build session's call; if kept, one line in `route.c` saying they are unread.
- `dsp.py:302` says D_NAMES is 46 words; it is 47 (the check uses `data_end`, so nothing is wrong).
- Nothing asserts that the record's place (pool + 0xF40, 60 bytes) is clear of the command block (0xF00 + 24)
  and under DATA_OFFSET (0x1000). It is today. One assert in `route/program.py` beside RECORD_OFFSET.

### R-C5 (C, read). Said nowhere

- **Overbridge**: the per-track block (TRK_BUF) is untouched by design, so a routed track's Overbridge output
  stays dry and whole while the main mix has it only through the effect. A player multitracking gets both.
- A routed track still feeds delay, reverb and chorus sends dry (documented, `routing.md:13`): with the
  reverb send up, "heard through that effect, not on its own" is not what he hears.
- Each hop is one block late (32 samples). Nothing to fix; worth one line.

### Read and found sound

- **wr_rz's entry and exit** (`route/program.py:238`): PUSH STS, PEYEN off with its NOP, R0..R15, I1, I4, M6,
  L1, L4 saved to its own words and restored, the replaced `MODIFY(I7, -16)` replayed, back to the second
  instruction. `section7` refuses a stock image whose site is not that instruction. Its words are loaded as
  zeros (SINK, PREV, SRC start clean).
- **The record cannot be read half written**: the receiver copies a packet's `count` words in the block's own
  code (`sampler/program.py:2742`), and only 15, not the packet's 124.
- **Power-on**: `reset()` builds an empty record (`ro_gen` 1), so whatever DDR held at +0xF40 is replaced once
  the link runs. `smp_tdm` copies from the half `build()` is not writing.
- **The guard**: CONTACT and CHORUS are walked first (`perc/program.py:307`), so a target left out two blocks
  running (which would let the dry track through) needs the frame already over at its first voice. The routed
  add is inside the FX voice's measured cost.
- **The hooks**: both ColdFire sites and the four vtable slots are written against stock's bytes; five guards
  on what the menu hook relies on. `ro_view` is cleared when a plain TRACK LAYERING is made at its address, and
  `ro_watch` asks the screen's list before it touches it.
- **The gate**: the two unit files in TESTS, `("route",)` in the SHARC groups, the screen in `machines` with
  its command in that step's reuse inputs. Nothing widened. The runner part has two controls that fail the
  routed checks (no record, a bad sum).
- **FULL** (the picture has no lane), measured with the solver compiled natively: fan-in of all fifteen other
  tracks to any one track, 0 refused; every other track to one of 2, 3 or 4 targets, 0 of 15,600 routes
  refused; random legal routes: 0 of 400 sessions met FULL at 4 routes, 18 at 8, 153 at 12. For buses into a
  few FX tracks it does not trigger. It is a limit of the drawing, not of the audio.

## 3. Time and memory

No ledger row: no runner here, and the charter allows no number that was not measured. `route.asm` is 1,070 B
of code and 188 B of words in L2 (from `sharc_code.json` and `D_NAMES`), in mverb's room; the ColdFire's part
was not sized. The row is the gate's `rcost` to fill, with a **wr_rz, no route** column: it is on every block
of every unit from v0.44 on.

## 4. What nobody asked

**The subsystem: routing, whole, from the player's seat** (new, and no review has read it). **LIGATURE stays
next in turn**, with SILT's unread remainder, as v0.43's review left it.

- **Does stock have this, and is ours weaker?** Stock has no track-to-track routing; the screen is TRACK
  LAYERING's own view with its draw, keys and lights replaced, which is the right way round. Weaker than
  stock's manners in one place: stock does not show a setting as active when it is not (R-B1).
- **Limits, measured or assumed?** MAX 5 is the owner's choice. FULL: measured above, does not bite in use.
  The half-second resend and "three times": assumed; no count of lost packets exists to say three is enough,
  which is why R-C1 asks for the resend to be unconditional rather than for a number.
- **The first five minutes**: R-B1 (a route that does nothing; dry until the FX track's first trig).
- **What can never be seen**: a route to a non-FX track; an FX track not yet triggered; a record the DSP
  refused (valid 0: no sign anywhere, and no counter comes back to the ColdFire); the DSP holding routes the
  screen no longer has (R-C1).
- **Never tested because its builder wrote the test**: the storage (R-B3); a target that stops (R-C3); SRC and
  a route together (R-B2).
- **A simpler way**: the ColdFire could send SRC (who feeds each track) beside the masks, or the DSP could keep
  what it worked out until the record's first and last words change (O1). One mechanism less: the order and the
  stop count (R-C4).
- **The users' reports**: **not read**. The bench was not given to this run, so no recurring complaint is named
  or explained here. That part of the charter is not done, and nothing above should be read as "the users
  report no trouble".

## 5. Optimizations

None done: nothing can be proved bit-exact without the runner.

**O1, proposed (about an hour with the runner).** In `zero()`: keep the record's word 0 and word 14 from the
last block that checked out; when both are unchanged, skip `check` and `routes` and keep `valid` and SRC, and
work `zmask` out from SRC and `SINK | PREV` (sixteen ANDs). Expected, in the model's steps: no route about 545
to about 30; one route about 1,516 to about 400 (the voices' walk and one wipe remain). The DSP stays its model
bit for bit (the model gets the same cache); nothing sounds different. A full check every N blocks keeps the
guard against a word going bad in DDR, if that is wanted.

## 6. For the build session

1. R-B1: FX tracks marked on the screen, or `NO FX`; `route.c`'s header rewritten for RIFT.
2. R-B2: confirmed in the model; close it on the DSP (a routed source whose SRC names this track left out, or
   the FX sum clamped), with the loop as the test and the open edge as its control. To the owner in your report.
3. R-B3: a routes part in `tunerec` with its control; the manual on the 2 s write.
4. R-C1: `link.c:68`, drop `&& !ro_none()`.
5. R-C3: the runner's "target stops" case.
6. R-C4: the assert on the record's place; the 46; the fork's leftovers named or cut.
7. R-C5: the manual's Overbridge and sends lines.
8. The ledger row with a wr_rz column.

## 7. Not checked

- Anything on the emulator or the runner: the screen was not seen, no pixel rule checked (overflow, touching),
  no cycles measured, the bit-exact claims not re-run.
- The two bit-exact unit tests (need the Machinedrum file).
- `d890302f` (v0.43's review taken) beyond its table in `TAKEN-v0.43.md`; the JUNCTION `gmode` change
  (`29aa89d4`) beyond its message.
- `route_layout.h`'s solver beyond running it (627 lines, the fork's own test passes here).
- The SRC loop on the DSP itself, and with the track's real amp and pan between the FX output and its block.
- The stock addresses in `route.c` and `ROUTE_SITES` against a disassembly (no stock image here).
- The manual's and the site's text, and the users' reports (no bench).

## Fired again with the build session's line

The task fired a second time, now with its line: v0.44 ROUTING, `rc/v0.44`, `29aa89d4`, last released tag
`v0.42` (v0.43 in its laptop gate at `cb5c160a`, v0.44 on top of it). That is the commit and the base this
report was written against, and `rc/v0.44` has not moved. One pass a release (the charter's budget): nothing
was read again and nothing above changes. Still open from this pass, for want of the bench and the runner: the
users' reports, the ledger row, and O1.

## Second pass, 2026-12-03: what `rc/v0.44` gained after the first (`29aa89d4..0a20290c`)

The task fired a third time, with no line. Every `rc/*` from v0.32 on has its report; the only one without is
`rc/v0.31`, released long ago (inside tag `v0.32`), so it was left. But `rc/v0.44` has moved four commits past
the commit this report read, and two of them are new work nobody reviewed: **JUNCTION's HAT METAL**
(`e59d9a91`) and **the sample machines' tables moved over the link, their voices waiting for READY**
(`e59d9a91`, `0a20290c`). v0.44 is not on `builds`. The reading taken: review that delta, as an addition to
this report (the charter's "no second pass" was kept for the same commit; this is not the same commit). If the
gate has already started, these go to v0.45.

**How it was done.** By reading, and by running JUNCTION's model and its DSP program in the run mode here
(the Machinedrum file was taken from the project's files for this session; nothing of it is committed).
`test_junction_program`: 14 pass (280 s). The scripts are in `docs/qa/v0.44-second/` (`cost.py`, `cases.py`,
`rest.py`; run with `PYTHONPATH=src`). **Every cost below is executed instructions in the run mode, not
cycles on the unit's cost model**: no SHARC runner, no emulator, no bench repository, no DT2 file in this run
(so nothing that builds the image, and none of the sampler's tests, was run).

### Headline

Nothing found that could harm a unit or lose data. METAL is its model bit for bit in every case tried,
including the ones the tests do not have (below). Two things a player would meet, both about time, neither
with a sign on the screen: **the guard still expects v0.43's HAT** (M-B1), and **a HAT voice now stays on
about nine times longer while its network, most of its cost, has long finished** (M-B2).

### M-B1 (B; measured, instructions). The guard's HAT expectation was not measured again

`junction/program.py:1272`: `EXPECT["HAT"] = 111_000`, and the comment above it is still v0.43's rprof (HAT
strike 79,908 x 1.213 x 8/7). `e59d9a91` did not touch it. METAL adds **5,985 instructions a block** (94 a
sample) to every HAT block:

| HAT, one voice | `29aa89d4` | `0a20290c` | |
|---|---|---|---|
| default, the strike block | 66,756 | 72,741 | +9.0 % |
| default, ringing | 45,500 | 51,500 | +13 % |
| heavy panel (`JN_PANEL`), the strike block | 76,983 | 82,968 | +7.8 % |
| heavy panel, ringing | 53,200 | 59,200 | +11 % |
| CYMBAL heavy, the strike block (METAL's copy and test only) | 97,503 | 97,870 | +0.4 % |

If cycles follow instructions, the strike is about 79,908 x 1.078 x 1.213 = 104,500 against 111,000: **6 %
over the strike where the rule the build session set is a seventh**. Not exceeded, but the margin is half
gone and the number is now assumed. To do: rprof on HAT's heavy panel with METL and WOSH at 127, EXPECT from
it (about 119,000 by the same arithmetic: an estimate, not a measurement), and the comment's numbers.
`test_the_guard_reads_the_type_as_the_voice_does` checks the type's mapping, not the value, so nothing fails.

### M-B2 (B; measured in the model). A HAT hit costs about ten times v0.43's, most of it on a network that is done

The voice rests when the output's peak is under the floor (`live.py`, `n > 4800 and peak < IDLE`). METAL's
decay now decides that, and the whole network is still worked out every block until it does:

| HAT (note 60, full velocity) rests after | `29aa89d4` | `0a20290c` |
|---|---|---|
| defaults | 0.10 s | **0.90 s** |
| OPEN 127 | 0.12 s | **3.05 s** |
| OPEN 127, DEC 127 | 0.26 s | **4.67 s** |

At the defaults: 75 blocks x 45,500 = 3.4 M instructions a hit before, 675 x 51,500 = 34.8 M now. A hat
track with a hit every 0.9 s or sooner never rests (before: it rested between eighths at 120). METAL itself
is about 6,000 of the 51,500; the other 45,000 is the network, inaudible after the first tenth of a second.
The player sees none of this except as CPU and as voices the guard leaves out elsewhere. Proposal O2 below.
Also: `test_a_voice_rests_once_its_tail_is_under_the_floor` allows the default HAT 1.0 s; it now takes 0.90.

### M-C1 (C; arithmetic from `live.py`, the top case run). METAL's oscillators above half the sample rate

`live.py`: the phase wraps once a sample (`if ph >= 1: ph -= 1`) and the increment is 400 Hz x ratio x
2^((TUNE - 64 + note - 60) / 12) / 48,000, with no limit. Past 0.5 the square folds; past 1.0 the phase grows
without end and the oscillator sits at -1 (a constant the high-pass removes: silent). Reached at DISS 0 from
TUNE 104 (note 60), at DISS 64 from TUNE 119, and from a keyboard at TUNE 64, DISS 0 from note 100. The DSP
does the same as the model (TUNE 127 at notes 60 and 96: no mismatch, bounded, peak 0.82 and 0.66), so this is
the sound, not a fault: the metal thins to its noise at the top of TUNE with no sign. Cheapest: hold each
`minc` under 0.5 at the hit (one compare an oscillator at the trig, nothing a sample).

### M-C2 (C, read). METAL's L1 place is inside the area the file still gives GRAN, and nothing asserts it

`dsp.py:343`: `JUNCTION_METAL_L1 = 0x2E5000`, "after GRAN's former state". By the same file,
`GRAN_STATE_DM` is 0x2E4B00 and 16 x 128 B end at 0x2E5300: the 26 words (to 0x2E5068) are **inside** it, not
after. GRAN is retired and not built, so nothing reads them today. But `test_waverider_dsp.py:245` still
accounts that area to GRAN, and no test knows METAL's words exist ("v0.45's a2f state" names nothing in
`dsp.py`). Wanted: the comment put right, and an assert that `JUNCTION_METAL_L1 + 4 * MET_WORDS` is under
`MNM_RENDER_DM` and over SHFT's state, beside line 245.

### T-C1 (C, read). The sample voices' wait for READY: a new branch on every sample track, run by nothing

`sampler/program.py:3441`: until READY's magic the voice's block is zeroed and the voice left off. The runner
pokes READY before it starts (`sharc_waverider_m5.py:170`), `sampler/live.py` has no such state, and no test
in `test/` clears it: the taken branch runs on every unit at every power-on and nowhere else. It reads
right (`zero_block` loads what it needs itself, as the `mute` branch does). Wanted as a runner case: READY
cleared, a sample voice triggered: zeros and the voice off; READY set, the next trig plays; its negative
control the same case with the check left out (the voice reads a table of zeros).

### T-C2 (C; sizes computed, the wait not measured). The tables' wait grew by 58 % and now holds the sample machines

The 97 ms was measured on v0.42's build (`TAKEN-v0.43.md` B3), and J-C2 was deferred because JUNCTION's bytes
were "the same order" as VESSEL's. The link's tables are now **84,288 B against 53,440 B at `29aa89d4`**
(PERC's room starts at +0x12000, and the gap is sent too). If the wait follows the bytes it is about 150 ms
(an estimate). And until v0.43 a sample track played whatever the link did; now it is silent until READY.
`probe_tables_wait.py` on this build before the Known line is repeated. Cheaper bytes: PERC's and the reader's
tables straight after JUNCTION's (+0xD0B8) in place of +0x12000 would send about 20 KB less; the comment says
the gap is for the PERC and Monomachine models' tests, which never run on a unit.

### T-C3 (C, read). The tables' fit is checked against the wrong end

`dsp.py` `link_tables` raises at `TABLE_ROOM - 512` (512 KB) and `test_rift_link_tables` checks
`LINK_READY_DDR`, but the WIRE area starts 256 KB in (`sampler/machines.py:174`, `WIRE_AREA = TABLE_AREA +
(256 << 10)`). 172 KB to spare today; the check should name `WIRE_AREA`.

### Read or run and found sound

- METAL against its model in the run mode, no mismatch (`cases.py`): two HATs at once on slots 0 and 1 and on
  3 and 15 with different panels (the L1 words go in and out with the right voice); a HAT beside a KICK; a HAT
  then a KICK on one slot (`mon` cleared at the hit); TYPE turned to KICK while the hat sounds; a KICK then a
  HAT; METL and WOSH at 0 and 127, DISS 0, 63 and 127, OPEN and DEC at 0 and 127, TUNE 0 at note 24. All
  bounded (peak 0.31 to 0.88).
- The fresh voice zeroes METAL's words with the voice's and seeds its noise in the L2 home; `4 * (230 + 26)`
  words fit the stride (asserted).
- `link.c` R-C1 as taken; `route.c` NO FX (`is_fx` reads the kit only after checking its pointer);
  `route/program.py`'s assert on the record's place.
- For the owner's ear, not a finding: a HAT with METL and WOSH at 0 peaks at 0.31, 5 dB under v0.43's hat
  (the network's share is 0.55 whatever the metal's level).

### Time and memory

Above (instructions only). The ledger row for v0.44 is still owed, now with HAT's new strike and ringing
cost; it needs `rcost` on the runner. The DSP image's bytes to spare under the 1 MiB upload were not measured
(no stock file here).

### What nobody asked

- **The upload limit has now been met four times** (v0.16, v0.41, v0.42, v0.44), and each time the answer was
  to move tables over the link. Each move lengthens the silent time after power-on and puts more machines
  behind READY; with v0.44 that is every sound RIFT makes but stock's own. What is left to move is small
  (FASCIA's tables, SHFT's sine). The next machine will meet the limit again: is there a plan that is not
  tables (retired code still in the image: `gran.asm`, `cz.asm`, `ping.asm` are in `csrc/waverider/sharc/`;
  whether their bytes are still uploaded was not checked here)?
- **What fails with no sign**: if READY never came (a table chunk that never checks out), v0.44 is the first
  build where the sample tracks are silent too, and nothing on the screen says why. Not seen to happen; asked
  because the sign would cost one word on the ColdFire (`smp_tables` is there to read).
- **Is there a simpler way** (M-B2): the rest test could look at the network and the metal apart.
- The subsystem's turn is as the first pass left it (saved data and project changes next); the users' reports
  were again out of reach (no bench in a scheduled run).

### Optimizations

None done (no runner to hold the DSP to a changed model). Proposed:

- **O2: the network rests on its own, METAL carries on alone.** Keep the network's own peak (before the
  metal is added) and, once it is under the floor after the first 4,800 samples, skip the network's block and
  render METAL only until its envelope is under the floor. Expected: a ringing HAT block from about 51,500
  instructions to under 10,000 for all but the first tenth of a second (an estimate from METAL's measured
  6,000 and the voice's fixed work), so a default hit costs about 10 M instructions in place of 34.8 M
  (v0.43's: 3.4 M). The output differs only by the network's tail under the floor: inside the likeness limits, with the
  2 dB control. Size: about two hours with the model, the program, the runner case and rprof.
- Small, with it: METAL's `mon` test is inside the per-sample loop (`program.py:1125`); outside it, with two
  loops, it saves 64 tests a block on every JUNCTION voice.

### For the build session

1. M-B1: rprof HAT with METAL, EXPECT and its comment.
2. M-B2 / O2: take or defer; if deferred, a line in the manual that an open hat holds its voice for seconds.
3. M-C1: `minc` held under 0.5 at the hit (the model and the program together).
4. M-C2: the comment and the assert. T-C3: the fit against `WIRE_AREA`.
5. T-C1: the runner's READY-cleared case with its control. T-C2: `probe_tables_wait.py` on this build.
6. `site/rift-manual.html` on `rc/v0.44` still has HAT's CHIK and the old METL and WOSH lines (generated at
   `578f8ae4`); `gen_rift_manual.py` has the new ones.

### Not checked in this pass

- The assembled SHARC code against the model (the runner's `junction` and sampler parts), cycles, the guard on
  a full frame, the image's size.
- The sampler's tests and `test_waverider_dsp` (need the DT2 file); the ColdFire side on the emulator (the
  DISS icon and name on the page, NO FX on the screen).
- `fascia.asm`, `smp.asm` and the generated JSON beyond their being regenerated.
- How METAL sounds: the owner's prototype, his ear.

### Fired again with the build session's line (second pass)

The task fired once more, now with its line: v0.44, `rc/v0.44`, `0a20290c`, last released tag `v0.42`, the
second pass on `29aa89d4..0a20290c` only (HAT METAL, the sample machines' tables over the link), appended
here. That is the commit and the range the second pass above was written against, and `rc/v0.44` has not
moved: nothing was read again and nothing above changes.
