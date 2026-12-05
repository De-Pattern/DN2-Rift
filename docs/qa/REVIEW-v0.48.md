# Review of v0.48 (CLEAN: JUNCTION and SILT under the guard: whole hits, a fade, the order kept)

`rc/v0.48` at `3a960ee6`. No message came with the firing (2026-12-05, 06:50 UTC); `rc/v0.48` is the newest
`rc/*` with no review. The last released tag is `v0.45`; v0.46 and v0.47 were reviewed (`REVIEW-v0.46.md`,
`REVIEW-v0.47.md`, decisions in `TAKEN-v0.46.md` and `TAKEN-v0.47.md`), so Part 1 reads the six commits from
`407ac2a5` (the common point with `rc/v0.47`) to `3a960ee6`: `perc/guard.py`, `perc/program.py`,
`waverider/dsp.py`, the runner's `dcrush`, `gate_sharc.py`, `emu_machine_sweep.py`, one test, the manual's line.

**Fired again (2026-12-05, 06:59 UTC, after the second commit)** with the build session's line: v0.48,
`rc/v0.48`, `3a960ee6`, last released tag `v0.45`, the diff to be read from `rc/v0.47` at `99fcca7f`. The same
commit (`rc/v0.48` has not moved), and that range lies inside the one this report read: `99fcca7f` already
holds the two gate-test fixes (`emu_machine_sweep.py`, the runner following `glass.coldfire.ON`), the rest is
the same fourteen files. No second pass, nothing new: the report stands as first pushed at `133194fa`, 9
minutes after the first firing.

**How it was done: by reading, and four small things run here.** No emulator, no SHARC runner, no stock
firmware, no bench repository: this scheduled run was given `DN2-Rift` only (`DN2-Rift-bench` refused, and a
run cannot add a repository), so the users' reports could not be read and nothing was played. The tree's unit
tests did not start here (they need the Machinedrum file). Run or counted here: the object sizes in
`sharc_code.json` against `407ac2a5`; the instructions of the emitted `gafters` leaf and of the fade
(`fascia.asm`); the fade's arithmetic in 32-bit floats (20,000 starts: ends within 5e-7 of the start, -126 dB).
**No cycle was measured.** Every finding below is "read" unless it says otherwise; each names the run that
would settle it.

## 1. Headline

Nothing found that could harm a unit or lose data: the change is DSP-side only, its one new memory (16 words at
`0x2E4F00`) is loaded as zeros and tested, and a bad last sample (NaN, inf, 2.0 or more) fades from 0.

Five things a player would meet:

- **G-B1. SILT is not a drum, and it now has three lives a note.** SILT's start sound is a bowed string. A held
  SILT note is stopped for good at its third left-out block **anywhere in the note** (2 ms in total, not in a
  row), where v0.32 to v0.47 gave it 64 in a row. This is the owner's 2026-11-28 case again ("a FASCIA sound
  played over it cuts the SILT voice out"), and the gate's step for that case cannot see it.
- **G-B2. The screen shows nothing, and the manual says it does.** The CPU sign has been compiled out since
  v0.41 (`md_page.c:23`, `WR_CPU_MARK 0`; `page.c:475`). v0.48's manual line ends "The CPU sign still shows
  when it happens", and the manual's "Voices and CPU" paragraph still describes the sign. This is also why the
  owner's report of 2026-12-04 said "no CPU sign". A hit dropped whole, or stopped after 0.67 ms, has no sign.
- **G-B3. Two of the seven hits are still a tick.** The build's own dcrush result at K2: "CLAP and TOM a block
  and a fade": 0.67 ms of the hit and 0.67 ms of fade, every time, and both CYMBALs never heard. The gate step
  passes that. The likely cause is the guard's own arithmetic on the block after a strike (below).
- **G-B4. A stale last sample can click after a machine or pattern change.** `LASTS` is written only while the
  slot's machine is JUNCTION or SILT and cleared only by a fade. A track that leaves JUNCTION mid-hit and comes
  back (a pattern whose track is another machine, then the first pattern again) fades from the old sample, up
  to just under 2.0, if its first block back is left out: the downbeat after a pattern change is that block.
