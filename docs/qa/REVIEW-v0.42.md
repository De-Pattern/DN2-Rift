# Review of v0.42 (the unit's own timing on a FUNC line, tables over the link, DN2 mk2 v0.79's items)

## Third pass, 2026-12-02 late: `rc/v0.42` at `d3cf624` (VESSEL folded in after the review above)

The task fired with no message. Every `rc/*` has a report but `rc/v0.31`, which shipped inside v0.32 and was
reviewed there, so by the letter there was nothing to review. But `rc/v0.42` moved 29 commits past the commit
reviewed below (`d3926e4`), and they hold a whole new machine: VESSEL in STRATA's place, the guard's keep of six
blocks, SILT's kept lines, the runner's G3/G12, MOVE FOLDER's put-back. **This pass reviews that difference
(`d3926e4..d3cf624`) and nothing below is withdrawn.** `TAKEN-v0.42.md` was read and is not argued again.

**What ran here.** The Machinedrum file was in the session this time, so the models and their unit tests ran:
`test_vessel_live`, `test_vessel_program`, `test_guard_asserts`, `test_silt_program`: 64 passed. VESSEL's and
SILT's models were played (`docs/qa/v0.42/vessel_cases.py`, `vessel_read.py`, `silt_kept_lines.py`; their output
beside them). The bench was refused again (a scheduled run cannot add a repository): no emulator, no SHARC
runner, no cost, no screen, no user report. **Every number in this section is measured on the model, which the
DSP equals bit for bit by `test_vessel_program`; nothing here is a cycle count.**

**Fired again with the build session's line** (the same commit, `d3cf624`; the last released tag `v0.41`; the
owner, 2026-12-02: v0.42's gate does not wait, this report goes into v0.43, and a finding that could harm a unit
still holds v0.42's publishing). Nothing below is withdrawn or repeated, and **no finding here is grade A: nothing
in this pass holds v0.42's publishing.** `v0.41..d3926e4` is inside the review further down (it was read from
`v0.40`), and `d3926e4..d3cf624` is this section, so the difference from `v0.41` is covered as far as each says
under "Not checked". For v0.43's plan, in order: V-B4 (one `rprof`), V-B3, V-B2, V-B1, G-C1. What v0.42 ships
with, for its notes under Known if the build session agrees: ATCK on notes from about F7 up, ATCK with a short
DAMP, and ATCK or HAMR moved while a note rings.

### Headline

Nothing that could harm a unit. VESSEL's model is sound at every extreme tried (48 random panels with every
control at 0, 127 or between: no NaN, never past -0.9 dB, silent only at HIT 0 or LEV 0). Its sampled attack
(ATCK, HAMR) has three faults a player will meet, all three in the model and so on the DSP, all three small
fixes; and its time floor was measured on a panel that leaves the sampled attack out.

### V-B1 (B, measured). ATCK up: the top notes go silent in the middle of the note

`vessel/live.py:306-329`. ATCK ducks the resonator whole for 130 ms and back by 250 ms, counted in output
samples. The bank is 250 ms long only at its own band's pitch; read faster for a higher note it runs out early
(`ip < BANK_N - 1 ... else sm = 0`), and the resonator stays ducked. The top band is F#6, so from about F7 up
(the note with TUNE) there is a hole. ATCK 127, the rest default, rms in 10 ms windows:

| note | with ATCK 127 | the same note, ATCK 0 |
|---|---|---|
| C6 (84) | -11.9 at the strike, down to **-28.2 at 150 ms**, back to -15.2 by 240 ms | -12.8 falling evenly to -15.6 |
| E7 (100) | -39.9 at 140 ms | -12.4 |
| G#7 (104) | **digital silence 120 to 130 ms**, under -50 dB from 110 to 140 ms | -14.8 |
| C8 (108) | **silence from 90 to 130 ms**, -53.6 at 130 ms, back by 230 ms | -11 |
| C9 (120) | **silence from 50 to 130 ms** | -10.4 |

Two things in one table. The silence above G7 is a plain fault. The dip at C6 (14 dB under the same note without ATCK, and back up, a swell
after the attack) is the design as auditioned, so it is for the owner's ear, not mine to grade: but it is there
on every note above its band's own pitch, because the sample ends before the crossfade does.

Proposed, small: duck the resonator by the attack's weight only while the bank still has samples (or scale
the hold and the fade by the read step, so they end with the sample). Listening file:
`vessel_V-B1_atck_C8_then_without.wav` (C8, C9, C6: each with ATCK 127, then without).

### V-B2 (B, measured). A short DAMP cuts the sampled attack off with a click

`live.py:356`: the voice rests when the modes' sum is under 1e-5, whatever the bank is still playing. DAMP 0,
ATCK 127: F#6 goes to digital zero at 180.7 ms from a sample of -0.075 (the attack's weight still 0.62); with
BRIT 0, C7 at 142.7 ms from +0.054 (weight 0.97). A step from about -22 dB to nothing. HAMR alone is clear of it (over
by 45 ms; measured -128 dB at the end). Proposed: the voice does not rest while `san < ATK_END` and ATCK or HAMR
is up. `vessel_V-B2_short_damp_cut.wav`.

