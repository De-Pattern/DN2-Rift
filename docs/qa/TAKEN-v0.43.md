# TAKEN v0.43

v0.43 takes up the items v0.42's review (`docs/qa/REVIEW-v0.42.md` on `qa/v0.42`) deferred to it, then its own
review's. Every item was judged in the build session and ported by hand, never merged.

## From v0.42's review

| Item | Decision | Why / how |
|---|---|---|
| **G-B1** a kept note struck again only once loses a chord's notes | **taken** | Kept up to KEEP_MAX (6) blocks in a row, counted in three bit-planes (`guard.KEPT_C0..C2`); runner `guardmark` cases at KEEP_MAX and KEEP_MAX + 1. |
| **G3 / G12** the runner's Type 4b and MODIFY with no width | **taken** | `sharc_dn2_fixups.py`: G3 back with G12 (`raw_modify`); SPALL and SILT bit-exact again under them. |
| **S-B1** a SILT note on a voice another machine used starts 16 ms late | **taken** | A cleared-since-power-on bit a slot (`guard.SILT_CLEAN`); live.SlotVoice(clean, prev); test, and the runner case the review gave (SILT, FASCIA, SILT on one slot: the note in its own block, bit-exact; FASCIA -> SILT the control). |
