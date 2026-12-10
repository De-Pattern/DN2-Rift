# REVIEW v0.55 (`rc/v0.55` at `4c64bd47`, against the tag `v0.54`, merge base `83884eff`)

2026-12-10, 02:35 UTC. The task fired with no message; `rc/v0.55` is the newest `rc/*` with no review. Advisory: the
build session decides every item.

**How this pass was done.** By reading, plus two things run here, both in `docs/qa/v0.55/`:

- `restsim.py`: the walk's admission rule of `perc.guard._around_shared` transcribed line for line as arithmetic
  (expectation, easing, the rest rule's RECENT / KEEP / REST_ARM tests, HARD, FASCIA's own deadline), with a constant
  cost a voice. **It is a model of the rule, not the DSP**: it shows what the rule does with given costs, and no
  number from it is a cycle of a unit. Its costs are QA's figures of 2026-12-08 (FASCIA pad 109,000, STRATA 74,000,
  LIMIT 401,040) and two assumed ones (said where used). It reproduces the build session's `grest` rows at K 2
  (out 33, back 64, no kill) and v0.54's block-rate chop, which is why I trust the transcription.
- `held.py`: the STRATA model (`strata.live`) held for 12 s (`held.txt`).

No SHARC runner, no ColdFire emulator, no rprof here: **no cycle count is mine**, and `grest`, `qwrap`, `qr12` as
run are the build session's. The bench repository is not attached to a scheduled run (a run cannot add it): the
users' reports are QA's assessment of 2026-12-09 as it stands in the project, by id only.

## 1. Headline

**Nothing found that could harm a unit or lose data.** Examined to say so: every hand-written line of the diff
(`perc/guard.py`, `fascia/program.py`, `ligature/program.py`, `strata/live.py`, `strata/machines.py`,
`sharc_waverider_m5.py`, `gate_sharc.py`, the two guide generators). No saved data changes shape; the new words
(TRIGNOW, TRIGPREV, LASTSTRIKE at `0x2DE170..17B`; KEEP and RECENT at `strikes + 0x80 / 0xC0`) are held inside their
spans by asserts; no ColdFire code changed.

**One finding to settle before the gate (K-B1, B): in SAFE, a voice back from its rest is entered for 64 blocks with
no test at all, up to the hard deadline.** `kept` sets its expectation to `-(1 << 28)`. Where the frame has room
for it under HARD (the case `grest` runs: K 2, the pad) that gives the cadence the owner chose. Where it has not:

1. **FASCIA** is cut by its own deadline on every one of those blocks (a kill a block, the fade, the next block
   the same): the block-rate chop the rest was built to cure, moved up in load. In the rule's arithmetic, QA's
   scene from K 2.25 on: 533 kills in 600 blocks, where v0.54 killed nothing and left the pad out whole.
2. **STRATA, ORGAN, LIGATURE, CONTOUR and SPALL have no deadline of their own** (`deadline` exists in `fascia`, `silt`,
   `junction` only). A kept voice of theirs runs its whole block from wherever the frame stood: past HARD and into
   the stock's tail. In the arithmetic, STRATA as the walk's last voice: 384 of 600 blocks end past where the
   stock's tail begins from K 2.25 (worst 0.74 P to 0.90 P after MARK0), and with two STRATA and two pads from
   K 1.5 (0.82 P; 1.00 P at K 3). v0.54 in SAFE never ended a block past HARD in the same cases. That is the frame
   running late: the burst the owner ruled out on 2026-12-05, and before v0.55 only the GUARD's OFF could do it.

`grest` cannot see either: one scene, K 1.5 and K 2 only, the rested voice always FASCIA, and "the deadline ends
nothing" at K 2 holds by 2,700 of 442,706 cycles in the arithmetic (the pad ends at 440,000; HARD is 442,706).

A way out that keeps the cadence is measured in the same arithmetic (§2, "tested"): never past HARD, same rows as
v0.55 at K 1.85 and K 2.

What a player would meet otherwise: **STRATA's first note now holds** (measured on the model: notes 36, 60 and 84 held 12 s, every second within 0.1 dB
of the loudest); the guide says so. Q-R-13's reporter has since said only one light track was playing: nothing in
v0.55's guard work answers that report (§4).

## 2. Findings

### K-B1 (B; read, and the rule run as arithmetic): a kept voice is not tested, so an overload the rest cannot absorb goes to the deadline, or past it

