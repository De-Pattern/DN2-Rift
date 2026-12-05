# v0.48: the release review's items (qa/v0.48, REVIEW-v0.48.md at 58b6ecce)

| item | decision | what, or why not |
|---|---|---|
| G-B1 a held SILT note stopped at its third left-out block anywhere in the note | taken | strikes are cleared after `guard.FORGIVE` (64) blocks run in a row (`RUN`, `AT` beside `LASTS`), so three bad moments far apart no longer end a long note; three within about 43 ms still stop it (the crushed-hit rule kept, for both machines). The runner's `dhold` (a gate step): one SILT note held, left out three times FORGIVE + 12 blocks apart, heard to the end; its control, three in a row, stopped |
| G-B2 no CPU sign since v0.41; the manual and the note say there is one | taken (text) | the 0.48 line and "Voices and CPU" say nothing on the screen shows it; the announcement too. A sign in RIFT SETTINGS is the owner's to decide: asked |
| G-B3 CLAP and TOM a block and a fade under K2 (the block after a strike asked 1.25 x the strike) | deferred (v0.50) | a cost-model change, measured first: dcrush printing each slot's expected and measured cost on the strike block and the two after it, then one of the review's two ways with a least-length check |
| G-B4 a stale LASTS can click after a machine or pattern change | taken | a left-out block fades only when the slot ran the block before (`AT[t] + 1 == BLOCKS`); otherwise silence, as before v0.48 |
| G-B5 the hits that wait are chosen by track number | taken (text) | the manual says the lower track plays first (put the kick low); a cost or velocity order deferred, for the owner's ear |
| G-C1 dcrush: no control, SAFE only, flicker over both hits, the fade never checked | taken (mostly) | K3 LOOSE added; the flicker counted a hit at a time (at most one gap); every fade checked to start at 31/32 of the block before's last sample and end at 0, or at 0 after a bad sample; the docstring. A control with the old rule needs an old build: `dhold`'s control stands for the rule's other face |
| G-C2 the rule switched by `steal_at > STEAL_SHORT`; the machines named twice | taken | `skipped(short=True)` from FASCIA's walk only; perc/program.py asserts `SHORT_STAMPS == (3, 5)` beside its type list |
| G-C3 3,117 bytes left | noted | O1 taken; O2 (the age loop, about 1 KB) in v0.49 with the runner |
| 2-C1 one fade for every walk machine | deferred (v0.50) | a sound change for FASCIA, ORGAN and the rest: renders first |
| 2-B1 nothing fades back in | deferred (v0.50) | the mirror of `ramp` on the first block back; needs the runner and a render |
| O1 one stamp test in `gafters` | taken | `ifz(9, "EQ", clear, keep_last)` |
| O2 the age loop's 1,156 bytes | declined (v0.49, measured) | written and measured in v0.49's tree: perc's object 10,676 -> 10,656 B, 20 bytes; the 1,156 were not the age loop's. Not worth the change |
| section 6, item 6: F-B5's cycle mask and the two link16 cases deferred to v0.48 | moved to v0.49 | v0.48 became the crush fix alone; the CHORUS loop rule (UP, a closure on the DSP: chains kept) is v0.49's, in its tree |
| carried O1s (v0.46, v0.47: JUNCTION's later blocks) | deferred (v0.50) | the JUNCTION kernel work |
