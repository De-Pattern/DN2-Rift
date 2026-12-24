# 0.62-t14: the release review's items (REVIEW-v0.62-t14 on `qa/v0.62-t14`), decided 2026-12-23

| item | decision | why, and where |
|---|---|---|
| B1 PARK OFF does nothing until the settings arrive | **taken** | the DSP parks only where the SETS words have come and the fourth says 1 (on): `gen_park_asm.py`, `link.c`. `park`: OFF, no SETS, and on as the control |
| B2 a released tail passing through silence is parked and lost | **taken** | a second of silence (1,500 blocks), not 5.3 ms: `dsp.PARK_BLOCKS`. A tail silent for longer than a second and swelling again is still lost: said in the post |
| B3 a write's reply is dropped after 250 ms and the page writes twice | **taken** | a writing request's reply waits 2.9 s, under the page's 3 s: `link.c` `EX_WAIT_WRITE_MS` |
| B4 the export's own task is in no gate step | **taken** | step `exsoak`: six runs through stock's USB path, the old link its control (60 requests taken with the lock held, against 1) |
| B5 `stock` compares FM TONE in silence | **taken in the `stock` part** | the master tuning is in its frames, and a check that FM TONE is heard there. In every scene's `base_frame`: with t15's runner repairs, one move at a time |
| B6 does parking move stock's TAIL | **answered in the runner** | `scripts/park_tail.py`: sixteen silent FM TONE voices, stock's part after our voices 296,869 weighted cycles unparked and parked; the part before 325,543 and 23,394. Instructions and memory by the runner's weights, not a unit's clock: the owner's FUNC photo with PARK on and off stays asked, but nothing waits on it |
| C1 `docs/sampler.md` describes repairs not built | **taken** | |
| C2 scenes moved with their rules | **noted** | |
| C3 a scoreboard row with FM chords coming and going | **deferred to t15** | with the other two new patterns |
| C4 JUNCTION's strike to its first check | **noted**, its argument stands | |
| C5 the third settings row cannot be seen | **taken** | "1/3" at the title's right |
| C6 READ answers 3 when a library write lands meanwhile | **taken** | read again, four times at most; 3 is the card's own again (`lib.c`) |
| C7 the version's fit | **checked** | the emulator's screen: it fits, the row count beside it |
| C8 `jorgan` under HALF_CREDIT | **run** on t14's earlier tree, passed; again on this one | |
| C9 a hot mix is clipped on click blocks | **noted** | `metro` has a mix at 0.98 and passes; the clip is stock's own ceiling, for the click's few blocks. A tester's ear decides |
| C10 the click passes neither MSTR DRIVE nor the master stage | **taken** as a line in the post | |
| C11 where the USB main stream is taken | **deferred** | not established; the post says it is not known |

# The auditor's report 67 (data at `dbdb6625`), 2026-12-23

**A cut voice with fifteen RIFT tracks behind it: the walk ends 24,682 to 32,795 cycles after the jump; the reserve was 20,833.** **Taken, before the gate.** With the fifteen sounding
instead of at rest it is the same (CONTOUR 25,004, ORGAN 25,272, STRATA 29,352, SILT 32,699, KICK 28,133): after a deadline a slot is only passed. So the walk's remaining time is known:
under 1,000 cycles a slot still to pass, about 385 a RIFT slot after the last. `guard.HARD_BEHIND`: the deadline stands 1,000 cycles earlier for each slot still behind;
`HARD_MARGIN2`: P/128 more. The first slot keeps 41,041 (0.62-t13's flat reserve: 41,667; the worst measured, with the gap before the check: 37,146), the last 26,041.
`dlall` has rows with fifteen behind.

Its price: 8 of 48 and 21 of 72 notes lost, 6 and 17 before it (0.62-t13: 12 and 28). Those figures counted all sixteen slots; the gated source counts RIFT's alone (2648d473; `jhatk`'s HAT beside stock tracks at entry 200,000 never started otherwise), measured: 7 of 48 and 19 of 72.

`dtail`'s HAT misses its third block at K 4.5 and plays on, on every tree since the scene moved to that load, before F122 too: `drel`'s rule (one missed turn a hit, two blocks at most) is its rule now.

| DN2 mk2's audit F70 (2026-12-24): a parked voice does not see its settings | **taken; the first gate run of t14 (2648d473) is given up for it** | confirmed here first: `park` with slot 26 moved while parked, and just before, failed on 2648d473 (the next note glides from the old value). Now a voice parks only when its page (slots 25..65) has stood still for 192 blocks, and a parked one is woken on the block its page moves (`dsp.PARK_STILL`, `gen_park_asm.py`): the next note is the unparked one's within 1e-7. A track whose page always moves (an LFO on it) is not parked. It broke the owner's first condition for parking, so t14 does not ship without it |
