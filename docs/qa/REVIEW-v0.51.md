# Review of v0.51 CLIP (`rc/v0.51` at `e855ba9d`)

Fired 2026-12-06, 19:39 UTC, with no message: `rc/v0.51` is the newest `rc/*` with no report. The last released
tag is `v0.49`; v0.50's two passes (`REVIEW-v0.50.md`, on `3579b93d` and `7531a909`) and their `TAKEN-v0.50.md`
are in this tree, so Part 1 is what came after them: `54b92236..e855ba9d` (the previous `rc/v0.50`'s head to this
one), twelve commits.

**How it was done: by reading, and two things run.** No emulator, no SHARC runner, no stock firmware in this
session. `De-Pattern/DN2-Rift-bench` was refused again (a scheduled run cannot add a repository), so the users'
reports were read from QA's assessment of 2026-12-06 in the owner's project and are named by id only. The unit
tests could not be collected (`test_junction_program.py` needs the Machinedrum image, not here), so the DSP's run
mode was not run either. What was run: the SLICE editor's new zoom arithmetic, transcribed line for line into
Python (Z-B1), and the objects' byte counts. **No cycle was measured.** Every finding says "read", "counted"
(instructions in a generated listing) or "run: arithmetic".

**Fired again (2026-12-06, 19:51 UTC)** with the build session's line: v0.51 CLIP, `rc/v0.51` at `e855ba9db`, last
released tag `v0.49`, to be read against `rc/v0.50` at `54b922363` (v0.50 gating there). That is the commit and the
delta this report already read (`54b92236..e855ba9d`; neither branch has moved), and every item the line names is
covered: MASTER CLIP (C-B1), the zoom (Z-B1, with its fix on this branch at `b21b5bcb`), `HIT_CACHE` (H-C1, H-C2),
T-B1 (G-B2), T-B3 (G-B1), D-B4 (K-B1), 2K-B3, fact 14's control and H5 (X-B1's table, the Lesser list). No second
pass (the charter: one pass a release): the report stands as pushed (`a843cf3d`), with the ledger's row (`d11f02f7`).

## 1. Headline

**Nothing found that could harm a unit or lose data.** The settings sector's new bit, the SETS words' third
word, the pools' new bound and the link's new unit were each read for that and are listed under section 7's
"examined".

What a player would meet, most important first:

- **Z-B1. The new ZOOM does not keep the point where it is: it slides to the left edge of the screen** as the view
  gets deep, which is where the micro edits it was made for happen. Run (arithmetic). A two-line fix is on this
  branch.
- **G-B1. A FASCIA or SILT voice the deadline meets now fades and comes back every block, with nothing to stop it
  and nothing on the screen.** Under a load that lasts, v0.50's silence becomes a block-rate buzz. Read; no step
  runs it.
- **G-B2. The kept strike and JUNCTION's own drop test use the same number at two different moments**, so a note
  can still be dropped silently between them; `TRIG_ROOM` is one machine's measure applied to every machine; and
  each block a strike waits is a strike against a JUNCTION or SILT voice's three. Read; no step runs it.
- **C-B1. MASTER CLIP: "never past full scale" is not true while a sample is previewed**, its cost is not
  in the ledger though it comes out of the voices' time, and whether it acts on what leaves by USB, or at all with
  a USB host attached (Q-R-10), is not known.
- **K-B1. VOICES ENDED counts three things, and after this release two of them are not voices ended.**
- **X-B1. Four of this release's behaviours came with no step**, and nine items `TAKEN-v0.50.md` deferred to
  v0.51 are not in it.
- **U-B1. Q-R-10 and Q-R-11 still have no cause.**

## 2. Findings

### Z-B1 (B, run: arithmetic). ZOOM slides the focus to the left edge

`csrc/sampler/slice.c`, `edit_knob` case 6 (838 on; the line is 847): the focus's place in the view is

    rel = seen ? (anchor - view0) / ((old >> 8) + 1u) : 128u;      /* "its place in the view, 0..256" */

