# v0.39 HOLD: the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.39.md` on `qa/v0.39` (`bab5722`, `rc/v0.39` at `4d11ba4`; items H-A1, H-B1 ... H-B3,
H-C1 ... H-C6, H-P1, S-B1 ... S-B4, S-C1 ... S-C4). The owner then folded v0.40's finished work into this release
(2026-11-30: the deep review's bit-exact hoists and the start-up animation's removal); the review was fired again
for that diff. Every item was judged in the build session and taken by hand.

| item | verdict | why / where |
|---|---|---|
| **H-A1** a debt from power-on's case 6 cleared by a switch in the same power-on | **taken** | `pl_boot`: with a list owed, no switch and no adoption at power-on (T-B1's rule); the poll writes it, then NOT SWITCHED: RELOAD. `pools` 10k (the OS on 9, case 7), its control 10j. |
| **H-B1** the manual promises more than HOLD does | **taken** | The manual and the notes: mostly BEND; a loop held under the limit (XMOD TRADE) still rings until the next note. The release rule for such loops: **deferred** (v0.40; a sound change, measured first). |
| **H-B2** the bound walks the modes a second time | **taken** | One walk: the largest \|y\| or \|d\| as bits (an integer max), then the bound or the fault test on it. Bit-exact to the model and `live.py` (the runner's `fascia` part, `test_fascia_program`). |
| **H-B3** a list never taken holds every LOAD | **deferred** (v0.40) | A way on after the eighth refusal (a question) needs its own word and case. The safe direction until then. |
| **H-C1** `sat` for the rest of the note | **deferred** (v0.40) | With H-B1's release rule. |
| **H-C2** the runner's part | **taken in part** | It asserts the patch was bounded. The fade's end on the assembled code, the short-note case and a negative control: v0.40. |
| **H-C3** the fill's `owe()` has no case | **deferred** (v0.40) | |
| **H-C4** rows owed | **noted** | T-B2's SAMPLE-page mark, T-B3's three other power-on ways, T-C3 through the keys, M-B2, Y-C2: v0.40. T-C5's floor: no longer pressing (31 KB of room after the animation's removal). N-B3, S-B3 (voices with no end): v0.40, with the note-off FASCIA now reads. |
| **H-C5** room | **taken** | The owner's cut of the start-up animation: +31,096 bytes. |
| **H-C6** the charter not in the build tree | **noted** | It lives on `main` and `qa/*`; the build session reads it there. |
| **H-P1** two handles | **taken** | |
| **S-B1 ... S-B4, S-C1 ... S-C4** SPALL | **deferred** (owner's ear) | Sound changes: the keyboard on the init patch, its level, DENS as a level, the ring cut by a new note, DC, TUNE's steps, velocity. |

## The deep review (2026-11-30)

| item | verdict | why / where |
|---|---|---|
| OPT-01, 08, 09 CONTOUR | **taken** | A tree of three tests for the surface; the feedback product once; no drift sine at DRFT 0. Bit-exact (`live.py`'s `dr` 0.0 at DRFT 0, a signed zero only). |
| OPT-04 SILT pulse | **taken** | 1 / n and the scale once a block. |
| OPT-06, 07 LIGATURE | **taken** | DUST's coefficients once a block with A unconnected; CDIV's 1 / -n once a block. |
| OPT-17 the code generator | **measured, v0.40** | Its safe first pass (a load of a word the register already holds left out) removes 74 of FASCIA's 32,600 instructions: about 0.2 %. Scratch loads cost what a register move does on this DSP, so the savings are in maths, not loads. |
| OPT-16 FASCIA coefficient cache | **v0.40** | Two of the six heavy functions a mode can be cached (the ratio's exp2, the tilt's); the voice's state has 21 words free, so it needs its own memory. |
| OPT-11 packed sample reader, OPT-15 LIGATURE wiring cache | **v0.40** | Measured first. |
| OPT-02, 03 SMEAR | **v0.40** | Checked against which SMEAR paths run (the VOC reader is off). |
| OPT-05, 12 PLATEAU | **declined** | PLATEAU is off the DSP since v0.21. |
| OPT-18 the maths routines | **declined** | A precision change: a sound change. |

## The addendum (section 8: `4d11ba4..5b94816`)

| item | verdict | why / where |
|---|---|---|
| **D-B1** the unit starts as stock and nothing says so | **taken** | The manual's entry and the announcement: not a failed flash; the version at the top of the +DRIVE browser. |
| **D-C1** a project with no list never adopts after the owed write | **taken** | `write_owner`: once written, a held project whose list is not valid adopts the pool, as case 8 did. |
| **D-C2** 10k's control | **noted** | 10k's facts tell the two apart (the owner stays 7 and the change is in 7's list; before the mend the owner was 9 and the change in no list); a separate failing run is deferred to v0.40 with H-C2's controls. |
| **D-C3** two hoists charge blocks that do not use them | **taken** | SILT's pulse constants only when `p_i < p_n` at the block's start; LIGATURE's `-n`, `1 / -n` only at RATIO <= 0. Bit-exact (`test_silt_program`, `test_ligature_program`). |
| **D-C4** left behind by the one walk | **taken in part** | The dead else-branch out; `bad_body` is no longer emitted (no caller). The walk's cost in `live.py`'s `cost` and a NaN case in a sounding voice: v0.40. |
| **D-P1** handles on `main` | **noted** | They leave `main` when v0.39 is published (the publish merges `archive/v45`). |

## Found in the build session

- `test_fascia_live`'s slow LFO sweeps (not in the gate's unit step: `-m not slow`): BEND on the bowed base gives the same render as v0.38 to the bit (click score 3.89); its bar is the worst static setting's, and BEND 127 alone no longer cuts with a click (5.62 in v0.38), so the bar fell to 3.31. FORM on the bell base fails in v0.38 as well. Both are marked as known (xfail) and go to v0.40's look at LFO-swept clicks.
