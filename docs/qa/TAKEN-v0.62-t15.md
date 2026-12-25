# 0.62-t15: the release review's items (REVIEW-v0.62-t15 on `qa/v0.62-t15`), decided 2026-12-24

| item | decision | why, and where |
|---|---|---|
| B1 LIGHT on every SILT and FASCIA 2 note | **taken** | the test put right, not switched off: the voices' end marked once a frame, and the rule asks whether a full note would fit (8e91bc22; `TAKEN-stability.md`, report 70). One correction: 0.62-t13 as released has the fault in FASCIA 2 too. Said in t14's post. The lost notes are counted again |
| B2 the chorus's and the delay's silence judged on `out`: before or after their own volume? | **answered: before, both (the delay: below)** | chorus: its `out` is the same to nine places with its VOL at 0 and up (runner, 60 blocks from a burst), so it is taken before VOL and a tail behind VOL 0 is not mistaken for silence. |
| B3 an effect's cost record has no ceiling | **taken** | 160,000, twice the reverb's cost in the runner: `fxrest.COST_MOST`. The reverb's time after RESUME_SW: open, with B2 |
| B3, a silent track's send holds the effect's cost | **deferred** | holding it is the safe side; a track's send counted only while the track sounds is a change to weigh with budget stage 2 |
| B4 the guard on [TRK] drops any write | **taken** | it asks for a knob turned in the last 100 ms, so a MIDI write passes. `ctrlall` runs both ways and has a control (the guard switched off). Two different RIFT machines: not run |
| B4, values already moved | **noted** | the post says how to repair a track |
| B5 nine pairs in PARK's sum | **taken** | F132 |
| B6, B7 FASCIA 2's feedback and hits that differ | **deferred** | to the feedback's rework, which waits for the owner's ears. LIGHT was not the cause of hits that differ: it was on for every note |
| C1 WATR's range | **noted** | said in the post |
| C2 `cfframe` leaves the gate if its script is missing | **taken** | |
| C3, C4 | nothing asked | |

## Its third part (the five commits after it, 5089bf00), decided 2026-12-24

| item | decision | why, and where |
|---|---|---|
| B8 LIGHT gives a dead slot credit, and each note of a chord is judged alone | **taken** | `guard.if_crowded`: a slot's cost counts only if it ran in the last frame (AT); what this frame's notes add is kept (LIGHT_ADD) and counted; SILT's ensemble modes ask for their own 42,000. FASCIA 2's 20,000 now has its source. Scene `lights`: eight SILT notes on one block, room for three: the first three full. Unit tests: a slot that did not run, this frame's notes, the last frame's |
| B9 CLAP refused where HAT is let in | **taken, and the review was right** | not the scene: the guard's table. CLAP stood at 91,000 (98,000 with its layer) from before the drums were made lighter; the dearest strike measured is 68,243 (72,902). Now 76,000 and 82,000; SNARE 72,000 and 78,000. `dlall` asks every engine with 70,000 again. New gate part `jstrike` holds the table to the strikes, both ways |
| C5 the click bound loosened for every engine | **taken** | FASCIA 2's alone. Its control is on record: t14's gate, the halving fade, 10 of the 17 failures. A render for the owner: after the gate is asked for |
| C6 `check_widths` | **taken in part** | an object without boundaries fails; a control inside (a piece of 8e91bc22's `park.json`). Types compared, not only lengths: deferred |
| C7 two RIFT machines, a MIDI write | deferred | |
| C8 a control inside `lights` | deferred | run once by hand: every note LIGHT, the scene fails |
| C9 the scoreboard's row is the best case | **taken** | counted again with the effects running; both in the post |
| B11 CREATE FOLDER that makes none says nothing | **taken for 0.62-t16** | the browser's title says FOLDER NOT MADE for two seconds |
| C10 is our own naming screen ever shown | **taken for 0.62-t16**: `sn_ours` counts it | not on the FUNC line yet: read in the emulator first |
| C11 a '/' or a first space in a name typed on the unit | **taken for 0.62-t16** (`name_done`: '-' for '/', in a folder's name; leading spaces off) | `test/test_naming.py` |
| C12 the default name before the library is read | declined | it cannot happen: the library is read in the same pass that first finds the DSP and its pool (`link.c`, `smp_booted = 2`), before any take can be made; an unreadable +Drive holds no file to clash with |
| B2 (first part), the delay | **answered** | its `out` is the same with its VOL at 0 and up, an echo in its line: taken before VOL. The wake from a real track's send: **not proven**: moving each of a track's 73 frame slots in the runner raised no send at all, so it cannot be shown there. What is shown: a signal on an effect's input wakes it on that block (`fxrest`), and a send can reach an effect no other way than by its input. A listening line for the owner's unit goes in the release's tests |

