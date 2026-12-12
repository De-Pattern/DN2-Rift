# REVIEW-v0.57: taken, deferred, declined

The release review (`qa/v0.57`, f27b49e, by reading only) against `rc/v0.57` at 419394f. Decided 2026-12-11 22:40 ET.

| item | decision | why / where |
|---|---|---|
| W-B1 `WIPE n` fed by a word nothing of RIFT's writes | **taken**: the sanitizer's and the plate's `bad()` add one to `BLOWN_COUNT`; runner `sanitize` requires one count a wiped slot, `mverb`'s NaN case requires the count to move | the soak's "nothing wiped" check now has a working counter behind it |
| G-B1 a voice left out under BUDGET is never measured again until its next note | **declined as proposed (unsafe), kept as a known limit**: easing WHOLE (`guard.EASE_WHOLE`) was built and run: in f23 (STRATA, entry 150k then 250k) the eased WHOLE let the heavy voice run and our part ended at 489,469, past P - TAIL (473,334); without it, 375,897. So a held voice whose cost rose and does not fit stays out until the frame has room for its last WHOLE or its next note. A safe re-measure (a bounded ease, at most the 1.25 headroom) goes with stage 2 | the overrun is the unit risk; out is the safe side |
| G-B2 the chop band survives BUDGET (kept window WHOLE, outside it WHOLE x 1.25) | **taken**: under BUDGET the kept window asks the same WHOLE x 1.25 (one threshold, no band) | |
| S-B1 the FUNC lines are longer than the page has ever drawn | **taken**: short words (`TRK LIM LO`, `ENT WST DRP`, `DEAD WIPE TAIL`), counters shown to 999: 25 characters at most; the settings gate step now draws the longest forms | |
| T-B1 BUDGET on with f23 on two machines; f23 passes a silent voice; jorgan's `or kills` | **taken**: f23 adds STRATA and ORGAN and requires the voice heard at the lowest entry; jorgan without `or kills`. Its negative control (HARD poked to LIMIT must duck) **deferred**: jorgan with BUDGET off (v0.56's guard) is that control, run by hand in this release (out 32 blocks at K 2) | |
| G-C1 LOOSE no longer differs from SAFE on a sounding voice | **taken**: LOOSE asks WHOLE as it is, SAFE asks WHOLE x 1.25 | the page's LOOSE text stays true: more voices, less margin |
| M-C1 the plate's 64 threshold assumed | **deferred**: an honest plate output past 64 (+36 dBFS) is not reachable from sends of 16 tracks at full scale through a reverb with decay under 1; the scene with hot sends goes with the next release's scenes | |
| K-C1 memmap records not tied to their pass; skipped step silent; no negative control | **deferred** to after v0.57 (tooling, with the auditor's F8/F15 rework) | |
| X-C1 a sample voice whose own state is not finite | **answered**: the slot is zeroed each block until the track's next note re-reads the sample from its start (the voice's state is positions and gains, set at the note); a NaN in a float32 pool entry would recur at the same point. Noted in finite.md's next revision | |
