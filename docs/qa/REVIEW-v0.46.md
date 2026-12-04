# Review of v0.46 (HANDS: SNARE's noise, CLAP's hands, JUNCTION's own section, CUT; ANALOG 2's filters and CONTACT out)

`rc/v0.46` at `6b041c61`, against the last released tag `v0.45` (the nine commits since `a9ea6995`, where the
branch left `main`: 24 source files, the generated ColdFire and FASCIA code beside them). No message came with
the firing; `rc/v0.46` is the newest `rc/*` with no review.

**How it was done.** By reading, and by running three things here:

- JUNCTION's model (`dnfw.junction.live`), v0.45's against v0.46's, on cases of my own;
- JUNCTION's DSP program in its run mode against the model, bit for bit: the tree's `test_junction_program`
  (24 pass, 224 s) and five cases of my own (328 blocks), with the program's steps counted a block;
- nothing else. **No emulator, no SHARC runner, no stock firmware, no bench repository**: this scheduled run
  was given `DN2-Rift` only and has no tool to add a repository, so `DN2-Rift-bench` (the users' reports, the
  pinned emulators) could not be read. The Machinedrum file the JUNCTION tests need was read from the
  owner's project files for this run and is nowhere in the repository.

Every number below says how it was got. **No cycles on the unit's cost model were measured**: the counts are
the DSL's run-mode steps (instructions), which is what the build session's own estimate was written in.

## 1. Headline

Nothing found that could harm a unit or lose data. The two new JUNCTION layers are their model bit for bit in
every case tried, v0.45's sounds under the thresholds are unchanged to the bit, and taking the filters out
puts the ColdFire back on the path v0.28 to v0.44 shipped.

What a player will meet, most important first:

- **Saved snares and claps change (F-B1).** A pattern saved with SNARE WIRE over 96 or CLAP REBD over 64 (half
  of REBD's travel) plays louder and brighter after the update: up to +3.8 dB (rms, first 100 ms), and +4.0 dB
  at the peak for a clap with CLMP at 0. The owner chose the sound; the announcement should say that old
  patterns move, in those words.
- **CUT can show the wrong length from the second take on (F-B2).** The room it reads is found when the
  RECORDER opens and on each YES, not when a take ends: under AGAIN it is still the last take's room.
  And REC trigs' takes are shortened the same way with no sign at all.
- **Every plain snare and clap is now budgeted as if it had the layer (F-B3)**: about 5,600 cycles reserved for
  nothing on each strike, by the build's own arithmetic. Small; a protection erring in the safe direction.

Part 2 (the recorder's take length, whole, from the player's seat) is **not in this first push**: it follows
as a second commit on this branch.

## 2. Findings

### F-B1 (B; run in the model). Saved SNARE and CLAP sounds over the thresholds are not v0.45's

`junction/live.py:236` (SNARE, `kn[7] > 96`) and `:246` (CLAP, `kn[5] > 64`). One second at the defaults but
the knobs named, note 60, velocity full, v0.45's `live.py` against v0.46's:

| sound | peak, v0.45 -> v0.46 | rms of the first 100 ms | rms of 1 s |
|---|---|---|---|
| SNARE WIRE 100 | -4.7 -> -4.9 dB | -23.7 -> -23.6 | -33.5 -> -33.4 |
| SNARE WIRE 112 | -3.8 -> -3.8 | -24.0 -> -22.3 (+1.7) | -33.8 -> -31.9 |
| SNARE WIRE 127 | -3.6 -> -3.7 | -24.2 -> -20.4 (+3.8) | -34.0 -> -29.9 (+4.1) |
| CLAP REBD 80 | -5.9 -> -6.0 | -25.1 -> -24.8 | -35.1 -> -34.7 |
| CLAP REBD 100 | -6.1 -> -6.4 | -25.1 -> -23.8 (+1.3) | -35.1 -> -33.6 |
| CLAP REBD 127 | -6.1 -> -6.0 | -25.1 -> -21.9 (+3.2) | -35.1 -> -31.6 (+3.5) |
| CLAP REBD 127, CLMP 127 | -6.5 -> -6.1 | -25.0 -> -22.6 (+2.4) | -35.0 -> -32.0 |
| CLAP REBD 127, CLMP 0 | -6.1 -> **-2.1 (+4.0)** | -25.1 -> -20.5 (+4.6) | -35.1 -> -30.3 |

At the edges it is continuous (WIRE 96 -> 97 and REBD 64 -> 65: no step in level, the layer fades in from
nothing), and it stays under the output's ceiling everywhere tried (the loudest: CLAP REBD 127 TUNE 0, -1.1 dB
peak; all finite). So nothing is wrong with the layer. What is unsaid: the manual's "Below those values both
sound as before" leaves a player to work out that **above them an old pattern does not**. In v0.45 REBD from
64 to 127 moved the clap's level by 0.1 dB in these renders, so a clap left anywhere up there was an ordinary
clap; now it has four hand claps on it. One sentence in the announcement and the manual's version list:
"patterns saved with WIRE over 96 or REBD over 64 gain the new layer; turn them down to 96 / 64 for the old
sound".

