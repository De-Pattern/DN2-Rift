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

## From which FDBK a held note no longer dies away (2026-12-25, the 0.62-t16 review's B6; the model, HAMMER, DEC 64)

The lowest FDBK tried (2, 4, 6, 8, 10, 12, 16, 24, 32) from which the note is as loud at 3.8 s as at 1.8 s:

| body | note 33 | note 45 | note 69 |
|---|---|---|---|
| BAR | 10 | 2 | 2 |
| TINE | 6 | 2 | 2 |
| STRING | 32 | 6 | 4 |
| TUBE | 24 | 6 | 4 |
| MODAL | 10 | 6 | 2 |
| COUPLED | 8 | 4 | 2 |

- Below it the note dies more slowly than with FDBK 0; above it, it holds until it is let go. Let go, it ends (more than 200 dB down two seconds later), at every FDBK tried up to 127.
- So Q-R-43 (a), "FDBK above about 14 sustains for ever", is still so while a note is held, and from lower on. It follows from the loop the owner approved; the knob's lower
  end is asked of the owner. `out/fdbk2.py` of the session is the measurement: `live.Voice`, level over 0.1 s.
