# TAKEN v0.43

v0.43 takes up the items v0.42's review (`docs/qa/REVIEW-v0.42.md` on `qa/v0.42`) deferred to it, then its own
review's. Every item was judged in the build session and ported by hand, never merged.

## From v0.42's review

| Item | Decision | Why / how |
|---|---|---|
| **G-B1** a kept note struck again only once loses a chord's notes | **taken** | Kept up to KEEP_MAX (6) blocks in a row, counted in three bit-planes (`guard.KEPT_C0..C2`); runner `guardmark` cases at KEEP_MAX and KEEP_MAX + 1. |
| **G3 / G12** the runner's Type 4b and MODIFY with no width | **taken** | `sharc_dn2_fixups.py`: G3 back with G12 (`raw_modify`); SPALL and SILT bit-exact again under them. |
| **S-B1** a SILT note on a voice another machine used starts 16 ms late | **taken** | A cleared-since-power-on bit a slot (`guard.SILT_CLEAN`); live.SlotVoice(clean, prev); test, and the runner case the review gave (SILT, FASCIA, SILT on one slot: the note in its own block, bit-exact; FASCIA -> SILT the control). |
| **C3** dialogs: SAVING and its message | **taken** | The `dialogs` step goes on through YES, SAVING's bar and the message after it, with the RECORDER open and with nothing of ours: each screen equal. |
| **C5** MOVE FOLDER changes RAM before the write | **taken** | `smp_lib_folder_move` and `folder_find_in` (a new folder) keep the 32-byte record and put it back when the +Drive refuses the write; `emu_lib_nest`: a refused MOVE FOLDER leaves the folder where it was, in RAM and read back. |
| **gchord** no failing control | **taken** | `gchord` runs 14 blocks; every note of a chord up to eight sounds (struck within the keep); the control: eight notes are not all sounding by the strike's next block. (At the runner's clock some struck notes go quiet again as the guard leaves voices out: the FUNC readings' question.) |
| **C6** the FUNC line in the manual | **taken** | Performance: "The DSP's timing"; v0.42's entry in the manual's versions. |
| **B3** SILT and CHORUS silent until the tables arrive | **deferred to v0.44** | Needs the wait measured on both processors (a coupled boot); the tables are 52 KB over a link of roughly 80 to 170 KB/s, so under a second once the link runs. Known in the notes again. |
| **C4** FX's tag and the strip over the track-pitch pop-up | **deferred to v0.44** | No step opens that pop-up yet: the step first, then the fix if it draws over it. |
| **C6** the 10 M instructions behind drivenav's `wait:16` | **deferred to v0.44** | With the UI latency reading (stock's menu against ours). |
| **S-B2**, **S-B3** SILT's DC on a held bow, 33 dB across GEST | **to the owner's ear, deferred to v0.44** | Model changes under the likeness rule: renders first. |