### V-B3 (B, measured). ATCK or HAMR turned up after the strike plays the piano's attack then

`live.py:306, 328-329`: the bank's read point and its clock move only while ATCK or HAMR is above 0. A note
struck with both at 0 keeps the whole attack waiting. Turn ATCK up 150 ms into a ringing F#6: the level jumps
from -15.6 to -10.6 dB and a piano strike plays with no key pressed; HAMR on C4: +5.1 dB in its loudest 10 ms. A knob, an
LFO (neither control is in `NO_LFO`) or a lock on a trigless step does it. Proposed: count `san` and move
`spos` on every sample from the strike, whatever the two controls read. The runner's "every knob moving" case
cannot see this: the model does the same. `vessel_V-B3_atck_turned_up_after_the_strike.wav`.

### V-B4 (B, read; no cycle measured here). VESSEL's floor was measured without the sampled attack

`fascia/program.py:145`: `VESSEL_FLOOR = 60_000` from "VESSEL's heaviest strike 51,530". The panel is
`sharc_waverider_m5.py:6514` `_str_heavy()`: UNIS, PD, SNAP, SATR, STIF, FELT, DROP at note 48, and its docstring
says "every per-sample branch taken". ATCK and HAMR are at 0 in it, and at note 48 ATCK weighs nothing anyway
(its register weight is 0 below C4). So the one branch that reads the bank (two bytes from DDR, two table reads,
a cos^2 or two, the mix: every sample for 250 ms) is in no figure. The room is 8,470 cycles a block, 265 a
sample. The project's own rule (`program.py:139`): "an underestimated floor can run the frame over". Before the
gate: `rprof` again with ATCK 127 and HAMR 127 at F#6 or above, the rest of the panel as it is, and the floor
from that.

### S-C1 (C, measured). SILT's kept lines carry the cut note into the next one's first 20 ms

S-B1's fix keeps a slot's lines through another machine. They are kept as they were, ringing. A loud held D3,
the voice taken, then a quiet D6 on that slot (`silt_kept_lines.py`; the control is the same history with no first
note): FIBER's first 20 ms at -52.0 dB against -70.2 with cleared lines (18 dB of the old note), FLUID -34.0
against -38.9, and under 600 Hz over the whole note FLUID +11.8 dB, FIBER +7.6, SKIN +5.9. With no new note the
slot is silent (measured: exactly zero), so nothing rings on its own. Small, and far better than 16 ms late; said
so the owner knows what the trade was. If it is heard: clear the lines in the background while the slot is
another machine's.

### G-C1 (C, read). SMEAR's own copy of the keep still keeps a note once

`smear/stage.py:255-266` is a second copy of the rule G-B1 changed, and it still reads `KEPT_NOW` the old way:
a SMEAR note left out on two blocks running is lost, where every other machine's is now kept six. One rule in
two places; the manual's new line ("kept up to six blocks") is not true of SMEAR. Also `guard.py:789`'s
"(saturates at 7)" is not what the planes do (an add at 7 gives 4); it cannot be reached today because a slot
at 7 is never kept again, so a comment only.

### C, the gate and the rest (read)

- **The VESSEL step checks one locked cell where STRATA's checked two** (`ship_gate.py`, "FELT is on page 2:
  STRC alone here"). Lock two controls of page 1 (STRC and BRIT), or open page 2 for FELT.
- **A new folder the +Drive refuses has no case.** C5's put-back is in two places (`lib.c:608`, `:878`);
  `emu_lib_nest` refuses MOVE FOLDER's write only. And `emu_drive_nest` now answers every +Drive write as done by
  a poke of stock code at a fixed address (`0x4012c780`), with two more fixed addresses for "ready" and the size:
  the control that this stub is what makes CREATE FOLDER pass (the same step without it: no folder) is not in
  the step.
- **VESSEL's model has no test of its own for ATCK, HAMR, PD, SATR or UNIS** (`test_vessel_live.py`: six tests,
  page 1 only). `test_vessel_program` holds the DSP to the model, which is why V-B1 to V-B3 passed: the same
  session wrote both.
- **SATR crossing 0 steps the output** (measured: 0.029, -31 dB, on a C2 at -14.7 dB rms, both ways): the DC
  blocker is switched with it. Only an LFO or a lock through 0 meets it.
- **Salamander (CC-BY 3.0) is credited in the manual and in `bank.json`'s note but not in `THIRD-PARTY.md`**,
  which is where this public repository lists what it carries. The bank is in the repository.
- **VESSEL waits for the link's tables like the others (B3, deferred)**: 0x6c0 B of tables and the 12,000 B bank
  more to send before READY. B3's wait is still unmeasured and is now longer.
- `docs/QA.md` and `docs/qa/LEDGER.md` are on `main` and not on any `rc/*`: a reviewer who reads the branch it
  was sent finds no charter. This pass read `main`'s.

### Read and found sound

- G-B1's counter (`guard.py:770-815`): a new note starts its slot at 1 and clears the upper planes; a note
  struck again adds one; kept at counts 1 to 6, not at 7: six blocks, as `KEEP_MAX` says. STEAL_AT (64) is far
  above it, and a block the voice runs clears its strikes.