`src/dnfw/perc/guard.py` 843-851 (`kept`: `R9 = -(1 << 28)` for REST_KEEP blocks), 863-875 (the only test left:
already past `max(HARD, LIMIT)`), 879-885 (`expect` and `_mask_only` keep it; `R8 + R9 <= LIMIT` always);
`src/dnfw/fascia/program.py` 1136 (`deadline_f`), 4361-4424 (the walk's stamps: 1 FASCIA, 2 ORGAN, 4 LIGATURE,
6 CONTOUR, 7 SPALL, 10 STRATA rest; 3 SILT and 5 JUNCTION do not).

- **What the rule assumes.** Out one third of the time (32 of 96) frees enough. That is true of an overload under
  about a third of the voice, and of the chop v0.54 made at a frame the voice in fact fitted (its x 1.25
  expectation did not: at K 2 the pad ends at 440,000 of HARD 442,706). It is not true when the voice does not fit
  at all: then v0.54 left it out every block (silent, whole, the CPU mark showing), and v0.55 enters it blind 64
  blocks in every 97.
- **The arithmetic** (`docs/qa/v0.55/restsim.py`, `restsim.txt`; 600 blocks, steady, no strikes; the last voice of
  the walk is the one that rests; hat 17,000 and cymbal 20,000 assumed so the scene breaks even at QA's K 1.82):

  | scene, last voice | K | v0.54: out / flips in 64 / past HARD | v0.55: out / flips / kills / blocks past HARD / worst end | "tested": out / flips / kills / past HARD |
  |---|---|---|---|---|
  | QA's scene, FASCIA pad last | 2.0 | 67 % / 42 / 0 | 36 % / 2 / 0 / 0 / 0.66 P | 36 % / 2 / 0 / 0 |
  | | 2.25 | 100 % / 0 / 0 | 11 % / 2 / **533** / 0 / 0.66 P | 100 % / 0 / 0 / 0 |
  | | 3.0 | 100 % / 0 / 0 | 22 % / 2 / **467** / 0 / 0.66 P | 100 % / 0 / 0 / 0 |
  | the same, STRATA last | 2.0 | 67 % / 42 / 0 | 36 % / 2 / 0 / 0 / 0.66 P | 36 % / 2 / 0 / 0 |
  | | 2.25 | 100 % / 0 / 0 | 36 % / 2 / 0 / **384** / 0.74 P | 100 % / 0 / 0 / 0 |
  | | 3.0 | 100 % / 0 / 0 | 36 % / 2 / 0 / **384** / 0.90 P | 100 % / 0 / 0 / 0 |
  | two pads, two STRATA, a STRATA last | 1.5 | 100 % / 0 / 0 | 36 % / 2 / 0 / **384** / 0.82 P | 70 % / 2 / 0 / 0 |
  | | 2.25 | 67 % / 42 / 0 | 70 % / 2 / 533 / **533** / 0.91 P | 70 % / 2 / 0 / 0 |
  | | 3.0 | 100 % / 0 / 0 | 70 % / 2 / 500 / **566** / 1.00 P | 100 % / 0 / 0 / 0 |

  (LIMIT 401,040; HARD = LIMIT + P/16 = 442,706; the stock's tail begins at LIMIT + P/8 = 484,373, 0.73 P.) The
  flips check of `grest` passes in every v0.55 row: it counts silent blocks, and a block cut by the deadline is not
  silent.
- **What the player meets.** With FASCIA: the crushed sound again, at a load a little above the one `grest` runs,
  with DEADLINE counting on the FUNC line. With STRATA, ORGAN, LIGATURE, CONTOUR or SPALL as the voice that rested: nothing
  on any screen (no kill is counted, the voice is not left out, so no CPU mark), and the frame late. How late a
  frame the unit forgives I cannot say; `guard.py` 359-361 calls a strike run past the frame's end "the failure the
  guard exists for (audio gone until a restart)".
- **How often.** Only after a rest, so only under an overload; K on a unit is unknown (QA's note of 2026-12-09). If
  K is near 1 a rest needs five or six heavy voices; the last scene is that kind of load.
- **CONTOUR** (stamp 6) has an `expect` hook after the leaf, but it raises the expectation on a trigger block only
  (`contour/program.py` 524-527), and the kept rule runs on the others: CONTOUR is entered blind like the rest.
- **"tested", the proposal** (the last column; `restsim.py`'s `tested` variant): a kept voice is expected at
  **its last whole block's cost, not eased and not grown, against HARD instead of LIMIT** (`R9 = whole - (HARD -
  LIMIT)`). It keeps what the owner chose (K 1.85 and K 2: the same rows as v0.55, out 33 and back 64), because the
  chop came from the x 1.25 and the P/16 a kept voice may now use, and it never enters a voice that cannot end by
  HARD (0 kills, 0 blocks past HARD in every row). A kept voice that does not fit is left out and rests again, or
  stays out as in v0.54. It needs the un-eased cost: `skipped()` eases the cost word on the first two left-out
  blocks (`EASE_AT`), so either 16 words more (the whole block's cost, written where `gafters` stores the cost) or
  no easing on a block that starts a rest. An hour or two with the runner; the bytes are the question (§3).
- **The least change, if the above does not fit before the gate:** keep "expected at nothing" for stamp 1 only
  (FASCIA has its deadline; the cost is the kills above), and for the stamps with no deadline expect the last
  cost without the growth. One compare in `kept`.
- **The gate's missing cases** (each fails on v0.55 as it stands, by the arithmetic): `grest` at K 2.5 (KILLS
  unchanged over the run); `grest` with STRATA and the pad swapped in the walk's order, or the pad's track given a
  second STRATA, asserting that no block's last voice ends past HARD (the hook at `PERC_SW` already reads the
  clock).

### R-C1 (C, read): a rest does not "go on to its end once started" on the blocks near a strike

`guard.py` 840-842: within STRIKE_QUIET of **any** slot's strike, `R13` (the slot's left-out count) is zeroed before
`was_out`, so the rule that continues a rest (`R13 >= 2`) is skipped too, not only the one that starts it. A voice
18 blocks into its rest is then tried by its eased expectation for 9 blocks (the strike's block and 8 after). If it
fits it comes back mid-rest, runs a block or a few, and is left out and rested again: two extra changes of state
inside the 32 blocks. At sixteenths at 120 a strike falls in about one rest in five (9 + 33 of 187 blocks,
arithmetic). `grest` has no strike after block 8, so its "at most twice in any 64 blocks" is never asked this.
The commit's words ("a rest goes on to its end once started") describe the arming window, not this. Missing case:
`grest`'s scene with the hat struck again at block 8 + 96 + 16 (inside the second rest). If the build session
means a started rest to finish: test `TRIGPREV` only where a rest would **start** (`R13 == 1`).

### G-C1 (C, read): what `grest` cannot fail on

`scripts/sharc_waverider_m5.py` 6718-6832 (`step_grest`).

- **Its control is a string** (`"xx." * 100` through `flips`). It proves the counting function, not the scene: no
  run with `REST_HOLD = 0` shows the scene chops without the rule. `REST_HOLD = 0` is the switch CLAUDE.md now asks
  for ("a feature replaced keeps its previous implementation behind a switch"); nothing builds with it, so nothing
  shows it still gives v0.54's code.
- **A track that never sounds passes.** At K 2 every track is asked only for at most two changes of state; STRATA
  silent from block 3, or the cymbal stopped by STEAL_SHORT at block 12, has one. Add: t1, t2 and t3 sound on every
  block from `q0` at K 2 (the build session's rows will say whether that holds today).
- Its docstring still says the runner stops near block 350; `30ad7725` fixed that. With it, 600 blocks would hold
  six rests instead of three.

### T-C1 (C, read): TRIGNOW is written and never read

`guard.py` 122, 235-236; `csrc/waverider/sharc/perc.asm` 47 (`DM(0x2de170) = R1`), and no read of `0x2de170` in
`fascia.asm` or `perc.asm`. Left from `97930c75`'s rule, which `4c64bd47`'s TRIGPREV replaced. One instruction and
a word; the image has few to spare.

### Checked and found right

- **The rest rule's registers.** It runs only on a block with no note for the slot (`R10 == 0`), so the trigger bit
  `expect()` and `_mask_only` read is untouched; `R13` (the floor) was used before it. It now clobbers I4 in
  `gbefore` on every block (the docstring says R8..R13, I5, I12): harmless as the walk stands (`gafters` and
  `skipped` already use I4), the docstring one word short.
- **AT.** The rest reads `AT[t]` for stamps that are not SHORT; only `mark()` writes it for them, under CLICKLESS.
  True today; `assert CLICKLESS or not REST_HOLD` would keep it true.
- **Stale words.** KEEP counts only while `0 < KEEP - BLOCKS <= 64` and RECENT only within `-64 .. 8` of BLOCKS, so
  a slot's old values, a machine change or power-on garbage can hold for 64 blocks at most; `RECENT == 0` reads as
  never.
- **Note-offs through a rest.** `skipped()` keeps the slot's note-off again on each left-out block (KEPT_OFF), so a
  key let go during a rest is read when the voice is back: its release starts up to 21 ms late, never lost.
- **A rest and the quiet rule.** `quiet_rest` ends a released voice after 64 quiet blocks; a rest is 33, and the
  keep that follows resets the count. A held voice is never ended by it (`RELS`).
- **LIGATURE's dispatch** (`ligature/program.py` 972-991): a routine stores I12 on entry (`emit_rts`), so a jump in
  with I12 at the chain's end returns there; one type matches at most, so skipping the later compares changes
  nothing; the model's loop is the old one. Its switch `DISPATCH_ONE = False` is as untested as `REST_HOLD = 0`.
- **STRATA's DETH 127** (`live.py` 42, `machines.py` 38): a default written at MACHINE SEL only; a saved sound
  keeps its DETH. A held voice at 127 does not end by itself; it ends by `quiet_rest` once released and quiet after
  the AMP (43 ms), so a released note stops costing its block. A note that is never released (LEN INF) costs its
  block for good where DETH 70 ended it in a few seconds: the player's choice, nothing on the screen says it.
- **The runner's stack** (`run_blocks`, `i7_0`): every block from the first block's stack top, as a unit's caller.

## 3. Time and memory

Nothing measured in cycles. Counted here (lines of the generated assembly that carry an instruction, `grep -c ";"`,
not bytes): `fascia.asm` 39,601 at the merge base, 39,579 on `rc/v0.55` (LIGATURE's chain gave back more than the
rest rule took); `perc.asm` 2,867 to 2,880 (`keep_triggers`: 13 more, once a block, one of them T-C1's). The rest
rule adds about 20 instructions and three loads to `gbefore` for every slot of the walk on every block without a
note (read, not timed). Bytes to spare in the DSP image after v0.55: not stated in the tree; the build session's
figure is wanted in `TAKEN-v0.55.md` (553 after v0.54, less the rest rule, plus LIGATURE's 528).

## 4. What nobody asked

**The subsystem taken: every way a voice of the walk goes silent without the player asking**, read whole (where
Q-R-13 points since the reporter's answer of 2026-12-09: one light track beside it, so not load). Read:
`perc/program.py` 60-119 and 180-262 (RELS, QUIET, `quiet_rest`), `strata/program.py` 296-312 and 586-598,
`strata/live.py` 205-270, `fascia/program.py` 1386-1400 (the note-off), `guard.py`'s left-out, rest and deadline
paths. Played: STRATA's model, held. **Next in turn: the machine pages' screens in the emulator** (owed since
REVIEW-v0.54; no emulator in a scheduled run so far), then each engine.

The ways, and what each needs:

| way | needs | seen on the screen |
|---|---|---|
| STRATA rings down (DETH under 127) | nothing: it was the init patch until v0.54 | no; **gone as the default in v0.55** (measured: notes 36, 60, 84 held 12 s, each second within 0.1 dB; DETH 126 loses 2.7 dB a second, so 127 is a step, as the manual says) |
| FASCIA's init vibraphone rings down | nothing: the owner's choice | no; the quick guide now says so |
| `quiet_rest` | the key released, then 43 ms quiet after the AMP | no; by design |
| the walk leaves it out; v0.55: it rests 21 ms | a frame near LIMIT | the CPU mark |
| its deadline (FASCIA) | a frame at HARD | DEADLINE n on the FUNC line only |
| a kept STRATA / ORGAN / LIGATURE / CONTOUR / SPALL voice runs the frame late (K-B1) | a rest, then no room | **nothing** |

- **Does stock have this and is ours weaker?** Stock's voices are never left out by a budget of ours; a stock
  machine's cost is Elektron's to bound. Ours is weaker by construction, and v0.55 makes the weak moment longer and
  rarer (21 ms holes in place of a buzz). Whether a 21 ms hole in a pad is better than the buzz is the owner's ear;
  he chose render D.
- **Measured or assumed?** REST_HOLD 32, REST_KEEP 64: the owner's ear on a render (measured in the only way that
  counts for sound). REST_ARM 8 and STRIKE_QUIET 8: each set by one runner case failing (`qwrap`, `qr12`), two
  scenes; assumed for every other tempo and density. **"A kept voice fits": assumed, and K-B1 is what it costs when
  wrong.** How often the rest triggers when it need not: in the arithmetic at K 1.85 and K 2 the pad would have
  ended under HARD on every block, and it is out 36 % of them (v0.54: 50 to 67 %, at block rate). The honest
  number for a player is still K, which nobody has.
- **The first five minutes.** MACHINE SEL -> STRATA -> a held key now holds. It is also louder than v0.54's patch
  (peak 0.87 on the model; REVIEW-v0.54 measured 0.75 for DETH 70 and 0.87 for 127): nothing has rung down when
  the partials are all in. VOICES 1 as before.
- **What can never be seen.** The table's last row. And a rest itself is seen only as the CPU mark the old chop
  also showed: a player cannot tell which GUARD behaviour he is hearing.
- **Never tested because its author wrote the test.** `grest`: the scene, the K and the order in which the rule
  was tuned are the ones it is tested on (K-B1, R-C1, G-C1).
- **A simpler way.** The chop was the x 1.25 growth and nothing else at a frame the voice fitted: one in, 1.25 x
  asked, out, eased, in. One mechanism instead of three (RECENT, KEEP, TRIGPREV): after a voice comes back from a
  left-out block, expect its measured cost with no growth for N blocks. It does not rest a voice that does not fit
  (it stays out, as v0.54), and it cannot enter one untested. It would not give render D's 21 ms / 43 ms cadence
  where the voice truly does not fit two blocks in three; the "tested" proposal of K-B1 keeps the owner's cadence
  and is the one I would take. Proposed, not built: no runner here.

**The users' reports, each with a cause** (QA's assessment of 2026-12-09):

| id | complaint | cause |
|---|---|---|
| Q-R-13, FASCIA and STRATA fade or cut out on their own (now: with one light stock track beside them) | recurring | **Part answered, part unexplained (B by the charter).** STRATA's fade on the init patch: P-B1, taken in v0.55 (DETH 127). FASCIA's init: by design, now written down. A **cut** at low load: no cause in the DSP side as read (the table above: every other way needs a released key or a full frame). Not followed: the ColdFire side, the frame sent while a machine page opens or a pattern plays (TAKEN-v0.54 named it as v0.54's work item; this diff has no ColdFire change). v0.55's rest does not address this report and should not be announced as its fix. Still wanted from the reporter: the version, the project or preset, ten seconds of audio. |
| Q-R-13, JUNCTION HAT and CYMBAL glitch and skip | recurring | **Unexplained** (B). The rest excludes JUNCTION (SHORT_STAMPS); v0.55 changes nothing for it, except that a kept pad now takes the frame for 64 blocks, in which a hat left out three blocks in a row is stopped (STEAL_SHORT): not seen in the arithmetic at K 2, one drum stopped at K 3 on both rules. |
| Q-R-15, where the master clip's switch is | new, a docs item | Not in this diff: the guide generators' changes are STRATA's and FASCIA's lines only. One line in the release post. |
| Q-R-14, the master volume after the clip | a request | Open: one test on a unit, on the owner's list. |
| Q-R-10, MAIN records nothing | open | Unexplained, unverified; nothing new. |

## 5. Optimizations

None done: no cost model in this run. Proposed: none new (TAKEN-v0.54's 4.2 and 4.3 stand as deferred).

## 6. For the build session

- K-B1: the kept voice tested (its whole cost against HARD), or at least no blind entry for the stamps with no
  deadline; `grest` at K 2.5 and with STRATA as the rested voice.
- R-C1: `TRIGPREV` only where a rest starts, or the commit's claim dropped; `grest` with a strike inside a rest.
- G-C1: a control run with `REST_HOLD = 0`; t1..t3 sounding at K 2; the docstring's "near block 350"; 600 blocks.
- T-C1: `TRIGNOW` and its store out (`guard.py` 122, 235-236; the assert at 130).
- `guard.py`: `_around_shared`'s docstring (I4); `assert CLICKLESS or not REST_HOLD`.
- The release post: Q-R-15's line; the rest is a change under load only, not Q-R-13's fix.
- `TAKEN-v0.55.md`: the DSP image's bytes to spare.

## 7. Not checked

- Anything on the SHARC runner or the ColdFire emulator; cycles of anything; whether `fascia.asm`, `perc.asm` and
  the code JSONs are fresh from their programs (the gate's `code-fresh`).
- `restsim.py` holds every cost constant, has no strikes, no LOOSE or OFF, no trigger floors, one voice resting at
  a time by construction of the scenes, and takes HARD - LIMIT as P/16 (a measured tail). It says what the rule
  does with such costs, not what a unit does.
- Whether KEEP and RECENT's 32 words load as zeros (bounded either way, above); whether the ColdFire can send a note-off of an earlier note after a newer note-on on one track.
- The screens (no emulator; the diff has no drawing code). The manual and quick guide as built (the PDFs and HTML
  were not opened; the generators' diff was read).
- The bench's feedback folder itself (`De-Pattern/DN2-Rift-bench` is not reachable from this scheduled run).
- STRATA's hold on the DSP (the model only); FASCIA's models were not run this time (REVIEW-v0.54's `held.txt`
  stands for its init patch).
