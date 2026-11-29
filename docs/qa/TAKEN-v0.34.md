# v0.34 STEADY: the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.34.md` on `qa/v0.34` (the STEADY pass of `rc/v0.34` at `b81eee8`, items S-B1 ... S-C9). Every item was judged in the build session and taken by hand, not by a merge. The earlier pass on the first v0.34 (TURNS, `165d333`, released inside v0.33) is `TAKEN-v0.34-first.md`.

| item | verdict | why / where |
|---|---|---|
| **S-B1** CONTOUR's init patch silent with FDBK up at or below B3 | **taken** (after the review's commit) | The rescue as proposed: a voice whose z stays within 2^-12 for 256 samples takes the centred feedback for the rest of its note (its mean at B3's rate). Every orbit that moves is v0.30's sample for sample; the owner's reference patch is identical with it on or off (test). The review's sweep: 4 of 352 cases silent (C2 at FDBK 80 to 127), from 181. The DSP equals the model through a rescue (test). Renders to the owner. |
| **S-B2** the seam at B3 / C4 | **kept, for the owner's ear** | Pick D by the owner's choice; no click across it (the review's run). The renders go with S-B1's. |
| **S-B3** [YES] under ASSIGN's question skipped | **taken** | `rec.c`: [YES] while the question is up replaces, as the same [TRIG]. |
| **S-B4** the question too wide for tracks 10 to 16 | **taken** | `REPLACE TRK n MACHINE?` (23 characters at most, as ASSIGN's own line) and `YES/SAME TRG:OK NO:SKIP`. |
| **S-B5** [+] and [-] put down together did not open | **taken** | `rec.c` `combo_poll()`: opens once both keys have been down 120 ms, once a hold; held-then-pressed still opens on the press. |
| **S-C1** recflow had no negative control for the question | **taken** | Between the two presses: still ASSIGN, `as_confirm` track 3, the machine unchanged, the question drawn. |
| **S-C2** the quick-roll control could not fail | **taken** | `emu_settings`: the frame counter moved by hand in every case: a roll (60 + 60 frames) shut, 179 frames shut, together and held 180 open, held 300 then [+] open. |
| **S-C3** no test across B3 | **deferred** (v0.35) | A bend across IXREF with the DSP held to the model. |
| **S-C4** FDBK's line has a corner at 6.5 for an LFO | **declined** | By design (0..6 exact); recorded here for the first report. |
| **S-C5** tester handles in the public tree | **taken** | Comments and docs say "a tester". The concept and thanks credits (README, FIRMWARE.md, the manual, past announcements) are left as published; the owner may want them out too. |
| **S-C6** a saved FDBK above 6 plays with less feedback | **declined** | The owner's decision; the manual and the notes say so. |
| **S-C7** a fresh note on the restrike block is not kept | **declined** | "Once" by design; it is lost as before v0.33, with the CPU mark. |
| **S-B6** a load that stops says EMPTY and stops the pushes | **deferred** (v0.35) | A state of its own (LOAD FAILED) and a retry; with its screen step. |
| **S-B7** a slot emptied after one bad sum | **deferred** (v0.35) | A second read before the entry is zeroed and a line on the screen. **Reported to the owner** (it can drop an IN POOL take's only reference). |
| **S-C8**, **S-C9** the loader's waits and RAM verdict unmeasured | **deferred** | The loader pass with S-B6. |

Also in v0.34 after the review's commit (for v0.35's review to read): S-B1's rescue, and DN2 mk2 v0.77's LIGHTER (the slide smoother's skip; MUTE SRC's idle skip keeping each track's LEVEL for the RECORDER's TRK takes, a fix of RIFT v0.31's skip), checked by `flexcore`.
