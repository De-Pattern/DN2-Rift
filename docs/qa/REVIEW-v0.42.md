# Review of v0.42 (the unit's own timing on a FUNC line, tables over the link, DN2 mk2 v0.79's items)

`rc/v0.42` at `d3926e4`, 2026-12-02. The task fired with no message; `rc/v0.42` is the newest `rc/*` with no review.
`TAKEN-v0.41.md` and `TAKEN-v0.42.md` were read and are not argued again.

**This pass is by reading only.** The session had this repository and nothing else: the bench
(`DN2-Rift-bench`) was refused (a scheduled run cannot add a repository), and the stock firmware and the
Machinedrum file are not here, so the emulators, the SHARC runner and every model that imports the
Machinedrum's tables could not run (`test_libtree.py` ran: 8 passed; `test_interrupt_fastpaths.py` skipped
all 8 here, no ColdFire GCC). **No number below is measured unless it says so**; figures quoted from a commit
are that commit's.

## 1. Headline

Nothing found that could harm a unit or lose data.

**The new FUNC line on RIFT SETTINGS cannot give the readings v0.43's floors are waiting for.** Its TRK
figure reads an array nothing in RIFT writes (it will show `TRK 0K` on every track), and TRK and WORST are one
packet's values with no hold, so a strike block (the thing the floors are about) is on screen for one redraw
at best. It came with no gate step and no test, which is why the gate cannot see it. Worth mending before the
owner photographs it (B1, B2, C2).

Second: SILT and CHORUS now wait for the link's tables like ORGAN, LIGATURE and STRATA. That wait is not "a
few ms after power-on" by the code: it starts only when the +Drive is up and the RAM check has answered (B3).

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

Questions the charter asks, answered:

- *Measured or assumed?* Assumed. A fact for the boot step would settle it: the periods from the first UI
  pass to `smp_tables == 2`, with a bound.
- *A simpler way?* The tables' bytes are in the ColdFire's RAM (`K_TABLES`: "from the ColdFire's RAM") and
  their place in the pool is under `RAM_PROVEN` (`TABLE_AREA` = 128 MB - 640 KB). They need neither the +Drive
  nor the RAM check's verdict. Sending them first, before `BLK_READY` and the probe, takes the wait down to the
  transfer itself. (The probe must then leave the table area alone: to check.)
- *What can never be seen?* The wait and its failure. One word on the machine's page while `smp_tables != 2`
  (as the sample pages' LOADING, `smp_load_owed`) would show both.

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

**The subsystem.** SILT was next in turn. It cannot be played here (no models), so this pass took the part of
"the link and the loader" this release leans on: **the tables at power-on and READY**, read end to end from
`smp_boot` to `tables_in`. B3 is what it turned up. **Next in turn stays SILT**, then the rest of the link.

**The questions**, for that subsystem and the diff:

- *Does stock have this and is ours weaker?* Stock's machines sound from the first block after boot. Five of
  ours do not (B3).
- *Measured or assumed?* The READY wait: assumed (B3). The floors: waiting on A3, whose line cannot yet
  measure them (B1, B2).
- *First five minutes:* power on, PLAY at once on a pattern with SILT or a CHORUS track: silence for the wait
  (B3). Hold FUNC on RIFT SETTINGS: `TRK 0K` (B1).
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
6. `dialogs`: SAVING and its message, over the browser (C3). The track-pitch pop-up on an FX page (C4).
7. `lib.c` `smp_lib_folder_move`: the record put back when the write is refused (C5).
8. `contact/program.py:168`'s "by slot"; `TAKEN`'s line on the 10 M instructions (C6).

## 7. Not checked

- Anything run: the emulators, the SHARC runner, the engine models, the unit tests that import the
  Machinedrum's tables, any render. No cost, no likeness, no screen was produced.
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