- SILT_CLEAN (`silt/program.py:558-587, 791, 799, 1568`): out at every `become()` (the fade's end, a blown
  voice), in only once the lines are clear; a slot that changes machine half way through a clear keeps its bit
  out and clears again. Its word is inside the state block's zeroed tail (the assert at `guard.py:106`).
- C5's put-back (`lib.c`): the record restored before `folder_tree()` in both places.
- The `dialogs` step's three screens, each against a run with nothing of ours open.
- STRATA's end: type 29 is in `GONE_TYPES`, the manual says a STRATA track opens as FM Tone.
- VESSEL's levels: default patch -20.0 dB rms at C1 to -10.9 at C8 (the pitch tilt, by design); every strike
  and colour control at 127 with HIT and LEV at 127: -0.9 dB peak, the knee's ceiling, at six notes.

### What nobody asked (Part 2, this pass)

**The subsystem: VESSEL, from the player's seat** (a new engine nobody has reviewed; LIGATURE stays next in
turn). Its model read whole (`live.py`) and played; its DSL program, its ColdFire pages and its icons not read.

- *Stock's equivalent, and is ours weaker?* A stock machine's sample layer starts at the trig and nowhere else.
  Ours starts when a knob leaves 0 (V-B3).
- *Measured or assumed?* The attack's 130 and 250 ms: assumed to be the bank's length, true at three pitches
  (V-B1). The floor: measured, on a panel without the attack (V-B4). The rest threshold: assumed the modes are
  all that sounds (V-B2).
- *First five minutes:* the init patch (ATCK 0, HAMR 0) is clean at every note tried. Turn ATCK up on a held
  note: a strike (V-B3). Play the top octave with ATCK up: a hole (V-B1). A short plucky patch (DAMP low) with
  ATCK: a click at the end of every note (V-B2).
- *What can never be seen:* none of the three shows on a page; a VESSEL strike past its floor would show only
  as the CPU mark on some other voice.
- *Never tested because its builder wrote its test:* the three above; the one-cell lock check.
- *A simpler way:* one clock from the strike for the bank (fixes V-B3 and makes V-B2's test one compare).

**The users' reports:** not read, the bench was refused. No recurring complaint is listed with or without a
cause, and this pass cannot say there is none.

### Time and memory

Not measured (no runner). The build session's figures, from its commits: VESSEL's heaviest strike 51,530 and
about 50,300 ringing on a panel without ATCK or HAMR (V-B4), against STRATA's 93,367; VESSEL's tables and bank
go over the link (12,000 B + 0x6c0 B), not into the upload.

### Optimizations

None made. None proposed: VESSEL at 50,300 a ringing block is 2.5 ORGAN voices, and a voice at DAMP 127 rings
about 20 s before it rests (T60 12 s to 1e-5); whether its 24 modes can thin out as they fall under the floor is
a model change for a later pass, with the runner.

### For the build session (this pass)

1. `rprof` with ATCK 127 and HAMR 127 at F#6 or higher; `VESSEL_FLOOR` from it; `_str_heavy()`'s docstring (V-B4).
2. `vessel/live.py` and `program.py`: the bank's clock from the strike, always (V-B3); no rest while the attack
   plays (V-B2); the resonator ducked only while the bank has samples (V-B1). Each with a case in
   `test_vessel_live.py` that fails today (`vessel_cases.py` has the three).
3. The owner's ear: the 14 dB dip and swell after the attack on notes above their band (V-B1's first row).
4. `smear/stage.py:255`: the keep through the guard's one rule (G-C1).
5. The VESSEL step: two locked cells. `emu_lib_nest`: a refused new folder. `emu_drive_nest`: the stub's control.
6. `THIRD-PARTY.md`: the Salamander Grand V3, Alexander Holm, CC-BY 3.0.

### Not checked (this pass)

- `vessel/program.py` (the DSL), `pages.py`, `coldfire.py`, `smp_page.c` (144 lines changed), `link.c`, `fmt.c`,
  the icons, the slides, `sharc_dn2_fixups.py` (G3, G12), `gchord`'s new body, the manual beyond its versions
  entry and ATCK's line.
- Any cost, any screen, anything on the emulators or the runner. V-B4 is a reading: the attack's cost may fit.
- How the DN2's keyboard and TUNE reach F7 and above in practice (V-B1's silence needs note + TUNE over 101).
- That a saved STRATA track opens safely as FM Tone (read in the list only; its step not found or run).
- A v0.42 project with a VESSEL track opened on v0.41 (type 30 is past v0.41's table of 30 types). *Added after
  the first push, read:* a stored sound's LOAD on v0.41 keeps a type only from its own set, which ends at 29
  (`coldfire.py:463` at tag `v0.41`), so a VESSEL sound loads there as FM Tone. The kit's and the project's own
  load path was not read. Worth one look before the announcement tells people they can go back.
- *Added, read (C, for the next machine):* VESSEL at 30 is the last type the load's keep set can hold
  (`coldfire.py:463-464`, one long, `assert TYPES_LAST + 1 < 32`). The assert will stop the build that adds type
  31; said now so the next machine's plan has it (a retired number, or a second word).
- The users' reports.

---

*What follows is the review of `d3926e4`, as pushed at 15:07 to 15:15 UTC.*

`rc/v0.42` at `d3926e4`, 2026-12-02. The task fired with no message; `rc/v0.42` is the newest `rc/*` with no review.
`TAKEN-v0.41.md` and `TAKEN-v0.42.md` were read and are not argued again.

**This pass is by reading, but for SILT's model.** The session had this repository and nothing else: the
bench (`DN2-Rift-bench`) was refused (a scheduled run cannot add a repository), and the stock firmware and the
Machinedrum file are not here, so the emulators, the SHARC runner and every model that imports the
Machinedrum's tables could not run (`test_libtree.py` ran: 8 passed; `test_interrupt_fastpaths.py` skipped
all 8 here, no ColdFire GCC). `dnfw.silt.live` does run here, and Part 2's SILT figures are measured on it
(`docs/qa/v0.42/`). **No other number below is measured**; figures quoted from a commit are that commit's.

