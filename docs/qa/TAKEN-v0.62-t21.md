# 0.62-t21: what was taken

| item | decision | how |
|---|---|---|
| STRATA FIELD (the owner, 2026-12-30) | **in**, `strata.machines.FIELD` (`DNFW_FIELD=0` leaves it out) | docs/strata-field.md; scene `stfield`, its row and mark in the gate's `machines` step |
| F166 (audit report 92) | **taken**, trial BV by hand with its two corrections | `sampler.program.SLOW_NEXT`; `smpfull`: the frame filling to 235,000 and 245,000 under a note, bit for bit a calm frame; control 270,000 |
| F167 (audit report 92) | **taken**, another way than described | OFF's margin before HARD is what SAFE asks for the same block, so OFF is never the stricter; `smpfull` on OFF |
| REVIEW-v0.62-t20 C2 (a lower bound on `read_block`'s count) | **taken** | a rate under 0 goes sample by sample, in `read_block` and `stretch_block` |
| REVIEW-v0.62-t20 B5 (F166 with a count) | **deferred** | the full patterns (8 + 8, 12 tracks, mixed) lose 0 notes on 0.62-t20 and on this; a count would read 0 there |
| F168 (FELT's offset under a loud bright note) | **waits** for the owner's ear (0.62-t20's test 2) | |
