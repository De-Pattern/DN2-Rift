# Render ahead: RIFT's voices off the per-block deadline (design, 2026-12-14)

The owner, 2026-12-14: "we need this to be stable without any of these voice stealing, dropouts, glitchy bug sounds
... if you were forced to make this stable and you could do anything you had to do, what would you do?"

## Why the guard cannot get there alone

A RIFT voice is rendered inside stock's per-block routine, after stock's machines and before stock's tail (voice
chain, FX, mix). It must be done by HARD (P - TAIL - P/16) or stock's tail runs late. Every block is therefore a
cliff: a voice block either fits whole before HARD, or it is left out (a hole) or cut by its own checks (a crushed
block). A FASCIA voice is 10 to 17 % of a frame and its first block (the strike) about 1.3 to 1.4 x a held block.
InductiveOne's v0.58 tests (2026-12-14, 1 FASCIA track, a note every other step): VOICES 1 clean on every setting;
VOICES 2: distortion at each note's start on SAFE and LOOSE (the strike that does not fit is cut), a crackle all
through on OFF (both voices run to the deadline and are cut every block). Every guard rule since v0.50 trades one
of these for another; none can make a block that does not fit fit.

## The change

**Output block k of a RIFT slot = the voice rendered from frame k - L** (a fixed latency of L blocks, 0.67 ms each).
Because the frame a block needs is known L blocks early, the block may be rendered in any frame from k - L to k. Each
frame renders, most urgent first, whole voice blocks while one fits (now + its WHOLE <= HARD), up to block n + L.

- A strike's extra cost spreads over L + 1 frames instead of landing in one: no crushed note starts.
- A block is never started unless it fits: no cut blocks, no crackle; OFF becomes the same as SAFE here.
- A light frame renders ahead; a heavy frame leans on what was rendered: short spikes in stock's load are absorbed.
- What remains is a load that does not fit on average. That is polyphony, decided once and cleanly: the oldest
  voice ends with a fade (stage 2's rule), never block-by-block holes.

`scripts/sim_ahead.py` (cost-level, the ideal guard, one FASCIA track VOICES 2, a note every ~187 blocks,
held 61,000 and strike 80,000 cycles):

| room for our walk | today: holes | L = 1 | L = 2 | L = 4 |
|---|---|---|---|---|
| steady 140,000 | 32 (every strike) | 0 | 0 | 0 |
| steady 125,000 (two held fit, a strike with one held does not) | 32 | 0 | 0 | 0 |
| steady 115,000 (two held do not fit) | 5,803 | ~5,700 | ~5,700 | ~5,670: polyphony, the steal's job |
| alternating 150,000 / 110,000 | 2,901 | 2,868 | 2,835 | 2,770: whole-block granularity wastes the light frame's spare (28,000 < one block); per-slot granularity and L >= 2 only partly help |

So L = 1 already removes InductiveOne's case; L = 2 gives margin. The cost: RIFT tracks sound L x 0.67 ms after
stock tracks (1.3 ms at L = 2).

## How, in the DSP (stages, each behind `ahead.L`; L = 0 is today, bit for bit)

1. **Frame ring.** Each block, copy the frame region the walk reads (0x25C48C..0x25CEEC, from `docs/memmap-footprint.json`:
   about 680 words) into a ring of L + 1 entries (L2 or DDR). ~1,400 instructions a block.
2. **Slot output rings.** BUFFERS[t] is pointed, while slot t renders block k, at ring entry k mod (L + 1) of the slot;
   at the walk's end, each RIFT slot's due block (k = n) is copied to the track's real buffer (32 words a slot).
3. **Render from the delayed frame.** Rendering slot t's block k swaps in slot t's part of frame k - L (its record,
   its header half-words, its TRIG/OFF bits) and swaps the current one back after. Global words the voices read are
   listed by the memory map; the swap list is generated from it and checked by a runner step (every frame read of
   the walk during a slot's render falls inside the swapped set or the globals list).
4. **The scheduler.** Per slot, `rend[t]` (next block to render). Each frame: due slots first (rend[t] == n), then
   ahead in order of rend, while now + WHOLE[t] (the strike's estimate on a strike block) <= HARD. A due slot that
   does not fit is a hole: counted, and after REST_HOLD in a row the oldest released, then the oldest voice is
   stolen (fixed polyphony by measurement).
5. **Retire the guesses** that only existed for the cliff: the halfway line, kept strikes, FKEPT/SKEPT halves, the
   rest's return margin, PROBE_SILENT. Each behind its switch until the gate shows it idle.

## Backup

`stab/v0.59` / v0.59 STEAL is the revert. Every stage is a switch; L = 0 regenerates today's objects byte for byte
(a gate test). Test builds as `v0.60-tN`, gated like a release.

## As built (2026-12-14, `src/dnfw/fascia/ahead.py`, AHEAD_L = 2)

The frame-swap design above (stages 1-3) became a smaller one: only what a block's *events* are is kept per frame.

- **History, not frames.** Pass 0 records, for every walk machine's slot, its bits of the trigger and note-off words
  (masks 32/34, 36/38), the words holding its note and velocity halves, and whether keep_triggers struck a kept note
  again this frame (KEPT_NOW). Knobs and p-locks are read live: they reach a block up to L blocks early (1.3 ms).
- **Backlog C per slot**: frames received, not yet rendered. Pass 0 renders the due block (C = L + 1) under the
  guard as today; pass k renders a slot whose backlog is L + 1 - k (the furthest behind first) only if its WHOLE,
  a quarter over (a strike: twice that, at least 108,000), fits under max(HARD, LIMIT); a strike only under LIMIT, so
  around() never refuses it there (runner `fstress` B: a strike refused in an ahead pass spent its one kept retry). A render swaps the block's
  history into the frame words and points BUFFERS[t] at the slot's ring entry; the next slot's code puts both back.
- **Emit** after pass 0: each slot seen this frame gets its ring entry for frame m - L in its track buffer. The FX
  machines (CONTACT, CHORUS, PLATEAU) and other types run in pass 1, right after the emit (in the last pass the ahead
  work came first and CONTACT was left out more: runner `contact`).
- **The guard's per-block words follow the block**: BLOCKS is the rendered block's own count during its render (AT,
  RUN, the rest and CLICKLESS's gap test: without it every frame a slot did not render faded the next one in). A
  strike the guard keeps goes to the next frame's history with its KEPT_NOW flag (to the live words when that frame
  has not come yet); a kept note-off is left to keep_triggers.
- **A machine change** zeroes the slot's history and ring and sets C = 0: its first block is this frame's, as today.
- Memory: DDR 0x82780000..0x82785000 (docs/memmap-footprint.json). fascia.asm is within ~20 bytes of its L2 span.

### Measured (runner `ahead2`; `fascia`, `organ`, `junction`, `contour`, `spall`, `strata`, `fchords` bit-exact)

| ENTRY | L 0 (v0.59) | L 2 |
|---|---|---|
| 60,000 / 100,000 / 115,000 | clean | clean |
| 125,000 | 36 + 16 blocks off, notes lost | 17 + 31 blocks off, every note starts |
| 130,000-135,000 | 52 blocks off, 2 notes lost | 36 blocks off, 1 note lost |

At 125,000 and over, two vibraphone voices do not fit the frame on average (one held voice ~61,000, our walk's other
work ~44,000, HARD 297,000 at TAIL 328,000): no scheduling makes that fit. That band needs the overload policy (a
fixed voice count that fits, the oldest ended with a fade) and cheaper voices.
