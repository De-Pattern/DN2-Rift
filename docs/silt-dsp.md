# SILT on the DSP: cost plan (2026-11-17)

The audition model (`work/silt/silt_model.py`, the one the owner approved by ear: SNAP 70)
runs per 32-sample block like the DN2 does, so its structure maps onto the SHARC as it is.
This is the plan for keeping it inside the frame before any SHARC code is written.

## The budget

- Frame: 666,667 cycles. The silent stock frame: about 416,000 (62 %), `docs/timing-model.md`.
- The guard keeps our voices inside 0.8 of the frame: about **117,000 cycles for all of
  RIFT's voices together** (estimate: instructions + 4 x L2 + 10 x DDR accesses).
- For scale (`docs/dsp-cost.md`): a P-I drum about 21-33k, VO-6 about 48k, a heavy FASCIA
  voice at its attack about 51k instructions before its memory (two of those and the guard
  starts leaving voices out: the testers' "3-4 voices max").

## SILT's cost, per voice, per block (estimate from the model's operations)

| part | per sample | per block (x32) | DDR per block |
|---|---|---|---|
| shared: noise, strike pulse, body (4 modes), FORM (SVF), follower, AMP, soft clip | ~70 ins | ~2,240 | 0 |
| FIBER: two interpolated reads, the loop filter, the bow table (one reciprocal), two writes, the 4-pole bridge high-pass | ~75 ins, 6 DDR | ~2,400 | 192 |
| SKIN / FLUID: one read, 4 all-passes, soft clip, SVF, write | ~60 ins, 3 DDR | ~1,900 | 96 |
| SILT (particles): 6 modes, the particle test | ~55 ins | ~1,760 | 0 |
| one secondary filament: read (2), its bow table, write (1) | ~32 ins, 3 DDR | ~1,020 | 96 |
| per-block coefficients (pitch, 4 body modes, 6 modes, SVFs, the filaments' pitches) | | ~3,500 | 0 |

Worst case, FIBER in MASS-8 with QUAL DEEP (8 filaments):
~2,240 + 2,400 + 8 x 1,020 + 3,500 = **~16,300 instructions**, ~960 DDR accesses
(~9,600 cycles), a few hundred L2: **about 27,000 cycles, 4 % of the frame**.
QUAL NORMAL (4 filaments) is about 19,000; SOLO about 10,000.

So SILT is a P-I-drum-sized machine, not a FASCIA-sized one. Four DEEP voices fit in the
budget with room; eight do not.

## Memory

A voice holds a 2048-sample waveguide pair (FIBER: bridge and nut) and 8 x 1024 filament
loops: 48 KB in float32. That is DDR (as the sample machines' and ORGAN's tables are). The
delay pointers advance one sample at a time, so each block's reads are 32 consecutive words
per line: the read can be one burst per line per block into an L1 scratch, then L1 reads
(the plan below, item 3), which would take most of the DDR count away.

## Where the lines live (decided 2026-11-17)

- **DDR, 48 KB a slot, every slot:** `SILT_DELAY_DDR = 0x82400000`, slot t at
  `+ t x 0xC000` (16 x 48 KB = 768 KB, to 0x824C0000). It sits above the Machinedrum's
  P-I delay lines (0x82200000, 128 KB) and below the sample pool (0x84000000), in the
  span `docs/w5-tables.md` measured clear of the stock's init (the tables live at
  0x81000000 for the same reason). The M5 gate's "every span we add reads back, after init"
  covers it. Every slot can be SILT, so no bank allocation: the cap is a count.
- **Garbage at power-on:** 768 KB of zeros cannot ride in the DSP image (the upload buffer's
  1 MiB, unpacked 947 KB used), and clearing a voice's 12,288 words in one block would cost
  about 120,000 cycles. So the slot **clears its lines over 24 blocks** (512 words a block,
  about 5,000 cycles) when it becomes SILT (the walk's type change, which a project load or a
  power-on with SILT on the track also is) and after the output guard wipes it. A note that
  arrives meanwhile waits for the clear (at most 16 ms). RIFT v0.43 (v0.42's review, S-B1):
  the walk resets a slot's state whenever the DN2 gives it to another machine, so until
  v0.43 a SILT note on a voice another machine used waited 16 ms every time. Now one bit a
  slot (`guard.SILT_CLEAN`, zeroed at load) says its lines were cleared since power-on: set
  on every block they are ready, out while they clear (a material's fade, a wipe). A fresh
  voice on a slot whose bit is set keeps its lines and plays at once; the wait is once a slot
  after power-on. Every note
  after that starts on the lines as the last one left them, exactly as the model's
  retrigger rings on through the old vibration. (A written-count scheme was considered: it
  loses SKIN's strike poke into lines not yet written, so the model's first hit would differ.)

## Guardrails (the owner's request for every engine, applied to SILT from its first build)

1. **A voice cap:** at most 4 SILT voices sound at once across the tracks; a fifth note
   steals the oldest SILT voice (with the 32-sample fade every machine of ours uses).
2. **QUAL DEEP is 6 filaments, not 8**, unless the owner hears a difference worth 2,000
   instructions a voice (to be auditioned: DEEP-8 against DEEP-6 on POLYMORPHIA and
   SWELL).
3. **Block-burst delay reads** (L1 scratch per line per block), so DDR is 3 bursts a voice,
   not ~960 single accesses.
4. **Coefficients on alternate blocks** for the slow ones (the body's and modes' cos/sin,
   the filaments' pitches): their controls are read every block, but the values they feed
   move at the speed of a knob (the FASCIA approach).
5. **Graceful degradation:** when the guard's clock says the frame is full, a SILT voice
   first drops its filaments to NORMAL (4), then SOLO, before it is left out.
6. **The gate:** the runner's cost step covers SILT (worst patch, 4 voices, every control
   moving) and the stress step must stay under 0.8 of the frame with stock machines on the
   other tracks; a negative control (the cap disabled, 8 voices) must exceed it.

## The port (the same exactness chain as ORGAN and FASCIA)

1. `src/dnfw/silt/live.py`: the model in float32 with the DSP's own primitives (recip,
   exp2f, sin_turns, the soft clip), compared with the audition model (spectra and level,
   not bit-exact: the primitives differ). Sound choices go to the owner's ear first.
2. `src/dnfw/silt/program.py`: the SHARC DSL, bit-exact to live.py.
3. `machines.py`: type 20, four pages (MATTER, CONTACT, STRUCTURE, CONFIG), the choices on
   page 4.
4. Gates: unit tests (live = program = SHARC), the ColdFire step (MACHINE SEL, pages, save
   and load), the SHARC runner part, the cost and stress parts with the voice cap.

## Port status (2026-11-17)

Done (branch `silt`):
1. `silt/live.py`: the approved model on the DSP's arithmetic; `test_silt_live` holds it to
   `silt/model.py` within the model's own seed-to-seed spread. The DN2's interface is
   `SlotVoice`: knobs, trig, note, velocity, and the note-off (frame mask 36). The gate holds
   until the note-off. A released voice under -80 dB rests. A trig of another MAT fades the old
   sound over one block, clears the lines, then plays.
2. `silt/program.py`: the SHARC program, bit-exact to `SlotVoice` (`test_silt_program`, 18
   presets, moving knobs, a MAT change, rest and wake, with a negative control).
3. In fascia.asm's walk as type 20. fascia.asm moved to 0x200c4000 (PERC's former room;
   RIFT's perc.asm is 7.7 KB there) and is 84 KB. The DSP program is 981,144 of 1,048,575 bytes.

Measured after the lean pass (owner, 2026-11-17: "you can change the samples... get it down to as
close to the 27,000 block as you can... we need this to be good"). These are run-mode estimates:
instructions + 0.9 (4 L2 + 10 DDR).
- FIBER SOLO about 22.5k.
- SKIN about 30k.
- SILT SWARM about 43k.
- FIBER MASS DEEP about 44k (it was 109k).

What the pass did:
- The players' loop, FIBER's sample, SILT's sample, the clouds and the tail are written by hand
  on registers.
- The voice's words sit in L1 for the samples.
- The players' line reads are cached (r1 is the last sample's r0).
- QUAL is 2, 3 or 4 players.
- A grain's per-mode draws happen only when a grain lands.
- sper is at least 2.

Next: specialised player loops (no per-player flags), knob reads for page 4 only at trigs, a
smaller mirror, slow coefficients on alternate blocks, SKIN and FLUID by hand. After that the
runner's real cost step sets the cap.

ColdFire done (8c5d551): type 20 in MACHINE SEL after ORGAN, four pages, formatters, slides, the
descriptor (TRK + CLEAR and MACHINE SEL's defaults go through it). Still to do: the gate's ColdFire
`silt` step (as `organ`'s), the runner's `silt` part, cost and stress parts with the cap and a
negative control, the per-material output trims (by loudness), and the LOOP tempo (it
assumes 120 BPM until the ColdFire sends the tempo).

## The release, TUNE and GLISS (2026-12-19, the owner's decision: core, not features)

**Release (`live.LONG_TAIL`).** Until 0.62-t4 SILT's own output fell by a fixed 52 ms time constant at the note-off,
and the voice rested at -80 dB of that ramp: 0.48 s after the note-off, whatever VISC, MASS or the DN2's AMP envelope
(which comes after SILT's output) asked for. Now the note-off stops the bow and the body rings as its own losses set
it, under a slow 1.5 s fade (a bound on a voice's life); the voice rests when its output, followed per sample (y^2, a
peak falling 0.999 a sample), is under -80 dBFS, so its last step is inaudible. The DN2's AMP envelope shapes the end,
as on the stock machines. Model, a held note then released (to -60 dB / resting): FIBER 1.5 s / 2.4 s (was 0.13 /
0.48); SKIN 0.56 / 1.35; FLUID 0.51 / 0.6; the SILT material (its modes) 6-7 s, about 10 s to rest. The follower runs
on a block word in the samples: I2 points at the voice's L1 copy there, its first 132 words only (`mirror`), and the
voice's `lvl` word is past it. Cost: sstress's worst end 0.628 -> 0.631 of the frame, +0.24% instructions a block.

**TUNE (`live.TUNE_MOD`, `machines.TUNE_DEST`).** WaveTone's own TUNE (record 238, frame slot 25), which SILT's pages
leave unused, is named TUNE in a SILT track's LFO list (wr_lfo_mask lists every record not named "-"); no knob, and
MACHINE SEL's commit starts it at 0. The DSP reads it every block as the sample machines do (0x4000 is 0, the low byte
1/256 of a semitone, clamped to -60..+60) and adds it to the block's pitch in cents before `f`; the filaments' pitch
(`base_c`) follows from the same cents. At 0 it adds +0.0: the sound is bit-identical. The runner's frames give
every SILT track slot 25 = 0x4000, as a unit does (base_frame fills a machine's slots on track 0 only).

**GLISS (`machines.GLISS_CENTRE`).** Shown -64..+63 with 0 at 64 (no glissando), as FASCIA's centre-zero knobs.

**Looked at, unchanged:** POS acts on FIBER and the SILT material; on SKIN it is the strike's second tap (struck
gestures only, nothing under BOW); on FLUID it is small. DRIFT is a slow (0.6 Hz) wander of about +-25 cents on the
voice, +-60 on the filaments: subtle by design. MORPH's crackle is its particles' pitch jumps (+-350 MORPH^2 cents a
particle, every 2-80 ms) moving the waveguide's read point at once: the texture as designed, unchanged since v0.61;
smoothing it changes the sound, so it waits for the likeness renders. DIST and QUAL are read at the note.
