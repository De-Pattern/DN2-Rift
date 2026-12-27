# Stock's track chain at rest: the room in a silent track (2026-12-26; its first step built for the build after 0.62-t17)

**Measured** (`scripts/stock_prof.py`, the emulator, instructions a block, RIFT's image, FASCIA on 0, 8 or 16 tracks, block 40):

| | 0 tracks | 8 tracks | 16 tracks |
|---|---|---|---|
| stock's code | 159,849 | 159,961 | 160,073 |

Stock's share does not depend on what plays. After RIFT's machines it runs every track through its filter, amp, pan and sends, and mixes it, sounding or not.

**The loops of that chain** (instructions a block for 16 tracks; two of them read, the others' purpose is not read yet):

| code (sw) | a block | what it does when the track is silent |
|---|---|---|
| 0x1c1884 | 6,720 | read: adds the track to the three effect sends, their gains ramped. With the three gains and their steps 0 it adds 0, for a sounding track too |
| 0xb809f2 | 9,600 | 1,917 of 1,920 stores change nothing |
| 0xb823db, 0xb82342 | 9,296 | the loop stores 0 over 0 |
| 0x1cdbe1, 0x1cdb56 | 7,712 | the loop stores 0 |
| 0x1c9b12, 0x1c9a1c | 5,920 | 0 over 0 |
| 0xb80c54, 0xb813b2 | 5,730 | 0 over 0, nearly all |
| 0x1c947b | 816 | 0 over 0 |

About 45,000 in all, near 2,800 a track; at K 1.28 about 3,600 cycles. **An estimate, to be measured:** a project with eight silent tracks would get about 29,000 cycles back, two FASCIA
voices ringing. The 8-track pattern's last losses are one voice short of 15,000 (SCOREBOARD).

**What has to hold**
1. *Nothing a player can hear changes.* A track's chain is left out only when its input block is all 0, every state of its filters is under 1e-7 (then set to 0), and its ramps stand still or are carried on as stock would. Proof as for `park.asm`: the
   same frames with and without, the track's block and the main mix compared as bits (or 130 dB under, the owner's figure for parking); a note after a rest; a sound with a self-oscillating filter; an LFO on every one of the chain's controls.
2. *The room is really there on the block that uses it.* All of this runs after RIFT's part, inside TAIL (348,000), so it helps only if the guard's line moves with it, as it does for the effects at rest (318,667 -> 368,667). The count of tracks to be left out must be known
   before RIFT's walk, and a track that starts to sound on this block counts as sounding. A figure for one track's chain in cycles comes from a unit (the FUNC line), the lower end of it is used.
3. *Off switch*, as for parking, and the first build with it is a TEST build.

**Order**
1. The sends' loop with its gains at 0 (one test before one loop, for every track).
2. The whole chain of a silent track, stage by stage, each with its own proof.
3. The line in the guard, last, from measured figures.

Not RIFT's idea alone: a developer's notes on Discord (2026-12-26) report the same waste on a Digitakt II.
RIFT's own plate reverb (0xbd9ac3) runs 13,120 instructions a block at block 40 and 70 with nothing sent to it: only the wait before its rest (`fxrest.py`: longer than its lines, about 1,300 blocks, a second; read, not run that long here).

## Step 1, built (2026-12-26 late, `dsp.CHREST`, `csrc/waverider/sharc/chrest.asm`, 218 bytes)

Two stages that do nothing at their usual settings, for a sounding track as for a silent one:
- **a track's overdrive** (sw 0x1cdb56; called at 0x1c95c9 or, routed after the filter, 0x1c9935): with OVER at 0 now and in the last block the output is the input. 7,700 instructions a block for 16 tracks;
- **a track's sends** (the loop at 0x1c1884): with the three gains and their steps 0 it adds 0. 6,720.

`scripts/chrest_proof.py`, 48 blocks, six FASCIA notes and ten silent tracks, OVER and the sends moved up, down and on every other block, both routings, a retrigger: **every word of the fast memory outside
the stack the same as stock's after every block; 11,106 to 14,456 instructions a block fewer** (about 9 % of stock's 160,000). The memory's own time is not counted.

What the guard sees: TAIL is measured on the unit (`guard.tail_limit`), so the time comes back to the voices by itself in about 3 s of easing. The other way round, a pattern that turns many tracks'
OVER and sends up in one frame costs up to 14,500 instructions before TAIL has measured them (the Stability Auditor's report 79, section 3: 1,540 cycles left for its worst row, the memory's time not
counted). **Closed 2026-12-27, `guard.chain_expect`:** both are known when our part starts, so 1,000 cycles are set aside for each overdrive and each track's sends that run in this frame and did not in the
last (about 620 and 540 at K 1.28). Scene `chrest`: sixteen overdrives waking take 16,000 off that one frame's line, nothing off the next.

selas writes `R0 = DM(M6, I6)` as the post-modify form (it moves the pointer): a plain offset, `DM(1, I6)`.

## Step 2a, built (2026-12-27): stock's one-pole over a block, `wr_op`

0xb809f2 in the table above is one sample of a one-pole filter, **called once a sample**: the routine at sw 0xb80c39 loops over a block and calls it, 18 blocks of 32 samples a frame (16 tracks,
2 more in the effects), sounding or not. `wr_op` stands in for the whole routine (one jump over its first instruction): the same sums in the same order in one loop of nine instructions. The last output is
taken back from memory for the next sample, as stock's is, so a register's longer word cannot make a difference.

`scripts/chrest_proof.py` with it, the filters' own state and the tracks' blocks in DDR compared too: **48 blocks the same as stock's; 17,172 to 20,522 instructions a block fewer** with step 1 (about 12 % of stock's 160,000).
Gate scene `chrest`, 30 blocks against stock's own code, with a control. The calls' own cost on the unit (a branch each way) is not in an instruction count, so the unit should gain more than the figure.

A better road than resting a silent track: it helps a sounding one as much, needs no test of what is silent, and nothing can start late.

**A forecast of what it is worth in notes** (2026-12-27, `out/pat1.sh`, seed 1, 998 blocks, the three effects in use; "lost" is a note heard for fewer than 8 blocks):

| pattern | 0.62-t17 (stock's tail 348,000) | this build, the tail 22,000 less (17,172 instructions x 1.28) |
|---|---|---|
| 8 busy tracks | 7 of 48, worst end 296,279 | **0 of 48**, worst end 316,105 |
| 12 busy tracks | 29 of 72, worst end 297,431 | **15 of 72**, worst end 317,824 |

The line moves with the tail (318,667 -> 340,667 before the margins), so nothing passed it. It holds on a unit only if the guard's own measure of the tail falls as much; the FUNC line's `T` shows that: note it on 0.62-t17
and on the next build with the same project.

## The filter (sw 0xb82342), read 2026-12-27: left as it is

The largest routine left (about 8,200 instructions a block). Unlike the one-pole it already runs its whole block in one loop with its instructions overlapped and its coefficients ramped, so standing in for it saves
nothing worth the risk. Only leaving it out for a silent track would (step 2's test of its input and its states), and then a track that starts to sound needs its price set aside, as `chain_expect` does. Not for
0.62-t18: step 1 and 2a stay its whole share.