### F-B2 (B, small; read). CUT's length is the room as it was, not as it is; REC trigs' takes are cut in silence

`smp_page.c:3579`: `want > rec_room / 2` and `ds = rec_room / 2 / 4800`. `rec_room` is written in three
places only (`rec.c:279`, `:289`, `:647`): on a YES, and when the RECORDER opens. Not when a take ends.

- After a take the page shows AGAIN with the same branch drawn, and `rec_room` is still the room that take
  was given **before it was recorded**. The next YES asks `smp_rec_place` for the next empty slot's place and
  gets a different room (smaller by the take at least; in a fragmented area, any size). So "CUT 4.0S" under
  AGAIN can be followed by a take of 1.2 s, the very thing the label was added to stop. To put it right:
  write `rec_room` again from `smp_rec_place(next_empty(0), &room)` where the take's end sets
  `rec_saved_slot` (`rec.c:563`, `:853`). Two lines.
- The comment says "the take's real length". The take's length is `(rec_room / 2) & ~31` frames
  (`rec.c:303`); the label does not round, which is under a millisecond and fine.
- **REC trigs are not covered.** `rectrig.c:rt_trig` shortens a take to `rt_nx_room[b]` ("a take a little
  short, never one over the next") with nothing shown, and R.LEN there is the track's own (`rlen_of`: `fx_get`),
  not the page's `rec_rlen`. If the owner's takes that "stopped at 8 or 16 steps" were REC trigs' or BOUNCE's,
  CUT does not show for them. Part 2 follows this through.
- No step looks at it: `grep` finds `CUT` and `rec_wanted_frames` in `rec.c`, `smp_page.c` and the manual's
  generator only. The charter's rule is a step in the same commit (a view of the RECORDER with R.LEN over a
  small room, and its control with room to spare).

### F-B3 (B by the charter's wording, small; steps counted here). Every SNARE and CLAP is expected at the layer's cost

`junction/program.py:EXPECT`: SNARE 91,000 -> 97,000 and CLAP 102,000 -> 108,000, by type. The layer runs
only over WIRE 96 / REBD 64. The program's run-mode steps on the trigger block (the heaviest), v0.45 -> v0.46,
slot 0, note 60:

| | v0.45 | v0.46 | change |
|---|---|---|---|
| SNARE, defaults (no layer) | 57,473 | 57,736 | +263 (+0.5 %) |
| SNARE, WIRE 127 | 57,253 | 61,014 | +3,761 (+6.6 %) |
| CLAP, defaults (no layer) | 62,775 | 63,035 | +260 (+0.4 %) |
| CLAP, REBD 127, CLMP 127 | 63,301 | 67,433 | +4,132 (+6.5 %) |
| HAT | 72,250 | 73,055 | +805 (+1.1 %) |

Two things follow, one each way:

