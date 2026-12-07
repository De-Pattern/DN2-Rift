# v0.52: the review's items, and the earlier reviews' deferrals taken up

| item | decision | how / why |
|---|---|---|
| v0.51 X-B1: fact 13's control | taken | `smp_place_skip` bit 2 (set by the gate only) counts other projects' lists as v0.38..v0.49 did; fact 13 now also requires that rule to see the other list's take (room 512 bytes where the new rule has 32.9 MB) |
| v0.50 2K-B4: the trace of `rectrig.c`'s save | taken (trace) | FLEX and REC-trig takes are RAM only, in the DSP's buffer directory (SM.BUF_DIR), never in the pool's directory and never on the +Drive until FUNC + YES saves one into a pool slot below REC_FIRST, which is then an ordinary recording with a LIBID. The slots from REC_FIRST up are the recorder's own; `smp_area_leave` gives them id 0, so they stay as they are and play only while their sum checks. A load and a power-on keep them alike. The manual's line on buffers: a take not saved with FUNC + YES is gone at power-off |
| v0.50 2K-B3 / v0.51: TAKES COMING BACK on the sample pages | taken | the recorder's NO ROOM says TAKES BACK while takes come back |
| RIFT-S-1 (the owner, 2026-12-06) | taken | the slice keys in order when the keyboard is folded in C chromatic (`slc_keynotes`; slicefine 8, 8b, 8c); stock's hidden SLICES trig mode stays hidden (docs/slices-trigmode.md) |
| v0.50 D-B1.1, v0.51 X-B1 "0 at K2 SAFE" | taken | dcrush: a 0.5 P tail beside 0.29 P (ends 320,685 against 291,668 + 41,666), KILLS 0 at K2 SAFE checked |
| v0.50 X-C2 sstress 0.8 P | taken | 0.70 P (measured 0.645), under the deadline's 0.75 |
| (found here) the gate's reuse missed a step's own script | taken | the tracer starts after the interpreter opened its script, so `sharc_waverider_m5.py` was never an input of a SHARC part: a check added to the runner was "reused" without running, whenever the DSP image a part reads was unchanged. Every .py/.json a step's commands name is now hashed into its record; a key marker retires the old records. Earlier releases: a reused part had passed on a byte-identical DSP image, so no build cleared on an untested image; but a check new in that release's runner could have gone unrun |
| v0.50 X-B1: HARD's two formulas | taken | dcrush reads the guard's HARD, LIMIT and TAIL words after every case: HARD is max(LIMIT, P - TAIL - P/16) with a tail (0.29 P, 0.50 P) and max(LIMIT, P - P/4) with none, never under LIMIT |
