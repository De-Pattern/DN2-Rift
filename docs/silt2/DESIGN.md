# SILT 2: a rewrite of SILT (design note, 2026-12-22)

**Not in 0.62-t13** (2026-12-23): SILT 1 ships there (`silt.machines.SILT_V1` True), as it loses fewer notes in the busy patterns (12 and 28 against 17 and 33).

The owner's order (2026-12-22): rewrite SILT as FASCIA was rewritten. Free hand, not identical, the same essence. SILT 1 stays behind a
switch and archived; old SILT tracks open on SILT 2. No sign-off needed; demo WAVs beside SILT 1's.

## What must survive

- **The bow:** PRESS, SPEED, ROSIN, POS, and STRESS, the hidden sum that carries a sound from stable to squeal, under a soft ceiling.
- **Four materials:** FIBER (a bowed string), SILT (particles that set each other off), SKIN (elastic: its pitch and brightness stretch
  with its own energy), FLUID (it melts over the note, and drips).
- **Ten gestures**, LOOP and SHAPE: one gesture program drives every material.
- **The ensemble:** SOLO's sympathetic strands, MASS, MASS-8 (an octave below), SWARM; DIST, SPREAD, DRIFT, COHE's lock and looseness.
- A decay of a couple of seconds that never stops abruptly; TUNE as a modulation destination; GLISS centred. (Owner, 2026-12-19.)
- The panel: the same 32 controls in the same slots, so a saved track opens with every knob where it was.

## Where SILT 1's cost is

Measured on the DSP: 31,606 bytes (s_render alone 27,382); struck 11,492 cycles, ringing 30,697.

- The same loop is written out four times (FIBER's two segments, SKIN's, FLUID's, the secondaries') and three of them again per player.
- About 90 coefficients are worked out every 32 samples, most from knobs that have not moved.
- Side paths tested at every sample: squeal, crackle, held grain, four high-pass stages, three particle clouds.

## The design

**One line.** Every material but SILT, and every player, is the same line: a delay read with a fraction, a one-pole loss, a gain, a DC
drain, a limited write. What differs is data: length, loss, gain, sign (MASS-8 is the inverted one), stretch, how it is driven.

| material | the line | its own part |
|---|---|---|
| FIBER | bowed part-way along (POS) by FASCIA 2's second tap | one all-pass for PART's stiffness |
| SKIN | struck or rubbed | two all-passes (PART); length and loss follow its energy, once a block |
| FLUID | SKIN's, melting: length, loss and stretch slide with the note | two drips (chirped sines) that strike it |
| SILT | no line: four modes hit by particles | the avalanche: COHE, DENS, ROSIN |

**One friction.** FASCIA 2's bow of 2026-12-22: its grip is set against its speed, so it speaks at every PRESS and SPEED. ROSIN sets the
offset, STRESS the grit. Players use the same friction with their own speed.

**Rates.** At the note: which kernel, how many players, the cluster's offsets. Each block: the gesture, STRESS, pitch, the few
coefficients those move. Each sample: the line, the friction, one noise draw shared by grit, air and particles.

**Impulses** (LEGNO, FRACT, SPICC, MORPH, SKIN's flutter) are one pulse generator, as in SILT 1.

**The output:** BODY as three modes, not four (with two, `init` lost 6 dB and its fundamental); FORM's band-pass; soft (FASCIA 2's polynomial).

**The end of a note** is an exponential release over about two seconds, then silence is tested by level, never by time.

## Cost

Fixed at the note by material and mode, never thinned while it sounds: this is what "does not drop voices" asks of it.

| | target |
|---|---|
| code | 15,000 bytes (SILT 1: 31,606) |
| struck | 20,000 cycles |
| held or ringing, any mode | 15,000 cycles (SILT 1: 30,697) |

Estimate: a line with friction 30 cycles a sample, so MASS at eight players is 9 x 30 x 32 = 8,640; the output stage 45 a sample,
1,440; the block's own work 2,500; all together about 12,600. An estimate until the runner measures it. If eight players do not fit, the
player count comes down, not the note.

## Kept, changed, gone

- Changed: FIBER is one line with two taps, not two segments. SILT has four modes, not six. FLUID two drips, not four.
- Changed: QUAL sets the players (2, 4, 8) and nothing else.
- Gone: the squeal's flageolet jump as its own read (STRESS's grit and pitch quiver carry it, to be judged on the renders); the
  separate cloud under MASS (SWARM's serves both).
- RIFT-B-050 (a crackle on MORPH) is designed out: MORPH's bursts gate the bow's speed through its attack and never step it, and its
  fragments' pitch moves only while a burst is silent.

## Held to

1. SILT 1's reference sounds (bench `renders/silt2/2026-12-22-silt1-reference`; ten of the eleven are reconstructed panels): level within
   3 dB, pitch within 10 cents where SILT 1 has one, spectral centroid within a third of an octave or a stated reason.
2. Every material x gesture x mode sounds, finite, under 1.0 at the voice's output, no DC.
3. PRESS and SPEED at 0, 64 and 127 all sound on a held gesture; every control changes the sound somewhere, else it reads "--".
4. The largest sample-to-sample step on a MORPH sweep is no larger than the same patch's at MORPH 0.
5. The note ends under -80 dB with no step.
6. DSP equals model (live) bit for bit.

## Found while building the model (2026-12-22)

- SILT 1's FLUID clicks on its own: a new drip overwrote one still sounding (its sharpest corner about 500 times its usual one; SILT 2's 4 to
  23). SILT 2 takes the quieter drip.
