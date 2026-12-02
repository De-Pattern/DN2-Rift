# v0.41: the release review's items, taken, deferred or declined

The review: `docs/qa/REVIEW-v0.41.md` on `qa/v0.41` (of `rc/v0.41` at `102a8fc`). Each item judged here by
CLAUDE.md's rules and the owner's decisions; nothing merged from the branch.

| Item | Decision | Why / what was done |
|---|---|---|
| **Q-B1** the quiet rest ends a held SPALL note between its events | **taken** | `perc.program.quiet_rest` rests only a **released** voice (mnm_ages's RELS word: its note-off came, no note since), SILT's rule. The runner's `quiet_rest_case` sends the note-off and adds a held run (hushed, no note-off) that must not rest; `step_spall` holds the init patch 360 blocks (past the first silence at block 323) and the DSP equals live on every block. |
| **Q-B2** a held note brought to silence (LEV, AMP VOL, an LFO, a mute) never comes back | **taken** | By Q-B1's mend: a held voice never rests. |
| **S-B1** STRATA's FORM under 64 takes the level away (-33 dB at 0) | **taken** | `bip` held to -1 at 0 (every centred control); the formant's centre runs from the first partial to 3 octaves above it, and its strength is at most 0.8 (the dry part 0.2 at least). Live and DSP; `test_v041_form_keeps_the_level`. A sound change at FORM off centre (the renders the owner hears are re-rendered from this model). |
| **I-B1** SILT's MORPH at 127 is nearly silent | **deferred** (the owner's ear) | The approved model's sound; to the owner with the review's renders. |
| **G-C1** STRATA's trigger block booked 60,000 under its 93,367 strike | **taken** | `STRATA_FLOOR = 108,000` (93,367 x 1.15). FASCIA's 60,000 under its 94,510 heaviest strike: **deferred** with one line in the code: its long record on units; a measured reserve past the limit first. |
| **G-C2** DGD_HEAVY under its own margin; SILT and LIGATURE still booked 60,000; no voices-left-out case | **taken in part** | DGD_HEAVY 38,000 (32,398 x 1.15 = 37,258); SILT on LIGHT_FLOOR (its trigger block at most 13,723); `LIG_FLOOR = 44,000` (37,690 x 1.15). The voices-left-out case: **deferred** to v0.42 (a runner case counting voices left out on a step of several hits, before and after). |
| **S-C1** STRATA's model not finite deep in a decayed tail with COHE on | **taken** | STRATA's own end: not held (DETH under 127), past its first block, and its loudest partial's target under 2^-24: the voice ends (live and DSP). `test_v041_a_decayed_voice_ends_and_stays_finite` (1,700 blocks, bit-exact, ends, finite). |
| **L-C1** LIGATURE now waits for the link, with no sign | **taken** (notes) | In the release notes. The time from power-on to READY is not measured here: deferred. `LINK_TABLES_BYTES` left as it is (the room's own check is `TABLE_ROOM`'s in the test). |
| **P-C1** the strip, LEV bar and FX box without a gate case | **taken** | The FASCIA step: every page's columns 0..19 equal the stock WaveTone page's, pixel for pixel. |
| **P-C2** a dead value guard; the CPU marker's dead code | **declined** for now | Harmless; the marker's code kept behind `WR_CPU_MARK` so it can come back. A voice left out has no sign from v0.41 (the owner's word). |
| **T-C1** STRATA's cases short; no garbage case | **taken in part** | A 1,700-block case and `test_v041_garbage_state_starts_clean`. A STRATA chord against the guard: deferred to v0.42 with the voices-left-out case. |

## QA's deep read of v0.39 (DSP time, heavy projects; 2026-12-01)

| Item | Decision | Why / where |
|---|---|---|
| A1 runner mis-executes Type 4b (1,1,1) and the Type 3b long-word modifier (voices 9-16 never reach the track buffers in the runner) | **deferred to v0.42, first item** | Changes the judge of every release; its own run. No unit fault in RIFT (no stock gain table read). |
| A2 runner charges FASCIA about twice its memory | **deferred to v0.42** | The new FASCIA_FLOOR (108,000, from rprof) errs high, the safe side; to be checked against the unit (A3). |
| A3 per-voice cost, limit, entry and worst slack on a held-FUNC line | **taken for v0.42** | Needs the owner's unit photos; the floors and margins then come from the unit. |
| B1 GUARD OFF can run the frame over | **taken (v0.41)** | `perc.guard._mask_only`: in OFF a struck note is expected at its floor less P/8 (FASCIA, STRATA about 25,000; light machines nothing); a sounding voice still never left out. |
| B2 FASCIA's first-note floor half its strike | **taken (v0.41)** | FASCIA_FLOOR 108,000; LOOSE no longer eases floors (`_floor_after_mode`). |
| B3 stacked margins | **deferred** | Waits for A3's worst-slack readings, as QA advises. |
| B4 FX machines dropped first | **taken (v0.41)** | `perc.program.mnm_ages`: CONTACT and CHORUS walked first. First form (key age 0, u) broke the runner's CONTACT case "one voice a track" (an older note walked first kept the track); now the FX keys get the top bit (the order's compare is signed): first, newest first among themselves, an empty slot last. test_fair_turns' case, its control, and the FX order among themselves. |
| C1/C2 FASCIA instruction-bound; inner loop rewrite about 6 % | **noted** | The speed plan's order stands; estimate corrected to 6 %. |
| C3 idle LIGATURE LFOs | **deferred to v0.43** | A sound question at note-on (the phase); for the owner's ear. |
| D docs (dsp-time "idles" wording, dsp-cost table, ledger rows) | **taken for v0.42** | Docs only. |

## The second review (rc/v0.41 at e34ead9)

| Item | Decision | Why / where |
|---|---|---|
| 2-S1 STRATA's end cuts partials SPRD has not yet let speak | **taken** | `strata/live.py` and `program.py`: the end only once `t > sprd + atk`, and `ia` 0 under END_LEVEL (both lines, as the review found). `test_v041_late_partials_are_not_cut`: DETH 0, SPRD 127, COHE 64, the DSP equal to the model for 1,700 blocks, sound after block 400, finite, ended by block 4,700 (the review's 1,700 is before the end the mend allows: SPRD 127's 3 s); the control, the old rule in a patched copy of the model, ends before block 400. The top-of-range INC_MAX end (TUNE past the top) is left: small, as the review says. |
| 2-G1 the guard's two changes had no runner case | **taken** | runner part `gfloor` (`step_gfloor`), in gate_sharc: (a) LOOSE and SAFE alike leave a struck FASCIA note out with 80,000 of room and keep it; 140,000 plays it; the kept note sounds after. (b) OFF leaves a strike out with 18,000 of room and keeps it; a sounding voice plays there on OFF; SAFE leaves it out. |
| 2-G2 how many FASCIA/STRATA notes on one step before one is lost | **deferred to v0.42** | As TAKEN above (the voices-left-out case); with A3's unit readings for the floors. |
| 2-G3 `_mask_only` tests R10 after `expect()` | **taken** | `guard.around()` asserts `expect is None or floor <= OFF_MARGIN`. |
| 2-D1 the manual's OFF line; CONTACT's comment | **taken** | `gen_rift_manual.py`: OFF holds a struck FASCIA or STRATA note back when the block lacks room for it; the v0.41 entry names OFF's change and the FX machines walked first. `contact/program.py`'s comment. |
