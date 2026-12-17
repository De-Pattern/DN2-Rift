# Calibrating the emulators against the owner's Digitone II (2026-12-15)

The SHARC runner charges each DSP instruction by a cost model (instructions + 0.95 x (4 x L2 + 10 x DDR
accesses), `docs/research/optimization-deep-think-2026-12-15.md`). Every guard limit, every frame-time
check and every "fits" verdict leans on it, and it has only ever been checked against the owner's
FUNC-line photos. The calibration build and page measure the real instrument directly, so the model can
be fitted to it and its error known.

## What runs where

| part | where | what |
|---|---|---|
| TIMING (sample link 13, cmd 40) | `csrc/sampler/link.c` (branch `cal/timing`) | the DSP's last idle packet's units 16..45, the period it came in, and each slot's largest cost since the last TIMING (then cleared). Read only: it writes nothing, to the +Drive or to the DSP |
| the calibration page | `calibrate.html` on the DN2 mk2 site (de-pattern.github.io/dn2mk2/calibrate.html) | guided setup, pre-checks, about 35 scenes played over USB MIDI, the main outs recorded through the audio interface, two files exported |
| the reader | `scripts/cal_read.py` | prints a run's summary; the fit itself comes once the first runs are in |

The DSP side is unchanged: the units TIMING returns are the ones the DSP already sends in its idle
packet (`POS_MAGIC`, RIFT v0.42 onward) for the FUNC line. Only the ColdFire keeps a copy and a running
maximum. A calibration build is therefore any RIFT build from `cal/timing` on: it is gated and
published as a test build (`0.60-t1 CAL`) like any other.

## TIMING's reply (cmd 40, no payload)

Big-endian, 128 bytes after the usual 4 (seq, cmd | 0x80, status):

| bytes | what |
|---|---|
| 0..3 | the period (ColdFire `smp_periods`, odd) the last idle packet came in; 0 none yet |
| 4..7 | the period now |
| 8..67 | units 16..45 of that packet, u16 each: 17 the slots the guard skipped, 18 the DSP load (per mille), 19..22 the output guard's record, 23..38 each slot's last cost / 4, 39 LIMIT / 16, 40 our entry / 16, 41 the stock's tail / 16, 42 the worst headroom / 16 + 0x8000 (0xFFFF none), 43 the deadline's kills, 44 dropped struck notes, 45 the stock's tail's raw reading / 16 |
| 68..99 | each slot's largest cost / 4 since the last TIMING, u16 each; cleared by this reply |
| 100..111 | across every idle packet since the last TIMING (the Stability Auditor's F68; one poll sees about one packet in 150): the skip masks ORed, the largest LIMIT / 16 (F64's late block raises it for a few blocks; the Auditor's report 27), the largest entry / 16, the least headroom / 16 + 0x8000 (0xFFFF none), the largest stock tail / 16, the packets counted; set back by this reply |
| 112..127 | each voice slot's first byte of the 153-byte block stock's delivery (0x4002549c) copies from the sound, read as data (F70: the Auditor reads it as the machine type; a slot's cost word is not rewritten once it carries a stock voice, so the reader keeps a slot's cost only while the byte says ours, once that meaning is checked) |

The command sits in the dispatch's last branch, in its own function: as a case in the dispatch's
chain, GCC's jump table gained a word that disassembles as a 68020 scaled index, and cbuild's
ColdFire check (which reads the table as code) refused the build. Keeping it out of the table is
simpler than teaching the check what a jump table is.

## The page's scenes

Setup (on the page): a new, unsaved project; T1 FASCIA, T2 SILT, T3 SPALL, T4 STRATA at their starting
sounds; T5..T16 the stock machine; main outs straight into the interface.

Pre-checks: Web MIDI with SysEx; HELLO's link 13 or later; the idle packets arriving (and the link's
period rate); the audio input (rate, channels, no browser processing); which MIDI channel reaches which
slot (a note on each channel, the slot whose cost rose); the level (FASCIA at full velocity between
-18 and -3 dBFS).

Before each scene the page waits (up to 8 s) until every slot's last cost is back near its idle figure (F71: the vibraphone rings for about 5 s). The channel check takes the slot whose cost *rose* by more than 2,000 cycles, not the largest (F69). Scenes, each with TIMING polled about every 100 ms: idle; one note on each of T1..T4 and T5; FASCIA at
three velocities; FASCIA 1, 2, 3, 4, 6, 8 notes at once; FASCIA sixteenths at 140 BPM; T1..T4 together;
4, 8 and 12 stock tracks with four notes each plus FASCIA's three (the Q-R-13 shape); then FASCIA's
TYPA, BODA, BODB, CTYP and XMOD through every option (CCs 41, 42, 46, 52, 48: `dnfw.fascia.machines.CC`,
the option's midpoint value).

Export: `rift-cal-<time>.json` (every poll, every MIDI event with its time and recorded frame, each
scene's summary) and `rift-cal-<time>.wav` (16-bit stereo at the interface's rate).

## How the results are used

The frame itself, as built (report 27, section 3): LIMIT = P - TAIL - P/8 while that is under 0.6 P, so
P = (unit 39 + unit 41) x 16 x 8/7 on every poll, to about 40 cycles; `cal_read.py` prints it per scene. Replays
run with the runner's model-compare hooks off the memory clock (F72), or the fit carries the runner's own reads.


1. Each scene is replayed in the SHARC runner from the same starting sounds and the same events
   (the JSON carries them), giving the emulator's cost words for the same slots.
2. Per machine and option, the ratio real / emulated cost: one number each if the model is right up to
   a constant; a spread that follows L2 or DDR counts means those weights are off, and the fit says by
   how much (least squares over instructions, L2 and DDR per scene, from `fprof`).
3. The stock's tail and our entry under 4/8/12 stock tracks fit the stock's own cost, which the runner
   only estimates.
4. The recording: onsets give the note-to-sound latency; envelopes against the runner's renders show
   fades the guard made on the instrument and not in the emulator (Q-R-13).

Nothing here changes a build. A fitted model changes the runner's numbers; every limit that rests on
them is then rechecked by the gate as usual.

## Notes (REVIEW-v0.61 L-C1, G-B2 (4))

- TIMING clears its maxima and running words on each reply: two programs polling it at once spoil each other's
  figures. Run one page at a time.
- From v0.61 a FASCIA slot's cost word is the measured block cost held to 1.25 x its last WHOLE (`guard.WHOLE_SLEW`):
  an overlap block after a retrigger reads lower than it cost. A calibration run on v0.61 reads that capped figure.
- The 16 slot bytes are read from stock's RAM (0x8000487C + 153 t) on every reply: a stock address is now part of
  sample link 13's contract.