1. **The raise is the right size for the layer** (the commit said "about 4,000 instructions ... until rprof
   measures them": 3,761 and 4,132 counted here; +6.6 % and +5.9 % raised). So the estimate was sound, in
   instructions. CLAP's is 700 short of proportion (108,700), inside the seventh it carries. HAT's +805 is
   not raised and sits inside its own margin (104,500 estimated against 120,000).
2. **A snare or clap with no layer is budgeted 6 % over what it costs**: 97,000 against about 91,400
   (91,000 x 57,736 / 57,473), so about 5,600 cycles of LIMIT held back on each plain SNARE or CLAP strike,
   1.4 % of a LIMIT of 390,000. That is the default snare and the default clap, on every unit. It will
   rarely decide a voice, but it is the direction the charter names (a protection that triggers needlessly),
   and it has a number. `guard_expect` already reads the slot's type word; reading WIRE (or REBD) beside it
   and choosing between two expectations is a compare and a branch. If that is not worth it, leave it and
   say so in TAKEN.

### F-C1 (C; steps counted here). Every JUNCTION voice pays about 250 steps a block for the layer's words

MET grew by 27 words (`program.py:59-61`), copied in from the slot's L2 home and back around every voice's
block. Counted, a block, v0.45 -> v0.46: KICK +255 (trigger) and +245 (later), TOM +261 / +251, plain SNARE
+263 / +250, CYMBAL +266 on the trigger block. KICK, TOM and a plain SNARE or CLAP use none of the new words
but FIXC. See O1.

The other side, also counted: the coefficients done once (FIXC) give back more than that where it applies.
Later blocks: HAT 51,760 -> 51,283 (-477, net of the layer's own +800), CLAP 44,287 -> 43,302 (-985),
CYMBAL 69,293 -> 67,922 (-1,371). The trigger block is not helped (the coefficients are done there), so no
strike's expectation moves. Its bit-exactness is in "found sound" below.

### F-C2 (C; read). The gate's filter round trip stops at 9; v0.45 could save 10

`scripts/ship_gate.py:764`: with the filters out `fmax` is 5 and the types tried are `range(6, max(5, 8) + 2)`:
6, 7, 8, 9. v0.45 offered 6..10, so a sound saved on A2 MS20 (10) is the one saved type nobody loads in the
gate. Stock's bound is a compare against 5 and 10 will load as Multi-Mode as 9 does; but that is my reading,
and the release's promise ("a saved 6..10 loads as Multi-Mode") is checked for 6..9. One token:
`max(fmax, 10)`. It edits the gate's script, so it goes in before the full gate starts or not at all.

### F-C3 (C; read). FASCIA's sanitizer still knows filters 6..10, and writes into the room that is no longer loaded

`fascia/program.py:3907-3910` still tests every slot's filter type against 6..10 (five compares a slot, sixteen
slots a frame), and `:3964-3971` clears the slot's a2f tag at `0x2E4030 + 64 t` (`fascia.asm:5849`). With
`glass.coldfire.ON` False that address is inside the span `dsp.spans()` now leaves unloaded
(`waverider/dsp.py:466-472`). It is a write to L1 RAM that nothing reads, so it harms nothing; it is the one
place left that touches the room the commit calls unread, and about 160 steps a frame for a case that cannot
happen. Put both under `if _GLC.ON` as the CALL was.

I looked for any other reader of the unloaded span (`0x2E0500`'s tail to `0x2E5000`, as byte, word, short-word
and load addresses) in every shipped `.asm` and in `csrc/`: only `a2f.asm`, `gran.asm` and `cz.asm` name it,
and none of the three is loaded. An address built at run time from a table would not show in a grep; the
SHARC runner's boot is the proof, and I could not run it.

### F-C4 (C; read). A v0.45 sound that was put on an A2 filter comes back with SUS 127 and REL 0

v0.45's `glass_fset` (TAKEN-v0.45, F-B3) wrote FRQ2 open (SUS `0x7f00`) and RES2 0 (REL) when a sound moved
onto 6..10. v0.46 loads that sound on Multi-Mode, where those two are the filter envelope's sustain and
release again, at full and nothing. The manual says the sound "opens on Multi-Mode"; it does not say its
filter envelope was changed. v0.45 was out for a day, so few sounds; one clause in the notes covers it.

### Read or run, and found sound

- **The layers are their model, bit for bit** (run): the tree's 24 cases, and five of mine the tests do not
  have: the type changed on every trig (SNARE noise > HAT > CLAP hands > plain SNARE > CLAP hands > KICK >
  plain CLAP, 72 blocks: stale layer words from the last hit do not leak, `mon` is cleared on every trig);
  CLAP's hands retriggered between bursts (CLMP 127, trigs at blocks 1, 30, 60; 150 blocks); the knobs moved
  under a sounding hit with no trig, the type too (26 blocks: the hit keeps its own words); slot 11 at
  velocity 40 (40 blocks); two slots at once, hands on one and noise on the other (40 blocks: the one L1
  place for MET is copied in and out cleanly between voices).
- **Under the thresholds v0.46 is v0.45** (run, the model): the six types at defaults, SNARE WIRE 96, CLAP
  REBD 64, HAT with OPEN 100 METL 127 DISS 127, KICK and CYMBAL with RAIL REACT, two trigs each: identical
  arrays.
- **FIXC changes nothing** (run, the model): each type at defaults and with RAIL REACT, BEHV DISCH, and TOPO
  LATT with JUNC TRANS, 400 blocks and two trigs, against the same voice with FIXC forced off every block:
  identical. It fixes HAT, CLAP and CYMBAL in every case tried and never KICK, SNARE or TOM, as the commit
  says.
- **The filters' way out** (read): with `ON` False `waverider/coldfire.py:1136` returns before
  `glass_cf.compose`, so none of v0.45's ColdFire edits are made, the FLTR list and LOAD's bound are stock's,
  and the gate's engine step asks for exactly that (`--filter-max 5`). This is v0.28..v0.44's shipped state.
- **`group_fn`** (read): 22 is tested before the FX types and after MIDI; d1 is the type less 4 at that point
  (JUNCTION 18, PLATEAU 20); only d0 and d1 are used; `test_waverider_mod` runs the routine for 22.
- **One voice** (read): `rec.c:1266-1268` with JUNCTION out of `WR_ONE_SYNTH`: picked from any machine it is
  set to 1; the gate's machine sweep takes its mask from `pages._one_synth_mask()`, so the step follows the
  change. (Leaving JUNCTION for FASCIA now starts FASCIA at 1 too, where v0.45 kept the count. Consistent with
  the owner's words; say it if it was not meant.)
- **SCATTER's drift** (read): a pixel moves at most 3 across and 2 down, and one outside the icon's 17 x 11 is
  dropped, not drawn over its neighbour; it is whole at both ends of the turn and continuous across the
  middle (amt 63 on both sides of 63 | 64).
- **CUT's text** (read): at most ten characters ("CUT 349.4S"), as "999 S FREE" is; it cannot be reached with
  R.LEN at MAX; the test is the same one `send()` makes (`rec.c:302`).
- **Nothing public shows the owner**: the nine commits are authored and committed as De-Pattern's no-reply
  address.

## 3. Time and memory

Run-mode steps (instructions) of JUNCTION's program a block, one voice, slot 0, note 60. Counted here on both
trees; not cycles (no L2 or DDR weighting), so not comparable with the ledger's cycle rows.

| | trigger block, v0.45 -> v0.46 | a later block (the 5th), v0.45 -> v0.46 |
|---|---|---|
| KICK | 39,209 -> 39,464 | 23,979 -> 24,224 |
| SNARE | 57,473 -> 57,736 | 40,063 -> 40,313 |
| SNARE, WIRE 127 | 57,253 -> 61,014 | 38,734 -> 42,294 |
| HAT | 72,250 -> 73,055 | 51,760 -> 51,283 |
| CLAP | 62,775 -> 63,035 | 44,287 -> 43,302 |
| CLAP, REBD 127, CLMP 127 | 63,301 -> 67,433 | 44,357 -> 46,897 |
| CYMBAL | 87,352 -> 87,618 | 69,293 -> 67,922 |
| TOM | 47,136 -> 47,397 | 29,495 -> 29,746 |

Memory: the build session's commit (`30b16eee`) gives the DSP image as 1,042,784 bytes, which leaves 5,792 of
the 1 MiB; I did not build the image. It got there by not loading the filters' room (about 18 KB). **The next
feature that adds DSP code or a table meets the limit at once**, and there is no second room of that size to
stop loading: worth a line in `docs/rift.md` before v0.47 is planned.

The ledger has a new JUNCTION section with the table above (`LEDGER.md`).

## 4. What nobody asked

**The subsystem: the recorder's take length, whole, from the player's seat** (`rec.c` `send` and `rec_length`,
`rectrig.c` `rt_trig` and its plan, the RECORDER's page), chosen by where trouble was reported: the owner's
own report this release (takes cut short with nothing on the screen) is the only user report this run could
see, the bench not being readable. **LIGATURE stays next in turn**, with SILT's unread remainder, as the last
three reviews left it.

**Not in this push.** It follows as a second commit on `qa/v0.46`. One question from the diff goes with it
already: **was room the cause?** A take that stops "at 8 or 16 steps" stops on a count of steps; a room in a
fragmented pool would stop anywhere. CUT explains one way a take is shortened. Before the release says the
complaint is answered, the case should be reproduced: which R.LEN, which tempo and scale, a manual take or a
REC trig, how full the pool was.

**The users' reports.** `DN2-Rift-bench` was not given to this run, so `feedback/LATEST.md` was not read and
no recurring complaint can be named or cleared here. That is the fifth review in a row to say so
(v0.41 to v0.45 said the same): the scheduled task needs the bench added where it is defined, or this part of
the charter is not being done.

## 5. Optimizations

None done as commits in this push.

**O1, proposed (about 1 hour with its runner pass; bit-exact).** Copy the layer's words only for a voice that
has the layer: keep `mon`, `mnq` and `fixc` in the head of MET and copy the other words (the 27 new ones and
METAL's phases, increments and filter words) in and out only when `mon` is set. Expected: about 250 steps a
block back on every KICK, TOM, plain SNARE and plain CLAP (1.0 % of a KICK's later block, 0.6 % of a
SNARE's), and v0.44's METAL copy with it on those types. The model does not change, so the runner holds it
as it is.

**O2, proposed with F-B3 (minutes).** Two expectations for SNARE and CLAP by the layer's knob: 5,600 cycles of
LIMIT back on each plain strike.

**O3, with F-C3 (minutes).** The sanitizer's five filter compares a slot and the tag's write, out with the
filters: about 160 steps a frame.

## 6. For the build session

1. The announcement and the manual's 0.46 line: old patterns with WIRE over 96 or REBD over 64 gain the layer
   (F-B1); a v0.45 sound from an A2 filter keeps SUS 127 and REL 0 (F-C4).
2. `rec.c:563`, `:853`: write `rec_room` again when a take ends (F-B2).
3. `scripts/ship_gate.py:764`: `max(fmax, 10)` so type 10 is in the round trip (F-C2). Before the full gate.
4. `fascia/program.py:3907-3910`, `:3964-3971`: under `_GLC.ON` (F-C3); `gen_waverider_code.py` after it.
5. `junction/program.py:EXPECT`: by the layer's knob, or a line in TAKEN saying why not (F-B3).
6. A step for CUT (a RECORDER view with R.LEN over a small room, and its control) (F-B2).
7. `junction/live.py:83` says "REBD 64..127 fades in"; the code and the manual say over 64 (65 up). The
   comment only.

## 7. Not checked

- **Anything on the ColdFire in the emulator**: MACHINE SEL with six sections (does the list's layout hold a
  sixth divider: `JUNC_GROUP` is the first group number past 5), the cursor when MACHINE SEL opens on a track
  whose machine is no longer listed (a saved CONTACT track), the RECORDER's CUT line on the screen, the boot.
- **The SHARC runner**: the image with a span not loaded, booted; HAT against stock's types; cycles.
- **Stock's LOAD for filter type 10** and the way a project's kits (not a sound's LOAD) meet a saved 6..10:
  read as v0.28's proven path, not run.
- **How the layers sound.** The owner heard the prototypes; whether the DSP's are the prototypes' was not
  compared (no prototype renders in the tree).
- **The users' reports** (section 4).
- **Part 2**, until the second commit.
