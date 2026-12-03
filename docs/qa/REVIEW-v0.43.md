# Review of v0.43 (JUNCTION in DIGIDRUM's place, SPALL's resonators held under Q 700, v0.42's review items)

`rc/v0.43` at `cd2ac99f`, against `rc/v0.42` at `59dc8ebb` (reviewed three times on `qa/v0.42`; the last released
tag is v0.41). The task was fired with no line after it: `rc/v0.43` is the newest `rc/*` with no review. Started
04:25 UTC 2026-12-03; this first commit holds Part 1 and Part 2.

**How it was done.** By reading, and by running the models in this session: `dnfw.junction.live` (the float32
model) and `dnfw.junction.program`'s run mode beside it (`junction/bench.py`). **No emulator, no SHARC runner, no
`rprof`, no gate step was run here**: the emulators are pinned in the private bench, and this run could not be
given that repository (a scheduled run cannot add one). So: **no cycle figure on the unit's cost model in this
report is mine.** Where cycles appear they are the source's own comments, named as such. My counts are *the DSL
run mode's executed instructions* (`Prog.steps`), a ratio between panels, not cycles.

**The users' reports were not read** (the bench again): Part 2's third duty, every recurring complaint with its
cause, is not done in this pass. See "Not checked".

## 1. Headline

Nothing found that could harm a unit or lose data. JUNCTION's program is its model bit for bit on every panel I
threw at it (3,600 random panels, 0 mismatches, 0 non-finite). Three things a player will meet, all JUNCTION's:
**one page-4 choice makes a drum silent with nothing on the screen** (TOM with PICK FLUX: -180 dB); **a cymbal
hit keeps its voice running for more than 8 seconds**, most of it under -40 dB, at the most expensive ringing
cost of any drum; and **the guard's "heaviest panel" is not the heaviest**: JUNC TRANS alone adds an eighth to a
CYMBAL strike, and four of six types can strike above their expectation's margin. An old DIGIDRUM track can
also open far quieter than the manual's "nearest type" suggests (J-B4). SPALL's new Q limit removes up to the
top half of RING's travel on high resonators (S-B1): for the owner's ear.

## 2. Findings

### J-B1 (B, measured in the model). One page-4 choice silences a drum, with no sign

`junction/live.py:134` (PICK FLUX: `pv` and `pj` zeroed, only the junctions' flow is heard). A type whose network
has few conducting junctions then has nothing to hear. Each type at its defaults, one page-3 or page-4 setting
changed, 0.1 s, peak against the default's -5.6 dBFS:

| type | setting | peak |
|---|---|---|
| TOM | PICK FLUX | **-180 dB** (silent) |
| KICK | PICK FLUX | -35 dB |
| HAT | BEHV COLL | -27 dB |
| HAT | POL 127 | -27 dB |

(SNARE, CLAP, CYMBAL: no single setting 20 dB or more down.) TOM and KICK have one junction of 7 and of 5
(`tables.BASE[..]["tr"]`), so FLUX hears almost nothing. The voice still runs and costs its time; the page shows
nothing wrong; a player turning PICK hears the drum vanish at one detent. Combined settings go further: pages 3
and 4 all at 127 give KICK -103 dB and SNARE -119 dB; all at 64 give KICK -30 dB, SNARE -32 dB.
*Fix, one of:* FLUX keeps a share of the type's own pickup (as `amt` is built from it, `live.py:132-136`); or
the tables' search is given a floor (every single choice within, say, 12 dB of the default, a test in
`test_junction_program.py` beside "the model stays bounded", which today checks only the ceiling).
`test_the_model_stays_bounded` asserts `<= 0.9`; nothing asserts a drum sounds.

### J-B2 (B, measured in the model; the cycles are the source's). A voice runs for seconds after it is inaudible

`junction/live.py:28` and `:319` (`IDLE = 1e-5`, -100 dBFS, checked after 0.1 s), `program.py:1033`. Defaults,
note 60, velocity 127, the last block whose peak passes each level:

| type, DEC | over -40 dB until | over -60 dB until | over -80 dB until | rests at |
|---|---|---|---|---|
| HAT, 64 | 0.011 s | 0.027 s | 0.19 s | 0.58 s |
| SNARE, 64 | 0.21 s | 0.42 s | 0.83 s | 1.47 s |
| KICK, 64 | 0.67 s | 1.08 s | 1.46 s | 1.54 s |
| KICK, 127 | 4.7 s | 7.6 s | 10.1 s | 10.2 s |
| CYMBAL, 64 | 0.32 s | 5.4 s | past 8 s | **not within 8 s** |
| CYMBAL, 127 | 0.40 s | past 14 s | past 14 s | **not within 14 s** |

(CLAP and TOM not timed.) The default HAT is under -60 dB for 95 % of the time its voice runs. The default
CYMBAL is under -40 dB after a third of a second and then holds its voice for more than 8 s; the source puts a
ringing CYMBAL at "about 79,000" cycles a block (`program.py:1154`, the build session's rprof), an eighth of the
666,667-cycle frame, for a tail 35 dB or more under the hit. Under load that is time other voices are left out
for. -100 dBFS is the house value (DIGIDRUM's, FASCIA's), **assumed, not measured for this engine**: DIGIDRUM's
envelopes fell through it quickly, a charge network with small losses does not.
*Proposed (not done here: no cost model to prove the saving):* the rest test at about -72 dBFS for this engine,
or on the network's stored energy (`en`, already summed every block in `_coefs`) so a tail that only a probe
choice hides also ends. One constant changes model and program together (`k(LV.IDLE)`). Size: under an hour
with the runner; it wants the owner's ear on CYMBAL's tail (is the -40 to -60 dB ring meant?).

### J-B3 (B, measured as instruction counts, not cycles). The guard's heaviest panel is not the heaviest

`junction/program.py:1149-1156`: EXPECT is each type's strike on "the type's heaviest panel (QUAL NORM, LAYER,
DIFF and DEC full)" plus a seventh. Page 4 was left at its first choices. The program's run mode, strike block,
executed instructions, that panel against 600 random panels a type (extremes favoured, random notes,
velocities and retriggers):

| type | the guard's panel | worst found | ratio | the margin EXPECT allows (source's rprof) |
|---|---|---|---|---|
| KICK | 39,354 | 41,631 | x1.06 | x1.146 |
| SNARE | 57,756 | 66,202 | **x1.146** | x1.141 |
| HAT | 67,172 | 81,454 | **x1.213** | x1.139 |
| CLAP | 63,176 | 74,184 | **x1.174** | x1.137 |
| CYMBAL | 87,475 | 102,922 | **x1.177** | x1.145 |
| TOM | 47,281 | 52,307 | x1.11 | x1.150 |

One knob at a time on the guard's panel: **JUNC TRANS** adds 10,491 to CYMBAL (12 %), 7,772 to HAT, 6,940 to
CLAP, 4,372 to SNARE (the reciprocal per junction per sample, `live.py:293`, `program.py:1060`); PULS 127 adds
1,156 to 1,328; INJ and PICK choices 300 to 1,700; TOM's TOPO BRDG 2,805 (8 edges against AUTO's 7). TRANS
costs on every ringing block too, which the voice's own last cost then covers; the strike is what the
expectation must cover and does not. If instructions track cycles, a HAT, CLAP or CYMBAL struck on such a panel
runs 3 to 7 % of a strike past what the guard allowed for: a few thousand cycles, on the strike block only. Not
a harm; it is the guard's one promise, on the machine whose strike is now the largest the source records.
*Fix:* rprof each type again with JUNC TRANS, PULS 127, PICK and INJ off AUTO (TOM: TOPO BRDG), or simply take
the worst of a seeded random set as `rcost`'s panel; my worst panels are in the appendix. `dstress` and `rcost`
use the same too-light panel (`sharc_waverider_m5.py:6573`, `:5526`).

### J-B4 (B, read; the levels measured in the model). An old DIGIDRUM track's pages 3 and 4 are whatever was there

