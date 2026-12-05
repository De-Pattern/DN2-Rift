# Review of v0.49 LEAN, the second report (`rc/v0.49` at `a1e5e03e`)

**Why a second report on one version.** Fired 2026-12-05, 19:22 UTC, with no message. Every `rc/*` already has a
`REVIEW-vX.Y.md`, but `rc/v0.49` has moved: the first report (below, unchanged) read `fe4ce2cd`; the branch is now
at `a1e5e03e`, eighteen commits on. The first report's work was folded into v0.48 METAL (`f94aadfa`), and v0.49 is
now a different release (LEAN: JUNCTION in registers, the sample reader's table in L2, the strike ease, three
knobs' rows). So this pass reads `fe4ce2cd..a1e5e03e`, and hardest the twelve commits after `f94aadfa`. Item ids
here carry a `2` (`2X-B1` ...) so they do not collide with the first report's; they want their own rows in
`TAKEN-v0.49.md`. The last released tag is still `v0.47`.

**Fired again (2026-12-05, 19:38 UTC)** with the build session's line: v0.49 LEAN, `rc/v0.49`, `a1e5e03e`, last
released tag `v0.47`, to be compared against `rc/v0.48` (`f94aadfa`, in its laptop gate). The same commit (`rc/v0.49`
has not moved) and the range this report read hardest (`f94aadfa..a1e5e03e`). No second pass, nothing new: the
report stands as pushed (Part 1 at `85edf093`, Part 2 at `0bd04f1a`).

**How it was done: by reading, and by running the models that run here.** No SHARC runner, no emulator, no stock
firmware, no Machinedrum file (so `dnfw.junction.bench` and `test_junction_program` do not start: nothing below
was checked bit for bit against the DSP program). `DN2-Rift-bench` was refused again (a scheduled run cannot add a
repository); the users' reports were read from QA's assessment of 2026-12-05 in the owner's project instead, and
are named by id only. Run here: `junction/live.py` (v0.48 METAL at `f94aadfa` against `a1e5e03e`, 78 renders
compared by hash, peak, level and length; 24 hits in a row on one voice; HAT's tail against WOSH; HAT's page 4).
**No cycle and no DSL step was measured.** Each finding says "read" or "run".

## 1. Headline

Nothing found that could harm a unit or lose data: DSP code, one DSP table, the runner and the manual; no saved
format moved, and every type at its defaults is v0.48's sample for sample (run: six hashes).

What a player or the gate would meet:

- **2X-B1. The check that proves G-B3 is fixed was loosened forty minutes after it was written, and has no
  control (read).** `d7a171d5` added "a hit that sounds at all sounds for at least 4 blocks" to `dcrush` as the
  length of the hit's first unbroken run; `60acff36` changed it to the count of heard blocks anywhere in the hit
  (`sharc_waverider_m5.py:5873`). With the K2 rule beside it allowing one gap a hit (`:5865`), a hit that goes
  `x . x x x` passes both: one block, a fade, a hole, then the rest. That is G-B3's own symptom ("a block and a
  fade"). The numbers the first form printed are in no commit. And `STRIKE_EASE = False` is never run against the
  check, so nothing shows it fails without the ease.
- **2Q-B1. Q-R-2 (a CLAP that "doesn't always trigger, even when it's the only sound") is still unexplained for
  the case as reported (read and run).** The ease answers a crowded block. Alone, a CLAP asks 96,000 on its
  strike (103,000 with REBD over 64) and, before the ease, 1.25 x 71,540 = 89,425 on the next block, against a
  limit of 400,000 until a frame is measured (`guard.LIMIT_DEFAULT`): G-B3's rule cannot leave out a clap that is
  alone unless the walk starts some 300,000 cycles into the frame. The model does not lose a hit either: 24 hits
  on one voice, four panels, both velocities, none silent, level within 1.3 dB hit to hit. The commit and the
  ledger call Q-R-2 answered; by the charter it is an open B until the reporter's own case is replayed (one CLAP
  track, nothing else, 24 hits, each at full length: QA's plan 2, not in the runner).
- **2K-B1. LAYER still does nothing on TOM (run).** `c540f4df` and the manual's line ("LAYER, SLEW and POL now do
  something you can hear on KICK, SNARE, CLAP and TOM") are wrong for one of the twelve: TOM with LAYER at 32, 96
  and 127 is its default sample for sample, in v0.48 and in v0.49. The new row multiplies `pf` and `tr`, and
  TOM's are 0 at its own circuit. The other eleven move (numbers in section 2). The commit changed no test, so
  nothing holds any of the twelve.
- **2S-B1. The strike ease is taken on trust for SILT, and for every type's second block (read).** `STRIKE_EASE`
  keys on the stamp (`SHORT_STAMPS`: JUNCTION and SILT), so a SILT note's first block is kept as 3/4 too. Its
  ground ("a hit's second block costs at most 0.62 to 0.77 of the strike") is the ledger's block 5 and block 40
  for JUNCTION; no second block was measured, and nothing for SILT, whose bowed note may cost as much on its
  second block as on its first. Where it does, the next block asks 15/16 of what it will take, on every voice
  struck together (a SILT chord: Q-R-1's first report). The measurement `TAKEN-v0.48.md` promised first for G-B3
  (expected against measured on the strike block and the two after) is not in the runner.
- **2X-B2. The gate drops a step it is told to run, without a word (read).** `gate_sharc.parts()` keeps of each
  group only the names in the runner's default steps, and asserts only that every default step is placed. `dhold`
  was in `GROUPS` from `79bf207a` and in no default list until `a1e5e03e`, so no gate run ever ran it; the fix
  added the name and left the hole. One line closes it (section 6, item 1).

Lesser: the L2 table is copied once and never checked (2M-C1); the model harness seeds the L2 table itself, so
no DSL test fails if the copy is removed (2M-C2); the fast edge's TRANS path is reached by no unit test (2J-C1);
the interpreter still cannot see a post-modify through I0, I3 or I5, which is how `856fb0a1` got through
(2J-C2); the new expectations ask 1.21 to 1.39 x the measured strike (2E-C1).

**Part 2** (section 4): JUNCTION's hit from the player's seat, chosen by the reports (Q-R-1 to Q-R-4 are all
JUNCTION). A KICK or TOM struck again while it rings clicks: a step of up to 0.33 of full scale (KICK) and 0.32 (TOM), 5 to 28 x the largest step in a clean hit, at 16th-note spacing and at the defaults (2P-B1). A short CLAP or closed HAT holds its voice 100 ms for 32 to 69 ms of sound (2P-B2). HAT's page 4: PICK, BEHV and JUNC TRANS do nothing a player could hear (Q-R-3, measured). (Second commit, 17 minutes after the firing; Part 1 was on the branch at 12.)

## 2. Findings

### 2X-B1 (B, read). dcrush's least-length check: loosened, and without a control

`scripts/sharc_waverider_m5.py:5871-5884`. As first written (`d7a171d5`), `shortest` took each hit's segment,
dropped leading `.` and `f`, and measured the first run of `x`. `60acff36` ("a hit's length is its heard blocks
(one gap is the flicker check's)") made it `seg.count("x")`. The step-by-step rule lets a check be changed before
the full gate starts, so this is no breach; the finding is what the pair of checks now proves:

- K2 SAFE allows a gap once a hit on any track (`:5865`, `max(flicker) <= 1`);
- the new check wants four heard blocks, anywhere.

A hit whose strike is heard, whose second block is left out and faded, and which then returns passes both. Under
v0.48 that was G-B3. So the step cannot tell the ease working from the ease doing nothing and the voice coming
back on its own. To settle it (the runner, a few minutes): print `short` under both definitions with
`STRIKE_EASE` True and False; keep the first-run form if the eased build passes it; if it does not, the ease has
not fixed G-B3 and the report should say what did change. Either way the control (`STRIKE_EASE = False` fails)
belongs in the step, as the charter asks of every step.

The same step's other new check ("two JUNCTION tracks alone, K2 SAFE: nothing left out", Q-R-1) has no control
either: v0.48's expectations (CYMBAL 149,000 + HAT 120,000) run through it would show whether it could ever fail.

### 2Q-B1 (B, read and run). Q-R-2 as reported has no cause yet

Read: `guard.py:113` (`LIMIT_DEFAULT = 400_000`), `junction/program.py:1819-1820` (CLAP 96,000 / 103,000), the
ledger's CLAP strike 71,540 (v0.48: 85,085, so 106,356 asked on the next block). One clap alone is a quarter of
the limit at its worst. Run (`junction/live.py`, one `Voice`, 24 hits 250 ms apart, velocity 1.0 and 0.3):

| panel | peak, least to most | level spread | heard, 32-sample blocks | silent hits |
|---|---|---|---|---|
| CLAP defaults | 0.494 .. 0.599 | 1.0 dB (1.3 at vel 0.3) | 151 .. 219 | 0 |
| CLAP REBD 100 | 0.449 .. 0.600 | 1.3 dB | 375 (the whole 250 ms) | 0 |
| CLAP DEC 20 | 0.460 .. 0.533 | 0.6 dB | 71 (58 at vel 0.3) | 0 |
| CLAP TUNE 100 | 0.622 .. 0.722 | 0.2 dB | 336 | 0 |

So neither the budget alone nor the model's own randomness loses a clap. One thing the table does show: at its
defaults a clap's length varies from 101 to 146 ms hit to hit (its junctions' jitter), which is character, not a
miss. What is left, none of it examined in this pass: the trig's way from the ColdFire to `TRIG_WORD` (a trig
whose bit is not set on the block the frame carries), a retrigger landing while the voice is being put to rest,
and the reporter's own pattern (v0.43, before v0.46's bursts and v0.48's fade). Ask for the pattern; until then
the release note should not name Q-R-2 as fixed.

### 2K-B1 (B, run). TOM's LAYER is dead; what the three rows do elsewhere

`junction/tables.py:987-996` (`MODS_V050`). `live.render`, 0.6 s, note 60, one knob moved from the type's
defaults; v0.48 METAL (`f94aadfa`) against `a1e5e03e`. "same" is sample for sample.

| | LAYER 32 / 96 / 127 | SLEW 32 / 96 / 127 | POL 32 / 96 / 127 |
|---|---|---|---|
| KICK | level 0.141 / 0.119 / 0.108 rms (v0.48: 0.157 / 0.141 / 0.136); peak unchanged | within 0.5 % of v0.48 (SLEW already moved KICK) | 0.175 / 0.182 / 0.184 rms (v0.48: 0.168 at all three: dead before) |
| SNARE | peak 0.656 / 0.657 / 0.657 (v0.48: 0.547 / 0.650 / 0.657) | at 127 the tail runs 0.56 s, not 0.41 | peak 0.50 / 0.58 / 0.62 (v0.48: 0.51 / 0.49 / 0.48) |
| CLAP | peak 0.872 / 0.900 / 0.900 (v0.48: 0.496 / 0.825 / 0.882) | peak 0.47 / 0.43 / 0.44 (v0.48: 0.52 at all three: dead before); at 32 the hit ends at 103 ms, at 96 at 145 ms | peak 0.60 / 0.77 / 0.83 (v0.48: dead); at 32 the hit ends at 101 ms, at 96 at 148 ms |
| TOM | **same as its default at all three, in both versions** | 0.549 / 0.580 / 0.585 peak (v0.48: 0.551 / 0.593 / 0.606) | 0.51 / 0.56 / 0.58 peak (v0.48: 0.53 / 0.49 / 0.49) |
| HAT, CYMBAL | same as v0.48 at every value, as the commit says | same | same (CYMBAL's POL is its default sample for sample at all three: dead, and the owner said to leave CYMBAL) |

Every one of the 78 renders is finite, none reaches 64, and all six defaults are v0.48's. Three smaller things
(C, for the ear): CLAP's LAYER is at the output's 0.9 ceiling from 32 up, so three quarters of its travel adds
level only (rms 0.028 to 0.035); CLAP's SLEW and POL shorten the hit at 32 and give the length back at 96 (not
monotonic); SNARE's SLEW at 127 holds the voice 150 ms longer, which the guard pays for.

Fix for TOM: give LAYER a target TOM has (its `mem` or `loss`, as HAT's pages did), or take TOM out of the
manual's sentence. And a test for the commit: each of the twelve (type, knob) at 127 differs from its default by
more than a floor (-40 dB of the default's level would pass eleven today and fail TOM's LAYER).

### 2S-B1 (B, read). The ease: SILT, and the second block nobody measured

`perc/guard.py:685-708`. The ease runs when the stamp is 3 or 5 and the track's trig bit is set this block; the
cost is then stored as 3/4. Registers: R9..R13 are free there (the stamp and the cost's address are reloaded
after), so the code is sound. What is assumed:

1. **SILT.** `fascia/program.py:4201` passes `short=True` for the shared walk and `perc/program.py:263` asserts
   the two stamps are SILT's and JUNCTION's. The comment's ground is JUNCTION's ledger. A struck SILT string's
   first block may be its dearest (the exciter); a bowed one's is not obviously so. If block 2 costs what block 1
   did, the walk admits the voice on an ask 6 % under its cost, once a note, summed over a chord.
2. **Block 2.** The ledger has the strike and "ringing at block 40" (v0.49) or "the fifth after" (v0.48 METAL).
   CLAP's later bursts and HAT's PULS repeats come blocks later and are asked for from the block before them
   (x 1.25), so they are untouched; only the block right after a strike is.
3. **The stored word has other readers.** The eased word is what LOOSE eases again (`_floor_after_mode`) and, if
   the diagnostic readout's TRK or WORST come from the cost words, what the player is shown (Q-R-8 asks what
   they mean): a strike would read a quarter low. Not traced in this pass.

The run that settles 1 and 2: `sstress` and `dcrush` printing, for the strike block and the two after, each
slot's asked and measured cost (the G-B3 measurement), eased and not. If SILT's second block is over 15/16 of
its first, key the ease on JUNCTION's stamp alone.

### 2X-B2 (B, read). A gate step that never ran

`scripts/gate_sharc.py:97-104`. `out = [[s for s in g if s in want] for g in GROUPS]` drops any name the runner's
`--steps` default does not hold. An unchecked gate is a failed gate (`CLAUDE.md`); here it passed. v0.48 was not
released on its own, so no shipped file was cleared on it. `smpcost` was added to both lists in this release; the
next step added to one list only will vanish the same way.

### 2M-C1 (C, read). The table in L2: copied once, never looked at again

`sampler/program.py:78-100`. The copy runs on the first block after `tables_in` passes, then the flag holds
`TABLE_MAGIC` until the DSP image is loaded again. Three things:

- It makes the first report's L-B1 (READY not cleared at the DSP's start, deferred to v0.50) worse in one case:
  a READY left from before a warm restart, with the table's words not yet sent again, used to cost a few wrong
  blocks; now the wrong words are copied once and every sample voice reads them until power-off. If DDR keeps its
  contents across that restart the copy is right and nothing is lost; that was not checked. Either clear READY at
  the DSP's start in this release, or copy again whenever READY is seen to change.
- The flag and the 1,541 words sit in "the Monomachine scratch's head". Nothing asserts that no other layout
  word lies in `SMP_TABLES_L2 .. +6,168`; `dsp.py:348`'s comment is the only guard. One assert in
  `test_waverider_dsp` (no `MNM_*_OFF`, `MISC_OFF` or render address under `0x3000`) would hold it.
- The first sample voice after power-on carries the copy (27,007 against 17,188, the ledger). It is inside the
  voice's own measured cost, so the guard sees it; on a crowded first bar it is one more reason for a left-out
  block. Copying it in the walk's idle path, before any note, would hide it.

### 2M-C2 (C, read). No DSL test can fail if the copy goes

`sampler/live.py:156-161`: the harness writes the table at `L.T["poly"]` (now the L2 address) and at the DDR
address. With L2 seeded by the harness, `tables_l2` could copy nothing, or the wrong span, and every model
comparison would pass. The runner's `smpcost` does check L2 against the link's copy word for word on the SHARC,
so the gate holds it; the unit step does not. Seed DDR only, and let the program fill L2.

### 2J-C1 (C, read). The fast edge's TRANS path is in no unit test

`junction/program.py:1669-1686`. `trans()` parks F6, F13, F5 and F7 in four scratch words, runs the compiler's
`set` (which takes whatever registers `ev` and `recip` take), reloads them and re-reads v[a] and v[b] through I3
and I1. It stands on the compiler leaving R11 (the edge loop's count) and I4 alone. Every type's default JUNC is
AUTO, and no test in `test_junction_program.py` moves page 4 (the random HAT test moves knobs 1 to 23). The only
place TRANS runs is the runner's `JN_PANEL` (JUNC 64). A DSL test with JUNC 64 on each type costs seconds, and
the interpreter's own assert ("loop_r: the body changed its count") would catch the day the compiler takes R11.
`FAST_EDGE = False` is kept as the switch, which is right.

### 2J-C2 (C, read). The interpreter cannot see what `57d1b4e6` fixed

`856fb0a1` walked KREC through a register the walk keeps (I0, I3, I5: "no post-modify through them"), passed the
model bit for bit, and was put right two hours later, after `1342aa34` had regenerated the objects on it. In run
mode `ldpost` and `stpost` (`perc/dsl.py:389-400`) take any index register. An assert there (the index not 0, 3
or 5 unless the caller says so) turns the next one into a failed unit test instead of a runner failure, or a
flashed build if a path the runner does not play is the one that does it. `edge_fast` does use I3, by offset
only, which the rule allows.

### 2E-C1 (C, read). The new expectations ask 1.21 to 1.39 x the measured strike

`junction/program.py:1819`. EXPECT over the ledger's strike on the heavy panel: KICK 53,000 / 43,689 = 1.21,
TOM 1.27, SNARE 1.31, CLAP 1.34, CYMBAL 1.35, HAT 112,000 / 80,463 = 1.39 (v0.48: 120,000 / 99,424 = 1.21).
The comment's "worst panel ratio" was counted before the network went into registers; the edge loop is now a
smaller share of a strike, so the ratios between panels have moved. A protection that asks a third too much
leaves voices out with time free (Q-R-1's second half: "a lot of voice stealing"). `rprof` on each type's own
worst panel, now, would give the number; nothing here measures it.

## 3. Time and memory

From the build session's ledger lines (not measured again here): JUNCTION strikes down 15 to 19 % (KICK 52,453
to 43,689, CYMBAL 115,068 to 93,622), ringing blocks down about 20 %, a slot with no note 4,993 to 4,403, a
ringing ONESHOT 20,834 to 17,188. Objects, from `sharc_code.json` (counted here): `fascia` 159,374 to 158,488
bytes (-886), `smp` 25,062 to 25,136 (+74), nothing else changed since `f94aadfa`. The image's room was not
counted here: the ledger says 1,633 before `57d1b4e6`; by the objects it should be near 791 + 886 - 74 = 1,603.
The ledger's row for this pass is added below the build session's.

## 4. What nobody asked

**The subsystem: one JUNCTION hit, from the player's seat** (trig, retrigger, rest; the six types at their
defaults and at the short and long ends). Chosen by the reports: of QA's nine items of 2026-12-05, Q-R-1 to
Q-R-4 are JUNCTION. Read: `junction/live.py` (`Voice.trig`, `block`, the rest rule). Run: the model, as below
(the DSP is its model bit for bit, by the build session's tests, not checked here). **Next in turn:** SILT's
unread remainder is still owed (the first report), then saved data and project changes, which is also where
RIFT-B-021 lives (the recorder's MAIN recording nothing in an older project, marked high, in no review yet).

### 2P-B1 (B, run). A drum struck again while it rings clicks

`live.py:462-466`: a trig multiplies the network's charge by MEM's share and MEM's default is 0, so the ringing
state is dropped in one sample and the output jumps from the old tail to the new hit's start. One voice, two
hits, note 60, velocity 1.0; "step" is the sample-to-sample jump across the retrigger, beside the largest step
anywhere in a first hit (KICK 0.027, TOM 0.011):

| | 60 ms apart | 125 ms (16ths at 120) | 250 ms | 500 ms |
|---|---|---|---|---|
| KICK, defaults | 0.334 (12 x) | 0.133 (5 x) | 0.144 (5 x) | 0.013 |
| KICK, DEC 127 | 0.601 (22 x) | 0.355 (13 x) | 0.127 (5 x) | 0.164 (6 x) |
| TOM, defaults | 0.239 (21 x) | 0.287 (25 x) | 0.012 | 0.033 |
| TOM, DEC 127 | 0.235 (20 x) | 0.322 (28 x) | 0.266 (23 x) | 0.199 (17 x) |

The step's size follows where in its cycle the tail is cut, so it changes from hit to hit: heard, that is a
click on some hits and not others, "at random". With MEM at 127 the same KICK retrigger steps 0.018 and TOM
0.028 (MEM 64: 0.142, 0.131), so the cure is on the panel but off by default, and MEM changes the sound as
well. SNARE and CYMBAL do not show it (0.009 and 0.016 against first-hit steps of 0.16 and 0.41); HAT's
retrigger step (0.41 to 0.51) is inside its own (0.85). Nothing on the screen says why; this is a candidate
for Q-R-1's "glitch out randomly" on any pattern where a kick or tom lands inside its own tail, and it would be
there with the guard off. A way to cure it without touching the sound of a lone hit: on a trigger block, add a
one-block fade from the slot's last sample. The guard already keeps that sample for these voices (LASTS) and
has the fade (`ramp`); it costs 32 adds on trigger blocks only. For the owner's ear before and after.

### 2P-B2 (B, run). A short hit holds its voice for 100 ms

`live.py:635`: a voice rests only after 4,800 samples, however soon it is under -72 dBFS.

| | within 40 dB of its peak | within 60 dB | voice on |
|---|---|---|---|
| CLAP, DEC 0 | 17 ms | 32 ms | 100 ms |
| HAT, DEC 0, OPEN 0 | 47 ms | 69 ms | 100 ms |
| HAT, DEC 30, OPEN 0 | 61 ms | 93 ms | 102 ms |
| HAT, OPEN 0 | 93 ms | 135 ms | 149 ms |
| CLAP, defaults | 68 ms | 140 ms | 146 ms |
| SNARE, DEC 0 | 50 ms | 126 ms | 151 ms |

A CLAP at DEC 0 pays for 68 ms of silence a hit: about 100 blocks at a ringing block's cost (the ledger: about
53,000 cycles each) that the guard counts against every other track. A closed hat on 16ths at 120 is on for 100
of every 125 ms where 69 would do. The floor is a limit that was set, not measured: since v0.49 a layer's due
bursts hold the voice by their own test (`si < h.ns`, the first report's H-B2), so the 100 ms now protects only
the network's own injection. Proposed (section 5, O1): rest once the injection is over and the block is under
the floor. A protection that triggers when it need not, with its number, as the charter grades it.

### The questions

- **Does stock already have this, and is ours weaker?** Master tune (Q-R-5): stock's machines follow it, RIFT's
  read nothing (QA's search; not repeated here). And a played C is not a C: at note 60 and the defaults the
  loudest partial of KICK is at 80.9 Hz and of TOM at 113.5 Hz (run; an octave up and down they follow the keys,
  1,200 cents within the measurement's 6). If that offset is meant, the manual should say which note the
  defaults give; master tune's gate (QA's plan 4) needs a reference pitch per type either way.
- **Measured or assumed?** Assumed: the rest's 100 ms (2P-B2); the ease's 3/4 for SILT and for block 2
  (2S-B1); the expectations' panel ratios after LEAN (2E-C1). Measured by the build session: the strikes, the
  ringing blocks, the sample voice. The rest's -72 dBFS is absolute: a hit at velocity 0.02 (peak 0.04) is cut
  44 dB under its own peak, at 0.008 37 dB under and 200 ms sooner (run, KICK); small, and only at the lowest
  three velocities.
- **The first five minutes.** Each type's first note peaks between 0.52 and 0.66 (run), so no type is a shock
  or a whisper beside another; level by ear differs more (KICK 0.26 rms, SNARE 0.05, CLAP 0.04). A fast run: a
  CLAP every 12 ms and every 40 ms loses no hit (run). A second kick inside the first: the click (2P-B1).
- **What can never be seen.** A knob that does nothing: TOM's LAYER (2K-B1), CYMBAL's POL, HAT's PICK, BEHV and
  JUNC TRANS (below). A left-out block has had no sign since v0.41, by the owner's decision. The first report's
  L-B1 (every RIFT machine silent until the link's tables are in, nothing on the page) stands deferred.
- **Never tested by anyone but its author.** `c540f4df` (no test at all); the ease (one check, loosened, no
  control: 2X-B1); the L2 copy in the unit step (2M-C2); TRANS on the fast edge (2J-C1).
- **A simpler way.** For the ease: ask 15/16 of the last cost when the last block was a strike, in `gbefore`,
  and leave the stored word true, so LOOSE and any readout read what the voice cost. For the click: the guard's
  own fade, as above.

### The users' reports, each with its cause

| id | cause in the source, or unexplained |
|---|---|
| Q-R-1 two JUNCTION tracks glitch; stealing; clipping | **Partly.** Stealing: the strike's expectation asked for more than the strike took and still does by 21 to 39 % (2E-C1); LEAN lowers both. "Glitch at random": the left-out block (v0.48's fade), and now a second candidate that no guard setting touches, the retrigger click (2P-B1). "Clipping": every voice goes through its own soft ceiling at 0.9 (`live.py:626`); CLAP's LAYER and HAT's POL sit on it from 32 up, HAT's LAYER from 96 (run), which is the engine's sound, not the mixer's. Which of the three the reporter hears needs his two types and one pattern |
| Q-R-2 a CLAP alone does not always trigger | **Unexplained** as reported (2Q-B1) |
| Q-R-3 HAT's page 4 | **Named, measured.** The hat is its METAL layer; page 4 shapes the network under it. Difference from the default hit, as a level under the default's, at each knob's middle and top (run): TOPO -16 / -18 dB, INJ -18 / none, PITCH -25 / -31, QUAL -26 / -26, RAIL -26 / none, JUNC none at TRANS / -39, PICK -63 / -63, BEHV -80 / -61. So TOPO and INJ are heard, PITCH, QUAL and RAIL faintly, and PICK, BEHV and JUNC not at all. Not addressed in v0.49 |
| Q-R-4 WOSH low cuts the tail | **Named, and small today.** DEC 127, OPEN 86 (run): the tail runs 2.91 s at WOSH 60 and 2.62 to 2.68 s at 20, 8, 4 and 0; the voice rests on the block the sound falls under -72 dBFS, not before. A tenth shorter, because the noise is the last thing left ringing. The report was on v0.45, before v0.47 to v0.49 changed the hat; the manual's new line is the right answer |
| Q-R-5 master tune ignored | **Named** (QA): nothing reads it. Not in v0.49 |
| Q-R-6, Q-R-7, RIFT-B-012, -019, -020, -021, -004 | Not JUNCTION's; not examined in this pass. RIFT-B-021 has been in no review: next in turn takes it |

## 5. Optimizations

None done: with no runner here no cost can be measured, and the charter allows no number that was not.

Proposed, each for the build session's own measurement:

- **O1. Rest when the injection is over** (2P-B2): `n > 4800` becomes "the injection's length has passed" in
  `live.py:632,635` and the program's rest test. Saves up to 68 of a short CLAP's 100 ms and 31 of a closed
  hat's, at a ringing block's cost each block. The sound: nothing under -72 dBFS is lost that is not lost
  today; needs the likeness run on CLAP (its claps' gaps must not rest the voice: the reason the floor was put
  there). About two hours.
- **O2. The L2 copy out of the first voice** (2M-C1): done in the walk before any note. Takes about 10,000
  cycles off the first sample voice's first block. Under an hour.
- **O3. The expectations from each type's own worst panel, measured now** (2E-C1): no code, `rprof` six times;
  gives back up to a quarter of what a strike asks.

## 6. For the build session

1. `scripts/gate_sharc.py:97`: `assert all(s in want for g in GROUPS for s in g)` after `want` (RIFT_GONE's
   names are filtered out of GROUPS already at line 94). A step named and not known then fails the gate (2X-B2).
2. `dcrush`: print `short` by first run and by count, eased and not; keep the stricter if it passes; add the
   control for it and for the two-tracks check (2X-B1). Add the reporter's own case for Q-R-2 (one CLAP track
   alone, 24 hits, each at its full length).
3. A test for `c540f4df`: the twelve (type, knob) pairs at 127 each differ from the default (2K-B1); then TOM's
   LAYER, or the manual's sentence (`gen_rift_manual.py:944`).
4. `sampler/live.py:156`: seed the DDR copy only (2M-C2).
5. `perc/dsl.py:389,396`: refuse a post-modify through I0, I3, I5 in run mode unless asked for (2J-C2).
6. A DSL test with JUNC 64 on each type (2J-C1).
7. `test_waverider_dsp`: nothing else laid out in `SMP_TABLES_L2 .. +6,168` (2M-C1).
8. `TAKEN-v0.48.md` still says G-B3 and the carried O1s are deferred to v0.50; `ec4d8103` and `856fb0a1` took
   them in v0.49. `TAKEN-v0.49.md`'s H-C3 (four `rcost` numbers) is in the ledger now. And this report's items
   want their rows.
9. `CLAUDE.md`'s two feedback rules send every session to the bench's `feedback/LATEST.md`. By QA's own note of
   2026-12-05 neither bench has that folder, and a scheduled run cannot read the bench at all (this is the
   second review to be refused). The assessment reached this pass only through the owner's project.

## 7. Not checked

- Anything bit for bit against the DSP program, and every cycle count: no Machinedrum file, no runner. The
  fast edge, `probe_fast`, `read_knobs` and `vcopy` were read, not run.
- `fascia.asm` and `smp.asm` (generated; 27,000 lines of diff) and the objects' contents; only their sizes.
- The fixes taken from the first report (`c1c649b9`, `7dac2058`, `ff01c3ae`): their diffs were read and match
  what `TAKEN-v0.49.md` says; none was run.
- The ColdFire side: no ColdFire source changed in this range (the version in `waverider_code.json` only).
- The manual's and the quick guide's pages as drawn; the screens (no screen changed).
- Whether DDR keeps the link's tables across a warm restart (2M-C1), where the readout's TRK and WORST come
  from (2S-B1), and CLAP's trig path on the ColdFire (2Q-B1).
- The bench and its `TAKEN-*` files: refused. SILT, the recorder, saved data: not this pass.

---

# Review of v0.49 (METAL: HAT's pages 2 and 3; CHORUS chains; four machines' tables over the link)

`rc/v0.49` at `fe4ce2cd`. No message came with the firing (2026-12-05, 10:22 UTC); `rc/v0.49` is the newest
`rc/*` with no review. The last released tag is `v0.47`; v0.48 was reviewed (`REVIEW-v0.48.md`, decisions in
`TAKEN-v0.48.md`), so Part 1 reads the four commits from `1f94db2b` (`rc/v0.48`'s tip) to `fe4ce2cd`:
`route/program.py`, `chorus/`, `junction/live.py` and `program.py`, `fascia/program.py`, `waverider/dsp.py`,
the runner's chorus and junction steps, five tests, the manual.

**Fired again (2026-12-05, 10:46 UTC)** with the build session's line: v0.49, `rc/v0.49`, `fe4ce2cd`, last
released tag `v0.47`, the diff to be read from `rc/v0.48` at `1f94db2b`. The same commit (`rc/v0.49` has not
moved) and exactly the range this report read. No second pass, nothing new: the report stands as pushed
(Part 1 at `3e220e4e`, Part 2 at `9a0f1953`).

**How it was done: by reading, and by running what runs here.** This scheduled run was given `DN2-Rift` only
(`DN2-Rift-bench` refused: a run cannot add a repository), so the users' reports could not be read. No SHARC
runner, no emulator, no stock firmware, no Machinedrum file (so `test_junction_program`, `test_chorus_program`
and CHORUS's model do not start here). Run here:

- JUNCTION's model (`junction/live.py`), rendering HAT with PULS, LEAK, OPEN and MORPH moved;
- the route routine in the DSL's own interpreter (`perc.dsl`, `Prog("run")`), its executed steps counted on
  `rc/v0.48` and on `rc/v0.49`; `route.program.closure`; `test_route_program` (7 pass, 2 need the MD file);
- the objects' sizes in `sharc_code.json` against `rc/v0.48`.

**No cycle was measured.** "Steps" below are the DSL interpreter's (one emitted statement each), not cycles on
the unit's cost model. Every finding says "read" or "run", and each "read" names the run that would settle it.

## 1. Headline

Nothing found that could harm a unit or lose data: the change is DSP code, the DSP's tables chunk and tests;
no saved format moved; a loop that does open (R-B1) is bounded by `sanitize` (a block at 64 or over is zeroed).

Four things a player would meet, the first two new in this release:

- **H-B1. A HAT hit leaves its page 2 and 3 words in the slot, and the next SNARE, CLAP or CYMBAL on that
  track plays through them.** The ten new words (crush, low-pass, ring, sweep, the unfiltered layer, QNTY's
  gain) are reset only by HAT's own trig. A track whose TYPE goes from a HAT with AVAL, SLEW, CHAOS, MORPH,
  LAYER or QNTY moved to SNARE (WIRE over 96), CLAP (REBD over 64) or CYMBAL (RING over 96) keeps the hat's
  crush, low-pass, sweep and ring on the new sound until the machine itself is changed. What it sounds like
  depends on what the track played before. The model resets them at every hit, so **here the DSP is not its
  model**, and no test goes from one type to another.
- **H-B2. PULS's repeats never sound on a short hat (run).** A voice ends 100 ms after its trig once a block
  is under -72 dB, whether a repeat is still due or not. Echo on a closed hat (OPEN 0), or with LEAK under
  about 60: 0 of 3 repeats. 15 of 36 panels tried lose at least one. The lost repeats are not quiet ones: with
  the voice kept on they come at 0.24, 0.13 and 0.07 of full scale.
- **R-B1. CONTACT is outside the loop rule, so a loop v0.47 and v0.48 refused is open again.** CONTACT has
  SRC T1..T16 too and writes no CS. CONTACT on T1 taking T2 and CHORUS on T2 taking T1: v0.47's rule made
  CHORUS read nothing (T1's FX ran); v0.49's UP does not know CONTACT reads T2, so CHORUS reads T1. CONTACT
  is x 1.0 at its defaults and x 5.06 at GAIN 127, LEV 127. The manual's new line says no route and SRC can
  feed back.
- **L-B1. FASCIA, CONTOUR, SPALL and CONTACT are now silent until the link's tables are in, and for good if
  the link is dead, with nothing on their pages.** Until v0.48 these four played with no link at all. From
  v0.49 every RIFT walk machine waits on one word, and the only place that says NO LINK is the recorder's box.

And one carried: v0.48's G-B3 (CLAP and TOM a block and a fade under K2), 2-B1, 2-C1 and O2 were deferred "to
v0.49" in `TAKEN-v0.48.md`; none is in `rc/v0.49` (no change under `perc/`). They need a new line.

**Part 2** took LIGATURE whole (section 4), next in turn since v0.43 and read by no review before: a third of
the factory wirings' setting knobs have a quarter or more of their travel dead (and EDIT cannot move a
setting's base); FUNC + NO in EDIT, stock's reload gesture, empties a block with no way back; a wiring without
an envelope never lets its voice rest. (Pushed as a second commit, 24 minutes after the firing; Part 1 was on the branch at 15.)

## 2. Findings

### H-B1 (B; read). The hat's page 2 and 3 words outlive the hat: the next layer on the slot plays through them

- `junction/program.py:61`: ten new words in the slot's METAL block: `slw sly msw dw rmx crush chc chx qa qg`.
- They are set in one place, `hat_pages` (`program.py:730`), called only from `metal_hit` (`:727`), HAT's trig.
- They are read by every layer, not only HAT's: `dw`, `slw`, `crush` in the layer's sample code (`:957-976`,
  shared by SNARE's noise, CLAP's hands, CYMBAL's plunk and HAT); `qg` and `rmx` in the oscillators (`:921-925`:
  HAT and the plunk, `mosc` 1); `msw` at the head of every block while a layer is on (`:1402-1405`).
- The other three trigs go through `layer_words` (`:841`), which resets `hold hc si snx fenv fk sfin` and the
  filter words and none of the ten. The trig itself clears only `mnq` and `mon` (`:642-643`). `fresh` (`:428`)
  zeroes them, but runs only when the slot's magic is gone (a machine change).
- The model is clean: `live.py:308` gives every `Hit`, of every type, `slw msw dw rmx = 0`, `crush = 1`,
  `qa qg = 0`, and `Voice.trig` clears `chc chx sly` (`:478-480`).

So after one HAT hit with AVAL 127 on a track, a CLAP (REBD over 64) struck on the same track without a
machine change has its hands sampled at a fortieth of the rate; with SLEW it is low-passed at the hat's
cut-off; with MORPH a CYMBAL plunk's partials sweep six octaves in 0.1 s (H-C2); with QNTY under 64 or CHAOS
the plunk's oscillators are scaled and ring-modulated. How a player gets there: TYPE turned on a JUNCTION
track; a pattern change where the track stays JUNCTION and its TYPE differs (the usual drum kit); a sound or
parameter lock on TYPE. It does not clear by itself: only a HAT hit with the knobs back at their defaults, or
another machine on the track, puts it right.

Not run (the DSL bench needs the MD file here). The case: `B.compare` with the knobs HAT (AVAL 127, SLEW 100,
CHAOS 127, MORPH 0, LAYER 127, QNTY 0) for the trig at block 1 and CYMBAL RING 127 (then SNARE WIRE 127,
CLAP REBD 127) for the trig at block 20, 40 blocks: bit for bit `live.Voice`. As the tree stands it should
fail from block 20: that is its negative control. The same panel pair belongs in the runner's junction step.

The fix is a move, not new code: the reset at the top of `hat_pages` (`:734-737`: the eight `fz`, `crush = 1`,
`chc = 0`) into `layer_words`, which `metal_hit` already calls just before `hat_pages`.

### H-B2 (B; run: the model). PULS's repeats are lost when the hit has gone quiet: the voice ends first

`live.py:634` (`program.py:1465`): `if self.n > 4800 and peak < IDLE: self.on = False`. PULS's repeats are
due at up to 250, 500 and 750 ms (`live.py:372-386`). A hat that has decayed under -72 dB by 100 ms is ended
and its repeats never fire. Run here, `live.Voice`, one trig, 1.2 s, the rest of the panel at its defaults:

| panel | repeats due (ms) | fired | voice ended |
|---|---|---|---|
| PULS 0 (echo) | 250, 500, 750 | 3 of 3 | (rings on) |
| PULS 0, OPEN 0 (a closed hat) | 250, 500, 750 | **0 of 3** | 149 ms |
| PULS 0, LEAK 40 | 250, 500, 750 | **0 of 3** | 125 ms |
| PULS 0, LEAK 0 | 250, 500, 750 | **0 of 3** | 101 ms |
| PULS 63 (echo), LEAK 0 | 83, 165, 248 | **1 of 3** | 117 ms |
| PULS 65 (roll), LEAK 0 | 58, 116, 174 | **1 of 3** | 101 ms |
| PULS 80, 100, 127 (roll), LEAK 0 | within 100 ms | 3 of 3 | 101..135 ms |
| PULS 0, LEAK 80; PULS 0, DEC 0; PULS 63, OPEN 0 | | 3 of 3 | |

Over PULS (0, 30, 63, 65, 90, 127) x LEAK (0, 64, 127) x OPEN (0, 64): **15 of 36 panels never fire a repeat
that is due.** Echo on a tight hat is the first thing a player tries with this knob, and LEAK (new beside it)
is the knob that makes the hat tight.

With the one condition added in a copy of the model (`and not (self.mon and self.si < h.ns)`), run here: PULS 0
LEAK 0 fires 3 of 3 at peaks 0.237, 0.132, 0.070 and the voice ends at 778 ms; PULS 0 OPEN 0: 0.249, 0.141,
0.073, ends at 857 ms; PULS 65 LEAK 0: 0.434, 0.328, 0.289, ends at 209 ms; a hat with no repeats ends when it
did (905 ms). In the program the same test is `snx` not -1 (`burst` keeps the next one's sample there). The
price: a voice waiting for an echo runs its blocks while silent, up to 750 ms; the network's own rest (`mnq`)
already takes most of that block's cost off. For the build session to weigh; as it is, the manual's line for
PULS ("an echo, 80 to 250 ms apart") is true only for a hat that is still ringing.

### R-B1 (B; read, and `closure` run). CONTACT's SRC is not in UP: CONTACT and CHORUS on each other loop again

- `contact/program.py:306-316`: CONTACT's SRC T1..T16 reads that track's block; the only source it refuses is
  its own track. No `cs`, no `up` anywhere in `contact/` (grep: 0).
- `chorus/program.py:268-283`: CS[mine] is written by CHORUS's render only; `route.deps` builds UP from
  routes (SRC) and CS.
- v0.47 and v0.48: CHORUS refused every source track whose FX machine ran (SINK | PREV). CONTACT is an FX
  machine, so CHORUS on T2 never read a CONTACT track: no CONTACT / CHORUS loop.
- v0.49, run here: `closure([0] * 16, cs, 0b11)` with CS[T2] = T1 (CHORUS on T2 asks for T1) and nothing for
  CONTACT on T1 taking T2: UP[T1] = 0, so "T2 in UP[T1]" is false and CHORUS on T2 **reads T1**. With T2
  routed into T1 instead, the same call refuses, as the manual says. The route is seen, CONTACT's SRC is not.
- Gain round the loop: CONTACT `level` run here: x 1.000 at GAIN 96 LEV 100 (its defaults), x 1.866 at GAIN
  110, x 5.056 at GAIN 127 LEV 127; CHORUS's own GAIN goes to the same +12 dB. One trip is one block (0.67 ms).
  CHORUS's test says of two choruses: "inf within 100 blocks at GAIN 127".

`sanitize` zeroes a slot's block at 64 or over, so it ends as a burst and a reset, not as harm to the unit; it
is still full scale in the phones. Two CONTACTs on each other loop the same way and always have (v0.32 on):
at their defaults x 1.0, a track routed into either one never dies away. That part is not new; the CHORUS half
is, and `gen_rift_manual.py`'s new **Loops** line ("no route and SRC can feed back") is untrue for both.

Not run (CHORUS's model needs the MD file). The case, for the runner's chorus step: slot 0 CONTACT SRC T2,
slot 1 CHORUS SRC T1, both GAIN 127: read on the first block, nothing from the next on; its control, the tree
as it is: track 1's block is not zero at block 3.

The fix: CONTACT's `track()` writes CS[mine] = 1 << s and refuses when mine is in UP[s], the same eleven
statements CHORUS's override has. `HG` is `CNP.CG`'s subclass, so the rule can sit once in CONTACT's `track()`
and CHORUS's copy goes: fewer bytes than now, not more. `contact/live.block` takes `deps` as CHORUS's does.

### L-B1 (B; read). Every RIFT machine now waits for the link's tables, FASCIA included, and no page says so

`fascia/program.py:4113, 4158, 4166, 4182`: `tables_in(p, notready)` for FASCIA, CONTOUR, SPALL and CONTACT.
`notready` (`:4203`) writes 32 zeros and turns the voice off. The word is `LINK_READY_DDR`, written by the
ColdFire after the last table chunk checks out (`link.c:1069-1082`, `:1416-1419`).

Before v0.49 the first sound of a FASCIA-first firmware did not depend on the sample link. Now:

- a note struck before READY is lost whole (the voice is turned off, so a held note does not come in late);
- with the link dead (the gate's `link16-dead` case: four seconds, then seven tries three seconds apart, then
  the loader stops) all ten RIFT machines are silent until the next power-on, and stock's machines play;
- the screen: `smp_tables` is read nowhere outside `link.c`. The one sign is the recorder's box
  (`smp_page.c:3562`, NO LINK / TO DSP). A FASCIA page over a silent track shows a normal page.

This is the charter's "what can never be seen", and it has been raised twice: v0.41's L-C1 (taken as a line in
the notes) and v0.42's B3, deferred to v0.43 with a plan ("measures the wait in the boot step and either sends
the tables before `BLK_READY` and the probe or shows a word on the page while `smp_tables != 2`").
`TAKEN-v0.43.md` to `TAKEN-v0.48.md` do not mention it again, and neither half was done. The new evidence is
that it is now FASCIA: v0.49 makes it the whole instrument.

The order at power-on is the larger half (`link.c:2834-2862`): nothing is sent until `BLK_READY` (the +Drive's
block device is up), then the DSP's RAM check (0.7 s, or four seconds with no verdict), then the library's
index and the project's pool (`smp_lib_boot`, `smp_pl_boot`), and only then `smp_load`, which starts the
tables. The tables come from the ColdFire's own RAM (`TABLE_LOAD`) and need none of those. So from v0.49 the
synth's first sound waits behind the sample library's housekeeping, and **a +Drive that does not come up
means no RIFT machine ever sounds**: `smp_boot` never passes its first line. v0.42's first remedy (the tables
before `BLK_READY` and the probe) removes that dependence and is the one to take. Not measured here and worth one number in the ledger: the
time from power-on to READY on the unit (the tables are 86.5 KB, 2.3 KB more than v0.48). Cheap and in the
owner's rules (a value only where it is needed): while `smp_tables` is not 2, the RIFT machine pages draw
LOADING (then NO LINK once the loader has given up) where the machine's name is. A question for the dead-link
step: does it assert what a FASCIA track does (silence, no fault) and what its page shows?

A second question, read only: nothing found that clears READY when the DSP starts (`ddr_spans` has no span on
it; the DSP only reads it). If the DDR keeps its contents over the restart that follows an update, a unit
coming from v0.48 has READY set over v0.48's area, where +0x14940 (FASCIA's tables now) was never written,
until the ColdFire has sent the new tables. FASCIA would play from an empty `note` table for that moment
(`sanitize` bounds the result). The same was true of every earlier move over the link; FASCIA is the first
machine likely to be sounding. One store of 0 to READY in the DSP's init, or the ColdFire sending READY = 0
first, closes it.

### R-C1 (C; run: steps). `deps` runs for every player with an FX track, every block, loop or not

`route/program.py:193`: `deps` is called on every pass of `wr_rz`. With no FX run it zeroes UP (54 steps). With
any FX run it does the whole closure, CHORUS SRC or not. Steps of `zero` in the DSL's interpreter, both trees:

| case | v0.48 | v0.49 |
|---|---|---|
| no FX ran, no routes | 545 | 599 |
| one FX track (CONTACT, or CHORUS on IN), no routes | 545 | **1,278** |
| one FX track, one track routed to it | 1,516 | **2,589** |
| four FX tracks, four routes | 2,953 | **5,043** |
| two CHORUS on each other | 545 | 1,966 |
| a chain of fifteen, or all sixteen in one loop | 545 | 6,678 / 7,111 |

UP is read by one thing: an FX machine whose SRC is a track, which sets CS that block. When every CS is 0
nothing reads UP next block, so the closure can be skipped (O1 below): the common cases go back to v0.48's
count plus the zeroing. Not on the unit's cost model: one `rcost` of `wr_rz` with one CONTACT track settles
what 733 steps are in cycles, and the ledger has no row for the routine.

### R-C2 (C; read). CS is the block's, not the patch's: two left-out CHORUS voices can open a ring of four

CS[t] is set when CHORUS t renders and cleared every block. A CHORUS the guard leaves out sets nothing, so the
next block's UP lacks its edge. One missing edge is safe (worked through for rings of two and three: the voice
that was out is still refused, the path through the others names it). Two missing, not next to each other, in
a ring of four CHORUS tracks: no path is left whole, and all four read each other on the next block. It needs
four CHORUS tracks in a ring and the guard leaving two out on the same block, so it is graded C; `sanitize`
bounds it. Keeping CS[t] while t is in PREV (cleared when its FX has not run for two blocks, as SINK | PREV
already means) removes it. No case in `test_route_program` leaves a CS out.

### G-C1 (C; read, arithmetic). No test lets an echo fire, and the SHARC runner lets no repeat fire at all

- The runner's three new HAT cases (`sharc_waverider_m5.py:5632-5634`) run `n = 20` blocks (13 ms) with trigs
  at blocks 1 and 12. "HAT page 3 moved (QNTY 30, roll, MEM)" has PULS 110: repeats 538 samples apart (17
  blocks), so the first is due at block 18 after the first trig and block 29 after the second: outside the run.
  "(QNTY 120, echo, sweep down)" has PULS 20: 197 ms. **No repeat is ever rendered on the SHARC.** MORPH runs
  19 blocks of its 150.
- `test_v049_hat_pages_2_and_3_bit_exact` (36 blocks, trigs at 1 and 20): PULS 127 fires two repeats in the
  DSL; PULS 0 (250 ms) fires none. `echo()`'s spacing and its truncation to samples are executed by nothing.
- So H-B2 could not be seen by any test, and the repeats' samples (`st`, computed with `trunc` on the DSP and
  `int()` in the model) are compared only for the roll at 127.

Cases worth keeping: the runner's HAT with PULS 127 for 40 blocks, one trig (three repeats on the SHARC); the
DSL's HAT PULS 40 LEAK 30 for 700 blocks, one trig: three repeats heard (peak over 0.01 in the block after
each), with the control that the tree as it is fires none.

### H-C2 (C; run: the model). MORPH's range is six octaves in 0.1 s, not 1.3

`live.py:391`: "to 1.3 octaves in 0.1 s"; the factor is `exp2f(_c(k) * 0.04)` a block and a block is 0.67 ms.
Run: MORPH 0 moves the first oscillator -5.96 octaves in 150 blocks; MORPH 127 has all six at the cap
(`M_INC_MAX`, 0.499 of the rate: 23.95 kHz) inside 0.1 s. So over about 90 the metal is swept out of hearing
within the hit, and only the network and the noise are left. The owner asked for drastic and this is his to
hear; the comment is wrong, and the manual gives no range. If 1.3 was meant, the constant is 0.04 x 1.3 / 6.

### H-C3 (C; read). HAT's cost with its pages moved was not measured, and CYMBAL, SNARE and CLAP pay for the tests

Every layer sample now carries three more tests (`dw`, `slw`, `crush`), every oscillator sample of HAT and the
plunk a sign flip an oscillator plus two tests (`qg`, `rmx`), every block a test of `msw`: on the dearest
voice there is (CYMBAL's plunk, 94,606 at its strike in the v0.47 row). A HAT trig runs `hat_pages`: seventeen
tests at the defaults, and with every knob moved eight `exp2f`, three `expf`, two `sin_turns`, two `recip`.
`EXPECT["HAT"]` is 120,000 against 73,059 measured for v0.47, so there is room; but nothing in the commits or
the ledger says what the strike is now. `rcost` for HAT at its defaults, for the runner's two "page moved"
panels, and for CYMBAL RING 127: four numbers for the ledger's row.

### T-C1 (C; counted here). 809 bytes of the DSP image, 70 bytes of route's room, one word of its data

- DSP image 1,047,766 of 1,048,575 (the build session's number, in the commit): **809 to spare**, after
  moving four machines' tables out. `fascia`'s object 155,544 -> 159,404 (+3,860), `route`'s 1,070 -> 1,530
  (+460), counted here from `sharc_code.json`.
- `route.asm`'s room is 0x200b4000..0x200b46c0 (1,728 B) and the build wants the code + 128 under it
  (`dsp.py:731`): 1,658 used, **70 to spare**. Its words: 79 of the 80 to `perc.asm`'s 0x200b4800.
- H-B1's fix moves code; R-B1's removes a copy; H-B2's is one test. O1 below adds about six statements to
  `route.asm` (inside the 70) and should be weighed against them.
- What is left to send over the link is small (`ddr_spans` in RIFT: SHFT's sine and the pool's header). The
  image also carries zeros as data: `route.asm`'s 128 B pad and its 316 B of words (`dsp.py:733-734`), 444 B.
  The next feature of HAT's size (4.3 KB of objects) does not fit by moving tables. O2 of v0.48 (the age
  loop's 1,156 B) is still open and is now worth more than it was.

### Read, and found sound

- `deps` against `closure`: Warshall with the row of k taken before the pass over i; `test_deps_match_their_
  closure_and_clear_cs` (40 random cases) passes here. A ring of two or three with every CS present: all
  refused; a chain: read. CS written "read or not", so a refused pair does not flicker back in.
- UP and CS before their first write: the words are loaded as zeros (`dsp.py:734`); `none_ran` leaves CS, and
  the next closure reads CS only for tracks in SINKS, then clears it: one block at most.
- The link's layout: FASCIA's, CONTOUR's, SPALL's and CONTACT's after the sample machines' (+0x14940,
  +0x14E00, +0x14F80, +0x15100), `link_tables` refuses an overlap or the WIRE area, the test checks each
  table's bytes and that none is still a DDR span.
- Readers of the moved tables outside their own branch: none found (`grep` of `.tables` over every program:
  GLASS, the reverb, the guard and route do not use FASCIA's; every walk branch has its `tables_in`).
- HAT at its defaults: every new word is written only under its knob's test, and the sample code's new
  branches are skipped at 0 / 1; `QNTY` under 64 gives 1..5 oscillators, never 6 or 0; MEM's draws come after
  `fewer` in both; POL alone sets one burst and `snx` -1 after it.
- The manual says a saved HAT with these controls moved sounds different now. It does; it is said.

## 3. Time and memory

The ledger's row is in this commit (`docs/qa/LEDGER.md`): the image and the two objects above, the route
routine's steps. **No JUNCTION step and no cycle was measured for v0.49** (no runner here); H-C3 names the
four that are missing.

## 4. What nobody asked

**The subsystem: LIGATURE, whole, from the player's seat.** It has been "next in turn" since v0.43's review
and no review had read it (v0.44 to v0.48 took routing, ANALOG 2, the recorder twice and the guard, each for
its release). Read: `ligature/live.py` (all), `machines.py`, `csrc/sampler/lig.c` (all), the labels and the
EDIT screen's drawing in `smp_page.c`, the rest rule and the fault test in `program.py`, `pools.c`'s wiring
hooks. Run: the model, as below. **Next in turn: SILT's unread remainder, then saved data and project
changes.** The users' reports could not be read in this run (the bench was refused), so no complaint is named
with its cause and none is listed as unexplained: that part of the charter was **not done**.

### 2-B1 (B; counted here). A third of the factory wirings' setting knobs have a quarter or more of their travel dead

Pages 2 to 4 are offsets: the value is clamp(the wiring's own setting + knob - 64, 0, 127) (`live.py:369-370`),
shown -64..+63. The EDIT screen's eight knobs are BLK, TYP, INA, AMA, INB, AMB, MOV, OUT (`lig.c:162-202`):
nothing there, or in the BLOCK view, changes a block's two settings. A block the player adds starts at 64 /
64 and has its whole range. Every block of the factory wirings, which is all 128 slots of a new project,
keeps the setting WEFT gave it, and the knob runs off the end of the range on one side.

Counted over the 13 factory wirings' 152 settings: **3,273 of 19,456 knob positions change nothing (17 %); 53
settings have 32 or more dead positions; 27 have 60 or more; 10 have 64** (the setting is 0: the lower half of
the knob does nothing, the upper half reaches 63 at most). On INIT, the patch a new LIGATURE track plays:

| knob | the wiring's setting | dead positions | what cannot be reached |
|---|---|---|---|
| 2 RISE (SLOPE) | 4 | 60 (the display counts -64 to -5) | above 67: the long attacks |
| 3 RES (LP) | 30 | 34 | above 93 |
| 3 CUT (LP) | 50 | 14 | above 113: INIT's filter never opens past about 9.5 kHz |
| 1 SHAP (WAVE) | 85 | 21 (at the top) | below 21 |

A player meets it on the first patch: a knob that turns, a number that counts, and no change. Stock's knobs
stop where their range stops. Two ways, either small: (1) the page shows the setting itself (0..127, the
clamped value) while the knob is turned, so the stop is seen; (2) the BLOCK view (YES twice: it already shows
the two settings by name) lets two knobs move the wiring's own settings, so a range can be put where it is
wanted. The only way to re-base a setting today is to turn TYP to none and back (`lig.c:173-183`: a new
block's settings in the middle), which loses what the block was set to.

### 2-B2 (B; read). FUNC + NO in EDIT empties the block at once, with nothing to bring it back

`lig.c:261-262`: `if (code == K_NO && func) empty_block();`: the block's type, both cords, both amounts and
both settings are zeroed, sent to the DSP and marked for the project's list (`edited`, `:145-150`; the list
two seconds later, `:282-283`). There is no question, no undo and no copy of the wiring as it was when EDIT
opened; a slot cannot be put back to its factory wiring either. On stock FUNC + NO is the reload gesture:
the hand that wants "put it back as it was" is the one that empties the block. EDIT also takes YES and NO
with FUNC held (`:256-266`), so stock's FUNC + YES there turns the BLOCK view.

Not run. Smallest: the wiring's 25 words kept when EDIT opens, and FUNC + NO puts them back (stock's meaning:
reload), with emptying a block on TYP turned down to "----", which already does it. Or stock's own YES / NO
question before `empty_block`.

### 2-B3 (B; run: the model). A wiring with no envelope never rests: its voice runs for good behind a closed AMP

`live.py:410-413` (`program.py:1792-1798`): a voice rests only when the gate is shut **and** its own output
has been under 1e-4 for 16 blocks. A wiring whose OUT does not fall with the gate never gets there. Run: slot
0 made PHASE > WAVE > OUT (the first thing built on an empty slot), a note of 100 ms, then 2 s more: the
voice is still on, its output at 0.22. Nothing ends it but another machine on the track: a PATCH change
resets the blocks and leaves the voice on.

Stock's AMP page after it closes the sound for the ear, so the player hears a normal note. The DSP runs the
wiring every block from then on, on every track that played such a wiring once, the pattern stopped or not,
and the guard counts each as a sounding voice. LIGATURE's worst block in the ledger is 39,400 (a rested slot:
2,560). This is v0.27's note-less SMEAR voice again (the charter names it), on the machine whose point is
that the player builds the voice. The thirteen factory wirings all rest (run: 10 ms to 1.9 s after the note's
end at their defaults; DX BELL later than 4 s, its own release).

Not measured: the cycles such a voice costs, and whether stock's AMP level for the slot can be read where the
walk runs. If it can: rest when the gate is shut and stock's envelope for the track has ended. If not: the
EDIT screen can say it (a wiring with no SLOPE, ENV, SLEW or VCA between a source and OUT shows DRONE).

### 2-C1 (C; read). LIGATURE's floor was measured on a factory patch; EDIT allows twelve of any block

`fascia/program.py:140-146`: `LIG_FLOOR = 44,000` is 37,690 x 1.15, the heaviest of the factory wirings.
`live.py:113` asserts "two modal bodies a patch at most" over `PATCHES` only; `lig.c`'s TYP knob (`:173-183`)
and `decode` take any type in any block. Twelve SKIN or BAR blocks (six modes each, with `exp2f` twice,
`expf`, `sin_turns` twice and `recip` a mode in their setup), or twelve DUST blocks with a cord on A (`exp2f`
and `recip` a sample), are a wiring the floor was never measured on. The floor is what the guard expects of a
strike's first block. One `rcost` of each settles whether a player's wiring can start a block the guard
thinks fits and does not. If it can: the floor from the wiring (blocks x a per-type cost, made when the
wiring is decoded), or a cap in EDIT with a word on the screen.

### 2-C2 (C; read). 128 slots, 13 sounds, no names

`lig.c:93-106`: a new project's slot k is factory patch (k x 13) >> 7: ten slots of each. PATCH shows 1..128
(`machines.py:35-38`, `CHOICES` empty); the names exist (`PATCH_NAMES`, `BOX`) and are drawn nowhere. Turning
PATCH on a new project: nine clicks with no change, then another sound, with no word for either. Stock's
lists have names. The factory name on page 1 while the slot still holds its factory wiring (compare 25 words)
and "USER" once it does not would cost a compare and thirteen strings already in the image.

### 2-C3 (C; read, a question). A LIGATURE sound is a slot number

The sound holds PATCH, the project holds the wiring. A sound saved to the +Drive, or a track copied to another
project, plays whatever that project has in the slot. The owner's decision ("we dont need presets") covers
presets, not this; the manual should say it where it says how sounds are saved, if it does not.

### Read or run, and found sound

- The fault test, run: every factory wiring with pages 2 to 4 at random (40 panels each, 520 in all, a note
  held 160 ms at five pitches): **no voice ended by the fault test**; 14 panels made no sound in that time.
- `decode` (`live.py:164-173`): a type not in the palette is no block, an input past the sources nothing, OUT
  past the last block the last; settings and amounts are clamped where they are used. Garbage in the WIRE
  area reaches no kernel. v0.40's V-C1 (the words kept first, decoded from the copy) is in place.
- The labels on pages 2 to 4 come from the wiring (`smp_page.c:1035-1050`: the block's character and its
  type's setting name), with the same block characters as the grid (1..9, A, B, C).
- EDIT lets go when the track or its machine changes (`lig.c:284-285`), and writes the list on closing.
- The filters, the modal bodies, IMPULSE, CHAOS and ENV each put a bad state right for themselves.

The charter's questions, for the diff:

- *Does stock already have this?* Stock has no track-to-track FX source, so the loop rule is ours alone.
  Stock's machine pages do not go silent for a missing table; ours now all can (L-B1).
- *Measured or assumed?* The -72 dB / 100 ms end of a voice was measured for a single hit (v0.43's J-B2) and
  is assumed for a hit with repeats (H-B2). `EXPECT["HAT"]` 120,000 was measured before the pages (H-C3). The
  closure runs on the assumption that someone reads UP (R-C1).
- *The first five minutes with the new pages:* turn PULS on the init HAT: an echo, good. Close the hat (OPEN
  down, or LEAK down, the knob beside it): the echo is gone, with no sign why (H-B2). Turn TYPE to CLAP to
  try the next drum: it carries the hat's AVAL (H-B1).
- *What can never be seen:* L-B1; and H-B1, whose result depends on the track's history.
- *Tested by the session that built it:* G-C1. Both B findings in HAT sit exactly where its tests do not go:
  a second type on the slot, and a repeat after the hit has gone quiet.
- *A simpler way:* the loop rule in one place for both FX machines (R-B1); the HAT resets in `layer_words`.

## 5. Optimizations

None is committed: nothing here can measure a cycle or assemble `route.asm`, and the charter wants both.

**Proposed, O1: skip the closure when no FX machine asked for a track (R-C1).** `_deps` only when the OR of
CS[0..15] is not 0; otherwise UP = 0 as `none_ran` does. Simplest: CHORUS's (and CONTACT's, R-B1) render ORs
its bit into one more word, CSANY, cleared with CS; that is the 80th word of the 80. `closure()` gets the same
first line (`if not any(cs): return [0] * 16`). Expected, in the DSL's steps measured above: one FX track
1,278 -> about 610; one FX track with a route 2,589 -> about 1,580; a player with a CHORUS on a track pays as
now. What changes: a track routed into an FX track whose FX then starts to take it as SRC is read for one
block before it is refused (now: refused from the first). One block cannot run away. Size: under an hour with
the runner. No sound change otherwise, so no renders.

Carried and still open: v0.48's O2 (the age loop, 1,156 B), v0.46's and v0.47's O1 (JUNCTION's later blocks).

## 6. For the build session

1. H-B1: move the ten resets from `hat_pages` (`junction/program.py:734-737`) into `layer_words` (`:841`);
   the DSL case and the runner case (HAT with pages moved, then CYMBAL / SNARE / CLAP on the slot).
2. H-B2: the voice stays on while a burst is due (`live.py:634`, `program.py:1465`: `snx` not -1); the
   700-block DSL case; or, if the cost is not wanted, the manual says an echo needs a ringing hat.
3. R-B1: CS and the UP test in CONTACT's `track()` (`contact/program.py:306`), CHORUS's copy removed;
   `contact/live.block(deps=)`; the runner's CONTACT / CHORUS case; until then the manual's **Loops** line
   and the 0.49 note should not say "no route and SRC can feed back".
4. L-B1: LOADING / NO LINK on the RIFT machine pages while `smp_tables` is not 2; READY cleared at the DSP's
   start; the time to READY measured once.
5. G-C1: the runner's PULS 127 case over 40 blocks.
6. H-C2: `live.py:391`'s comment (or the constant), and MORPH's range in the manual.
7. H-C3: four `rcost` numbers into the ledger.
8. `TAKEN-v0.48.md`: G-B3, 2-B1, 2-C1, O2 and the carried O1s say "deferred (v0.49)"; a line each for where
   they are now. G-B3 is a B a player meets every bar under load.
9. `docs/routing.md:25`: "CHORUS on track t reads nothing from SRC s when t is in UP[s]": add that CONTACT
   is not covered, or cover it.
10. L-B1's larger half: the tables sent before `BLK_READY`, the probe and the library (v0.42's B3, never
    closed), so no RIFT machine waits on the +Drive.
11. LIGATURE (section 4): the setting shown as it is, or the BLOCK view moving it (2-B1); FUNC + NO as stock's
    reload (2-B2); the rest rule for a wiring with no envelope (2-B3); `rcost` of twelve SKIN and of twelve
    DUST against `LIG_FLOOR` (2-C1); the factory name on page 1 (2-C2).

## 7. Not checked

- Anything on the SHARC or in the emulator: no runner, no emulator, no stock file. The gate's steps were not
  run; the full gate was not run (it is not the review's).
- H-B1 and R-B1 were read, not run: the DSL benches and CHORUS's model need the Machinedrum file.
- Cycles: none. The image's 809 bytes are the build session's number.
- The ColdFire side: `waverider_code.json` changed (the tables chunk and the version); the chunk's size, the
  image's spare bytes and the time to READY were not measured. No `csrc/` C file changed.
- The screens: no page changed in this release; HAT's pages 2 and 3 keep their names. Not looked at in the
  emulator.
- The users' reports (the bench).
- LIGATURE on the DSP and on the screen: the model and the C were read and the model run; `program.py` was
  read only at the rest rule and the fault test, and no page was looked at in the emulator. Its cost was not
  measured. FUNC + NO as stock's reload is from knowing the instrument, not from reading stock's code here.
