# Doing more with the DSP we have: a deep think, with measurements (2026-12-15)

The owner, 2026-12-15: *"we should be constantly thinking outside of the box for innovative ways to REALLY optimize the
way this code works ... so that people can use it like a professional musical instrument without hiccups or lags or
glitches or dropped notes."*

This note starts from measurement, not ideas. The new runner probe `fprof` (`scripts/sharc_waverider_m5.py --steps
fprof`, on `stab/v0.60` since 2026-12-15) runs one FASCIA voice in the SHARC emulator and charges every executed
instruction and every L2/DDR access to the `fascia.asm` routine it belongs to, on the unit's cost model
(instructions + 0.95 x (4 x L2 + 10 x DDR accesses), docs/dsp-cost.md), less an idle FASCIA slot.

## 0. The two problems, kept apart

- **Time** (the fades, dropouts, stolen and late notes): each 32-sample block the DSP has 666,667 cycles; stock's
  tracks take their share first; RIFT's voices share what's left. A FASCIA voice costs ~60,000-160,000 cycles a block
  on this model (x ~1.3 on the unit). **This is the problem players hear.**
- **Space** (what fits): the DSP image must stay under 1 MiB; about 2 KB are free. It limits features and, less
  obviously, *speed*: code squeezed to fit (shared leaves, folded loops) runs slower.

## 1. What a FASCIA voice spends (measured, stab/v0.60 d6ed64a7, K 1 instructions)

| routine | bell, ringing | vibraphone, ringing | snare wires, ringing | what it is |
|---|---|---|---|---|
| `run_body` | 14,416 (22 %) | 11,658 (20 %) | 8,587 (7 %) | the modal body: every mode, every sample |
| `run_driven` | - | - | **45,171 (38 %)**, of it L2 3,943 accesses | the driven body (an input into the modes) |
| `coeffs` (+ `exp2`) | 10,623 + 3,844 (22 %) | 8,515 + 3,040 (20 %) | 12,836 + 5,184 (15 %) | every mode's coefficients, recomputed every block |
| `run` | 7,601 (12 %) | 7,066 (12 %) | 10,423 (9 %) | the voice's block wrapper |
| the walk (`wr_fsc`) | 5,685 (9 %) | 5,845 (10 %) | 6,898 (6 %) | the slot walk, mostly L2/DDR |
| `gen`, `exc_block`, `ggauss`, `vgauss`, `tanh`, `tab` | ~16,000 (25 %) | ~16,000 (27 %) | ~14,000 (12 %) | exciters, noise, shapers, table reads |
| **total** | **64,616** | **58,958** | **119,189** | |
| strike block | 91,496 (`body_init` 19,200) | | 158,919 (`body_init` 29,268) | |

Two things stand out:

1. **Memory waits are a quarter of a heavy voice.** Snare wires makes 7,310 L2 accesses a ringing block: about
   27,800 cycles of waiting, 23 % of the voice. The bell: 1,945 (7,400 cycles, 11 %).
2. **The arithmetic is written one operation per instruction.** In `fascia.asm` (36,226 instructions) only **19**
   use the SHARC+'s multifunction form (a multiply *and* an add/subtract *and* a memory move in one cycle), and none
   use SIMD (the second processing element, PEy, doing the same instruction on a second data lane). The inner
   mode loop of `run_body` is 8-10 single-op instructions per mode per sample.

## 2. The levers, ranked by gain per risk

### A. Let the generator write SHARC code the way the chip runs fastest (no sound change)

The SHARC+ can issue, per cycle: one multiply, one ALU op (add/subtract), and two memory moves (and in SIMD mode, all
of that twice, on PEx and PEy). Our DSL (`src/dnfw/perc/dsl.py`, shared by FASCIA, ORGAN, SILT, LIGATURE, JUNCTION,
CONTOUR, SPALL, STRATA) emits one operation per instruction. **We already have the tool for the other way:** the DN2 mk2
A2 filters' scheduler (`src/dnfw/a2filters/sched.py`, 2026-11-21) packs a multiply, an ALU op and a memory move per
instruction, and its DSL has SIMD regions (`Prog.simd`). Porting that scheduler as a pass over the walk machines'
emitted code:

