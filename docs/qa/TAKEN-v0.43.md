# TAKEN v0.43

From the v0.42 review's third pass (`docs/qa/REVIEW-v0.42.md` on `qa/v0.42`, `rc/v0.42` at `d3cf624`), taken into
v0.43 because v0.42 went to its gate without waiting (owner, 2026-12-02). Judged in the build session, ported by
hand, never merged.

| Item | Decision | Why / how |
|---|---|---|
| **V-B4** VESSEL's floor measured without the sampled attack | **measured, no change** | `rprof` (RPROF_NOHOOK) with the heavy panel plus ATCK 127 and HAMR 127: F#6 strike 53,051, worst 53,770; C8 worst 37,325; the panel without them 52,293. Under VESSEL_FLOOR 60,000: the floor holds. Checked before v0.42's publishing. |
| **V-B1** ATCK's hole on the top notes | **taken** | The hold and the fade counted in the bank's own samples (`ATK_*_P`), so they end with the sample at every pitch. Test: C8 and C9 with ATCK 127 never under -45 dB in the first 250 ms (fails on v0.42's model). |
| **V-B2** a short DAMP cuts the attack | **taken** | No rest while ATCK or HAMR is up and the bank plays. Test: DAMP 0, ATCK 127 ends from under -50 dB. |
| **V-B3** ATCK or HAMR turned up later plays a strike | **taken** | The bank's read point moves from the strike, whatever the knobs read. Test: both turned up at 300 ms change nothing. |
| V-B1's dip and swell above a band's pitch | **to the owner's ear** | Rendered before and after. |
| **S-C1** SILT's kept lines carry the cut note | **to the owner's ear** | The trade S-B1 made; clearing in the background while the slot is another machine's is the fix if it is heard. |
| **G-C1** SMEAR's own keep | **taken** | `guard.keep_struck`, one rule for skipped() and SMEAR's stage; the planes' comment corrected. |
| The VESSEL step's one locked cell | **taken** | STRC and BRIT locked on page 1. |
| A refused new folder has no case | **taken** | `emu_lib_nest`: every folder sector refused, CREATE refused and nothing made in RAM. |
| `emu_drive_nest`'s stub has no control | **deferred** | A second emulator run (~10 min) for a harness check; `emu_lib_nest` holds the refusal itself. |
| VESSEL's model has no test of its own for ATCK, HAMR, PD, SATR, UNIS | **partly taken** | ATCK and HAMR's three tests above; PD, SATR and UNIS: deferred to the next VESSEL change. |
| SATR crossing 0 steps the output | **deferred** | Only an LFO or a lock through 0 meets it; with SATR's next change. |
| THIRD-PARTY.md: the Salamander Grand | **taken** | On `main` (d2f180a). |
| docs/QA.md not on `rc/*` | **taken** | `rc/v0.43` is cut from a tree that carries main's charter. |
| A VESSEL sound on v0.41 loads as FM Tone | **noted** | The release notes' "Going back" says RIFT's machines do not carry back. |
| Type 30 is the load keep set's last | **noted** | JUNCTION takes DIGIDRUM's 22 (owner's option b); a type 31 needs a second word. |
| **B3** (v0.42's first pass) the tables' wait after power-on | **measured, closed** | `scripts/probe_tables_wait.py` on the coupled emulator (both processors, v0.42's build): the link starts sending at the 2nd period and the tables are in at the 145th, **97 ms**, VESSEL's bank included. Under a tenth of a second once the link runs: no sign on the page needed. The notes' Known line says so. |

## VESSEL left out (owner, 2026-12-02: "keep strata and leave out VESSEL")

v0.42 and v0.43 keep STRATA; VESSEL is not in either. The VESSEL rows above (V-B1 to V-B4, the VESSEL step's
locks, its model's tests, its sounds on v0.41) were decided on the VESSEL tree and do not apply to this one;
the work stays on `archive/v50`. The B3 measurement included VESSEL's 12,000 B bank: without it the tables
are smaller, so the wait is no longer.

## The release review of v0.43 (`qa/v0.43`, REVIEW-v0.43.md; read by the build session 2026-12-03)

| Item | Decision | Why / how |
|---|---|---|
| **J-B1** PICK FLUX silences TOM (-180 dB), KICK -35 dB | **taken** | FLUX keeps a quarter of the pickup on node 0 (model and program; TOM -10 dB, KICK -6 dB); `test_no_single_setting_silences_a_drum` (every page-3/4 control at 0, 64, 127, every type: within 50 dB of the default). HAT's BEHV COLL and POL 127 (-27 dB) are sounds, not silence: kept. |
| **J-B2** a voice runs for seconds under -60 dB | **taken** | JUNCTION's rest floor -72 dBFS (`live.IDLE` 2.5e-4, one constant for model and program); `test_a_voice_rests_once_its_tail_is_under_the_floor` (HAT, SNARE, CLAP within 1 s; KICK, TOM, CYMBAL within 8 s). The owner's ear on CYMBAL's tail: with the notes. |
| **J-B3** the guard's panel is not the heaviest | **taken** | EXPECT each type's rprof strike x the QA's worst ratio x 8/7 (KICK 60,000 .. CYMBAL 138,000; the floor KICK's 60,000, under OFF_MARGIN); the runner's heavy panel (JN_PANEL: page 4 off AUTO, JUNC TRANS, PULS and MORPH full) for dstress and rprof. |
| **J-B4** an old DIGIDRUM track's pages 3 and 4 uncontrolled | **taken (the notes and the manual)**; the write-once at load **deferred** | The manual: pick another machine and JUNCTION again for its defaults. Writing them at kit load needs a done-mark in the sound; with the per-track defaults work. |
| **S-B1** SPALL's Q limit removes RING's top on high resonators | **taken: the test and the manual; the value to the owner's ear** | `test_the_resonators_q_limit`; the manual's RING line; renders (RING 127 at 3.4 and 15 kHz, before and after) sent. Q 700 kept until he says otherwise. |
| **J-C1** JUNCTION slides and LFOs heard only at the next trig | **taken** | `slides.DGD_SLIDE = ()`; the manual: every control read at the trig. LFOs kept (a p-lock-like step at each trig is a use). |
| **J-C2** the tables' wait measured without JUNCTION | **deferred** | JUNCTION's 14,456 B against VESSEL's bank's 12,000 B that were in the 97 ms: the same order. `probe_tables_wait.py` with the next coupled run. |
| **J-C3** `dnfw/digidrum` left in | **declined** | SPALL's model imports its `decay`, `t60` and `sat` (`spall/live.py`); kept unbuilt. `DIGIDRUM_TABLES_DDR` is unused: cleared with the next DDR map change. |
| **J-C4** stale names | **taken** | fmt.c's assert text, slide.c's comment. The `dgd_` prefix stays (machines.py says why). |
| **J-C5** SCATTER's edge pixels | **deferred** | Cosmetic; with the next icon pass. |
| **J-C6** HAT's default a 10 ms tick | **declined** | The auditioned sound. |
| **G-C1** keep_struck's registers | **noted** | Read sound by QA; the runner's `smear` part runs in the gate. |
| LEDGER row | **deferred** | rcost with the gate's runner (the full gate runs it). |
