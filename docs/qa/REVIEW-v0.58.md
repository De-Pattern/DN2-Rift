# Release review: v0.58 (rc/v0.58 at `bd8758a8`, against v0.57 STEADY, `baseline/engines-v0.57`)

2026-12-13. Reviewed **by reading only**: this session had no emulators, no stock file and no toolchain, and the
private bench repository was not given to it (see "Not checked"). No cycle, no level and no screen was measured here.
Every number below is either counted from files in the tree (said so) or quoted as the build session's (said so).

## 1. Headline

Nothing found that could harm a unit. The release's aim (FASCIA starting its notes on a unit whose frame is
nearly full, and never running past the deadline) is built, but **two things stand between it and the tester's unit**:
the new measured strike record can only form on a slot whose strike was once admitted at the old floor, and once
formed it never comes down (G-B1); and the scenes that prove the release's two claims are not in the gate, with
the last two DSP commits carrying no recorded runner pass (T-B1).

## 2. Findings

### G-B1 (B): FASCIA's strike record never falls and never forms where it is needed most

`src/dnfw/fascia/program.py` `fascia_floor` (4180-4209); `src/dnfw/perc/guard.py` `keep()` (1080-1094), the
`before` leaf (820-850). Read, not run.

A FASCIA strike is now expected at `max(the slot's last cost x 1.25, R13)`, R13 = `STRIKE[t]`'s cost when it carries
`FTAG`, else `FASCIA_FLOOR` (108,000). `STRIKE[t]` is written in one place only: `keep()`, after a strike block that
**ran** and that the deadline did not meet. A strike left out writes nothing. Three consequences:

