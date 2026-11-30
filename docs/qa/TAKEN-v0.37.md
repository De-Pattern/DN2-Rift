# v0.37 SAY: the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.37.md` on `qa/v0.37` (`df47319`, `rc/v0.37` at `c9b4046`, items Y-A1, Y-P1,
Y-B1 ... Y-B5, Y-C1 ... Y-C6, F-B1, F-C1 ... F-C3), with the rows the v0.36 take-up left open. Every item was
judged in the build session and taken by hand.

| item | verdict | why / where |
|---|---|---|
| **Y-A1** a list whose newer copy is refused is replaced by its older copy | **taken** | `pools.c` `list_read`: a refused header, or a refused body of the copy read first (the newer), answers -2 (`smp_pl_refused`); only a copy that is *wrong* falls back to the older. `pools` 10e: the newer copy's body refused at LOAD: no switch, the list untouched; control: the older copy refused is no reason to stop (7 loads). |
| **Y-P1** (R-P1) testers' handles in the public tree | **taken** | Every handle replaced by "a tester" in 18 files (code comments, scripts, docs, `FIRMWARE.md`), before the full gate. |
| **Y-B1** the words not redrawn when they come or go | **taken** | `pools.c` `held()`: the browser is redrawn whenever PROJECT LIST NOT SAVED comes or goes; `rec_poll` clears SELECT UNUSED's word after its two seconds and redraws. A step that reads the title's pixels: v0.38 (Y-C2). |
| **Y-B2** PROJECT LIST NOT SAVED carried across a project change | **taken in part** | Cleared in `apply` and when the pools restart. `pools` 10f: refused, then a LOAD of 9: the word gone, the old list's last try counted. A word of its own for a list given up at a switch: v0.38, with Y-B3. |
| **Y-B3** a refused LOAD or power-on with no sign | **deferred** (v0.38) | A word costs image room (897 bytes left); v0.38 opens with the room pass (M-C4) and takes the word and the list's retry with it. Not a harm: nothing is lost, it stays in the other project's list. |
| **Y-B4** case 10d cannot fail | **taken** | 10d moves the clock 2,990 frames (nothing tried, the word up: its own control), then 20 more (written, the word gone). |
| **Y-B5** rows missing | **taken** | The rows below. |
| **Y-C1** LOADING's percent goes backwards | **taken** | `smp_page.c`: the figure holds at its highest while a load runs. |
| **Y-C2** SELECT UNUSED's words have no step | **deferred** (v0.38) | With Y-B1's title step. |
| **Y-C3** the words fit | **noted** | |
| **Y-C4** PROJECT LIST NOT SAVED only in the browser | **deferred** (v0.38) | With Y-B3's word on the SAMPLE page. |
| **Y-C5** the comment on the wrong line | **taken** | |
| **Y-C6** SELECT UNUSED clears the ticks first | **taken** | `smp_fb_mark_unused`: counts first; the player's ticks are cleared only when there is something to tick. |
| **F-B1** FASCIA: one knob cuts a note dead, or a note never ends | **deferred** (v0.38) | A sound change: the owner's ear first (told in the report). The 6 s one-control test goes in with the mend. Not a harm to a unit: the guard rests the voice. |
| **F-C1** ATK 127 quiet and late | **deferred** (owner's ear) | |
| **F-C2** the top of the keyboard quiet | **deferred** (owner's ear) | |
| **F-C3** a voice held under -60 dB | **deferred** (v0.39) | An end test after the VCA needs the SHARC runner's likeness and cost runs. |
| **R-B4**'s ceiling (v0.36) | **deferred** (v0.38) | A refused list write is tried every two seconds for as long as the unit is on; with Y-B3's retry rule. |
| **R-B5 / K-B7** FLEX's first step late | **deferred** (v0.39) | Needs a DSP pre-roll; in the notes' Known issues. |
| **M-B1, M-B2** (v0.36) a cleared or re-picked track's defaults | **deferred** (v0.38) | Two emulator cases first, then one "fresh track" routine. |
| **M-C1** VOICES back to 1 between one-voice machines | **deferred** (v0.38) | |
| **M-C2** VOICES 1 has no sign | **deferred** (v0.38) | A line in the quick guide. |
| **M-C3** no step draws a logo at the cursor's row | **deferred** (v0.39) | Needs a fresh snapshot. |
| **M-C4** the Machinedrum and Monomachine pages | **deferred** (v0.38) | v0.38's room pass, measured packed. |
| **R-P1** (v0.36) | **taken** | As Y-P1. |
