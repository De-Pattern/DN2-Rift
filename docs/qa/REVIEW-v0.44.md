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