1. **It never falls.** A slot whose last FASCIA strike was a heavy patch expects that cost for every later FASCIA
   strike on that slot. If the frame has room for the light note but not for the heavy record, the note is left out,
   so nothing is measured, so the record stays: left out again, for as long as the frame stays that full. v0.57 asked
   108,000 there; v0.58 asks the heavy strike (the build session's own figure for one: snare wires, 159,000). For
   those notes v0.58 is **stricter than v0.57**. Only a JUNCTION strike on the slot (another tag) or a power cycle
   clears it.
2. **The record is a voice slot's, the patch is a track's.** Slots are handed to tracks by the allocator, so the
   record a note meets is whatever FASCIA patch last struck that slot, on any track. Two FASCIA tracks, one heavy and
   one light, and the light track's notes are refused on some slots and played on others. From the player's seat:
   notes missing now and then, a different one each cycle, with time free. (That is the shape of Q-R-20's "a
   different track's note each time"; not claimed as its cause, SILT has no record.)
3. **It never forms on the unit it was built for.** The first strike on a slot is still expected at 108,000. On a
   frame where 108,000 does not fit (the tester's Q-R-18 unit on SAFE), that strike is left out, nothing is measured,
   and the slot stays at the floor for good. There FSTRIKE gives nothing; only `BUDGET_STRIKE`'s halfway point
   helps. Whether that alone starts the vibraphone on that unit is `fsingle`'s to say, and `fsingle` is not gated
   (T-B1).

The under-guess direction (a light record, then a heavy patch) is covered: the deadline now checks every stretch and
`DEAD_RAN` keeps what it ran. So an under-guess costs one faded note; an over-guess costs every note. The record
should lean low.

Fixes, cheapest first (the image has 173 bytes to spare by the build session's count):
- **(a) one instruction:** `R13 = MIN(record, floor)` in `fascia_floor`. The record can then only lower the
  expectation; no note is refused in v0.58 that v0.57 would have started. Loses F30 (3)'s raise for the heavy
  patches, which the per-stretch deadline now covers (F43's own reasoning).
- **(b) the whole fix (v0.59 if the bytes are not there):** a FASCIA strike left out lowers the slot's record by an
  eighth (or the floor by an eighth when there is none), down to the lightest measured strike. Then a record both
  forms and falls, on any unit.
- Scene for either, with its control: a heavy patch struck on slot 0, then the vibraphone on slot 0 at an entry
  where the vibraphone fits and the heavy strike does not; it must start within two strikes. Control: today's tree
  (never starts).

### T-B1 (B): the release's two claims have no gate step; the last two DSP commits have no recorded pass

`scripts/gate_sharc.py:44` adds `f23` and `jorgan` only. `scripts/sharc_waverider_m5.py`: `fsingle`, `f30`,
`csingle`, `stages` are outside the default `--steps` ("a probe, not in the default steps").

- `fsingle` is the reproduction of Q-R-18 and the reason for `BUDGET_STRIKE`; `f30` is the reason for every new
  deadline check (`DEAD_GATES`, F35, F36, F40). Neither is in the gate, so neither is held by the next change. Both
  have natural controls: `BUDGET_STRIKE = False` (fsingle starts 1 of 8, the build session's figure) and
  `DEAD_GATES = False` (f30 ends late). CLAUDE.md: a feature brings its step in the same commit.
- **F41 and F42 (`22bfa050`) have no scene at all.** No step meets the deadline *inside* the driven body or *inside*
  WATR and then checks the next block's level. `fdead` pushes one block far past the deadline before the voice,
  which never reaches these paths. All of this code is emit-only (`not p.run`), so the bit-exact comparison against
  the model does not cover it either: it is the one part of FASCIA the model cannot vouch for.
- `22bfa050` says "checks to follow" and `7d1ca2a6` moved the link packet; `docs/qa/TAKEN-stability.md` records the
  runner chain green on `62240d2`, two DSP commits earlier. If the chain was run on `22bfa050`, the tree does not
  say so. The full gate will run the default steps, not these.

Ask: before the gate, run `fsingle`, `f30` and a met-in-WATR / met-in-bow scene on the frozen commit and record the
rows; add `fsingle` and a bounded `f30` (two patches, one K) to `GROUPS` with their controls.

### S-B1 (B, to confirm on the screen): the FUNC line grew past the page's 25 characters sooner

`csrc/sampler/smp_page.c:2421`. Counted from the format string: `DEAD %d WIPE %d T %d/%dK` is 25 characters at
`DEAD 12 WIPE 0 T 344/251K`, 26 once DEAD reaches 100 and up to 28; v0.57's line was one shorter in every case. The
comment above it still says no line passes 25. The unit this line exists for is the one where DEAD climbs every
block, so it will show three digits there, and what falls off the end is the raw tail, the number asked for (Ask 3).
`emu_settings` "checks it drawn"; whether it checks it at DEAD 999 / WIPE 999 I did not establish. Cheapest: `D %d W
%d T %d/%dK`.

### D-C1 (C): `DEAD_RAN` ships on with its own open question unrun

`guard.py:1117-1121`; `TAKEN-stability.md`, reports 15 and 16, last row ("not run ... open"). By reading it is no
worse than v0.57: what a cut block ran is never more than the voice's cost, so `max(WHOLE, ran)` only rises when the
cost truly rose, and a voice left out on it comes back through the rest rule and is measured again. But `WHOLE` is
never eased, so the way back is one rest (the build session's 21 ms), on a path no scene plays. One scene (a cost
that rises for one block under a full frame, then falls back) before it is called done.

### G-C2 (C): FASCIA's stamp written as a bare `1` in the new tests

`guard.py:869-870` and `:887` compare against `iconst(…, 1)`; `FSTAMP` exists since this release (`:247`) and
`DEAD_RAN` uses it. If the walk's stamps ever move, two of three tests go quietly wrong.

### X-C1 (C): thirteen switches added in one release, three of them for code that never shipped

`DEAD_GATES`, `POST_AHEAD`, `FADE_ON_CHANGE`, `EDGE_FASCIA`, `BUDGET_STRIKE`, `FSTRIKE`, `FSTRIKE_GROW`,
`FSTRIKE_EASE`, `FASCIA_WHOLE`, `DEAD_RAN`, `TAIL_RAW`, `RESCUE_RANGE`, `RESCUE_PERIOD`. The backup rule keeps a
*released* implementation behind a switch. `POST_AHEAD` (with `POSTC`, `POST_T0`, `POST_FIRST`, `POST_CAP`,
`_state_block`, the `fdla` leaf), `EDGE_FASCIA` (with `FASCIA_FLOOR_EDGE`) and `FADE_ON_CHANGE` were tried and
turned off inside this release; none was ever on a unit. They cost no image bytes, but each doubles what a reader
must hold, and `POSTC` aliases `COST_PERC` for a path that is off. Candidates to delete after the gate.

### C-C1 (C): CONTOUR's rescue is now three conditions deep, tested on one patch

`contour/live.py:207-219`. `RESCUE_RANGE` and `RESCUE_PERIOD` answer the owner's EDGE patch and the auditor's grid.
The 2^-10 range (the comment's -60 dB) is a threshold chosen from one patch's 5.7e-5 cycle; nothing in the tree
says how many *playing* quiet notes sit under it at VEL or LEV low (a quiet sustained CONTOUR note whose z moves
less than 2^-10 peak to peak is taken as stopped and pulled to B3's rate). Is z's range independent of level? If
level is applied after z, it is, and this is nothing; I did not trace it.

## 3. Time and memory

Counted from `src/dnfw/waverider/sharc_code.json` (bytes of each object), `baseline/engines-v0.57` -> `bd8758a8`:
`fascia` 159,100 -> 159,608 (+508), `smp` 25,034 -> 25,070 (+36), `perc` 10,632 -> 10,638 (+6), the rest unchanged;
all objects 216,414 -> 216,964 (+550). The image's room is the build session's figure, not counted here: 1,048,402
of 1,048,575, **173 bytes spare**. That is the tightest any release has been: no DSP fix larger than about forty
instructions can be taken into v0.58 or any hotfix after it without giving bytes back first. **No cycle was measured
by the review.** The new checks' cost a block (a call to `fdl` every sample of the driven body and of WATR, 64 a
block each, by the code) is on no ledger row; the build session's comment says "about 250 cycles a block" for WATR,
which by the code (64 calls of a leaf of about nine instructions) looks low and needs a measured row.

## 4. What nobody asked

**Subsystem taken: the guard and the voice budget again** (the users' reports all point there), narrowed to one
path read end to end: a FASCIA strike from the walk's test to the next strike (`before`, the budget tests, `after`,
the strike record, `fascia_floor`). The rest rule and `skipped()` were not re-read whole. **Next in turn: the
sampler's pages, lists and naming.**

- **Does stock have this?** Stock steals the oldest voice and never refuses a note for time. The owner's decision
  (2026-12-11) is the same for RIFT: a note that does not fit steals the oldest voice with a short fade. v0.58 still
  refuses the *new* note (left out, kept one block, then dropped). Admission-by-steal is the plan's next stage; every
  item in this review is a patch on the stage it replaces.
- **Measured or assumed?** `FASCIA_FLOOR` 108,000: measured (one patch, K 1) plus a seventh. The halfway point
  between LIMIT and HARD for a strike: chosen from one `fsingle` run (9,000 cycles over at K 3 against HARD itself).
  `TRIG_ROOM` 40,000: assumed since v0.51. The strike record: measured, per slot, never aged (G-B1).
- **What triggers needlessly?** G-B1, both ways. No number: not run.
- **The first five minutes:** the first FASCIA note on each of the sixteen slots after power-on is judged by a
  different rule (the floor) from every later one (the record). A pattern that plays after a minute may not play
  from a cold start, and the reverse. Nobody tests cold-start-per-slot: `fsingle` plays VOICES 1, one slot.
- **What can never be seen:** a strike refused on its record looks exactly like one refused on the floor: DROPS on
  the FUNC line counts both. The record itself is not on any screen.
- **Never tested because the builder wrote the test:** every scene poking a tail and an entry uses the two units'
  FUNC photos (TAIL 343-344K). The guard's behaviour between those points and for a unit with a shorter tail is
  untested by construction.
- **A simpler way:** with a deadline check in every stretch of FASCIA, the expectation could be dropped for FASCIA
  strikes altogether (admit if `now < HARD - TRIG_ROOM`, let the deadline fade what does not fit). That is one test
  in place of the floor, the record, the tag, the ease and the halfway point. It is `EDGE_FASCIA` taken to its end;
  proposed for the budget stage, not for this release.

**The users' reports and their causes** (by id; the bench was not readable, this is from the 2026-12-12 assessment):

| id | cause |
|---|---|
| Q-R-18 one FASCIA track, SAFE starts no note | named: a strike tested against LIMIT (`BUDGET_STRIKE`), reproduced by the build session in `fsingle`. Not yet confirmed on the unit. G-B1 (3) says the record will not help there |
| Q-R-18 "small crackles" with GUARD OFF, one voice | named, unconfirmed: FASCIA ran up to 50,000 instructions with no deadline check (F30, F40); closed by `DEAD_GATES` if it was that |
| Q-R-21 STRATA, six tracks, SAFE drops one | **not fixed here**, candidate named: STRATA keeps the static 108,000 floor and its sounding voices are still asked WHOLE x 1.25 (`FASCIA_WHOLE` exempts stamp 1 only; STRATA has no deadline inside a block, so the quarter is deliberate). One voice in six is about what a quarter costs |
| Q-R-20 SILT, four tracks, one dropped, "transposed" | **unexplained** (B). The drop is the same family; the transposition has no candidate in the source I read |
| Q-R-19 ORGAN, twelve tracks: crackle with the guard on; OFF loses notes without REUSE | **unexplained** (B). Nothing in v0.58 touches it |
| Q-R-13 / Q-R-12 fades | named (the guard thinning sounding voices); v0.57's BUDGET and this release's F44 address it; waits on the unit |
| CONTOUR late or silent notes at FDBK 3-5 | named and fixed: `RESCUE_RANGE` (the period-2 cycle) |
| click when switching machines | named (F11), **not fixed**: `FADE_ON_CHANGE` is off |
| JUNCTION hats/cymbals glitch; sample silent after CLEAR + reload; +DRIVE preview loud; Q-R-10; Q-R-14 | untouched by v0.58, still **unexplained** |

## 5. Optimizations

None done (no runner, so no cost and no likeness could be measured). Proposed: give back image bytes before
anything else is added. The cheapest candidates by reading: the per-sample `fdl` call in WATR could be every
fourth sample (the same leaf, one counter test) and `FSTRIKE_EASE`'s second branch; neither measured.

## 6. For the build session

1. G-B1 (a): `MIN` with the floor in `fascia_floor`, or say why the raise is worth the stuck slots.
2. T-B1: record the runner rows for `bd8758a8`; `fsingle` and `f30` into `GROUPS` with controls; a scene for F41/F42.
3. S-B1: shorten the FUNC line; check it at 999 / 999.
4. G-C2: `FSTAMP` for the two bare `1`s.
5. `smp_page.c:2416`: the comment still claims 25 characters.
6. `guard.py:1064` comment says a FASCIA strike is "not eased"; with `FSTRIKE_EASE` it is.
7. `fascia_floor`'s docstring still says "x 1.25"; `guard.py:1026` too.
8. The ledger has no cycle row since v0.52; this release changed FASCIA's inner loops.
9. The freeze: `4159e394` (SMEAR page 2's bottom row) is a feature, taken on the owner's word of 2026-12-12; say so
   in the announcement so the freeze ledger and the release agree.

## 7. Not checked

- **Nothing was run.** No SHARC runner, no ColdFire emulator, no stock file, no selas in this session. The unit
  tests could not be collected (they open files beside the repo). `gen_waverider_code.py --check` not run.
- **The bench** (`De-Pattern/DN2-Rift-bench`) was not given to this run: `feedback/LATEST.md` and the newest report
  were not read there. The users' reports above come from the 2026-12-12 assessment as posted in the owner's project;
  anything newer is not in this review.
- The generated `fascia.asm` was not read against its generator; the ColdFire chunk was not disassembled.
- SMEAR page 2's new knobs (p-locks on E-G from page 2, the value shown on both pages), `emu_reselect`'s new
  judgement, the manual's pages: diff read, not exercised.
- Part 2 covered one path of the guard, not the subsystem whole.