- **G-B5. Which hits are dropped is the track number's, every bar.** Hits struck together now tie on age, and
  the tie is broken by slot: the low tracks always play, the high ones always wait and are lost. A KICK on
  track 8 under seven JUNCTION tracks is the one that goes. Nothing says so.

**Part 2** took the guard's "left out" path whole, for every machine (section 4): four different rules, a fade
for two machines of nine, no fade back in for any.

## 2. Findings

### G-B1 (B; read). A held SILT note is stopped at its third left-out block, counted over the whole note

`guard.py:131` `SHORT_STAMPS = (3, 5)`: SILT and JUNCTION. For those stamps a block the voice runs no longer
clears its strikes (`guard.py:694-699`), and `STEAL_SHORT` 3 of them steal it (`guard.py:804-809`): it rests
until its next note. Strikes start again only in the voice's own `new_note` (`silt/program.py:490`).

The comment calls both "the shared walk's percussive machines". JUNCTION is. SILT is not only that:
`silt/machines.py:60` "the init sound: a gently bowed FIBER string", and its gestures are BOW, SCRAPE, TREMO,
SWELL... (`machines.py:33`). A bowed note held for a bar, with anything else pushing three blocks over the
limit at any three moments in it, goes silent with a 0.67 ms fade and stays silent until the next note. Before
v0.32 two left-out blocks ended a note and the owner reported exactly this for SILT; v0.32 (HOLD) made it 64
in a row ("stopped only after about 43 ms left out in one note", the manual's 0.32 line, now untrue for SILT
and JUNCTION). v0.48 is 3 in total: for a held SILT note, stricter than v0.31 in everything but the count.

The gate cannot see it: `mixcut` (`sharc_waverider_m5.py:5824`) strikes SILT every eighth block and asks that
it is "heard again in the last 16 blocks"; a new note every 5 ms always brings it back. `dcrush` has no SILT
track. `sstress` was not changed.

To put it right, smallest first:
1. `SHORT_STAMPS = (5,)` for the steal and the strikes; SILT keeps v0.32's rule. (The fade can stay for both:
   see 2-C1, the fade and the rule are two things.)
2. If SILT's struck gestures need the rule too: strikes forgiven after N clean blocks (a count of blocks run
   since the last strike; 64 would keep "a crushed hit stops" and "a long note survives a bad moment").
3. The runner's case, either way: one SILT BOW note held 400 blocks, the clock late on three blocks 100 apart:
   heard to the end. Its control: the same with `SHORT_STAMPS` as it is now, silent after the third.

JUNCTION's long sounds have the same arithmetic (CYMBAL with DEC 127 rings for seconds: three bad blocks
seconds apart cut it), which is the owner's own rule for hits ("drop out"), so it is not graded; but (2) would
serve it too, and is worth his ear.

### G-B2 (B; read). No sign on the screen since v0.41; the manual and v0.48's note say there is one

- `csrc/waverider/md_page.c:23`: `#define WR_CPU_MARK 0  /* RIFT v0.41: the CPU marker off (the owner, 2026-12-01) */`;
  `md_page.c:282`, `:488`, `csrc/sampler/smp_page.c:1063` and `page.c:475` (`0 && smp_skipped_any()`) all end there.
- `gen_rift_manual.py:919` (v0.48): "...The CPU sign still shows when it happens." It does not.
- `gen_rift_manual.py:629` ("Voices and CPU"): "A small CPU ... shows on a RIFT machine page while the DSP has
  just had to leave a voice out ... if you hear a click with CPU showing, the DSP was out of time; with no CPU,
  it was something else." Since v0.41 that sentence sends a player the wrong way: every click is "something else".
- The 0.41 line (`:946`) does say "The CPU marker is gone".

The charter's "what can never be seen": from v0.48 a hit can be lost whole (kept `KEEP_MAX` 6 blocks, then
gone), or sound for one block, or a held SILT note can end, and nothing on the unit says the DSP was out of
time. The DSP still counts all of it (`SKIPS`, `SKIPMASK`, `smp_skipped_any`); only the drawing is off. The
owner turned the marker off, so the sign itself is his to decide; what is the build session's: the two manual
passages, and the release note. Worth asking him once, with v0.48's rule in hand: a sign in RIFT SETTINGS
beside GUARD (a count of voices left out since power-on, read only when he opens it) costs no page redraw and
would have answered "no CPU sign" on 2026-12-04.