- MORPH stepped the loop's length at each fragment: a click. The length now glides over the block, in every line. SILT 1 steps it the same way,
  so this may be RIFT-B-050; not proven.
- SILT 1's TREMO on FIBER at the start values is at -50 dB: the bow's attack is 0.28 s, a stroke 0.04 s. SILT 2's attack follows the stroke.
- SILT 1's bowed SKIN is mostly an offset (0.56 of its level). SILT 2 drains it.

## Steps

1. The model and its renders beside SILT 1's. 2. live.py, on the DSP's arithmetic. 3. program.py. 4. The switch (`SILT_V1`), pages, "--"
rules, guard costs. 5. Runner scenes, memory map, the step-by-step runs, its TEST build.

## The DSP code, 2026-12-22 04:00

Every sample loop is written (`src/dnfw/silt2/program.py`) and equals live.py bit for bit (`test/test_silt2_kernels.py`). The block's set-up
(pitch, gestures, rates) is not written yet, so these are instructions a block without it, and instructions are not cycles:

| held | SOLO | with four players |
|---|---|---|
| FIBER | 6,307 | 15,425 |
| SILT | 5,561 | 14,679 |
| SKIN | 6,964 | 13,090 |
| FLUID | 6,194 | 12,320 |

The loops are about 1,400 instructions of code. SOLO is inside the 15,000-cycle target with room for the set-up; MASS, MASS-8 and SWARM are
not: a bowed player (2,223) must come down, by pairing its instructions, before the walk is measured.

Changed in the model for the DSP, each checked against the reference sounds: the lines flush (FASCIA 2's), a player's bow moves in a line over the
block, a strike is a parabola, a drip a decaying rotation, SKIN's strike two pulses (one a tap late), the envelopes move once a block.
A released avalanche of grains now runs out by itself (rest 3.3 s after the key, was 7 to 8).

## SILT 2 in the walk, 2026-12-22 07:30

`translate.py` turns model.py's `Voice` (the note's start and the block) into the DSP's code and calls program.py's kernels for its sample
passes; `slot.py` is one track's block in the walk. The runner's `silt` scene and 214 unit tests hold the assembled code to live.py bit for bit.
`silt.machines.SILT_V1 = True` puts SILT 1 back.

**Cycles** (rprof NOHOOK, over an idle slot; SILT 1 on the same panels):

| panel | the dearest block | ringing | SILT 1, ringing |
|---|---|---|---|
| the init sound (FIBER, SOLO) | 26,739 | 23,434 | 30,697 |
| SOLO, everything up (FIBER / SKIN) | 31,201 / 31,778 | 27,842 / 27,114 | |
| two players (FIBER / SILT) | 36,222 / 34,009 | 32,885 / 30,647 | |
| four players, SWARM: FIBER | 46,393 | 43,009 | 49,208 |
| SILT | 44,827 | 41,794 | 53,970 |
| SKIN | 39,832 | 35,142 | 52,885 |
| FLUID | 38,276 | 34,622 | 52,255 |

- What costs is the number of players: about 2,200 instructions a block each when bowed. Nothing else moves a voice by more than 2,000.
- The held target of 15,000 is not met and will not be by trimming: the bowed string alone is 2,712 instructions a block, the fixed work 10,500.
- The guard's floor for a note follows the players: 36,500 / 41,700 / 54,300 (each measured, x 1.15).

**A note's start.** A silent block sets the voice up (0.7 ms) and the next plays it: together they were 58,383 cycles. A note that comes before
its lines are clear (16 ms after the machine is picked, or a roll that fast) waits 4.7 ms at most. On SILT the bow's touch is the first grain;
before, the first came at random, up to 30 ms in, and a shorter note was never heard.

**Code.** The walk is 117,734 bytes with SILT 2 and 116,994 with SILT 1: about 32,000 for SILT, as before. The target of 15,000 is not met, so SILT 2
gives January's machines no room. To cut: the kernels' variants (three bowed lines share most of a sample), constants worked out at the note.

## A fast roll, and the scenes (2026-12-22)

- A strike whose lines are not clear yet (under 19 ms after the last) lets the note before sound on while it clears 512 words a block, then fades it and
  begins. It used to fade at once and wait in silence, so a note every 8 blocks (the scene `mixcut`) was nearly never heard. `test_a_fast_roll_goes_on_sounding`.
- Four notes struck together: the guard takes two a block, and each has its silent set-up block: the later two are heard 2.7 ms after the strike (`silt4`).
- MASS-8's octave and the fluid's drips, held to the approved tour: see the commit 5782cda1.
