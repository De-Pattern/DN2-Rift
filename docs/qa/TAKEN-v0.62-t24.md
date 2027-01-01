# 0.62-t24: what was taken

| item | decision | how |
|---|---|---|
| ORGAN's tables in L2 (the owner's yes, 2026-12-31) | **on**, `organ.machines.PIPES_L2` | `docs/organ-l2.md`; the way back is `DNFW_ORGAN_L2=0`, and `archive/before-organ-l2` |
| STRATA's LEV steps under a fast LFO | **fixed**, `strata.live.LEV_LINE` | a line over the block; a standing LEV bit for bit as before; about 140 instructions a voice a block while it moves (the review's reading). A note struck over one still sounding takes its level at once, as before |
| DN2 mk2 (F91's residue, F101): a take whose save failed named on the +Drive by the next directory write | **fixed**, `link.c smp_pl_drop_unsaved`, `pools.c page_sum` | known by its slot and its frames' place, so sliced or trimmed it is still that take; scenarios `notcopied` and `pools` (section 18), with controls |
| REVIEW-v0.62-t23 C2: bad words in one effect alone, in every block, while resting | **done**, scene `fxrest` | all three pass |
| DN2 mk2: PARK's F73 sum, the auditor's F175 | **taken for 0.62-t25** | one setting of a parked FM TONE voice moved by half a knob step can be missed (29 % of pages) and the next note start from the old value; trial CF, 2 bytes, no new word. Not in t24: a DSP change runs every part again |
| DN2 mk2: a live-take comparison fails by the clock | **not ours** | RIFT has no such test |

## The review of 0.62-t24 (`qa/v0.62-t24`, 0760f946; advisory)

Nothing graded A or B.

| item | decision | how |
|---|---|---|
| C1 `fascia.asm` has 3,542 bytes before the build stops | **taken** as a note, `docs/organ-l2.md`; where it grows next is for 0.62-t25 | the build refuses by itself |
| C2 the copy costs every project about 690 cycles a block | **written down**; a cheaper copy **deferred to 0.62-t25** | a DSP change, every part again, for a thousandth of the frame |
| C2 the gain is assumed until a unit's photo | **agreed** | the owner's test 13 of 0.62-t23 (SILT and a sample on the FUNC line) |
| C3 the list of unsaved takes gives up its oldest though places are free | **fixed**, `link.c uns_add` | a free place first, then the oldest by time; scenario `notcopied`: eight good saves after a lost take, and nine lost ones |
| C4 the LEV line's cost; the doc's clause | **written down** | above, and `docs/organ-l2.md` |
| C5 the asserts, "three" words, `orgl2` with the switch off | **taken** | the way back passes the gate's scene now |
| C5 only the first byte of an emptied name is zeroed | **declined** | both sums are of the same bytes; nothing reads past the zero |
| JUNCTION's organ voice under `orgl2`'s restart; a failed take while another's copy into RECORDED waits | **deferred** | the same table words and the same control words as ORGAN's; `rs_poll` reads the slot's own entry |
| Part 2, S1 SILT's level moves 33 dB over MAT and GEST; MORPH ends in silence | **deferred**, the owner's ear | TREMO on FIBER is in the known issues; a make-up table changes every saved SILT sound, and SILT 2 waits beside it |
| S2 a SILT voice renders on for 2 to 10 s under a closed AMP envelope | **taken for 0.62-t25, to be read first** | can the walk see stock's AMP envelope or the freed voice; if so every engine with a tail can rest there |
| S3 a trig 11 ms late after another material; FLUID's melt | **deferred to 0.62-t25**, the manual | by design (F147, F152) |
| S4 four knobs inaudible on the init patch | **declined** | not inert; they sound on other gestures and modes |
| The auditor's report 100: twelve ORGAN on the memory clock, 8 of 12 before the copy, 12 of 12 after | **noted** | confirms the change; CONTOUR's moving panel cuts no block |
| The auditor's F176: a chunk word at its last value makes an unfinished copy whole | **the doc corrected, the code left** | no source known, heals in 163 ms, nothing outside the room is touched; a count would cost room LIGATURE needs |
