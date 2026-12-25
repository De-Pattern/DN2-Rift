# The release review of 0.62-t16 (`qa/v0.62-t16`, 2026-12-25): what was done with each item

| item | decision | why, and where |
|---|---|---|
| B1 F139, F140, trial BL | **taken** | `guard.entry`: PERIOD is the length as read; a block up to half a frame late is given what is left. Both cases are in the gate: `lights` (a note tested on a late block and on the block after), `latevoice` (70,000 late) |
| B2.1 the sound does not follow the repair | **taken: a real fault** | stock's running copy (0x80003B12 + 202 a voice) kept the old value. `heal.c` now makes the call stock's setter makes (0x4002585A); the `heal` step checks every voice, and fails with the call left out |
| B2.2 a kit or sound reloaded later | **taken** | the playing kit is read again every 128 passes of the UI loop; same step |
| B2.3 "a load" is a counter moved by hand | noted | with B2.2 a load that finishes late is met by the next look at the playing kit; the other 127 kits still rest on the counter |
| B2 a line on the screen | **declined for t16** | a new message on a load; the post says that defaults come back, that only ERR values are repaired, and that such tracks can change sound |
| B3 the USB ring, the freezes | **deferred**; the post names both | `proposed-um.diff` changes the sender in the USB interrupt and has not run on a unit; first the testers' word whether it happens |
| B3 the interrupt's time, a host that misses a microframe | **deferred** | after t16, with the ring |
| B4 the frame's length assumed | noted | 666,667 is derived from the init program's clock words, not read from a unit. The FUNC line's photo is asked for already |
| B5 SMEAR's cost with the deadline | **taken**: a ledger row, after the gate is asked for | |
| B5 LASTS across a hand-over between machines | **declined** | LASTS is what that voice put out one block before, whichever machine made it, so a line from it joins on |
| B5, C4 controls not in the gate (`smrdl`, `voicelock`, `flock`) | **deferred** | next build |
| B6 which FDBK holds a note for good | **taken**: a table in `fascia2-late-feedback.md`, after the gate is asked for | |
| C1 `range_held` without a directory | **taken** | `link.c`: the range goes on, as before |
| C2 the browser's packer | **taken** for publishing | the bundle's sections are packed by `apopt.wasm` under node as well and compared before it is written |
| C3 `asmopt_concrete` as a gate part | **deferred** | run by hand on this tree's pairs: 1,635 stretches, 0 differ |
| C4 `sstress` | **taken** | 0.735 |
| C5 a CC while a knob turns | noted | |
| C6 ages tie after 3.1 hours | noted | |
| the MD graphics' length | **taken** | asserted in `pages.md_c_header` |
