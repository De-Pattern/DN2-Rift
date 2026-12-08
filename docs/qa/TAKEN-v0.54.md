# TAKEN v0.54

## From the owner and the feedback (2026-12-08)

| item | decision | how / why |
|---|---|---|
| The 2026-12-08 fade report: JUNCTION HAT and CYMBAL glitch and skip; the owner: "serious optimization ... like an official elektron fw machine" | taken | measured per type in run-mode steps a block: HAT 54k strike / 36k ringing, CYMBAL 61k / 43k (KICK 32k / 16k); over half of it the network's edges, every sample. `junction.live.HALF`: HAT's and CYMBAL's network on every other sample (twice the rotation step, losses squared, the junction's transfer 1 - (1 - tr)^2, the injection doubled), the samples between a four-point half-band (9/16, -1/16), one step late. The owner chose it from the renders (HAT nearly identical: same band levels, difference 23 dB down; CYMBAL the same tone, a different shimmer). HALF False is v0.53's model. The DSP equals its model bit for bit (run mode, every type, CYMBAL's plunk, SNARE's wires, CLAP's hands) |
| The owner: JUNCTION loads with QUAL ECO, every type; NORM by hand | taken | `machines.OPT_DEFAULTS` QUAL 1, `names.defaults` 95. Saved sounds keep their QUAL. With HALF, at default: HAT 20.4k steps a block (v0.53 35.8k), CYMBAL 19.0k (42.9k), KICK 15.2k (16.4k); strikes HAT 35k (54k), CYMBAL 35k (61k) |
| The DSP upload's room | taken, and a warning | HALF took the DSP image 43 bytes past the 1 MiB upload buffer. Back under with no change to any sound: net emitted once, the type index kept for the layers' tests (a dead load removed), the guard's cost-word address computed once, CLICKLESS's loops at two a pass. 27 bytes left: v0.55 must free room before it adds code (candidates: the other unrolled loops that run only on rare blocks; FASCIA's tables over the link) |
| HALF's DC blocker | taken | the pole kept as it is (25 Hz becomes 50 Hz at the half rate: nothing in a hat or cymbal is there), which saved room |
