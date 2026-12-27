# Stock's track chain at rest: the room in a silent track (2026-12-26; design, nothing built)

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
**To look at too:** RIFT's own plate reverb (0xbd9ac3) runs 13,120 instructions a block at block 40 and 70 with nothing sent to it; whether that is only the wait before its rest is not checked.
