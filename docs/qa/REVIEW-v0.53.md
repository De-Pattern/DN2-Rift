# REVIEW v0.53 (`rc/v0.53` at `a1ed8d46`, against the tag `v0.52`)

**The second pass (rc/v0.53 at `4424cc3d`: this report's items as taken, HALF, QUAL ECO) is `REVIEW-v0.53-2.md`.**

2026-12-08. The task fired with no message; `rc/v0.53` is the newest `rc/*` with no review. Advisory: the build
session decides every item.

Fired again the same hour with a message naming this commit (`a1ed8d463`, last tag v0.52): the same commit and
the same delta this pass read, so the report stands as it is.

**How this pass was done.** By reading, plus two small measurements of my own that need no bench (marked
*measured*). No SHARC runner, no ColdFire emulator, no stock image, and the models do not import here (the
Machinedrum ROM is not in this session). **No cycle, step or time below is mine**; every such figure is arithmetic
on the source's own constants and says so. The bench repository is not attached to this task (a scheduled run
cannot add it): the users' reports are QA's assessment of 2026-12-07 as it stands in the project, by id only.

## 1. Headline

**Nothing found that could harm a unit or lose data.** Examined for that: the settings sector's reuse of its
MASTER CLIP bit, the frame word LONGHAND writes, the pool's new library look (`lx_build` in the list staging), the
guard's new word `KILL0` and its place in the zeroed state block.

Two things a player would meet, both in the guard, both from changes that are right in intent:

1. **A voice its deadline met is then expected at the cap for good (G-B1, B, read).** `DEAD_COST` stores
   `COST_MASK` (16,777,215) as its cost. The walk reads a cost as 200,000 at most and asks 1.25 x that: 250,000
   of a nominal 400,000 `LIMIT` (187,500 on LOOSE, the default). The easing cannot bring it down. So after one
   deadline the voice is let in only when the walk reaches its slot with that much to spare, whatever it really
   costs. For a held FASCIA or STRATA note that is Q-R-12's symptom again, now with a fade: it goes quiet and
   stays quiet while the tracks before it are busy. For a drum it is the next hits kept, then dropped.
2. **`DEAD_TAIL`'s tail is cut by `DEAD_COST` and can come back as a blip (T-B1, B, read).** The met voice is
   the one left out on the next block, so its tail does not play; when it is let in later the tail resumes from
   the level it had at the cut. `dtail` runs with the GUARD OFF, where `DEAD_COST` does nothing, so the two
   were never run together.

Then, for MSTR DRIVE: its frame word has never been seen to move (M-B1), and its knob reaches the DSP in steps
with nothing to smooth them (M-B2).

## 2. Findings

### G-B1 (B, read): `DEAD_COST` marks a met voice dearer than any voice can be, and nothing eases it

