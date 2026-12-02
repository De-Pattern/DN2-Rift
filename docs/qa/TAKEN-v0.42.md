# v0.42: what was taken up, deferred or declined

v0.42 carries the items `TAKEN-v0.41.md` deferred to it (from QA's deep read of v0.39 and the second v0.41
review), DN2 mk2 v0.79's released items (handoff 2026-12-01) and v0.41's later fixes. Its own release review
comes on `qa/v0.42`; its items are added below as they are judged.

## Carried from v0.41

| Item | Decision | Why / what was done |
|---|---|---|
| **A1** the runner's Type 4b (1,1,1) and Type 3b LW modifier (QA's deep read of v0.39) | **deferred to v0.43** | Corrected in `sharc_dn2_fixups.py` (G3: 4b as one normal word, 3b's LW modifier x4), the block table at `0x257ea8` then held the sixteen voices' blocks in order. But under it stock code crashed in the runner on two RIFT cases: SPALL with every knob moving (block 10: a call through the table at `0x26b380`, which a frame-unpack loop at sw `0x1c26da` had written over) and SILT after FASCIA on one track. Split by site, the 4b read at sw `0x1c99f3` alone brings it (stride 28 over sixteen 28-byte records of float gains, against the pinned runner's 56); the chain from that read to the overrun is not yet traced. The firmware is the same under either runner, and v0.41's runner passes both cases, as it judged every release before. So v0.42 keeps v0.41's runner (the reverts: the stock step's block-table check, flexlevel's re-baseline); G3 returns in v0.43 with that chain traced. The init snapshot's name keeps the fixups' hash. |
| **A2** the runner charges FASCIA about twice its memory | **deferred to v0.43** | Waits on A3's readings from the owner's unit, as planned. FASCIA_FLOOR (108,000) errs high, the safe side. |
| **A3** each voice's cost, LIMIT, the entry and the worst headroom on a held-FUNC line | **taken** | RIFT SETTINGS with FUNC held: `TRK %dK LIMIT %dK` / `ENTRY %dK WORST %dK` (the idle packet's units 23..42; `guard.WORST`). The owner's readings set the floors from v0.43. |
| **D** docs | **taken** | `dsp-time.md`: the stock is busy 62-64 % of a frame (it read "idles"). `dsp-cost.md`: RIFT's machines' rows from `rcost` (the mod's SID, DDRW and P-I rows kept below as history). |
| **2-G2** how many FASCIA notes on one step play before one is left out | **taken** | Runner part `gchord`: N FASCIA notes struck on one block, N = 1..8, SAFE and LOOSE, the runner's clock at 2 cycles an instruction. Two play on the strike block; three: the third is left out, kept and heard. **The finding:** past what a block holds, the guard keeps one note and the rest of a big chord go silent while the voices before them in the order fill each block (4 notes: three heard after; 8 notes: three heard). On the unit, whose clock runs about 1.6 times the runner's per FASCIA strike, the count is higher; A3's readings give it. To the owner with the voice-limit work. |
| **C3** idle LIGATURE LFOs | **deferred to v0.43** | As planned: a sound question at note-on, for the owner's ear. |
| **B3** stacked margins | **deferred** | Waits for A3's worst-headroom readings. |

## v0.41's later fixes, carried in

- STRATA's end once every partial is past its attack (2-S1), runner part `gfloor` (2-G1), the assert on OFF's
  floor (2-G3), the manual's OFF line (2-D1).
- SPALL's held case within the runner's reach (356 blocks).
- FX slots first, newest first among themselves (CONTACT's one voice a track; B4's first form walked an older
  CONTACT note first).

## QA's reply on G3's crash (2026-12-02, `QA-REPLY-rift-runner-g3-crash.md`)

- **Verdict: a runner artefact, not a unit path.** The read at `0x1c99f3` feeds only a voice's gain ramp
  (audio); the packer's base I13 is the frame function's argument + 0x1000 and nothing the DSP computes moves
  it. v0.42 goes ahead on v0.41's runner. **Taken** as the reason for the deferral above.
- **The lead for v0.43: G12.** A plain MODIFY (Type 7b, and 7a with no width) adds M as bytes; the pinned
  runner scales it by 4, so stock's per-voice set-up (`0x1c8ca6`, `0x1c8cb8`) writes voices 4..15's records
  past their tables. RIFT's fixups have no G12. **Deferred to v0.43 with G3**: port G12 unconditionally,
  rebuild the init snapshot (its name carries the fixups' hash), run SPALL's and SILT's cases again.
- `0xb808b3`'s state machine fields 36 bytes off under the pinned runner: noted; re-read with G3/G12 in v0.43.
