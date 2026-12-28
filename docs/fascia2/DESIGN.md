# FASCIA 2: design (2026-12-21, rev 1)

The owner's order (bench `handoffs/inbox/HANDOFF-owner-to-rift-fascia2-rewrite-and-adaptive-2026-12-21.md`, rev 2):
rewrite FASCIA from scratch with a hard CPU target. Keep its essence (exciter -> resonant bodies -> coupling and
feedback; deep, organic, gestural, physical; the squeals). Free hand on the heavy parts. Better hammer and mallet
transients, tines (Rhodes, vibraphone, kalimba), Rings-like plucked strings, the bow. Adaptive DSP built in from
the start. FASCIA 1 stays behind `fascia.machines.FASCIA_V1` and in `archive/fascia1-v0.62`.

## 1. Why FASCIA 1 costs what it does (measured, `docs/roadmap/headroom/data/costs_93225f2b.json`)

| case | strike | worst | held |
|---|---|---|---|
| FASCIA default (vibraphone) | 77,648 | 77,648 | 47,100 |
| the owner's CHIM+GLAS patch (unit, GUARD OFF) | ~225,000 | | |

Where it goes (FASCIA 1's structure, `fascia/model.py`):
- **Two bodies of 16 modes each, every voice**: 32 two-pole resonators a sample, with BODB on by default.
- **Two exciters, every voice**, each of six types, mixed by MIX.
- **A six-stage spectral chain after the bodies** (TZFM sidebands, RING, SHIFT frequency shifter, a moving formant,
  FOLD, LPG, CHAR), every sample, mostly whatever the knob says.
- **Per-sample interactions** (XMOD, COUP, FDBK, BUZZ, WATR) that read both bodies' state.
- **Coefficients on the strike block**: 32 modes' sin, cos and decay, the formant, the shifter's oscillator; plus
  the L1 copies. That is why the strike costs half again the held block.
- Costs vary with the knobs: the guard's estimate has to be the worst case, so a light patch is charged as a heavy one.

## 2. Targets (mine, tighter than the handoff's proposal; measured with `scripts/engine_cost_report.py`)

| | FASCIA 1 | handoff | **FASCIA 2 target** |
|---|---|---|---|
| strike block, worst over every knob setting | 77,648 (225K on the unit) | <= 40,000 | **<= 30,000** |
| held block | 47,100 | <= 12,000 | **<= 11,000** |
| LIGHT path (Adaptive, latched per note) | | ~half held | **<= 6,000** |
| code (engine, the walk's share excluded) | ~37 KB with the walk | <= ~20 KB | **<= 18 KB** |

Why these hold: every stage below has a fixed cost, set by the body kind at note-on, never by a knob turned
mid-note. Costs come from the per-sample operations, counted in SHARC cycles at the DSL's real rate (loads and
stores included: about 8 cycles a mode-sample, as FASCIA 1's own loops measured in `docs/stability/fascia-lean.md`).
The guard's estimate is then exact by construction: a table of eight numbers (body kind x FULL/LIGHT), not a worst
case.

## 3. The voice

One exciter, one body, one colour stage per voice. A second body only for STRING (the sympathetic pair) and for
COUPLED (two modal bodies at a fixed 8 modes each).

    EXCITER (contact / pluck / bow / blow / dust / feedback)
        -> BODY (bar, tine, string, tube, modal)
        -> COLOUR (fold, LPG, drive)   -> out
           ^__________ FDBK (body -> saturator -> exciter): the squeals __|

### 3.1 Exciters

| type | model | per-sample cost | notes |
|---|---|---|---|
| **MALLET** | Hertzian contact: force = k * max(0, x_m - x_b)^1.5 over a half-sine contact whose width comes from HARD (felt 4 ms -> rubber 1 ms -> metal 0.15 ms) and shortens with velocity (a harder hit is brighter, as real mallets are). The ^1.5 from a 64-entry table | 12 | the transient FASCIA 1 lacked: contact time sets the spectrum |
| **HAMMER** | MALLET with a stiff felt (a two-slope stiffness curve) and a rebound: a Rhodes or piano hammer | 14 | for TINE |
| **PLUCK** | a noise burst 1-20 ms, shaped by a pick-position comb (one short delay) and a one-pole for the pick's softness | 8 | Rings' pluck; for STRING and TINE (kalimba) |
| **BOW** | stick-slip friction: the body's velocity at the bow point against the bow's speed (PRES, SPED) through a 128-entry friction curve, fed back each sample | 18 | the squeals; FASCIA 1's BOW, cheaper: one table, no division |
| **BLOW** | a reed: pressure minus the body's output through a clipped cubic; breath noise by AIR | 14 | |
| **DUST** | sparse impulses (density, random level), each a tiny MALLET | 6 | |

### 3.2 Bodies (one per voice; the kind fixes the cost)

| body | model | modes or taps | held cost, cycles | note |
|---|---|---|---|---|
| **BAR** (vibraphone, marimba, xylophone) | modal, ratios from 1 : 3.93 : 10.7 (marimba's tuned bar) to 1 : 2.76 : 5.40 (free bar) by GEOM; optional motor tremolo (AM on the upper modes, TREM rate) | 8 | ~3,000 | the vibraphone default |
| **TINE** (Rhodes, kalimba) | tine: 3 modes + tonebar: 2 modes at the tine's fundamental and 2x; the pickup: an asymmetric polynomial, x + a x^2 - b x^3, a by POS (the pickup's offset: the bark) | 5 + pickup | ~2,600 | Rhodes with HAMMER; kalimba with PLUCK, short and bright |
| **STRING** | Karplus-Strong waveguide: one delay (max 2,400 samples at the lowest note), a one-pole loss (DAMP), a first-order allpass for the fraction of a sample (exact tune), a second allpass for stiffness (GEOM: dispersion, the piano-wire shimmer) | 1 line + 2 allpass | ~1,400 | Rings-like; a sympathetic second string at a fifth or an octave (COUP) adds ~1,400 |
| **TUBE** | waveguide with one closed end (odd harmonics), a bore filter | 1 line + 1 filter | ~1,200 | blown with BLOW, struck as a tube |
| **MODAL** (membrane, plate, bell, chime, glass: the strange ones) | 12 modes, ratio set picked by MATL from FASCIA 1's tables (MEMB, PLATE, BELL, CHIME, GLASS), MORPH between two neighbouring sets | 12 | ~4,200 | the old bodies, slimmer: 12 modes, not 2 x 16 |
| **COUPLED** | two MODAL bodies of 8 modes, each hearing the other (COUP), body 2 a share of the strike too; see "COUPLED's exchange" | 16 | ~5,800 | the heaviest body |

Modes run as two-pole resonators in pairs (the SHARC's two processing elements: two modes per instruction, as ORGAN's
register loops do), coefficients in registers for the block, state in L1.

### 3.3 What becomes of FASCIA 1's heavy parts

| FASCIA 1 | FASCIA 2 |
|---|---|
| TZFM (through-zero FM sidebands, every sample) | dropped as a stage; the FDBK path's saturator gives the same metallic sidebands when pushed |
| RING, SHIFT, FORM, SIDE (four spectral stages) | dropped; FORM's movement becomes MORPH (mode-ratio morph, recomputed two modes a block: no zipper, no per-sample cost) |
| WATR (the water: per-sample mode-pitch wobble) | a slow random pitch wander on the modes, its coefficients recomputed two modes a block (~200 cycles a block) |
| GLAS (the glass body's 16 high modes) | MODAL's GLASS set, 12 modes |
| BUZZ (a buzzing contact) | a one-sided clipper on the body's output fed back into the exciter: COLOUR's BUZZ, 4 cycles a sample |
| XMOD BEND / CHOKE / TRADE | BEND kept (a pitch drop after the strike, per block); CHOKE becomes DAMP's mod destination; TRADE dropped |
| two exciters, MIX | one exciter; DUST and FDBK can be added on top of any type (cheap) |
| CLIK, CTYP (an unresonated click) | kept: the contact model's own transient replaces most of it; CLIK remains a short noise or tick layer, 3 cycles a sample |

### 3.4 Colour (after the body)

FOLD (a sine folder, from the 256-entry table), LPG (a one-pole low-pass and VCA following the body's envelope,
the Buchla-like pluck), CHAR (a soft drive, tanh from a table). ~25 cycles a sample, ~800 a block.

## 4. Costs, held block (32 samples)

| part | cycles |
|---|---|
| frame reads, controls, block setup | 1,200 |
| exciter (worst, BOW) | 18 x 32 = 576 |
| body (worst, COUPLED) | 5,800 |
| FDBK + BUZZ + CLIK | 300 |
| colour | 800 |
| output, level guard, mix | 500 |
| **held, worst body** | **~9,200** (target 11,000) |
| **held, BAR (the default)** | **~6,400** |

**Strike block**: everything above plus the note-on setup: the body's coefficients (12 modes: sin and cos from the
quarter-wave table and the decay from the exp table, ~90 cycles a mode = 1,100), the waveguide's length and
allpasses (~400), the exciter's contact table pointer and width (~200), the L1 copy of this voice's state (~600).
**~12,000 worst.** The target 30,000 leaves room for a guard estimate that is never wrong by much.

## 5. Adaptive DSP, built in (HEADROOM section 5)

LIGHT per body (measured 2026-12-21, every colour on, held cycles full -> LIGHT, struck): BAR 4 of 6 modes (10,581 ->
9,354), MODAL 6 of 12 (9,873 -> 8,038), COUPLED 2 x 4 of 2 x 8 (19,268 -> 14,899), STRING without the sympathetic string
(9,416 -> 7,562). TINE and TUBE have none: a tine's mode less saved 4 %, and the stiffness allpass is worked whatever its
coefficient, so dropping either changed the sound for nothing. The 6,000 target is not met with every colour on. Same pitch, same
attack, same exciter. The DSP latches FULL or LIGHT **at note-on** from the frame's headroom (the budget's figure),
never mid-note, so no voice changes timbre while it sounds. The guard's table gives each a fixed cost. The FUNC
line counts LIGHT strikes (`L`), so a light-loaded project shows it.

## 6. Pages (4 x 8, the names chosen to read on the DN2's screen)

| page | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| SYN1 EXCITE | EXCT (type) | HARD | VEL (how much velocity hardens) | PRES (bow, blow) | SPED (bow) | AIR (blow) | DUST | CLIK |
| SYN2 BODY | BODY (kind) | TUNE (stock's) | GEOM | MATL | MORPH | POS | DAMP | DEC |
| SYN3 COUPLE | COUP | FDBK | BUZZ | BEND | TREM (motor) | WATR | SPRD (sympathetic interval) | VARY |
| SYN4 COLOUR | FOLD | LPG | CHAR | ATK | REL | LEV | | |

Changes from FASCIA 1: TYPA/TYPB/MIX become one EXCT; BODA/BODB become one BODY (COUPLED is the two-body case);
SYN3 SPECTRAL becomes SYN3 COUPLE; TZFM, RING, SHIFT, SIDE, FORM, CTYP, XMOD are gone (section 3.3). TUNE is
stock's semitones from FASCIA 2's first build (fmt.c's F_OFF on record 238, FUNC+turn by whole semitones).

## 7. Old projects

Nothing converts a saved FASCIA 1 track: its record words are read as FASCIA 2's as they stand. So the records and the
option orders (`fascia2/machines.py`, `test_fascia2_machines.py`) are chosen for what those words then mean:

- A control both have keeps its record, so its value carries over (TUNE is stock's record, as in 0.62-t10).
- TYPA's record is EXCT: STRIKE -> MALLET, BLOW, BOW and DUST by name, PULSE -> HAMMER, TZFM -> PLUCK.
- BODA's record is BODY: MEMB, PLATE -> MODAL; BAR -> TINE; VIBE -> BAR; CHIME, BELL -> COUPLED; GLASS, TUBE -> TUBE;
  STRING -> STRING. Nine names fall on six, so BAR and GLASS land on a neighbour, and BODB no longer chooses COUPLED.
- A new control takes a FASCIA 1 control's record, and an old track plays that control's saved value: VEL has MIX's, PRES
  TYPB's, SPED BODB's, AIR TZFM's, TREM RING's, SPRD FORM's, REL SIDE's, LEV SHIFT's (64 at FASCIA 1's default; an old
  track with SHIFT turned down is quiet).

- DEC keeps its record but not its meaning: in FASCIA 1 it is how long the exciter lasts (20 by default), here how long the body rings. As u^2 an old
  track's 20 died in a quarter of a second. As u^1.5 (2026-12-22; measured on nine old presets, words as they stand) it falls 40 dB in 0.7 to 1.4 s;
  FASCIA 1's took 0.2 to 3.3, 1.3 in the middle. DAMP set the old ring, so a vibraphone or a gong rings shorter than it did, a marimba longer: turn DEC.

It will not sound the same. `model.from_fascia1` is a closer mapping, for the demo renders only. With `FASCIA_V1` on, the
build is FASCIA 1 and old projects load as they always did.

## 8. Process and acceptance

1. This document; the Stability Auditor fired on it.
2. `src/dnfw/fascia2/model.py`: the host model (float64, block-wise), then `live.py` (DSP-order float32, the
   contract), then `program.py` (the DSL), bit-exact to `live.py`.
3. Demo renders: every FASCIA 1 preset beside its FASCIA 2 mapping, plus hammer, tine (Rhodes, kalimba), bar
   (vibraphone with motor, marimba), pluck (Rings-like string), bow and squeal examples: 48 kHz WAV, bench
   `renders/fascia2/<date>/`, listed in TODO-owner "Optional checks". No sign-off needed.
4. Gate scenes: FASCIA 2's bit-exact scene, fstress at FASCIA 2's costs, the hostile bench, the cost report against
   section 2's targets (the gate fails a case over its target), memmap and footprint, the musical check.
5. Gated TEST builds, published and announced as usual.

## 9. JUNCTION CYMBAL (same terms, its own short note: `docs/fascia2/CYMBAL.md`)

CYMBAL is the heaviest single sound (94,490 strike, 64,972 held). Target <= 30,000 strike, <= 12,000 held: six
square oscillators at the 808's inharmonic ratios summed (one table step each), through two band-passes (the
metal), a noise layer, and the decay. The old CYMBAL behind `junction.machines.CYMBAL_V1`.

## The bow, the reed and the feedback (2026-12-21)

The first design's bow pushed the body's displacement: its demos were mostly DC. What replaced it, and why:

- **Modes, driven:** a zero at DC and at Nyquist (input x[n] - x[n-2]), so a mode's output is its velocity. The plain
  resonator also answers a steady force (58 x at 131 Hz): the friction's slow changes came out under the note, 45-75 %
  of the energy on TINE, MODAL and COUPLED. With the zero: none. The bow's share of a mode is the same in the force and
  in the velocity it feels, falling as 1/f (`BOW_TILT`); a share on one side only is not passive (peaks of 4.7).
- **STRING:** bowed part-way along (POS): a second tap in the same line, the wave and its inverted reflection.
- **TUBE:** its loop inverts, so the end's wave is the velocity.
- **The bow's grip follows its speed (2026-12-22, `BOW_V`, `BOW_U`):** FASCIA 1's slope followed PRES alone, so a heavy
  or slow bow stuck and was silent (PRES 127 on five bodies; SPED 40 on the modes at PRES 80 and up), a light one was silent on
  a TUBE (every old bowed track loads at PRES 1), and a fast heavy one drove the TUBE to 20. Now PRES sets how far past sticking it slips, at
  any speed, and the friction's floor is gone. The DSP's short tanh bows a STRING up to 12 % louder than the model.
- **BOW** is FASCIA 1's clamped friction curve; **BLOW** its closing reed. The tube grows where the flow rises with
  pressure, the other bodies where it chokes (`BLOW_P`).
- **FDBK** hears the body without its DC (30 Hz): it latched on a steady level.
- **A mallet on a STRING or TUBE** goes through the pick's comb (POS): its one-sided push stayed in the string's loop.

## The DSP's block shape (2026-12-21)

A BAR, TINE or MODAL that is struck or plucked with FDBK at 0 feeds nothing back, so its modes run one at a time over
the 32 samples (`program.mode_ring`, `mode_drive`), bit for bit what sample by sample gives. 12 modes: 2,336 instructions
a block ringing, 3,506 with the exciter sounding (counted in the DSL; the runner's cycles to follow). BOW, BLOW, FDBK
and COUPLED need every mode at every sample (`program.sample_modes`): 12 modes bowed or blown 5,472, with FDBK 4,704;
COUPLED's 16 about 6,300. These are the mode loops alone: the exciter, the colour and the voice's setup come on top.

`test/test_fascia2_driven.py` holds each body to its note on both models.

**The delay lines** do not fit a slot's 992 words of state: they are in DDR (`dsp.FSC2_LINES_DDR`, 20 KB a slot, 320 KB,
after SILT's), about 10 cycles an access, so a string adds about 640 cycles a block and its sympathetic one as much
(from CONTOUR's measured cost model; the runner to confirm). They are never cleared, which a strike could not afford:
a line reads as 0 until it has been written once round.

## The struck voice, whole (2026-12-21)

`program.V2` is `live.Voice` for every struck or plucked body but COUPLED, with FDBK at 0, bit for bit
(`test_fascia2_program`). Instructions executed, in the DSL's run mode, which are not the SHARC's cycles (memory waits
and taken jumps come on top; the runner to measure):

| body | note-on set-up | first block | ringing | first block, every colour stage on |
|---|---|---|---|---|
| BAR | 2,487 | 7,297 | 3,873 | 14,228 |
| TINE | 804 | 7,636 | 4,498 | 13,054 |
| MODAL | 3,546 | 8,507 | 4,697 | 14,183 |
| STRING | 499 | 6,359 | 3,062 (two strings 4,310) | 11,578 |
| TUBE | 503 | 6,361 | 3,117 | 11,580 |

(The line is one kernel for both strings, in registers over the block, and the exciter one routine.) The line's flush is
`flq`, (x + 1e-5) - 1e-5, which needs no branch: it rounds to about 1e-12, some 240 dB down.

A line's length and place are held inside the line where the kernel reads them, and a mode count to 1..12: a STRING with
BEND up once ran the mode loop on a word nobody had set (found by the tests; on the unit it would have locked the DSP).

## The fed-back voice (2026-12-21)

BOW, BLOW and FDBK run sample by sample (`V2.fed`), the colour then over the block. With it `program.V2` is
`live.Voice` bit for bit for every body and exciter.

**In the SHARC emulator** (`scripts/fascia2_sharc.py`, 2026-12-21): the assembled voice, alone at FASCIA's L1 scratch,
equals the model bit for bit in every output sample, state word and mode word, 30 cases of 16 blocks (each body with MALLET,
BOW, BLOW, PLUCK with FDBK, HAMMER with every colour and DUST, a release); one coefficient a bit off is caught. Cycles on the
runner's memory clock (instructions + 0.9 x (4 L2 + 10 DDR)), the note-on with its first block / a later held block:

| body | struck | every colour on | FDBK (plucked) | BOW | BLOW |
|---|---|---|---|---|---|
| BAR | 12,585 / 3,392 | 23,977 / 14,190 | 15,244 / 11,294 | 17,488 / 12,884 | 16,718 / 12,126 |
| TINE | 9,456 / 3,256 | 18,102 / 11,320 | 12,141 / 10,903 | 13,597 / 11,922 | 12,828 / 11,158 |
| STRING | 11,369 / 4,962 | 19,684 / 14,015 | 12,897 / 12,264 | 13,116 / 13,790 | 12,347 / 13,022 |
| TUBE | 9,261 / 3,016 | 17,596 / 12,121 | 10,220 / 9,745 | 10,215 / 9,435 | 9,478 / 8,699 |
| MODAL | 15,594 / 4,340 | 24,624 / 12,624 | 18,971 / 13,294 | 21,734 / 15,148 | 20,957 / 14,392 |
| COUPLED | 26,149 / 15,966 | 35,422 / 22,763 | 26,099 / 18,602 | 28,278 / 20,214 | 27,505 / 19,444 |

(COUPLED's row is the old exchange's: struck, it now runs by the block, 6,940 instructions a held block in the run mode for about 15,000.)

**In the full walk** (rprof NOHOOK, less an idle frame; strike / held): BAR 17,996 / 9,530, MODAL 21,239 / 10,960, BAR BOW 22,622 /
19,020; every colour on with FDBK 60: BAR 32,696 / 25,300, MODAL 34,228 / 25,400, COUPLED (old exchange) 41,827 / 31,400. These, not the
table's, are what the guard sees.

Not in the table: the copy of the voice's state between L2 and L1 each block (roughly 1,000 to 2,000), and instruction fetches
from L2. FASCIA 1's bell on the same model of memory, whole: 102,884 (docs/dsp-cost.md). Against the targets: every note-on
is under 40,000 and only COUPLED with every colour on over 30,000. Held, a struck note is 3,000 to 5,000. Still over 12,000
held: BOW and BLOW on BAR, STRING and MODAL, FDBK on STRING and MODAL, every colour on BAR, STRING, TUBE and MODAL, and
COUPLED always.
(`bench.Dsp.cycles`, the run mode's own estimate, is up to a third too low: it does
not count every instruction the text runs. Compare changes with it; quote the emulator.)

Code: 3,307 instructions, **15,348 bytes** assembled, inside the 18 KB planned.

The saturator (CHAR, FDBK, COUP, what the bow hears) is `live.soft`, a polynomial with a clamp in tanh's place: at most 1.1 %
from it, its audible harmonics within about 2 dB, 16 instructions for 46. A fed-back line runs one sample at a time with its
words at their own addresses (`V2.fed.line`), held inside the line once a block.

## COUPLED's exchange (2026-12-21)

The first design fed each body 0.05 COUP of the other through a bound. That takes no account of the modes' resonant gain (hundreds to
thousands), so round the loop the gain was far over 1: from COUP 15 a struck note swelled over its strike and held until its note-off.
The bit-exact tests passed, since the model did it too. Now each way's gain is 0.7 COUP over the hearing body's own peak gain (its modes'
amp / (2 (1 - r)), summed), so round the loop it is at most 0.49 whatever the phase, and the note must die away. That lets body 1 hear
body 2 one block late (32 words kept a slot), and a struck COUPLED run on the block kernels. Tuned apart, the exchange alone leaves body 2
20 to 40 dB down, so COUP also gives it 0.7 COUP of the strike. `test_a_struck_coupled_note_dies_away` fails on the old exchange.

Tried and declined: the return path of FDBK one block long (0.67 ms), so that it could use the block kernels.
The feedback then settles on a partial two octaves up, or flat of the note (BAR at note 60: 4.0 f0; at note 40: 0.95 f0).

A TUBE's line turns the sign, so its feedback is turned too: upright it starved the note and whistled at 23.7 kHz.

## Where a fed-back or bowed block's instructions go (2026-12-21, tools/bypart.py on the bench)

Instructions a sample, held, note 57. BAR with FDBK: 238, of which the modes' kernel 96 (8 modes), the loop's own glue 86, the rest of the block 56.
A bow adds 60 (its exciter) and 16 in the kernel. MODAL's 12 modes: the kernel 168. Every colour on: the colour stages 173.

- Done: a struck or plucked exciter is made ahead, in its own pass, and not at all once over (a string or tube with FDBK 178 -> 153).
- Done (2026-12-22): the kernel 8 instructions a mode instead of 15 with its loop (9 bowed, 18): one mode's sums run beside the next one's loads. No
  transfer through I4 beside a compute (selache cannot read it back), hence the two loads alone and 8, not 7.
- Done: what cannot change within a block (driven or not, modes or a line) is asked once, and each case has its own loop (`V2.given`: the facts a
  stretch of code is reached with; run mode checks them). 500 instructions more code.
- A block, before and after both: BAR with FDBK 7,616 -> 6,188; BAR bowed 10,048 -> 8,363; MODAL bowed 12,352 -> 9,643; STRING bowed 7,683 -> 7,235.
- Done: the colour stages in registers, each its own pass. Instructions a sample, before and after: BUZZ 19 -> 7, TREM 44 -> 27, FOLD 37 -> 26, LPG 47 -> 20.
- Next: the loop's own glue in registers (78 a sample struck, 73 driven), then the bow (54).
- Not now: the kernel on both processing elements (MODE1.PEYEN). a2filters/dsl.py has a `simd` helper, but nothing calls it: no RIFT build has run
  it on a unit. It needs first: what stock's interrupts do with PEYEN on (saved, and off for their own code?), and the MODE1 write's latency. It would
  also change the order the modes are summed in, so the model's too.

## Levels: what a soft limit hid (2026-12-21)

CHAR is 20 by default, a soft limit at 0.59. With CHAR at 0 two faults showed (no build had them); the DSP matched the model bit for bit in both:

- **A bowed or blown COUPLED with COUP up: to 140 times full scale.** The push went into body 2 too, which the bow does not feel. Now body 2 hears body 1
  alone when driven (`cx` 0).
- **FDBK: 4 to 114 times full scale on every body but TINE.** Its push was a steady 0.08, and a body rings to its own gain times that. Now the push is
  0.005 into modes and 0.05 into a line, and each block it is less by how loud the body was in the last, none at 0.8 (`fb_g`, `fb_lv`, `fb_out`).
  At FDBK 127: 0.23 to 1.4.
- Tests: `test_feedback_squeals_at_a_level` (every body and exciter, heard and bounded), `test_a_driven_coupled_holds_its_level`; both with CHAR at 0.
  **Judge levels with CHAR at 0.**
- **DUST: 9 to 13 times full scale on STRING and TUBE, 4.3 on BAR.** A grain (one sample) went through the strike's gain. Now each body has its own
  grain push (`DUST_IN`). **A hard mallet on a string: 1.9**, now 0.95: under 28 samples of contact it keeps the energy, not the area (`LINE_CONTACT`).
  Test: `test_a_strike_and_dust_stay_near_full_scale`. An old project's FASCIA tracks (section 7: their words as they stand) were at 4.3 to 5.3 on six
  of the 30 presets by the same faults.
- **A bow's level (2026-12-22).** It follows SPED, the material and the note: at SPED 127, CHAR 0, up to 6 times full scale (MODAL, notes 24 to 57), 2.0 on a
  high TUBE. Now a driven note has a ceiling (`model.CEIL`): its held peak over 1.0 (before LEV, which halves it) is folded under 1.625 by a gain that
  eases over some 5 ms. Under it nothing changes, to the bit. Worst at SPED 127: 1.0 or less from note 45 up on every body but MODAL and COUPLED's loudest
  material (1.07); notes 24 to 33 there 1.3 to 2.1. Test: `test_a_hard_bow_stays_near_full_scale`.
- **Every note has that ceiling (the auditor's F113, same day).** A high STRING with COUP and DUST reached 91 before LEV, FDBK's corner 4.9; past 64 the walk's
  sanitizer ends the voice. The block's own peak sets the gain, at once past 2.0. A note that never passes 1.0 keeps a gain of exactly 1: the same bits. The
  auditor's sweeps after it: 324 corners at most 1.38 (1,637 at the audit), 300 random panels at most 3.03 (BUZZ and CLIK come after it).

Bowed cycles, the emulated walk with one slot sounding (2026-12-22, `rprof`, the idle walk's 3,128 in them), strike / held: BAR 21,525 / 17,437; STRING
15,272 / 16,138 (worst 16,785); MODAL 25,349 / 19,433; COUPLED 30,811 / 23,639. A struck BAR: 18,419 / 9,604.

## What each colour adds to a ringing BAR (2026-12-28, `rprof` at a3b85bbc, cycles a block; `RPROF_ONLY="F2 BAR +TREM"`)

A plain BAR rings at 6,776, STRING 5,910, MODAL 7,600; BAR with every colour 16,127. Alone: FDBK 3,270, TREM 1,522, FOLD about 1,450, LPG 800, BUZZ 236; COUP, CLIK,
VARY, AIR and CHAR (already up on the default panel) nothing; BEND 420, WATR 425, DUST 2,050. TREM worked out a table sine every sample for a 5.5 Hz wobble: `live.TREM_LINE`
takes it at the block's two ends. BAR with every colour: 14,899 (-1,228), strike 23,632 -> 22,404. DUST ran the whole exciter a sample to draw a number:
`program.GRAINS` is a loop of its own once the strike and its comb are over, bit for bit: 370 where it was 2,050. BAR with every colour now 13,218 (-18 % on 0.62-t18's), 368 bytes of code more.

## The walk's copy (2026-12-28, `slot.CARRY_LEAN`)

A third of a ringing COUPLED bell was its voice going from L2 to L1 and back: 490 words a block. A body of modes no longer carries the string's words, and going back a mode's words
but A1, Y1 and Y2 stay (all go on a strike's block and on one that moved MORPH); four words a turn. The tubular bell: 10,615 -> 9,631 cycles a block (`fprof`), its strike 17,985 ->
17,698. The slot's tests now trash L1's copy between blocks, as the other voices do; that found the model running the bowed feedback's DC filter while FDBK is 0, which the program never
has (one 0.1 % step when FDBK comes up on a bowed note): the model follows the program.
