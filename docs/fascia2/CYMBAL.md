# JUNCTION CYMBAL 2: design note (2026-12-21, rev 1)

The owner's addendum (14:18 ET, FASCIA 2 handoff): CYMBAL, the heaviest single sound, rewritten on FASCIA 2's terms.
Keep its character (metallic, bright, a real cymbal's wash and decay, the circuit flavour); free hand on how it is
made; the old one behind `junction.machines.CYMBAL_V1`; demos old beside new; gated TEST builds.

## Today (costs_93225f2b.json)

CYMBAL strike 94,490, held 64,972 cycles a block: JUNCTION's whole 8-node, 12-edge charge network at the full rate
(HAT runs at half rate; CYMBAL cannot, its edges past 12 kHz fold: REVIEW-v0.53-2 2H-B1), every junction edge on.

## Targets

| | CYMBAL 1 | handoff | **CYMBAL 2** |
|---|---|---|---|
| strike block | 94,490 | <= 35,000 | **<= 12,000** |
| held block | 64,972 | | **<= 8,000** |
| LIGHT | | | **<= 5,000** (four oscillators, one band) |

## The circuit, kept as a circuit

CYMBAL's own controls already name its parts (names.py): TIN, SHIM, SPAN, RING; CHAOS, IND, CAP, WARP, COUP, DIOD,
LEAK, PROBE. CYMBAL 2 keeps each meaning literally, as a small analog-style circuit:

1. **Six square oscillators** (phase accumulators, the sign of the phase: one add and one compare each) at
   inharmonic ratios. SPAN moves the six from a tight 808-like cluster (1, 1.48, 1.62, 1.92, 2.47, 3.05) to a wide,
   gong-like spread; TUNE (stock's semitones) moves them all. **SHIM**: a slow detune of alternate pairs (the
   shimmer). **WARP**: each pair's second oscillator phase-modulated by its first (an XOR-like ring: the clang).
2. **CHAOS**: a hysteretic junction (a Schmitt trigger) on the summed squares, fed back into the oscillators' phase,
   the old network's threshold edges in one stage: a little grit at low settings, wild at the top.
3. **Two LC band-passes** (state-variable, one each): **IND** and **CAP** set the resonance, f = 1 / (2 pi sqrt(LC)),
   so IND up lowers the metal and CAP up lowers it more gently and widens it. **TIN** lifts the second, upper band
   (the sizzle). **RING** is their Q; past 96, the plunk (CYMBAL 1's RING over 96). **COUP** feeds the low band into
   the high.
4. **DIOD**: an asymmetric diode clip on the band-passes' sum (the circuit's even harmonics).
5. **The stick and the wash**: PNCH is the stick's transient (a noise click through the upper band, about 3 ms); DEC
   is the wash's decay; LEAK shortens the upper band's decay against the lower (a cymbal's highs die first, or don't).
6. **PROBE**: where the output is read: the low band, the sum, or the raw squares (the 808's open tone).

Page 3 and 4's controls (QNTY, POL, PULS, SLEW, MORPH, LAYER, MEM, DIFF; TOPO .. BEHV) do nothing on CYMBAL 2 and
show "--" on its pages, except QNTY (how much the velocity opens the wash) and MORPH (CHOKE: a short choke on the
next hit, as a hand on the cymbal).

## Costs, held block (32 samples)

| part | cycles |
|---|---|
| block setup, controls (read at the hit, as JUNCTION does) | 600 |
| six oscillators, SHIM, WARP | 6 x 6 x 32 = 1,150 |
| CHAOS (one compare, one feedback) | 160 |
| two band-passes | 2 x 12 x 32 = 770 |
| DIOD, the envelopes, PROBE | 640 |
| output, level, mix | 300 |
| **held** | **~3,600** (target 8,000) |

Strike: the above plus the band-passes' coefficients and the oscillators' increments (~1,500): **~5,100**. No part
depends on a knob turned mid-hit, and no part is skipped by a knob, so the guard's figure is exact.

## Old projects

A saved CYMBAL loads as CYMBAL 2 (same type, same records); its controls mean the same named parts, so it will be
the same kind of cymbal, not the same sound. `CYMBAL_V1` on puts the network back.

## As built (2026-12-22, `a50e75c9` and after; not in a released build)

`junction/cym2_live.py` is the reference, `junction/cym2_program.py` the DSP code, equal bit for bit (`test_cymbal2`). The switch is
`junction.names.CYMBAL_V1` (False: this one).

| cycles, over an idle slot (rprof) | CYMBAL 1 | CYMBAL 2 | target |
|---|---|---|---|
| the hit's block | 94,490 | 14,719 | 12,000: **not met** |
| ringing | 64,972 | 10,900 falling to 9,051 | 8,000: **not met** |

- **No LIGHT form.** At a sixth of the old cost it has not been needed.
- The estimate above left out what every JUNCTION voice pays: its words copied to fast memory and back (a ringing cymbal copies only its own), the knobs, the mix.
- **WARP** is a ring of squares (an XOR of two sign bits), not a phase modulation. **CHAOS**'s trigger picks one of two sets of increments. **LEAK 127** is
  "the highs last as long as the lows" and **PROBE 100** "both bands", so JUNCTION's saved defaults mean the type's own sound.
- **MORPH** chokes what still rings at a new hit. Page 3 and 4's others read "--".
- **DEC works now.** CYMBAL 1 fell 20 dB in about 30 ms whatever DEC said, so an old track with DEC up rings much longer than it did.
- Code: 1,612 bytes for the hit, about 1,700 for the block. The network's table for CYMBAL (2,324 bytes) no longer goes over the link.