It is 0..256 only when `old` is a large multiple of 256. For a view of `old` frames the divisor is
`floor(old / 256) + 1`, so the place comes out scaled by `k / (k + 1)` for `old` in `[256 k, 256 (k + 1))`, and
under 256 frames it is in frames, not 256ths. Then it is truncated, and the new offset is truncated again. Every
detent moves the point left, and there are now sixteen detents an octave.

Run with the function transcribed (`view_n`, `zmax`, case 6), one detent at a time as a hand turns it, the focus
placed at 0.75 of the view after the first octave, a 96,000-frame sample (2 s):

| view (frames) | 24,000 | 12,000 | 6,000 | 3,000 | 1,500 | 750 | 375 | 187 |
|---|---|---|---|---|---|---|---|---|
| the focus's place, as written | 0.672 | 0.574 | 0.433 | 0.246 | 0.089 | 0.000 | 0.000 | 0.000 |
| with the fix below | 0.750 | 0.750 | 0.750 | 0.750 | 0.750 | 0.751 | 0.749 | 0.754 |

The same from 0.5 (0.438 ... 0.035, 0.0) and for 480,000 and 24,000 frames. Zooming out again from the deepest view
leaves it at 0.03 (it started at 0.75). So below about 1,500 frames the point sits on the left edge: for START
nothing before it is seen, and for END, the case the tester asked for, only what comes *after* the END is seen.
The release note says "keeping it where it is on the screen".

Why the step passed: `emu_slicefine.py` 3b turns the octave as **one** call, `knob(6, 16)`, twice, from the full
view (views of n/2 and n/4, where `old >> 8` is large), within n/128. It never turns a detent at a time and never
goes deep.

**The fix (commit on this branch, source only, not compiled here: no ColdFire toolchain):** the place rounded and
in 256ths at any size, the offset rounded:

    u32 x = anchor - view0;
    u32 rel = !seen ? 128u : old >= (1u << 24) ? (x + (old >> 9)) / (old >> 8) : ((x << 8) + (old >> 1)) / old;
    if (rel > 256u) rel = 256u;
    ...
    u32 off = (v >> 8) * rel + (((v & 255u) * rel + 128u) >> 8);

(`x <= old < 2^24` in the second branch, so `x << 8` cannot overflow.) **Step to add:** 3b a detent at a time down
to `zmax()` and back, the focus within 2 % of its place throughout; negative control: the divisor as it was.

Lesser, same commit (C): from the full view to the deepest is now 144 detents for 2 s and 176 for 10 s (run:
`zmax()`), where it was 9 and 11. Sixteen an octave answers "too sensitive"; nobody has asked whether a
hundred and fifty turns is now too many. Is the encoder's step ever more than 1 a detent on the unit (the step's
own `knob(6, 8)` assumes so)? If not, eight an octave, or FUNC for a whole octave, wants the owner's hands.

### G-B1 (B, read). DEAD_RESUME: a fade every block, unbounded, unseen, untested

`fb01b0d6`: `fascia/program.py` 2746 (`died` no longer sets `ended`), `silt/program.py` 1586 (no `rest`).

- **Nothing bounds it.** The deadline's path does not go through the guard's `skipped()`: no strike, no
  `STEAL_SHORT`, no easing of the slot's cost. A voice the deadline meets on block n is entered again on block
  n + 1 with the same expectation. Where the overrun lasts (GUARD OFF, the case `dcrush` K3 OFF exists for; or
  LOOSE with an expectation that is too low), the last voice walked is met every block: its block is replaced by a
  ramp from the last sample to 0 (FASCIA: the whole block, `Z = zl (1 - RJ)`), then it starts again at full
  level with no fade in. That is a step at the block rate, 1,500 times a second. v0.50 gave silence there until
  the next note; v0.51 gives a buzz for as long as the load lasts. Not heard: read. It may be the lesser evil,
  but it should be chosen on a render, and bounded (after N blocks in a row, end as v0.50 did).