`csrc/sampler/rec.c:1049-1057` and `:1251-1253`: a machine's defaults are written only when it is picked in
MACHINE SEL from another type (`was != M->type`), and only its own `n` controls. DIGIDRUM had 16; JUNCTION has
32, and "pages 3 and 4 [ride] the next sixteen [records]" (`junction/machines.py:8`). So a project saved with a
DIGIDRUM track opens with JUNCTION's QNTY..DIFF and TOPO..BEHV on values nobody chose: stock's commit defaults
for those records, or FASCIA's, ORGAN's or SILT's if the track was one of those before. `names.py` took care
that pages 1 and 2 land well; nothing covers 3 and 4. What that can do (J-B1's numbers): all 64, KICK 24 dB
down; all 127, silent; PICK landing on FLUX, TOM silent. I could not read which values those records actually
hold in a real v0.41 project (no emulator, no project here), so the size of this is **not measured**; that it
is uncontrolled is read.
*Fix, one of:* at kit load, a type-22 sound has pages 3 and 4 written to JUNCTION's defaults once (it needs a
mark that it has been done: a spare record of `UNUSED_RECORDS`, or the saved firmware version if the kit
carries one); or, cheapest, the notes and the manual say it plainly: "an old DIGIDRUM track: pick another
machine and JUNCTION again to start from its defaults". Today the manual says only "opens on the nearest
JUNCTION type, not as it sounded".

### S-B1 (B for the owner's ear; from the model's formula, not rendered). SPALL: RING's upper travel now does nothing on high resonators

`spall/live.py:51-56`, `:83`, `program.py:368`. The owner asked for the resonance down "JUST slightly". `r` is held
to `1 - pi w / 700`, so each resonator's longest ring now depends on its frequency, while RING still spans 5 ms
to 5.12 s:

