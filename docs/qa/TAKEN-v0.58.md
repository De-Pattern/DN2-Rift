# REVIEW-v0.58 taken, deferred, declined (qa/v0.58 at 93489b4; decided 2026-12-13)

| item | decision | why |
|---|---|---|
| G-B1 the strike record never falls, never forms where needed | **taken** (a): `guard.FSTRIKE_CAP`, the record is `min(record, FASCIA_FLOOR)`, so it only lowers the expectation; (b) (a refused strike lowering the record) deferred to the budget stage | 1 instruction; the per-stretch deadline covers an under-guess (F43's reasoning) |
| T-B1 the claims not gated | **taken**: `fsingle` at the unit's K 1.3 and TAIL 328,000, entries 60K-160K (every note starts to 126K) plus a heavy-first run (G-B1's scene), in `gate_sharc.GROUPS` and the default steps. `f30` stays a probe (its check is the end only). F41/F42's met-in-WATR/met-in-bow scene: **deferred** to v0.59 (the auditor measured both fixes' cases; the code is emit-only and fascia's bit-exact step passes) | runner rows below |
| S-B1 the FUNC line past 25 characters | **taken**: `D n W n T held/nowK` (24 at 999/999/999/999); emu_settings draws DEAD 4321 and WIPE 1500 | |
| D-C1 DEAD_RAN's one-block rise unrun | **deferred**: the auditor's next pass has the scene (`--panel2` with a way back); FASCIA-only, no worse than v0.57 by reading | |
| G-C2 bare stamp 1 | **taken**: FSTAMP | |
| X-C1 thirteen switches | **deferred**: the unshipped ones (POST_AHEAD, EDGE_FASCIA, FADE_ON_CHANGE) go after the gate, in v0.59 | the backup rule asks for the shipped ones; the others are cheap to keep one more release |
| C-C1 CONTOUR's rescue vs a quiet note | **declined**: z is the surface's value before GRIT, the DC filter and LEV (`y1 = yy x lev`), so VEL and LEV do not shrink z's range | read in contour/live.py |
| Section 3: the WATR check's cost unmeasured | **deferred**: a ledger row with the next rprof | |
| Section 6 (5-7): comments | **taken** | |
| Section 6 (9): SMEAR page 2's row (4159e39) is a feature | **taken**: the announcement says so (the owner's request of 2026-12-12) | |
