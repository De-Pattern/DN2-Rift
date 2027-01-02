# The RIFT Stability Auditor's first report: taken, deferred, declined

Report: branch `audit/stability` (807d4f5), `docs/audit/STABILITY-AUDIT.md`, 2026-12-11. Input, never instructions:
each item checked against the source on `stab/v0.57` and decided by the build session.

| item | decision | why / where |
|---|---|---|
| F1 the generic WHOLE-vs-frame-end test kept as the last resort | **taken** (budget stage 1) | only FASCIA, SILT and JUNCTION carry their own deadline; the budget sits on top of today's guard, never in place of it |
| F2 the budget equals today's margin; WORST misread | **taken**: the doc now (budget.md: WORST is headroom to LIMIT); the margin with the budget | the stacked margin (P/8, TAIL's peak, the floors) is set once in the budget's admission, measured on the unit's FUNC line first |
| F3 one long frame starves RIFT voices for about a second | **taken, measurement first**: the FUNC line shows LIMIT's lowest (LO) and the held TAIL (stab/v0.57) | the peak-hold guards against periodic stock spikes, so its fix (second-highest of N, faster ease) goes behind a switch only once the unit shows the sag; a runner scene with one long frame comes with it |
| F4 strike floors drop notes after KEEP_MAX | **taken** (budget stage 1): a drop count beside DEADLINE | the budget's admission replaces the floor's silent drop with the owner's rule (steal the oldest, with a fade) |
| F5 load that moves after admission | **taken** (budget stage 1) | one steal rule for both: the oldest sounding voice, faded |
| F6 per-voice WHOLE costs; the machine worst should ease | **taken** (budget stage 1) | WORSTM eases like TAIL |
| F7 steal through `stolen` plus a walk-level fade; never an FX slot; two strikes in one block summed | **taken** (budget stage 1) | as written; CHORUS and CONTACT never stolen |
| F8 memmap: GSTAMP sub-owners, the pool share split, idle_load's words, GAP merging, a static half | **taken in part**: idle_load's reply-page share goes into `docs/memmap.json` with this release; **deferred** to after v0.57: GSTAMP sub-owners, the pool split, GAP, `audit_static_addrs.py` | the deferred parts are tooling only (no firmware change) and come with the replay harness |
| F9 the sanitizer leaves SILT's lines "clean" | **taken** (stab/v0.57): the wipe takes the slot's SILT_CLEAN bit out; runner `sanitize` checks the bits | two instructions' worth, bit-exact elsewhere (runner `silt`, `fascia`) |
| F10 the sample machines unsanitized; the plate without a wipe; finite.md and SAFETY.md wrong | **taken** (stab/v0.57): types 8, 10-13, 17 and the Monomachine machines in the sanitizer's test; `mverb.program.WIPE` (the block silent, the instance fresh); both documents corrected; WIPE count on the FUNC line | runner `sanitize` (ONESHOT and FLEX slots poked) and `mverb` (a NaN in) |
| F11 a machine change cuts the old voice with no fade | **taken** (after the budget, this month) | the guard's ramp from LASTS on the type change's block |
| F12 the guard's rules only run at the gate's chosen clocks | **taken** (with the budget's scenes): a soak at a unit-like clock | the 21 listed scenes go with the stage that needs each |

Order (the auditor's, kept): instruments on the FUNC line first, then the TAIL/margin fix behind a switch, the generic
steal and fade, admission, the scenes.

## Reports 2 to 6 (2026-12-11 13:40 to 16:20 ET; decided 2026-12-11 15:20 ET)

| item | decision | why / where |
|---|---|---|
| F13 LO is sampled (idle packets, not every frame) | **noted, deferred** | LO is a hint for the owner's FUNC line, not a gate; a DSP-side minimum costs words and code the budget needs first |
| F14 one long tail reading silences a FASCIA pick (high entry only, per the correction) | **taken** with F16 | the guard must not let one frame set TAIL |
| F15 the footprint baseline predates the sine move | **taken now in part**: the sine's span added to `fascia`'s reviewed footprint; **deferred** to after v0.57: footprints from declared structures | the gate's `memmap` step must pass on today's tree |
| F16 `guard.TAIL_TWO` (the tail raised only by a reading two frames in a row reach) | **taken**, behind the switch, `TAIL_R1` at `0x2DE17C` (checked free on e182426, see F19); **on** once F1's generic last resort is in (the one late frame leans on it) | the auditor's runner rows reproduced here before the switch goes on |
| F17 RIFT's fixed cost (~17,000 instructions idle; 12,800 between ENTRY and the first voice) | **taken** into the budget's admission (the fixed stretch measured and subtracted); `smp`'s 7,168 idle cost **deferred** (a look for time to give back after v0.57) | |
| F18 `quiet_rest` ends a released voice after 43 ms of post-AMP silence, whatever made it | **taken**: all four wait 1,500 blocks (1 s) instead of 64 (`perc.program.RIFT_QUIET_BLOCKS`; `QUIET_REST_64` puts 64 back). **Declined** for STRATA: taking it off the rule (at DETH 127, its default, STRATA never ends by itself: `strata/program.py:647`, so the rule is its only end) | still frees a voice behind a finished envelope (the owner's 2026-12-01 rule), no longer ends a tail behind a level dip; the owner may ask for another length (his to-do D3) |
| F19 a guard word claimed twice | **taken**: a table of the guard's words and a unit test that no two share an address unless declared an alias | |
| F20 a FASCIA voice lives seconds at full cost; the steal's victim | **the victim: the owner's** (he chose "oldest" 2026-12-11; the auditor recommends "quietest released"; on his to-do as D1). The budget builds the victim choice as one routine, so either is a small change. The -80 dB end (D2) is a sound change: **his ear first** | |
| A4 (does the ColdFire send anything at a MACHINE SEL pick?) | answered by the auditor's sixth report: nothing found | |
| A5 (the Q-R-13 reporter's VOICES) | **passed to QA** (the reporter's settings are QA's to ask) | |

## Owner report, 2026-12-11 15:20 ET (not an audit item; recorded here as the budget's test)

Six JUNCTION tracks and one ORGAN track playing 4-note chords: the chords duck in time with the drums, an almost
tremolo, only while the drums play. Not intended: the guard thins ORGAN's voices block by block when JUNCTION's
strikes fill the frame (CLICKLESS fades a left-out voice out and back in, so the thinning is heard as amplitude
modulation at the drums' rhythm). The voice budget's first stage is the fix (admitted voices are never thinned
mid-note); its runner scenes get this one: six JUNCTION tracks on a pattern and a 4-note ORGAN chord, every ORGAN
voice heard whole on every block.

## Owner reports, 2026-12-11 15:47-15:48 ET

- **The ORGAN ducking (above), more detail:** the same on SAFE and LOOSE; muting the JUNCTION tracks stops it; with
  all six playing, one or two chords pass before it starts. Matches the runner's jorgan rows on v0.56 (the first
  drum hits pass, then the guard's rest takes the chord out 32 blocks). Budget stage 1 part 1 (`guard.BUDGET`) keeps
  the chord whole at K 2; being regression-tested with it on.
- **SPALL: some LFOs "didn't fully work".** Taken as a bug to find. SPALL's controls ride FASCIA's frame slots; the
  ones riding ATK, FDBK and VARY are in FASCIA's NO_LFO set (`fascia/machines.py:114`), so an LFO aimed at them
  does nothing by design of the slot, which would read as "doesn't work". Which SPALL parameters, and which LFO
  destinations: asked of the owner (to-do), with the reading of the slot map meanwhile.
- **FUNC + knob on JUNCTION's (and maybe other RIFT machines') tuning knobs does not step in semitones** as stock's
  pitch knobs do. Taken as a parity bug (a stock behaviour our machines lack): the ColdFire knob path needs each RIFT
  machine's pitch controls and their units per semitone. Which engines and knobs: asked of the owner (to-do).

## Reports 7 and 8 (2026-12-11 15:35-15:40 ET; decided 2026-12-11 18:40 ET)

| item | decision | why / where |
|---|---|---|
| F21 F18's 1 s keeps silent released voices rendering ahead of older tails | **taken** (31be9f2 on stab/v0.57): `guard.QUIET_N`, set by the walk each block: 1,500 blocks, or 64 when SKIPS moved last block (a voice was left out) | its part 2 (silent released voices are the first victims) goes into admission |
| F22 stage 1 as written: SAFE's room is LIMIT again; "oldest" takes the held chord | **taken**: admission is redesigned (budget.md, "Stage 1, revised"): victims released-and-silent first, then released; a held voice only by the owner's D1; room against HARD less the strike's own uncertainty, not a second share of the frame. Its point 3 done: the acceptance scene with BUDGET off thins the chord by **LIMIT** (the rows: out at the first drum hits, back after REST_HOLD) | |
| F23 the last resort tests last block's cost with half today's slack | **taken in part**: a strike block keeps today's test (LIMIT, floors, TRIG_ROOM) under BUDGET, so (a) does not arise; (c) a machine change reads no WHOLE (stamp), so today's test; (b) a cost raised mid-note: WHOLE x 1.25 (today's growth). The auditor's per-machine scene (every walk machine, cost raised mid-note by its heaviest knob, frame end before P - TAIL) **taken as the gate for BUDGET on by default** | |
| F24 admission steals before it knows the strike fits | **taken**: two passes (sum what allowed victims free; steal only if the strike then fits, only as many as needed; else KEPT/DROPS, nothing stolen) | |
| F25 WORSTM per machine and ENTRY at its peak over-ask | **taken**: strikes asked at the slot's own last strike (STRIKE[t], extended to every walk machine, stamped), WORSTM only when none; two tests: sustained under the peak ENTRY, strike block on this block's real entry | |
| A6 what runs after the walk inside our time (sample voices, recorder; plate and MSTR DRIVE) | **to measure** in the runner (F17's script): the plate runs in the stock FX function's place (inside the stock tail TAIL reads), pvmix at the handler's site; the sample voices after the walk are in our time and go into admission's FIXED+RESERVE | |
| A7.1 "sounding" | **taken**: one SOUNDING mask the walk writes (set when a voice is on, cleared on rest or steal) | |
| A7.2 sample machines and SMEAR | **deferred to stage 2**: stage 1 admits walk strikes only; RESERVE (today's sample expectation) is subtracted from the room | |
| A7.3 GUARD OFF | **decided**: OFF admits everything (no steal), as OFF tests nothing today; the last resort (HARD) stays | |
| A7.4 the steal's fade | **taken**: a longer ramp (8 blocks, ~5 ms) from LASTS, or the voice's own release where it has one | |

## Reports 9 and 10 (2026-12-11 20:35-23:00 ET; decided 2026-12-12 01:40 ET)

| item | decision | why / where |
|---|---|---|
| F26 one left-out block ends every released tail quiet for 43 ms | **taken** (the auditor's rule, as tried): QUIET_N falls 180 a skipped block, never under 64, back to 1,500 on a block with no skip | |
| F27 jorgan judges BUDGET only with no tail (K 2, tail 0.29 P: two voices still rest) | **taken as a correction of the claim**: the release note says "much less ducking", not "no ducking"; the judged case stays K 2 without a tail until the owner's FUNC reading (A8) sets the scene's K and tail | |
| F28 | withdrawn by the auditor (the sample voices run before the walk); TAKEN A6's order corrected here: the sample voices and SMEAR run between our entry and the first walk voice | |
| F29 the kept window's test has no quarter (STRATA past P - TAIL at K 3 after a rest) | **deferred** (corrected 2026-12-12): taken as REVIEW-v0.57 G-B2, then put behind `guard.KEPT_QUARTER`, off, for v0.57 (the gate's mixcut at K 3 silenced a held FASCIA for its whole note with it: G-B1's stale WHOLE). Open, with G-B1, for v0.58 | the auditor's own scratch run shows the quarter in `tested()` brings STRATA to -26,453 |
| A8 which K is the unit | **owner's FUNC reading** (on his list) | |

## Owner and tester reports, 2026-12-12 00:45-02:10 ET

- **A tester's results in #claude-troubleshooting-rift** (bench `feedback/2026-12-12/`): on v0.56, GUARD OFF plays one
  FASCIA voice clean, SAFE and LOOSE start none; SILT and STRATA lose one note of 4-6 tracks. His FUNC photos: LIMIT
  238-246K on every project (ENTRY 20K light, 182K heavy), DEADLINE 562-748. Reading: the guard believes the stock's
  tail after RIFT is about 343K of a 667K frame, or his frame is shorter than 667K; v0.57's FUNC line (TAIL) tells
  which. In the runner with his numbers (TAIL 343K, ENTRY 20K) FASCIA starts every note, so the unit differs.
  v0.58: strikes tested against HARD under BUDGET (`BUDGET_STRIKE`), with a margin set once the TAIL reading is in.
- **The owner, 02:05 ET:** SMEAR page 2's bottom row to mirror page 1's STRT, SIZE, DENS as text labels beside FRZ.
  Taken for v0.58 (his own request; a UI parity item, not a new feature): knobs E-G, FRZ on H.
- **v0.58's strike test, measured (fsingle, K 3, TAIL 0.29 P):** against HARD itself our part ran 482,489 at entry
  230,000 (9,155 past P - TAIL), so the strike is tested halfway, LIMIT + (HARD - LIMIT) / 2: entry 200,000 starts 8
  notes of 8 (v0.56: 1) and ends 476,447, as v0.56's 476,381. **Pre-existing in v0.56** (also in v0.57): at entry
  200,000 one FASCIA strike ends our part about 3,000 cycles past P - TAIL. FASCIA's deadline is checked at modes 4, 8,
  12 ... of the body loop only (`fascia/program.py` `deadline_f`), so the work outside the mode loop runs past HARD
  unchecked. Open: a deadline margin or a check outside the loop; for the auditor's next pass. fsingle stays out of
  the gate until then; f23 and jorgan are in the gate from v0.58 (`gate_sharc.GROUPS`).

## Report 11 (2026-12-12 14:45 ET; decided 2026-12-12 15:20 ET)

| item | decision | why |
|---|---|---|
| F30 FASCIA's strike floor under its real strikes; five patches with 24,000-50,000 instructions unchecked | **taken** (v0.58), in parts: (1) `EDGE_FASCIA` stays off; (2) **`DEAD_GATES`**: the deadline also checked after the exciters (before body A's coefficients), before body B and before the post stage, and body A's coefficients, body B and the post stage skipped on a met block (their output is the fade from the last sample anyway). 58 bytes of image. (3) The strike's expectation from the slot's own last strike (`STRIKE[t]`, in COST_PERC's free words): next, its own commit. (4) The scene (every audition patch at the latest entry, K 1.3 and 2): added with (3) | measured with the auditor's `audit_post.py` (below, once run) |
| F31 POST counts the voices behind FASCIA | **taken**: the measured-deadline proposal as written is withdrawn (edge.md); if it comes back, POST is measured inside the voice | the auditor's numbers |
| F32 POST at 0 at the start | **taken** with F31 (withdrawn) | |
| F33 "the last check" is not the check that fired | **taken** with F31; the check skipped once dead is considered with (3) | |
| F34 the strike test refuses, not the deadline; two edge.md lines wrong | **taken**: edge.md corrected; admission work moves to the strike's expectation (F30 (3)) | |
| Ask 2: 17 free words (COST_PERC's 16, GUARD+0x3C, RES_I) | **taken**: COST_PERC's words for STRIKE[t]; `test_guard_words` to check no object names the old array | |
| Ask 3: the raw TAIL reading beside the held one | **taken** for v0.58 (TAIL_R1 stored always, shown on the FUNC line) if the image has room; the tester asked about USB/Overbridge/effects | |

## Reports 12 and 13 (2026-12-12 18:29-21:15 ET; decided 2026-12-13 early)

Note: `audit_post.py`'s default `--gmode 2` is GUARD OFF (SAFE 0, LOOSE 1, OFF 2), not SAFE; the reports' tables are OFF's
unless they say otherwise. Re-measured here on both.

| item | decision | why |
|---|---|---|
| F35 the post stage's test ahead never corrects itself (a refused slot silent; `fsingle` fails on the tip) | **taken** (v0.58, `b778442`): `fascia.program.POST_AHEAD` off, the auditor's fix 1: no cost word; the deadline checked before SHIFT and FOLD and every eighth sample of WATR, WATR's bands skipped on a met block. 3f66b31's `post_gate` kept behind the switch | measured (OFF): the vibraphone at K 1, ENTRY 140-200K: 5 of 5 notes, 38 blocks heard, 0 killed (tip: 0 of 5 from 185K); K 1.3, 152-188K: 5 of 5, 38 heard; water glass K 1.6, 112K/124K: 5 of 5, 37 heard, ends -19,936/-20,285 inside P - TAIL (tip: silent after 2 blocks; no gates: +3,611/+15,611) |
| F36 a sounding voice's post stage not covered (six effects turned on in a note) | **taken** with F35, and **`guard.DEAD_RAN`**: a killed block keeps max(stored cost, what it ran), so a voice whose cost rose is left out after one cut instead of entered and cut every block | measured K 1.3, rise to 150/185/198K, six effects at block 13: OFF worst -14,987/-12,077/-3,594 (tip +25,670/+38,670); SAFE: one killed block, then left out (no time spent) |
| F37 POST_CAP never applied | **moot** with POST_AHEAD off (no cost word) | |
| F38 RESCUE_RANGE takes slow sounding orbits at RATIO 0 | **taken**, to try in the model and the DSP: the stillness counted over one period of the slower phase (never under 512); renders both ways for the owner | the owner's rule: at or below B3 every sample is v0.30's |
| FSTRIKE attacked (holds); FTAG vs JUNCTION's tag | **taken**: an assert that JUNCTION's record stays under 127 | |
| A9 the frame's machine word has one writer | noted; no change | |
| The scene (F30 (4)) must listen | **taken**: runner step f30 reports blocks heard; the F35/F36 scenes run with `audit_post.py` (OFF and SAFE) | |

## Report 14 and the correction (2026-12-12 21:00-21:50 ET; decided 2026-12-13)

| item | decision | why |
|---|---|---|
| CORRECTION: reports 11-13's `audit_post.py` tables are GUARD OFF | noted; OFF matters (the v0.57 announcement gives GUARD OFF as the workaround for a busy unit), so OFF's overruns stay in scope | |
| F40 the driven body (bow, breath) runs 33,000 instructions unchecked after body A's modes | **taken** (`62240d2`): the deadline every sample of `run_driven`, the rest of the block skipped once met. Room: fascia.asm moved 2 KB lower (`FSC_L2_LOAD` 0x200BB800, unused L2 between mverb's lines and the old start); the post stage's start and FOLD checks back | measured on `62240d2`: snare wires K 1.3 OFF, ENTRY 175K/190K: -16,502/-14,117 inside P - TAIL (before: +9,067/+23,616); SAFE refuses them. Runner chain green (contour fascia dkept fdead dstrike qr12 qwrap mixcut fkeep fchords guardmark f23 soak junction dcrush sanitize jorgan; no NEW memory) |
| F39 `emu_reselect.py` cannot hear a pick (track index, raw smoother, 16 ms hold) | **taken**, next: install the smoother model, read the note's slot from the trigger mask, a longer hold and the amp attack at 0 | the auditor's runs show every pick heard with those |
| A9 withdrawn | noted | |
| A10 f30 (SAFE) vs the F35 row (OFF) | answered: the F35 row was measured on OFF (the row says so); f30 runs SAFE, where a slot's first strike is expected at FASCIA_FLOOR (108,000) and refused from ENTRY about 115,000 at K 1.3. That is the tester's no-start margin, not F35; the next admission step waits on the tester's v0.57 TAIL photo. f30 to report a patch heard at no entry where its measured cost fits | |

## Reports 15 and 16 (2026-12-12 22:15 - 2026-12-13 00:40 ET; decided 2026-12-13)

| item | decision | why |
|---|---|---|
| 62240d2 checked (F40 holds; the move sound) | noted | |
| The assert: lane 0 ends by fascia.asm | **taken** (`22bfa05`): `dsp.py` asserts `SMEAR_LANE0_L2 + 0x4000 <= FSC_L2_LOAD`; the stale comments fixed | |
| F41 driven body: a met block's peak from stale OA | **taken** (`22bfa05`): `done_body` only while `dead` is 0 (the auditor's fix 1) | |
| F42 WATR: a met block feeds the level match | **taken** (`22bfa05`): the `acc` loop and the store of `g` skipped on a met block | |
| F43 FSTRIKE asks later strikes 1.25 x the first | **taken** (`22bfa05`): `guard.FSTRIKE_GROW` off, a kept FASCIA strike expected as measured (fix 1); its checks cut an under-guess | |
| F44 the block after a strike asked 1.25 x the strike block (in v0.57) | **taken** (`22bfa05`): `FSTRIKE_EASE` (a FASCIA strike block's cost eased by a quarter for the next block, as JUNCTION's) and `FASCIA_WHOLE` (a sounding FASCIA voice tested at WHOLE, fix 2). v0.57 carries F44; v0.58 fixes it | |
| `65d42e7`'s "heard" can be the note before | **taken**, next: judge a pick of ours by the slot's own `on`/`blocks`/`lim` from the DSP | |
| DEAD_RAN after a one-block rise (not run) | open: the auditor's next pass; if the voice stays out after the cost falls back, REST_HOLD's return or an ease is the fix | |
| RESCUE_PERIOD on the owner's patch: C3 unchanged; C1 20 ms later | noted; release notes to say three slow RATIO 0 notes now play as v0.30 (no rescue) | |
| The long task: alternate picks on v0.48 and v0.56 heard in an empty frame | noted; next with the frame tight | |

## Report 17 (2026-12-13 13:50 - 15:30 ET; decided 2026-12-13 17:10 ET, on `stab/v0.59`)

| item | decision | why |
|---|---|---|
| §1 stock's reverb core is dead: 3,888 bytes | **taken** (`b25c769`): `dsp.DEAD_REVERB`; the four functions' entries a trap (`JUMP (PC, 0)`), the rest zero; the stock bytes pinned by sha256; `sharc_memmap.py` asserts no instruction inside them runs in any gate part (`DEAD_CODE`; its control on `wr_mv` sees 8,228). 4,013 bytes free | the room budget stage 2 needs; a wrong entry stops the DSP silently instead of running into garbage |
| §2 guard rules' sizes (1,212 bytes together) | noted | stage 2 is paid by §1; the rules go only once stage 2 has made them idle |
| §3 fascia.asm duplication (identical leaves 286 B; loop scaffolding ~6 KB) | deferred | not needed now; the leaves first if the image fills again |
| F45 WHOLE never falls (FASCIA, and CONTOUR measured) | **taken for FASCIA** (`6d24d67`): `WHOLE_FALLS` (1/64 a tested block) and `WHOLE_BUMP` (a cut block's cost kept half again); runner step `fwhole` (the poke test) in the gate: back at block 46; control off: never | the other walk machines: stage 2's victim rule (a voice left out past REST_HOLD is ended) is the fix there, not an ease without a check inside the block |
| F46 JUNCTION strike asked the table against LIMIT | **taken** (`a40c878`): `junction.KEPT_HALF` (a kept strike expected at half); runner step `jkept` in the gate: CYMBAL 140,000 and HAT 160,000 4 of 4; control 0 of 4. The K 2 row (7,600 past HARD, inside P - TAIL): the walk's deadline is HARD; what runs after the walk (post stages, guard) is what HARD's margin to P - TAIL is for | the second step (the halfway credit after `expect` for JUNCTION and CONTOUR): next, with stage 2 |
| F46's other half: three busy frames end a ringing cymbal (STEAL_SHORT) | deferred to stage 2 | the one place the walk still steals; stage 2 owns stealing |
| §6/§9 stage 2 design points | taken as the design input: count a slot only if it ran last block; the victim from ORDER's end; a refused first strike measured once; steal on refusal, gated by a recent strike; stolen slots pass `gbefore` at the idle floor | the owner's rule stands (2026-12-11, option a): the oldest steals with a short fade |
| The OFF band note (OFF leaves a light late voice out where SAFE runs it) | noted for the release notes | |

## Report 18 (2026-12-13 16:56 - 18:25 ET; decided 2026-12-13 19:40 ET, on `stab/v0.59`)

| item | decision | why |
|---|---|---|
| §1 the dead core holds; the correction (init never ran under the hook) | noted | |
| F49 no gate part runs init with the core dropped | **taken**: runner step `deadinit` (init fresh on the build's stream, every dropped address hooked), its own gate part | 0 DSP bytes |
| §2 F45's retries: a -25 dB piece every ~30 ms; the runner's `grest` K 2.5 fails on them | **taken**: `PROBE_SILENT` (a cut block of a held FASCIA voice that was left out before it is zeroed: the try is silent; it comes back with CLICKLESS's fade in only on a block it runs whole). `grest` K 2.5 now asserts the deadline ends no block that is heard (a cut try is allowed, silent); K 2.0 still asserts no kill at all | the try is how a stale WHOLE learns the room; it must not be heard |
| §3 F46's band above (CYMBAL 163,000 to 190,000; HAT 185,000 to 209,000) | deferred to stage 2's strike measurement | the halfway credit after `expect`: next |
| F48 SILT's last-walked strike refused for good (Q-R-20) | **taken in part**: `SKEPT_HALF` (one helper `guard.kept_floor`) and `SILT_TRIG_ROOM` (30,000, SILT's floor, for TRIG_ROOM's 40,000); runner step `silt4` (a): track 3 starts 2 of 3 later notes (0 of 3 before). **Open:** a re-struck SOUNDING SILT slot is expected at its last cost x 1.25 (gbefore's grow), which the kept half does not reach: its note at block 62 is still refused | the strike measured, as FASCIA's and JUNCTION's are, under stage 2 |
| F47 SILT let in on a stale WHOLE, cut every block (a buzz) | **taken**: `DEAD_RAN_ALL`; `silt4` (b) asserts at most 2 cuts in blocks 25 to 49; `dkept` run with it | |
| F50 OFF leaves voices out at LIMIT that SAFE runs to HARD | deferred, recorded for the release notes | OFF's test is the testers' workaround; changing it is a behaviour change to make with care, after stage 2 |
| §8 the crackle candidate (a rested voice back 2 blocks in 34 under an alternating load) | open: a render first; then the gated return | |
| §6 / continued: stage 2's trial; `fc1817d` read | taken as `fc1817d` (FKEPT_HALF, STEAL_RELEASED) | |
| the STEAL_RELEASED x SHORT_STAMPS question | **taken**: the released test now precedes the SHORT_STAMPS override, so a released SILT or JUNCTION voice keeps STEAL_SHORT (3) | 0 bytes |

## Report 19 (2026-12-13 19:48 - 21:25 ET; decided 2026-12-13 23:10 ET)

| item | decision | why |
|---|---|---|
| §1 `fc1817d` measured: the steal fires only where the pair does not fit | noted | |
| The held half (F45's retry) | **taken in another form** (`0fe6f35`): PROBE_SILENT, WHOLE_FALL_SHIFT 8, RETURN_MARGIN; `grest` K 2.5 passes. The floor at the last measured WHOLE (one word a slot) is the cleaner rule: next, if a render of `grest` shows the remaining two-block return (one every ~110 blocks at K 2.5) | |
| OFF not covered by stage 2 | deferred with F50 | OFF's tests: after the release, with care |
| §2 SHORT_STAMPS reorder | **taken** (`0fe6f35`) | 0 bytes |
| F51 no released drum in any scene | **taken** (`0fe6f35`): `dd_frame(offs=)`, step `drel` | |
| F52 LOAD TO TRK assigns before delivery | **taken** (`1b7831a`): `lrpt_poll` also waits for `smp_lib_delivering()`. Not run in the ColdFire emulator here (no ColdFire bench in this container); the full gate's link steps run it | the ColdFire scene that triggers on the SAMP period: next |

## 2026-12-14 01:50 ET: F46 back out of v0.59

The laptop's gate (v0.59 run 1, `6205e5b`) failed at `jorgan`: the owner's pattern at K 2 (room under HARD) ducked a
chord note about 32 blocks at the drums' first hits. With `junction.KEPT_HALF` off (this tree, the runner): K 2 no duck,
the step passes. A kept hit let in on half its table runs one block late inside the burst of new strikes, and the held
chord's oldest voice meets the last resort twice and rests. **F46 deferred** to the next release, with the halfway
credit after `expect`, and `jorgan` as its acceptance scene; `jkept` stays in the runner, out of the gate's parts.

## Report 20 (2026-12-13 22:33 - 2026-12-14 00:35 ET; decided 2026-12-14 03:30 ET, on `stab/v0.59`)

| item | decision | why |
|---|---|---|
| §1 F47, the silent retry, F52's port hold | noted | |
| F53 a stolen SILT slot's cost word frozen; kept strike asked 0.70 x the note before's | **taken**: `KEPT_CLEARS` (`guard.kept_floor` clears a kept SILT strike's cost cycles, the stamp kept) | +30 bytes; `silt4` (a) now asserts every note |
| F54 `silt4` and `drel` pass on less than they say | **taken**: `silt4` counts a start only if heard on s+1..s+3 and still heard at s+8, and asserts every note; `drel` asserts each track's number of hits that start (today's as the floor) | |
| F55 RETURN_MARGIN turns a one-block dip into a 32-56 block hole | **taken in part**: the margin only for a voice out two blocks or more (`RETURN_MIN`, the auditor's trial, the same as this session's): a one-block dip is back the next block (measured: heard 10 to 12 where it fitted). After a rest the return still waits for WHOLE's fall (56 blocks against 32 after one busy frame): the two-block rule (fits now and fitted last block, a slot word) is **next release** | `grest` K 2.5 passes with it; the two-block rule needs a memory-map review |
| F56 Q-R-10: stock's INT TO MAIN | noted; the owner's check (INT TO MAIN = ON, cable in, record MAIN) goes on his to-do. The recorder's "INT TO MAIN OFF" sign: after his check | |
| §6 Q-R-19's candidate on all settings; the preview's level | noted; a render first | |

## Reports 21 to 25, the items still open (decided 2026-12-15 20:50 ET, on `stab/v0.60` at `926f103` + this file)

The laptop's second full gate of v0.60 (`926f103`) is running; nothing below changes that tree.

| item | decision | why |
|---|---|---|
| Report 21's A1 (render ahead) | **deferred** with `arch/ahead` | render ahead is parked until its three regressions (SILT's first strike late, the stock-identity part, drel's winners) are fixed |
| F62, F63 (render ahead) | **deferred** with `arch/ahead` | as A1 |
| F64 (a late block raises LIMIT; page slip) | **deferred** to v0.61, measured first | the late block the DSP makes itself, and on LOOSE, as the report's own next list; the calibration build (`cal/timing`, `docs/calibration.md`) gives the unit's own LIMIT and tail figures to set it against |
| F65 (a strike asked at its own record and cut: the tick) | **taken in part** in v0.60 (`1d724bf`, `d36fe2b`, `926f103`: FSTRIKE_SAME, a repeat of the patch last cut stays silent as v0.59); **the rest deferred** to the budget's stage 2 | a different patch on every strike (report 25's scene C) still starts and is cut; the fix is the patch's own dearest early block (report 24, section 4), not another guard rule |
| F66 (`stress` reads the last block only) | **taken for v0.61** (runner only, 0 DSP bytes) | keep the worst block of each scene and check that; the line chosen with the worst block in view (0.8 fails `926f103` at 0.804; HARD + P/16 is the report's candidate). Not in v0.60: no test edit while its gate runs. The other steps of the same shape read one by one with it |
| F67 (after a cut, the slots behind are walked past HARD) | **deferred** to the budget | the per-slot split (the cut's lateness against the left-out path) first, as the report says; 1 to 2 % of a frame on single blocks of an extreme scene, not a unit risk on what is measured |
| Report 25 §5, sample output guard: 8 against 64 | **deferred** to v0.61 (TAKEN-2026-12-15 in the bench) | the tighter clamp with a scene that shows stock's chain past 8 first |

## Report 26 (2026-12-15 19:18 ET firing; decided 2026-12-15 21:10 ET, on `cal/timing`)

| item | decision | why |
|---|---|---|
| §1 (ii) `0.60-t1` collides with the render-ahead test build's gate branches | **taken**: the calibration build is `0.60-t2` (`48a3afa`) | |
| F68 TIMING keeps a running largest for the costs only | **taken** (`48a3afa`): six running words (skips ORed, least LIMIT, largest entry, least headroom, largest tail, packets), set back by each reply; `link16` checks them | 0 DSP bytes |
| F69 the page's channel check takes the largest, not the rise | **taken** (dn2mk2 `calibrate.html` cal-2): the slot that rose by more than 2,000 cycles | |
| F70 a slot's cost word stays FASCIA's once the slot carries a stock voice | **taken** (`48a3afa`): each slot's first byte of its 153-byte sound block in the reply, as data; the reader uses it once its meaning is checked against a run. The DSP-side zeroing not taken (image bytes, not needed for this) | |
| F71 the scenes overlap | **taken** (cal-2): before each scene the page waits up to 8 s for every slot's last cost to come back within 1,500 cycles of its idle figure, and records whether it did; the summary keeps the first poll's largest (strike) and a late poll's last costs (steady) for the fit | |

## Reports 27 and 28 (2026-12-15 19:47 ET and the 19:17 ET firing with a message; decided 2026-12-15 21:35 ET)

| item | decision | why |
|---|---|---|
| Report 27's corrections (F67 was mostly the hooks; F66's worst block 0.795 clean) | noted | |
| F72 the memory clock counts the runner's model-compare hooks | **taken for v0.61** (runner only), in the same change as F66: `counts["nohook"]` at every memory-clock site, then `chords`, `cost`, `rcost`, `fcost` and `stress` read again on the clean clock before their lines are trusted; a unit test that hook accesses on the clock are zero | not during v0.60's gate; it moves which voices play in `stress`, so it needs its own step-by-step runs |
| F67 restated (a cut voice runs ~23,100 cycles more) | **the trial `DEAD_SKIP_OUT` taken as a v0.61 candidate**, behind a switch, after `fascia`, `fsingle`, `qr12` and a render on it; a check at the head of the voice (the 58,574 with none) with it; the flushes' share deferred to the budget | 5,940 cycles for 3 instructions; the cut block's output is the fade either way |
| Report 27 §3: LIMIT's largest | **taken** on `cal/timing`: the running words keep LIMIT's largest in place of its least (the least is the FUNC line's `smp_limit_lo`); `cal_read.py` prints P = (LIMIT + TAIL) x 8/7 per scene for F64's band | 0 DSP bytes; the reply stays 128 |
| Report 27 §3: replays on the clean clock | **taken** (`docs/calibration.md`) | |
| F73 `DRIVEN_PIPE` loops 2^32 times on a body with n = 1 | **taken** on `perf/driven`: the loop is skipped when the count is 0 (`ifz`, +1 instruction; R9's flags reused), so n = 1 runs the peeled mode only, as the serial loop. The poke scene (n poked to 0 and 1 mid-note, every block returns) goes into `fascia`'s runaway part with v0.61 | the clamp stays at 1 so the copy loops are unchanged |
| Report 28's saving (8,218 cycles a block, one bowed voice) | noted; `fsingle` and `stress` on the merged tree before v0.61's gate, as the report asks | |

## Report 29 (2026-12-15 23:52 ET firing; decided 2026-12-16 07:30 ET, on `stab/v0.61`)

| item | decision | why |
|---|---|---|
| F74 a marked patch's strike asked 62,500 more than its sounding voice | **taken**: fix 1 (`b26aef8`), the marked strike asked WHOLE - (HARD - LIMIT)/2, so its test is the sounding voice's; the trial's MAX left out (HARD never under LIMIT) for fascia.asm's span | |
| The trial's WHOLE_SLEW | **taken** (`75866b8`, `guard.WHOLE_SLEW`): fsingle 118,700 'every' rows 7 of 7, 0 cut pieces, as the trial measured | FSTRIKE_SKIPCUT and the 1/64 fall (FSTRIKE_SAME_FALL) kept behind switches, off: with the slew WHOLE no longer takes the overlap spike, and their bytes paid for it |
| The pair row (the held vibraphone gives way) | **taken as the owner's rule**: a note that does not fit takes the room; the held voice is paused, never ended (D1 'keep'). The row now asserts every vibraphone block is its run alone's or silent (never crushed). D1 is on the owner's to-do | |
| Q1: end the old voice with CLICKLESS's fade at a VOICES-1 retrigger | **deferred** to the budget's stage 2 | the overlap block is paid once a note; with the slew it no longer silences anything |
| The DN2 mk2 handoff (2026-12-16) | STRUCK_FORGIVE (`014842a`) taken; JUNCTION's table given a way down (`JSEED_DOWN`, `704dea1`, 3/4 then 1/2; jorgan passes); VERIFY's chunk to be measured; the type-change charge asked of the auditor | |

Regression on the slew tree (`stab/v0.61`, SAFE): unit (guard, junction, fascia, sampler: 264 passed), fsingle, jorgan,
fascia, dcrush, dstrike, dkept, dstress, junction, drel, dhold, dtail, fwhole, fsteal, silt4, stress: all PASS. jkept
(not a gate step while F46 is open) 2 of its 6 rows short, as before F46.

## Reports 30 to 33 (2026-12-16 13:47 ET to 2026-12-17 00:45 ET; decided 2026-12-17 00:40 ET, on `perf/fascia-lean`)

| item | decision | why |
|---|---|---|
| F75 the calibration page's load scenes dropped every FASCIA note from `load_fm_4` on | **taken** for the page's next version: the `cc_*` scenes run before the load scenes, and `cal_read.py` says when a scene's FASCIA notes were dropped | the page's order, not the firmware |
| F76 "velocity 127 ~133,000" is a kill's bumped word | **taken**: `cal_read.py` marks a window with KILLS +1 as a kill's word, not a cost | reading only |
| F77 the unit's retrigger costs ~19,000 more than the runner's | **deferred**: two page scenes on the unit (no note-off / note-off 50 ms before) to measure it; on the owner's to-do | needs the unit |
| F78 one vibraphone alone silent on SAFE from 12 stock slots (P/16 margin) | **deferred** to the budget's stage 2; P/16 kept (the unit's tail jitter 8,944 is real); release notes say it | a margin cut needs the stage-2 admission with it |
| F79 a VOICES-1 retrigger's strike recorded on S+1 (the old voice's last block) | **deferred** to stage 2 (it is on v0.61 too; not a unit risk; the lean tree is no worse: report 33's pair at the unit's figures fails on both trees). The fix wants a per-slot "struck this block" from the walk, a word in the guard's L2 bookkeeping and its memmap entry | code room 280 bytes; designed with stage 2's admission |
| F80 lean: a TUNE step in a held note is a full block (+12,855) | **deferred, documented**: lean's lean pass sets `prev` to the new s2/sw, so a TUNE move must stay a full block for `retune()` to hold the amplitude. A held lean vibraphone at ENTRY 198,000 plays and a step can cut it; v0.61 at that ENTRY plays no note at all (F78), so it is not a regression against the release. A cheaper retune (prev kept on lean blocks) is a model change for stage 2 | model change |
| F81 lean: POS moved in a held note acts at the next strike or retune | **accepted, documented** (`docs/stability/fascia-lean.md`) | POS shapes the strike; a held note's POS move was 12 dB under the note on v0.61 |
| F82 a slot's first strike asked a constant (starts only while ENTRY <= 166,366) | **deferred with F79** (the auditor: a lower floor wants F79's fix with it) | |
| Report 33: stage 6 in order; LATE_FAST: WHOLE does not fall on late blocks (no lock-out, measured) | noted | |
| Report 33: DEAD_SKIP leaves DC/level/click state a block old (0.7 % decaying offset, OFF) | accepted | under the cut it follows |
| Report 33: on OFF a met block's return starts at full level with no fade-in | **deferred** (a `died()` flag reusing CLICKLESS's ramp; code room) | OFF only, and SAFE inside REST_KEEP |
| Report 33: `fsingle`'s pair once more at K 1.28, TAIL 348,000 | **taken** (runner only) with the next runner change | test gap |
| Report 32: `test_v049` and memmap don't know `FSC_TABLES_L2` | **taken**: test (`perf/fascia-lean`); the footprint from a full memmap run of every gate part on the lean tree (running, `/home/claude/lean/l3.sh`) | gate step |
| Report 33: the crossing ledger's L2-tables row | answer: the lean branch's `L2_TABLES` copies FASCIA's tables and the walk's sine to L2 once (`fbee4ec4`) | |

## Report 34 (2026-12-17 00:25 ET firing; decided 2026-12-17 08:00 ET, on `perf/fascia-lean-f79`)

| item | decision | why |
|---|---|---|
| F79's fix (trials 1 and 2) | **taken** (`3a688176`): `F79_STRUCK` (FP.strike sets FSTRUCKW 0x200a7444; gafter's struck() reads and clears it for FASCIA's stamp) and the measured record asked against HARD (fascia_floor, without the MAX: HARD is never under LIMIT) | the auditor's rows: clean at 166,000 and 174,000; the pair's cut snare refused, the vibraphone kept |
| F83 the floor - P/8 raise on FASCIA's trigger block, every mode | **taken, wider than trial 3** (`F83_NO_RAISE`): no raise for FASCIA in any mode, OFF included: FASCIA's record decides and its in-voice deadline checks cut an under-guess, so OFF's promise (no strike runs past the frame's end) is kept by the deadline. This also answers the report's OFF row (OFF asked the floor whatever the record said) | it saves the raise's bytes instead of spending 28 |
| The room (126 bytes wanted, 24 free) | paid by: fade_lasts back to two samples a pass (count in R10), the walk's last type test an unconditional jump (FSC_FIRST tested FASCIA first), the flushes out of `alive()`. fascia.asm 162,554 (6 under the span's limit). No rule retired | |
| The scene that holds it | **taken**: runner `fretrig` (into the gate's list): the vibraphone every 16 blocks, K 1.28, TAIL 348,000, ENTRY 166,000 then 180,000 from block 30 | |
| The size table (section 3) | noted for stage 2's pricing | |

## Report 35 (2026-12-17 13:47 ET firing; decided 2026-12-17 18:10 ET, on `perf/fascia-lean-t2`)

| item | decision | why |
|---|---|---|
| Report 34's F83 row out of date (the raise came back on OFF in `4b520656`) | noted: `4b520656` kept OFF's raise for `gfloor` (b) and QA B1's rule; F84 below replaces it | |
| F84 OFF refuses a FASCIA retrigger SAFE plays | **taken** (`F84_OFF_MIN`), in four instructions instead of trial A's five: R11 = R9 & GMASK, raised to floor - P/8 on OFF's trigger block, then R9 = min(R9, R11). OFF never asks more than SAFE; QA B1's rule is held by the in-voice deadline (the report's rows: the latest end 35,003 before P - TAIL). `gfloor` (b)'s strike run pokes HARD beside LIMIT (as (a) does); `fretrig` runs SAFE and OFF | +4 bytes, paid with FSC_FIRST off (6 bytes; about 27 instructions a FASCIA slot a block back) |
| F82 a slot's first FASCIA strike asked against the halfway line | **taken** (`F82_FLOOR_HARD`, trial B): the five instructions after the choice, so the floor is asked against HARD as a record is. 0 bytes | the report's runs: first note starts to about 177,600 (from 166,400) |
| Poke rows (FSTRUCKW recovers in a block; a STRIKE poked to 200,000 refuses a light patch at 180,000 while the load stays) | noted; the second is F82's edge reached another way, for stage 2 | |
| fstress B at 0.795 (0.797 on t2) | noted: the margin is thin; any instruction on a met block's path must be paid back there | |

## Report 36 (2026-12-17 19:47 ET firing; decided 2026-12-17 22:30 ET, on `perf/fascia-lean-t2`)

| item | decision | why |
|---|---|---|
| Report 35's F84 sentence ("a first note and a capped record still get 24,667") | noted, corrected by the auditor | |
| F85 on OFF a FASCIA strike is asked nothing (the raise unreachable) | **taken, way 1** (trial C): `_mask_only`'s FASCIA branch is R11 = R9 & GMASK; R9 = min(R9, R11); the dead raise out (-20 bytes); FSC_FIRST back on. OFF asks a FASCIA strike nothing and its in-voice deadline holds the frame (every OFF row ends inside it). The heavy-patch rows on OFF (a strike that cannot fit cut each block until the next note) are F50's, for stage 2 | way 2 needs 12-20 bytes in gbefore the span does not have; fascia.asm 162,546 (14 free) |

## Report 37 (2026-12-17 22:45 ET firing; decided 2026-12-18 02:30 ET, by the Claude Code build session on `fix/f86-jfall`, then `perf/engines`)

| item | decision | why |
|---|---|---|
| F86 on SAFE a JUNCTION HAT or CYMBAL plays its first hit and then none (the measured record never falls while refused) | **taken, trial E** (`guard.JFALL`, on; False = v0.61's record), in **two instructions instead of three** (+8 bytes, not +18): in `skipped()`'s `jseed` `step()` the record's cost falls by cost >> 3 unconditionally and the store moves after the seed's `cost < 2` increment. A seed (1, 2) has cost >> 3 = 0, so its path is v0.61's; a measure falls an eighth each refused block (no borrow out of the cost bits). `fascia.asm` 162,554 (6 free). New runner step **`jhatk`** (in the gate's list): HAT at ENTRY 150,000 and CYMBAL at 130,000, K 1.28, TAIL 348,000, SAFE, a hit every 16 blocks: every hit starts, the third and fourth on their trigger block, the part ends by P - TAIL; control (each block's fall undone = v0.61's record): 1 hit of 4. A start is read from the STRIKE record (a run re-measures it) and the track heard, as the report asked: block peaks of a noisy hat show no onset | the report's rows reproduced to the cycle: HAT 2, 2, 0, 0 blocks late, the repeat's record 35,676; CYMBAL 51,473. Runner on the fix: jhatk, jbusy (its control holds: E alone does not touch the seed), jorgan, dcrush, drel, junction, dstress, dhold, dtail, dstrike, dkept, fstress (A 0.517, B 0.795: unchanged), stress all PASS |
| Trial D (the halfway credit after the table/record, +26 bytes) | **deferred to stage 2** | no room (6 bytes free after E); with E the band left is "one block late" between the repeat's line and the seed's, not silence; D also turns `jbusy`'s control off as a control |
| The third change (JUNCTION's floor in `gbefore` at the slot's own record) and the "measure without the quarter" variant | **deferred** (stage 2 / the engine work's room) | each needs `dcrush` at K 2 as its acceptance scene and room the span does not have |
| The harness limits (JUNCTION's K on a unit not measured; ENTRY constant in a run) | noted | |

## Report 38 (2026-12-18 01:51 ET firing; decided 2026-12-18 09:50 ET, Claude Code, on `wip/engines` -> `perf/engines`)

| item | decision | why |
|---|---|---|
| F87 `jhatk` reads a start from a changed record (a repeat measuring the same is missed) | **taken**: a start is the first block from the trigger on which JUNCTION's strike routine `j_trig` was entered (the emulator's PC count at its entry, read at each block's start) and the track heard; the record test is gone. A KICK row at 150,000 added (its repeats measure alike) | the rows reproduce the report's tip table to the block (HAT 2, 2, 0, 0; CYMBAL 2, 2, 0, 0; KICK 1, 1, 0, 0); the control still bites (1 of 4) |
| F88 on SAFE no JUNCTION type starts above ENTRY ~168,200 (the walk's JUNCTION_FLOOR less the credit) | **taken, as trial H** (G + D + F + the floor at 26,500), built behind the trial's switches on `wip/engines`; turned on only after `jhatk` (with rows at 170,000 and 185,000 and controls moved), `jbusy` (control moved), `dcrush`, `jorgan`, `gfloor`, `fretrig`, `fsingle`, `fstress`, `memmap` and the image size pass, plus the report's own ask: two JUNCTION voices with a held FASCIA note at K 1.28. Not in v0.62 unless all of that is green before its rc; else 0.63-t1 | 12+ stock slots on the owner's line silences every JUNCTION drum on SAFE (OFF plays them): a real player-facing fault. The room is there now (330 bytes free after the engine work's step 4) |
| F89 a p-lock on a tag knob on alternate steps makes every hit cold and two blocks late | **deferred** to stage 2 / the engine work (the `min(table, 1.5 x record)` ask on a knob-only tag change; HIT_CACHE's second entry) | timing (1.45 ms late) and DSP time, not silence; needs its own scene (`jhatk` with the panel alternating) |

### F88's trial H, measured switch by switch (2026-12-18 ~16:30 ET, Claude Code; branch `trial/f88-h`, ~/dn2/rift-h)

Rounds of jorgan, drel, dstrike, jbusy, jhatk (with its 170,000/185,000 rows) and dcrush, one switch set each:

| switches on | regressions (jorgan / drel / dstrike / jbusy) | jhatk's busy rows (HAT 170k, 185k; KICK 185k) |
|---|---|---|
| HALFC_WORD (G) | none | 0 of 4 starts |
| JNOQ (F) | none | 0 of 4 |
| JFLOOR_LOW (the floor at 26,500) | none | 0 of 4 |
| G + JHARD (D) | **all four fail** (K 2 chord ducks; t2/t4 restart; CYMBAL controls left out; jbusy's control bites) | 0 of 4 |
| G + D + F | all four fail | 0 of 4 |
| G + F + FLOOR (all but JHARD) | none | 0 of 4 |
| all four (12-18 morning) | all four fail | every hit starts |

**F88: deferred** (not in v0.62, nor 0.62-t3). The busy rows start only with JHARD and the floor together, and JHARD
alone causes every regression. Question for the auditor: what JHARD changes that ducks jorgan's chord at K 2 and
restarts drel's hits, and whether the floor's credit can reach 185,000 without it.

## 2026-12-19: 0.62-t3's FASCIA decision, and the fresh-eyes session's F3 (for the auditor)
- **L2_TABLES off in 0.62-t3** (731a9dd5): a tester's unit had FASCIA silent on 0.62-t1 and sounding on v0.61. In the
  emulator: the stale-copy case is reproduced and healed by L2_REFRESH (runner l2stale, in the gate), but the tester
  came from v0.61 with identical link data; the uninitialized-read traces of a FASCIA run are the same on t1 and v0.61;
  the copy room is zero-loaded. Off = v0.61's read path, fstress unchanged (A 0.517, B 0.795). L2_REFRESH stays behind
  the switch. The copy comes back only after a unit confirms t3 and the cause is found.
- **F3 (fresh-eyes): a FASCIA strike admitted on FASCIA_FLOOR, met by the deadline on its own strike block, then lost.**
  Reproduced on t3's tree with `GM_PROBE=1 GM_N=48 --steps guardmark` (1eb694c6): of sixteen snare strikes at K 3, slots
  2, 4, 6, 8, 10, 12..15 are never heard in 48 blocks (KILLS 7, DROPS 3). Not FASCIA's died(): with DEAD_RESUME the voice
  is not ended (tried a FASCIA-side re-arm, STRIKE_REARM: no change, reverted). The loss is in the guard: after() makes
  a killed slot's cost dear (DEAD_COST/WHOLE_BUMP), the slot is left out block after block, and the note is dropped.
  Open, for the auditor's next pass: a voice the deadline meets on its strike block has made no sound; should its cut
  strike cost (what it ran) be kept dear, and should it be kept (KEPT) rather than left to drop? Cheaper strikes
  (TWIN_FAST) move this loss onto the strike block where guardmark's check looks.
- **lsoak at K 1 (the fresh-eyes F2), 2026-12-19:** its model check now excuses only by-construction blocks (left out
  or cut by the guard; a new machine not yet struck; the guard's fade-in), each counted. 1,000 blocks, seed 1: every
  stability check passes; one open case, not excused: **CONTOUR track 3, blocks 569-599, voice word 0 (model 0, DSP 1)**,
  output 0 on both, starting the block after the guard left that released voice out twice. Reading: left-out blocks
  count toward its quiet rest, so the DSP rests it with 'on' still set where the model, running it, ends it. Silent; a
  new note wakes it. For the auditor: should a left-out block count as quiet?
- Fresh-eyes items taken on wip/f3 (each its own commit, runner-checked here): TICK_L1 (6d7366b6), STRATA's floor
  61,000 (a460c4e4: fsingle FS_MACH=STRATA starts 8/8 at ENTRY 140-160K where 108,000 started none), VMIRROR/OSC_REG
  (7753428a), SKIP_SILENT (d17fd606).

## 2026-12-19 (midday): reports 41 and 42 (`e542f3df`, `47da3b02`)

| item | decision | where |
|---|---|---|
| F91 (the sample reader's L2 copy taken once, never refreshed; since v0.49) | **taken, the protocol way**: `link.c` `LINK_UNREADY` sends READY's 512 bytes as zeros before the tables, and the walk's entry (`fascia.program.READY_CLEARS`) clears the reader's L2 flag (and FASCIA's, with `L2_TABLES`) on any block READY lacks its magic. A copy taken from another firmware's words is thrown away by RIFT's own send. Runner step `l2unready` (gate). Trial J (a third refresh region) declined: its 70-block cycle gave the loud half-old notes report 41 measured, and the protocol makes the first copy right | wip/f3 |
| F92 (the refresh word, negative) | **taken**: `L2_KW_CLAMP` (only emitted with `L2_TABLES`, off in 0.62-t3; there when the copy returns) | wip/f3 |
| F93 (a FASCIA strike cut on its own strike block is silent for its note) | **taken, trial K as given** (`STRIKE_AGAIN`, `STRIKE_LATE` 4, `guard.CUT_STRIKE_NEAR`), all on; `fascia.asm` 161,418 with the F91 part. Runner step `fcut` (gate). The SKIPMASK mark in `killed()` deferred: guardmark passes without it | wip/f3 |
| F90 (lsoak at ENTRY 0 and the whole frame) | **taken for the next lsoak run**: ENTRY and TAIL at the unit's figures (runner only) | next |
| report 41 section 3 (the stale-copy cause not excluded for the tester) | **agreed**; the question to the tester and the five-minute unit check go to the owner (bench TODO-owner). 0.62-t3 stays copy-off either way | bench |
| report 40's trial I | still deferred (waits on D1, the owner's STEAL_HELD answer) | - |

## 2026-12-19 (afternoon): the owner's D1 answer, and Q-R-29

- **D1: STEAL_HELD on** (owner, 2026-12-19: "yes": a new note that does not fit may end the oldest *held* voice with
  the short fade). `guard.STEAL_HELD = True`. Report 40 measured it (a held vibraphone beside HAT and KICK at ENTRY
  150,000: stolen at block 12, every drum hit starts, worst end 273,907, KILLS 0). Its cosmetic note (SKIPS counts the
  stolen slot for ~97 blocks) deferred: the FUNC line only. Report 40's trial I stays deferred to the next pass.
  **Narrowed** (`STEAL_HELD_OTHER`, on): a held voice is stolen only when the last strike block struck *another*
  slot (`LASTBITS`). On as first written, guardmark's STEAL scene lost its only, held bell two blocks after its own
  strike, with no new note needing the room: not what the owner was asked. 22 runner steps pass with it (`258670ac`).
- **Q-R-29: a PLAY take starts at the PLAY press** (owner, 2026-12-19). `rec.c` `REC_PLAY_PRESS` sends `CMD_GO` (11)
  on the sequencer's stopped-to-playing edge while a take is armed on R.STRT PLAY; the DSP
  (`sampler.program.PLAY_GO`) starts an armed PLAY take on it. Armed while already playing: the first note, as
  before. Checked by `emu_coupled_rstrt.py --press` (the pattern's own notes kept from the DSP until ours).

## F90 measured: unit lsoak, 3 x 1,000 blocks (2026-12-19, 16:50 ET; tree e9866b7d)
LSOAK_UNIT=1 (TAIL 348,000, ENTRY 120,000..185,000 with a busy 215,000 now and then, K 1.28): every sample finite, nothing
wiped (BLOWN 0), the calm coda heard on every RIFT track. **The frame check fails on a few strike blocks**: seed 1 SAFE
7 blocks of 1,000 past P - TAIL (worst 339,926: +21,259 cycles, +6.7%), seed 2 SAFE 4 (worst +1,184), seed 1 GMODE 2
3 (worst +8,015, kills 253). Every block past the line had a strike in it, at ENTRY 150,000 (none at the busy 215,000):
seed 1's blocks 20 (tracks 9, 12 struck), 27 (11), 68 (15), 100 (0). **Open: a strike's first block can still cost
more than the guard's admission left room for, on the unit's figures.** Next: which machine each over-line strike was
and its estimate against its cost (lsoak now prints each block past the line), then the auditor's view (fired with this).
- (17:55) The over-line strikes, by machine (seed 1, blocks 0..100, lsoak's new report): block 20 ORGAN (t9) and SPALL
  (t12) struck together, 15 RIFT tracks sounding, ends 325,153; block 27 FASCIA (t11) alone, 14 tracks, 339,926; block 68
  FASCIA (t15) alone, 15 tracks, 338,883. Leads, not yet tested: (1) `guard.FKEPT_HALF` asks a kept FASCIA strike at half
  its floor, so a strike admitted near the line can overrun by about half a strike (the +20,000 seen); (2) the deadline
  is read after samples 8, 16 and 24 only: a strike's setup before its samples (coefficients, tables) is not under it.
  For the auditor (fired with SILT's change): which of these, and whether P - TAIL on the unit's figures is the line
  the guard should hold or the deadline's 0.75.
- (19:05) Lead 1 tested and **ruled out**: FKEPT_HALF off (a trial, not kept), seed 1's blocks 0..100: the same three
  blocks past the line, 338,802 / 334,234 / 338,832 (block 20 worse). Every over-line end sits 15,000-20,000 past
  P - TAIL whatever machine struck: the question is where the guard's limit and the deadline sit against P - TAIL on
  the unit's figures (TAIL 348,000), not one machine's estimate. Asked of the auditor (fired 18:50 with 306447c6).

## Reports 43 to 45 (decided 2026-12-20, 04:20-05:10 ET, while 0.62-t4's gate re-ran)

| item | decision | why / where |
|---|---|---|
| F90 (report 44's answer) | closed | the over-line strike blocks were lsoak's moving MARK0, not the guard; FKEPT_HALF ruled out by trial (60b8a3b4) agrees |
| F98 (SILT's long release rests a short note unheard; report 45: 100 ms TREMO/SWELL silent) | **taken**, trial M | `silt.live.SEED_LVL` (18dc7dd2): the follower seeded at 1.0 at each note; +12 bytes; silt's new scene bit-exact, heard; seed off silent |
| F94 (STRIKE_AGAIN loses a note-off between cut and second strike) | **taken**, trial L | `fascia.live.OFF_AT_NOTE_ON`: released cleared at the trig, not the strike |
| F95 (a cut retrigger strike fades from the old note's last sample: a click) | **taken**, trial L | `fascia.program.ZL_AT_STRIKE`; +10 bytes with F94; fascia (bit-exact), fkeep, fcut, fretrig, fstress (A 0.657, B 0.558 unchanged) PASS |
| F96 (STRATA, CONTOUR cut a ringing note dead on a retrigger) | deferred, then **taken** (the owner, 2026-12-20: "Do the fade"; 0.62-t6) | `strata.live.RETRIG_FADE`, `contour.live.RETRIG_FADE`: the old sound one more block under a ramp, as ORGAN/FASCIA do |
| F97 (a stolen slot refused every block until room: SKIPS counts it) | deferred to stage 2 | no sound; the counters only; stage 2's admission tests a stolen slot at IDLE_FLOOR |
| F99 (D1 ends a held note that would fit 2-4 blocks later, a 6-8k ENTRY band) | deferred to stage 2 | no unit risk; trials P and Q measured, neither helps; needs a sum at the steal (stage 2) |
| trial N (the period band's upper end) | deferred | a question more than a fix (the auditor's own words); with stage 2's clock work |
| report 40's trial I | deferred | unchanged |

## Reports 49 and 50 (2026-12-20), decided 18:10 ET, into 0.62-t7 (c9a507fd)

| item | decision | why |
|---|---|---|
| F102 (a saved LIGATURE track ran FM Tone's engine with LIGATURE out; ligoff could not tell) | **taken, trial V** | 0 bytes of DSP code; the lookup keeps the silent slot for every walk type out of the build; ligoff now checks the slot |
| F103 (the identity on BOUNCE's buffer directory) | **taken, trial W** | one constant; dspid now writes every buffer-directory half first and still gets the build's sums |
| F104.1 (dspid pokes the identity; no step asks a DSP booted from the file) | deferred | the unit test reads the image's span; the runner's init writes its own test pool over the page. With F104's next pass |
| F104.2 (no box: 2, 4, 0/1 indistinguishable) | **taken** | FUNC on RIFT SETTINGS: the bottom line reads DSP ID n unless 2 |
| F104.3 (stock -> RIFT: a stock DSP never answers, no box) | deferred | every emulator step boots with no DSP (the RAM check times out): a box on 4 would need its own handling there; the FUNC line's DSP ID 4 covers diagnosis meanwhile |
| report 50 section 4 (stale L registers) | noted | does not single out FASCIA (stock breaks too); the owner's answer (did the FM tracks play?) decides; the walk's L-register zeroing held until then |
| F100, F101 | open | unchanged; with stage 2 |

## Reports 51 and 52 (2026-12-20 evening and night), decided 23:10 ET, into 0.62-t8

| item | decision | why |
|---|---|---|
| report 51 section 1 (the F102/F103/F104.2 port checked) | noted | nothing against it |
| F105 (a cut FASCIA strike's record outlives the knob: SAFE refused 3 to 12 notes after FORM was back; the owner's t4 unit report) | **taken, trial X** (`fascia.program.FP_FORM`, on) | 44 bytes; FORM's quarter in the panel fingerprint. `fformkill` (now a gate part): on SAFE 6 of 6 notes after FORM is back start (control, FP_FORM off: 3 of 6); OFF 6 of 6 both |
| report 51's option A (the same-patch WHOLE eased on silent blocks: any knob) | deferred | unbuilt; the general answer. With stage 2 / HEADROOM |
| report 52 Q2 (fformkill as a gate step) | **taken** | K 1.33 (where this patch's strike fits at FORM 0 and not at 78), TAIL 349,000, ENTRY 20,000; FORM back at block 76; SAFE and OFF |
| report 52 notes 1, 2 (the probe's cost column and printed limit) | **taken** | the walk's cost word (masked: a tag above bit 20); HARD printed beside P - TAIL |
| trial Y (FSTRIKE_SAME_FALL) | declined | the auditor's own reading: a tick on every note while FORM stays |
| the heavy patch's strike not fitting a free frame (225K at K 1; body_init 27.7K of it, two bodies) | deferred to HEADROOM | a cheaper strike (the second body's setup in the next block) changes the sound by a block; waits for the owner's exact patch |
| F106 (SILT's "--" wrong for QUAL and DIST outside MODE SOLO; POS on SKIN BOW) | **taken, widened** | the mask keyed on MODE too; `test_silt_inert` on five random panels found DIST live in every MODE too: marked only QUAL (SILT, SOLO) and POS (FLUID BOW, not SWARM) (70150431) |

## Report 53 (2026-12-21) and the 0.62-t7 gate's harness faults

| item | decision | why / where |
|---|---|---|
| F107 (POS on FLUID BOW live with DENS and ROUGH up) | **taken** (0.62-t9, badaae76) | the mark out; `test_silt_inert` draws knobs from (0, top, anywhere) and names the DENS/ROUGH 127 panel (the old mark: 3 failed); `test_fluid_bow_pos_is_live`. t8 (in its gate) carries it as a known issue |
| F108 (JUNCTION's MEM, HAT's network marks wrong) | **taken, widened** (0.62-t9, 6355ff77) | MEM, PNCH, TOPO, INJ, JUNC, PICK, PITCH, RAIL, SLEW unmarked; `test_junction_inert` (two hits, PROBE 127 and extreme panels) also found **BEHV** live with PROBE 127 (0.17 of full scale): unmarked. Only CYMBAL's POL keeps "--" (bit for bit). The gate's JUNCTION step checks every HAT and CYMBAL page by the dash's shape |
| report 53 Q1 (the 26 dB-down tick a note under a FORM LFO across two quarters that do not fit) | accepted for now; the scene and option A deferred | a patch that does not fit; a quiet tick beats v0.61's silence after the first note; revisit with the budget's stage 2 |
| report 53 Q2 (`jaudit.py`) | answered | Q-R-34's audit script was session scratch and is not kept; it rendered one hit per panel on `live.Voice` at the default PROBE, which explains MEM outside HAT and the PROBE-gated controls; HAT's MEM on the first hit it should have seen: a slip of that audit, now held by `test_junction_inert` |
| 0.62-t7's gate (R.STRT PLAY coupled: never armed) | fixed in the harness (wip/t8 92d5abf5, 488a14cb, 7b04ec1d) | the link's boot now waits for the DSP identity: a scene that preset smp_dir_ok before it had it undone (`Coupled.wait_booted`, R.STRT and THRES only: FLEX-lag's timeline breaks with it); the runner's test pool kept over the identity words; R.STRT presses PLAY once the ColdFire reads armed (+7 periods on t7, the scene's fixed 6 had been t6's). No firmware fault; `DSP_ID = False` compiles again |
| HEADROOM 1-F (the budget's admission replayed) | recorded (wip/headroom-1f, RESULTS.md) | stealing held voices (D1) sounds 96-99.5 % of hostile strikes; the fade must free its room at once (asked of the auditor, 06:40 firing) |

## Report 54 (2026-12-21, HEADROOM 1-F checked; the steal's ending)

| item | decision | why / where |
|---|---|---|
| note 1, carry (a voice the budget keeps sounding priced at 0 where today's guard left it out) | **taken** | `headroom_admit_sim.py` default; the soak's held row 9 -> 16 blocks over the line; RESULTS corrected ("no worse than today's" withdrawn: 9 against 3 on seed11) |
| note 2, recorded (strike priced at its own block's cost) | **taken** as `--recorded` | the DSP cannot know it at the trig; stage 2 prices strikes per F25 |
| note 3 / Q2 (does a refused trig end the earlier note?) | **answered: no** | stage 2's design: the earlier note keeps sounding (budget.md); the replay now models that (released-only then 151 blocks over on the soak) |
| point 3 of step 1 ("the fade's cost is the crux") | **withdrawn** | today's steal frees at once (`fade_lasts`); fade 8 modelled nothing built |
| Q1 / section 4 (a real fade only when the clock has room) | **taken into stage 2's design** (budget.md) | moves no note and no block over the line in the replay; build with stage 2's admission; the auditor attacks it in report 45's scene |
| Q3 (FLEX-lag silent with the boot wait) | **answered: the scene's shortcut, measured** | the scene picks FLEX by calling `smp_machine_commit` directly, not through MACHINE SEL's page. The ColdFire's sound after the commit is byte for byte the same whichever comes first (1,163 bytes dumped). What differs is the frame's per-voice parameter words: committed before the link's boot, the boot's full send carries FLEX's (PLAY 0x7f00, LEN 0x7800) and all five links pass (the same scene with the wait moved after the commit: lag -1.0 ms); committed after it, the voices keep the snapshot's synth words (0x03b3/0x3f80, 0x037f/0x3c00), so the voice plays backward from mid-take at LEN ~half and the take is not heard. `smp_dir_ok` set or not changes nothing. Not yet shown: that MACHINE SEL's own page path resends the voices' words after the boot (on units FLEX plays after a pick; a coupled UI-pick FLEX scene would prove it). A lead for the open bug "a sample after track CLEAR + reload does not trigger for a while": a sound change that skips that resend |
| section 5, the pool's identity words from the tree, not the image | noted | F104.1's gap stays open: no step asks a DSP booted from the file itself |

## Reports 48 to 59: the nine findings without a decision (2026-12-22, 09:45 ET)

| item | decision | what and where |
|---|---|---|
| F100 (a step before a retriggered note, after left-out blocks) | **taken**, 0.62-t12 | trial U (`GAP_OLD`), its code room is there now; its runner steps and OFF and LOOSE first |
| F101 (STRATA's and CONTOUR's waiting note is not a struck note) | **taken**, 0.62-t12 | one rule in the walk for every machine whose strike follows a fade: a slot whose `pending` word is set counts as struck (its floor, no rest hold). SILT 2 and FASCIA 2 wait the same way |
| F109 (a strike may steal a voice admitted in the same block) | **taken into stage 2's design** | a voice let in on this block is never a victim |
| F110 (a step's strikes priced together) | **taken into stage 2's design**, its (B) | a refused trig waits up to 4 blocks; (A) comes nearer by itself: strikes are now 15,000 to 31,000 (FASCIA 2), 21,000 to 46,000 (STRATA) |
| F111 (the held table priced at rates not reached) | **answered by measures** | rprof in the walk, cycles with the idle walk in them, held: struck BAR 9,604; bowed STRING 16,138, BAR 17,437, MODAL 19,433, COUPLED 23,639. x 1.28 on the unit |
| F112 (the lines) | **closed** | a line reads 0 until written once round, whoever wrote it last (the mask is reset at the strike): a machine change and a wiped voice are the same case |
| F113 (no bound on the level) | **taken, done** in 0.62-t11 | FDBK's push falls as the body gets loud (Q1: the drive first), and every note has a soft ceiling behind it (`model.CEIL`), exactly 1 below it. Your corner sweep now: 324 cells, at most 1.38; random0: 300, at most 3.03; none near 64 |
| F114 (no gate scene past +-24 semitones or an odd fine byte) | **taken, done** in 0.62-t11 | `test/test_tune_range.py`: CONTOUR, SPALL, STRATA, JUNCTION, bit for bit, six cells each |
| F115 (a FASCIA 2 strike's price) | (1) **done** in 0.62-t11: the floor by body, exciter and colours (`fascia2.slot.strike_floor`), 25,000 to 44,000; (2) **taken** with F101 | the strike after a fade asked as a strike |

Q2: the owner's 12,000 held is for the machine's ordinary sounds; a driven or fully coloured panel is reported beside it, not held to it. Q3: read as you
read it: the lines stay, the next strike resets `lap`.

## Report 60, first push (2026-12-22, 10:50 ET)

- **`test_tune_range` missing from the gate's list: taken** (0.62-t11): named in `ship_gate.py`; `test_ungated` passes.
- **F116 (the ceiling's gain steps down at a block's first sample, a click on held low notes): taken** (0.62-t11), trial Y plus a slower fall. The gain is there by
  the block's end; only a block that would pass 2.0 is held under it at once. The held peak now falls 0.3% a block, not 1.5% (at note 36 it fell 30% between two
  swings, which made the step return at each). Measured on the 144 low cells (notes 36 and 48; BAR, MODAL, COUPLED; four exciters; 0.3 s): clicking cells 34 before,
  1 with trial Y alone, 26 with the slower fall alone, none with both, and no gain step at all; largest peak 0.878 (0.892 before). Test:
  `test_the_ceiling_leaves_no_click`. The DSP equals the reference bit for bit.

## Report 60, the rest (2026-12-22, 11:08 ET)

- **F117 (SILT 2 brings the old note back after a gap): taken** (0.62-t12), SILT 2's own form, not the guard's: the slot keeps the guard's block count of its last run,
  and a note that waits after a gap drops the one before it. The new note starts at once, as from silence. Four of the five new cases in `test_silt2_slot` fail without it.
- **F100, F101, F115 (2) on 0.62-t12:** checked by the auditor, right in their scenes; nothing to do.
- **Q1 (should a note that waits show in KEPT?): declined.** KEPT counts strikes delivered on a later block than theirs; a waiting note's left-out blocks are in SKIPS.
- **FASCIA 2's floors are rprof x 1.15, not x 1.28: deferred, noted.** Every strike the auditor measured is 22 to 44% under its floor on the unit's clock.
- **`sstress` for SILT 2:** our voices end at 0.735 of the frame at most over 84 blocks (level from block 45), under HARD's 0.75; the scene's bound is 0.745 for SILT 2 (0.70
  stays SILT 1's). Every note sounds; one struck again within 11 ms on its track waits 4 to 6 blocks for its lines.

## Report 61 (240fdf85, 2026-12-22 11:06; read 14:05)

| item | decision | where / why |
|---|---|---|
| F116 at `7fe4d8fe`: 0 of 864 cells step | noted: closed | a loud note's gain stays down for about 150 ms instead of 30: kept, no click is worth it; the demos were rendered again |
| slim STRATA on `wip/t12` | noted: nothing against it | its floors stand (34,000 / 58,900) |
| "Undecided: F117" | decided before the report was read: **taken** | `8c2b6dae`, on wip/t12 |

## Report 64 (the smaller reserve; read 2026-12-23)

`HARD_MARGIN = 5` (HARD's reserve P/32, 20,833 cycles, not P/16) goes into the build after 0.62-t13 with the auditor's three findings fixed first:

| item | decision | where |
|---|---|---|
| F119: GUARD OFF can leave out a voice SAFE plays | **taken**, trial BB | `guard.OFF_NEVER_STRICTER` |
| F120: a voice whose cost rose is let in and cut on every block, a buzz | **taken**, trial BC, every machine but JUNCTION (its kept cost stays) | `guard.DEAD_RAN_EVERY` |
| F121: a click where the block after a cut one begins | **taken**: the next block fades in, and the cut is stamped at `gafter`; not SILT's and JUNCTION's | `guard.CUT_FADES` |
| the auditor's scenes for the three | **taken** | step `gcut` (F120: 1 cut in 13 blocks, its control 13; F119: a CYMBAL on OFF 12 blocks of 12) and a no-step check in `dlall` (F121) |

Measured so far (500 of 1,000 blocks, before the engines' savings): lost 2 of 24 on 8 tracks and 7 of 36 on 12 (`wip/gap`: 6 and 13), and no block past the line but the
first after a boot, which every build has.

**A strike's time to its first check (dlall on 0.62-t14, 2026-12-23).** JUNCTION's is over the reserve (KICK 23,955, SNARE 27,269, HAT 27,872, CLAP 26,972 cycles against 20,833), and dlall prints it without a check.
From the code: a strike is let in only where its ask fits before the halfway line between LIMIT and HARD, so it passes P - TAIL only if it costs over its ask by more than the reserve. JUNCTION never asks under half
its table (KICK 23,500, SNARE 38,000, HAT 35,000, CLAP 45,500, CYMBAL 9,500); the largest shortfall is CYMBAL's, 19,225 - 9,500 = 9,725. For the auditor to attack: any other machine's ask, and the clock at K 2 and 3.

**For the audit at `rc/v0.62-t14` (2026-12-23, 23:00).** Attack first:
- `HARD_MARGIN` 5: the reserve is P/32 (20,833), it was P/16. dlall's worst time past a check just passed is SILT ringing, 19,532.
- `junction.program.HALF_CREDIT` (your report 37's trial D, in since t14): a JUNCTION strike is asked against the halfway line between LIMIT and HARD. It let in
  strikes the controls of `dstrike`, `jbusy` and `jhatk` expected refused; the controls moved to where a strike is refused now, each with its twin that plays.
- A strike's time to its first check: FASCIA 2's dearest is COUPLED with every colour, 33,955, asked at 37,500 against HARD (`slot.strike_floor`; not halved when kept).
- `park.asm` had never acted on a unit: its bounds were the runner's page (0x2c0478), stock's are 0x2c29d0 and 0x2c39d0. Fixed in 924c5306; `step_park` now runs stock's own
  handler on both pages. PARK acts on hardware for the first time in t14 (FM TONE alone, switch PARK VOICES).

| Item | Decision (2026-12-23, 23:10, into 0.62-t14) | Why |
|---|---|---|
| F122 (a voice cut once stays silent though it fits again) | **taken**: BD2, `guard.WHOLE_FALLS_ALL` and `PROBE_SILENT_ALL` | it was new on t14's tree. BD2's silent try is the FASCIA leaf's own `probe`, opened to every stamp but SILT's and JUNCTION's. `gcut` holds it: STRATA and SPALL, SAFE and OFF, back within 64 blocks; the panel left heavy: nothing heard after the first cut; control: a WHOLE that never falls, never heard again |
| F124 (a click into and out of STRATA FREE's cut block) | **taken**: `strata.program.CUT_RAMP`, `guard.cut_ramp` | a cut block made partial by partial has no good samples: it is a line from the voice's last sample to 0. Also where finish is cut before BLUR. `dlall` now checks the step into the cut block too |
| BE (no quarter for a machine with its own deadline), Q1 | **deferred to t15**: a trial on the two patterns first | it may win a note or two, and may cut more |
| F123 (every second track silent after stock's chain in the runner) | **taken for t15's runner**, with mk2's G14 and `chain_init_repair` | a test gap, not a fault of the build; the walk's own output is what the guard's scenes read |
| `grest` never rests now | **deferred to t15**: `gcut`'s F122 row reaches the rest rule meanwhile | |

**Report 67's data (a cut with fifteen RIFT tracks behind it), 2026-12-23: taken into 0.62-t14** (`guard.HARD_BEHIND`, `HARD_MARGIN2`; docs/qa/TAKEN-v0.62-t14.md has the figures). Sounding tracks behind cost what
resting ones do. To attack: the 1,000 a slot (the most measured is 992, STRATA's own tail in it) and the 385 a RIFT slot after the walk.

**DN2 mk2's audit F68 and F70 (its passes 28 and 29), 2026-12-24.** F70 (a parked voice blind to its settings): in 0.62-t14. F68 (a resting send effect woken by a setting, no time held for it): in 0.62-t15, trial AL and its check.
**A block past the line on both twelve-track runs (t14 374,335, t15 374,340) is block 0**: twelve strikes on the first block after a cold start, and older trees do it too. Every later block ends inside. A unit runs many blocks before its first note; to be explained, not yet done.

**The auditor's report 68 (2026-12-24).** F125 closed by the auditor on `2648d473`. **F126 taken into 0.62-t15**: SILT looks at the clock a fourth time, after its samples and before its body, FORM and output passes (`silt.program.LAST_CHECK`); past the deadline there the passes are left out for that block and it is `guard.cut_ramp`'s line. Its longest stretch without a look: 14,044 -> 9,048. `dlall` has the auditor's row (the last of sixteen sounding, only `hard_margin` kept): SILT 5,016 + 13,054 and 9,048 + 11,267 of 26,041 (25,312 before). **F127** is mk2's F70: in 0.62-t14 (d37d360e). `HARD_BEHIND` stays 1,000: a struck slot's 1,050 is covered in the first slot's rows, as the auditor measured.

**Block 0 past the line, explained (2026-12-24).** The twelve-track replays end block 0 at 374,340, past 368,667, on every tree. LIMIT there is the guard's start-up value, 400,000: no frame has been measured yet. From block 1 it is 285,406
and no block passes the line. On a unit block 0 is the first frame after power-on, before any project plays. A scene's artefact; nothing to fix.

**The auditor's fix (C), a left-out slot's output check skipped: deferred (2026-12-24).** It gives back about 400 cycles a silent RIFT slot and none where notes are lost (every track sounding), and it narrows `sanitize`, which keeps a
runaway out of the filters, the sends and the master. **DN2 mk2's gate reuse (68411a22): taken**, with its test: no input is hashed less, and a file changed under a step now keeps no pass.

**The auditor's report 69 (2026-12-24).** F127's port holds over the rest of the frame. **F128 taken into 0.62-t15**: PARK's page sum is rotated one bit before each word, so two settings exchanged on one block wake a parked voice; `step_park` has the case. The rotation is made
from a shift and two adds (the emulator does not run ROT by register, and selas does not take the immediate form), so it is three instructions a word, 60 a watched voice a block, not the auditor's 20. **F129** (VARY moves feedback's edge from hit to hit) and **trial BF**: deferred to FASCIA 2's
feedback rework, which waits for the owner's ears. **Q1**: undecided until then. **Q2**: taken, as above. `dlall`'s rows for `67123c18` are awaited from the build session's own DSP parts and the auditor's next pass.

**The auditor's report 70 (2026-12-24): all three taken into 0.62-t15 (8e91bc22).** **F130**: true, and older than it says: FASCIA 2 has been LIGHT on every note since 0.62-t13 as released (the same mark, the same test), so the lost notes counted for t13, t14 and
t15's first tests were counted with it. Fix A: the voices' end marked once, at the walk's end (`guard.END_MARK_TWICE` puts it back). **F131**: `guard.if_crowded`, one copy for both engines, asks whether a FULL note would leave LIGHT_SPARE, the slot's own last cost taken out.
Scene `lights`: only the clock, TAIL and ENTRY set; with room six notes full, crowded six LIGHT, a line one way at four ENTRYs across the edge, for SILT and FASCIA 2. The control (the double mark put back): LIGHT at every ENTRY, and the scene fails, for both. **F132**: the plain sum, shifted up 8, added to the rotated one: no pair stands by its place
(one in 98,000 random exchanges still did, by its values). 80 cycles a watched voice a block more. Its first form (8e91bc22) halted the
emulator on an even-numbered track: two 16-bit adds read as one 32-bit compute (types 2c and 2b share their first bits; the emulator chooses by looking ahead). Nothing on the chip is
known to be wrong with it, but what the gate cannot run it cannot check: the sum is combined in R10 instead, and `scripts/check_widths.py`, now part of the gate's `hwrules` step, holds
every instruction of every DSP object to the width the assembler gave it. No other object had one.

**The auditor's report 72 (2026-12-24).** **F137 taken into 0.62-t15**, trial BJ as written (`fascia2.program.YL_CLEARED`, 6 bytes): a FASCIA 2 note struck over a
ringing one, its strike block cut by the deadline, began from the OLD note's level (0.454 in one step on BAR). It is silent now, and the note starts on the
next block. `dlall` cuts the block a second note arrives on and the one after it, on F2 BAR, CONTOUR, SPALL, ORGAN and STRATA. **Q2 (1)**, a slot at rest credited
with its last note's cost: closed by REVIEW-v0.62-t15 B8's fix, made after d3096da2 (`guard.if_crowded` asks whether the slot ran in the last frame). **Q2 (2)**, a track just moved
from a dearer machine: one note, left. **F133**'s remainder (one wild reading held at the ceiling for 2.5 s of running) and **Q3** (a FASCIA 2 slot left out, then cut): deferred to the
next build. **Q1, the owner's order**: B (a released tail goes before any held note; the lock decides inside each class). His words were about voices that
have to drop, and B leaves a project with all tracks locked, or none, exactly as it is. **The table first**: the DSP's voice-to-track words are to be proven in the coupled scene
before anything is built on them; nothing assumes them yet. Not in 0.62-t15.

## DN2 mk2's audit F72, through its reply of 2026-12-24 22:15 (0.62-t15)

**Taken.** PARK's sum covered a voice's page alone, so MASTER TUNE turned while an FM TONE voice was parked was met only by its next note. The sum
now starts from MASTER TUNE and the track's NOTE word. **Found on the way, ours:** on odd tracks frame slots 64 and 65 exchanged always stood (the
last setting is added on the bits of the one before it); the turned sum turns once more at the end. `scripts/park_pairs.py` tries all 903 pairs of
the 43 settings, exchanged and moved against each other, on even and odd tracks: 0 of 1,083,600 stand. The `park` scene has MASTER TUNE and the
NOTE word moved while parked (woken on that block, the next note within 1e-7) and holds the assembled sum to that script's on all sixteen tracks.
park.asm outgrew its room by 84 bytes: fxrest.asm's code moved up 256 bytes (0x200e2500), its state words where they were.

## 2026-12-25: the owner's report of 2026-12-23 (0.62-t4: FM TONE's ERR, and a note that held by itself)

- **ERR: taken.** RATIO B stood at 1530 of 720 (ALGO 1084) on eleven FM TONE tracks of the exported project's first kit, nothing else in 2,048 sounds out of
  range. That is what the old CONTROL ALL lookup writes from a RIFT page. The lookup is stock's again (step `ctrlall`), and `csrc/sampler/heal.c` puts ALGO and the
  RATIOs back in their lists after a load (step `heal`). Declined: a repair of every stock setting past its range. Stock's own factory sounds have such values.
- **The held note: the cause found, in the runner.** A note-off is one bit in one frame (mask 36). FM TONE with it falls to nothing in about 25 blocks; with that one
  frame lost it rings on at its level to the end of the run (90 blocks, no fall). A DSP block that runs past its frame can lose the next frame; the project overran
  on every block with the sequencer stopped (an idle SMEAR track, mended since). So it is the overrun again, not a fault of its own. What is not shown: that the
  unit loses exactly that frame. Deferred: sending each note-off twice, which would touch stock's own release.

## 2026-12-25: the voice budget's stage 2, its first part; CHORUS's first block

- **Who gives way (the owner, 2026-12-25):** a locked track's released note first, then the oldest unlocked voice, the oldest locked one last. `guard.LOCK_ORDER`: one class
  bit in the walk's sort key; the locked voices are the complement of stock's own pool mask (`0x4059ca34`), sent in the settings' second word whenever it changes. A project
  with no voice locked, or all, keeps the order it had. `test_lock_order.py` (random notes against the rule written out), the runner's `flock` (twelve voices, the
  real code: six cases, the frame holds).
- **CHORUS's first note cleared its line twice:** 111,807 on the cost model, now 60,564, the output bit for bit the same. Ringing it costs 12,800 (16,400 cycles),
  under the reserve, as the sample machines (strikes of 14,948 at most): none of them needs a check of its own.

## 2026-12-25: a late block raised the guard's own limit (ours, found in the 12-track soak)

The frame's length is read as MARK0 less the last MARK0, and MARK0 is when a block started. The band of 0.9..1.1 (mk2's F30) keeps a very late block out, but one that
starts up to a tenth of a frame late passed: LIMIT and HARD rose by up to seven eighths of the lateness, in the block with the least room. In the soak a block after
an ENTRY of 215,000 read 731,667: LIMIT 292,293 for 235,418, four waiting notes let in, the end at 332,625 where the line is 318,667. The sample clock's frame is
always 666,667 cycles: `guard.PERIOD_CAP` = 673,000, three instructions. Step `lateguard` has the case and its control (LIMIT 433,125 without the cap, 404,850
with it). In every release so far; it needs a late block first, so it lengthened overruns and started none.

The locks end to end (`emu_coupled_vtrack.py`, both processors, t16's build): tracks 1 and 3 with 2 and 3 voices: the mask the DSP holds is 0x1f, the allocator's own;
438 blocks, 23 voice tables, none wrong. Gate step `voicelock` runs its locked half. The soak's 12-track pattern with PERIOD_CAP: block 624 ends at 288,918.

### Report 73 (12-25 midday)

| item | verdict | why |
|---|---|---|
| F138, trial BK: a block that starts late is given a whole frame, and the one after it pays | **taken**, `guard.TICK_LEFT` (in PERIOD_CAP's place) | the frame's length is now the time left to the next tick. Same figures here: 60,000 late ends 160 past its line (18,859 before), no silent block (32 before); 20,000 late loses nothing. 1 GHz is the init program's own clock (docs/sharc-load.md), so P holds within the slack. New gate part `latevoice` with a control; `lateguard`'s near case asks it too. A likely part of Q-R-13's fades: to be asked of the testers, not claimed |
| the lock word read from the staged table, a moment before the allocator's | **known, kept** | differs only between a VOICES change and the next note |
| the rest after two left-out blocks (32 blocks) | **next** | with a late start mended it is the next hole a player hears |
| stage2.md's three questions | open | the auditor's next pass |

The soak moved the frame's start by ENTRY and kept our entry regular; on a unit it is the other way round. Turned (0.62-t16): its older counts of lost notes are a little high.

## Report 74 (2026-12-25): F139, F140, trial BL

**Taken into 0.62-t16** (`96684057`), 0 bytes: PERIOD is the length as read, so `if_crowded` places the last frame right on a late block and on the one after; the band is half a frame either way, so
a later block is given what is left. In the gate: `lights` and `latevoice`. A lateness kept across blocks: not taken, by the report's own reasons. `a2filters`' PERIOD / 8: left (7,500 cycles wider on a
late block). **stage2.md's three answers are taken into its second part's design:** a struck slot priced at its dearest block of ages 1 to 3; the walk tests a slot the sum holds with the sum's own figure
and line, and a held block does not arm the rest; the new strike waits up to four blocks, not the held note.

## Report 75 (2026-12-25, night): F141

| item | verdict | why |
|---|---|---|
| F141, trial BN: with every ringing voice on a locked track, a new note on an unlocked track is its own victim | **taken into 0.62-t16**, `guard.NEWEST_KEPT` | yes to question 1: the owner's order names who gives way to the new note. One difference: only while the note is held; released, it takes its class, since a locked track's released note goes first. `test_lock_order.py` has LASTBITS and the case; `flock` has the row (locks 0x7FF: the new note plays, track 1 lost) |
| question 3: are tracks of the 8-track pattern locked? | no | its lost notes were something else, below |
| trial BM (ages 0 to 7) | not taken | as the report says |

**Why the 8-track pattern lost STRATA notes (ours, `guard.STRIKE_TO_HARD`, `STRIKE_ROOM_OWN`).** A note struck over a sounding one waits a block for the old one's fade. The waiting strike was tested halfway
between LIMIT and HARD and asked 40,000 cycles of room before HARD: refused with 26,000 free where it needs 17,000, and stolen two blocks later without a sound (blocks 188, 562, 938). Both rules are from
before the machines had deadline checks of their own. Now a strike is asked its own expected cost against HARD; the floors of FASCIA 2, SILT 2, STRATA and JUNCTION no longer give the half back. All effects in use:
8 tracks 5 lost to 3 of 48, 12 tracks 12 to 13 of 72, none never heard, the worst ends 292,501 and 294,381 of 318,667. What is left are chords at the dearest ENTRY: stage 2's second part.

mk2's note on its F30 control (once a late block gets only the time left, a control that swaps the band alone no longer fails): checked with `pageslip` and `lateguard` in the sweep.

## Report 76 (2026-12-26, on `70dd3663`)

| item | decision | why, and where |
|---|---|---|
| NEWEST_KEPT and STRIKE_TO_HARD read right on SAFE | noted | |
| F142 on GUARD OFF a strike's room before HARD is 0 | **taken, another way** | `gfloor` (b) found it here too. `c5dffbb8`: where the expectation is 0 (OFF) the old room, TRIG_ROOM, stays, so OFF asks the room it asked in 0.62-t15. Trial BO (never under IDLE_FLOOR) lets more notes start on OFF at 9,500 or less to the line: not taken now |
| `flock` has no row for the twelfth note released a few blocks after its strike | **deferred** | next build |
| the SAFE rows: a floor of 25,000 for a strike of 10,864 | **deferred** | with stage 2's second part, where a strike's cost is asked per patch |

## 2026-12-26 late evening: reports 77 and 78 (for 0.62-t17)

| item | decision | why, and where |
|---|---|---|
| F143, trial BP (a sample struck over itself) | **taken**, `sampler.program.SMP_TWICE` | `smpfull` counts the memory at 222,000 and 227,500; it fails on the old objects |
| F144, trial BQ | **deferred** | 25,000 is FASCIA 2's figure; the other engines are not measured |
| "trial BP" named twice | **settled**: BP is the auditor's; ours is AFTER_WAIT | |
| F145 (a lone note stolen for good) | **taken, another way than BR** | the wait is a MAX with the count asked before it, so what was never stolen still is not; `guardmark` STEAL and a unit test with a note that ran 0, 1 and 3 blocks |
| F146 (single blocks, then no steal) | **taken**, `fcce264b` | the report's fix 1 without a mark: a voice left out as many blocks in a row as it is old has not run since its strike; only that one's WHOLE is eased. And its point 3: the wait ends on the window's last block, where the ordinary count steals. The chord at 185,000: no stray block, stolen on block 7, worst end 295,554 -> 293,053, no other voice cut |

## 2026-12-29, for the build after 0.62-t19 (`wip/t22`)

- **F158: taken**, your first cure (the silent try), `guard.REST_SILENT`. On your own reproduction (`gen lones`, memory clock, ENTRY 20,000 to block 49 and 225,000
  from 50, SAFE): with it off, block 97 is heard; with it on, block 97 runs with a silent output, and nothing else is heard to block 102. With the room back at block 80
  (ENTRY 20,000) the note is heard again from block 83. SAFE and OFF to block 208: every try (97, 145, 194) silent, worst end 300,923. Eight-track pattern, 1,000 blocks: 0 of 48 lost, as before. Not run: two or more resting notes, FASCIA and STRATA. `guardmark` has a case
  ("almost fits") that passes with it; that case does not reproduce the blip without it, so it is a check of the return, not of F158.
- **F160's prices** (34 cycles a DDR access, 160 a line fill, fitted to three photos of one unit): not in any clock yet. 0.62-t19's first photo is the test; then
  `lsoak` and `dlall` charge them and every lost-note count is run again.
- **Report 90 (`wip/t22` at 84ea0d27): read.** `REST_SILENT` holds on SILT, STRATA (SAFE and OFF, cut tries too) and FASCIA (SAFE); four resting SILT notes are tried one at a time.
  Its note on JUNCTION (`keep_last` does not read KILL0) stands for the day JUNCTION leaves `SHORT_STAMPS`: written here so it is not lost.
- **F162 (`guardmark`'s "almost fits" left half the room, where nothing is tried): taken**, three quarters of the note now fits. Its control: with `REST_SILENT` off two crowded blocks are heard and the case fails; on, none.
- **SPALL's COUP_HOLD, 4 to 12 knob steps apart:** your grid's highest is 0.605 of full scale before the clip (RING 127, FRQB 8 under FRQA); ours, DENS 56 and RING 90, 0.94 at 4 steps
  and COUP 127. Under full scale, so left as it is.
- **F161: taken already** (`link.c` rs_poll: a stopped computer send gives way after 20 s if a recording waits, after two minutes otherwise).
- **F157 and a chord that does not steal its own notes: declined.** `STEAL_NOT_NEWEST` counted on this tree: 12 tracks 9 of 72 lost, as without it, the same 7,460 blocks played. Your reading
  (87, section 5) stands: the choice moves, no room is won. Letting a stolen held note back once room is measured stays open.
- **F134: not a fault on a unit, and a real one behind it.** 0x26C3B8 is not the tempo: it is the first entry of a table (stock's one reader, 0xb813e8, indexes it) and nothing writes it, so it
  never wakes anything. The tempo is the float at 0x2414DC; the delay's own time (0x80459370) follows it with none of its seven settings moving. So a delay at rest never heard of a new tempo,
  and its next echo began at the old time and slid (since 0.62-t15). **Fixed**: `fxrest.TEMPO`, and a move under 0.05 to 0.1 % (a followed clock's wander) does not count. Step `fxrest`, three checks.
- **F135:** no decision yet.

**2026-12-29, the auditor's F163 and F164 (JUNCTION):**
- **F163 (TOPO LAM at QUAL ECO silent on SNARE, TOM and a soft CLAP with PICK EDGE): taken.** The six nodes make two chains that never meet, and EDGE read the one the hit
  does not go into. It hears the other chain's last edge too (`live.LAM_JOIN`); SNARE's BUS there leans as the other types' does. SNARE 0 -> 0.66, TOM 0 -> 0.17, a soft CLAP
  0 -> 0.61, SNARE on BUS 4e-7 -> 0.35 (peak, model). HAT, KICK and every other panel unchanged. `test_lam_at_eco_is_heard`, bit for bit against the DSP code.
- **F164 (the tests set an option by a value at its span's edge): taken**, `_mid()` in `test_junction_program.py` picks the middle.

**2026-12-30, the auditor's report 92 (F165 to F167), on 0.62-t20's tree:**
- **F165 (0x2414DC is the tempo only with track 1 on stock type 0): cured before the report** (56af3311: `fxrest.TEMPO` is 0x257E80, the word stock's delay reads). **The test gap: taken**,
  `fxrest` plays a standing tempo and a jump with FASCIA on track 1 as well.
- **F166 (`SMP_SLOW` asked of every ringing block): right, deferred to 0.62-t21** with trial BV as the way in. The 25,000 is meant for the wrap's and the end's block, as the comment says.
  Not now: a knob that makes the next block slow would end up to 9,000 past HARD, both figures (7,000 and 20,000) are at memory prices the owner's photo of 0.62-t19 (his test 2) is to
  settle, and the 8 + 8 pattern loses no note today (0 of 96 over 1,000 blocks).
- **F167 (OFF stops a ringing sample sooner than SAFE): right, deferred with F166**: the same line.

## Report 101 (2027-01-01 20:38 ET, on wip/v0.62-t25 e792bb60), decided 21:40

| item | decision | why |
|---|---|---|
| SILT's three fixes: every branch run, program = model, the new words heal | noted, nothing to do | |
| F177 SILT's clear under a waiting note (768 words: 38,100 to 39,200 cycles with memory priced; 846 past P - TAIL with two such slots at ENTRY 226,000) | **taken for 0.62-t25**, trial CG: `CLEAR_WAIT` 640 (one constant, 0 bytes) | a never-run slot's first note, or a note on another MAT, starts 20 blocks late, not 16 (+2.7 ms); tests and manual follow. 512 not taken: 24 blocks again |
| a waiting strike outranks a sounding voice while it clears | deferred | F147's and F149's family; costs DSP bytes; the clear is smaller now |
| twelve ORGAN under a stock load: 12 of 12 to ENTRY 140,000, SAFE and OFF | noted | Q-R-19 waits for a tester on 0.62-t24 |
| F56 (report 20): the DSP half of INT TO MAIN | **shown, and taken for 0.62-t25**: the runner's `metro` scene with +0xa7e set gives a mix of exactly 0 (`mute_peak`); the recorder says MAIN IS OFF | Q-R-10; a unit with a USB host still to confirm AUTO |

## Report 102 (2027-01-02, the 03:35 pass, on rc/v0.62-t25 638bbab2), decided 05:41

| item | decision | why |
|---|---|---|
| F177's port holds: SAFE's worst 5,186 inside P - TAIL at ENTRY 232,000 (not 5,586 at 231,600), OFF 20,972 inside at the worst of five rows | noted; 640 words stay | it is inside the line on both settings; 512 would make the first note wait longer |
| F177's shape elsewhere (twelve SILT with no note; two notes of one machine at the edge, six machines) | noted: none past the line | |
| The same pair test for JUNCTION and the sample machines | **yes, please, next pass** | the 8 + 8 counts run at one ENTRY on the priced clock: they don't sweep the edge |
| MAIN IS OFF: AUTO with a host unproven on a unit | asked of a tester in 0.62-t25's announcement | |
