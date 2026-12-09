# REVIEW v0.54 (`rc/v0.54` at `5dbdccd5`, against the tag `v0.53`, merge base `abee7dbd`)

2026-12-09, 02:05 UTC. The task fired with no message; `rc/v0.54` is the newest `rc/*` with no review. Advisory:
the build session decides every item.

**How this pass was done.** By reading, plus the models. The JUNCTION run mode (`junction.bench.Dsp`, executed
instructions, "steps") and the STRATA and FASCIA models (`live.py`) ran here; *measured* means my own run, scripts
and outputs in `docs/qa/v0.54/`. No SHARC runner, no ColdFire emulator, no rprof, no assembler: **no cycle count is
mine**; where the table's cycles are put beside steps the conversion is marked *arithmetic*. The bench repository
is not attached to a scheduled run (a run cannot add it): the users' reports are QA's assessment of 2026-12-08 as
it stands in the project, by id only.

## 1. Headline

**Nothing found that could harm a unit or lose data.** Examined to say so: every hand-written line of the diff
(`jump.c`, `rec.c`, `tune.c`, `guard.py`, `junction/program.py`, `perc/dsl.py`, the gate's scripts). The tuning
record's new three bytes sit inside the checked span before `TN_CHECK_AT` (static assert), an older build ignores
them and a v0.53 store drops them; the settings sector keeps its layout; `store()` still writes only inside
`0x6E0400..0x6E04FF`; `STRIKE` (16 words at `LASTS + 0xC0`) ends exactly at `JUNCTION_METAL_L1` inside a span that
loads as zeros, and whatever it holds the expectation is clamped between half the table and the table.

What a player would meet, most important first:

1. **Q-R-13's "FASCIA and STRATA fade shortly after selection" has a cause nobody had looked at: the init patches
   fade by themselves, key held (P-B1, B, measured on the models).** STRATA's MACHINE SEL default has DETH 70, a
   1.9 s ring time: a held note is 16 dB down after half a second and 33 dB down after one. FASCIA's default is the
   vibraphone (a strike, by the owner's choice of 2026-11-15): 8 dB down in the second half second at note 72, 24 to
   38 dB down at 2.5 s. QA's held-note check ran 87 ms, too short to see either. No guard, no load, no ColdFire
   cause is needed to explain that half of the report.
2. **The new strike expectation is right for a track that plays one panel, and under for a track whose panel
   changes from hit to hit (S-B1, B, measured in steps).** It is keyed on the TYPE record alone. On random panels of
   one TYPE record, the next strike costs more than it is expected at in 9 to 14 % of hits on SNARE, CLAP and
   CYMBAL (up to 1.55 x), 4 % on HAT, about 1 % on KICK, never on TOM. v0.53's table was never under on the same
   panels. Under means: let in when it does not fit, then met by the deadline (a cut hit), where v0.53 gave a hit
   0.7 ms late.
3. **MSTR DRIVE per project: a SAVE AS copy does not always take the project's choice with it, and the SETTINGS
   page does not say the row is now the project's (D-C1, D-C2, C, read).**

## 2. Findings

### P-B1 (B, measured on the models; Part 2): the init patches of FASCIA and STRATA fade with the key held

`src/dnfw/strata/live.py` 39-41 (`DEFAULTS`, DETH 70), 221-222 (`held = DETH >= 127`, `t60 = 0.08 x 2^(8.2288 x
DETH / 127)`: 1.86 s at 70); `src/dnfw/fascia/machines.py` 52-60 (the vibraphone: STRIKE alone, MIX 0);
`csrc/sampler/rec.c` 1248 on (`smp_machine_commit` writes these at MACHINE SEL).

`docs/qa/v0.54/held.py`, one note held 4 s, rms of each half second against the loudest (`held.txt`):

| patch | 0.5 s | 1.0 | 1.5 | 2.0 | 2.5 | 3.0 |
|---|---|---|---|---|---|---|
| STRATA default, note 48 and 60 | 0 | -16 dB | -33 | -49 | -65 | -82 |
| FASCIA default, note 48 | 0 | -0.2 | -8.5 | -24 | -30 | -38 |
| FASCIA default, note 60 | 0 | -0.7 | -8.0 | -11 | -21 | -33 |
| FASCIA default, note 72 | 0 | -8.4 | -17 | -25 | -34 | -45 |

- **Why nobody saw it.** The fade reports were read as the guard's (Q-R-12 was). QA's check 2 of 2026-12-08 held
  each note for 130 blocks and said itself it "does not cover anything slower than 87 ms"; it used a FASCIA *pad*
  (`08_glass_harmonica`), not the patch MACHINE SEL gives. `TAKEN-v0.54` then sends v0.54 to the ColdFire side of a
  selection. Before that work: the reporter's words fit the init patch.
- **What the player meets.** Picks STRATA (the manual's heading for its time page is BIRTH AND DEATH; "DETH: ring
  time; 127 holds"), holds a key for a pad, and it is gone in a second. Nothing on the screen says the machine is
  ringing down by design; the stock synth machines beside it hold with the key (as far as I know; not checked on
  a unit). FASCIA's is a vibraphone and reads as
  one, but a player who expects a held synth voice meets the same thing.
- **This does not explain the HAT and CYMBAL half** of Q-R-13 ("glitch and skip"), nor a fade on a patch the
  player set to hold. It is the cheapest thing to rule in or out: one question to the reporter (is it the patch as
  selected? does DETH 127 hold?).
- **Choices** (the sound is the owner's): STRATA's default DETH at 127 (held), so the first note of a pad machine
  holds and DETH turned down is the player's choice; or keep it and say so in the quick guide's FIRST SOUND line.
  One number in `strata.live.DEFAULTS` and `strata.machines.KNOB_DEFAULTS` (the words MACHINE SEL writes); no DSP
  bytes.
- **For the owner's ear** (`docs/qa/v0.54/render.py`, the models, note 60 held 4 s, sent to him, not committed):
  STRATA as selected (DETH 70), STRATA with DETH 127 (peak 0.87 for 0.75: it also plays louder, since nothing has
  rung down by the time the partials are all in), FASCIA as selected.

### S-B1 (B; steps measured, the table's place in steps arithmetic): a strike after a lighter one of the same TYPE record is under-expected

`src/dnfw/junction/program.py` 2164-2187 (`guard_expect`: `STRIKE[t]`, same record -> x 1.25, MIN the table, MAX
half the table); `src/dnfw/perc/guard.py` 806-821 (`keep`).

REVIEW-v0.53-3's proposal was the table "for a slot's first strike after its **panel or type** changed". What was
built keys on the TYPE record only; a panel change (a parameter lock, a sound lock, a knob turned, QUAL) keeps the
last strike's measure. `docs/qa/v0.54/panels.py`: 40 random panels a type with the TYPE record fixed, note 60, one
voice; then 4,000 hits on one track drawing its panel at random each hit (`out_*.txt`):

| type | strike steps, lightest .. heaviest | next strike over its expectation (v0.54) | worst | asked over 1.5 x its cost, v0.54 | v0.53's table: under / asked over 1.5 x (of 40) |
|---|---|---|---|---|---|
| KICK | 24,410 .. 33,226 | 1.2 % | 1.09 x | 0 % | 0 / 0 |
| TOM | 32,247 .. 39,052 | 0 % | | 0 % | 0 / 0 |
| HAT | 32,797 .. 48,264 | 3.6 % | 1.18 x | 0 % | 0 / 0 |
| SNARE | 29,294 .. 51,388 | 9.8 % | 1.40 x | 10.9 % | 0 / 12 |
| CLAP | 34,894 .. 62,819 | 9.2 % | 1.44 x | 11.5 % | 0 / 21 |
| CYMBAL | 41,260 .. 80,177 | 14.1 % | 1.55 x | 17.4 % | 0 / 26 |

(QUAL as each panel has it. With QUAL ECO on every panel: 0.4, 0, 0.9, 6.1, 5.6, 9.3 %; worst 1.39 x, CYMBAL.)

- A track that plays **one panel** is expected at 1.25 x its own strike: that is the fix 3E-B1 asked for, and it
  holds. Random panels are the worst case, not the usual one; a drum track with a lock on two or three steps sits
  between.
- **What under costs.** The walk lets the strike in on a frame that cannot hold it; the deadline then meets it
  (KILLS, the fade), `keep` rightly does not store that block, so the light measure stays and the same heavy step
  is cut again on the next pass while the frame is as full. v0.53 on the same frame kept the note for the next
  block. Only on a frame near LIMIT; how near, on a unit, I cannot say (no runner here).
- Not seen by the gate: `dstrike` strikes the default panel twice. Its controls are STRIKE cleared, another record
  and the cap. **The missing case:** the default panel at block 2, the type's heavy NORM panel on the same record at
  block 16, the walk started where the light expectation fits and the heavy strike does not.
- **Tried and not enough** (model arithmetic, in `panels.py`): holding the kept strike as a peak that gives back an
  eighth a strike. CYMBAL 14.1 -> 8.3 % under, SNARE 9.8 -> 6.6 %, and more hits asked over 1.5 x (17.4 -> 21.2 %).
  Not worth its bytes.
- **Choices, cheapest first.** (1) Ship as it is and write down that a locked panel is expected at the last hit's
  cost. (2) The table for a strike whose block carries a parameter lock or a changed panel word, if the frame shows
  one cheaply (I did not find where it would). (3) Fold a short sum of the slot's panel words into the tag beside the
  TYPE record (8 bits are free above bit 24 only if the record's 7 bits share them: a wider tag needs a second
  word), so "same record" means "same panel": the proposal as written in 3E-B1. A size for (3): an hour, about 20
  instructions once in `guard_expect`.

### D-C1 (C, read): `tn_drive_own` means "the loaded record had it", so SAVE AS can leave the choice behind

`csrc/sampler/tune.c` 163, 185, 308-311, 356-358 (`is_default`), 428-436 (SAVE AS); `csrc/sampler/rec.c` 1876-1881.

`clip_set` sets `jmp_clip` and `jmp_clip_unit` to the same value and marks the record dirty; it does not set
`tn_drive_own`, and neither does `store()`. So in a project where the player has just chosen LONGHAND:

- once the record is written (3 s), SAVE AS to a slot with no record finds `is_default()` true (`jmp_clip ==
  jmp_clip_unit`, no tuning, no routes) and writes nothing for the new slot. The copy has no MSTR DRIVE of its own;
  when the unit's last choice later changes in any other project, the copy follows the unit and the original does
  not. A copy of a project that sounds different from it, with nothing on the screen.
- the same for a project loaded with its own choice equal to the unit's.

A fix to judge: `tn_drive_own = 1` where `clip_set` touches the record and in `store()`, and `is_default()` testing
`tn_drive_own` in place of the comparison. Fact 8b would not see either way: it pokes `jmp_clip` with
`jmp_clip_unit` left at 0, a state `clip_set` cannot make.

### D-C2 (C, read): the SETTINGS page shows a project's value on a page of unit settings

`csrc/sampler/smp_page.c` 2360-2406 (unchanged in this release). GUARD on the row above is the unit's; MSTR DRIVE
now changes when a project loads, and a change made there is the project's and the unit's last choice at once.
Nothing on the row says so. The owner's screen rules decide the wording; a small mark on the row is enough. The
quick guide and the manual do not have "per project" yet (not in this diff).

### D-C3 (C, read): any later write of a pre-v0.54 record pins the unit's choice of that moment as the project's own

`tune.c` 342-344: `store()` always writes 'D' 'R' and `jmp_clip`. A project with an old tuning or route record
follows the unit's choice until its next tuning or route edit, then keeps whatever the unit had at that edit, with
no MSTR DRIVE change made in it. The same for NEW over a slot that had a record (`tn_poll` marks it dirty), while a
NEW over an empty slot stays unpinned. If "own" is to mean "chosen here", write the three bytes only when
`tn_drive_own` (as fixed in D-C1).

### D-C4 (C, read): a change in the first moments, in a project with its own choice, loses the unit's last choice

`csrc/jump/jump.c` 144-159. With `touched & 4` and `tn_drive_own` set, `jmp_clip_unit` (which `clip_set` had just
set to the player's value) is overwritten from the sector and not restored; the sector is then written with the
old value. The project keeps the choice (its record); "the unit's last choice" is not the last. A narrow window
(before the +Drive is up). `if (touched & 4u) { jmp_clip_unit = c0; if (!tn_drive_own) jmp_clip = c0; }`.

### G-C1 (C, read): what the gate does not exercise for MSTR DRIVE per project

`scripts/emu_tune.py` 212-236 (fact 8b).

- the panel's path (`clip_set`): 8b writes the bytes and calls `tn_touch`;
- power-on with a record of its own and a sector saying the other (both orders of `tn_poll` and `jmp_poll`), and
  after it the sector **not** rewritten with the project's value: the regression that would make the unit's choice
  follow projects is one token in `jump.c` 173 and no fact reads the sector;
- SAVE AS (D-C1);
- a negative control for 8b (a build with `load()`'s three lines out must fail it: today only the count of facts
  says the fact ran).
- Worth one look in the step-by-step runs: `clip_set` now writes a tuning record 3 s later in a project that never
  had one (`tn_poll`'s own comment at 430 says such a project "writes nothing: the other gates' write bounds
  hold"). Any emulator step that toggles MSTR DRIVE and then counts sectors written (`movd`, the settings steps)
  has one more write than in v0.53.

### G-C2 (C, read): HEAPTRAP

`scripts/emulib/heaptrap.py`. Read whole; the control is real (a child that must exit 98 with the guard's line).
Two notes: `live` is filled and never read (dead); and a block freed and handed out again by any path that does
not leave through `0x401201BA` would read as a double free at its next free, failing a step for nothing. The
docstring says malloc has one rts; I could not check that without the image. It fails safe.

### Checked and found right

- `perc/dsl.py` 530-533 (`I12 = data32`): R12 is no longer written by a leaf call. The model never set it, so the
  DSP is now nearer its model; the SHARC steps' bit equality is the proof and is the build session's run.
- `guard_expect`'s `JTYPE` and `keep`: both run under the same trigger bit of the same slot in the same block
  (`guard.py` 735-741 and 796-801), in every GUARD mode, so the tag `keep` stores is the record `guard_expect` read
  for that slot. `keep` clobbers R9, R12, R13, I4 after their last use in `ease`; the kept-cost block below reloads
  what it reads.
- `jump.c`'s merge by bit (2S-C1): a setting put back to its default in the first moments is kept.
- `ship_gate.py`'s wider symbols check; `dstrike` and `dkept` are in `gate_sharc.GROUPS`; `heaptrap` is in `EMU`
  with its control; fact 8b raises the count the gate asks for. Nothing loosened.
- `smp_sets_push` only raises a flag, so `reset()` then `load()` on a project change sends one K_SETS, not two.

## 3. Time and memory

Nothing measured in cycles. The build session's figures, not re-measured: the DSP image 1,048,022 of 1,048,575
(553 to spare, after the leaf call's 476 back and STRIKE_EXPECT's code). Mine, steps: the strike spread in S-B1's
table (ledger row added).

## 4. What nobody asked

**The subsystem taken: MACHINE SEL and what a machine is at its first note** (owed since REVIEW-v0.53-2, and where
Q-R-13 points). Read: `smp_machine_commit` (`rec.c` 1248-1340) and the defaults it writes; played on the models:
the STRATA and FASCIA init patches held. **Next in turn: the rest of the machine pages (the screens of each machine
against the owner's rules, in the emulator), then each engine.**

- **Does stock have this and is ours weaker?** As far as I know (not checked on a unit or in the image), stock's
  tonal machines hold with the key at their init patch and only its drum machine rings down. STRATA is offered as a
  synth and its init patch does not hold (P-B1). That is weaker from the player's seat, whatever the model's reasons.
- **Measured or assumed?** `EXPECT` is now measured per type (TAKEN 3E-C1, rprof; KICK covered by 1 %). The 1.25
  and the half-table floor of STRIKE_EXPECT are chosen, not measured against panels: S-B1 is that measurement.
  VOICES 1 at MACHINE SEL is the owner's decision; it is on the quick guide.
- **The first five minutes.** MACHINE SEL -> STRATA -> hold a chord: one voice (VOICES 1), and it dies in a second.
  Two surprises on the first note, one of them written down.
- **What can never be seen.** A project load that changes MSTR DRIVE (D-C2). A strike cut by the deadline after an
  under-expectation shows only as DEADLINE n on the FUNC line.
- **Never tested because its author wrote the test.** Fact 8b (G-C1); `dstrike`'s one panel (S-B1).
- **A simpler way.** For D-C1, D-C3 and D-C4 together: one flag that means "this project has its own", set where
  the player chooses and where a record with it loads, and the three bytes written only under it.

**The users' reports, each with a cause** (QA's assessment of 2026-12-08):

| id | complaint | cause |
|---|---|---|
| Q-R-13, FASCIA and STRATA fade shortly after selection | recurring (Q-R-12's family) | **A candidate, measured: the init patches' own ring-down (P-B1).** Not confirmed with the reporter. The guard's part was cleared at K 1 by QA's runner. |
| Q-R-13, JUNCTION HAT and CYMBAL glitch and skip | recurring | **Unexplained** (B by the charter). v0.53 (HAT at half rate, ECO) and v0.54 (STRIKE_EXPECT) lighten what the walk asks; S-B1 says where v0.54 can cut a hit v0.53 delayed. The reporter's pattern and FUNC line are still awaited. |
| Q-R-14, the master volume after the clip | a request | Not answered: one test on a unit (record MAIN over USB, turn VOLUME), on the owner's list. |
| Q-R-10, MAIN records nothing (LR IN the source) | open | Unexplained, unverified; nothing new in this diff. |

## 5. Optimizations

None done, none proposed: v0.54 adds no engine work and this pass had no cost model.

## 6. For the build session

- `test/test_waverider_dsp.py` 573-576 still holds `LASTS + 64 <= JUNCTION_METAL_L1`; `AT`, `RUN` and `STRIKE` now
  fill the span to its last word. An assert `STRIKE + 0x40 <= dsp.JUNCTION_METAL_L1` in `guard.py`, and the comment
  at `dsp.py` 356 ("16 words") brought up to date.
- `jump.c` 144 and 151: `extern u8 tn_drive_own` twice in neighbouring blocks.
- `heaptrap.py`: `live` unused.
- `emu_tune.py` 8b: drive it through `clip_set`'s effects (both bytes), read the settings sector after, add SAVE AS.
- `dstrike`: the heavier panel on the same record (S-B1).
- The quick guide and the manual: MSTR DRIVE per project; STRATA's first note (P-B1), whichever way it is decided.
- Ask Q-R-13's reporter whether the fade is on the patch as selected.

## 7. Not checked

- Cycles of anything; the SHARC runner and the emulator steps (`dstrike`, `dkept`, `dtail`, `heaptrap`, `tunerec`
  as run are the build session's); whether `fascia.asm`, `smp.asm`, `smear.asm`, `mverb.asm` and the two code JSONs
  are fresh from their programs (the gate's `code-fresh`): the generated files were not read.
- The screens in the emulator (no bench): the diff changes no drawing code.
- Whether stock's malloc has a second exit (G-C2); whether a kept strike (`TRIG_KEPT`) re-enters the trigger word
  on its next block so `guard_expect` and `keep` see it (`keep_struck` keeps the slot's bit in `KEPT`; where `KEPT`
  is put back into the word the leaf tests was not followed).
- Pitch and velocity in S-B1 (note 60, one velocity); retriggers while a voice rings (REVIEW-v0.53-3 measured HAT's
  at 34,184 steps against a 46,472 strike: a fresh strike after a run of retriggers is the same under case).
- The bench's feedback folder itself (`De-Pattern/DN2-Rift-bench` is not reachable from this scheduled run).
