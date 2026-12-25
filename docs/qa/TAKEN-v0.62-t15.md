# 0.62-t15: the release review's items (REVIEW-v0.62-t15 on `qa/v0.62-t15`), decided 2026-12-24

| item | decision | why, and where |
|---|---|---|
| B1 LIGHT on every SILT and FASCIA 2 note | **taken** | the test put right, not switched off: the voices' end marked once a frame, and the rule asks whether a full note would fit (8e91bc22; `TAKEN-stability.md`, report 70). One correction: 0.62-t13 as released has the fault in FASCIA 2 too. Said in t14's post. The lost notes are counted again |
| B2 the chorus's and the delay's silence judged on `out`: before or after their own volume? | **answered for the chorus; the delay open** | chorus: its `out` is the same to nine places with its VOL at 0 and up (runner, 60 blocks from a burst), so it is taken before VOL and a tail behind VOL 0 is not mistaken for silence. The delay's line had not come round in 60 blocks, so that probe says nothing of it |
| B3 an effect's cost record has no ceiling | **taken** | 160,000, twice the reverb's cost in the runner: `fxrest.COST_MOST`. The reverb's time after RESUME_SW: open, with B2 |
| B3, a silent track's send holds the effect's cost | **deferred** | holding it is the safe side; a track's send counted only while the track sounds is a change to weigh with budget stage 2 |
| B4 the guard on [TRK] drops any write | **taken** | it asks for a knob turned in the last 100 ms, so a MIDI write passes. `ctrlall` runs both ways and has a control (the guard switched off). Two different RIFT machines: not run |
| B4, values already moved | **noted** | the post says how to repair a track |
| B5 nine pairs in PARK's sum | **taken** | F132 |
| B6, B7 FASCIA 2's feedback and hits that differ | **deferred** | to the feedback's rework, which waits for the owner's ears. LIGHT was not the cause of hits that differ: it was on for every note |
| C1 WATR's range | **noted** | said in the post |
| C2 `cfframe` leaves the gate if its script is missing | **taken** | |
| C3, C4 | nothing asked | |