### G-B3 (B; read, with the build's own dcrush numbers). Hits that play one block: the bar on the block after a strike

Commit `d994a5a0`: "K2: KICK, SNARE, HAT whole; CLAP and TOM a block and a fade"; `d8d0b0e7`: "the rest out".
So at twice the cost, of seven hits: three whole, two ticks (32 samples and a 32-sample fade), two silent.
A 1.3 ms tick on CLAP and TOM every bar is still a wrong sound, and `dcrush`'s checks accept it: `whole()`
needs three tracks whole, and the flicker count strips a hit's trailing `f` and `.`, so `xf......` counts as
no flicker. No check says "a hit that sounds at all sounds for at least N blocks".

Why they are let in and then put out, by reading `_around_shared.before` (`guard.py:621-651`):
- on the strike block a slot is expected to cost its floor (`JUNCTION_FLOOR` 60,000, raised by
  `guard_expect` to its type's `EXPECT`): CLAP and TOM fit;
- on the next block it is expected to cost **its last cost x 1.25** (`grow=2`), and its last cost is the
  strike block's, the dearest block of the hit. The ledger's steps (v0.47 row, strike / fifth block after):
  KICK 39,468 / 24,702, CLAP 63,039 / 43,226, TOM 47,401 / 29,746, CYMBAL 87,625 / 67,804. So the block after
  a strike is asked for 1.25 x the strike while it will take 0.62 to 0.77 of it: a bar 1.6 to 2 times too high,
  on the one block where five voices all carry a strike's cost.
- Each such miss was one eased block for FASCIA. For JUNCTION and SILT it is now one life of three, and three
  in a row (the easing is x 0.75 a strike, twice) stop the hit after its first block.

Not measured here (no runner): whether block B+1 would have ended inside the limit with CLAP and TOM in. The
settling run is dcrush itself, printing for the strike block and the two after it: each slot's expected cost,
its measured cost, and our end over the frame. If B+1 had room, this is a protection triggering needlessly,
every bar. Two ways out, either small:
1. on the block after a strike (the cost word was written on a trigger block: one bit beside the stamp), a
   SHORT voice is expected to cost its last cost, not x 1.25: it only gets cheaper;
2. or the other way round, "whole or not at all": on its strike block a SHORT voice must fit at what it will
   be asked for next block (`EXPECT` x 1.25), so a hit that would be stopped at once is kept back instead
   (`KEEP_MAX`), never ticked.
And the gate's check, whichever is taken: no track's hit is shorter than 4 heard blocks (K2 and K3).

### G-B4 (B; read). `LASTS` is never cleared by anything but a fade: a click after a machine or pattern change

`guard.py:702-721`: `LASTS[t]` is written after every block the slot's voice runs **while its stamp is 3 or 5**.
`guard.py:908-927`: a left-out block of such a slot fades from `LASTS[t]` and clears it. Nothing else writes it.

So the word outlives the voice whenever the slot stops being JUNCTION or SILT while it sounds: another walk
machine (FASCIA, ORGAN: `gafters` runs, `keep_last` does not), a stock machine or a sample machine (the walk's
`other`: nothing runs), the tables not yet over the link (`notready`). When the slot is JUNCTION or SILT again
and its first block is left out before it has run one, the fade starts from that old sample, any size under
2.0, into silence: a click of up to that height, 0.67 ms long.

How a player gets there: pattern A has JUNCTION on track 3, pattern B has anything else there; change A to B
while a hit rings, then back to A. The first step of A strikes every track at once, which is the block the
guard is most likely to leave a slot out of. Also MACHINE SEL on a sounding track, twice.

Not run (no runner). The case for it: slot 0 JUNCTION struck, at its third block the machine word made FASCIA
for 20 blocks, then JUNCTION and struck on a block made late: the slot's buffer must be all zeros that block.

To put it right (one of):
1. the fade is used only when the voice ran **last block**: one word of bits, set in `keep_last`, moved to
   "last block's" and cleared once a block at the walk's start; `ramp` tests its bit. About 8 instructions a
   block in all, and the stale case cannot arise by any route, known or not;
2. or `gafters` writes `LASTS[t]` for every walk machine (see 2-C1), which closes every route but `other`
   and `notready`.

### G-B5 (B; read). The hits that wait are chosen by track number

`perc/program.py:248-265`: a kept strike on a JUNCTION or SILT slot no longer takes age 0. Hits struck
together on block B all have age 1 on B+1, kept or sounding, and the key is `age << 4 | slot`
(`program.py:266-268`): the lower slot is tried first. That is what stops the flicker, and it is right. What
it means at the panel: with more hits on one step than the frame holds, the same tracks lose every time, the
highest-numbered ones, whatever they are and whatever they cost (dcrush: both CYMBALs, tracks 5 and 7, "out"
at K2 and K3). A player who puts the kick on the last track loses the kick.

Not a defect in the code: a rule nobody has chosen. Three one-line answers the owner could pick from: say it
in the manual ("when the DSP is out of time, the lower tracks' hits play first"); or tie-break by cost
(cheapest first fits the most hits: the walk already has each slot's `EXPECT`); or by velocity. The manual's
v0.48 line says "Hits struck together keep the order they started in", which does not tell a player which.

### G-C1 (C; read). `dcrush` is a gate step with no negative control, on two of the guard's four modes, JUNCTION only

`gate_sharc.py:53` adds it; the charter (Part 1, item 3) asks that each step keep a control that fails.
- No control: nothing in the step runs with the fix out (strikes cleared by a run block: v0.47's `x.x.x`) to
  show the flicker check can fail. v0.47's own numbers are in the commit message, not in the step.
- `sharc_waverider_m5.py:5755`: `((2, 0), (3, 0))`: SAFE only. The LOOSE runs were dropped when it became a
  gate step, and OFF never ran. LOOSE and OFF are the settings a player with this very problem will try.
- `max(o["flicker"].values()) <= 2` is over both hits of the run, so two gaps in one hit pass; the check's
  name says "at most once a hit".
- The fade itself is never looked at: `f` means "the buffer is not silent". Nothing checks that a faded block
  starts at the last block's last sample and ends at 0, nor the NaN / inf / 2.0 guard (`guard.py:920-924`).
  That guard is the part that protects the mix; it has no test.
- The step's docstring (`:5741`) still ends "Not a gate step: a measurement".

### G-C2 (C; read). The rule is switched by a number that happens to be larger than another

`guard.py:804` and `:904`: `if steal_at > STEAL_SHORT` decides whether `skipped()` reads `GSTAMP` and may fade.
Today only FASCIA's walk passes `steal_at=STEAL_AT` (64); PERC passes `STEAL_STRIKES` 2 and the sample machines
1, so they take the old path. Raise PERC's to 4 one day and its `skipped()` reads a `GSTAMP` the shared walk
left behind, steals at 3 and fades from another walk's `LASTS`. An explicit argument (`short=True` at
`fascia/program.py:4196`) says what is meant.

Also: the machines are named twice, by stamp in `guard.SHORT_STAMPS` (3, 5) and by type in
`perc/program.py:262` (`DGk.TYPE`, `SLk.TYPE`). One list, or an assert that the two agree, so G-B1's change
cannot be made in one place only.

### G-C3 (C; counted here). 3,117 bytes of the DSP image left

The build's numbers: 1,045,458 of 1,048,575 (`d994a5a0`), against 1,042,784 at v0.46: 2,674 bytes in two
releases. Counted here from `sharc_code.json`: `perc` 9,520 -> 10,676 (+1,156, the age loop unrolled sixteen
times for the two type tests), `fascia` 155,080 -> 155,440 (+360); the `LASTS` span adds its 256 zeros. At this
rate the image is full in two or three releases, and the next engine change will not fit. See O1 and O2.

### Read, and found sound

- `LASTS` at `0x2E4F00`..`0x2E4F40`: below `JUNCTION_METAL_L1`, above the tail of the code, in a span the image
  loads as zeros (`dsp.py:473`), with a test that fails if it moves (`test_waverider_dsp.py:565`).
- The fade: `DM(31, I5)` and `DM(0, I5)` are pre-modified reads (I5 is never post-modified: the file's own rule
  about the decimator's L5 is kept); the store loop uses I4. The magnitude test is on the bits, so NaN and inf
  go to 0. The 32 steps end within 5e-7 of the start in 32-bit floats (run here).
- `GSTAMP` is this slot's when `gskipped` and `gafters` read it (set at `guard.py:653`, before the jump).
- A new hit on a slot that carries strikes from its last hit: left out, it is "stolen" at once (strikes 3 or
  more) but also kept; when it runs, `stolen_check` comes before the trig and `new_note` clears the strikes
  (`junction/program.py:352-356`, `silt/program.py:487-490`), so the hit starts. No hit is lost to an old count.
- `keep_triggers` runs before `mnm_ages` (`perc/program.py:897`, `:900`), so `KEPT_NOW` is this block's.
- PERC, the sample machines, CONTACT and CHORUS: their `skipped()` takes the unchanged path (see G-C2).
- `emu_machine_sweep.py`'s made-up kept case and the runner following `glass.coldfire.ON`: test code, as said.

### What the gate does not exercise for this release

A held SILT note with three scattered late blocks (G-B1); a machine change between a hit and a left-out block
(G-B4); LOOSE and OFF under dcrush; SILT under dcrush; a hit's least length (G-B3); the fade's shape and its
guard (G-C1); seven tracks where the dear ones are the low slots (the order's other face, G-B5).

## 3. Time and memory

No cycles measured (no runner). Counted from the emitted code (`fascia.asm`, `wr_fs_sub_gafters`): the leaf
after every walk voice was 7 instructions for the strikes; it is now 27 for a machine that is not JUNCTION or
SILT (two stamp tests of 10, the clear) and 34 for one that is: **+20 to +27 instructions a slot a block**, at
most about 430 a block for sixteen slots, under 0.1 % of the frame. The age loop: +2 compares a slot a block.
Memory: G-C3. The ledger's row for v0.48 is its bytes only (`LEDGER.md`, second commit).

## 4. What nobody asked: the "left out" path, whole, for every machine

Taken because it is where the owner's report was (the bench's feedback could not be read). LIGATURE stays next
in turn, with SILT's unread remainder.

**What a voice gets when the guard leaves it out, as the tree stands:**

| machines | stopped for the note after | its block when left out | back in |
|---|---|---|---|
| FASCIA, ORGAN, LIGATURE, CONTOUR, SPALL, STRATA | 64 blocks in a row (43 ms) | zeros: a step to 0 | a step back |
| JUNCTION, SILT (v0.48) | 3 blocks in the note | a fade from its last sample | a step back |
| PERC and the Monomachine's | 2 in the note (`STEAL_STRIKES`) | zeros | a step back |
| sample machines | the second time in the note (`STRUCK`) | zeros | a step back |
| CONTACT, CHORUS, PLATEAU, SMEAR's glue | never | zeros | a step back |

- **2-C1. Is there a simpler way? One fade for all, the rule for few.** v0.48 ties two things to one list: the
  fade (good for any voice: a FASCIA chord note left out for one block is a step to 0 today, the "crackle" of
  2026-11-24) and the three-lives rule (right for hits only). Split them: `keep_last` and `ramp` for every
  slot of the walk with no stamp test in either, and `SHORT_STAMPS` only where the strikes are counted (one
  test in the leaf, not two: about the length it has today). G-B1 and half of G-B4 go with it.
- **2-B1 (B; read). Nothing fades back in.** Every machine, v0.48's two included, comes back from a left-out
  block with a step from 0 to wherever its sound is: the fade halves the click, it does not remove it (dcrush
  K3: "SNARE (one block missed)" is a fade out and a step in). The guard knows on the next block that the slot
  was left out (`LASTSKIP`'s bit, or `LASTS` holding a mark): the first block back can be scaled 0 to 1 in the
  slot's buffer after the voice, the mirror of `ramp`, about 40 instructions on that block only. Proposed, not
  written: it needs the runner.
- **Measured or assumed?** `STEAL_SHORT` 3: chosen on one case (dcrush K3's HAT), JUNCTION only; for SILT it
  is assumed (G-B1). The x 1.25 on the block after a strike: assumed, and wrong in the safe direction by 1.6 to
  2 times on the ledger's steps (G-B3). `KEEP_MAX` 6 (4 ms): a kept hit later than that is dropped whole; how
  often seven struck tracks reach it is in dcrush's rows, not in its checks. The fade's 32 samples: the
  block's length, not a choice.
- **Does stock have this?** Stock steals the oldest voice with its own release; it never leaves a voice out
  of a block, because it never runs out of frame. Ours does both, so the nearer we get to "a stopped voice
  ends as a released one would" the nearer to stock: a stopped JUNCTION or SILT voice now ends in 0.67 ms
  from wherever it was; stock's steal fade is longer. Not measured here; a question for the owner's ear.
- **The first five minutes.** SILT's start sound, held, with a busy pattern: G-B1. Seven JUNCTION tracks on
  step 1: three play, two tick, two never sound, and the screen is clean (G-B2, G-B3, G-B5).
- **Never tested because the session that built it wrote its test:** everything in "what the gate does not
  exercise" above; dcrush was written as the diagnosis and became the proof with its limits set to what the
  fix gave (K2 "at least 3 whole", K3 "at least 2").
- **The users' reports:** not read (no bench). The one report in hand is the owner's of 2026-12-04, two
  halves: "crushed" (cause named and fixed: strikes cleared by a run block, kept strikes outranking sounding
  ones) and "no CPU sign" (cause named here: G-B2, compiled out since v0.41; not addressed by the release).

## 5. Optimizations

None written: none could be measured or held to the model here. Proposed, each small:

- **O1. One stamp test, not two, in `gafters`** (`guard.py:694-721`): `p.ifz(9, "EQ", clear, keep_last)` after
  the first test. 10 instructions a slot a block and about 40 bytes back; bit for bit the same.
- **O2. The age loop's 1,156 bytes.** `unkept` is unrolled per slot inside two type tests. The test is needed
  only on a slot struck this block: put it inside `ifz(12, "NE", ...)` and read `KEPT_NOW` once before the
  loop into a register the loop leaves alone; or build one word of "short" slots where the types are already
  tested (`program.py:203-209`) and clear the kept bits of the trig copy once: `R3' = R3 AND NOT (KEPT_NOW AND
  shorts)` for the age test only. Expected: most of the 1,156 bytes back. Half an hour with the runner.
- Carried: v0.47's O1 (the plunk's later blocks) and v0.46's O1, deferred to v0.48 in `TAKEN-v0.47.md`, are
  not in this tree. They need a line in `TAKEN-v0.48.md`.

## 6. For the build session

1. `gen_rift_manual.py:919`: drop "The CPU sign still shows when it happens."; `:629`: the "Voices and CPU"
   paragraph (G-B2). The announcement likewise.
2. `gen_rift_manual.py:1000` (0.32's "43 ms") is history, but the manual's present-tense text on left-out
   voices should say what JUNCTION (and SILT, if kept) now do.
3. `sharc_waverider_m5.py:5741`: dcrush's docstring ("Not a gate step"); its control; "once a hit" (G-C1).
4. `guard.py:124-131`: the comment "percussive machines" against SILT (G-B1).
5. `guard.py:804`, `:904`: the explicit argument; one list of the machines (G-C2).
6. `TAKEN-v0.47.md` defers F-B5's cycle mask and two link16 cases to v0.48: not in this tree; say where they go.

## 7. Not checked

- Anything run on the DSP: every G-B finding is read from the source and the build's own commit messages.
- Cycles, the unit's cost model, the image's bytes (the build's number is quoted as the build's).
- The ColdFire: this range does not touch it but for the regenerated version; `waverider_code.json`'s chunk
  was not disassembled.
- The bench's feedback, the emulators, the unit tests (no Machinedrum file in this run).
- The whole of v0.45..v0.48 as one diff: v0.46's and v0.47's parts stand on their own reviews.
- How any of it sounds.