*(The first form of this report, pushed 15:07 UTC, had sections 1 to 7 by reading. Added at 15:14 UTC: S-B1 to
S-B3 and section 4's SILT part, and B3's note on L-C1.)*

## Fired again at 15:14 UTC with the build session's line

The same commit (`d3926e4`; the last released tag `v0.40`), so nothing below is withdrawn or repeated. The line
names three notes. The A3 readout is B1, B2 and C2. G3's deferral with G12 as the lead was read in
`TAKEN-v0.42.md` and is not argued. The third, the runner part `gchord`, had only its head read the first
time; its body was read now (`scripts/sharc_waverider_m5.py:5823`), and gives one more item:

**G-B1 (B, read; the numbers are the build session's own, `TAKEN-v0.42.md` 2-G2). `gchord` passes while a
chord loses notes for good, and the rule that loses them was QA's.** Four FASCIA notes on one step: three are
heard after; eight: three. The others are not late, they are gone. The cause is named in `guard.py:81-83`: a
kept note is struck again **once** (`KEPT_NOW`), so a note left out on its strike block and again on the next
is dropped. That limit was taken from the v0.33 review (R-B2, "a kept note is kept without limit"), which
asked for a bound and got the smallest one. With `gchord`'s figures the bound is now measurable: a note kept
for up to N blocks instead of one would let a chord past what a block holds come in one or two notes a block,
0.67 ms apart (eight notes inside about 3 ms by the runner's count of two a block), where today five of
eight are silent. N of 8 is 5 ms at most, still bounded, and nobody hears 3 ms of spread in a chord; everybody
hears a missing note. Proposed, not made: it changes what `guardmark`'s "left out twice, nothing kept after"
holds, and the manual's "once".

On the step itself (C): its checks are one-sided ("at least as many sound after as play on it", "more notes
never leave fewer out") and it has no control that fails, where `gfloor` beside it has two. As written it
would pass a guard that never left anything out. A control: the same three notes with LIMIT set so that one
fits, expecting exactly one on the strike block and the other two after. And the finding's own numbers (which
notes are heard after 4, 6 and 8) are printed, not held: once the keep is decided, hold them.

## 1. Headline

Nothing found that could harm a unit or lose data.

**The new FUNC line on RIFT SETTINGS cannot give the readings v0.43's floors are waiting for.** Its TRK
figure reads an array nothing in RIFT writes (it will show `TRK 0K` on every track), and TRK and WORST are one
packet's values with no hold, so a strike block (the thing the floors are about) is on screen for one redraw
at best. It came with no gate step and no test, which is why the gate cannot see it. Worth mending before the
owner photographs it (B1, B2, C2).

Second: SILT and CHORUS now wait for the link's tables like ORGAN, LIGATURE and STRATA. That wait is not "a
few ms after power-on" by the code: it starts only when the +Drive is up and the RAM check has answered (B3).

Third, from Part 2 (SILT, not this release's change): a SILT note that lands on a voice last used by another
machine starts 16 ms late, every time, not "only the first time" (S-B1); a held SKIN or FLUID bow carries more
DC than sound (S-B2).

## 2. Findings

### B1. TRK on the FUNC line reads the wrong cost array: always 0 (read; confirmed in the generated SHARC source)

`src/dnfw/sampler/program.py`, `tdm_tx`, the new `cost()` loop (about line 2993): units 23..38 are read from
`G.COST_PERC` (`0x2de040`). In RIFT nothing writes that array:

- the shared walk (FASCIA, ORGAN, SILT, LIGATURE, DIGIDRUM, CONTOUR, SPALL, STRATA, CONTACT, CHORUS) keeps its
  cost words at `fascia.program.layout().cost` = `MNM_SCRATCH_L2 + MISC_OFF + 0x40` = `0x200a7240`
  (`fascia/program.py:4254`);
- the sample voices keep theirs at `G.COST_SMP` (`0x2de080`, `sampler/program.py:3437`);
- `G.COST_PERC` is passed only to PERC's own `around()` (`perc/program.py:922`), a machine RIFT does not ship.

In the checked-in source, `0x2de040` occurs once in all of `csrc/waverider/sharc/*.asm`: the new read at
`smp.asm:1838`. `0x200a7240` occurs 7 times in `fascia.asm`, `0x2de080` 3 times in `smp.asm`. The guard's
block is zeroed at load, so every unit 23..38 is 0 and `set_draw` (`csrc/sampler/smp_page.c:2317`) prints
`TRK 0K` whatever plays. The comment beside the loop says "the shared walk's COST word, its stamp dropped" and
the mask is the shared walk's, so the intent is clear; only the address is PERC's.

The mend is small: read the shared walk's word (masked) and the sample slot's word, and send the larger, or
choose by the slot's type. A slot's word keeps its last machine's cost after the track changes machine, so
choosing by type is the cleaner of the two.

### B2. TRK and WORST are one packet's values: a strike is not readable, and the worst is not the worst (read)

`csrc/sampler/link.c:532-536` overwrites `smp_vcost[]` and `smp_gtime[]` on every idle packet, and the DSP sets
WORST back to the largest after each packet (`tdm_tx`, `p.st(G.WORST, 6)`). The load meter two lines above keeps
its peak for half a second (`periods - smp_load_at > 750u`); the new figures have no such hold.

- **TRK** is each slot's *last* cost. A strike costs its peak on one block (0.67 ms) and the word then holds the
  sounding cost. `FASCIA_FLOOR` and `STRATA_FLOOR` are strike figures (`TAKEN-v0.41`: "from its measured
  strike"). Read off this line, a strike will be under-read as the sounding cost, and a floor set from that
  reading errs **low**, the unsafe side (notes fitted that then run the frame over: crackle).
- **WORST** is the least headroom since the *last packet*, not since FUNC went down. With the link idle that is
  about one frame. The owner sees whichever frame the last redraw caught.
- WORST is clamped at 0 (`word16`'s `MAX 0`), so a frame that ran past LIMIT and one that just met it read the
  same `WORST 0K`. The overrun's size is the number B3 (stacked margins, deferred to these readings) needs.

Mend, ColdFire side only: while FUNC is held on that screen keep the largest `smp_vcost[v]` and the smallest
`smp_gtime[3]` seen (reset when FUNC goes down), as `smp_load_peak` does. For the overrun: send WORST signed
(offset by a constant) instead of clamped.

`TAKEN-v0.42.md` says "The owner's readings set the floors from v0.43". With B1 and B2 as they are, those
readings would be 0 for TRK and a single frame for WORST.

### B3. SILT and CHORUS are now silent until the link's tables arrive, and that is seconds, not "a few ms" (read; the time not measured)

`fascia/program.py:4106, 4166`: `tables_in(p, notready)` before SILT's and CHORUS's voices; `notready` zeroes
the slot's buffer. Through v0.41 both sounded from the first block. The tables are sent by `smp_load()`
(`link.c:1274`), which runs only from `smp_boot()` (`link.c:2707`), called from the UI loop, and only after:

1. `BLK_READY` (the +Drive's device up), `link.c:2709`;
2. the DSP's RAM check: "about 0.7 s" by its own comment, and up to four seconds with no verdict
   (`periods - ram_since > 6000u`, `link.c:2725`);
3. the library's index (`smp_lib_boot`) and the project's pool (`smp_pl_boot`);
4. the tables themselves, chunk by chunk, then READY.

`dsp.py:319` says "a few ms after power-on"; nothing in the tree measures it. From the player's seat: the
screen is up and PLAY works before step 1 has started, and five machines (ORGAN, LIGATURE, STRATA, and now
SILT and CHORUS) give silence until step 4 ends. Nothing on the screen says so: `smp_tables` is read nowhere
outside `link.c`. If the tables' chunks fail (six tries, then three reloads ten seconds apart,
`link.c:1449-1456`) or the +Drive never comes up, those five machines are silent for the whole power-on with no
sign. An insert effect that is silent is a muted track.

`TAKEN-v0.41.md` deferred this for LIGATURE (L-C1: "the time from power-on to READY is not measured here").
It is raised again on new evidence: two more machines behind it, the path above (which is not a few ms on any
reading), and a way out that needs no measurement.

Questions the charter asks, answered:

- *Measured or assumed?* Assumed. A fact for the boot step would settle it: the periods from the first UI
  pass to `smp_tables == 2`, with a bound.
- *A simpler way?* The tables' bytes are in the ColdFire's RAM (`K_TABLES`: "from the ColdFire's RAM") and
  their place in the pool is under `RAM_PROVEN` (`TABLE_AREA` = 128 MB - 640 KB). They need neither the +Drive
  nor the RAM check's verdict. Sending them first, before `BLK_READY` and the probe, takes the wait down to the
  transfer itself. (The probe must then leave the table area alone: to check.)
- *What can never be seen?* The wait and its failure. One word on the machine's page while `smp_tables != 2`
  (as the sample pages' LOADING, `smp_load_owed`) would show both.

### S-B1. A SILT note on a voice another machine used last starts 16 ms late (read; the wait measured in the model)

`docs/silt-dsp.md:53-56`: a slot clears its 48 KB of lines over 24 blocks "when it becomes SILT (the walk's
type change ...). A note that arrives meanwhile waits for the clear (at most 16 ms, only the first time)."
"Only the first time" holds for a slot that stays SILT. It does not:

- the walk's type is the **voice slot's**, read from the frame each block (`perc/program.py:153` `raw_type`,
  `fascia/program.py:4016-4028`: a slot whose type differs from `lasttype` has its life words cleared, and
  with them SILT's magic);
- the DN2 gives a track's notes to any voice (`link.c:365`: "with the DN2's voice allocation track t's notes
  play on any voice"), and SILT stays on DYN (`34fc0609`).

So whenever the allocator hands a SILT note a voice whose last note was another machine's (a stock FM Tone,
FASCIA, CONTOUR, a sample), the slot "becomes SILT" again: 24 blocks of silence, then the note. Measured in
`live.py` (`docs/qa/v0.42/silt_wait.py`): the same note's first sounding block is 0 on a slot already SILT
(the control) and 24 on one that has just become SILT, **16.0 ms**, for BOW, STACC and LEGNO alike. On the
unit a player hears it as SILT notes that flam against the other tracks, on some steps and not others, by
which voice happened to be free. How often depends on the allocator and the project: not measured (no
emulator here). No runner case moves a SILT track between slots; `silt` and `sstress` keep each track on
its slot.

A simpler way: only power-on leaves garbage in the lines. After a slot's first clear its lines hold nothing
but SILT's own old vibration, which the doc already accepts ("every note after that starts on the lines as
the last one left them"). One "cleared since power-on" bit a slot, kept outside the state the machines share
(sixteen bits in SILT's own DDR words), makes the wait truly once.

### S-B2. A held SKIN or FLUID bow carries more DC than sound (measured, model)

Start panel, note 60, vel 0.8, held; samples 0.2 to 0.6 s (`live.render`):

| MAT / GEST | mean (DC) | AC rms | peak |
|---|---|---|---|
| SKIN / BOW | 0.113 | 0.072 | 0.321 |
| FLUID / BOW | 0.083 | 0.121 | 0.539 |
| FIBER / BOW (the control) | 0.002 | 0.364 | 0.618 |

After the release the mean is back under 0.001. `model.py:559` says of SKIN's loop "the loop holds no DC":
the output does. Across the grid (below) 64 of 160 cases have a whole-render mean over 0.01, all of them
SKIN or FLUID or the MASS modes of BOW / SCRAPE / GLISS / QUAKE. A DC step that comes and goes with the note
is a thump at each end of it, and a bias into the track's overdrive and the master compressor. Whether a later
stage on the unit removes it was not checked. A one-pole blocker at the voice's output costs two words and a
few steps a sample; it changes the model, so it goes by the likeness rule and the owner's ear.

### S-B3. The same panel spans 33 dB across GEST and MAT (measured, model; for the owner's ear)

`docs/qa/v0.42/silt_grid.py`: the start panel, one note (60, vel 0.8, gate 0.3 s), every MAT x GEST x MODE,
160 cases. All finite, none silent, none over 1.0, every one under -40 dB 0.8 s after its release. Peaks run
from **-34.5 dB** (FIBER / TREMO / SOLO) to **-0.9 dB** (SILT / FRACT / SOLO). By gesture, the median peak:
FRACT -5.5, LEGNO -11.1, BOW and GLISS -14.7, QUAKE -15.5, STACC -16.6, SCRAPE -16.9, SPICC -19.2, TREMO -25.3
(SWELL -24.7, but a 0.3 s gate ends before it has swelled: not a fair figure). A GEST lock from TREMO to FRACT
is a 20 dB step with nothing else touched. Whether the gestures should sit closer is the owner's call; the
figures are here so it is a decision.

**A note of another MAT while one sounds** (`silt_wait.py`, read at `live.py:241`): the sounding note is cut
within one block (block peaks 0.255, 0.107, 0), 24 silent blocks follow, and the new note starts 16.7 ms
late; the control (the same note, MAT unchanged) has no silent block. A MAT lock on a trig does this at every
change. By design (the lines hold the old material); the manual should say a MAT lock costs 16 ms and cuts the
tail.

### C1. The assert taken for 2-G3 is inside the docstring: it never runs (read; checked with `ast`)

`src/dnfw/perc/guard.py:460-463`, since `0f5420b9`: the comment and
`assert expect is None or floor <= OFF_MARGIN, (floor, OFF_MARGIN)` sit *after* the opening `"""` of
`around()`'s docstring, run into its first words ("...OFF_MARGIN)VOICE() if it fits"). `ast` finds the text in
the docstring and no `assert` naming `OFF_MARGIN` in the function. `TAKEN-v0.41.md` records 2-G3 as taken.
Today's three `expect=` machines keep the rule by their values (SMP_FLOOR 64,000, LIGHT_FLOOR 30,000 twice,
OFF_MARGIN 83,333), so nothing is wrong on the unit; the guard against the next one is not there. Move the two
lines above the docstring's `"""`; a test that calls `around(expect=..., floor=OFF_MARGIN + 1)` and expects the
`AssertionError` is its negative control.

### C2. A3 came with no gate step and no test (read: `grep` over `test/` and `scripts/`)

`smp_gtime`, `smp_vcost`, `G.WORST` and units 23..42 are named in `src/dnfw/sampler/program.py` and the C, and
nowhere in `test/` or `scripts/`. The `settings` step (`ship_gate.py:911`) does not hold FUNC. The rule
(`CLAUDE.md`: a feature brings its step in the same commit) would have caught B1: one FASCIA note in the runner's
`tdm` or `gmode` part, unit 23 + its slot not 0 and near the walk's stamp-less cost word, unit 42 at most unit
39; the control: no note, 0. And one emulator shot of the FUNC line with poked `smp_vcost` / `smp_gtime` (the
widest values: `ENTRY 1049K  WORST 1049K`, 24 letters of the 4 x 5 font) for the nothing-overflows rule.

### C3. The `dialogs` step tests one of three dialog classes over one of seven overlays (read)

`page.c:384` now returns for a question, a progress or a message (`smp_view_of(0)`), and skips the RECORDER,
SLICE, LIGATURE EDIT, the browser, the sample list, TUNING, the BUS page and MACHINE SEL's logos. The step
(`ship_gate.py`, 6j3) checks the SAVE ALL question over the RECORDER. Not exercised: SAVING's bar and the
message after it (the two classes v0.41 added for the keys), and any other overlay. Whether stock's short
pop-ups are of `MESSAGE_VTABLE`'s class was measured only for PROJECT SAVED / ERROR (`rec.c:2063`); if a
commoner pop-up is, an open browser or recorder would blink away under it. One run with the browser open
through SAVING and its message would cover the two classes.

### C4. FX's tag is drawn the way the dropped SMP tag was (read; a question, not a finding yet)

`smp_page.c:1016` `fx_box` (v0.41) draws FX over stock's SYN with the same ground test (`pixel(c, 2, 48)`) and
the same place as `smp_box`, which this release removes because on the unit it "read as a scribble (inverted,
and over the track-pitch pop-up)". `lev_strip` beside it clears columns 0..19, rows 38..63 without asking what
is there. Does the track-pitch pop-up on a CONTACT or CHORUS page have FX and the strip drawn over it? No step
opens that pop-up on an FX page.

### C5. MOVE FOLDER: the tree in RAM is changed before the write (read)

`csrc/sampler/lib.c`, `smp_lib_folder_move`: `folder_set_in` then `folder_write`; when the +Drive refuses the
write the function answers -1 with the folder already moved in RAM (and `folder_tree()` run), so the tool is
told "refused" while the unit's browser shows it moved until the next power-on. `smp_lib_folder_make_in` has the
same order, so this is the house pattern, not a regression; restoring the 32-byte record before returning -1
costs a copy. The step (`emu_lib_nest.py`) has no refused-write case for 33.

### C6. Smaller

- `scripts/ship_gate.py` (the browser's menu step): `press:14, wait:2` became `wait:16`, with its reason (the
  first press is read about 10 M instructions after the menu opens). A timing was relaxed in a test: say in
  `TAKEN` whether those 10 M are stock's or ours (keys-first's eight passes, `page.c:404`), since ours would be
  a latency a player's fingers meet.
- `contact/program.py:168` says the FX slots are walked "among themselves by slot"; `perc/program.py:310` and
  the test say by age. The code is by age.
- `dsp.py:319`: "a few ms after power-on" (B3).
- The FUNC line is in neither the manual nor the quick guide (`gen_rift_manual.py` has no line for it). Fine
  while it is a bench reading; say so there, or the first tester to hold FUNC asks what WORST means.

### Read and found sound

- `slide.c` `locks_get` against the three `sl_lock_get` calls it replaces: the same first-record-wins per
  kind (`our_head` admits exactly the three heads `k_of` tells apart), the same tag and offset; `sl_build`
  keeps the track and step bounds.
- `tune.c`: `tn_retune` split into the idle test and `tn_retune_active`; the same snapshot is used by both.
- `perc/program.py` `mnm_ages`: the FX keys keep their age and slot bits under bit 31, so they stay unique for
  the rank count; an empty slot (`MNM_NONE | u`) is not touched; a released FX slot (bias 2^30) stays behind a
  held one.
- `guard.end_mark`: called at `smp.asm`'s and `fascia.asm`'s tails; MIN over both gives the later one's
  headroom. LIMIT, MARK0 and the clock are in the same units.
- `lib.c` cmd 32 / 33: bounds on K and F, INCOMING / RECORDED refused, the loop walk bounded by `LIB_DEPTH`, the
  six-level sum, the 30-letter rule and the same-name test; the step covers each refusal with nothing written.
- `dsp.link_tables`: SILT's and CHORUS's spans after STRATA's, the test holds them apart and under READY; the
  ColdFire's sender takes its length from the chunk's header (`tbl_bytes`), no second constant (the removed
  `LINK_TABLES_BYTES` had no other user).
- `strata` 2-S1: `live.py` and `program.py` carry the same two changes.
- The unit step counts skips (`ship_gate.py:4825`), so `test_interrupt_fastpaths.py` cannot pass by skipping.

## 3. Time and memory

Not measured (above). By commit `63163f49`'s own figure the DSP image is 1,047,188 B: under 1.5 KB from the
upload buffer's end, reached by moving SILT's and CHORUS's tables to the link, as v0.41 did with LIGATURE's and
STRATA's. Every such move adds a machine to B3's wait. The next addition to the DSP has no room: the plan
needs an answer other than one more table over the link (the review of v0.41 said the same).

Each idle packet now runs a 16-slot loop and four more words on the DSP. Small, not measured; it could run only
while the FUNC line is up (a bit in the settings push) and cost nothing otherwise.

## 4. What nobody asked

**The subsystem.** Two, each in part. The part of "the link and the loader" this release leans on, **the
tables at power-on and READY**, read end to end from `smp_boot` to `tables_in` (B3). And **SILT**, next in
turn: its model played over every MAT x GEST x MODE and at a slot's and a material's change (S-B1 to S-B3);
its note path (`live.py` 205-330) and its place in the walk read; the rest of `live.py` and `program.py`
not read. **Next in turn: LIGATURE** (SILT's remaining read with it, if there is time).

**The questions**, for that subsystem and the diff:

- *Does stock have this and is ours weaker?* Stock's machines sound from the first block after boot. Five of
  ours do not (B3).
- *Measured or assumed?* The READY wait: assumed (B3). The floors: waiting on A3, whose line cannot yet
  measure them (B1, B2).
- *First five minutes:* power on, PLAY at once on a pattern with SILT or a CHORUS track: silence for the wait
  (B3). Hold FUNC on RIFT SETTINGS: `TRK 0K` (B1). SILT beside any other machine: some notes 16 ms late
  (S-B1). Turn GEST: up to 20 dB between neighbours (S-B3).
- *Measured or assumed, SILT:* "only the first time" (the doc) was assumed of slots that the allocator in
  fact moves (S-B1); "the loop holds no DC" was never measured at the output (S-B2).
- *What can never be seen:* the tables not in (B3); a frame past LIMIT, read as `WORST 0K` (B2).
- *Never tested because its builder wrote its test:* A3 has no test at all (C2); the 2-G3 assert was never
  tripped on purpose, or it would have been found dead (C1).
- *A simpler way:* tables before the probe (B3); the hold on the ColdFire, not a new DSP word (B2).

**The users' reports.** Not read: the bench was out of reach, so no recurring complaint is listed here with or
without a cause. The charter grades an unexplained recurring complaint B; this pass cannot say there is none.

## 5. Optimizations

None made (nothing could be measured or rendered). Proposed, both small:

- the timing units only while the FUNC line is up (section 3);
- the tables sent ahead of `BLK_READY` and the RAM check (B3): no DSP time, seconds of silence at power-on.

## 6. For the build session

1. `sampler/program.py` `tdm_tx`: units 23..38 from the shared walk's cost words and `COST_SMP`, not
   `COST_PERC` (B1).
2. `link.c:532` / `smp_page.c:2310`: hold the largest TRK and the least WORST while FUNC is down; WORST signed
   (B2).
3. A runner fact and an emulator shot for the FUNC line, each with its control (C2).
4. `guard.py:460`: the 2-G3 assert out of the docstring, with a test that trips it (C1).
5. `link.c:2707`: the tables before the +Drive and the probe, or a bound measured in the boot step and a sign
   on the page while `smp_tables != 2` (B3); `dsp.py:319`'s "a few ms" either way.
6. SILT: a cleared-since-power-on bit a slot, so the 24-block wait is once (S-B1), with a runner case that
   moves a SILT track to a slot another machine used (16 ms late before, block 0 after; the control: a
   power-on slot still clears). S-B2 and S-B3 to the owner's ear first.
7. `dialogs`: SAVING and its message, over the browser (C3). The track-pitch pop-up on an FX page (C4).
8. `lib.c` `smp_lib_folder_move`: the record put back when the write is refused (C5).
9. `contact/program.py:168`'s "by slot"; `TAKEN`'s line on the 10 M instructions (C6).

## 7. Not checked

- Anything run but SILT's model: the emulators, the SHARC runner, the other engines' models, the unit tests
  that import the Machinedrum's tables. No cost, no likeness, no screen was produced.
- S-B1 on the DSP and the unit: how often the allocator gives a SILT note a voice another machine used; that
  the frame's type word for an idle voice stays its last track's (if it does not, the wait is commoner still).
- S-B2: whether anything after the voice on the unit removes DC.
- How often idle packets go out and whether the settings screen redraws while FUNC is held with no other key
  (B2 holds either way: there is no hold).
- How long the READY wait is on the unit or in the emulator (B3).
- `smp_pl_boot()` returning 1: that the pool's own load reaches `smp_load()` and so the tables (read as far as
  `link.c:2735` only).
- The regenerated `fascia.asm`, `smp.asm`, `perc.asm` and `waverider_code.json` against their generators (the
  gate's `code-fresh` step does this; it was not run here).
- The manual's and the quick guide's four changed lines; `docs/dsp-cost.md`'s new rows against `rcost`.
- The bench's feedback reports and `TAKEN` files.
- The parts of v0.41 already reviewed twice (`REVIEW-v0.41.md`) were not read again.

**For the owner, about this task:** each run needs `De-Pattern/DN2-Rift-bench` attached, and the stock and
Machinedrum files that `setup.sh` expects, or every review will be by reading. A scheduled run cannot add a
repository itself: the task has to be made again from a chat that has both repositories.