- **The state it resumes from is uneven.** FASCIA skips the modes not yet run when the clock passes (`fdl`, 1111:
  modes 4, 8, 12 ...), so on the next block the first modes are one block ahead of the rest.
- **Nothing shows.** `SKIPMASK` is not set, so the machine page's CPU mark stays off. The only trace is
  `KILLS` (K-B1), on RIFT SETTINGS with FUNC held.
- **No step.** The commit touches the two programs and nothing else. No script or test names `DEAD_RESUME`
  (searched `scripts/`, `test/`). D-B1's "one kill per machine, with `DEADLINE = False` as the control" was
  deferred to v0.51 and is not here either.
- **JUNCTION is not in it.** `junction/program.py` 1628 still ends the voice (`on = 0`). The release note is
  accurate about that ("a FASCIA or SILT note"). It may be right for a hit; it is the machine Q-R-11 names, and a
  long CYMBAL is not a short hit. One line of why in `TAKEN-v0.51.md`.

### G-B2 (B, read). The kept strike: one number at two clocks, one machine's measure for all, and the strikes

`7d7e1da9`: `perc/guard.py` 697 (`gbefore`: on a trigger block the limit is `max(HARD, LIMIT) - TRIG_ROOM`).

1. **The backstop still drops.** JUNCTION's `trig_deadline` (`junction/program.py` 1744) tests the same
   `max(HARD, LIMIT) - 40,000`, but later: after `gbefore` reads the clock come `expect`, the note, the velocity,
   the magic, `read_knobs` (32 knobs) and `vcopy` (the voice's words and now 39 more of MET, three instructions a
   word). A strike that passes the guard's test by less than that stretch fails JUNCTION's: dropped, not kept,
   no CPU mark, counted as a voice ended. The stretch was not measured here (a few thousand instructions by the
   listing). Either JUNCTION's `TRIG_ROOM` is smaller than the guard's by more than that stretch, or the drop goes
   (the guard's test is now the rule). There are two constants named `TRIG_ROOM` (`guard.py` 140, `junction/program.py`
   40) equal by hand; nothing asserts their relation.
2. **40,000 is CYMBAL's number.** It was measured for one machine's dearest strike (`37fc4115`). `_around_shared`
   applies it to every machine on the shared walk. For a machine whose strike is light, a note that would have
   finished is put off a block and the CPU mark lit for it (`skipped()` flags a struck slot). The ledger's header
   gives our voices about 250,000 cycles of the frame (666,667 less an idle 416,000): 40,000 is a sixth of that,
   on every trigger block. How often does it leave a strike out that would have fitted? That is the charter's
   question, and it has no number.
3. **A waiting strike is a strike.** For a `SHORT_STAMPS` slot, `skipped(short=True)` counts each left-out block
   and steals at `STEAL_SHORT` = 3, cleared only after `FORGIVE` blocks run in a row. A hit kept two blocks starts
   with two of its three used, and a hit kept three is stolen ("rests until its next note") while `keep_struck`
   would keep it to `KEEP_MAX` = 6. Which wins was not traced to the end here. In v0.50 a late JUNCTION strike
   entered and was dropped without touching the strikes.
4. **No step.** Nothing names `TRIG_KEPT`. Wanted in `dcrush`: a strike inside the last 40,000 sounds on the
   next block (its first sample one block late, bit for bit otherwise); `TRIG_KEPT = False` as the control; steals
   counted with it on and off.

### C-B1 (B, read and counted). MASTER CLIP

`380df877`: `sampler/program.py` 3580 to 3665, `pvmix` 3672.

1. **Past full scale while previewing.** `mclip` runs first, then the MAIN tap, then the preview is added to
   `MIX_BUF` at a quarter level. A master at the clip's ceiling plus a preview is over full scale again and
   stock's FIX clips it hard. "Never past full scale" (the page, the manual, the note) holds except while the
   +DRIVE browser previews. Either clip after the preview is added (the tap still before it), or say so.
