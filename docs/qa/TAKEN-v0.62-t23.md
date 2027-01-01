# 0.62-t23: what was taken

| item | decision | how |
|---|---|---|
| CONTOUR clicks while SIZE or CENTRE is modulated (a tester, 2026-12-31) | **fixed**, `contour.live.GLIDE` | the knobs came whole and jumped at each block's edge; a moving one keeps the frame word's fraction and runs in a line over the block (SIZX SIZY CNTX CNTY ROT WARP MORPH FOLD FM LEV DRFT). A panel that stands: bit for bit as before. 288 instructions a block standing still, 1,672 while one moves (7,418 before) |
| STRATA's SCAN steps under a slow modulation (the same tester) | **fixed**, `strata.live.FINE` | the fraction kept, SCAN between the whole knobs of its 0..120 record; the other knobs but TUNE (stock's word already), SEED, SPRD too. A panel that stands: as before |
| SPALL: the same reading; its two filters stepped under an LFO | **fixed**, `spall.live.FINE` | as STRATA's; TUNE, DENS, CLMP and MEM as they were |
| the same on JUNCTION, SILT, FASCIA, ORGAN, LIGATURE | **measured 2027-01-01, no change** but FASCIA (open) and LIGATURE (not in the build) | JUNCTION reads its knobs at the strike only; ORGAN's and SILT's models, each knob swept slowly in whole steps: block edges at most 0.1 dB over the inside (one sound each; clicks, not steps in pitch or level) |
| DN2 mk2's guard at the send effects' inputs (b7e0f4fb), the auditor's F174 | **taken** in the auditor's form (trial CE), `waverider.fxrest.IN_GUARD` | it did not fit as written; a finite 3e38 is stopped too. Scene `fxrest`: three new rows, stock's calls broken to the end as control |
| REVIEW-v0.62-t22 B1b: a take saved from FLEX plays 12 to 16 dB under the track | **fixed**, `link.c KEEP_LEVEL`, `sampler.program.kept_level` | no frame is changed (the slot shares the playing buffer's): the slot's entry says whose frames they are, and the voice plays them as it plays the buffer. Not on SMEAR, the previews or a library copy; slots saved before stay as they are |
| DN2 mk2, 2026-12-31 17:45: a slice edit wrote the pool image's header alone, its sum of the directory in RAM | **fixed**, `link.c edits_poll` | the same line stood in ours: after a directory write the +Drive refused, a slice edit left a header that does not match the page, and the next power-on takes the pool as empty. Now the page goes with it |
| the same: an entry of a take whose save failed goes to the +Drive with the next directory write | **deferred** | ours drops it on NO at TAKE NOT SAVED; left is a power-off while that question stands and something else writes the page |
| the same: PARK's sum (a fine value of one slot can leave it standing) | **deferred**, to be checked with the auditor | the next change of any setting wakes the voice; 16 words of L2 needed |

## The release review (`qa/v0.62-t23`, 666b60fe), 2027-01-01

| item | decision | how |
|---|---|---|
| **B1** a take saved from FLEX: its copy into RECORDED refused (the format read as the whole word, KEEP_LEVEL's bits in it) | **confirmed, fixed** | `link.c` reads the format's byte, in the copy and in `smp_lib_slot_of` (a library sample sliced on the unit); scenario `recstore` now saves as FLEX does |
| B2 STRATA's LEV, CONTOUR's FDBK still step under a fast LFO | LEV **fixed in 0.62-t24** (`strata.live.LEV_LINE`: 11.3 -> 0.9 at 6.7 Hz); FDBK left: a loop's gain, for the ear | |
| B2 "a knob that stands has no fraction" | **taken as a correction** | true of whole words; a slide or LFO that rests on a fraction now plays that fraction |
| C1 every fine-read knob with a fraction on the DSP | **taken** | unit tests on CONTOUR (fifteen knobs) and STRATA, random panels; they agree bit for bit. SPRD is whole on both sides (its record is 0..120); the comment gave the wrong reason |
| C2 the guard at the effects: room left (fxrest 18 bytes, park 22), cost outside the effect's clock, no count, three more cases | **noted**; the cases **in 0.62-t24** | scene `fxrest`: one input alone, every block, and while the three rest: all pass |
| C3 two narrow holes of the take's mark | **fixed** | `rt_last_main`; the mark goes with the handover (`rt_hand_main`). Byte 14's bits 1 and 2 to be named to DN2 mk2 |
| C4 a named release for the unsaved take's entry | **taken: 0.62-t24**, with DN2 mk2's F101 part | |
| does the budget price a moving CONTOUR voice | **yes, by reading** | `guard.around` expects a slot's own last measured cost x 1.25, no fixed price: the glide's 1,400 cycles or so count from the next block on; the first is inside the margin of a voice of 6,000 or more |
| LEV on a line in every engine | **deferred**, with B2 | |