- keeps every value computed by the same IEEE operations in the same order, so **the DSP stays bit-exact to the model**
  (the gate's existing equality checks prove it on every scene);
- needs the hot loops written so independent work sits side by side (two modes at a time: the mode loop's two lanes);
- estimated gain, from the instruction mix: `run_body`/`run_driven` loops 2-3x (multifunction) and up to 2x more
  with SIMD on independent mode pairs; the rest of a voice 1.2-1.5x. **A ringing bell from ~65,000 to ~35,000-40,000;
  snare wires from ~119,000 to ~60,000-70,000.** Every walk machine gains, not just FASCIA.
- cost in image bytes: about neutral (packed code is *smaller*: fewer instructions).
- risk: low for sound (bit-exact), medium for effort; the SIMD part needs the emulator's PEy model checked against
  every form we use (docs/for-digikit-sharc-runner-dn2.md section 6: PEy is modelled for five instruction forms only).

### B. Keep each voice's working state in fast memory for the block (no sound change)

Voice state lives in L2 (each access ~4 cycles) and some tables in DDR (~10). A voice could copy its hot state into
L1 scratch at the block's start and back at its end (a DMA or a tight copy loop: ~2 cycles a word), then run on L1.
Snare wires' 7,310 L2 accesses become ~600 copies. Estimated gain: 10-20 % of a heavy voice. Needs L1 room for one
voice's hot state (the scratch FASCIA already owns), and the memory map's review (`docs/memmap.json`).

### C. Do less work for the same sound (sound changes within a measured likeness; the owner's ear first)

- **Coefficients less often.** `coeffs` recomputes every mode's frequency, damping and gain every block (with a small
  random drift). Recomputing a quarter of the modes each block (round-robin), or every second block with the per-sample
  ramp already in the loop, saves 15-20 % of a ringing voice. Changes the drift's grain; render and compare.
- **Skip what is silent.** A mode whose amplitude has decayed below -96 dB (or below the voice's own level minus 90 dB)
  contributes nothing; a ringing bell's high modes die long before its low ones. A per-mode energy check and early exit
  makes the cost fall as the note rings. Exciters and noise generators (`exc_block`, `ggauss`, `vgauss`) that are past
  their envelope can stop running.
- **Graceful degradation instead of dropout.** Under load, a voice sheds its quietest modes first (a level-of-detail
  rule), before it is left out or cut. A player hears a slightly simpler tail instead of a gap. This fits the voice
  budget: the budget decides *who* plays, LOD decides *how much* of each.

### D. Use the chip's own accelerators (high uncertainty)

The ADSP-21569 has FIR and IIR hardware accelerators that run in parallel with the core. Analog Devices' EE-408 note
gives the IIR accelerator 6 cycles a biquad against the core's 2.5, with ~300 cycles of set-up per channel and an
interrupt round trip of ~430 cycles, and poor efficiency at short blocks; so it only pays where long cascades run
beside the core (split task), not for 32-sample blocks of many parallel two-pole modes. Unknowns: whether stock already
uses them (Ghidra can answer), and the emulator does not model them (nothing about them could be gated). **Parked.**

### E. Render ahead (built, parked)

`arch/ahead`: the walk machines heard 2 blocks late, the DSP working ahead in quiet blocks. Absorbs peaks, not a
sustained load. Open regressions (SILT's first note late, the stock-identity part, drum winners) in
`docs/stability/ahead.md`. Worth finishing after A and B, which make every block cheaper first.

### F. Engine code over the link (optional, HIGH RISK; the owner, 2026-12-15: "a potential plan but not a mandatory thing")

Load a machine's DSP code into memory only when it is picked in MACHINE SEL, over the ColdFire-SHARC link that already
carries the engines' tables. Lifts the 1 MiB ceiling; does not by itself make anything faster (but lets hot paths be
unrolled, which does). Risks: code must arrive and switch in between blocks; a dead link must leave the engine silent,
never half-loaded. **To be weighed benefit against risk before any work.** If tried: a time-boxed spike on one small
FX machine, never released before the January stability target.

### G. Stock's master overdrive skipped while TAPE is on (small, low risk)

RIFT holds stock's overdrive knob at 0 while TAPE drives the master; stock's routine probably still runs. Skipping it
keeps STOCK intact. Gain unmeasured (likely a few thousand cycles a block); first find and time it in the emulator.

## 3. What would help (the owner asked)

- **Measurements from the unit** are worth more than any outside opinion: the FUNC line (hold [FUNC] on RIFT
  SETTINGS) on a busy project, before and after a change, is the only ground truth for the cost model's K and the L2/DDR
  weights. A *calibration test build* (a hidden test machine that times known loops and shows them on the FUNC line)
  would fit the emulator's cost model to the real chip.
- **The chip's own documents**: the SHARC+ Core Programming Reference (instruction timing, stalls, the multifunction
  forms and SIMD rules) and the ADSP-2156x Hardware Reference (memory latencies, DMA, accelerators). Public at
  analog.com; read before A and B are built.
- **Another set of eyes**: the Stability Auditor (already scheduled) and the release review attack every change.
  Asking other LLMs or users' assistants is fine for ideas; every idea still goes through the same measurement and
  gate as ours.
- **A better emulator timing model**: the emulator counts instructions exactly but charges memory by a fitted rule.
  A pipeline-aware model (stalls, memory latency per region, the multifunction and SIMD issue rules) calibrated on the
  unit would make every estimate in this note tighter. Ghidra helps find what stock does (accelerators, its own DMA).

## 4. Proposed order

1. v0.60's strike rule (in progress; holds the release).
2. **A** on `run_body`/`run_driven` first (largest, bit-exact), then the other walk machines; measure with `fprof`.
3. **B** for FASCIA's state.
4. **C** with renders for the owner.
5. Re-measure; then the voice budget's sizes, render ahead, LOD.
6. **F** only if 2-5 leave a real need for space, after the January target.