2. **Its cost is the voices' cost, and is not measured.** Counted from `pvmix.asm`: 20 instructions a sample under
   the knee, 47 above it, 64 samples a block, so 1,280 to about 3,000 instructions every block it is on (silence
   included), 8 when off. It runs in the stock's tail, which the guard measures and holds at its peak
   (`guard.TAIL`), so ON takes its loudest block's cost out of `HARD` and `LIMIT`. No ledger row, no `rcost` case.
   A register loop (the count in a register, `I1` post-modified, the constants loaded once) would be about a
   third of it; proposed, not written (O1).
3. **USB.** Not known whether what the unit sends as its main pair over USB leaves after this hook. And Q-R-10
   (MAIN records nothing with a USB host attached) says the same hook's `MIX_BUF` is not the mix in that state. If
   so MASTER CLIP silently does nothing there, with ON on the page. Two lines for the owner's unit: clip ON, a hot
   master, the cable in and out; and the same recorded over USB.
4. **Where stock clips.** The comment says `MIX_BUF` is after the master overdrive *and the volume*. Then the
   knee is at -6 dB of the converter whatever the volume knob says, and with the volume down the clip never acts.
   That is right only if the hard clip the tester heard is this FIX and not something before the volume. Was that
   measured on a unit or read? One sentence in the manual either way ("it acts on what reaches the outputs: with
   the volume down it has nothing to do").
5. Lesser (C): the first frames after power-on run with the clip off until the settings sector is read and
   pushed; ON/OFF under a loud master is a step of up to 0.08 in one sample (the curve at full scale gives 0.92);
   the series' top is 0.99992, then exactly 1.0 past `pi/2` (a step of -82 dB, harmless); the runner allows
   ASTATX's multiplier flags to differ for "clip on" only, where both runs' known bits agree (read: a narrow
   allowance, the off cases still compare every register).

### K-B1 (B, read). VOICES ENDED is three counts, and two are no longer endings

`e7321b1e`: `smp_page.c` 2410, `link.c` 582, `sampler/program.py` 3093. `guard.count_kill` is called from
JUNCTION's dropped trig (a note not played), JUNCTION's deadline (a voice ended), SILT's and FASCIA's deadline
(since `DEAD_RESUME`, a block faded, the voice playing on). The page calls the sum VOICES ENDED. On a FASCIA patch
under load it will count up fast while no voice ends; a tester's photo of it will be misread. `TAKEN-v0.50.md`
deferred "two counters" to v0.51; one arrived. Cheapest: call it DEADLINE and say in the manual what it sums.
Lesser: 16 bits, so it wraps at 65,536 (about 44 s of G-B1's every-block case); it shows only while the idle
packet is fresh.

### X-B1 (B, read). Steps that did not come, and deferrals that did not arrive

Charter, Part 1.3: every new feature brings its step in the same commit.

| commit | what | its step |
|---|---|---|
| `7d7e1da9` | the kept strike (`TRIG_KEPT`) | none (`guard.py`, `junction/program.py` only) |
| `fb01b0d6` | `DEAD_RESUME` | none (the two programs only) |
| `e7321b1e` | VOICES ENDED, TX unit 43 | none: no script reads `smp_kills` or unit 43 |
| `62c45171` | TAKES COMING BACK | none: `pools.c` only; fact 14 never reads the title's word |
| `399535e5` | a list entry out of the pool reserves nothing | none: `pools.c` only; `smp_pl_res_bad` is read by nothing |
| `931be0d4` | `HIT_CACHE` | yes (`test_v050_a_hit...`), see H-C1 |
| `380df877` | MASTER CLIP | yes (runner `pvmix`: on, off, no magic; `emu_settings`: the row, the sector, power-on) |
| `5520ebea` | ZOOM | yes, but see Z-B1 |
| `41fc6735` | fact 14's wrong LIBID | yes (it is the control) |

Deferred to v0.51 by `TAKEN-v0.50.md` and not found in `54b92236..e855ba9d`: D-B1's kill per machine with
`DEADLINE = False`; X-B1's switches' off positions as tests; T-C1's EXPECT after the deadline's cost; H-C3
(`rcost`); X-C2 (`sstress` allows 0.8 P); O1 (no per-sample `dl` store: `junction/program.py` 1617 still stores
it); 2K-B2 (a trimmed take's copy); 2K-B4 (the trace of `rectrig.c`'s save); fact 13's control (`skip_pl` 0); and
"`dcrush`: 0 at K2 SAFE". Each wants its line in `TAKEN-v0.51.md` with the release it now goes to.

### U-B1 (B). The users' reports

| id | state | cause |
|---|---|---|
| Q-R-10 (MAIN records nothing with USB attached; RIFT-B-021 likely the same) | **unexplained** | none found. Nothing in this release touches it; C-B1.3 now depends on it. QA's plan 1 (which USB CONFIG; is the preview audible with the cable in) is still the shortest way and is not in the tree |
| Q-R-11 (LIGATURE, JUNCTION silent after power-on or mid-play until the machine is switched back and forth) | **unexplained**, a candidate named | see section 4, "what a machine change clears" |
| Q-R-3 (HAT page 4), Q-R-5 (master tune) | deferred to v0.52 by `TAKEN-v0.50.md` | this note's "Coming next" should still say so |
| Q-R-1 / Q-R-2 (JUNCTION's cost) | answered by v0.49 to v0.51's work; no user has reported on it | `HIT_CACHE` is one more answer |

### Lesser (C)

- **H-C1 (read). `HIT_CACHE` holds by reading; its test is narrow.** Read for a stale word: the key is content
  (32 knob words, note, velocity), so a slot given to another track derives again; `fresh()` zeroes MET, so a
  slot another machine used starts with `kok` 0; nothing runs before the link's READY (`tables_in`), so no hit is
  cached from empty tables; `trig_derive`, `rows`, `page4` and `hit_derived` draw no noise and read no voice state;
  `hit_state` and the four layer routines read only the knobs, `vv`, and the four words put back (`mem`, `bias`,
  `tune`, `semis`); `coefs` reads the voice. No fault found. The test is each TYPE's **default** panel, one voice,
  knob 3 moved: nothing over WIRE 96, REBD 64, RING 96, page 4's structures or HAT's pages 2 and 3, and never two
  JUNCTION voices of different TYPEs in one frame (the derive's scratch `ar`, `tb` and `P` are shared by all
  slots; the cached path must not read them, and by reading it does not). Add: `test_random_panels_are_live`'s
  panels with the hit repeated, and a two-slot case.
- **H-C2 (counted). The cache costs every block.** MET grew 39 words; `vcopy` moves MET in and out of L1 on
  every block a voice is struck or sounding, at three instructions a word: about 230 instructions a sounding
  block. The commit gives strike blocks only (again / first). The steady block has no new number.
- **The note's "about a third less"** is KICK's (21,657 / 31,895: 32 %). CYMBAL's is 23 %, HAT's 22 % (the commit's
  own numbers). And the guard still plans by the uncached strike, as it must (p-locks on every step never hit the
  cache): the saving shows as headroom, not as more voices.
- **RIFT SETTINGS' bottom line** lost "NO BACK" (`smp_page.c` 2412). NO is the only way off the page.
- **`set_draw`'s spacing** (`smp_page.c` 2371 on): "MSTR CLIP" from x 6 against a box from x 64; the two text
  lines now 7 apart (were 8) and 10 under the box (were 12). Not measurable here: look at `emu_settings`'
  `settings_clip_on` and `settings_clip_off` screens for touching.
- **`smp_pl_res_bad`** (`pools.c` 474) counts on every `res_build`, not once an entry: it grows with every
  rebuild, and nothing shows it. A count per build (set to 0 at the top) would mean something.
- **TAKES COMING BACK** is the +DRIVE browser's title only (`smp_pl_word`). A player on the recorder or a sample
  page, where the missing take is met, sees nothing. 2K-B3 asked for the page.
- **The CPU mark will light more in v0.51 than in v0.50 at the same load**: a late JUNCTION strike was dropped
  unmarked, and is now left out by `skipped()`, which marks it. Correct, but say it in the note, or testers will
  report v0.51 as heavier.

## 3. Time and memory

Objects from `sharc_code.json` (bytes), by this review's count:

| object | v0.49 | `rc/v0.50` (`54b92236`) | `rc/v0.51` (`e855ba9d`) | change |
|---|---|---|---|---|
| `fascia` | 158,472 | 157,870 | 158,172 | +302 |
| `smp` | 25,146 | 25,170 | 25,190 | +20 |
| `pvmix` | 656 | 656 | 916 | +260 (room 744 -> 1,104; 188 left, 72 of them owed to hwrules) |
| `perc` | 10,676 | 10,738 | 10,738 | 0 |
| all objects | 214,022 | 213,506 | 214,088 | +582 |

The image's room and the ColdFire chunk were not counted (no build here). `TAKEN-v0.50.md` said "v0.51 must make
room before it adds code": v0.51 added 582 bytes of DSP objects. **No cycle was measured.** Cycles this release
owes the ledger: the JUNCTION steady block (H-C2), MASTER CLIP on, quiet and loud (C-B1.2), `gbefore` with
`TRIG_KEPT`.

## 4. What nobody asked: the link and the loader, from the player's seat

The subsystem taken: **the link and the loader** (next in the charter's list after the last review's two, and
where Q-R-11's first half points). Read: `link.c`'s table send (864, 1071 to 1090), `smp_load` and `load_poll`
(1309 to 1385), the give-up and retry (1492 to 1521), the SETS push (831 to 1112), `smp_tdm`'s new unit. **Not
the whole subsystem:** the slot loader, the preview, the area pushes and the DSP's side of the link were not read
this pass. Next in turn: saved data and project changes.

- **Does stock have this?** No: stock has no ColdFire-to-DSP bulk path of ours to borrow. Not weaker than stock's.
- **Measured or assumed?** `l_tries > 6` at a second each, the retry after 15,000 periods, "at most three times a
  power-on": all three are chosen numbers. `smp_retries` and `smp_load_retries` are counted and shown nowhere on
  the unit, so nobody knows how often a unit's link gives up.
- **L-B1 (B, read). Three retries for the whole session, then nothing, with no sign.** `l_retries_left` starts at
  3 and is never set back (`link.c` 1311; the only other use is the decrement, 1502). It is shared by the pool's
  load, LIGATURE's wirings and RIFT SETTINGS' push. After three bad spells on the link in one power-on, however
  many hours apart, the next push that is given up is gone: the GUARD or MASTER CLIP shows its new value and
  the DSP never has it; a wiring is not sent. If the spell is at power-on and it is the tables that fail, READY
  is never sent and **every RIFT machine is silent until a restart, with nothing on any screen** (a sample
  page says LOADING while a retry is owed, then nothing). Give the count back after a load that completes, and
  put a word on the page when it is spent.
- **What can never be seen:** the table state. QA's plan 2 asked for `smp_tables` and the retries on the
  diagnostics line, so one photo from a silent unit answers whether the tables arrived. Not in this tree
  (`smp_tables` is read by no page).
- **The first five minutes:** between power-on and the settings push the DSP has no SETS words: GUARD at its
  default, the clip off. Harmless, and brief when the link is well.
- **What a machine change clears (Q-R-11, mid-play): a candidate, read, not run.** A machine change does two
  things a new note does not: the voice's `fresh()` (its magic), and the guard's stamp (`gbefore` reads a slot's
  remembered cost as 0 when its stamp is another machine's, `guard.py` 673 to 677). A remembered cost that is too
  high (up to `COST_CAP` 200,000, against about 250,000 for all our voices) is eased by a quarter only on a note's
  first `EASE_AT` = 2 left-out blocks; a kept note is tried six blocks, then lost. So a slot with a poisoned cost
  can lose note after note, each with the CPU mark, until something zeroes the word, and "switch the machine back
  and forth" is exactly that. What would poison it (a block that carried the one-time table copy, an interrupt
  inside a voice) was not found. The fuzz scenario QA's plan 2 describes (fail if a left-out voice has not
  sounded within N notes) would settle it; so would the reporter saying whether the CPU mark is lit when it
  happens.
- **Never tested because its builder wrote the test:** Z-B1 is the plain case (the step turns the knob the way
  the code was written to be turned).
- **A simpler way:** one `TRIG_ROOM` (G-B2.1); one place for "a voice cannot finish" (the guard), with the
  machines' deadlines only as the thing that cannot be planned.

## 5. Optimizations

Done: none (no runner here to measure one, and the charter wants its cost before and after).

Proposed:

- **O1. `mclip` as a register loop** (C-B1.2): the count in a loop register, `I1` post-modified, 0.5, 2.0 and
  `pi/2` held in registers, the sign taken by `COPYSIGN`. By the listing about 7 instructions a sample under the
  knee instead of 20. The same floats in the same order, so bit for bit the runner's "clip on". Under an hour.
- **O2. MET's cache words out of the per-block copy** (H-C2): the key and the four hand-ons are read and written
  only at a trig; they can stay in the L2 home and be addressed there, leaving `vcopy` at its v0.50 length. Bit for
  bit. An hour, and it gives back the 230 instructions a block.

## 6. For the build session

1. Z-B1's fix (this branch, `slice.c`): compile, `--only` the slicefine step with 3b turned a detent at a time.
2. G-B2.1: make JUNCTION's `TRIG_ROOM` follow the guard's, less the entry stretch, or remove the drop.
3. G-B1: a bound on blocks faded in a row; a render of the every-block case for the owner; a `dcrush` case.
4. C-B1.1: the clip after the preview, or the sentence.
5. K-B1: the word on the page.
6. L-B1: `l_retries_left` back to 3 after a load that completes.
7. `TAKEN-v0.51.md`: a line for each of X-B1's ten deferrals.
8. The note: the CPU mark's change; "about a third" as "up to a third"; ZOOM's sentence once Z-B1 is in.
9. `smp_pl_res_bad` per build; "NO BACK" on the settings page.

## 7. Not checked, and what was examined

**Examined to say "nothing that could harm a unit or lose data":** `jump.c`'s sector (bit 4 beside the GUARD's
bits; an older build drops it and reads the rest; the check word unchanged; the step's power-on case with bit 4);
`link.c`'s SETS range (12 bytes inside the wirings' area by its `_Static_assert`; a missing or wrong magic reads
as off; only the value 1 turns the clip on); `pvmix`'s saved registers against what `mclip` uses (R0 to R3, R12,
R13, I1, ASTAT: all saved); `pools.c`'s new bound (no overflow: `fr <= POOL_BYTES / 2` before it is multiplied;
an entry it refuses reserves nothing and is otherwise untouched); `smp_ar_pending` (`ar_on` is cleared a take a
pass, so the word ends); TX unit 43 (inside the 64 units; the zero loop shortened by one); MET's 39 words (inside
the stride and its L1 place by the file's own asserts); `slice.c` (no division by zero: `old >= 1`; `zoom` to
256 at most; the view held inside the sample).

**Not checked:** anything on a unit or in an emulator; every cycle; the screens' pixels; the SHARC runner's
steps; `fascia.asm`, `smp.asm` and their JSON beyond `pvmix.asm`'s clip loop (generated, 26,000 lines changed);
whether the generated objects are these sources' (the gate's `code-fresh`); `dcrush`'s numbers in the commit
messages; the manual's HTML; the bench's `feedback/` (refused) beyond QA's assessment of 2026-12-06; the rest of
the link (section 4); the ColdFire chunk's size and the image's room.