| FRQA / FRQB knob | frequency | longest t60 now | RING above this knob changes nothing |
|---|---|---|---|
| 32 | 144 Hz | 10.7 s | (none: whole travel live) |
| 64 | 696 Hz | 2.2 s | 112 |
| 80 | 1.5 kHz | 1.0 s | 97 |
| 96 (FRQB's default) | 3.4 kHz | 0.46 s | 83 |
| 112 | 7.4 kHz | 0.21 s | 68 |
| 127 | 15.4 kHz | 0.10 s | 55 |

At the top, more than half of RING's travel is dead, and a 5 s ring became 0.1 s: a fiftyfold cut where the
squeal was, none below 500 Hz. The default patch (RING 60, 0.13 s) is untouched. That may be exactly what he
wants; it is not slight above 3 kHz, and A and B at different pitches now ring for different times at one RING
setting. The manual's RING line does not say it. No test names the limit (`grep Q_MAX test scripts`: nothing):
the runner's `spall` part holds program to model, nothing holds the limit itself (a test: FRQA 127, RING 127,
the ring's t60 within 10 % of 0.10 s; it fails on v0.42's model). Before and after renders were not made here
(the build session's report owes him those anyway for a sound-touching change).

### C, read

- **J-C1. JUNCTION's knobs slide and take LFOs, and neither is heard until the next trig.** `slides.py:174`
  marks all 23 non-choice controls as sliding; `slide.c:142` says "controls taken only at the note never
  slide"; `live.py` reads every knob at the trig. A slide on DEC or TUNE does ColdFire work every step for
  nothing; an LFO on pages 1 to 3 is a sample-and-hold. The manual says page 4 is "latched at each trig" and
  says nothing of pages 1 to 3, where a player turning DEC on a ringing cymbal hears no change. One manual
  line; `DGD_SLIDE = ()`.
- **J-C2. The tables' wait was measured without JUNCTION.** `TAKEN-v0.43`: 97 ms on v0.42's build "VESSEL's bank
  included ... without it the tables are smaller, so the wait is no longer". JUNCTION's tables are 14,456 B
  (VESSEL's bank was 12,000), sent last (+0x9840), and JUNCTION is silent until they are in
  (`fascia/program.py:4123`). Likely still about a tenth of a second; `probe_tables_wait.py` once on this build
  closes it.
- **J-C3. `dnfw/digidrum/` is left in the tree with no test and no caller but `dsp._dgd_tables`** (itself now
  uncalled; `DIGIDRUM_TABLES_DDR` is still defined at `dsp.py:251`). `test_digidrum_program.py` is deleted. CLAUDE.md's backup
  rule keeps a replaced model "beside the new one behind a switch"; this is a replaced machine, on
  `baseline/engines-v0.41`. Either delete it or say in `docs/rift.md` that it is kept unbuilt.
- **J-C4. Names.** The C side keeps `dgd_`, `DGD_`, `wr_mach_dgd`, `step_dstress`, and fmt.c's assert still
  reads "one formatter a DIGIDRUM control". Fine as a decision (`machines.py` says so); the assert's text and
  `slide.c:155`'s "DIGIDRUM's 8 knobs" are now wrong.
- **J-C5. SCATTER's icon loses its edge pixels.** `smp_page.c:752-755` moves a pixel up to one outside the
  17 x 12 box; `sp()` (`:679`) drops it. Nothing overflows or touches (the rule holds); the picture is slightly
  eaten at mid-turn on its border. Cosmetic.
- **J-C6. HAT's default is a 10 ms tick** (over -40 dB for 0.011 s). If that is the auditioned sound, fine; it
  is the first thing a player hears on TYPE HAT, and DIGIDRUM's SD VINTAGE tracks land on it.
- **G-C1. `keep_struck` in SMEAR's stage** now clobbers R9 and R11 to R13 where the old lines touched R8 and R11.
  Read forward from `smear/stage.py:262`: R10 (the slot's bit) is kept and used, R9 and R12 are reloaded before
  use, R13 is not read. Sound; the runner's `smear` part is what proves it, and I did not run it.

### Read and found sound

- **The L1 voice copy** (`junction/program.py:295-344`): `fresh` and `stolen_check` act on the L2 home before
  the copy; a resting voice with no trig is not copied; a voice the guard leaves out never enters `voice()`, so
  nothing is half-copied; the copy back is unconditional after trig and render. `vl1` is asserted under
  FASCIA's `T`. I1 and I4 only, as the comment says FASCIA's walk needs I0, I3, I5 (not checked against the
  walk's code).
- **The link's tables**: JUNCTION's 14,456 B end at +0xD0B8; `link_tables()` checks overlap and room (53,440 B
  of 524,288); `ddr.json` equals `program.tables_bytes()` (run).
- **Program is model**: 4 seeds x 150 panels x 6 types, 5 blocks each with retriggers, notes 0 to 127,
  velocities 1 to 127: 0 mismatching blocks, 0 non-finite outputs. Peak never past -1.0 dBFS in what I rendered.
- **`guard_expect`**: same shape and registers as DIGIDRUM's; `TYPE_FROM` has its test over every record.
- **SPALL's Q limit**: the bound is the right one (1 - r = pi w / Q); model and program changed together.
- **The gate**: the `junction` ColdFire step, runner part and unit test replace DIGIDRUM's in the same
  commits; each keeps its negative control; nothing widened in `gate_cache` or `ship_gate`'s reuse (diff read).

## 3. Time and memory

No row added to `docs/qa/LEDGER.md`: a row is written only from a measurement, and `rcost` could not run here.
From the source's own comments (the build session's rprof, 2026-12-03, not mine): JUNCTION strikes KICK 48,872,
SNARE 69,217, HAT 79,908, CLAP 75,644, CYMBAL 102,148, TOM 57,365; ringing 29,861 (KICK) to about 79,000
(CYMBAL). DIGIDRUM's floors were 30,000 and 38,000. **The drum machine went from one of the lightest machines to
a strike above FASCIA's bell** (94,510; STRATA's heaviest 93,367, by the source). That is the release's real cost and J-B2 and J-B3
are where it bites. Bytes to spare in the DSP upload and the image: not measured.

## 4. What nobody asked

**The subsystem: JUNCTION, whole, from the player's seat** (a new engine no review has read, as VESSEL was last
time). **LIGATURE stays next in turn**, with SILT's unread remainder.

- *Does stock have this, and is ours weaker?* Stock has no drum model of this kind. Against RIFT's own
  DIGIDRUM, which it replaces: heavier by two to three times a strike, and its voices rest later (J-B2).
  DIGIDRUM is gone with no way back but an older build: the notes should say so in one line.
- *Limits measured or assumed?* EXPECT: measured, on a panel that is not the worst (J-B3). IDLE -100 dBFS and
  the 0.1 s minimum: assumed, carried from DIGIDRUM (J-B2). The tables' wait: measured before JUNCTION (J-C2).
  KEEP_MAX 6 for SMEAR: v0.42's value, now shared; not re-examined.
- *The first five minutes.* The init KICK, SNARE, CLAP, CYMBAL, TOM peak at -5.6 dBFS, all alike: good. HAT
  is a tick (J-C6). Turning PICK on TOM kills it (J-B1). Turning any knob while a cymbal rings does nothing
  until the next hit, unsaid (J-C1). A project from v0.41 with DIGIDRUM: J-B4. A chord or a fast run: one
  voice a track by default (`_one_voice_mask`), so a fast run retriggers one network; MEM decides what is
  kept. Not played here.
- *What can never be seen?* A silent drum from a legal panel (J-B1). A voice costing 79,000 cycles for 8 s of
  near-silence: the FUNC line's TRK would show it, nothing else does.
- *What was never tested because its author wrote the test?* That a drum sounds at all on a given panel (only
  the ceiling is asserted); that a voice ever rests (no test runs past 150 blocks); the strike cost off the
  author's own "heaviest" panel; the Q limit in SPALL; an old DIGIDRUM kit loading (no fixture).
- *A simpler way?* The L2-to-L1 copy of the whole voice every block buys speed with 2 x VOICE_WORDS moves a
  block; fine. TRANS's reciprocal per junction per sample could be one per sample (it depends only on `v[0]`
  at that edge's turn, so not bit-equal; a likeness change): proposed below.

**The users' reports, each with a cause: not done.** The bench (`De-Pattern/DN2-Rift-bench`) was not readable
in this run. No recurring complaint is named or explained here, and none is declared unexplained.

## 5. Optimizations

None done: with no cost model in reach I can prove no saving, and the charter wants the number. Proposed:

1. **Rest JUNCTION's voice earlier** (J-B2). Expected: HAT's voice-time from 0.58 s to under 0.2 s a hit;
   CYMBAL's from more than 8 s to a few seconds; at up to about 79,000 cycles a block each. Under an hour.
   Needs the owner's ear on the cymbal's tail.
2. **TRANS: one reciprocal a sample, not one a junction** (J-B3's 12 %). About two hours with likeness
   measured; changes TRANS's sound slightly (the opening follows node 0 once a sample).

## 6. For the build session

1. J-B3: rprof again on heavier panels (appendix), raise EXPECT where it moves, and make `rcost`'s and
   `dstress`'s JUNCTION panel the same one.
2. J-B1: a floor test over every single page-3/4 setting a type; fix FLUX on TOM and KICK.
3. J-B4: decide (write pages 3 and 4 once at load, or say it in the notes and the manual).
4. S-B1: renders for the owner (FRQB 96 and 127, RING 127, before and after); a test of the limit; the manual's
   RING line.
5. J-C1: `DGD_SLIDE = ()`; the manual: "every JUNCTION control is read at the trig".
6. J-C2: `probe_tables_wait.py` on this build. J-C3, J-C4: the dead package and the stale comments.
7. `docs/qa/LEDGER.md` has had no measured row since v0.27's: the first session with the runner up should add
   v0.43's (it would have shown the drum machine's cost tripling as a number).

## 7. Not checked

- Anything on the emulators: no ColdFire page was drawn, no step run, no boot from reset, no SHARC runner part.
  The screens (the icons' motion, 32 labels by TYPE, nothing touching) were read in C only.
- Cycles on the unit's cost model, the DSP upload's and image's spare bytes, the guard under sixteen voices.
- The users' reports and `feedback/LATEST.md` (bench not available to this run).
- What values an old project's records really hold under JUNCTION's pages 3 and 4.
- CLAP's and TOM's rest times; CYMBAL's actual rest time (past my 8 s and 14 s runs).
- p-locked TYPE under the guard (read only: the frame word is the slot's, as DIGIDRUM's was).
- The manual and quick guide beyond the JUNCTION and SPALL passages; the v0.42-review items taken into this
  tree (S-B1's SILT bit, C5's MOVE FOLDER, the `dialogs` and `gchord` steps) were read as diffs, not run.
- How any of it sounds on the unit.

## Appendix: the worst strike panels found (knob values 0..127, in page order)

Seeds 11 to 14 of the script below, 150 panels each; `DB.Dsp().steps` on the strike block, note and velocity
random. Reproduce: `dnfw.junction.bench.Dsp`, one `Frame.dd(0, knobs_words(kn), note, True, 127)`, read `.steps`.

- **HAT 81,454**: TYPE 47, TUNE 0, PNCH 18, DEC 64, OPEN 0, WOSH 0, METL 70, CHIK 0 / AVAL 0, CAP 98, IND 52,
  BIAS 64, RES 84, CHAOS 127, LEAK 0, PROBE 127 / QNTY 29, POL 9, PULS 127, SLEW 64, MORPH 64, LAYER 127,
  MEM 120, DIFF 127 / TOPO 0, INJ 64, JUNC 64, PICK 64, PITCH 127, RAIL 64, QUAL 0, BEHV 64.
- **CYMBAL 102,922**: TYPE 90, TUNE 0, PNCH 23, DEC 127, TIN 127, SHIM 0, SPAN 7, RING 64 / CHAOS 0, IND 17,
  CAP 127, WARP 127, COUP 0, DIOD 96, LEAK 0, PROBE 22 / QNTY 64, POL 64, PULS 127, SLEW 93, MORPH 127,
  LAYER 127, MEM 0, DIFF 127 / TOPO 0, INJ 127, JUNC 64, PICK 127, PITCH 0, RAIL 127, QUAL 0, BEHV 64.
- **CLAP 74,184**: TYPE 69, TUNE 0, PNCH 37, DEC 0, CLMP 0, REBD 127, COMP 127, TAIL 0 / AVAL 88, CAP 127,
  DIOD 127, BIAS 127, RES 127, HYST 127, COUP 127, PROBE 0 / QNTY 127, POL 64, PULS 127, SLEW 64, MORPH 127,
  LAYER 54, MEM 0, DIFF 64 / TOPO 0, INJ 0, JUNC 64, PICK 98, PITCH 64, RAIL 64, QUAL 0, BEHV 0.
- **SNARE 66,202**: TYPE 26, TUNE 64, PNCH 0, DEC 0, SNAP 127, WOOD 0, METL 127, WIRE 127 / AVAL 0, CAP 127,
  RES 0, HYST 127, DIOD 127, COUP 127, LEAK 60, PROBE 0 / QNTY 127, POL 0, PULS 127, SLEW 64, MORPH 0,
  LAYER 127, MEM 43, DIFF 127 / TOPO 0, INJ 127, JUNC 64, PICK 64, PITCH 127, RAIL 127, QUAL 0, BEHV 127.

A random search of 600 is a lower bound on the worst, not the worst.

## Fired again at 04:49 UTC with the build session's line

The task fired a second time, now with its line: v0.43, `rc/v0.43`, `cd2ac99f`, last released tag v0.41, v0.42
(`rc/v0.42` at `59dc8eb`) in its gate. **The same commit this report was written on**, and the same base it was
read against, so nothing above changes and no second pass was made (the charter: one pass a release). The bench
was again not available to the run.

One gap from "Not checked" closed meanwhile, same method as J-B2 (the model, defaults, note 60):

| type, DEC | over -40 dB until | over -60 dB until | over -80 dB until | rests at |
|---|---|---|---|---|
| CLAP, 64 | 0.065 s | 0.12 s | 0.16 s | 0.24 s |
| TOM, 64 | 1.2 s | 2.2 s | 3.3 s | 3.8 s |

CLAP rests promptly. TOM's default rings over -60 dB for 2.2 s: a long tom, and its voice with it; J-B2 stands
on CYMBAL, HAT and SNARE.
