# 0.62-t21: what was taken

| item | decision | how |
|---|---|---|
| STRATA FIELD (the owner, 2026-12-30) | **in**, `strata.machines.FIELD` (`DNFW_FIELD=0` leaves it out) | docs/strata-field.md; scene `stfield`, its row and mark in the gate's `machines` step |
| F166 (audit report 92) | **taken**, trial BV by hand with its two corrections | `sampler.program.SLOW_NEXT`; `smpfull`: the frame filling to 235,000 and 245,000 under a note, bit for bit a calm frame; control 270,000 |
| F167 (audit report 92) | **taken**, another way than described | OFF's margin before HARD is what SAFE asks for the same block, so OFF is never the stricter; `smpfull` on OFF (the first port stored it after the setting's mask: F172, below) |
| REVIEW-v0.62-t20 C2 (a lower bound on `read_block`'s count) | **taken** | a rate under 0 goes sample by sample, in `read_block` and `stretch_block` |
| REVIEW-v0.62-t20 B5 (F166 with a count) | **deferred** | the full patterns (8 + 8, 12 tracks, mixed) lose 0 notes on 0.62-t20 and on this; a count would read 0 there |
| F168 (FELT's offset under a loud bright note) | **waits** for the owner's ear (0.62-t20's test 2) | |
| F171, FIELD's floor (audit report 94) | **taken** | `st_frame`'s `field=`, `LSOAK_FIELD`; `FLOOR_FIELD` 36,000 |

## The release review and the auditor's note on `f275f3ef` (2026-12-30, before the gate)

| item | decision | how |
|---|---|---|
| B1 = the auditor's F172 (OFF had no margin before HARD for a sample) | **taken** | the asking is stored before the mask (`guard.around`); a unit test on SAFE, LOOSE and OFF; `smpfull`: the no-room control on OFF, and reverse play struck over itself on OFF at four ENTRYs up to 258,500 |
| B2 = the auditor's F170 (a click where the choice changes under a note) | **taken**, trial CA's idea without a new word | `es` = 2 on every partial at that block: at most a quarter of the way a block until arrived; `stfield` and `strata_field_check mid` bit for bit; a unit test holds the step to 0.26 of the note's level |
| B3 (EROD up, FLOW at 0: quieter, and the first event after 5.7 s) | **deferred** to the owner's ear | said in the announcement and the test line: turn EROD and FLOW up |
| B4 (a knob makes the next sample block slow, asked 12,000) | **taken as a scene** | `smpfull`: PLAY turned to REV under the note at two tight ENTRYs, SAFE and OFF, held to P - TAIL |
| B5 (no FIELD event on the assembled code) | **taken** | `stfield`: 160 blocks with events and answers, counted in the model |
| B5 (a gated 8 + 8 with FIELD) | **declined** | `lsoak` is no gate step for any machine; run by hand before each gate that touches FIELD |
| C1 (the machines that once kept the mark; clear's slot 64; stock's picture) | **taken** | `emu_field_row.py --keepers` (SPALL, CHORUS, MIDI, REPITCH) in the gate; `--copy` holds slot 64 after a clear; `logos`: row 23 under STRATA's logo, type 31 for "no machine of ours" |
| C1 (a control with stock's type sites; pool and +Drive loads; RELOAD; an older RIFT) | **deferred** | wanted; the converter carries the word (`emu_field_mark.py`) |
| C2 (one number in one place; docstrings) | **taken** | `WR_STR_TYPE`, `FIELD_SLOT`, an assert on the slot looked up |
| What can never be seen (which STRATA a track is) | **declined** | as FELT's: MACHINE SEL's cursor says |

Report 96 (the auditor's, 23:58): F172's cure here is its trial CC, written on its early note, but for SMEAR: with GUARD OFF SMEAR's margin is the strike floor (30,000, as in 0.62-t20), not
its glue; the glue's store waits. Its measured worst unpredicted block (TUNE to its top under a ringing note: 14,908 inside the line) answers the review's B4. Q2: F170 is taken (above); F135 and
F144 stay open.
