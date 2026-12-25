# FASCIA 2's late feedback, measured (2026-12-25, `wip/f2-feedback`)

The owner's limit for the sound approved on 2026-12-24: no dearer than today's feedback. Runner step `rprof`, the unit's cost model, a block less an idle
frame, every colour up (FDBK 60); "today" is 0.62-t15's engine on the same panels.

The owner chose three tube tones (`LATE_N = 3`, 1 / 2.9 / 1.2) on 2026-12-25; five stay behind the switch.

| body | ringing, today | ringing, three (five) | strike, today | strike, three (five) |
|---|---|---|---|---|
| BAR | 19,544 | 17,507 (17,939) | 27,668 | 26,344 (27,233) |
| TINE | 17,181 | 15,298 (15,762) | 23,001 | 21,807 (22,697) |
| STRING | 18,643 | 17,528 (17,961) | 23,918 | 23,428 (24,330) |
| TUBE | 16,020 | 15,501 (15,983) | 21,206 | 21,285 (22,186) |
| COUPLED | 24,570 | 20,684 (21,050) | 35,921 | 32,702 (33,592) |
| MODAL, no colour | 9,022 | 8,188 | 20,630 | 19,407 |
| STRING, no colour | 6,169 | 6,243 | 13,246 | 13,314 |

- Dearer with three: a TUBE's strike with FDBK (0.4 %; with five 4.6 %, a STRING's 1.7 %) and a plain STRING (1.2 % ringing). Everything else is cheaper.
- Where it came from: the mode kernels at 3 and 5 instructions a sample (5 and 8), the tube and its delay in the voice's own slot (L2, never carried), and no
  sample-by-sample loop on a struck note. The kernels keep the sums' order: the notes without FDBK are the same bits.
- Bit for bit with the model: `fascia2` in the runner; the DSL tests on six bodies, FDBK turned in a note. FDBK is live: up from 0 the tube is built, silent.
- With three tones the approved note (MODAL, note 45, FDBK 110) settles a little differently from five; the owner heard both and chose three.
- The guard's floors are as they were (all above these figures). The model's old loop stays behind `live.LATE = False`.
