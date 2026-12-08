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

**Fired again at 15:38 UTC with a message** naming this commit (`4424cc3d5`, last tag v0.52) and this file's name:
the same commit and delta this pass read, so the report stands, moved here from the top of `REVIEW-v0.53.md`
(pushed 15:35 UTC as `790ae5a9`, the patch as `fa637f7e`). Two additions from the message's list:

- **`rc/v0.53` has since moved to `117d4397`** (one commit: the mirror cell through `MIRROR_CELL(16, 68)`). Read: the
  same address (`0x800068E4 + 34 + 202 x 16 + 2 x 68` = `0x8000762E`). The macro is now defined twice, word for word,
  in `link.c` 3535 and `rectrig.c` 894 (C: one header).
- **2Y-C1 (C, measured): the symbols check from dc01bed.** `scripts/ship_gate.py` 651-667. Run here on both trees: it
  finds the two casts in `a1ed8d46`'s `dn2_111.h` (its control) and none in rc/v0.53. I found no other
  pointer-returning cast of a stock address in `csrc` by a wider grep, so the tree is clean today. What the
  pattern cannot see, each tried on a made-up line: a typedef'd function-pointer type (`((alloc_fn)0x4...)(n)`), a
  cast split over two lines, a cast whose arguments hold a function pointer (the `[^()]*`), and a lower-case
  address name. Any of those would bring dc01bed's fault back past the step. Cheap to close: also refuse any
  `typedef` of a pointer-returning function pointer in `csrc`, and scan the file's text with newlines folded.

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
