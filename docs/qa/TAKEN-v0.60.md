# TAKEN v0.60 (REVIEW-v0.60 on qa/v0.60, decided 2026-12-15 05:00 ET)

| item | decision | why |
|---|---|---|
| G-B1 a FASCIA strike that does not fit is started and cut on every note (with F61) | **confirmed, and v0.60 held back** | Measured on stab/v0.60: snare wires on every strike at ENTRY 118,700 plays `xx` (two blocks) per note, 7 of 8. Fix 1 (silence a cut strike block, `STRIKE_SILENT`) tried: no effect, because the strike block completes and the block *after* it is cut (KILLS moves one block later). The tick comes from admitting a note whose sustained cost cannot fit. The right rule needs to know whether the new note is the same patch as the one that was cut (a heavy patch repeated: refuse, silent as v0.59; a different patch: its own record, the bell's fix). Designed next; v0.60 waits for it rather than trading a lost-notes bug for a tick bug. |
| T-B1 fsingle counts a tick as a start | **taken**: a note starts when 4 of its first 6 blocks are heard; a strike with 1-3 heard is a cut piece; a "snare wires on every strike" row at 118,700 asserts no cut piece | it fails on stab/v0.60 today (7 cut pieces), as it should until the rule above lands |
| G-C1 SAFE and LOOSE equal on a FASCIA strike | deferred with G-B1 (depends on the final rule) | |
| G-C2 the lock-out for the other walk machines | taken as a test: fsingle's heavy-then-light scene on STRATA, with the next rule | |
| V-C1 the ColdFire chunk shifts by 2 bytes | noted, no action | |
| S-B1 SELECT UNUSED and preset locks | deferred to the release after, a ColdFire read | not touched by v0.60 |

## The next rule (design, 2026-12-15 05:20 ET; not built)

A FASCIA strike's expectation by whether the new note is **the patch that was just cut**:

- On a FASCIA kill (guard `killed()`, FSTAMP), keep a fingerprint of the track's panel (the 32 knobs' frame words at
  `FRAME + 168 + 146 t`, XOR-folded) in a per-slot word: CUTFP[t].
- At a FASCIA strike (`_around_shared.before`): the same fingerprint of the track's panel now. Equal to CUTFP[t]: the
  v0.59 rule, max(the cost word grown, the record): a patch that could not keep its notes is refused, silent. Different:
  `FSTRIKE_OWN`, its own record: the bell after a snare starts.
- A completed whole block clears CUTFP[t] (the patch fits now).
- Cost: about 30 instructions in `fascia.asm` and 16 words. The guard's LASTS span (0x100) is full; the words need a
  reviewed home (memmap) first. Runner: fsingle's "every" row must read 0 cut pieces, the bell rows 7 of 7, and a
  two-track row (a held vibraphone beside the snare) every vibraphone block clean.

## Built (2026-12-15 12:30 ET): guard.FSTRIKE_SAME

As designed above, with the panel fingerprint the sum of the frame words the 32 knobs sit in
(`fascia.program.panel_fp`, ~25 instructions a FASCIA slot a block) and no clearing (CUTFP keeps the last cut patch
until the next cut). fsingle on stab/v0.60: every bell row 7 of 7 (118,000, 118,700, 125,000 after the heavy strike);
snare wires on every strike at 118,700: 0 started, **0 cut pieces** (silent, as v0.59); all rows' worst end under
P - TAIL. Memory: CUTFP and FPW at 0x200a7400..0x200a7444, reviewed into docs/memmap-footprint.json.
G-B1 is taken this way; G-C1 (SAFE and LOOSE equal on a strike of a different patch) stands as a note for the manual.

## REVIEW-v0.60 second pass (qa/v0.60, ebe29487/ed4b4cb6), decided 2026-12-15 15:10 ET

| item | decision | why |
|---|---|---|
| 2G-B1 the fingerprint is of the modulated frame (LFO, slides, locks make a heavy patch "another") | **taken** as the reviewer proposed: the fingerprint is the six choice controls' options ((knob n) >> 7: TYPA, TYPB, BODA, BODB, CTYP, XMOD) and one "not 0" bit each for DUST, TZFM, CLIK, FDBK, BUZZ, WATR. fsingle gains "HARD and TUNE moving every block" and "HARD locked by turns": 0 cut pieces in both | an LFO's wobble inside an option, or any continuous control, no longer reads as a new patch |
| 2G-B2 the window took in other machines' slots | **taken**: only FASCIA's own control words are read (their slots, half by half) | |
| 2T-B1 the two-track row and G-C2's STRATA scene not in the tree; no negative control | **two-track row taken**: fsingle "beside a held vibraphone": every vibraphone block equals its run alone at one lag after the first strike (the first strike has no record and can leave it out once; it then runs that block late, never crushed). **STRATA scene and the rule-off control deferred to v0.61** (each is a gate part's run of ~10 minutes; the rule-off control needs second objects) | |
| 2G-C1 cost a FASCIA slot a block | **noted**: now about 180 instructions (12 controls through two leaves) a FASCIA slot a block, about 0.03 % of the frame each; computing it only on a strike or a cut block is for v0.61 (the cut is found after the voice ran) | small against the 114-cycle margins the release is about, but measured, not hidden |
| 2G-C2 a sum confuses traded values | moot: the fingerprint is now packed fields, not a sum | |