`src/dnfw/perc/guard.py` 770-774 (`after()`), 720-725 (`before()`), 1056-1071 (`skipped()`'s `ease`).

- On a block where `KILLS` moved, the slot's cost becomes `COST_MASK`, 16,777,215 cycles.
- `before()` reads it as `MIN(cost, COST_CAP)` = 200,000, then `+ cost >> grow` (grow 2): **250,000**. LOOSE takes
  a quarter off: 187,500. `LIMIT_DEFAULT` is 400,000. So the voice runs only if the walk reaches its slot by
  150,000 cycles into the frame on SAFE, 212,500 on LOOSE. (Arithmetic on the constants, not a run.)
- The comment says the expectation is "eased a quarter a block, as any left-out voice's". It is not, twice over:
  - the easing works on the stored word. From 16,777,215 it takes 16 left-out blocks at 0.75 before the word is
    under the 200,000 cap, and only then does what the walk asks begin to fall;
  - `ease` runs for a note's first `EASE_AT` (2) strikes only. After two left-out blocks the word stays at about
    9.4 million: read as 200,000, for as long as the voice is not run.
- What ends it: a block with that much room at its slot (the voice runs, its real cost is stored), or OFF.
- What the player gets. A deadline is met when the frame is full. The tracks before the slot are then the ones
  using the time, so the room is least likely exactly then.
  - **A held FASCIA / STRATA note** (`fascia/program.py` 1141 counts a kill too): met once, it fades out
    (CLICKLESS) and waits for 250,000 free, though it may cost a third of that. v0.52's `fdead` was "one late
    block no longer silences a held FASCIA note"; this puts the silence back by another road. It is Q-R-12's
    wording (fades out, stays silent) and RIFT-B-012 / RIFT-B-019's.
  - **A JUNCTION hit**: the slot's next strikes are expected at the cap. Left out on its struck block, a note is
    kept `KEEP_MAX` (6) blocks, then lost: a missing hit with time free (Q-R-2's class, v0.49).
  - JUNCTION's dropped trig (`junction/program.py` 1801) counts a kill too, so a hit dropped for `TRIG_ROOM`
    marks the slot the same way.
- Why the gate does not show it: `fdead`, `qwrap`, `dtail` and `dcrush` make the overload with one late block or
  a clock factor, and the blocks after it have room at every slot. Nothing runs a frame that stays, say, 70 %
  full after a kill, which is the state a busy pattern is in.
- D-B1's own aim (a met voice's cut-short cost reads as cheap) needs only a cost that is not cheap. Two ways,
  the build session's choice:
  1. least change: store what was expected of it this block (the word as `before()` read it, kept in a guard
     word) when that is larger than the cut-short measurement. A voice that met its deadline is then asked what
     it was asked before, not less, and never more than it has ever cost;
  2. or store `COST_CAP`, not `COST_MASK`, and let `ease` run on a killed slot past `EASE_AT`: 250,000, then
     187,500, 140,600, 105,500 on SAFE. Still a cliff of several blocks, but one that ends.
- Proposed gate case (with its control): after a kill, hold every later block at a load where the met voice's
  real cost fits and 250,000 does not; the voice must sound again within N blocks. The control: v0.53 as it is.

### T-B1 (B, read): the tail `DEAD_TAIL` promises is not what plays on SAFE and LOOSE

`src/dnfw/junction/program.py` 1808-1834 (`tail`), 1663-1664; `guard.py` 770-774, 870-912; `scripts/sharc_waverider_m5.py` 6407 (`step_dtail`).

- A JUNCTION voice its deadline meets sets `dst` and is to decay by 0.97 a sample over the next blocks.
- The same block, `DEAD_COST` marks it (G-B1). On SAFE and LOOSE it is left out the next block unless the frame
  has the cap's room. `skipped()` ramps its buffer to 0 from its last sample: no click, but not the tail either.
- The engine does not know. `dst` stays 1, `on` stays 1, `dl` keeps the level it had at the cut. When the slot is
  next let in with no new note, `tail()` goes on from that `dl`, and CLICKLESS fades the block in: silence, then a
  bump that rises to about 0.38 of the cut's level over one block (0.97^32) and decays over the next few. A new
  note first clears `dst`, so the bump is heard only where room comes back before the next hit.
- `dtail` pokes the GUARD OFF (`sets + 4 = 2`) in both cases. OFF masks the expectation, so `DEAD_COST` never
  leaves the voice out there. Its measure (no step over 1/8 of the level) would pass a faded-in bump anyway.
- Simplest: `tail()` ends the voice (`on` 0, `dst` 0, zeros) when the slot did not run the block before (the
  guard's `AT` + 1 is not `BLOCKS`, the test CLICKLESS already makes). And run `dtail` on SAFE and LOOSE too,
  with a check that nothing sounds on the slot after its fade until its next note.

### M-B1 (B, read): the frame word of the master overdrive has never been seen to move

`csrc/sampler/rectrig.c` 887-914 (`FRAME_MOVD` 1320); `scripts/emu_settings.py` 143-166; `docs/fx-master-modulation.md` §0.

- The index comes from a static read. That document says of itself: "The frame the DSP is sent was not observed
  moving", and names the experiment that would settle it.
- The settings step writes the word itself, calls `ms_frame` with a copy of 0 bytes, and reads the word back. It
  proves the hook zeroes word 1320 and sends its value. It cannot tell whether word 1320 is the overdrive.
- If it is another word: on LONGHAND that FX or master value is held at 0 every frame, the stock overdrive stays
  on under Longhand, and the drive follows the wrong knob. A sound fault, not a harm, and the owner would hear
  it at the first flash; a flash is what the gate is there to save.
- One case closes it: in the emulator, set Master Overdrive by stock's own path (the panel, or its parameter
  set) on STOCK and watch word 1320 take `value << 8`; the control, another master parameter, leaves it alone.
- With it, unanswered since v0.51 (C-B1.3, deferred to the owner's unit): with a USB host attached, is `MIX_BUF`
  the mix that is heard? v0.51's stake was a clip that did nothing. v0.53's is larger: on LONGHAND the stock
  overdrive is held at 0 everywhere, so if `mclip` does not act in that state the overdrive knob does nothing
  at all with the cable in. One line for the owner's unit: LONGHAND, the knob up, the cable in and out.

### M-B2 (B, read; the sizes measured): the knob reaches the DSP in steps, unsmoothed

`src/dnfw/sampler/program.py` 3636-3654 (`pvg`, `pvw` set once a block from the SETS word); `link.c` 1105-1113.

- The value travels ColdFire frame -> `smp_sets_push` -> the link's next range -> DDR -> `mclip`'s next block.
  The gain `g` and the fade `w` then change in one sample.
- *Measured* from the model's curve in float64 (my script, the source's constants): a single knob step moves a
  held sample by 0.004 of full scale at most (at 0.5, step 15 to 16; about -48 dBFS). A hand's turn is fine if
  each step arrives alone. A jump from 0 to 127 moves a sample at 0.5 by 0.32: a click on a loud master.
- Jumps happen when the link is busy (a sample loading: the SETS range waits its turn, then the knob's latest
  value lands at once), on a pattern change that carries another overdrive value, and on anything that sets the
  parameter by more than a step.
- Does stock smooth its own overdrive? Not known here; if it does, ours is weaker than what it replaces. A
  one-pole on `g` and `w` across the block (two more words, a few instructions in a routine with 162 bytes of its
  room left) would make every case a glide.
- Also: on the switch STOCK -> LONGHAND the frame is zeroed at once and the SETS word arrives later, so for that
  stretch there is neither drive (C).

### M-C1 (C, read): what LONGHAND does to what is already saved

- The sector's bit is reused: a saved MASTER CLIP ON opens as LONGHAND (the manual says so). What it does not
  say: every project whose master overdrive is above 0 then sounds different, since the stock overdrive at that
  value is replaced by Longhand at that value. Knob 0 is v0.51's clip, unchanged. One sentence in the release
  post for whoever had CLIP ON.
- The setting is the unit's (one sector on the +Drive), the overdrive value is each pattern's. A project made on
  one setting is a different mix on the other, and nothing on the master page says which the knob is. A question
  for the owner, not a defect: should the choice travel with the project?
- *Measured* (same script): Longhand's gain under a small signal is +0.84 dB at knob 16, +3.1 dB at 64, +5.7 dB
  at 127; full scale is reached at +3.1, +0.8 and -1.8 dBFS in. The manual's "about 5 dB louder" holds.

### M-C2 (C, measured): the sine fit holds, with one harmless property

Float32, Horner as `sin_of` emits it, over 2,000,001 points of [0, pi/2] and the last 200,001 floats under pi/2:
the largest value is 0.99999988 (never past 1.0), the largest error 3.95e-7 (the comment says 3.8e-7). The curve
is not strictly monotone in float32: steps of one ulp (1.2e-7) down, at -138 dB. Nothing to do.

### S-B1 (B, read; Part 2): a setting changed before the +Drive is up wipes the other two

`csrc/jump/jump.c` 118-155.

- `jmp_poll` reads the sector once, and only `if (!jmp_dirty ...)`. A change made before `set_ok()` (PTN + YES
  for DIRECT JUMP, or RIFT SETTINGS) sets `jmp_dirty`. The read is then skipped, `jmp_loaded` is set, and the
  write stores RAM's values for everything: the one just changed, and the power-on defaults for the others.
- So: DIRECT JUMP toggled in the first moments after power-on resets the GUARD to LOOSE (with its "chosen" bit
  set, so it sticks) and MSTR DRIVE to STOCK. No sign on the screen. How long the window is was not measured.
- Likewise a read that fails once (`BLK_READ` not 0) leaves the defaults in RAM for the session, and the next
  change writes them over a sector that may be good (C).
- Fix: always read first; keep from the sector every field the player has not touched since power-on (a mask of
  three bits).

### P-C1 (C, read): the pool's library look sorts the whole library at each soft build

`csrc/sampler/pools.c` 186-214, 533-535, 599-603.

- `res_fresh` rebuilds when `res_soft` differs from `smp_pl_soft`, so one soft look costs two builds (into soft,
  and back at the next hard look), and each soft one now shell-sorts every used library entry through
  `smp_lib_sum()`. v0.52's review noted a queue of loads in a full pool builds per sample. Its time on a large
  library is not measured anywhere; it runs in the UI's pass.
- The staging: `LX` lies over `W_SUMS` and `W_DIR`. Every `snapshot()` is followed at once by its `list_write()`
  and `apply()` uses its read at once (read: 811-812, 897-898, 922-924, 1175-1177, 1206-1208, 706-790), so the
  comment's claim holds **if** nothing else of ours runs while a stock block read or write is in progress. Not
  checked: whether `BLK_READ` / `BLK_WRITE` can yield to a caller of `pool_room`.

### L-C1 (C, read): the settings range goes before every sample range

`link.c` 1105: `smp_sets_due` is served before wirings and slots. Until v0.52 it was set by a key press. Now a
moving knob sets it every frame the value changes, and each one takes the link's next range. A turn is short. If
the overdrive is ever given a modulation source (the plan in `docs/fx-master-modulation.md`), a load would wait
for as long as it moves. Send it at most once every few frames, or after the ranges in progress.

### D-C1 (C, read): the settings page's second row

`smp_page.c` 2371, 2379: "LONGHAND" is centred on x 92 in the stock font, and its "<" is at x 69. "ON" left that
arrow far clear; eight letters may not. The owner's rule is that nothing touches. The settings step already takes
this screen (`settings_clip_on`): look at it. Not rendered here.

### R-C1 (C, read): the rc tree's own `release.yml` and `FIRMWARE.md` are old

`rc/v0.53`'s `.github/workflows/release.yml` is without main's two checks (no release without its cleared build
and gate record; the tag input matched before use), and its `FIRMWARE.md` ends at v0.24. A merge keeps main's,
as it has each release. A conflict resolved toward the tree, or a file copied from it, would take the checks out
without a word. Bring the tree's copies up to main's once.

## 3. Time and memory

Not measured (no runner). The build session's own figures for IDLE_SKIP are in `TAKEN-v0.53.md` and are not
repeated here as mine.

*Measured*, the generated objects' bytes (`object_parcels_be`, v0.52 -> rc/v0.53): `pvmix` 916 -> 1,118 (+202;
its room is 1,280, so 162 left), `perc` 10,768 -> 10,804 (+36), `fascia` 158,446 -> 158,982 (+536). +774 in all.

