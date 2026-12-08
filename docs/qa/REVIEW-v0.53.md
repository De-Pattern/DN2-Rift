# REVIEW v0.53, second pass (`rc/v0.53` at `4424cc3d`, against the tag `v0.52`)

2026-12-08, 15:24 UTC. The task fired with no message. Every `rc/*` has a review, but `rc/v0.53` moved after its
review (`a1ed8d46` -> `4424cc3d`: the first pass's items taken, then the v0.54 work folded in: HALF, QUAL ECO by
default, the DSP image's room). This pass reads that delta. The first pass stands below, unchanged. Advisory: the
build session decides every item.

**How this pass was done.** Reading, and this time the JUNCTION model and its run mode ran here (the project's
Machinedrum image let `dnfw` import). *Measured* below means my own run of `live.py` or of the run mode
(`junction.bench.Dsp`, executed instructions, "steps"). The scripts are in `docs/qa/v0.53-pass2/`. No SHARC runner,
no ColdFire emulator, no rprof: **no cycle count is mine**. Where cycles appear they are steps x 1.20, the ratio of
the source's own rprof strikes (v0.49: HAT 80,463, CYMBAL 93,622) to my step counts of the same panel with HALF
off (66,304 and 78,255), and are marked *arithmetic*. The bench repository is not attached to a scheduled run; the
users' reports are QA's assessment of 2026-12-08 as it stands in the project, by id only.

## 1. Headline

**Nothing found that could harm a unit or lose data.** Examined for that: the mirror cell `ms_frame` now writes
(`0x8000762E` is `0x800068E4 + 3402`, the document's formula), the settings sector's merge, `dn2_memset` /
`dn2_memcpy` as void, `pvmix`'s room moved 0x80 into `smp`'s span, the six new voice words, the DSP image at 27
bytes under its upload buffer (the gate's preflight stops a larger one; it is not a risk to a unit, it is a wall
for v0.55).

What a player would meet, most important first:

1. **The guard still asks a HAT strike for 99,000 cycles and a CYMBAL strike for 113,000, though HALF made them
   cost about 56,000 and 62,000 on their heaviest panels, and about 41,000 at the new default (2E-B1, B).** The
   time HALF gives back is real on ringing blocks. On the block that strikes, the walk lets the hit in exactly as
   often as in v0.52. Q-R-13 is "HAT and CYMBAL glitch and skip". Lowering two constants costs no bytes.
2. **A CYMBAL played above its default pitch is a different and much louder sound than v0.52's (2H-B1, B,
   measured).** One octave up: +6.1 dB. Two octaves up: +8.4 dB, peak 0.20 -> 0.57. The cause is named: the
   half-rate network cannot hold an edge above 12 kHz, and it folds back. Renders are with the owner.
3. **A CYMBAL with PNCH 94 to 119 is 3.6 dB quieter than v0.52's (2H-B2, B, measured).** An odd injection length
   loses charge at the half rate; length 3 loses a third.
4. **A voice whose strike block meets its deadline is booked cheap again (2G-B1, B, read).** G-B1's fix stores the
   slot's previous cost even when it is less than what the voice just ran, and the strike easing then takes a
   quarter off it.

## 2. Findings

### 2E-B1 (B; steps measured, cycles arithmetic): EXPECT was not moved with HALF

`src/dnfw/junction/program.py` 2124-2125 (`EXPECT`, `LAYER_EXPECT`), 2129-2160; `perc/guard.py` `before()`.

- On a block that strikes a JUNCTION slot the walk asks `max(last cost x 1.25, EXPECT[type])`. `EXPECT` is v0.49's:
  the rprof strike of the heavy NORM panel, times the worst-panel ratio, 1.05, and a seventh over. It is read by
  TYPE only. The delta did not touch it.
- *Measured*, the runner's heavy panel (`JN_PANEL`, QUAL NORM), run-mode steps, HALF off -> on:

  | | strike | ringing | default panel (ECO) strike / ringing |
  |---|---|---|---|
  | HAT | 66,304 -> 46,475 (x 0.70) | 47,193 -> 28,923 | 43,091 -> 34,153 / 28,961 -> 20,369 |
  | CYMBAL | 78,255 -> 51,918 (x 0.66) | 55,908 -> 31,361 | 47,055 -> 33,718 / 31,961 -> 19,015 |
  | CYMBAL, RING 120 (the plunk) | 84,422 -> 58,085 (x 0.69) | 61,719 -> 37,172 | |

  The run mode equalled `live.Voice` bit for bit on all of them (12 blocks each, both settings of HALF).
- So (*arithmetic*): a HAT strike now needs about 56,000 cycles on its heaviest panel and about 41,000 at the
  default, and is asked 99,000. CYMBAL: about 62,000 and 40,000, asked 113,000 (122,000 with the plunk). With the
  nominal `LIMIT` of 400,000, a default hat is left out when the walk reaches it later than 301,000 cycles into the
  frame, though it would fit until 359,000. That band, a seventh of the frame, is where a busy pattern lives.
  A left-out strike is kept `KEEP_MAX` (6) blocks, then lost: late, then missing. Q-R-13's words.
- The same recipe on the new strikes gives **HAT 70,000, CYMBAL 75,000, the plunk 84,000** (99,000 x 46,475 /
  66,304 and so on). Two constants and one tuple: no bytes. rprof on the unit's model should set the real ones;
  these are the claim to check.
- A step further, for v0.55 (it needs code): the expectation by QUAL. ECO is now what every new sound loads with,
  and its strike is 0.73 (HAT) and 0.65 (CYMBAL) of the NORM heavy panel's. `LAYER_EXPECT` already reads one more
  frame word the same way.
- Proposed gate case: a frame held at a load where a default HAT's real strike fits and 99,000 does not; the hit
  must sound on its block. Control: `EXPECT` as it is.

### 2H-B1 (B, measured on the model): at half rate an edge above 12 kHz folds back

`src/dnfw/junction/live.py` 524-527 (`t * 2`), 555-556; `tables.py` (the types' rates).

- The network's rotations now step at 24 kHz. An edge whose rate is over 12 kHz turns more than half a circle a
  step and lands at 24 kHz less its rate. *Measured* at the default pitch: HAT has two such edges (15,000 and
  13,663 Hz, now 9,000 and 10,337), CYMBAL one (15,155, now 8,845), CYMBAL NORM two (and 12,234).
- TUNE and the note move every rate together, so higher up more of them fold. *Measured*, CYMBAL at the default
  panel, 1.2 s, v0.52's model (HALF off) against rc/v0.53's:

  | case | level | peak | octave bands within 40 dB of the loudest, half minus full |
  |---|---|---|---|
  | C4 (default) | 0.0 dB | 0.54 -> 0.62 | 750 Hz: **-17.1**; 1.5 k: -2.3; 3 k: -5.5; 6 k: -0.7; 12 k: -7.5 |
  | C4, QUAL NORM (every saved cymbal) | +0.7 dB | 0.53 -> 0.67 | 187 Hz, the loudest: **gone (-76)**; 750 Hz: -27.5 |
  | C5, or TUNE +12 | **+6.1 dB** | 0.21 -> 0.40 | 187 Hz +6.3 .. 1.5 k **+43.6**, 3 k +30.9, 6 k +28.1 |
  | C6, or TUNE +24 | **+8.4 dB** | 0.20 -> 0.57 | 3 k +1.6; 6 k **+26.4**; 12 k +2.5 |

  The charter's defaults are level within 1 dB and each such band within 3 dB. The owner chose HALF by ear, which
  is his to do, and the output's ceiling still holds (0.9). What I cannot see in `TAKEN-v0.53.md` is which pitches
  and which QUAL his renders were at. **Renders of these four cases, before and after, are with him.**
- HAT is unaffected in all 13 cases tried (TUNE 40 to 127, notes 60 to 84, PNCH, DEC): every band within 0.1 dB.
  The reason is 2O-1 below: a hat's sound is its METAL layer.
- Nothing cheap fixes a fold; it is what a half-rate network is. The choices are the owner's:
  1. keep it, and say in the post that CYMBAL changed and is louder when tuned up;
  2. **HALF on QUAL ECO only.** NORM stays v0.52's sound bit for bit, so no saved cymbal changes, and ECO (what new
     sounds load with) is the light one. One more test at the hit; the cost is that saved NORM hats and cymbals
     keep v0.52's time until their QUAL is turned;
  3. HALF for HAT alone (no audible change, measured), CYMBAL left at full rate until a likeness run across TUNE.
- Whichever: there is no step for HALF's likeness. The charter's method (level, bands, a control 2 dB down) over
  TUNE 40..100 and both QUALs would have shown the table above. `docs/qa/v0.53-pass2/like.py` is a start.

### 2H-B2 (B, measured): an odd injection length loses charge at half rate

`live.py` 249-254, 558-562; `program.py` 1544.

- The injection adds its raised-cosine weight on the samples the network runs: the even ones. `w_inj` is doubled
  for that. For an even length the sum is exact. For an odd one it is short: length 3 gives 0.667 (-3.5 dB), 5
  gives 0.953, 7 gives 0.984 (computed from the model's own formula).
- CYMBAL has length 3 for PNCH 94..119. *Measured* at PNCH 100: -3.6 dB against v0.52, every band down 3 to 13.
  HAT has length 3 at its default PNCH (4..30) but its network is 19 dB under its METAL, so nothing is heard.
- Fix: for a half-rate hit make the length even (`ilen + (ilen & 1)`; 2 and 480 stay), in `live.Hit` and
  `hit_derived` together.
- **Done as a patch against `4424cc3d`: `docs/qa/v0.53-pass2/2H-B2.patch`** (this branch does not hold HALF's
  source, so it is a patch, not a commit; `even.py` beside it is the proof). *Measured* with it: CYMBAL PNCH 100
  -3.61 -> -0.28 dB against v0.52, PNCH 118 -0.33, PNCH 65 (length 5 -> 6) -0.59, the default unchanged (+0.04);
  HAT unchanged. The run mode equals `live.Voice` bit for bit on nine panels, all six types, 24 blocks with two
  strikes each. Cost: 7 steps on a half-rate strike (33,718 -> 33,725), 2 on any other (the test). **Not
  measured: its bytes.** It is about seven instructions and the image has 27 bytes, so it goes in only with
  room found (2G-B1's change returns a few instructions in each instance of the guard's `after`).

### 2G-B1 (B, read): a met voice's kept cost can be less than what it just ran, and is eased on top

`src/dnfw/perc/guard.py` 781-789 (`killed`), 791-815 (`STRIKE_EASE`).

- `killed()` replaces the block's measured cost with the slot's stored one whenever that is not 0. On the block a
  note strikes, the stored one is the last note's ringing cost (or its eased leftover), not this strike's.
- Then `STRIKE_EASE` runs on the replaced value: on a strike block it stores 3/4 of it.
- So a HAT struck onto a full frame and cut by its deadline is stored as about 3/4 of a ringing block, and the next
  block asks 15/16 of a ringing block for what is the second block of a strike. It is let in, runs to the
  deadline again, and the voices after it wait: D-B1 once more, for the case that matters most (a deadline is met
  on strike blocks). `fdead` kills a held pad, never a strike, so no step sees it.
- Fix, smaller than the code it replaces: `R8 = MAX(R8, R9)` in place of `iconst 0 / ifz / pass` (a stored 0 needs
  no test under MAX), and `killed()` moved below the `STRIKE_EASE` block so a kept cost is not eased. Then the
  rule is the one G-B1 proposed: never less than it ran, never more than it has cost.
- (C, same lines) `killed()` reads the stored word whatever its stamp. On the first block after a machine change
  that is the other machine's cost under this machine's stamp. `before()` checks the stamp; this does not.

### 2T-C1 (C, read): `dtail`'s SAFE and LOOSE cases cannot fail for T-B1

`scripts/sharc_waverider_m5.py` 6438-6443, 6490-6491.

- "The deadline met the voices (KILLS)" is asserted for the GUARD OFF case only. On SAFE and LOOSE the walk may
  leave the voices out before any deadline, and then the case never runs a tail that was left out since its cut.
- Its measure is still the 1/8 step on KICK and TOM. The bump T-B1 described fades in over a block; it would pass.
  The check asked for was: after a met voice's fade, the slot is silent until its next note. No control either.

### 2M-C1 (C, read): what `movd` proves, and one line it leaves for the unit

`scripts/emu_movd.py`; `scripts/emu_coupled_flex.py` 70-102; `csrc/sampler/rectrig.c` 903-909.

- M-B1 was worth its step: it found the bug. What remains: the step does not run stock's smoother. It runs a model
  of it (the emulator's EMAC halves the products), and the model rewrites all 1,734 outputs every frame. The fix
  depends on exactly that: the hook zeroes the cell every frame and needs the smoother to write it again. If
  stock's routine ever skips a settled cell, LONGHAND would follow the knob only while it moves. By the reading
  in the model's own comment it does not skip; nobody has watched stock's code do it.
- For the owner's unit, with C-B1.3's line: LONGHAND, the overdrive at 64, hands off for ten seconds. The drive
  must stay. Then STOCK: the stock overdrive must be back at once.
- Small: `ms_movd` is accepted within 1 of the knob after 150 periods, and nothing checks that the sends stop
  once it has settled. A value that flickered would pass.

### 2S-C1 (C, read): the merge keeps a change only if it left the default

`csrc/jump/jump.c` 144-151. "Touched" is one flag and the test is "differs from the power-on default". A player
whose sector says LONGHAND, GUARD SAFE or DIRECT JUMP on, and who sets it back to the default in the first
moments, gets the sector's value again. Narrower than S-B1 and the same window; three touched bits would close it.

### 2H-C1 (C, read): the four kept steps are not cleared at a trig

`live.py` 477 (`np`, set in `__init__` only), `program.py` 75. Right for a hat struck over itself. Where a track's
TYPE is locked per step (HAT, then KICK, then HAT), the second hat's first four samples are the first hat's last
four network steps, from whenever it was cut. Under a strike, so C. Clearing them when the last hit was not
half-rate needs a few instructions the image has no room for.

### 2H-C2 (C, measured): every other JUNCTION type pays for the per-sample test

KICK, HALF off -> on: 29,270 -> 29,494 a strike, 15,649 -> 15,849 ringing (+200 a block, 1.3 %). `gate()` loads
`n` and `hlf` on every sample of every type. Chosen once a block it is free, at the price of the net emitted
twice, which is what the room refused. For the v0.55 room work.

## 3. Time and memory

*Measured*, run-mode steps a block, rc/v0.53 with HALF off (v0.52's network) -> on: the table in 2E-B1, and KICK in
2H-C2. The build session's figures in `TAKEN-v0.53.md` (HAT 20.4k, CYMBAL 19.0k ringing at the default) agree with
mine (20,369 and 19,015).

Not measured: cycles, the image's bytes (27 to spare is the build session's figure), `mclip`'s block with the
glide (six more instructions a sample on LONGHAND, by reading).

## 4. What nobody asked: JUNCTION's HAT and CYMBAL, from the player's seat

Taken out of turn because it is where users report trouble (Q-R-13). **Next in turn, still owed: MACHINE SEL and
the machine pages.**

- **Does stock have this?** No stock machine is a network of this kind and stock has no admission guard; nothing
  to borrow. The one stock-shaped thing is QUAL: a player expects NORM to be the sound he saved. With HALF on both
  QUALs, NORM is no longer v0.52's cymbal, and nothing on the unit brings that back (2H-B1, choice 2).
- **Measured or assumed?**
  - `EXPECT`: measured, at v0.49, on a panel and a network that are no longer what runs. Wrong in the safe
    direction by 1.4 x on the heavy panel and 2.4 x at the default (2E-B1). How often it leaves a hit out with
    time free needs the runner: the proposed case counts it.
  - The network's rest under METAL (`n > 4800`, 100 ms): assumed. *Measured*, default HAT: the network alone is
    under the idle floor (-72 dBFS) from block 91 and 40 dB under the METAL layer from block 35, and runs to
    block 150 (2O-1).
  - HALF's likeness: judged by ear at pitches not recorded. No number in the tree.
  - `TRIG_ROOM` 40,000: about one default HAT or CYMBAL strike now (*arithmetic*). Consistent; not re-derived.
- **The first five minutes.** JUNCTION loads with ECO. A hat sounds as before. A cymbal at C4 has less body
  around 1 kHz; played up the keyboard it is 6 to 8 dB louder than the same pattern on v0.52. A v0.52 project's
  cymbals (all NORM) change with no setting touched. A busy pattern still drops hat strikes as v0.52 did (2E-B1).
- **What can never be seen.** HALF has no sign: QUAL reads NORM on a sound that is no longer v0.52's. A strike
  left out for `EXPECT` looks the same as one left out for real load.
- **Never tested because its author wrote its test.** HALF against v0.52's sound across pitch (only the DSP
  against its own model, which is the other proof). A strike met by its deadline (2G-B1). `dtail` on SAFE and
  LOOSE without its kill (2T-C1). The smoother behind `movd` (2M-C1).
- **A simpler way.** 2O-1: most of a hat's ringing cost buys nothing that is heard. And 2H-B1's choice 2 is one
  mechanism where there are now two (QUAL and HALF both mean "lighter").

### The users' reports

| report | cause |
|---|---|
| Q-R-13, JUNCTION HAT and CYMBAL "glitch and skip" (v0.52) | Two candidates, neither confirmed on the reporter's pattern. (a) 2E-B1: the strike is asked 99,000 / 113,000 cycles whatever it costs; named by reading and by step counts, and v0.53 as it stands does not change it. (b) QA's reply: `STEAL_SHORT` 3 on a long hat or cymbal under load; inferred, its runner row (the scene at K 1.5 and K 2) not run. The "glitch" half: CLICKLESS and DEAD_TAIL (v0.53) |
| Q-R-13, FASCIA and STRATA "fade shortly after selection" (v0.52), with Q-R-12 | **Unexplained (B by the charter's rule).** QA's scene did not fade at K 1 on either tree; G-B1 is fixed; the reporter's pattern, GUARD and FUNC line are asked for. "After selection" with no load points away from the DSP: the 400-block held-note run QA named has not been made |
| Q-R-14, the master volume should come after the clip | Not checked by anyone: where `mclip` sits against the master volume. One read before LONGHAND ships, since it is now the default road for whoever had CLIP ON |
| Q-R-10, "MAIN records nothing" (LR IN) | Unverified, as before |

## 5. Optimizations

No optimization committed: the one worth doing needs bytes the image does not have. One fix is done as a patch
with its proof (2H-B2).

**Proposed, 2O-1: rest HAT's network when METAL has covered it (about 3 hours, v0.55, after the room work).**
*Measured* on the model, default HAT: the network alone is 19 dB under the METAL layer over the first quarter
second (-37.7 against -18.7 dB RMS), equal to it on the strike block only, 30 dB under from block 13, 40 dB under
from block 35 (23 ms), under -72 dBFS from block 91. It runs until block 150 whatever its level. It costs 9,457
of a ringing block's 20,345 steps (run mode: 20,345 with it, 10,888 at rest). On 16ths at 120 BPM (187 blocks a
step) the network runs 80 % of the time; resting it at 40 dB under METAL, with a block's fade, makes that 19 %
and the hat's average block 12.7k steps in place of 18.5k (*arithmetic* on the two measured costs). On 32nds the
network never rests today. Not a constant change: in 13 of 60 random HAT panels the network alone dips under the
floor and comes back (to -46 dBFS at most), so the rule has to compare with METAL, not with a time. Likeness by
the charter's method before it goes in.

## 6. For the build session

1. `junction/program.py` 2124-2125: `EXPECT` HAT 70,000, CYMBAL 75,000, the plunk 84,000, or what rprof says
   (2E-B1). Then the case with a frame where the real strike fits and the old expectation does not.
2. The owner's choice on CYMBAL (2H-B1): keep, HALF on ECO only, or HAT alone. The renders are with him.
3. `live.Hit` and `hit_derived`: an even injection length for a half-rate hit (2H-B2; the patch and its proof are
   in `docs/qa/v0.53-pass2/`).
4. `guard.py` `killed()`: `MAX`, and below the strike easing (2G-B1). `fdead` with a strike block killed.
5. `step_dtail`: assert the kills on SAFE and LOOSE, and silence after a met voice's fade (2T-C1).
6. The release post: CYMBAL's sound changed for saved projects too; louder when tuned up, if HALF stays on it.
7. `emu_movd.py`: `ms_movd` equal to the knob once settled, and no sends after that (2M-C1).
8. `TAKEN-v0.53.md`'s HALF row: which pitches and QUAL the owner's renders were at.

## 7. Not checked

- Anything on the SHARC runner or the ColdFire emulator: every gate step, rprof, the guard cases proposed above.
  2G-B1 and 2T-C1 are read, not run.
- Cycles. Every cycle figure here is steps x 1.20, from two rprof figures of v0.49.
- HALF's likeness beyond 26 model cases of a quarter second and six renders of 1.2 s; one seed; no unit.
- SNARE, CLAP, TOM and KICK beyond KICK's step counts: HALF does not touch their network (read).
- The glide in `mclip` (read only: first block, the per-sample add, the four words in the runner's own list).
- The ColdFire chunk's bytes, the screens, the manual's new entry, the quick guide.
- The bench's `feedback/LATEST.md` itself: `De-Pattern/DN2-Rift-bench` is not attached to this task.

---

# REVIEW v0.53, first pass (`rc/v0.53` at `a1ed8d46`, against the tag `v0.52`)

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
