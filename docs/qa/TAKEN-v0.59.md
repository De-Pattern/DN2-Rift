# v0.59: the release review's items, taken, deferred or declined (REVIEW-v0.59 on qa/v0.59 at 44a7e9f)

| item | decision | why |
|---|---|---|
| G-B1 the return margin on every machine, stacked on the quarter | **taken** (a): the margin is FASCIA's only, inside `falls` and, in the rest's kept window, behind a FASCIA stamp test | the others' WHOLE never falls; the margin was tuned on a FASCIA pad |
| L-B1 LOAD TO TRK's pending assignment | **taken in part**: a refused copy (the copy over, the entry not in the pool) drops the pending assignment. The second LOAD TO TRK overwriting the first is v0.31's and deferred (a queue or BUSY: next release) | the armed-forever case is the one that fires wrongly later |
| K-B1 kept-half where a strike does not fit | **checked** in the runner (SAFE, K 1.3, TAIL 328,000, `0d15105` + this commit's tree): CYMBAL at ENTRY 200,000 and 230,000, and a vibraphone at 240,000 and 262,000: 0 of 4 started, **0 blocks killed**, nothing heard: refused cleanly, no truncated hits | |
| T-B1 unrun changes; steps without a control inside | F52 and `emu_reselect`: the laptop's full gate runs the link and MACHINE SEL steps; F52's own trigger-during-delivery scene is **deferred** (no ColdFire bench here). Controls inside `fsteal`, `silt4`, `drel`, `jkept`: **deferred**; each was run once with its switch off (commit messages) | a control that regenerates objects inside a step doubles its time; next release |
| D-C1 the dropped core's proof | **taken**: a trap at each zone's end too; the test checks all four entries' operand counts and the zone ends; the switch's note says it no longer fits off. The loose match at 0x20004f64: the review's own reading (two instructions' boundary) stands; not disassembled | |
| K-C1 PEEK's kept sector never forgotten | **taken**: `pk_at` at file scope, reset in `image_write` and `header_write` | |
| K-C2 READ fills rp | **taken**: `_Static_assert` beside rp | |
| K-C3 `lib-get` paths, skipped samples | **taken**: folder names cleaned, a failed check read once more, skipped ones counted and the exit code 1 | |
| F-C1 a failed delivery still assigns | deferred | needs a per-slot "with the DSP" flag (the review's simpler way): next release |
| G-C2 "released" for a sequenced note; a stolen tail's counter | noted for the owner's D1 (to-do); no counter added this release | |
| X-C1 tidiness | the RETURN_MARGIN comments now say FASCIA; one kept-half helper: deferred | |