Asked, not measured: `mclip` now runs both curves on every sample of every block on LONGHAND (the Longhand sine
and the clip's test; v0.51 ran the series only above the knee), 49 more instructions in the object. Its cost per
block belongs in the ledger, and in whatever the guard takes as the stock tail's room.

## 4. What nobody asked: saved data and project changes

Taken in turn (owed since v0.51's review; the bench's feedback could not be read). Read: the settings sector
(`jump.c`), what v0.53 does to state an older version saved, the pool's give-back as changed. **Next in turn:
MACHINE SEL and the machine pages.**

- **Does stock have this?** Stock keeps its own global settings in its own store. Ours is one sector, one copy, a
  check of `~s[0] ^ s[1] ^ s[2]`, no read-back. A write cut by power-off reads as "no sector": GUARD, DIRECT
  JUMP and MSTR DRIVE all return to defaults with no sign (C). The lists beside it keep two copies and a
  sequence; three settings could ride in a list's header, or the sector could be written twice.
- **Measured or assumed?** `DEAD_COST`'s cost (G-B1): assumed, and wrong in the safe direction, with no count of
  how often. `TAIL_K` 0.97 and `TAIL_END` 1e-4: chosen; the tail's length was computed, not heard on a unit.
  `FRAME_MOVD` (M-B1): read, never observed. `DRIVE_FADE` 16 and the A range 0.36 to 0.50: the owner's ear on
  renders, which is the right instrument.
- **The first five minutes.** A player upgrading with MASTER CLIP ON gets LONGHAND and a different master on any
  project with overdrive up (M-C1). A player on STOCK meets nothing new. A player who toggles DIRECT JUMP while
  the unit is still starting loses the other settings (S-B1).
- **What can never be seen.** A voice held out by G-B1 shows as the CPU mark at most; the FUNC line's counts do
  not say "expected at the cap". A killed slot's stored cost is on the FUNC line as `TRK` only once it has run
  again. LONGHAND has no sign outside RIFT SETTINGS.
- **Never tested because its author wrote its test.** `dtail` without the guard that `DEAD_COST` lives in (T-B1).
  The settings step planting the word it then reads (M-B1). No step runs an old sector (CLIP ON, v0.52's) into
  v0.53 and reads LONGHAND with the knob's value sent.
- **A simpler way.** G-B1's first fix is one stored word in place of a constant. For MSTR DRIVE, the knob could
  ride in the frame itself: the DSP reads the frame every block, so a word the stock DSP ignores, or the
  overdrive word read by `mclip` before the ColdFire-side zero is replaced by a DSP-side skip, would need no
  link message, no `ms_movd`, no priority question (L-C1) and would arrive with the frame (M-B2's latency gone).
  A proposal of a few hours, not started.

### The users' reports

| report | cause |
|---|---|
| Q-R-12, with RIFT-B-012 and RIFT-B-019 (a FASCIA or STRATA voice fades and stays silent; "after 64 steps") | v0.52 named two (a note-off lost on a left-out block; a held note met by one late block) and the build session's `qwrap` covers the wrap. **v0.53 adds a third road to the same symptom: G-B1.** The 64-step report itself: still not tied to a cause by a run on a reporter's pattern |
| YT-1 (JUNCTION, "errors and clicks") | named: a left-out block's step back to full size, and the deadline's 8-sample cut. CLICKLESS and DEAD_TAIL answer both; T-B1 is what is left |
| Q-R-2 (a CLAP that does not always trigger, v0.49) | named then (the strike's expectation). G-B1 can bring it back after any kill |

No assessment newer than 2026-12-07 was readable in this run.

## 5. Optimizations

None done: nothing can be measured or proved bit for bit here, and the charter wants both.

Proposed: the knob in the frame (section 4), about three hours; `lx_build` once per pool revision instead of per
soft build (P-C1), under an hour.

Examined and left: IDLE_SKIP in JUNCTION, STRATA, SPALL and CONTOUR. `read_knobs` in all four writes only the
block's scratch and the `eff` array, `k146` is used nowhere else, and an idle slot goes to `zeros`. A note kept
for a later block is read on the block it is struck. SILT and LIGATURE are rightly off. Nothing found by reading.

## 6. For the build session

1. `guard.py` 773: not `COST_MASK` (G-B1). Then a case with the frame kept full after a kill.
2. `junction/program.py` `tail()`: end when the slot did not run the block before; `dtail` on SAFE and LOOSE (T-B1).
3. `emu_settings.py`: Master Overdrive set by stock's path, word 1320 watched, with a control (M-B1).
4. `jump.c` 127: read the sector whatever `jmp_dirty` says (S-B1).
5. `sampler/program.py` `mclip`: `g` and `w` glided across the block (M-B2).
6. The release post: CLIP ON becomes LONGHAND and changes a master with overdrive up (M-C1).
7. `smp_page.c` 2371: look at the LONGHAND row's screen (D-C1).
8. `guard.py` 114-118: `DEAD_COST`'s comment, once the rule is settled.
9. The tree's `release.yml` and `FIRMWARE.md` brought up to main's (R-C1).
10. `program.py` 56-57: the trailing comments on `SC_WORDS` have run together on one line.

## 7. Not checked

- Anything by a run: every runner step, the emulator steps, the cost model, the screens, the renders.
- Whether a kill happens at all in the owner's patterns on v0.53, and so how often G-B1 and T-B1 would be met:
  `smp_kills` on the unit says.
- Whether Master Overdrive can be locked on a trig, and whether stock smooths it.
- `BLK_READ` / `BLK_WRITE` yielding (P-C1); the window before `set_ok()` (S-B1).
- CLICKLESS's fade-in registers against each engine's (`I4`, `R8`..`R13` after the voice): the SHARC runner's
  bit-for-bit steps are the proof, and they are the build session's.
- The DSP upload's and the image's bytes to spare, the ColdFire chunk's size.
- The manual and the quick guide beyond the MSTR DRIVE entries; `gen_rift_manual.py`'s other edits.
- The bench's `feedback/LATEST.md`: the repository `De-Pattern/DN2-Rift-bench` is not attached to this task.
