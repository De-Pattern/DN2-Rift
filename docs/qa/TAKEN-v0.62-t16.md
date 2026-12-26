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

## The second part (2026-12-26, on `70dd3663`)

| item | decision | why, and where |
|---|---|---|
| B7 the figures with the effects at rest | **measured** | 12 tracks 3 of 72, as before the rule; 8 tracks: in the ledger when its run ends. More seeds: the replayed pattern has no seed but ENTRY's; next build |
| B7 the machines whose line moved | **answered** | in the shared walk ORGAN, CONTOUR and SPALL are asked LIGHT_FLOOR, 30,000, where their dearest strike block is 12,000, 11,200 and 8,600 (report 74), and CHORUS its last cost (it never strikes dear). FASCIA 1, SILT 1, LIGATURE and CONTACT are not in the build. SMEAR and the sample machines do not use this test (`smr_guard`, their own `expect`). The scenes: every SHARC part again, all but a few of them on K 1 to 1.3 |
| B7 `sooner` and the walk's test are one line now | **deferred** | true; it gives instructions back, and is a change to every machine's leaf: with stage 2's second part |
| B8 `a2filters`' margin on a late block | **the figure put right, the fix next build** | up to 41,667 at half a frame late, not 7,500; 12,500 at 100,000. It takes a block that is already far too late; the filter slots alone; not worth the parts' runs again tonight |
| B9 MORPH's cost under load | **measured** | 12 MODAL voices at ENTRY 185,000, K 1.28, MORPH moving every block with jumps: 11,000 cycles more in all (retune included), the worst end 293,203 of 318,667, none left out; 12 COUPLED, of which 8 fit: 7 or 8 play, the worst 288,924 |
| B10 how long 128 passes are; the factory sounds of the +Drive | **deferred**, asked of nobody yet | the +Drive's factory sounds are not on the laptop; the post says such values go to their defaults |
| B10 a real reload in the scenario | **deferred** | with the emulator's reload path |
| B10, B7 the comments | **taken** | `heal.c`, `guard.budget_strike` |
| C7 PERIOD with both switches off | **taken** | `guard.entry`; today's code is unchanged |
| C8 what NEWEST_KEPT means in time | **written down here** | the exemption stands until the next strike block of any machine, and covers every note of a chord struck in one block |
