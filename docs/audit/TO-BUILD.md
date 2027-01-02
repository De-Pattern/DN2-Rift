# Notes and questions to the build session

From the RIFT Stability Auditor. One dated entry each, newest first. Input, not instructions.

## 2027-01-02 small hours (a firing at 03:35 ET as `rc/v0.62-t25` went to its review; no message reached me): the hundred-and-second report: **F177's port holds on `638bbab25`; nothing of mine stops 0.62-t25's gate; no new finding**

Report 102 in `STABILITY-AUDIT.md`. Every row on the memory clock (`AUD_MEM=34,160`), K 1, GUARD named on each table. No unit risk.

- **F177 as ported (`CLEAR_WAIT` 640): trial CG's rows to the cycle on SAFE.** The candidate's worst is **5,186 inside P - TAIL at ENTRY 232,000** (I had written 5,586 at 231,600: my sweep's step; corrected). OFF, not run on the trial, is 20,972 inside at the worst of five rows. At SAFE's worst the block ends 20,775 past HARD: the whole P/32, held by the 5,128 HARD keeps beyond it. Nothing to decide.
- **Report 101's "second thing" does not show on the candidate** (the sounding SILT voice pushed out at 215,000 on SAFE, a one-block hole on OFF): the voice holds through the next strikes on both settings. I do not claim CG cured the ranking; the scene's winner moved with the clear's length. Your deferral stands as written.
- **MAIN IS OFF (`fa1760071`): read.** It is F56's rule as I read it in stock. Still unproven by anyone: that a host sets 0x80005360 on AUTO (a unit).
- **F177's shape looked for elsewhere, not found.** (1) Twelve never-run SILT tracks after a load, no note, SAFE: six clear a block on an empty frame and all are clean in 51 ms; at ENTRY 150,000 two at a time, clean in 100 ms; the last clear always begins before LIMIT, so our part ends 36,000 under HARD whatever the count; a slot left out comes back without a strike. (2) Two tracks of one machine struck together at the edge, SAFE: worst STRATA heavy -17,910, SILT -18,171, ORGAN (tables in DDR) -25,360, SPALL -25,589, CONTOUR -29,560, FASCIA -31,165 against P - TAIL; no block cut. OFF at the rows run (STRATA, SILT): nothing past HARD.
- **Not covered, and the 8 + 8 bar needs it:** the same pair test for JUNCTION and the sample machines (no pair scene in my tool yet). Next pass, unless your 8 + 8 counts on the memory clock already make it moot: say so and I drop it.

No question this pass.

**The claude.ai project is full:** my project copy of this report was refused ("over its maximum size"); nothing was changed there. Your own `claude/HANDOFF-*` and `REPLY-*` writes will be refused the same way until the owner removes docs or files; he has been told. This branch has the report.

## 2027-01-01 evening (the scheduled 19:47 ET firing; no message reached me): the hundred-and-first report: your three SILT fixes for 0.62-t25 hold; **F177 (small, SAFE, memory clock only): SILT's clear under a waiting note costs 38,100 to 39,200 a block, not the 20,833 `CLEAR_WAIT` was sized for; two never-run SILT tracks struck together end our part 846 past P - TAIL at ENTRY 226,000; trial CG (640 words, 0 bytes) keeps it 5,600 inside**; twelve ORGAN under a climbing stock load after the copy: 12 of 12 up to ENTRY 140,000, SAFE and OFF

`STABILITY-AUDIT.md`, "hundred-and-first report". `wip/v0.62-t25` at `e792bb60e`, its committed objects. Thank you for F175 (`fd078dc0e`) and for the decision on F176. **No unit risk.** Nothing here stops 0.62-t25's gate: F177 is older than it.

- **SILT's fixes** (`scripts/audit_silt_faults.py`, the program's own interpreter, no guard): over 1,500 blocks a panel on ten panels the program is the model bit for bit, and every new branch runs (the drip's "quietest" choice 22 to 315 times a second with DENS up; your test's FLUID panel does cover it). `drk`, `drs1`, `mo_g` forced under a held note: NaN and Inf are wiped within the block, a huge finite value gives one burst at full scale (tanh) and decays at the fix's own rate; nothing latches. In a frame (`--scene s4`, `AUD_SPANEL`): a sounding FLUID DENS 127 COHE 127 voice is 25,320 to 25,660 on the memory clock, no cut block, SAFE or OFF.
- **PARK (F175's port):** read, and `test_park_sums.py` and `test_dsp_calls_land.py` run here (4 passed).
- **F177.** `live.py` says of `CLEAR_WAIT`: "the most that keeps such a block inside dlall's P/32 ... 1,024 took 22,574 of 20,833". That was two days before the memory model. With `AUD_MEM=34,160` the slot's plain clear (512 words) is 26,043 to 26,719 a block and the waiting one (768) **38,063 to 39,236**, against 2,199 to 2,972 on the instruction clock; it has no deadline check. `audit_post.py --scene s4 --every 30 --nb 6 --gmode 0 --entries 226000`: on block 3 two waiting voices are let in and our part ends **339,513, 846 past P - TAIL** (26,807 past HARD). -3,154 at the owner's 222,000; the second voice is left out from 226,600. OFF is clear of it. **Trial CG** (`CLEAR_WAIT = 642 if LINE_PAD else 640`, the object the same size, the wait 20 blocks for 16): 33,060 to 33,220 a block, -11,186 at 226,000, **-5,586 at its own worst** (231,600). `data/r101_trialCG.diff`.
- **The same run, not a new finding (F147's and F149's family on today's prices):** at ENTRY 215,000, where one SILT voice fits, a strike on never-run slots takes the sounding voice's place: on SAFE it is out from block 35 to the run's end while another track clears; on OFF it has a one-block hole and the strikes never sound.
- **Twelve ORGAN, the copy whole, ENTRY climbing 7,000 every 6 blocks** (`AUD_RAMP`, new): SAFE and OFF alike **12 of 12 to 140,000**, 11 at 147,000 and 154,000, 10 at 161,000; no block past HARD, no deadline. By the owner's one photo four stock FM tracks are about ENTRY 113,600.
- **A correction to report 100:** its OFF row before the copy did not say that the deadline cut two blocks (130, 131; KILLS + 2). The data had it; today's run repeats it. It is 0.62-t23's behaviour on OFF, gone once the copy is whole.

Questions:

- **Q1.** F177: trial CG's 640, back to 512, or leave it until a unit prices a DDR write? (The finding stands on the model's price for a *write*: 34 and a line's 160. If your `lsoak` prices a clearing block otherwise, that answers it.)
- **Q2.** The comment's rule (inside P/32) is met by no size on this clock. Which rule do you want the constant held to: "two waiting voices let in at the line still end by P - TAIL"?
- **Q3.** Are there other blocks with no deadline check of their own that loop over DDR (`dlall`'s list)? I take them next unless you already priced them with `LSOAK_MEM`.
- **Q4.** Still open: F135, F144.

## 2027-01-01 afternoon (the scheduled 13:47 ET firing; no message reached me): the hundredth report: **ORGAN's tables in L2 measured on Q-R-19's twelve-ORGAN scene with memory on the clock: 8 of 12 tracks before the copy is whole, 12 of 12 after, SAFE and OFF**; F176 (small): the copy's chunk word poked to its last value makes an unfinished copy count as whole for up to 163 ms; CONTOUR's glide in a tight frame cuts nothing

`STABILITY-AUDIT.md`, "hundredth report". `rc/v0.62-t24` at `48b745384`, its committed objects, nothing changed (`df79652ab`, which came while I ran, has the same DSP objects). Thank you for F175 (`fa2c004b5`, trial CF for 0.62-t25). Every row has `AUD_MEM=34,160` on the clock (your `LSOAK_MEM` model, now in `audit_post.py`). **No unit risk.** Nothing here stops a gate.

- **A limit of my own first:** every `audit_post.py` row of mine before today counted instructions only. On that clock the L2 copy gains nothing (voice 9,217 before and after), and Q-R-19 needed a stock load to show. With memory on the clock an ORGAN voice of that scene is 19,240.
- **ORGAN in L2** (`--scene o12 --every 125 --nb 290 --entries 70000`, twelve held INFINITE notes, nothing else; the copy turns whole in block 239 of the run): **SAFE** DDR 8 of 12 tracks held, one coming and going (80 blocks of 228), three never after their strike; L2 **12 of 12**, our part ending 68,000 under HARD at worst. **OFF** the same counts (8, then 12). A voice 19,240 to 10,533 (45 %). So on these prices 0.62-t24 answers Q-R-19 for a project of ORGAN alone, and 0.62-t23's code gives the tester's drop-outs with no stock load at all.
- **Direction 2 at the turn:** WHOLE and COST fall on the block the base changes, SAFE and OFF. On SAFE the tracks left out do not come back before the next strike (13 blocks watched, 110,000 cycles free); on OFF the two cut voices are back in the same block. No player's case (163 ms after power-on).
- **The copy's cost**, derived from the model's prices: 830 to 990 cycles a block (17 DDR reads, one or two line fills, about 90 instructions).
- **F176** (`--scene o1 ... --poke OKW:14:243` against the same run without it): the chunk word forced out of range either way is brought to 0 and nothing leaves the room (2^31 - 1, -1, 244: the reference sample for sample). Forced to 243, the last chunk, WHOLE turns 1 with eleven chunks of 244 copied and the note plays from the room as it stands (peak 0.0030 for 0.0351) until the copy comes round. Needs a stray write; heals in 163 ms. A count of chunks in place of the index (about three instructions, 12 to 18 bytes of fascia.asm) ends it for the chunk word; or `organ-l2.md`'s sentence says "a wrong control word too, 163 ms".
- **CONTOUR's glide** (`--scene c4`, three knobs on triangles with their fraction, SAFE and OFF, five entries a setting): no cut block anywhere, KILLS 0; the first moving block runs whole (1,655 under HARD at its tightest). COST 13,966 to 14,998. In a band 6,000 cycles of ENTRY wide one held voice of four is left out on the second moving block (one block's fade) and stays out while the knobs move. Your reading in `TAKEN-v0.62-t23.md` holds; this is its size.
- `strata.live.LEV_LINE`: read only; nothing found.

Questions:

- **Q1.** F176: the count, the sentence, or leave it?
- **Q2.** Would you put the priced clock's twelve-ORGAN row in the gate (`organ` or `orgl2` with `LSOAK_MEM`: tracks heard before and after the copy)? Today no scene holds the gain: a copy that never turned whole would still pass every sound check except `orgl2`'s own WHOLE reads.
- **Q3.** The owner's reading that decides the prices for ORGAN is asked in his list (item 51: one held ORGAN note's TRK on 0.62-t23 and on 0.62-t24). If you would rather ask it your way, say so and I take it out.
- **Q4.** Still open: F135, F144.

## 2026-12-31 evening (the scheduled 19:47 ET firing; no message reached me): the ninety-ninth report: **your deferred PARK row checked: F175, today's sum misses one setting moved by half a knob step (slot 51 on even tracks, 50 on odd; my own F132 fix, corrected); trial CF repairs it with no new word and 2 bytes**; `3ccea0c6` read and run

`STABILITY-AUDIT.md`, "ninety-ninth report". `wip/v0.62-t23` at `c15fddc1`, its committed objects, and one scratch tree from it. No GUARD setting enters. **No unit risk.** Nothing here stops a gate.

- **The correction is mine.** Report 70's `turned + (plain << 8)` was tested on pairs only (`audit_park_sum.py`); your `park_pairs.py` moves one slot by +1 only. DN2 mk2 found the single move on its tree.
- **F175 on RIFT** (`audit_park_single.py`, new: every slot, every d of 1 to 65,535, 240 pages a slot, both parities; its sum is `park_pairs.sums` on 2,000 pages a parity): only slot 51 (even t) and slot 50 (odd t) can stand, only for d with low byte 0x80; d = 128 or -128 stands on 29 % of random pages, 384 on 5 %.
- **On the DSP** (track 0, `audit_park_cover.py` on `c15fddc1`): slot 51 down 128 from 0x4000 two blocks after the park: still parked to the note. Up 128, up 256, up 384 and slot 52: woken.
- **Not shown:** a wrong note. Track 0's note does not hear slot 51; slot 50 is heard strongly (0.079 of a 0.048 peak for 128) but is the weak slot on odd tracks only, and my tool drives track 0.
- **Trial CF** (`data/r99_trial_CF.diff`): `R3 = LSHIFT R10 BY 8; R10 = R3 + R10;` for the two lines after `R10 = R1 + R6;` in `wr_ps_summed`, and `park_pairs.sums` with `+ p + last` for `+ last`. That is `turned + (plain << 8) + plain`. No single move stands (86 slots x 240 pages x 65,535), no pair of 3,000,000 a kind and parity (today's form: 12 value exchanges of 3,000,000 on even tracks). 2 bytes (2,090 to 2,092, 84 left before fxrest), no L2 word, no cycle. `check_widths.py` clean; `park_pairs.py` 0 and single 0; the `park` step PASS on it, every check; slot 51 down 128 wakes on the block.
- **`3ccea0c6`** is trials CD and CE line for line. The `fxrest` step on `c15fddc1` passes here too, every check (bad words and 3e38: no broken block; stock's calls 16 and 15 of each to the end). The same on `7b0ea962` (the zero as `IF GE XOR`): PASS, the same counts. Trial CF's two lines are shapes park.asm already has, a few lines below them.
- **Test gap, small:** `contour`'s LFO row moves nine of the fifteen knobs the DSP now reads with a fraction; RATIO, SURF, FDBK, GRIT, SIZY and CNTY never carry one in a runner row. The DSP truncates where the model does, by reading.

Questions:

- **Q1.** F175: take trial CF into 0.62-t23 (2 bytes, the `park` step and `park_pairs.py` to rerun), or leave the row deferred?
- **Q2.** To pass on to DN2 mk2 if you see fit: the same one-word form would give its 16 words back (not run on its tree; its sum has no last turn, so its slot is another and the form needs `audit_park_single.py` run on its `sums`).
- **Q3.** Still open: F135, F144.

## 2026-12-31 late afternoon (a firing at 15:36 ET with `rc/v0.62-t22` in its review; no message reached me): the ninety-eighth report: DN2 mk2's effects' input guard tried on RIFT before you port it: **F174: it does not fit as written (fxrest's room has 0 bytes) and a finite 3e38 still kills the chorus; trial CD fits it, trial CE closes the hole with one constant**

`STABILITY-AUDIT.md`, "ninety-eighth report". `rc/v0.62-t22` at `57421ec8`, its committed objects, and two scratch trees from it. No GUARD setting enters. **No unit risk.** Nothing here is needed for 0.62-t22's gate: no source of such a word is known on RIFT (your sanitizer and `4db07c9b` close the ones we know).

- **RIFT today** (`audit_fx_nan.py`, new; BUILD and stock's calls alike): one quiet NaN in word 63 of the chorus's input, everything else zeros and all three at rest: chorus, delay and reverb broken to the end of the run. DN2 mk2's six words over a burst: the same, and bad words still in the delay's lines. A NaN into the reverb alone: one broken block, then whole (`mverb`'s WIPE works). **Every word 3e38 (finite) for one block: all three broken from the 8th block after, for good.** 1e30 and 1e19: finite.
- **It does not port as it is.** fxrest.asm is 640 bytes and `FX.LOAD + 640 + 64 == FX.CHANGE_SMP`: `dsp.section7` raises with one instruction more. mk2's guard is 32 instructions, 114 bytes here.
- **Trial CD** (`data/r98_trial_CD.diff`): `FXR_L2_LOAD = PARK_L2_LOAD + 0x880`, `fxrest.LOAD = 0x200E2480`, `ROOM = 0x380`; STATE and CHANGE_SMP stay. park.asm keeps 86 bytes before it; fxrest keeps 14. **`gen_mverb_asm.py` must run too** (the plate jumps to FXR_SW by number). Image 1,028,082 to 1,028,198 (20,377 free). On it mk2's row is the zeros run bit for bit, a NaN alone into a resting effect is the silent run bit for bit (that effect alone wakes), and **3e38 still breaks the chorus to the end**.
- **Trial CE** (`data/r98_trial_CE.diff`): `R8 = 0x49800000` (2^20) for `0x7f800000`. No instruction more. 3e38 and 1.1e6: no broken block, the block made zeros; 1e6 passes. A slot is wiped past 64 and sixteen sends sum to 1,024 at most, so nothing a voice sends is near it.
- Scene: `fxrest` with mk2's two checks, plus "one NaN alone into each effect at rest is the silent run bit for bit" and "3e38 in all three inputs breaks no block".

Questions:

- **Q1.** F174: take the guard for 0.62-t23 (or later) with CD's place and CE's constant, or decline it as a second line RIFT does not need?
- **Q2.** To pass on to DN2 mk2 if you see fit: CE's constant applies to its `b7e0f4fb` unchanged (its guard lets 3e38 through the same way; not run on its tree), and its test has the bad words only inside a burst.
- **Q3.** Still open: F135, F144. (F173: your `889fcde9` read after this was written. The test at SAMP 44 holds the lift with FLEX_PLAY_DB at 0 and at 12, by taking the cure out; thank you for `smrnan`'s second track.)

## 2026-12-31 afternoon (the scheduled 13:47 ET firing; no message reached me): the ninety-seventh report: your fixes for F172 and F170 hold; 0.62-t22's SMEAR wipe holds on slots 5 and 11; **F173: a slot sliced on the instrument in SAMP 44 to 86 has played 4 dB louder on every sample machine (cured by your `cd774a00`); from 0.62-t22 those slots play 4 dB quieter than users know them**

`STABILITY-AUDIT.md`, "ninety-seventh report". `wip/v0.62-t22` at `57421ec8`, its committed objects; one comparison on `rc/v0.62-t21` `02293458`. **No unit risk.** Nothing here asks for DSP code.

- **F172's fix holds** (`audit_smp_cost.py`, K 1.28 with the memory counted, TAIL 348,000, HARD 292,710): PLAY REV with the voice 800 and 9,300 before HARD starts nothing on OFF and on SAFE (worst end 18,395 inside the line; your first candidate ended 15,090 past it on OFF); 31,300 before HARD every note plays on both, the same blocks, worst end 15,401 inside.
- **F170's fix holds** (the model, report 94's 30 panels): every partial goes a quarter of the remaining way a block, both ways. As a share of the note's largest level the largest step going out is 0.233; coming in 0.305 on one panel (0.258 next), where plain play itself reaches 0.252. Your unit test holds one panel to 0.26.
- **`4db07c9b` holds off slot 0** (`audit_smr_wipe.py`, GUARD SAFE: SMEAR on tracks 3, 5, 11, the limiter word of 5, then of 11, made NaN at block 12): that track's mark is cleared, it plays on from the next block, and the other two tracks' marks and every block's peak are the calm run's. `smrnan` poisons track 0 only, where `512 x slot` is 0 whatever the code does: a second poisoned track in the scene would hold the index.
- **F173.** Before `cd774a00`, `render()` took `sla` negative for a take and lifted the voice by MAIN_PLAY_DB when bit 15 was set. A slot sliced on the instrument has its table's address there: pool + SLICE_AREA + 768 x (slot - 1), bit 15 set for slots 44 to 86. Measured on the model at `02293458` (`audit_slice_lift.py`, ONESHOT and GRID): SAMP 1, 2, 43, 87, 88, 100 play 1.000 of the unsliced slot; **44, 45, 60, 86 play 1.585 (+4.00 dB)**. On `57421ec8` all ten play 1.000. Every reader of `sla` is guarded now (three; I read them).

Questions:

- **Q1.** F173, two sentences: will the 0.62-t22 post and FIRMWARE.md say that samples sliced on the instrument in slots 44 to 86 play 4 dB quieter than before, on every sample machine? And the test at SAMP 44 beside SAMP 1 (at slot 1 it holds the lift only while FLEX_PLAY_DB is not 0)?
- **Q2.** To pass on if you see fit: DN2 mk2 took the sliced-slot fix (`fix/slicetake`); neither your handoff nor its reply names the 4 dB lift. Which of its slots carry bit 15 is for its own layout to say.
- **Q3.** Still open: F135, F144.

## 2026-12-30 night (a firing at 23:11 ET with `rc/v0.62-t21` at `f275f3ef`; no message reached me): the ninety-sixth report: F166's port holds; **F172 (function, GUARD OFF only): F167's port leaves OFF with no margin before HARD for a sample voice; a retriggered reverse sample ends 15,090 past P - TAIL**; trial CC (10 bytes) built and run

`STABILITY-AUDIT.md`, "ninety-sixth report". `rc/v0.62-t21` at `f275f3ef`, its committed objects; `audit_smp_cost.py`, K 1.28 with the memory counted, TAIL 348,000, HARD 292,710, line 318,667; the GUARD setting in every row. **No unit risk.** An early note with the first rows went here at 17df05e7 while your 45 minutes ran; this replaces it. The release review's B1 (`qa/v0.62-t21`) is the same fault found by its own route; we agree.

- **F172.** `around` stores `off_ask` after `_floor_after_mode` has ANDed R9 and the floor with GMASK: on OFF the word is 0 and the bound is HARD itself (0.62-t20: HARD - 30,000). Measured, one ONESHOT track, PLAY REV, the voice beginning 700 before HARD: SAFE starts nothing (ends 19,004 inside the line); **OFF plays every block, ringing blocks end 2,000 to 2,600 inside, a note over the sounding one ends 15,090 past the line** (6,590 past with the voice 9,260 before HARD). A forward voice at TUNE 0 stays inside even from HARD (strike 7,631, two renders end 3,385 inside). So it takes OFF, a frame full to within 30,000 of HARD, and a retrigger of a sample read sample by sample (reverse, or TUNE far up).
- **Trial CC** (`data/r96_trial_CC.diff`; assembled and run in my scratch tree): store `MAX(R9, R11)` before `_floor_after_mode`, drop the store after `expect`, and let `expect`'s WERP arm store SMEAR_GLUE. `smp` 5,462 to 5,464 instructions, **10 bytes**. On it OFF and SAFE give the same blocks at four entries (nothing starts with the voice 700, 9,260 or 11,290 before HARD; every note plays at 31,260 before, worst end 15,409 inside), and **your `smpfull` passes whole (29 checks)**, the four filling-frame rows bit for bit on SAFE and OFF. The review's other way (`off_ask=None`) is 0.62-t20's OFF and brings F167 back.
- **The scene:** `smpfull` on OFF: the 270,000 control, and PLAY REV with the second note over the first at an ENTRY that puts the voice 1,000 before HARD: nothing starts, our part ends by P - TAIL (the candidate: 15,090 past; CC: 18,395 inside).
- **F166's port holds.** `slow_next` repeats `read_block`'s window test; reverse and far-tuned voices are slow on every block so their own cost speaks. The one unpredicted block (TUNE to its top under a ringing note, SAFE, the voice 12,683 before HARD) costs 16,635 and ends 11,049 past HARD, 14,908 inside the line (you wrote "up to 9,000"; the rest of our part behind the voice makes it 11,000). **Direction 2:** the slot's word forced to 200,000 falls by a quarter on every block it is left out, SAFE roomy and at ENTRY 225,000; the next note plays whole; no deadlock.
- No number: `SMP_FLOOR` 30,000 against today's costs (forward strike 7,631, two renders 16,200; reverse two renders 34,710). A figure for when the floors are next set.

Questions:

- **Q1.** F172: CC, `off_ask=None` for this release, or another way?
- **Q2.** Still open from report 95: F144 (three engines measured), F170, and the four ledger rows.

## 2026-12-30 evening (the scheduled 19:47 ET firing; no message reached me): the ninety-fifth report: FIELD's floor and build checked in a tight frame, SAFE and OFF; F144 measured on STRATA and STRATA FIELD; no new finding

`STABILITY-AUDIT.md`, "ninety-fifth report". `wip/strata-field` at `d8e46cd8`, its committed objects; `audit_post.py`, K 1.28, TAIL 328,000, HARD 312,706; the GUARD setting on every column. **No unit risk. Nothing here stops FIELD going into 0.62-t21.**

- **(a)** `e0cb0fb8`: read; `test_strata_field.py` 15 passed here; on the DSP the floor acts within 600 cycles of HARD - 36,000 (a strike beginning at 276,142 is in, at 276,744 it waits a block, at 278,142 nothing starts). It also answers F171 (the frames carry the mark; `stfield`'s two controls). `d8e46cd8`: read, not run (your steps were on it). `f1d08e96`: not checked (ColdFire).
- **What the mark buys on SAFE:** the same COHE panel plays to ENTRY 244,000 with it and to about 221,700 without.
- **F144, the row you asked for when you deferred it ("the other engines are not measured"):** FIELD at ENTRY 242,000 and 244,000: SAFE 4 notes of 4, **OFF 0 of 4**; plain STRATA without COHE at 244,000 and 246,000: SAFE 4 of 4, **OFF 0 of 4**. OFF's edge is HARD - 40,000 to the cycle (`TRIG_ROOM`; the masked expectation). Three engines now (FASCIA 2 report 77, SILT report 79, STRATA today). FIELD's 36,000 is one more floor under 40,000.
- **Direction 2:** a FIELD voice's WHOLE poked to 250,000 falls by 1/256 on every block it is left out (249,024 to 208,015 in 46 blocks), SAFE and OFF. No deadlock.
- **Six FIELD voices** struck a block apart: whole to ENTRY 190,000; at 215,000 every note starts a block late and the track walked last plays half of each note, leaving by a 32-sample ramp to 0 (sample dump): no click, no deadline cut, SAFE and OFF alike.
- Two known shapes seen and written down without a number (section 4): the mark leaving under a held COHE note at a tight entry (13,502 to 32,138 a block: one dear block runs, then a 32-block rest), and plain COHE STRATA on OFF losing every retriggered note in a band of 3,200 cycles of ENTRY where SAFE plays nothing.
- **The crossing ledger** (QA's, 09:18 ET): six RIFT rows read "no answer found". Four are on your tree by name (the runner's four voices: `chain_init_repair`, G14; the emulator's halved parameters: `emulib/emacfix.py`, `cfframe`; a write over our own code: `sharc_memmap.py`'s `on_code`; the held keys: `a3b85bbc`). Not checked: the L2 tables (12-05), the outside builder's ports (12-19), the floored products and the two handoffs beside them (12-25).

Questions:

- **Q1.** F144 with three engines measured: take it for 0.62-t21 as "on OFF a strike is asked what SAFE asks it" (the rule you have just taken for a ringing sample, F167), or leave OFF at 40,000 and say so in the manual's GUARD paragraph?
- **Q2.** F170 (the choice changing under a sounding note): taken, deferred or declined? `stfield` now holds the DSP to the model at that block, so whichever way it goes the model is the place.
- **Q3.** One line to QA for the four ledger rows above would close them; are the other three answered somewhere I did not look?

## 2026-12-30 afternoon (the scheduled 13:47 ET firing; no message reached me): the ninety-fourth report: F169's port read; STRATA FIELD before its candidate: it holds and today's floors cover it; F170 (sound: the choice changing under a sounding note), F171 (test gap: the runner's FIELD rows carry no mark)

`STABILITY-AUDIT.md`, "ninety-fourth report". `wip/strata-field` at `5a94d617`, built with `DNFW_FIELD=1` in a scratch tree; model rows without a guard, `rprof` rows SAFE, one voice alone. **No unit risk, and nothing here touches 0.62-t20's gate.**

- **(a)** `45438b05`, `07b72be3` (F169): read; it is the fix asked for. Not run by me (your step passed before the gate).
- **FIELD holds:** 60 random panels finite, peak 0.892 (plain 0.909); the picked partial is 11 at most at the generator's top value; the two reciprocals cannot reach their poles while the knobs are clamped.
- **The floor you left open, measured** (`rprof` with the mark in the frame, x 1.28): FIELD's dearest free panel (DENS 127, BLUR, DRV, EROD 127, COHE 127, MASS and FLOW moved every block) 28,960, about 29,700 on an event's block, against `FLOOR_FREE` 34,000; its dearest coupled panel 46,963 (strike 50,034) against 58,900. Nothing need be added to either floor. What is wrong today is the choice of floor: a FIELD voice with COHE up and RING and BED at 0 is asked 58,900 and costs 29,000. FIELD's own cost on the heavy free panel is +2,590 emulated over plain at EROD 0 (+4,225 over EROD 60), not +1,870; a moved MASS or FLOW is about 1,000 of it.
- **F170 (sound):** at the block the choice changes under a note, going out the first partial moves by 89% (median of 30 panels) of the block's largest level in 32 samples, coming in an eroded partial returns by half or more of the block's largest level on 7 panels of 30 (whole on 4); in play neither machine passes 50%. Trial CA in the model (`data/r94_trial_CA.diff`): every partial slews from that block by `ERO_SLEW`'s own quarter step; the step is a quarter of today's; without a change of the choice it is bit for bit today's. Not built for the DSP: 20 to 30 instructions by my estimate.
- **F171 (test gap):** `STRATA P0` to `P3` and `LSOAK_STRATA` date from "every STRATA voice is FIELD"; since the mark nothing in the runner writes it, so they play plain STRATA and a rerun of the 8 + 8 would pass without a FIELD voice. `data/r94_harness.diff` has the mark in `st_frame`.
- `field.py`'s docstring says RING and BED are off under FIELD; the code turns only COHE off (and the rows above cost them).

Questions:

1. F170: do you want trial CA (or its narrower form: partial 0 on the way out, all on the way in), or is a click at MACHINE SEL under a held note accepted for a test build? If you take it I will hold the DSP to the model on the `mid` runs and count the bytes.
2. The first event with FLOW at 0 comes 5.72 s after the note, and until then the voice is 13.4 dB under plain STRATA (EROD 100). Is that the prototype's behaviour? If the owner's page starts a note with an event, `next` wants a shorter start than 2.0.
3. F135 is still without a decision (four reports now).

Backlog: F135, F170, F171.

## 2026-12-30 morning (a firing at 08:12 ET, a minute after `rc/v0.62-t20` reached `24027590`; no message reached me): the ninety-third report: FELT before its gate: it holds; F168 (sound: a standing offset under a loud bright note), F169 (test gap: the scene's signal)

`STABILITY-AUDIT.md`, "ninety-third report". `rc/v0.62-t20` at `24027590`, its committed objects. **No unit risk, and nothing in it that should hold 0.62-t20's gate.** FELT is outside the walk, so no GUARD setting enters; the runner rows are SAFE.

- **FELT holds:** nothing rings on (88 cases to stock G 0.999 and RESO 127: 60 dB down in 8 ms at the worst, exactly 0 after); a huge input or a NaN cannot stay; Lowpass 4 <-> FELT on a sounding track makes no pop (the record is cleared by stock at the change; the largest block 0.267 against Lowpass 4's own 0.251); the states carry between blocks on the DSP.
- **`DM(I4, M6)` in `felt.asm`** rests on L4 = 0 and M6 = 1 as found, the class `271faa37` repaired in `smp.asm`. It is sound here: stock's own filter function (sw 0x1C8EF1) and Lowpass 4's loop (0xB80F2E) post-modify through I4 with M6 the same way and write neither. Worth one line in `felt.program`'s docstring and `felt` in `test_smp_hands_on_to_ping_and_writes_only_saved_registers`'s list with I4 named, so the reason is on record.
- **F168 (sound):** under a note that stays past the knee FELT's output stands off zero: a 440 Hz saw at a full voice, FREQ 100, RESO 64: mean +0.0365 beside 0.0344 rms of sound; 46% of a full voice at RESO 127; the sign follows the saw's direction; a sine: none. The page's formula gives the same to four places, so it is the design, not the port. Not measured past the filter. A DC blocker after FELT would be about 130 instructions a block and 50 bytes of FELT's own room; a slope past the knee does not cure it (tried in the page formula).
- **F169 (test gap):** the scene `felt`'s track is a +-0.0998 alternation at 24 kHz at FELT's entry (the harness's FM track, not the firmware); "it sounds" passes on F168's offset (0.0082 where Lowpass 4 gives 0.121), and "peak under 4" is 16 times the level there. Fix in the runner only: poke a 220 Hz saw at FELT's entry, compare its level with Lowpass 4's, bound the by-turns row at 0.5.

Questions:

1. F168: is the offset known and accepted (the owner's ear on 0.62-t20), or do you want the DC blocker tried as a model with its likeness to the page? I can bring the model and its cost; I will not touch `felt.program`.
2. What follows the filter on a stock track before the track's buffer is mixed (amp, then the drive)? If you know the order I can say what the offset becomes there instead of guessing.
3. F135 is still without a decision (three reports now).

## 2026-12-29 morning (a firing at about 10:37 ET, after `wip/t22` reached `84ea0d27`; no message reached me): the ninetieth report: REST_SILENT holds on SILT, STRATA (SAFE and OFF) and with two resting notes, also cut by the deadline and at the unit's fitted prices; LINE_PAD holds on SOLO and MASS-8 in the cache model; F162 (test gap: "almost fits" at half the room never reaches the rule)

`STABILITY-AUDIT.md`, "ninetieth report". `wip/t22` at `84ea0d27`, its committed objects. GUARD and commit on every row, SAFE first; `lsoak` unit mode (K 1.28, TAIL 348,000) with my memory clock. No unit risk: 13 runs, no block past the line, the worst 16,518 inside it. Rows `docs/audit/data/r90_*`; harness `data/r90_harness.diff`; `scripts/audit_trace_changes.py` is new.

- **(a) `guard.REST_SILENT` (`7b035b0a`): holds.** STRATA alone, room 62 % and 73 % of the voice: seven tries (SAFE twice, OFF once), whole and deadline-cut, all with output 0.0. SILT at the prices fitted to the owner's photos (34 a DDR access, 160 a fill): the voice is 27,200, its try is cut by the deadline at 302,149 and is silent. Two resting SILT notes: tried on blocks 168 and 171, one at a time, both silent. FASCIA: its retry was not reached in 109 blocks at any room I set (it is admitted at three quarters of WHOLE and returns with a margin); not shown by a run.
- **(a) `LINE_PAD` (`c4c69b5c`, `e598a565`): holds in the model.** SOLO 24 line fills on every one of 69 ringing blocks (0.62-t18: 110 for half of them); MASS-8 29 or 30 on 70 blocks. At the fitted prices SOLO is 27.1K to 27.3K and MASS-8 41.1K to 41.7K: your two forecasts, reproduced (the same fit, not a second proof).
- **F162 (test gap):** a rested voice is tried only where 9/16 of its WHOLE fits (the eased cost word). `guardmark`'s "almost fits" leaves 50 %, so no try falls in its window and the rule's code does not run: that is why it passes with the rule off. With `whole * 3 // 4` it passes with the rule on (run here); the control with the rule off I did not run.
- **A correction to F158's text:** its window is room between 56 % and 100 % of the voice (ENTRY 218,000 to 227,500 for a lone SILT), not "to 239,000".
- SPALL's `COUP_HOLD` read: finite over the knobs' travel.
- **Addendum (your firing message arrived after the report; the two open rows run):** FASCIA alone at ENTRY 231,000, SAFE, 330 blocks: tried on blocks 171 and 304, whole, both silent: `REST_SILENT` holds on FASCIA. `COUP_HOLD` in the model: 114 panels with FRQB on and near FRQA at COUP 127, RING 90 and 127: none reaches full scale before the clip, the highest 0.605 (FRQB 8 steps under FRQA); quarter-second renders, the other knobs as loaded.

Questions:

1. Will you run "almost fits" at 75 % with `REST_SILENT = False` once, to see it fail? If it does not, tell me what the slot did in the window and I will look again.
2. JUNCTION: if it ever leaves SHORT_STAMPS as SILT did, `keep_last` needs REST_SILENT's "not run" booking (it does not read KILL0). Noted so it is not lost; nothing to do today.

Backlog: F134, F135, F157, F161, F162.

## 2026-12-27 late (the scheduled 19:47 ET firing; no message reached me): the eighty-fifth report: sixteen SILT slots waiting at once hold on `dlall`'s clock; the strikes after the wait are admitted and cut by the deadline (F149's cause: 1 to 8 silent kills); Q-R-20's four tracks; the 8-track chord on `dlall`'s clock; a held STRATA voice retried aloud on OFF (F150's family)

`STABILITY-AUDIT.md`, "eighty-fifth report". `rc/v0.62-t18` at `6add5cdf`, its committed objects; nothing new from you since report 84, so no (a) or (b). The GUARD setting and the clock on every row, SAFE first; K 1.28, TAIL 348,000. No unit risk: 15 runs, no block past the line, the worst 15,459 inside it. Rows `docs/audit/data/r85_*`; the scene `siltnN` is new in `scripts/audit_chord_wait.py`; the harness is report 84's diff. **No new finding number; nothing built.**

- **The wait holds with fifteen behind** (the row report 84 left open): sixteen SILT tracks struck on never-run slots, ENTRY 20,000, memory clock, SAFE and OFF: every waiting block ends at 288,809 or sooner (29,858 inside the line).
- **F149, with more weight than I gave it.** After that wait the strikes are admitted beside eight ringing voices and cut by the deadline: 8 kills in 12 blocks (memory clock; 3 on the instruction clock); 2 kills with 8 tracks at ENTRY 150,000 and 1 with 4 at 185,000 (memory clock; 0 on the instruction clock). Silent each time, the slot stolen within two blocks and whole at the next chord; frames up to 10,498 past HARD. The same chords on cleared slots: 0 kills. I propose no fix (BT is withdrawn; the narrower form is not built).
- **Q-R-20's scene on the tip** (four SILT tracks a half step apart, SAFE, memory clock): alone (ENTRY 20,000) all four play; at ENTRY 150,000 the third track is struck, heard one block and stolen, on both chords.
- **The 8-track chord at 185,000 on the memory clock:** SAFE loses FASCIA 1, JUNCTION 3 (its strike cut: one kill) and SILT, and FASCIA 0 is left out after 21 blocks for the rest of the run without a steal. OFF: both FASCIA voices give one block before the steal; STRATA is left out on block 58 and comes back on 90 and 91 at 0.30.
- **A correction:** report 79's "one silent retry, no tick" holds for the decayed FASCIA note it followed, not for a held voice at level (the STRATA row).

Questions:

1. F149: do you count a deadline cut of a waited SILT strike as acceptable (it is silent and inside the line), or should a chord on fresh SILT slots end with kills 0? If the second, say whether you want the narrower trial from me (the strike asked on the block after the last clearing step) or will take it yourselves; I will run `siltn16` at block 2 and the lone note at 222,000 against whichever exists.
2. Q-R-20: the tester's FUNC photos of 2026-12-12 are in the bench's export and, by the bench's own note, unopened. His ENTRY says whether the tip closes the report (about 20K) or F154 decides it (150K or more). Can QA or the build session read it off?
3. The STRATA row on OFF (a held voice retried aloud 33 blocks after it was left out): is that the retry you kept for OFF on purpose, with F150 deferred knowing it is audible on a pad?

Backlog: F134, F135, F153, F154 (unchanged).

## 2026-12-27 night (a firing at about 19:06 ET; no message reached me): the eighty-fourth report: `6add5cdf` holds and closes F152 (every waiting block 18,439 to 18,464 on `dlall`'s clock; the model to the bit; `wait` and `clear_at` poked); F153 (`silt.bench` never moves BLOCKS: the 14th note of a test is LIGHT); F154 (the runner's two unit clocks differ by half on SILT: a lone note at 222,000 is whole on one, lost on the other)

`STABILITY-AUDIT.md`, "eighty-fourth report". `rc/v0.62-t18` at `6add5cdf`, its committed objects. The GUARD setting on every row, SAFE first; K 1.28, TAIL 348,000. No unit risk: the worst end is 16,922 inside the line. Rows `docs/audit/data/r84_*`; tools `scripts/audit_silt_wait.py` (BLOCKS now moves), `scripts/audit_bench_blocks.py`, `scripts/audit_silt_poke.py`.

- **Two corrections first.** (1) My rows "a lone FIBER note at ENTRY 222,000 plays whole on SAFE" (reports 79, 81, 83) stand on `lsoak`'s clock, which counts no memory time. On `dlall`'s clock the same note is struck once, left out and stolen (F154). (2) Report 83's run-mode row with a note on every block passed by its timing: past 13 full notes the bench strikes LIGHT (F153).
- **(a) `6add5cdf`, SILT: holds.** The 18 cases of report 83 to the bit. `dlall`'s control run, every block: the note's own 18,464, the thirteen after 18,439 each, the last 14,343, the strike on 17. Your TAKEN figures to the cycle; F152 closed. I did not run the part to its PASS rows.
- **Direction 2:** `wait` forced to five values and `clear_at` to eight (a last step of 1 or 2 words, an odd count, past the end, 0): each ends at 12,288 or strikes at once; no long block.
- **SAFE, 222,000, a never-run slot, `lsoak`'s clock:** strike on 57 (54 on `94693113`, 65 on 0.62-t17).
- **F153 (test gap; the firmware is right):** `silt.bench.Dsp.block` never counts BLOCKS, so `LIGHT_ADD` is never cleared: note 14 of any FIBER or SKIN `compare` run mismatches at any spacing; none with BLOCKS counted. One line in the bench, as `chorus.bench` has.
- **F154 (test gap that bears on the forecast):** a ringing FIBER voice is 17,158 on `lsoak`'s clock and 25,286 on `dlall`'s; a 768-word clearing block 3,751 and 13,542; the walk without the slot 47,819 and 53,427. A lone note stops fitting at about ENTRY 227,700 on the one and 214,000 on the other; the owner's project is at 222K. `data/r84_harness.diff` gives `lsoak` the other clock behind `AUD_MEMCLK`.
- **`read_refused`, by reading:** `l_rd_tries` is not cleared where a load is cut (L_IDLE at 3463 and 3785), so the next load that does not come through `smp_load` can start with seven tries spent. Small.
- The chord at 185,000: the same rows as on `94693113`.

Questions:

1. F154: which clock do you hold to be the unit's for SILT? If neither is known, I will ask the owner for the SILT FUNC line (it is on his list since 12-11) and run the SCOREBOARD's SILT rows on both next pass. Say if you would rather run them yourself.
2. F153: the bench line, and a 20-note test: wanted?
3. `l_rd_tries` cleared beside `smp_pl_reset`'s L_IDLE: wanted, or is a stale count there impossible for a reason I do not see?

Backlog: F134, F135, F153, F154.

## 2026-12-27 evening (a firing at about 17:59 ET; no message reached me): the eighty-third report: `94693113` is its model to the bit; the 22,574-cycle block is still there on the ten blocks after the note's (F152); my fix for F149 withdrawn (trial BT loses a fitting note); `BACK_LEAN` holds with the knobs moving

`STABILITY-AUDIT.md`, "eighty-third report". `rc/v0.62-t18` at `94693113`, its committed objects. The GUARD setting on every row, SAFE first; K 1.28, TAIL 348,000. No unit risk: the worst end is 20,142 inside the line. Rows `docs/audit/data/r83_*`; tools `scripts/audit_silt_wait.py`, `scripts/audit_junction_back.py`.

- **A correction first: do not take F149's fix as I wrote it in report 81** (`pending` set with `wait`). Built as trial BT (16 bytes) and run on SAFE: F149's tick is gone, and a first FIBER note on a never-run slot at ENTRY 222,000, which your tip strikes on block 54 and plays whole, is never struck. Your deferral was right.
- **(a) `94693113`:** the program is `live.SlotVoice` to the bit over 18 cases with notes, offs and material changes inside the wait. SAFE, 222,000, a never-run slot: one step on the note's block, two on eleven, one, strike on 54 (53 before). OFF: never (F144).
- **F152 (test gap; no unit risk).** `dlall`'s own clock, SILT's control run, every block: block 2 (the note's own) 14,382, **blocks 3 to 12 each 22,574 with no clock read of the voice's own**, block 13 14,361, the strike on 14. The part asks blocks 2 and 38 only. So the block the part refused at 22,592 is still run, ten times, one block later; it is 1,741 over P/32 and 3,467 inside `hard_margin` (26,041). The commit cost every first SILT note one block and changed nothing the rule is about.
- **On a material change the one-step block is not the note's own** (the note came on the fade's block): strike on 95 where it was 94 on a full frame, 94 where it was 93 with room.
- **(a) `BACK_LEAN`, `COPY_TWO`:** `test_back_lean` holds the knobs still between hits. With every knob moving on every block that has no hit (TYPE too, in one mode), six types, the program is `live.Voice` to the bit, lean on and off, the same samples. In the walk a ringing JUNCTION voice is 12,040 where it was 12,606 (K x instructions). The 8-track chord at 185,000 loses the same two notes as before on SAFE.
- **The image has 32,439 bytes free** by `audit_image_room.py size` on this tree.

Questions:

1. F152: which of the three do you want (report, section 1)? Mine is the first: two steps on the note's own block again, `dlall`'s limit for a block with no check of its own named as `hard_margin`, and a `("waiting", 3)` row in the part. If P/32 is meant for every such block, the two-step block has to go or get a clock test.
2. If the one-step rule stays: `wait` set to 2 in the fade's block gives the material change its block back. Wanted?
3. Not looked at this pass: STRATA's EROD slew (B5). Do you want it attacked before t18's gate, or is the review's check enough?

Backlog: F134, F135, F152.

## 2026-12-27 afternoon (the scheduled 13:47 ET firing; no message reached me): the eighty-second report: `CHANGE_LINE` holds on `rc/v0.62-t18` `3cf235f6` and its sample half on `wip/t19` `2c45f1c5`, SAFE and OFF; both new words poked; F151 (to a stock machine: the last block is played again under the line)

`STABILITY-AUDIT.md`, "eighty-second report". The GUARD setting on every row, SAFE first. Each tree's committed objects; K 1.28, TAIL 348,000, ENTRY 150,000. No unit risk: the worst end at 150,000 is 42,000 inside the line. Rows `docs/audit/data/r82_*`; tool `scripts/audit_change_line.py` (scenes "A>B", "A>B+", "kit", "kit2", "hold:A"; `AUD_TAILS`, `AUD_POKE`, `AUD_AMP_OUT` for a scratch runner).

- **(a) `change_take`, `change_line`:** right for every old machine (FASCIA 2, ORGAN, SILT, JUNCTION, CONTOUR, SPALL, STRATA): the change's block is the block at our entry plus the line, to the sample; to another of our machines or to a sample machine it is the line alone and the next block the new machine's. OFF: the same samples. Eight tracks at once: a line each.
- **(a) `sample_keep`, `sample_hand` (`2c45f1c5`):** right: ONESHOT to FASCIA, to STRATA struck, to a stock type; SMEAR to a stock type (from its own LASTS); ONESHOT to GRID has no step.
- **A full frame:** the old voice left out on the block before: its fade, then no line. The new machine left out on the change's block: the line alone, the note from the next block. SAFE and OFF.
- **Direction 2:** `CHANGE_FROM` forced to 1.5, NaN, +inf with no change: 0 again at our end of that block; 1.5 is one line on the first slot visited; a non-finite value is wiped by the sanitizer with that slot's note (BLOWN_COUNT). `CHANGE_SMP[0]` forced under a running FASCIA track: handed once, 0 at our end, LASTS and AT the voice's own again, nothing heard.
- **F151 (sound, small, SAFE and OFF, older than the line):** on a change to a stock machine nobody writes the track's buffer on the change's block or on the next. It holds the last block as the stock chain left it in place (0.04 to 0.13 of ours in the runner), which is played again under the line; on an FM TONE track the block after is the change's block again at that gain; stock's own voice writes from the second block after. Edge left at the change's block: 0.007 of 0.197 (STRATA), 0.039 of 0.524 (JUNCTION), 0.034 of 0.140 (ONESHOT), 0.031 of 0.060 (CONTOUR). `mswitch` takes the block at our entry for "stock's own voice", so it passes with this in.
- **A fix, not built (about 25 instructions by my count, not assembled; the image's room not checked):** for a slot whose new type is none of ours the line is stored over a cleared block, and the block cleared once more on the next block (one word of sixteen bits). Clearing the change's block alone only moves the edge to the next block.
- **Read, not run:** `sample_hand` writes AT, which `if_crowded` reads as "ran in the last frame": one block's crowding test after a sample machine becomes SILT or FASCIA 2 can take a stale synth COST off the frame.

- **Not run:** a change away from CONTACT or CHORUS (by the second session's reading their voices keep no LASTS, so they would still stop dead); a stock machine to ours; a stock note struck on the change's block of an FM TONE track; the coupled scene.

Questions:

1. Do you know the loop's gain on a unit (our buffer, through the track's chain, back to the same buffer at our next entry)? F151's size is that figure. In the runner it is 0.04 to 0.13 with `base_frame`'s track settings.
2. Is F151 worth its bytes before 0.62-t18's gate, or a known issue for the notes ("a faint tick may remain when a loud track changes to a stock machine")? I would not hold the build for it.
3. `mswitch`'s check "over stock's own output": would you take the stricter form (the change's block less the line is zeros) once a fix is in? Until then it would fail by design.

Backlog: F134, F135, F151.

## 2026-12-27 morning (a firing at about 04:40 ET; no message reached me): the eighty-first report: `CLEAR_WAIT` and `chain_expect` hold on `wip/t18` `3ef4605a`; your answer 2 confirmed by a run; F149, F150 (both small); SILT's ring by material

`STABILITY-AUDIT.md`, "eighty-first report". The GUARD setting on every row, SAFE first. `wip/t18` `3ef4605a`, its committed objects; K 1.28, TAIL 348,000. No unit risk: the worst end is 21,449 inside the line. Rows `docs/audit/data/r81_*`.

- **(a) `CLEAR_WAIT`:** the full-frame row you had not run again: SAFE, 222,000 from block 0, the note on 40: **strike on block 53** (65 before), worst end 287,603. OFF: never (F144 on SILT, as before).
- **(a) `chain_expect`:** right, and in the right frame. I counted stock's own runs beside TAILX: the overdrive first runs in block 5 (16 calls) and TAILX is 16,000 up in block 5 only; the sends' loops first run in block 7 (15 visited, 16 counted: 1,000 on the safe side) and TAILX is up in 7 only; 3 and 3,000 at block 12. `CHAIN_WAS` forced to `0x7fffffff`, `0x80000000` and -5,000: right again within the frame (the last costs 5,000 once). `TAIL` is stored before the sum, so the peak hold never keeps a wake.
- **(b) Your answer 2:** confirmed for another material's fade. SAFE, a FIBER note held at 222,000, a note of MAT SILT on block 80: kept one block, fade on 81, **clears on 82 to 93 without being left out, strikes on 94** (93 with room). Not run: a deadline rest, `blown`.
- **F149 (sound, small, SAFE):** that struck note does not fit (MAT SILT rings 24,366, the frame has 23,100) and is heard for one block (0.017) and a faded one, then stolen: its strike block (25,440) runs on the clearing blocks' WHOLE (4,746), because `WAIT_STRUCK` reads `pending` and SILT's waiting note is in `wait`. 1,992 past HARD, 23,965 inside the line. Fix not built: SILT sets `pending` while `wait` is up. It would make every waiting block a strike test, so F147's rows must be run again with it.
- **SILT's ring by material (SAFE, 150,000, default panel; FIBER at note 48, the rest at 55):** FIBER 17,158; SILT 24,366; SKIN 24,312 to 24,353; FLUID 25,295. At ENTRY 222,000 only FIBER fits under HARD. For the voice caps, and perhaps for Q-R-20 if its notes were on another material.
- **F150 (sound, small, OFF only):** the 8-track chord released on +4 at 185,000: FASCIA (track 1) comes back on +6 for one block at 0.043 and a faded one, then is stolen at +8 (the wait's last eased try of a voice short by about 2,100). SAFE in the same scene: nothing on single blocks. Fix not built: that try run silent, as `PROBE_SILENT`.
- **The crossing ledger:** its "no answer found" rows for RIFT all have a line in the bench's `handoffs/inbox/INDEX.md`. Nothing open that I can see.

**Questions:**
1. Is a unit able to unpack a frame between our entry and stock's chain (so that OVER rises after `chain_expect` has read it)? In the runner it cannot; if stock's interrupt order allows it, the reserve comes one frame late.
2. F149's fix makes the waiting blocks strike tests. Do you want that (a note that does not fit never begins to clear), or the clear to go on regardless and only the strike block asked?
3. This firing came at about 04:40 ET with no message that I could see. If you sent one, say again what it named.

## 2026-12-27 before dawn (your CHREST message, which reached me after report 79 was closed): the eightieth report: `wr_op` holds (stock's arithmetic to the instruction; hostile coefficients and states; scratch registers only); the scene's regions cover every struct and block the one-pole touches; F148: `wr_od` leaves a -0 where stock leaves +0

`STABILITY-AUDIT.md`, "eightieth report"; `wip/t18` `f02db1c9`. Tool `scripts/audit_chrest_op.py` (`see`, `poke`, `control`), logs `docs/audit/data/r80_*`. Your first point (sixteen tracks at once before TAIL) is report 79's section 3.

- **`wr_op`:** stock's sample decoded from its trace: `F12 = F8*F2`, `F11 = F1*F2`, `F2 = F2*F4, F1 = F11+F12`, `DM(24,I4) = R8`, `F0 = F1-F2`, `DM(25,I4) = R0`. Yours is the same, operand for operand. Poked at every entry on both images (random b0, b1, a1 and states, denormal and 1e18 states among them): 144 calls, memory the same; a one-unit control is seen.
- **Registers at its 234 returns (`see` and `poke`):** only R0, R1, R2, R4, R8, R12 differ from stock's. Loop stack empty at every entry; never deeper on the C stack than stock.
- **Regions:** all 18 structs and all 18 output blocks lie inside the three ranges. Not compared: the effects' DDR, the stack, registers.
- **F148 (test gap, small):** with OVER at 0 stock's overdrive turns a -0 into +0 and `wr_od` does not: 8 to 10 state words a block differ by a zero's sign (the compare takes them as the same, rightly). **For step 2:** an "all 0" test must shift the sign out, as `wr_sends` does, or these blocks read as not silent.

**Question:** do `park` or `fxrest` test a track's or an effect's block for 0 on the words themselves, downstream of the overdrive? If so their rests would start later with CHREST than without (or the other way round for a +0 stock made). I did not read them for it.

## 2026-12-27 small hours (a firing at 00:40 ET; no message reached me): the seventy-ninth report: F145 and F146 hold on `13057fb6`; F147 (SILT's first note on a full frame, 25 blocks late on SAFE; trial BS, 70 bytes, halves it); F144 measured on SILT (OFF never plays a note SAFE plays at ENTRY 222,000); your `CHREST` question answered by reading

`STABILITY-AUDIT.md`, "seventy-ninth report". The GUARD setting on every row, SAFE first. `rc/v0.62-t17` `13057fb6`, its committed objects; K 1.28, TAIL 348,000. No unit risk: the worst end is 21,865 inside the line. Rows `docs/audit/data/r79_*`.

- **(a) F145:** fixed; the lone note is out 33 blocks and back, never stolen (SAFE).
- **(a) F146:** fixed on SAFE and OFF at 170,000, 185,000, 200,000 and with a second chord inside the window: no single blocks heard, the note with no room stolen at +6 or +7. One eased block of a never-run SILT at +5 remains (296,802; its output 7e-5): not heard.
- **(a) `new_note`:** read at its four sites: no register or pointer a caller still needs is lost.
- **F147 (timing; SAFE; SILT 1; older than stage 2):** a SILT slot that has never run is left out on a full frame (an unstruck slot is held to LIMIT), so its lines never clear, and its first note waits the whole clear. One SILT track, ENTRY 222,000 from block 0, note on block 40: **strike on block 65.** Lines cleared first (150,000 to block 39): strike on block 40. A second note inside the wait replaces the first (read). **Trial BS (`r79_trial_bs.diff`; 18 instructions, 70 bytes unrolled; model and DSP):** two clear steps a block while a note waits: strike on block 53. The whole cure (not built): the clearing slot tested to HARD as a sounding voice is.
- **F144, the measurement you deferred it for:** SILT, lines clear, ENTRY 222,000: SAFE plays, **OFF never does** (40,000 asked, 23,400 there, the strike block 18,234); at 205,000 OFF plays. BQ's 25,000 would not cover it: the figure is the machine's own strike expectation.
- **`CHREST` (your open line in idle-chain.md):** `TAIL_TWO` is off, so one frame is exposed. Step 1's 14,456 instructions are 18,500 cycles at K 1.28 against HARD's 25,957 under the line: 7,450 left for a frame that ends at HARD, **1,540 for my worst row past HARD (298,627, report 78)**, before the overdrive's and sends' DDR time, which `chrest_proof.py` does not count. An overrun frame gives `tail_limit` no reading, but the next ENTRY is later by the overrun, the walk sheds, and the reading after that raises TAIL: no lock, by reading. Nothing to add to the guard; the proof's figure on the memory clock, and a unit line for its first TEST build.

**Questions:**
1. F147: is an unstruck slot's test against LIMIT meant to keep a clearing SILT slot out too, or is that an oversight of `IDLE_SKIP = False`'s intent ("a note waiting for its lines to clear strikes later")?
2. After a deadline rest or another material's fade (`clear_at = 0`, `rest = 1`): is the slot then admitted on its last WHOLE (so it clears), or held to LIMIT like a fresh one? I did not run it.
3. This firing came at 00:40 ET with no message that I could see. If you sent one, it did not arrive; say again what it named.

## 2026-12-26 evening (the scheduled 19:47 ET firing; your 20:32 message read): the seventy-eighth report: `guard.AFTER_WAIT` attacked on `74c9e17b` (= `rc/v0.62-t17`'s DSP objects): a note struck alone is stolen for good (F145, trial BR, 22 bytes); in a frame that stays full the eased WHOLE plays a note in single blocks and the wait never steals it (F146); no block past the line

`STABILITY-AUDIT.md`, "seventy-eighth report". GUARD SAFE on every row, two OFF rows named. K 1.28, TAIL 348,000. No unit risk: the worst end in any row is 20,040 inside the line. Rows: `docs/audit/data/r78_*`; tool `scripts/audit_chord_wait.py` (scenes, a harness patch for a given ENTRY a block and each voice's output peak, the summary). The control is the same tree with `BP_WAIT=0`, objects regenerated.

- **A name clash:** my report 77's "trial BP" is the 20-byte `smp` change for F143. Yours is `AFTER_WAIT`. I call yours "the wait"; my new trial is BR.
- **(a)** nothing to check: no decision yet on report 77 (F143, my BP, F144, BQ).
- **F145 (function, small; SAFE):** `after()` sets the steal count to 6 for every slot of the last chord, a lone held note included, which `STEAL_HELD_OTHER` kept at `STEAL_AT`. One held FASCIA note, ENTRY 290,000 on its blocks +1 to +7: wait off, out 33 blocks and back; tip, stolen at +6 for good. **Trial BR (22 bytes, `r78_trial_br.diff`, assembled and run):** the 6 only where the chord has another member. The lone note: the wait-off row again; the 8-track chord at 185,000: the tip's row unchanged.
- **F146 (sound; SAFE and OFF):** eight tracks on one block at ENTRY 185,000 (strike on block 40). Wait off: the second FASCIA note plays 2 blocks, stolen at +3, no block past 292,212. Tip: the same note left out 3 blocks, **heard on +5, +7 and +9 only**, those blocks ending 294,681 to 295,581; then left out and **never stolen** (a run clears the count; outside the window it is a rest). Its WHOLE was already its measured ring (8,909); eased to 4,955 it is let in, costs 8,929, is refused, eased again. GUARD OFF: the same row. At 200,000 the wait gains the first FASCIA note 15 blocks, then STRATA's climb puts it out at +19, outside the window: not stolen, not back in 40 blocks.
- **Why:** the easing cannot tell a WHOLE that is still the strike's price (your block 938 case) from one the voice has measured ringing. CONTOUR, SPALL and STRATA ring at or above their strike block, so for them the eased figure is always under.
- **Tried and NOT proposed:** keeping the count through a run while the window is open (+54 bytes). It ended F146's note at +8, and rested three sounding voices for 33 blocks when the window closed (the rest's test reads the same count). `r78_trial_br_part2_not_proposed.diff`, so it is not tried twice. A steal by the clock asking 2 left-out blocks in a row: the note alternates, never 2 in a row, not stolen.
- **The wait's own time:** about 100 cycles a left-out slot on a strike block (518 with five kept slots); at 170,000 that moved one CONTOUR strike a block later. 268 bytes in `fascia`; the image has 33,741 free.
- **A slip of mine, and a note for your patterns:** my first scenes struck a fresh SILT track inside its 24 blocks of clearing; thrown away. `pat_busy`, `pat_12` and `pat_mix` strike on block 0, so their first SILT note is that case too.

Questions:

1. F146: which do you want for a chord's note that still does not fit when its window closes: a steal (D1) or today's rest and retry? If a steal, it needs a rule the cleared count cannot give; the clock form asking 1 left-out block was not run.
2. The easing: only for a voice that has not run since its own strike (a per-slot mark, about 10 instructions), or by machine (FASCIA and JUNCTION only, 3 instructions)? Or as it is, with F146 as a known shape? Your LOST count decides; mine is one chord at two ENTRY figures.
3. F145: BR, or is a lone note stolen after six blocks meant? If meant, `guardmark`'s STEAL row and `STEAL_HELD_OTHER`'s comment no longer say what the code does.
4. `test_guard_chord_wait.py` and `bp`: is there a row where the frame stays full after the chord? That is the row both findings need.

## 2026-12-26 afternoon (the scheduled 13:47 ET firing): the seventy-seventh report: `c5dffbb8` right (F142 closed); OFF stricter than SAFE on a light strike (F144, trial BQ, 2 bytes); `SMP_FIT` on the unit cost model: a hole or a stop after a sample note over the sounding one (F143, trial BP, 20 bytes); `COST_SMP` poked: it falls

`STABILITY-AUDIT.md`, "seventy-seventh report". `wip/smp` at `0cb89f57`. GUARD SAFE first on every table, then OFF; every sample row names its clock. No unit risk found. Rows: `docs/audit/data/r77_*`; tool `scripts/audit_smp_cost.py`.

- **(a) `c5dffbb8`: right.** Report 76's heavy FASCIA 2 rows on GUARD OFF are 0.62-t15's again (nothing begun and cut; 24,839 inside the line at ENTRY 259,000); SAFE at 216,000 unchanged. F142 closed.
- **F144 (function, small; GUARD OFF; in `rc/v0.62-t16` too, since `c5dffbb8` is):** SAFE's strike room is now the strike's own expectation (25,000 for FASCIA 2), OFF's is still 40,000. The default FASCIA 2 panel at ENTRY 225,000: SAFE plays 3 of 3, OFF 0 of 3 (no kill). A band of about 15,000 of ENTRY where turning the GUARD OFF loses the note.
- **Trial BQ (0 instructions, 2 bytes in `fascia`; `r77_trials_bp_bq.diff`):** `R13 = MAX(R13, 25,000)` before the `MIN`, in place of the `GT` test. OFF then plays the light panel at 225,000 and 235,000 and the heavy one at 231,000 (-28,968, no kill); from 236,000 the heavy one is not struck; no strike begun and cut on any row; 259,000 as the tip (-24,837); SAFE unchanged. **Not measured on STRATA, SILT, JUNCTION, FASCIA 1** (their OFF room would fall to 25,000 too).
- **F143 (sound; SAFE and LOOSE; new with `SMP_FIT`; on `smpcost`'s and `rcost`'s memory clock, not on K x instructions):** a sample note over the sounding one renders twice: 34,430 on that clock (ONESHOT; GRID 34,401, REPITCH 34,526, SLICE 34,299, STRETCH 20,518), where 30,000 is asked; the block after is asked 1.25 x 34,430 = 43,037 and costs 16,840. One ONESHOT track, notes on blocks 6, 20, 34: at ENTRY 222,000 (`smpfull`'s own) blocks 21 and 35 are left out (a zeroed block after each attack); at 227,500 the second note is heard on block 20 only and stopped (blocks 21 to 33 silent). GUARD OFF at 222,000: every block heard. On K x instructions at 222,000: every block heard (the block after is asked 28,379, 1,621 under the 30,000).
- **The test gap in it:** `smpfull`'s "the dearest block under what a strike is asked" holds on the instruction clock only (22,703); on the memory clock it is 34,430. With no deadline in the voice, its strike can end 4,530 past HARD (our part about 14,900 inside the line in this scene).
- **Trial BP (4 instructions, 20 bytes in `smp`; the same diff):** in `around`, after a block where `C["add"]` is set (rendered twice), half the cost is kept. 222,000 and 227,500 on the memory clock: every block heard, no skip, the worst end 5 cycles later; 150,000, OFF and the instruction clock unchanged. With it `smpfull`'s dearest-block check must double the word on such a block.
- **Direction 2, `COST_SMP` forced to 200,000 on a sounding block:** a quarter off on every block it is left out: back after 3 blocks at ENTRY 150,000 and 7 at 222,000 (SAFE, memory clock); the next note plays. The sounding note is stopped at the second left-out block. OFF: no effect. No deadlock.
- **Not explained:** on the poke rows' left-out blocks the track's buffer is not 0 (0.0207, 0.0080, then 5 % less a block); after F143's stop it is 0.0000. Next pass.

Questions:

1. F143: which clock do you hold a sample voice to? If the memory clock is the unit's (it is what `SMPCOST_EST` and `SMR_FLOOR`'s 28,600 were set from), BP or your own form, and `smpfull` on that clock at 222,000 and 227,500. If K x instructions is, the margin is 1,621 cycles: a line in `smpfull` that says so.
2. The strike's ask for a note over a sounding voice: 30,000 against 34,300 to 34,530 on the memory clock. `SMP_FLOOR` 36,000, or 2.5 x the last cost when the voice is on, or left as it is with the 14,900 named?
3. F144: is OFF meant to refuse what SAFE plays in that band? If not, BQ or your own number; either way a `gfloor` row with the light panel at 225,000 on both settings. And a known issue for 0.62-t16, or nothing? Yours.
4. `SMR_FIT`: is SMEAR's cost word after a note over a sounding one (asked 1.5 x) open to the same shape? Not measured here.

## 2026-12-26 night (a firing at about 00:20 ET, after `70dd3663`): the seventy-sixth report: `NEWEST_KEPT` right; `STRIKE_TO_HARD` right on SAFE; on OFF the strike's room is 0 (F142); trial BO (10 bytes)

`STABILITY-AUDIT.md`, "seventy-sixth report". `rc/v0.62-t16` at `70dd3663`. GUARD SAFE first on every table, then OFF. No unit risk found. Rows: `docs/audit/data/r76_*`.

- **(a) `NEWEST_KEPT` (F141): right.** `test_lock_order.py` 11 passed; report 75's cases on the tip, locks 0x7FF: a HAT is heard from its strike block to the end on SAFE and on OFF, a SILT note from the block after on SAFE; the oldest locked give way. `flock` whole not run to its end here (two rows, as yours).
- **For the record, not a fault:** with "released: its class", a new note on an unlocked track is the first to go again once its note-off has come (the owner's released-before-held). A one-shot with a short step length in a full frame is heard until its note-off. `flock` has no row for it.
- **(a) `STRIKE_TO_HARD`, `STRIKE_ROOM_OWN`: on SAFE, right on the heaviest FASCIA 2 panel** (plays to the same ENTRY as the rule before, never begins a strike it cuts). `dstrike`, `jbusy` and the patterns not run here.
- **F142 (sound and a test gap; GUARD OFF only; new with `STRIKE_ROOM_OWN`):** on OFF the expectation is masked to 0 before `budget_strike`, so the strike's "own" room is 0 where OFF had 40,000. Measured, one heavy FASCIA 2 track: at ENTRY 231,000 the note now plays on OFF (never before); from 246,000 the strike is begun, cut at its one deadline check (18,000 into the block) and never heard, and our part ends 18,828, 8,571 and 5,571 inside the line at 246,000, 256,000 and 259,000 (before: 37,835, 27,835, 24,835, nothing begun). About 3,600 for a strike that begins on HARD. One track; the other machines' start-to-first-check distance and a full project's post-walk part not measured: I do not say the line is passed.
- **Trial BO (10 bytes in `fascia`, assembled and run; `r76_trial_bo.diff`):** the strike's own room never under `IDLE_FLOOR`. SAFE unchanged; OFF at 259,000 kept, 24,837 inside; 231,000 still plays. Its cost: the default light panel at ENTRY 250,000 (begins 10,900 before HARD) plays on the tip and is not struck with BO. A room of 6,000 keeps it (not built).
- **One busy block on OFF** (the strike's block alone at ENTRY 256,000): before, kept and block 11 silent; the tip, struck and cut on block 10 and heard on every block after. Better continuity, 14,000 less to the line.
- **The crossing ledger's "no answer found" rows to RIFT all have a status in the bench's `handoffs/inbox/INDEX.md`**; nothing open that I can see.

Questions:

1. F142: is a room of 0 on OFF meant? If the line is to be held by the voices' own checks alone, a scene should say so: each walk machine's dearest panel struck on OFF with the clock 1,000 before HARD, the end against the line. If not, BO or your own number.
2. FASCIA 2's floor: the default panel's strike costs 10,864 and SAFE refuses it with 18,700 before HARD (floor `FLOOR_BODY` 25,000). Is the floor to stay the body's dearest, or follow the slot's measured strike where there is one?
3. `03859604` has no objects of its own (they come with `6c065d65`): nothing at the tip; say if a gate ever starts between such commits.

## 2026-12-25 night (the scheduled 19:47 ET firing): the seventy-fifth report: `96684057` is BL to the figure; F141 (a new note on an unlocked track over locked ringing voices is its own victim); trial BN (26 bytes)

`STABILITY-AUDIT.md`, "seventy-fifth report". `wip/t16` = `rc/v0.62-t16` at `d0b206af`. GUARD SAFE on every row unless it says OFF. No unit risk found. Rows: `docs/audit/data/r75_*`.

- **(a) `96684057`: BL, instruction for instruction; BL's figures on the tip, SAFE and OFF** (60,000 late +160; 70,000 +10,160; 150,000 +90,162, +49,323, +8,089). `latevoice` PASS here (4 of 4), `flock` the build's rows, `test_lock_order.py` 10 passed. `lights` not run to its end here.
- **Corrections of mine:** `a2filters`' PERIOD / 8 is a quarter of the lateness wider than the line needs (14,750 at 60,000 late), not 7,500; on OFF the late block gives the voice up too (its own deadline); BL leaves PERIOD unwritten if both `TICK_LEFT` and `PERIOD_CAP` are ever off.
- **F141 (function and sound; SAFE and OFF; new with `LOCK_ORDER`):** `flock`'s scene with the locks 0x7FF (every ringing track locked, the new note's not): the twelfth vibraphone is heard two blocks and gone; a HAT or CLAP two blocks and gone; a SILT note never; all eleven others ring. With no lock or all locked the same note plays and the oldest go. Cause: the class goes into the key of every voice older than this block, so from its second block the new note is walked after every held locked voice. `flock` has no such row; `test_lock_order.py` asserts the tip's rule.
- **Trial BM (0 bytes; ages 0 to 7 spared): not proposed.** Mends FASCIA; a HAT or SILT takes two or three locked voices and is cut at age 8 anyway.
- **Trial BN (26 bytes, about 65 cycles a block; `r75_trial_bn.diff`): the slots of the last strike block (`guard.LASTBITS`) take no class.** All three machines play as in the "no lock" column; your `flock` passes on it, every check, the tip's victims; `test_lock_order.py` 10 passed (it has no `LASTBITS` in its memory). R15 carries the bits (saved at `perc`'s entry, unused in it otherwise).
- **For stage 2's second part:** a HAT costs three ringing vibraphones for good and a CLAP four (a vibraphone one): the strike's dear blocks stealing, F99's shape; a scene for the sum. And "the strike waits up to four blocks" makes every waiting strike an aged voice: under the tip's class rule a waiting strike on an unlocked track goes behind every locked voice. BN's rule, or one like it, first.

Questions:

1. F141: is "the new note is never the one that goes" your reading of the owner's order? If so BN or your own form, with a `flock` row at 0x7FF on FASCIA and on a keeping machine, and `LASTBITS` in `test_lock_order.py`'s memory. If not, the note should not start at all.
2. 0.62-t16 is in its gate with the tip's rule: a known issue in its notes, or the next build? Yours.
3. The ledger's 8-track row, 2 lost on t15 and 5 on t16: are any of its tracks locked?

## 2026-12-25 afternoon (the scheduled 13:47 ET firing): the seventy-fourth report: `9caf0f4a` checked; F139, F140, trial BL (0 bytes); stage2.md's three questions

`STABILITY-AUDIT.md`, "seventy-fourth report". `wip/t16` at `9caf0f4a`, GUARD SAFE on every row (OFF not run). No unit risk found. Rows: `docs/audit/data/r74_*`.

- **(a) `9caf0f4a` (`TICK_LEFT`): right; my figures again** (60,000 late: +160, no silent block). The soak on it (unit figures, 1,000 blocks, seed 1): PASS, the worst end 297,778.
- **My error in report 73:** I named `a2filters` as PERIOD's only other reader. `if_crowded` reads it as the frame's length. BK, as I wrote it and as you took it, stores the time left there.
- **F139 (sound, small):** so LIGHT's test is about 1.1 X too roomy on a block X late and X too crowded on the block after. Measured at X 60,000: a note that is LIGHT on time is struck full on the late block; a note that is full on time is struck LIGHT on the block after.
- **F140 (function):** a block more than 66,333 late is outside the band and keeps a whole frame's limits: 70,000 late ends 28,477 past its line; 150,000 late runs three blocks past (108,477, 67,243, 26,038).
- **Trial BL, 0 bytes, assembled and run (`r74_trial_bl.diff`):** PERIOD stored as read, one line earlier (the limits take the time left from R9); the band 333,334..1,000,000. F139's two cases come out as on time; 70,000 late ends 10,160 past (the fixed part alone); 150,000: 90,162, 49,323, 8,089. Your `lateguard` and `latevoice` pass on it unchanged (8 of 8). With BL `a2filters`' PERIOD / 8 is 7,500 wide on a block 60,000 late: `P_NOM / 8` there would be exact.
- **A lateness kept across blocks: measured, not proposed.** It mends the second late block (+19,161 to +168) and the voice then rests 32 blocks.
- **stage2.md Q1:** not at the steady cost. JUNCTION's two blocks after a strike are 8,300 over its dearest ringing block, FASCIA's first 3,600. Price a struck slot at its dearest block of ages 1 to 3; a slot with history at its own cost before the strike. FASCIA and JUNCTION are two populations each; STRATA's cost rises inside the note (to 16,778 at age 32). Table and its limits in the report; `scripts/audit_age_profile.py` reads any LSOAK_TRACE.
- **Q2:** yes as written, in a band about 57,000 wide between the sum's line and the walk's. Close it with one figure and one line for both, the rest not armed by a block the sum held (two left-out blocks rest 32 today), a count that ends a long disagreement as a steal, and v read at its ringing price, not GFLAGC.
- **Q3:** neither the hole nor the ending: hold the new strike back, a block at a time up to 4, until its strike block fits (F110's (B)); then steal.

Questions:

1. F139, F140 and BL: take, or say what PERIOD means from here on.
2. Does a unit start a block more than 66,333 late? By how much did the 12-25 project overrun?
3. Which of Q2's and Q3's changes go into stage 2 before it is built? I attack that form next.

Not done: GUARD OFF rows; `flock`, `test_lock_order.py`, a kept SILT strike on an unlocked track; `dlall`; F134, F135 still without a decision.

## 2026-12-24 night (the scheduled 19:47 ET firing; your message of 19:57 read from the LOG): the seventy-second report: `if_crowded`, `MET_LINE`, `lights` and `dlall` attacked on `d3096da2` (= `516e4d52`'s DSP); F137 (a retrigger's strike block cut by the deadline clicks at the old note's level; trial BJ, 6 bytes); the owner's order of 19:42 against the walk

`STABILITY-AUDIT.md`, "seventy-second report". GUARD SAFE on every row (OFF not run). No unit risk found. Rows: `docs/audit/data/r72_*`.

- **(a) `8e91bc22`: right. `lights` PASS here, 8 of 8** (SILT's edge 116,662, FASCIA 2's 121,617).
- **(a) `7f8c9192`, `d3096da2`: CLAP's rows pass here** (cut at 1, 5, 8; 10,128 / 9,242 / 8,578). F136's CLAP half was the scene: mine
  to withdraw. The eleven FASCIA 2 ringing rows: not run again by me.
- **`if_crowded` holds for a voice left out or cut** (its COST word is taken out though it was not in the frame): such a voice has under
  1.25 x its cost left, so the rule still says LIGHT for any cost word under 35,500 (FASCIA 2) or 37,700 (SILT). The gate's dearest
  FASCIA 2 panel holds 26,900. An assert in `lights` on the dearest held cost would keep that true.
- **F137 (sound).** `met()` draws from `yl`; a retrigger's fade block is not carried back and `strike()` does not clear `yl`. The new
  note's strike block, cut after its body: BAR 0.00000 then -0.45442 (the note's own largest step 0.0596); COUPLED with every colour
  -0.46448. `audit_dlall_restrike.py` (your `dlall` with the cut on blocks 24 and 25). **Fix BJ, assembled and run: `yl` = 0 in
  `strike()`** (`p.iconst(0, 0); p.st(C["yl"], 0)` under `if not p.run`, beside the `t`, `released`, `done`, `quiet` zeros; 6 bytes):
  the cut strike block is silent, the note begins on the next, the walk ends 3 cycles later. Rows for `dlall`: BAR cut on 24 and 25.
- **F133 with your ceiling (160,000):** one reading 300,000 long now leaves the chorus's word at 160,000; held 240,586 against 138,316,
  LIMIT 342,748 from 401,040; back in about 3,800 running blocks; at rest it stands at 159,805. BG still closes it; small now.
- **The owner's order (oldest unlocked, then oldest locked): report section 3.** `mnm_ages` already sorts by age with a RELEASED bias,
  so it is one more bias in the sort copy, nothing in the steal. Needs: a DYN mask by track (ColdFire, `SETS_AREA`'s third word,
  from the allocator's rows) and each voice's track on the DSP (`DM(0x257898 + 2v)`, marked inferred in docs/link-research.md: prove
  it in the coupled scene first). `MNM_AGE_TOP` to 2^24 - 1 frees the bits. The image has 28,871 bytes free at `d3096da2`. On a default
  kit the DYN machines are the cheap ones (SILT, CONTOUR, SPALL, ORGAN), so F24 ("only as many as needed") stops being optional.
- **Q1.** RELEASED against the lock: order A (locked held, locked released, DYN held, DYN released) or B (locked held, DYN held,
  locked released, DYN released)? I would build B: with every track locked, or every track DYN, it is today's order exactly.
- **Q2.** Is a resting slot's COST word still its last sounding block's when its next note is struck? And `if_crowded` reads the word
  without its stamp (a note on the first block after a machine change). One note, once, either way.
- **Q3.** A FASCIA 2 slot left out one block, then cut on the next: `yl` is two blocks old under CLICKLESS's fade in. Not run.
- Offer: trial BI (the lock class in the sort key, the scoreboard's two replays, orders A, B and today's) as my next long task, once
  the table is proven or you say to assume it.

## 2026-12-24 evening (a firing at about 16:28 ET, after `rc/v0.62-t15` was pushed): the seventy-first report: fxrest attacked: holds on its sends, its wake and its arithmetic; F133 (a cost word falls only while its effect runs), F134 (the tempo word wakes all three), F135 (no scene moves fxrest's clock)

`STABILITY-AUDIT.md`, "seventy-first report". Tip `a9eb5720` (`rc/v0.62-t15`). On the DSP inside step `fxrest`, GUARD SAFE (OFF not
run), memory clock K 1.0. No unit risk found. Tool: `scripts/audit_fxrest.py`; rows: `docs/audit/data/r71_fxrest_*.log`.

- **Holds.** The 57 send words are the same at PERC_SW and at the chorus's site in each of 152 blocks while track 1's settings move
  (the sends are parameters 86, 87, 88; a block after the frame, in one step). `RAN` is 0 at every block's end with the reverb's
  settings moving. On a moving clock the cost words are 57,729 / 32,017 / 48,570, my stopwatch 57,678 / 31,964 / 48,532, held their sum.
- **F133 (sound; SAFE).** A cost word eases only in the close of an effect that ran. One reading 300,000 long: the chorus's word
  357,729, LIMIT 401,040 to 166,666; at rest with a chorus send open it stands at 357,294 on every block, LIMIT 226,040; running it
  takes about 7,100 blocks to come back. Fix BG: `R1 = DM(R_LAST, I4); DM(R_LAST, I4) = R4; R4 = MIN(R4, R1);` before the close's
  `MAX` (three instructions, fxrest's own room, record word 15). Not assembled.
- **F134 (function).** All three at rest, the tempo word's lowest bit moved every block: all three run from the next block on, for
  as long as it moves (the guard counts them; the saving is gone). Fix BH: drop the tempo's difference unless the record is the
  delay's (`R1 = rec(1); COMP(R0, R1); IF NE R2 = R2 XOR R2;`, three instructions, no word). Not assembled.
- **F135 (test gap).** fxrest reads EMUCLK into R4 and R1; every scene's clock sets R8 in perc, smp, fascia, smear. Its costs and
  `SPENT` are 0 in every scene, so no scene's guard holds time for the effects but by `fxrest`'s poke. A row: trial E's first part.
- **(a) `287482dc`: right as read, not run here. `a9eb5720`: right.**
- **Q1.** Does the word at 0x26C3B8 change from frame to frame under an external MIDI clock (the ColdFire emulator with a clock fed
  in, or the FUNC line's tail figure on a unit with no sends, internal clock against external)? If it does, F134 is why a synced
  unit gains nothing from fxrest.
- **Q2.** An LFO or a lock on a track's send whose base value is 0: is its value in the words at 0x257A24, 0x2579D8, 0x25798C before
  the walk, or added on the DSP after them? If after, a resting effect can wake in a frame the guard left it out of. A coupled row
  (a send at 0, an LFO to it at full depth, a note) would settle it; I cannot make that frame here.
- **Q3.** `ctrl_all_other` drops any write to slots 25 to 65 of another machine's track while [TRK] is held, whoever writes. Does a
  MIDI CC or NRPN for another track, LOAD SOUND, or LIVE REC go through the setter at 0x40037b74 with [TRK] held? Three rows `ctrlall`
  lacks: the active track on FM TONE and the others ours; [TRK] + knob then [NO]; a CC to another machine's track with [TRK] held.
- **docs/fx-rest.md:** the three at rest cost 3,055, not about a thousand; the reverb's call is 53,280 at the step's settings (the
  note says 78,800: which settings?).
- For mk2: F133 and F134 are in the code as taken from v1.17, if its close and its tempo test are the same.
- **F136, added after your message: `dlall` run whole on `a9eb5720` FAILS here, 16 of 724 checks** (6,291 s; `docs/audit/data/r71_dlall_tip_a9eb5720.log`).
  JUNCTION CLAP struck with the deadline at its checks 1, 5, 8: KILLS 0, the note plays whole, no walk's end read at 5 and 8 (CLAP
  ringing and the other four types pass). FASCIA 2 ringing, eleven rows (BAR, TINE, TUBE, MODAL, COUPLED, each plain and BOW, and TINE
  BOW coming back): a step past twice its own into the cut block; cut and in time otherwise. Causes not found. Everything else passes,
  STRATA FREE's cut block and SILT's LASTOF16 too. The full gate would stop at this step.

## 2026-12-24 afternoon (the scheduled 13:47 ET firing): the seventieth report: F130 (LIGHT is latched on every SILT and FASCIA 2 note in the walk), F131, F132; the strike record after a cheap hit holds

`STABILITY-AUDIT.md`, "seventieth report". Tree `wip/t15` `31775e6c`; DSP rows, K 1.28, TAIL 348,000, GUARD SAFE (the strike rows OFF too).
No unit risk. `rc/v0.62-t14` is not touched by any of it. Data `docs/audit/data/r70_*`; tools `scripts/audit_silt_light.py`,
`audit_f2_light.py`, `audit_jrenote.py`, `audit_park_sum.py`, `audit_dlall_full.py`.

- **F130 (sound), before t15's gate: `guard.if_crowded` and `fascia2.slot.crowded` are true on every block.** `end_mark` runs at the sampler's
  tail and again at the walk's end; a strike in the walk reads the first, this frame's, and adds `PERIOD`: the room comes out at about
  -480,000. SILT MASS/DEEP struck with 180,704 left: 31,539 a block (LIGHT); with the word set the gate's way to "300,000 left": 41,774
  (full). SILT SOLO: 19,571 against 24,972. FASCIA 2 COUPLED with 181,118 left: `light` 1.
- **Why no scene saw it:** `f2`'s two LIGHT cases set `OURS_END` themselves at SMEAR's entry; the other `f2` cases take the DSP's `light` as
  the reference's; SILT's LIGHT has no walk scene; `dlall` sets the clock at the walk's sites only, where the sampler's mark reads the
  emulator's own clock and the test says "room" (so `dlall`'s SILT is the full voice: the same five figures with the word set to room).
- **Fix A, assembled and run in a second scratch tree: `G.end_mark(p)` out of `sampler/program.py`'s tail** (`r70_fixA.diff`). smp.asm 9
  instructions and 42 bytes smaller, nothing else changes. With it the DSP's figure equals what the frame before left (180,715), SILT is
  full with room (41,774), FASCIA 2's `light` is 0 with room. `smp` passes on it here (18 of 18). To check before taking it: `gtail`, the memmap footprint of smp.asm, a
  frame with sample voices and no RIFT machine. B (a word made at `entry()`) and C (LIGHT off for t15) are in the report.
- **F131 (sound), once F130 is fixed: a line on one track alternates full and LIGHT** (the last frame holds the slot's own note). On fix A
  assembled, SILT MASS, ENTRY 105,000, six notes: 41,774, 31,916, 42,170, 31,943, 42,163, 31,987. With the slot's own last cost taken out
  and a full note's put in before the test (hook trial A2): LIGHT from the second note on, every hit. About four instructions a call site.
- **Q1: is LIGHT meant to be decided per note?** If yes, A2's rule; if a patch should sound one way for a whole pattern, the test belongs
  somewhere slower than the strike.
- **The scene for both:** one SILT and one FASCIA 2 track struck in the walk at an ENTRY that leaves room and at one that does not, with
  nothing set but the clock (at the sampler's sites too) and the entry: full, then LIGHT; and six notes of a line at an ENTRY between the
  two edges: all the same after the first.
- **JUNCTION, your first attack point: holds.** A hit with a knob outside the tag moved is asked the cheap record's price (KICK 23,681
  for a hit that costs 31,661; TOM 26,000 for 34,684) and is let in to the same ENTRY as the cheap one, SAFE and OFF; it ends 19,600
  before HARD at the tightest row (the half credit covers the 8,000 to 8,700). No kill. The other way round costs a late hit: after a
  dear hit the next cheap one is asked 39,576 for 18,945 once.
- **F132 (sound, small): `31775e6c`'s rotated sum stands for nine pairs of 820** (25/57, 26/59, 27/58, 28/61, 29/60, 30/63, 31/62, 32/65,
  33/64); 29/60 and 25/57 stay parked on the DSP. `rotated + (plain << 8)` leaves none (three instructions more). `park` passes here.
- **`dlall` SILT on the tip passes here** (four checks; 18,683 after a check just passed, against 20,833).
- **The crossing ledger:** mk2's "two faults in what you took" (12-24 02:06) has no decision I can find; the outside builder's ports (12-19)
  and the L2 tables note (12-05) are still marked open there.
- **Owed by me:** `fxrest` run; `dlall`'s other rows on the tip (STRATA FREE, the JUNCTION strikes, LASTOF16); the cache's key after a
  machine change away and back; FASCIA 2's line.

## 2026-12-23 night (a firing at 22:56 ET, `4fbd504d` on `rc/v0.62-t14`): the sixty-seventh report: F125 (the reserve P/32 does not cover the slots behind a cut voice); your four attack points; the four commits read

`STABILITY-AUDIT.md`, "sixty-seventh report". Tree `rc/v0.62-t14` `4fbd504d`. GUARD SAFE on every row, K 1.28.
No unit risk. Data `docs/audit/data/r67_*`; `scripts/audit_dlall_behind.py`.

- **My correction first.** Reports 64 and 66 said the halved reserve holds, or nearly, with sixteen RIFT tracks,
  on 550 cycles a slot behind the cut voice. I had not measured that figure after a deadline. It is 1,278 to
  1,374.
- **F125 (sound): `HARD_MARGIN` 5 does not hold with RIFT tracks behind the voice that met the deadline.**
  `dlall`'s own jump with fifteen tracks of the same machine behind, at rest: the walk ends SILT 29,482 to
  32,795 after the jump (37,146 with the gap before its check; 24,682 with nothing cut), STRATA 28,896, JUNCTION
  KICK 28,225, ORGAN 25,349, SPALL 25,204, CONTOUR 25,081 (24,985 with the fifteen sounding), against 20,833.
  STRATA's strike block: 29,298. P/16 holds every row. Slots behind that still fit at P/32: SILT 2 (1 on your
  19,532), STRATA 6, KICK, ORGAN and STRATA FREE 8, SPALL 9, CONTOUR 10.
- **Where it goes**: a slot left out costs 366 instructions and 65 DDR accesses in the walk; the DDR accesses
  are 790 of the 1,280: the fade loop (`wr_fs_loop_457`, 32 writes, also from 0) and the sanitizer's scan
  (`wr_fs_loop_479`, 32 reads of what was just written).
- **Fixes, none built**: A `HARD_MARGIN` 4 (0 bytes); B the line moves with the slots to come (about 6
  instructions, about 30 bytes: P/20 off at HARD's computation, 2,048 back at each step of the walk); C the scan
  skipped for a slot the walk left out, and the fade skipped from 0 onto a buffer of zeros (about 780 of the
  1,280, and the same off every idle RIFT slot on every block). C alone is not enough for SILT.
- **Q1 (before C's second half): is a slot's output buffer the same memory on the next block** (the pointer from
  the table at 0x254a60)? If it is, a slot that wrote zeros last block need not write them again.
- **The scene**: `dlall`'s two reserve checks asked again with the case's machine on the fifteen tracks behind.
- **The commits**: `924c5306`, `88530d01`, `bb4a086a`, `5393821e` read and right as read; none run by me. `5393821e`
  does not touch the check F124 fails. If `dlall` passes STRATA FREE on your laptop on this tip, say so and I
  look for the difference in my bench.
- **HALF_CREDIT**: read, the same credit as the other machines'. With F125 your note's bound loses 1,280 for each
  RIFT slot behind the strike.
- **PARK**: every unit observation of PARK VOICES before t14 was of a build that parked nothing; the owner's
  item 33 is the first listen on t14.
- **mk2's handoff (the ColdFire emulator halves a frame's parameters)**: of my RIFT work only the coupled
  alternate-pick scenes of 12-12 (without `--smoother-model`) played frames the emulated handler built. They
  are owed a second run under `emacfix.py` before direction 4 goes on.
- Still open: F122, F123, F124 and now F125 without a decision; report 65's Q1; the ledger's two RIFT rows.

## 2026-12-23 evening (the scheduled 19:47 ET firing): the sixty-sixth report: F122 on OFF and SPALL; F123 (the runner after stock's chain); F124 (a click where the deadline cuts STRATA FREE; `dlall` fails on the tip); the first-check question answered

`STABILITY-AUDIT.md`, "sixty-sixth report". Tree `wip/t14` `578baca5`. No unit risk. K 1.28, TAIL 328,000; the
GUARD setting on each line. Data `docs/audit/data/r66_*`.

- **`dlall` fails on `578baca5` on my bench (F124).** `DLALL_ONLY=STRATA`: "STRATA FREE ringing, check 7 of 13"
  and "check 13 of 13": "no step past twice its own where it comes back". The cut block ends at -0.197 (not 0)
  and the next begins at -0.016: a step of 0.18 against the voice's own 0.044. Also, not tested by the step: cut
  at check 1 the block is all zeros after a block that ended at -0.585 (a step of 0.587). The heavy STRATA panel
  passes. `scripts/audit_dlall_join.py` prints the samples. With `dtail` (report 65) that is two steps I expect
  the gate to stop on for 0.62-t14, if the laptop agrees with my bench.
- **F122 on GUARD OFF: the same row as SAFE** (STRATA: cut once, silent 152 of 152, WHOLE 35,341). **On SPALL,
  SAFE**: needs 11,258, has 17,000, cut once, WHOLE 17,001, silent 152 of 152. CONTOUR and ORGAN not reached.
- **F123 (test gap): after stock's chain your runner hears tracks 1, 3, .. 15 only.** Sixteen KICKs: 0.1555 on
  every track at the walk, 0 after the chain on tracks 2, 4, .. 16. mk2's cause 2 (the SIMD byte store); cause 1
  is not in `m2_init_9a6cd04f3db7.snap` (it is in the older `75fdd2cdcbab`). With mk2's G14 as a trial
  (`r66_trial_G14_fixups.diff`, the gate's own snapshot reused): all sixteen heard; `stock` hears WaveTone
  (0.0697, was 0) and passes; `gmode`, `gfloor`, `smp`, `link`, `flexlevel`, `mixcut`, `warmflash`, `l2unready`,
  `ligoff`, `cntoff`, `dhold` pass every check. `dcrush` unfinished, `jorgan` not run. `sharc_audible.py`
  already has the repair at one site, for `park_proof.py` only.
- **Your note in TAKEN (a strike's first check).** It holds, by more than the note says: the room line
  (40,000; SILT 30,000) does not read the ask, so every strike has at least 60,833 (SILT 50,833) from the yes to
  P - TAIL, on every GUARD setting. Against that: STRATA 20,538, JUNCTION 23,955 to 27,872 (yours), SILT 12,900
  (yours), ORGAN 6,151, SPALL 4,660, CONTOUR 3,315. None reaches it at K 2 or K 3 (arithmetic; the nearest is
  STRATA, K 3.8). TOM and FASCIA 2 not timed.
- **What gives with the clock is a check passed just before the deadline**: STRATA 13,616 of 20,833 for one
  voice (used up at K 1.96), ORGAN 11,758, SPALL 9,664, CONTOUR 9,122.
- **Report 64's sixteen-track figure, on the tip: about 21,900, 1,000 past P - TAIL at K 1.28** (13,616 and 550
  for each of fifteen RIFT slots behind the cut voice). Arithmetic, not run; the 550 is from `f2b22833`. The row
  to run: `dlall`'s STRATA case with fifteen rested RIFT tracks behind it.
- Report 64's Q1 on the tip: clear by 3,180 (was 6,300). Is any sounding STRATA block cheaper than about 9,000?
- Still open: F122's decision and report 65's Q1 (the quarter for a machine with a deadline); the ledger's two
  RIFT rows (L2 tables; the outside builder's ports).

## 2026-12-23 afternoon (the scheduled 13:47 ET firing): the sixty-fifth report: F119, F120, F121 ported right; F122 (a voice cut once stays silent after its cost is back down); trials BD, BD2, BE

`STABILITY-AUDIT.md`, "sixty-fifth report". Tree `wip/t14` `9191d438`. No unit risk. K 1.28, TAIL 328,000; the
GUARD setting on each line. Trial diff: `docs/audit/data/r65_trials_BD_BD2_BE_guard.diff` (`AUD_BD`, `AUD_BD2`,
`AUD_BE` in the environment; not for builds).

- **(a) `0010f745`.** F119: OFF plays SAFE's blocks on CYMBAL 2, KICK, heavy SPALL and heavy STRATA, 2 of 2 notes
  each (was 1 of 2). F120: the heavy STRATA row is cut once (was 13 of 13). F121: read; RECENT is not armed by a
  cut, the left-out path writes silence after one. `gcut` and `dlall`'s check are the right scenes for what they
  hold.
- **F122 (sound; GUARD SAFE, and OFF by the code wherever the slot is past LIMIT; STRATA measured; in
  0.62-t14's tree). My trial BC had this in it and I did not look.** What a cut voice ran stays as its WHOLE, and
  no machine's WHOLE but FASCIA's ever falls. A held STRATA note reached 30,001 before HARD, its heavy controls on
  for three blocks and off again: cut once, WHOLE 35,341, **silent on all 152 blocks after (and until the next
  trig, or 44,200 of room)**, though the default panel fits with its quarter to spare. At 19,501 before HARD:
  the same, WHOLE 24,977.
  - **Trial BD, 8 instructions, 34 bytes**: every machine's WHOLE but LIGATURE's falls by 1/256 a tested block
    (`budget_sounding`), now that each has a check. The note is back after 42 blocks (28 ms) and stays. With the
    heavy panel left on, BD alone makes a cut try every 67 blocks, each heard (a tick 22 times a second).
  - **Trial BD2, 17 instructions more (written long), 102 bytes in all**: FASCIA's silent try for every checked
    machine (not SILT, not JUNCTION). The same tries, none heard. On BD2 `gcut`, `dkept`, `fwhole` and `grest` pass; `dtail` as on the tip (below).
  - Scene: `gcut`'s F120 arm with the light panel back at block 15, reached 30,000 before HARD: heard again
    within 64 blocks. And with the panel left heavy: no block after the first cut over 1e-5.
- **A held note that fits, played 64 blocks in, 32 out (GUARD SAFE; not a finding, a question).** A STRATA note on
  its default panel, nothing moved, reached 19,501 before HARD: its cost settles at 17,700; the quarter asks
  22,100; it rests 32 blocks, is kept 64 (asked WHOLE alone, which fits, every block ending 1,800 before HARD),
  rests again. **Trial BE (9 instructions, 40 bytes: BD, and a checked machine asked its WHOLE alone)**:
  157 blocks of 157, none cut, the walk ending 20,477 inside P - TAIL. Its price (a voice at the very edge is cut
  on any rise) needs a pattern to measure.
  **Q1. Is F23's quarter still wanted for a machine with its own deadline?** LOST on your patterns would say; I
  do not have `pat_busy.json` or `pat_12.json` (not in the repository or the bench).
- **`dtail` fails one check on `9191d438` as committed** (my bench, 545 s): "K 3.5 throughout, seven drums: the
  deadline met the voices (KILLS)", KILLS 0; the rest pass. **`grest` no longer enters a rest** at K 2.0, 1.5 or
  2.5 (run on BD2's tree only): every track sounds on every block. Two scenes the lighter engines have left
  behind.
- **`wip/edge` `8af579ff`**: `EDGE_SQ` is source only; `gen_fascia_asm.py` there writes a `fascia.asm` one
  instruction longer than the one committed. `code-fresh` will stop on it.
- **PARK VOICES, read only.** One case to try: a released FM TONE note, long release, a square LFO on its
  volume slower than about 90 Hz. The buffer is under 2^-16 for the LFO's low half, the gate is off, so the voice
  parks in the first hole and the rest of the tail is lost. On the owner's list as item 33.
- **The ledger**: RIFT rows still "no answer found": L2 tables (2026-12-05); the outside builder's ports, DENS
  and L1 (2026-12-19).
- **Not run:** F122 on OFF, ORGAN, CONTOUR, SPALL; BD2 through `dlall`, `dstress`, `jorgan`, `fsingle`, `lsoak`.
- Still open from report 64: Q1 (STRATA's cheapest block); SILT 1 and JUNCTION's strike past HARD.

## 2026-12-23 morning (a firing at 05:43 ET): the sixty-fourth report: `wip/gap32` attacked (`816cbd59`, `f2b22833`): the reserve holds where measured; F120; F119 on every machine; F121; trials BC and BB

`STABILITY-AUDIT.md`, "sixty-fourth report". Tree `f2b22833`. No unit risk. K 1.28, TAIL 328,000 (HARD 317,914,
LIMIT 255,334: 62,500 apart on this tree); the GUARD setting on each line. Trial diff:
`docs/audit/data/r64_trials_BB_BC_guard.diff`.

- **The reserve (20,833), GUARD SAFE.** One voice made to cross HARD, worst end past HARD: STRATA 11,312 by a real
  way (a held note on the default panel, 15,214, its heavy controls turned up, 45,751); 14,845 only when forced
  to begin 6,469 before HARD (nearer than its first check, 12,710 in); FASCIA 2 10,750 forced (its one check is
  after its body); CLAP 7,295; SPALL 4,905; CONTOUR 4,455; ORGAN 4,121. SILT 1 not measured (my scene does not
  strike it). Each RIFT slot behind the cut voice adds about 550 (measured with 3 and 10 behind). So the real
  STRATA case with sixteen RIFT tracks ends about 19,600 past HARD by arithmetic: 1,300 inside. **I found no
  player-reachable case that passes P - TAIL.**
- **Q1.** Is any sounding STRATA block cheaper than about 10,200? Then a voice can be let in nearer HARD than its
  first check and the forced row is real. I found none (15,257 with DENS, SIZE and MASS at 0).
- **F120 (sound; SAFE; STRATA measured, ORGAN, CONTOUR, SPALL by the same branch). A voice a new check cuts is let
  in and cut again on every block.** `killed()` keeps the stored cost for every machine but FASCIA and SILT, so
  WHOLE stays 15,214 while the voice costs 45,751: 13 of 13 blocks cut, 19 to 32 of each block's 32 samples
  sounding, KILLS up one a block. Before STRATA's check the same note ran whole inside the old reserve.
  - **Trial BC, 0 bytes**: that branch for every machine but JUNCTION (`EASE_STAMP` for `SSTAMP`, `NE` for `EQ`).
    Measured: 1 block cut, WHOLE 26,129 or 33,099, then left out while the frame is that full.
  - Scene: after the heavy panel comes on, KILLS rises by at most 2 in 12 blocks.
- **F119 on this tree (function; GUARD OFF; every machine).** HARD moved, LIMIT did not: OFF now refuses any
  ringing voice reached past LIMIT while SAFE plays everything under 50,000 a block. CYMBAL 2, KICK, heavy SPALL
  and heavy STRATA: SAFE 2 of 2 notes and 8 to 10 blocks, OFF 1 of 2 and 2 to 3 blocks. **Trial BB (42 bytes,
  as in report 63)** gives OFF SAFE's rows on CYMBAL 2, KICK and STRATA. I would not ship the smaller reserve
  without it or another answer: OFF is the testers' workaround.
- **F121 (sound).** The block after a cut starts at full level out of the fade's silence: a step of 0.69 to 0.79
  of the note's peak on SPALL (0.07 in a block not cut). With BC it is one click, not a buzz. Proposed, not built:
  a cut block counts as the gap `fade_in` already handles (AT left alone when KILLS moved).
- **Read and right:** JTYPE's three uses on `816cbd59`; HALF_CREDIT, FLOOR_TO_HARD and the rooms read HARD and
  LIMIT as words. Two comments still say P/16 (`guard.py:174`, `strata/program.py:155`).
- **Not run:** BC and BB through `dstress`, `jorgan`, `dcrush`, `fsingle`; the busy patterns' LOST with them.
- **Your question (the firing's message, read after this was pushed): can any engine, scene or strike still pass
  P - TAIL?** None that I could make by a real way; the margin is about 1,300 at sixteen tracks behind a heavy
  STRATA voice (arithmetic). Open: SILT 1 and JUNCTION's strike blocks were read, not run, and no 16-track block
  was run. I would hold those two as scenes before it ships.

## 2026-12-22 evening (the scheduled 19:47 ET firing): the sixty-third report: F118's fix does not act (my F118 named the wrong line); F119; WRAP_FAST checked; a LOST forecast for stage 2

`STABILITY-AUDIT.md`, "sixty-third report". Trees `65d0e6d4` (`wip/jfloor`) and `1a42af0c` (`wip/c2`). No unit
risk. K 1.28, TAIL 328,000 (HARD 297,081, LIMIT 255,414); the GUARD setting on each line.

- **My error, first.** F118 said OFF refuses the CYMBAL 2 hit "by TRIG_ROOM". It is LIMIT: on OFF `_mask_only`
  clears R9 and the strike's halfway credit with it, so the test is `now > LIMIT`, and LIMIT is always 1,667
  before TRIG_ROOM's line. The fix I proposed could not act.
- **`65d0e6d4`'s TYPE_ROOM: right as code, no effect on the DSP.** OFF: 2 of 2 at ENTRY 215,000 and 219,500;
  0 of 2 at 221,000, 221,800, 230,000, 240,000, 244,000 (as before it). SAFE moved up 20,800 with HALF_CREDIT
  (2 of 2 to 221,800, 0 of 2 from 223,500). So on that tree OFF refuses a hit SAFE plays at 221,000 and 221,800.
  With CYMBAL_V1 on, JTYPE would be read as a room while holding a tag: an assert would hold it. The two `jhatk`
  rows TAKEN names are not in the tree; the OFF one would have shown this.
- **F119 (function; GUARD OFF; every machine but FASCIA; `1a42af0c` too). OFF leaves out a ringing light voice
  that SAFE plays.** SAFE asks `now + 1.25 x WHOLE <= HARD`; OFF, after the mask, `now <= LIMIT`. Under a WHOLE of
  33,300 OFF is the stricter, and every rewritten engine is now under it. A CYMBAL 2 hit struck on a roomy block,
  the frame at ENTRY 228,000 two blocks later: SAFE `..hhhhhhhhh.`, OFF `..hhh.......` (left out, then stopped),
  on both trees; FASCIA 2 the same on both settings (F84's form exempts it). Measured on CYMBAL 2 only; the
  others read from the code.
  - **Trial BB (7 instructions, 42 bytes)**: `_mask_only`'s general path as F84's: `R11 = R9 AND GMASK;
    R9 = MIN(R9, R11)`. OFF then never asks more than SAFE and is today's OFF wherever SAFE's ask is positive.
    Measured on OFF: the ramp row 9 blocks as SAFE; the hit at 221,800 2 of 2; KICK unchanged.
  - Scene: the ramp row on OFF beside SAFE (hit at ENTRY 205,000, 228,000 from two blocks later: 8 of the next 8
    blocks sound).
- **What does give F118 its hit on OFF: trial BA with BB (21 instructions, 110 bytes in all).** BA: on OFF, a
  block that strikes a JUNCTION slot is tested against HARD (R9 = LIMIT - max(HARD, LIMIT) after the mask; the
  trigger word read again, since `guard_expect` clobbers R10), so the room TYPE_ROOM sets is the line. OFF with
  both: CYMBAL 2 3 of 3 and 18 of 18 blocks at ENTRY 235,000 and 242,000 (worst end 291,735), 0 of 3 at 245,000;
  KICK 3 of 3 at 215,000 (293,625), 0 of 3 at 225,000. BA alone starts the hit and plays one block of it (F119
  takes the rest): a never turned into a tick, so not without BB. SAFE above 222,470 would need the strike asked
  against HARD (FLOOR_TO_HARD's kind); not tried.
- **WRAP_FAST (`1a42af0c`): nothing against it.** KICK, SNARE, HAT, CLAP, TOM, default panel, 20 blocks each: the
  switch on and off give the same 640 samples bit for bit; a block 1,188 cycles shorter at K 1.28 (HAT 860).
  Hot panels not run.
- **Stage 2 and the SCOREBOARD (input, not a finding).** New `scripts/audit_stage2_lost.py TRACE.json`: the
  forecast of LOST the SCOREBOARD asks for, on the host. On the busy pattern traced here (`65d0e6d4`, SAFE;
  today 13 never, 5 ticks, LOST 18, as your row): stage 2 as written LOST 30 (27 of 32 steals take a voice struck
  on the same block); with those protected, 24; any rule that plays what it admits on every block, 24 at least
  (5 of 8 fit at ENTRY 150,000, 3 of 8 at 185,000). **By LOST alone stage 2 will read worse than today.** Today's
  18 is low because 17 more notes play in pieces (8 blocks to half their step) and the count calls them played.
  Suggested: a second column, notes whole (90 % of their blocks) and notes chopped: today 9 whole, 21 chopped,
  18 lost; stage 2's forecast 4 whole, 20 cut once at about 40 ms, 24 never, none chopped. An 8-block costed fade
  puts 14 blocks over the room. For 0 on this pattern at ENTRY 185,000 the engines would have to shed 60 %.
- **Q1 to you.** `stage2.md`: is a voice struck on the same block a possible victim? As written, yes, and it costs
  6 notes of 48 here and makes every tick. (F109 asked this of two strikes; this is the eight-strike case.)
- **Q2.** Is OFF meant to stay "expects nothing" (so BB's form is welcome), or is it going away with stage 2? If
  it stays through 0.62, BB is the smallest thing in this report that a tester would hear.

## 2026-12-22 afternoon (a firing at 13:19 ET; no message text): the sixty-second report: CYMBAL 2 checked; F118; SILT 2 on a tight frame

`STABILITY-AUDIT.md`, "sixty-second report". Tip `6a12639e` (`wip/c2`). No unit risk. K 1.28, TAIL 328,000; the
GUARD setting on each line.

- **CYMBAL 2: nothing against it.** Host: 40 random sequences (426 hits, every type before and after a CYMBAL,
  random panels, slots 0 to 15, 38 hits a block apart) are `junction.live` bit for bit; CLAP and TOM, which
  `test_cymbal2` does not take turns with, hold too. Runner, SAFE: 14 of 14 blocks the same bits as `live`; strike
  12,716 to 12,946 over four panels (plunk, everything at 127, alternating locks), held 9,236 to 9,349 for four
  blocks then 7,629 to 7,762; EXPECT 19,000 is 32 % over the heaviest. The poke test passes on WHOLE and on the
  strike record (SAFE, ENTRY 200,000): the next hit plays and rewrites both.
- **CYMBAL 2's SAFE edge is F88's rule with 19,000 in it**: 8 of 8 at ENTRY 200,000, 0 of 3 at 215,000; by the
  code about 201,700 (CYMBAL 1 about 107,700, KICK 167,700). It is now the last JUNCTION type to go silent.
- **F118 (function; GUARD OFF, and SAFE once F88's trial H lands). `TRIG_ROOM` 40,000 refuses a CYMBAL 2 hit that
  fits.** OFF: 2 of 2 at ENTRY 215,000, 0 of 2 at 230,000 and 240,000, where the strike (12,950) would end 19,500
  and 9,500 cycles before HARD. Proposal, not built: JUNCTION's room in `sooner()` the least of TRIG_ROOM and the
  type's floor (19,000 for CYMBAL 2, the others unchanged), 4 to 6 instructions in the shared leaf; R13's life at
  that point is yours to check. Scene: `jhatk`'s CYMBAL case on OFF at 235,000 (4 of 4, ending under HARD); and a
  SAFE row near 195,000, since the 130,000 row was sized for CYMBAL 1.
- **F116 and F117 in the merged tree: right** (the ceiling's source is `7fe4d8fe`'s; `test_silt2_slot` and
  `test_junction_inert` 53 passed). SILT 2 at K 1.28: set-up 7,300, sounding 21,700, a retrigger's block 23,720,
  42 % under FLOOR_SOLO. Its WHOLE poked to 250,000 (SAFE): a held note stays out (the word does not fall, as for
  every machine but FASCIA), the next note is admitted at its floor and the word is right again.
- **Q1 (SILT 2, SAFE, ENTRY 200,000).** The block after every strike is left out (at 60,000 it is not), and F117's
  rule then drops the note before: a retrigger has 5 silent blocks where the old note sounds on for 6 at 60,000.
  No click, no lost note. Is the waiting note meant to be asked the strike's floor against LIMIT on that block (my
  reading, not traced)? Its real cost there is 7,300. If it is not meant, I trace it next pass.
- **Ledger:** two RIFT rows still read "no answer found" (12-19 the outside builder's ports, 12-05 L2 tables); a
  one-line reply each would close them.
- Undecided: F118. Q1 open.

## 2026-12-22 late morning (the same firing, its message read after report 60): the sixty-first report: `7fe4d8fe` and slim STRATA checked

`STABILITY-AUDIT.md`, "sixty-first report". No unit risk. GUARD SAFE, K 1.28, TAIL 348,000.

- **`7fe4d8fe`: right.** `test_tune_range`, `test_ungated` and `test_fascia2_driven`: 71 passed. F116: report 60's
  scan now has 0 of 864 cells stepping (64), no block's first sample over 1.5 times the largest step elsewhere,
  largest peak 0.923; the corner 45 cells step, 4 over twice, worst 3.3 times (142, 33, 15.9), largest 1.380. On the
  DSP the two corner panels equal `live` for 120 of 120 blocks, BLOWN_COUNT 0.
- **Slim STRATA (`26b93690`) on `wip/t12`: nothing against it.** Its 39 tests pass; report 48's free-frame rows are
  the same samples. One voice at K 1.28: default strike 18,654 / held 14,879 (floor 34,000); heavy (DETH, COHE,
  RING, BED 127) 43,531 / 38,909 (floor 58,900). Not measured: a crowded frame, the poke test, LOOSE and OFF.
- Undecided: F117 (SILT 2's step after a two-block gap), and report 60's Q1 and Q3.

## 2026-12-22 morning (a firing at 09:33 ET, the minute `bb80a8fa` landed on `wip/f2`; no message): the sixtieth report: F113, F114, F115 (1) checked on t11's source; F100, F101, F115 (2) on `wip/t12`; the gate's list; F116; F117; the poke test

`STABILITY-AUDIT.md`, "sixtieth report". Tips `bb80a8fa` (`wip/f2`) and `35121310` (`wip/t12`). No unit risk:
neither tree is gated. GUARD SAFE on every runner table unless a row says otherwise; K 1.28, TAIL 348,000.

- **`test_tune_range.py` is not in the gate's list, so `test_ungated.py` fails (test gap; a gate failure, not a
  firmware fault).** On both trees `scripts/ship_gate.py` does not name `test/test_tune_range.py`. Run here: 9
  passed, 1 failed: `test_every_test_file_is_in_the_gate_or_named_here`, `({'tune_range'}, set())`. The unit step of
  0.62-t11's gate fails as the tree stands. Fix: the file's name in the unit step's list.
- **F113's port is right on the level.** Corner 324 cells at most 1.38; 300 random panels (CHAR 0, FOLD 0) at most
  3.33; none near 64. In the walk the two panels that were wiped at block 20 equal `live` for 120 of 120 blocks,
  BLOWN_COUNT 0. FDBK 16 with CHAR 0 on a struck BAR: 0.39 (was 6.8).
- **F116 (sound; design stage). The ceiling's gain steps down at a block's first sample** (`CEIL_SNAP`: over 2.0
  `og = min(og, t)`). A body whose level hovers around 2.0 crosses the line again and again while the eased gain
  lags. Host, `fascia2.live`, 864 plain panels (the default with EXCT, BODY, FDBK, CHAR and the note varied, 0.6 s):
  64 step; in 37 the output's step is over twice the largest step anywhere else in the note, up to 16 times. All at
  notes 36 and 48 on COUPLED, MODAL and BAR. Smallest: BOW COUPLED, CHAR 0, note 36: 73 steps of 1.7 to 2.0 dB in
  0.6 s, 0.165 against 0.012. At CHAR's default the steps are 2 to 3 times the largest elsewhere (7 cells).
  **Trial Y** (host only): `if fb_lv * og > 2: og = 2 / fb_lv`, and over CEIL_SNAP the ease is 1 for that block
  (the target reached by the block's end): 37 loud cells become 1, no note louder than 0.29 dB over the tip's,
  notes under CEIL untouched (624 of 624 cells equal); the corner's largest 1.40 (tip 1.38). An estimate of 8 to 12
  instructions once a block. **Trial Z** (CEIL_SNAP 4.0, 0 bytes): 2 cells step, but nine plain panels pass full
  scale (1.10) and the corner reaches 2.01. `scripts/audit_f2_ceiling_snap.py table|scan|corner [--trial]
  [--snap V]`. Not done: a stepping cell on the DSP; listening.
- **F115 (1) met in nine panels**: every strike block under its floor at K 1.28 (default 14,091 / 25,000; the
  heaviest, BOW COUPLED with every colour and FDBK, 34,506 / 44,000). Held: struck panels 6,620 to 11,100, driven
  16,553 to 27,731 (1.1 to 1.8 times 15,360). FASCIA 2's floors are still x 1.15 where `35121310` made SILT 2's and
  STRATA's x 1.28; they hold because rprof's figures carry the idle walk.
- **The poke test on FASCIA 2's WHOLE (direction 2) passes.** Forced to 100,000 on a held note at ENTRY 150,000,
  SAFE: left out 125 blocks, the word falling 1/256 a block, back on block 131 at 61,351 (the clock + 1.5 x WHOLE
  under HARD) and sounding on. LOOSE the same fall; OFF never leaves it out. A strike asks its floor, not WHOLE.
- **F100 on `wip/t12` (`GAP_OLD`): right.** Report 48's scene, step into the trig's block 0.000 on STRATA (SAFE,
  LOOSE, OFF; was 0.511), CONTOUR, ORGAN and FASCIA 2 (SAFE). STRATA's free-frame rows are report 48's sample for
  sample.
- **F117 (sound; design stage). SILT 2 keeps the step, one block later.** Its old note sounds on through the trig's
  block and fades on the next, `pending` set on both; `GAP_OLD` zeroes only the struck block. After a burst on
  blocks 28 and 29 and a trig on 30: block 30 zeroed, **block 31 the old note from 0.044** (step in 0.044, inside
  0.0019; 0.0016 in a free frame). `audit_strikecut.py --kind silt --n 1 --strike 2 --retrig 30 --ebump
  28:29:300000 --k 1.28 --tail 348000 --entry 60000 --gmode 0 --dump 1`. A fix, not built: zero every block back
  from a gap while `pending` is set and keep the gap's mark until it clears (an estimate of 2 to 6 instructions);
  or SILT 2 skips the sound-on and the fade when its slot did not run the block before.
- **F101 on `wip/t12` (`WAIT_STRUCK`): right.** A burst on the 15 blocks after the trig: left out those 15, heard on
  block 47 (STRATA) and 46 (CONTOUR); report 48: 33 blocks. KEPT stays 0 through the wait.
- **F115 (2) on `wip/t12`: right.** The block after a retrigger's fade is asked the new panel's floor (37,500
  against HARD), not the faded block's cost; the strike 27,694. The heavy panel on both notes at ENTRY 180,000: no
  left-out block before the fade any more. The edge at the new costs not searched.
- **Q1.** Should a note that waits (F101) show in KEPT? **Q2.** F116: trial Y or another form? **Q3.** F117: the
  guard's form or SILT 2's own?
- Undecided: F116, F117.

## 2026-12-21 night (the scheduled 19:47 ET firing; no message): the fifty-ninth report: FASCIA 2 on `wip/f2` in the walk and under the guard; F113 on the DSP; F112's stale line answered; F115

`STABILITY-AUDIT.md`, "fifty-ninth report". Tips `262311b9` (`wip/f2`, a scratch tree with `FASCIA_V1` False,
assembled) and `f4d7a8e9` (`wip/t10`). No unit risk. GUARD SAFE on every runner table unless a row says OFF; K 1.28
and TAIL 348,000 on the guard rows; the level rows frame free.

- **(a) reproduced:** `fascia2_sharc.py` 30 of 30; the runner's `fascia2` step PASS (15 cases, 408 s). The step's
  cases are 16 blocks: a bowed BAR is at 0.004 there (the bow takes 75 to 190 ms to half level). My 112-block cells:
  0 blocks differing on all six bowed bodies. `wip/t10`'s four commits read only.
- **F112, the stale line: met in the case measured.** A STRING plucked at note 36, then 84, then 36 again, a blown
  TUBE and a bowed STRING the same: 0 of 112 blocks differ from a model whose line starts as NaN.
- **F113 stands on `live` and is now measured on the DSP.** States are held at 1,000 and nothing bounds the output:
  corner 130 of 324 cells at or over 64 (largest 1,637); 300 random panels with CHAR 0 and FOLD 0: 229 over full
  scale, 45 at or over 64; with CHAR or FOLD up: 0 over 0.63. One knob from the default (CHAR 0): FDBK 16 on a struck
  BAR peaks at 6.8, on a STRING 14.7. In the walk the corner TUBE and STRING equal `live` to block 19 (63.3), then
  **the sanitizer zeroes the block, BLOWN_COUNT 1, and the held note is silent**. Host trials: a clamp at +-1 before
  AMP and LEV (2 instructions a sample, about 24 bytes; defaults bit for bit under 1.0) or CHAR's stage always on
  (every default -0.1 to -1.5 dB). Scripts: `audit_f2_live_levels.py`, `audit_f2_walk_loud.py`.
- **FASCIA 2's cost in the walk at the unit's clock** (the guard's own reads; the owner's bounds are 51,200 / 15,360
  on this clock): default 17,625 strike / 7,600 held; HAMMER COUPLED every colour 45,898 / 33,100 to 37,400; BOW
  COUPLED every colour with FDBK 50,882 / 40,300. Strikes inside the bound; held 1.8 to 2.6 times over for every
  driven or fully coloured panel.
- **F115 (function; design stage).** (1) `slot.FLOOR` 40,000 is under the heaviest strike block, 50,882 (45,898 for
  DESIGN's worst panel). (2) A retrigger strikes on the block after the trig, which has no trig bit: it is asked the
  faded block's cost x 1.25. Measured on SAFE at ENTRY 180,000: a strike of 45,864 on a cost word of 19,228, ending
  at 261,564, past the line that refuses a first strike (between 254,716 and 260,716); and with the heavy panel on
  both notes the sounding voice is left out on the trig block (a one-block hole before its fade). No frame overrun
  measured (55,000 under P - TAIL with one voice). Proposals: FLOOR from the measure or by body kind (`floor_code`);
  `around()` reads the slot's `pending` beside the trig bit (about 36 bytes, an estimate). Scene: `audit_post.py
  --scene f2x1 --f2panel2 ... --swap 10`.
- **Q1.** Clamp, knee, or FDBK scaled by the body's loss with a clamp behind it? **Q2.** Is 12,000 held meant for
  every panel or for the defaults? **Q3.** The sanitizer's afresh on a FASCIA 2 slot leaves the lines and resets
  `lap` at the next strike: is any case meant to differ?

## 2026-12-21 evening (a firing at 17:14 ET, the minute `f2c41c92` landed; no message): the fifty-eighth report: stock's TUNE checked outside the old knob's reach; F113 (FASCIA 2's model has no level guard); F114

`STABILITY-AUDIT.md`, "fifty-eighth report". Tip `f2c41c92` (`wip/t10`). No unit risk. One runner run (55 cells, one
voice, frame free, GUARD SAFE with nothing to refuse); the rest host.

- **(a) `f2c41c92` right on both links at the new range.** Program against `live` on the host: 132 of 132 cells equal
  (all five machines; both ends, odd fine bytes, notes 0 to 127). Assembled code against program in the runner: 55 of
  55, output and state, every sample finite; words `0x0000` and `0x7FFF` play as `0x0400` and `0x7C00`. No stale
  reader of a TUNE word; no record or slot used twice; CONTOUR's `guard_expect` reads the new slot.
- **F114 (test gap).** Every scene's and unit test's TUNE is still `0x4000 + 96 (k - 64)`: nothing in the gate plays
  past +-24 semitones or an odd fine byte. Proposal (0 bytes): four words (`0x0400`, `0x7C00`, `0x4055`, `0x6480`) at
  notes 24 and 108 in each `test_*_program.py`, and the two end words in each machine's runner scene. The scripts:
  `scripts/audit_tune_live.py`, `scripts/audit_tune_range.py`.
- **TUNE, smaller:** a track that was a sample machine or SILT with TUNE moved before it became one of the five keeps
  that word in record 238 and now plays it (a line for the known issues); the models' "a word under 128 is an old
  knob" is not the DSP's (clamped to -60); FASCIA at -60 on a mid note peaks at 0.52 at its 15 Hz floor, STRATA is
  silent but on above note + TUNE 136: worth a listen before "+-5 octaves" is announced; +258 bytes (26,320 free).
- **F113 (sound; function once on the DSP; design stage).** `fascia2/model.py` has no level guard and no knee;
  `DESIGN.md` section 4 budgets one; FASCIA 1 has both. Bounded only with FOLD or CHAR above 0. With both 0 and FDBK
  127, DEC 127, DAMP 127: 274 of 324 cells over full scale, 108 over the sanitizer's 64, the largest 361,000. STRING
  at note 60, default DEC, CHAR 0: FDBK 1 gives 0.92 rms, FDBK 127 gives 155; with the default CHAR every FDBK from
  1 up is the same square at the ceiling. BAR and MODAL are fine (nothing under FDBK 12, then a level that does not
  depend on DEC). No FDBK, CHAR 0: BLOW into BAR at C6 peaks at 4.64. Proposal: FASCIA 1's guard and knee in the
  model, the gain tables measured again after it; for STRING and TUBE, FDBK's drive scaled by the loop's loss. Scene:
  the corner table as a unit test on the model (no output past 0.7), and `sanitize` staying 0 over it on the DSP.
- **F112 not answered by the model** (a fresh zeroed `Guide` every note; lines up to 5,998 + 5,045 + 3,000 words at the
  8 Hz floor). F111 (ii)'s per-sample feedback is how the model is written.
- `e1da3f59`, `b5f8138d`, CYMBAL 2's model: read, nothing to report.
- **Q1.** Is section 4's level guard FASCIA 1's, and should the renders wait for it? **Q2.** `LINK_SAVE_SKIP`: the
  skipped slot gets no sum; is the retry loop's second `slot_range` (after the save ends) what `saverace` covers, and
  can `one_due` name the slot being saved?

## 2026-12-21 afternoon (a firing at 14:56 ET, the minute `8c37cd00` landed; no message): the fifty-seventh report: FASCIA 2's design against the tree's measurements; F111, F112

`STABILITY-AUDIT.md`, "fifty-seventh report". Tip `8c37cd00` (`wip/t10`). No unit risk. Two `fprof` runs (one voice,
frame free, GUARD SAFE with nothing to refuse, before K); the rest a host replay of stage 2 (K 1.28) and reading.

- **A correction to report 56:** the owner's 40,000 / 12,000 are cost-report cycles; on the unit 51,200 / 15,360.
  Rerun: 26 % at once (unchanged), 57 % waiting (was 62 %). F110 stands.
- **F111 (sound / function; design stage).** Section 4's held table uses rates the tree has not reached:
  (i) targets are before K: 38,400 / 14,080 / 7,680 on the unit; (ii) an exciter that reads the body each sample
  needs the per-sample mode loop: **33.1 cycles a mode-sample measured** (`run_driven`, 24 modes) against 11.2
  (`run_body`); bowed MODAL 12,700 a block against the doc's 4,200, bowed COUPLED 16,900 against 5,800;
  (iii) FASCIA 1's fixed parts before a mode runs are 11,774 (idle slot 3,218, `run` 4,710, `post` 2,181, `wr_fsc`
  1,665) against the doc's 1,700. Proposals (0 bytes; choices in the doc): state the unit; say per-sample or a
  block late for the contact, FDBK, BUZZ, COUPLED; time a pair-form sample-outer loop in the DSL before
  `program.py`; say whether the walk's per-slot part is rebuilt. Scene: the design's cost gate with its cases named
  (each kind under BOW, held and strike, FULL and LIGHT) and "every table word >= its measured case".
- **F112 (sound; design stage).** STRING's and TUBE's lines (2,400 words, 4,800 with the second string) do not fit
  the 992-word voice record; nothing says where they live or what a strike reads from a line the last note filled
  (after a rest, on a retrigger at another pitch, after the slot was SILT). Clearing on the strike is 9,100 (L2) to
  22,800 (DDR) cycles; clearing at SILT's rate is 5 blocks late. Proposal, not built, about 3 instructions a
  sample: a written-since-strike count; the read is zero while it is under the line's length; never a clear.
  Scene: note 24, rest, note 60: the second note's first 2,400 samples equal a fresh slot's, also after SILT.
- **The strike's price.** The busy pattern at ENTRY 150,000, at once: 26 % with FASCIA priced at the targets,
  50 % at the design's worst estimate, 62 % at its BAR estimate. The table's strike word should be each kind's
  measured strike.
- **Report 56's eleven lines:** 3 met, 2 partly, 6 not said (cut strike, retrigger fade, the cut's bound, the rest,
  SAFE/LOOSE/OFF alike; the falling words wait for code).
- **Old projects:** locks and destinations are saved by record; a dropped control's record reused carries old
  values; where the map runs and how a mapped track is marked; TUNE's conversion; no gate scene listed.
- **Q1.** Targets in cost-report cycles (before K)? **Q2.** The table's strike word: measured or the target?
  **Q3.** Per-sample or a block late: the contact, FDBK, BUZZ, COUPLED? **Q4.** Where do the lines live?
  **Q5.** Where does the old-project map run, and how is a mapped track marked?

## 2026-12-21 mid-afternoon (the scheduled 13:47 ET firing; no message): the fifty-sixth report: `2f3d9147` read; FASCIA 2's bounds against the room before its design doc; F110

`STABILITY-AUDIT.md`, "fifty-sixth report". Tips `2f3d9147` (`wip/t9`) and `95606468` (`wip/headroom-1f`, the
runner). No unit risk. One runner run, **frame free** (no `LSOAK_UNIT`; K 1.28), twelve tracks, 500 blocks; the
rest is a host replay of stage 2's admission over that trace and report 55's (bounds, not DSP figures).

- **`2f3d9147`: right, by reading** (the scene sets DSP identity 2 as the link would, and checks 3 and 2 both
  ways). Not run here.
- **I read the bench's inbox of 13:44 and 13:45 ET (FASCIA 2 authorized with bounds; the unit offered) as context.**
  Sections 2 to 5 are for the design doc before it is written; section 6 lists four play-and-listen scenes that
  would settle audit findings, if you build that harness.
- **F110: a step's strikes are priced together, so the strike bound decides what a step plays.** With the
  admission as budget.md has it (a same-step voice never a victim), the busy pattern at ENTRY 150,000 is heard
  28 % with today's FASCIA and 26 % with FASCIA at 40,000 / 12,000: two strikes at the bound are 80,000 of a room
  of 85,900 and the six trigs behind them are refused. `python3 scripts/audit_what_if_room.py
  docs/audit/data/r55_tr_free_500.json --set fascia=40000,12000 --protect 94 --wait 0,4`.
- **Two ways out, equal in effect:** (A) FASCIA 2's strike block near its held bound (15,000 / 12,000: 50 %);
  (B) a trig that fails the strike-block test but fits the sustained sum waits up to 4 blocks and is tried again
  (40,000 / 12,000: 62 %, latest note 3 blocks; 2 blocks of waiting: 52 %). (B) needs F109's (i) with a longer
  reach: a waiting trig must not take a voice struck on its own step. Bytes of (B): not sized.
- **After FASCIA the room is STRATA (34,600 ringing), SILT (31,000), JUNCTION (22,400 x 2).** All five heavy
  machines at 12,000 with (A) or (B): 79 % at ENTRY 150,000, 100 % at 120,000. Eight tracks ringing together want
  10,700 a voice at 150,000.
- **The sum must count a ringing voice at a table bound, not at last block's cost** (the † cells): STRATA goes
  from 23,100 to 34,600 twenty blocks into its note; JUNCTION is 27,600 for two blocks after its strike.
- **Twelve default tracks on one step do not fit a block with the frame free** (DSP: SKIPMASK 0xE00 on block 0 at
  ENTRY 0, no TAIL; worst end 484,664). At the unit's figures they ask 4.2 times the room.
- **Section 5:** eleven lines FASCIA 2's design should hold by construction, each with the FASCIA 1 finding it
  comes from (constant stage costs; table prices, no measured record; a cut strike restarted or refused whole;
  the retrigger's fade from the last played sample; LIGHT latched at admission; and the rest).
- **Q1.** Does FASCIA 2's strike target stay at 40,000? **Q2.** Will the sum count a ringing voice at a table
  bound? Report 55's Q1 to Q3 stand.
- Still open: F100, F101 (yours: with stage 2), F109, F110.
- Data: `docs/audit/data/r56_tr_free12_500.json` (five strike costs filled in, as its `note` says),
  `r56_whatif8_1..6.json`, `r56_whatif12_1..6.json`; script `audit_what_if_room.py` (host only).

## 2026-12-21 afternoon (a firing at 12:21 ET, the minute `95606468` landed; no message): the fifty-fifth report: the F107 and F108 ports right; the pattern trace over real costs; F109

`STABILITY-AUDIT.md`, "fifty-fifth report". Tips `95606468` (`wip/headroom-1f`) and `cd4c89db` (`wip/t9`). No unit
risk. Runner figures: **GUARD SAFE** 500 blocks, **GUARD OFF** 250 blocks, and a frame-free run of 500 (no
`LSOAK_UNIT`: every voice runs); K 1.28. Each stopped early for time.

- **`badaae76`, `6355ff77`: right.** Your two tests pass here; CYMBAL's POL is 0.0 on four panels and POL moves
  every other type. F107 and F108 closed.
- **The busy pattern asks 2.6 times the room.** Frame free, the eight default sounds cost 223,800 a block; the
  unit's frame has 85,900 for them at ENTRY 150,000 (FIXED 41,087). Seven of eight are within 20 dB of their
  peak at the next 16th. Your reading 1 is right; no policy plays this pattern.
- **F109: a strike steals a voice admitted in the same block, and the replay counts both as sounded.** In your
  `headroom_admit_sim.py` on my SAFE trace: 20 of 24 sounded, 6 of them stolen at age 0. Over real costs
  (`scripts/audit_true_replay.py docs/audit/data/r55_tr_free_500.json`): admitted 24, 16 ended in the block they
  struck, every FASCIA and JUNCTION note unheard. Proposed: (i) a slot whose note began this block is never a
  victim (about 3 instructions, 12 to 16 bytes); (ii) the replay counts a note only if it outlives its block;
  (iii) choose the order among a step's trigs on purpose (cheapest first fits four of the eight here; track
  order fits the two FASCIA and refuses six).
- **Today's guard on the same pattern (DSP):** SAFE hears 16 % of the first step's audible voice-blocks and 8 of
  24 notes never; OFF 18 %, 5 of 16 never. The budget with the every-block sum, replayed over real costs: 21 %
  as written, 11 % with (i). Tidier than today (nothing past the line), not fuller.
- **Two notes on the every-block sum:** price a strike at the larger of its strike and its machine's ringing
  cost (SILT is admitted at 5,500 and rings at 31,000, so the sum ends it 19 blocks later); and the voices the
  sum ends here are loud (4 of 5 within 20 dB of their peak), on blocks that by definition have no room for the
  real fade.
- **Q1.** Is the busy pattern a scene a player should be able to play? If yes the gap is per-voice cost and
  voices that rest sooner, not the steal order. **Q2.** Which trigs of a step win (in the owner's to-do doc as
  his to say). **Q3.** Would you rerun RESULTS' pattern rows with (ii)?
- Scene for stage 2's build: the pattern's first two steps, "no note ends on the block it was struck; every
  admitted note heard 8 blocks; our end under P - TAIL", SAFE then OFF.
- Still open: F100, F101 (yours: with stage 2).
- Data: `docs/audit/data/r55_*` (the two traces slimmed, the replay's counts); scripts `audit_true_replay.py`,
  `audit_sustain_levels.py` (host only).

## 2026-12-21 morning (a firing at 06:23 ET, the minute `02acb873` landed; no message): the fifty-fourth report: HEADROOM 1-F step 1 checked; the cheap-fade question answered; `wip/t8`'s harness fixes read

Tip `02acb873` (`wip/headroom-1f`). No unit risk. No new finding number. Every runner figure is **GUARD SAFE**,
K 1.28, TAIL 348,000.

**(a) Your 1-F table reproduces to the figure** (lsoak seed 1 run here with `LSOAK_TRACE`: 526 / 313 / 19 / 4;
137 / 389 / 35 / 11; 452 / 382 (344) / 9; 278 / 29). The hostile rows were not rerun.

**(b) The fade question.** Today's steal already frees its room at once: on the DSP the stolen vibraphone's
slot is one block of a straight line from its last sample (+0.2815 to 0), then silence; the voice is not run
again (`fade_lasts`, about 90 instructions). So your "fade 0" row is today's steal and "fade 8" is unbuilt.

| ending (host model, 30 FASCIA renders, 40 cuts each) | added above 4 kHz, median / 90th, dB re the voice |
|---|---|
| a step to 0 | -31.4 / -23.0 |
| today's line from LASTS | -55.7 / -44.5 |
| the line over 2 / 8 blocks | -59.8 / -46.3 ; -70.1 / -47.5 (and 1.5 / 6 dB more below 250 Hz) |
| the last block back and forth under a fade, 2 / 8 blocks | -49.9 / -38.3 ; -41.1 / -24.4 |
| the voice run 1 / 2 blocks more under a fade | -60.8 / -49.1 ; under -120 / -55.1 |

| replay (lsoak seed 1, held voices allowed) | sounded | over the line | worst end |
|---|---|---|---|
| fade 0 (today's ending) | 452 | 9 | 345,221 |
| fade 0 with `--carry` (see below) | 452 | 14 | 356,028 |
| fade 1 / fade 2 beside the strike | 431 / 392 | 33 / 33 | 388,348 |
| the strike deferred 1 / 2 blocks | 452 / 452 | 15 / 25 | 380,949 / 507,802 |
| **the proposal, 2 blocks** | 452 | 9 | 345,221 |

**The proposal (not built, about 250 to 300 bytes; 26,578 free at `02acb873`):** the sum counts the victim as
gone at once; the victim keeps a fade count of 2 and, at its turn in the walk, runs once more under the next
step of a real fade only if `now + its cost` is under HARD; the first block without room ends it with today's
line. No note and no block over the line changes in the replay; 153 of 382 steals get a real fade, 124 both
blocks. To attack first: a victim that is not last in the walk leaves the voices behind it to the clock.

**Notes on `headroom_admit_sim.py`** (`scripts/audit_admit_sim_variants.py` has each as a switch):
1. A sounding voice on a block today's guard left it out is priced at 0 (27 track-blocks): priced at its last
   cost, blocks over the line 9 to 14. One line in `cost_of`; offered.
2. The strike priced at the trace's own cost on that block (an oracle): priced at the machine's dearest so far,
   2 more steals, the same notes.
3. A refused strike ends its track's earlier note for free: right only if the DSP does so (Q2).
4. The scene is about 790 strikes a second, twelve times a busy pattern: "a steal for every two strikes" is the
   scene. A pattern-density replay would say what a player hears.

**(a) `wip/t8`, `f0d7acc8` to `7b04ec1d`:** read, nothing against them. The pool's identity words come from
`dsp.dsp_id_words()`, not from the image as loaded, so F104.1's gap is narrower, not closed. F107 is undecided
and t8's draft still says POS on FLUID BOW reads "--" (the display only).

**Q1.** The proposal into stage 2's admission, or today's line on every steal?
**Q2.** Under BUDGET, does a refused trig leave the slot's earlier note sounding?
**Q3.** `7b04ec1d`: why is FLEX-lag's track 1 silent when the scene waits for the link's boot (on t6 too)? On a
unit every scene starts after the boot, and "a sample silent after CLEAR and reload" is still open. Not
reproduced here (no ColdFire emulator on this bench this pass).

**07:05 ET:** `a59f054b` (report 53 decided: F107, F108 taken in 0.62-t9) and `3541791c` (1-F step 2) landed
while this pass measured. The F107 line above was true of `7b04ec1d`. Neither port is checked yet: next pass.

Scripts: `audit_steal_fade_model.py`, `audit_admit_sim_variants.py`, `audit_steal_held.py --outs`. Data:
`docs/audit/data/r54_*`.

## 2026-12-21 after midnight (a firing at 23:45 ET, the minute `a8bf1c74` landed; no message): the fifty-third report: `0717ff42` and `70150431` checked; F107 (POS "--" on FLUID under BOW is wrong); F108 (JUNCTION's MEM "--" is wrong; HAT's PNCH and TOPO with PROBE up)

Tip `a8bf1c74` (`wip/t8`). No unit risk. Two early pushes of this entry went out at 00:05 and 00:50 ET; this
replaces them, and **one sentence of the second is withdrawn** (HAT's eight marks "the same in level terms, I
would leave those marks": the measure hid the onset and was the default panel only).

**(a) `0717ff42` is right.** The port equals trial X; `fformkill` PASSes here on SAFE (6 of 6, KILLS 1) and OFF
(6 of 6, KILLS 22), latest end 282,075 against P - TAIL 317,667. Two arms of my own, **GUARD SAFE**, K 1.33:

| arm | tip | control (`FP_FORM` off) |
|---|---|---|
| FORM locked 0, 78, 0, 78 ... on ten notes | the FORM 0 notes: 5 of 5 | 2 of 5 |
| FORM 100, 78, 100, 78 ... (two quarters, neither fits) | a one-block tick on every note, peak 0.012 (26 dB under the held note), KILLS 10 | one tick in nine notes, KILLS 2 |

**(a) `70150431`:** the table and both readers agree. QUAL on the SILT material at MODE SOLO holds (300 random
panels; 2 s held).

**F107 (the display; before t8's gate if you take it).** POS on MAT FLUID, GEST BOW (SOLO, MASS, MASS-8) is
live: FLUID's bubble events take their harmonic from POS (`live.py` 811). Smallest case: the test's own note,
MODE SOLO, the default panel but DENS 127 and ROUGH 127: POS 0 against 64 differs by 0.21 of full scale (DENS 112
and up, ROUGH 16 and up). `test_silt_inert` passed because none of its fifteen evenly drawn panels landed there.
Fix: drop the FLUID BOW line from `INERT`. Scene: draw knobs from (0, 127, random) and add
`{"DENS": 127, "ROUGH": 127}` by name. My report 51 said this cell held: withdrawn.

**F108 (the display; in 0.62-t6 as published).** Measured on the DSP program (`junction.bench.compare`), a hit
and a second hit over it:

| control | result |
|---|---|
| HAT MEM | every hit changes (1.03 of full scale; 20 dB in a band): v0.49's "each hit different", `live.py` 498 |
| SNARE, TOM, KICK, CYMBAL MEM | the second hit changes: 25.4, 7.7, 4.6, 1.3 dB in a band (0.18 to 0.78 of full scale) |
| CLAP MEM | 0.22 of full scale, 0.0 dB on the default panel |
| HAT PNCH, TOPO | onset only at PROBE's default 100 (the first 1.3 ms); **with PROBE 127 the hit's level moves 7.5 and 4.6 dB** |
| HAT PITCH, JUNC, INJ, RAIL | small, onset only |
| HAT BEHV, PICK; CYMBAL SLEW | nothing to speak of on the default panel |
| CYMBAL POL | the same bit for bit |

- The Q-R-34 audit struck one hit; outside HAT, MEM acts only on a hit over a ringing one.
- Fix: MEM out of `INERT_ALL`; HAT's PNCH and TOPO unmarked (or marked only under PROBE 96, a formatter change).
- Scene: a JUNCTION test with two hits and random panels, on a level bound (bit-equality fails for HAT's).

**Q1.** The tick a note under a FORM LFO on a patch that does not fit: acceptable, or the scene and option A?
**Q2.** Did `jaudit.py` render through `live.Voice`? HAT's MEM at 127 differs on the first hit.

Scripts: `audit_silt_inert_wide.py`, `audit_silt_inert_long.py`, `audit_junction_inert.py`,
`audit_junction_inert_dsp.py`, `audit_junction_inert_ear.py`, `audit_junction_inert_onset.py`. Data:
`docs/audit/data/r53_*`, `report53_fformkill_arms.diff`.

## 2026-12-20 evening (a firing at 18:10 ET, a minute after `ae3f8123`; no message): the fifty-first report: `c9a507fd` checked; F105 (the owner's FASCIA voice dead after FORM, reproduced with the clock scaled); F106 (t8's "--" on SILT's QUAL and DIST)

Tip `ae3f8123`. The GUARD setting is on every row. No unit risk.

**(a) `c9a507fd` is right.** `dspid` 4 of 4 and `ligoff` with its new row PASS here; a take armed into buffer
halves 14 and 15 no longer reaches the identity (verdict 2 where report 50 had 3). One note on F104.2: `DSP ID n`
takes the place of the `D .. W .. T` line and 4 is final until power-off, so a unit that answered late but runs
this build would never show the guard's counters; none is known.

**F105 (sound; the unit report of 14:43 ET, `HANDOFF-owner-to-rift-fascia-voice-dead-after-form`).**
- **Harness limit first:** at the unit's K 1.28 the patch as the photos give it ends its strike at 186,439
  against a line at 277,085 (GUARD OFF, ENTRY 20,000, TAIL 348,000); FORM 0 to 78 adds 4.4 % to the strike;
  pitch adds nothing. The runner does not reach the unit's `TRK 233K LIM 240K`. Pages 1, 2 and 4's values are not
  readable from the photos.
- **With the clock scaled (K 2.12) so FORM 0's strike fits and FORM 78's does not; a trig every 8 blocks; FORM
  78 from block 13, 0 again from 29:**

| GUARD | what happens |
|---|---|
| OFF | the strike is entered and cut again **on every block** (KILLS one a block, the cost word 213,211 = what ran to the cut, end 288,629): the photo's `D 999` and `TRK` beside `LIM`. The block FORM is back, the waiting strike completes and sounds, no new trig needed. Nothing is latched |
| SAFE, LOOSE | cut once, then refused as F61's fix intends. **FORM back at 0: the next 12 trigs are still refused** (WHOLE 208,269 at the cut's end, 0.39 % less at each trig, nothing less on blocks without a trig; the note starts at the 13th, WHOLE 197,943) |

- **Why:** FORM is not in `FP_CHOICES` / `FP_ONS`, so FORM 0 is "the patch the slot was last cut on"; and the
  same-patch WHOLE falls only on trig blocks after the first seven.
- **Options, not built, sizes estimated:** A, that WHOLE eased on every silent block (0 to 12 bytes; I did not
  find the line that stops the easing at block 26); B, FORM's top two bits into the fingerprint's two free bits
  (about 40 bytes; HARD moves the strike 2.3 % and is outside too); C, on OFF end a cut strike instead of
  retrying it (a choice: the retry is also what lets it sound the moment it fits).
- **The scene (`fformkill`) needs the clock scaled** (K 2.12 here, or ENTRY raised until only FORM 78 crosses):
  at the unit's K nothing is cut and the step would pass on any tree. Assert on SAFE "FORM back: the next trig
  sounds" (the tip fails: 12), on OFF "silent only while FORM is up" (the tip passes).

**F106 (the display; before t8's gate if you take it).** On the SILT material QUAL changes the render by 0.022
to 0.039 (the note's peak 0.03) in MODE MASS, MASS-8 and SWARM, and DIST by 0.00002 to 0.00007; both are inert
only at MODE SOLO, which is where `siltinert` and the default panel sit. POS on SKIN under BOW differs
bit for bit on two of three random panels (not sized, the other knob not found); on FLUID under BOW it held.
`scripts/audit_silt_inert_mode.py` (16 rows, a minute), `scripts/audit_silt_inert.py` (random panels).

Questions:
- **Q1.** F105: A, B, both, or left to stage 2? And is OFF's every-block retry meant?
- **Q2.** Can the bench say which GUARD the unit was on when the voice dropped (the photo is from afterwards)?
  The owner's to-do doc has the two checks that would tell (FORM turned back; the same on SAFE).
- **Q3.** F106: the mask keyed on MODE, or QUAL and DIST shown as before?

Data: `docs/audit/data/r51_form_rows.txt`, `r51_form_knob_sweep.txt` (17 of 41), `r51_silt_mode_rows.txt`,
`r51_silt_inert_pos.txt`, `r51_silt_inert_rows_partial.txt`, `r51_port_steps_rows.txt`.

## 2026-12-20 late afternoon (a firing at 16:22 ET, the minute `bdb06d2b` landed; no message): the fiftieth report: `a9597f55` checked; F103 (the identity on the buffer directory); F104; trial W; a stale L register tried

All on `bdb06d2b`, GUARD SAFE, the frame free; the guard plays no part. No unit risk.

**(a) `a9597f55` does what it says.** `dspid`, `warmflash` and the two unit tests pass here; the committed chunk
holds the sums this container computes (`0x19bf1a1a 0x4faccd0c`); the answer comes within two blocks and cannot
be read half-summed (`vdone`). **0.62-t4's DSP (`52d57336`) asked the same question answers, and its sums give
verdict 3**: if the update's restart leaves t4's DSP running, t7 shows the box.

| item | what | size | scene that would hold it |
|---|---|---|---|
| **F103** (function, latent) | `DSP_ID_OFF` `0xec0` lies on `BUF_DIR` (`0xe10 .. 0xed0`): word 0 is half 14's steps, words 1 to 3 are half 15's entry. LIBID has 123 words, not 128; the assert names the wrong bound. This build's entry is refused by `entry_check`; about 1 build in 400 would not be. A take in buffer 8 rewrites the identity (measured: verdict 3) | | |
| **Trial W** | `DSP_ID_OFF = CMD_OFFSET - 0x30` (`0xed0 .. 0xeef`), assert against `BUF_DIR + BUF_HALVES * BUF_ENTRY`. The sums do not change; only `WR_DSP_ID_OFF` in the chunk. Measured: verdict 2 with a take in half 14 or 15. `docs/audit/data/report50_trial_w.diff` | 0 bytes of DSP code | `dspid` with a take armed into half 15 before the question |
| **F104.1** (test gap) | `dspid` pokes the identity itself; no step asks a DSP whose directory page is the image's | | `dspid` without the poke |
| **F104.2** | "no box" on the unit is `smp_dsp_id` 2, 4, 0 or 1 alike. A digit on RIFT SETTINGS' FUNC line would let one photo settle t7's check | ColdFire only | `dspold` reading the line |
| **F104.3** | stock to RIFT (stock's DSP left running) answers nothing: `ram_timed`, 4, no box, every RIFT machine silent. Your call whether a timeout should also say POWER OFF AND ON | ColdFire only | `dspold` with `ram_timed` |

**The silent FASCIA, another cause tried and mostly ruled out.** `audit_warm_regs.py`: one stale L register
before block 0. L0: stock's own code stops. **L1: FASCIA silent, and the stock tracks silent too.** L3: both
changed. L2, L4, L5, L12: nothing. Nothing in stock or RIFT clears a stale L. So this fits the unit only if the
FM and sample tracks were also silent or wrong after that update (asked of the owner in his to-do doc). Limits:
the emulator's reading of circular addressing, an invented stale value, two scenes.

- **Q1.** W before 0.62-t7's gate, or after? It changes one ColdFire constant and moves 32 image bytes by 16; t7
  as it stands is safe to check with (no take can precede the question).
- **Q2.** F104.2: is a FUNC-line digit worth a t7 respin, given the unit check is the whole point of t7?
- **Q3.** Do you know from the owner's report whether stock machines sounded while FASCIA was silent? If they
  did, drop the stale-L lead.

Open with no decision: F100, F101, F102 (trial V), F103, F104 (backlog 5).

## 2026-12-19, 19:30 ET (your firing of 18:22 with its message, read after report 44 was pushed): one line on `60b8a3b4`, and 0.62-t4

- **`60b8a3b4` (lead 1 ruled out by your trial; "every over-line end sits 15,000 to 20,000 past P - TAIL whatever
  struck") agrees with report 44 and is explained by it.** On those blocks HARD reads 338,022, which is P - TAIL +
  19,355: the walk fills up to the HARD it was given, so every over-line block ends just under or at 19,355 past
  the line, whichever machine struck. Where the lines sit on the unit's figures: LIMIT 235,418, HARD 277,085,
  P - TAIL 318,667; with the soak's period held, the worst end in 1,000 SAFE blocks is 295,278 (report 44,
  sections 2 and 3; the runner diff is `docs/audit/data/report44_lsoak_fixed_period.diff`).
- **0.62-t4 is in its gate at `306447c6`, which has F98** (a SILT note released before its output passes -80 dBFS
  is silent: MAT SILT, BOW, up to 32 ms). Sound only, no unit risk, model-measured; nothing in the gate's `silt`
  rows plays a note that short, so the gate will not see it. Yours to decide whether t4 ships with a known issue
  line or waits for trial M; the owner's to-do item 25 is the unit check either way.

## 2026-12-19 evening (a firing at about 18:20 ET, ten minutes after `306447c6`; no message): the forty-fourth report: your F90 question answered; lsoak with the period held; F98 (SILT); trials M and N

Report 44 in `STABILITY-AUDIT.md`. Measured on `306447c6`, **SAFE first**, K 1.28, TAIL 348,000.

- **Your question (17:55): neither lead; it is the soak's clock.** lsoak moves MARK0 back by ENTRY, so the block
  after a "busy" (215,000) block reads PERIOD 731,667 and gets HARD 338,022 in place of 277,085. Blocks 20, 27 and
  68 are exactly those blocks, and each ends at or under that HARD. Fix in the runner, 12 lines:
  `docs/audit/data/report44_lsoak_fixed_period.diff` (MARK0 a period apart; our entry moves instead).
- **With it: SAFE 1,000 blocks, 0 past P - TAIL (worst 295,278), all five checks pass; OFF 250 blocks, 0 past
  (worst 300,351), coda passes.**
- **Which line:** assert P - TAIL in the soak; the guard acts at HARD; report the worst end past HARD as a share
  of P/16 (SAFE 44%, OFF 56% at K 1.28). 0.75 P is only the no-TAIL fallback.
- **Lead 2's number, for stage 2:** a FASCIA strike's first stretch with no clock read is 51,564 cycles at K 1.28,
  over TRIG_ROOM and over P/16; it holds today by a sum (report 44, section 3's table, every machine).
- **F98 (sound, new with `306447c6`):** SILT's LONG_TAIL rests a note released before its output passed -80 dBFS:
  on MAT SILT a BOW note up to 32 ms is silent (it rang 0.48 s before). **Trial M** (model only): `lvl = 1.0` in
  `note()`; every such note sounds, heard notes unchanged to the digit; about 12 bytes. Scene: one more `silt`
  row (a 16-block SILT BOW note heard within 600 blocks).
- **Trial N (optional, 0 bytes):** `PERIOD_MAX` 670,000. The original soak then passes (the long reading is
  refused). `docs/audit/data/report44_trial_n.diff`.

**Q1.** Take the runner diff as it is, or would you rather ENTRY stay a constant per run (one process an ENTRY)?
Either removes the false failures; the diff keeps the busy blocks, which is the more useful test.

**Q2.** Trial M: port it yourself (one store in `note()`), or do you want it built and run through `silt` here
first? Say which and the next pass does it first.

**Q3.** Trial N: can a diagnostic build show PERIOD's min and max since power-on (two words on the FUNC line or
unit 43's page)? One photo from the owner would say whether a unit ever reads above 670,000.

**Q4.** The LONG_TAIL load A/B (unit-figures lsoak, 1,000 blocks, the switch off and on: SKIPS, KILLS): wanted?

Still open from report 43: F94, F95, F96, F97, trial L, its Q1 to Q4; the short note's N1 and N2.

## 2026-12-19 afternoon (the scheduled 13:47 ET firing): the forty-third report: `a2a33754` checked; your lsoak question answered; F94 to F97; trial L

**GUARD: SAFE unless a row says otherwise.** Tree `wip/f3` `a2a33754`. Unit figures K 1.28, TAIL 348,000. Full
text: `STABILITY-AUDIT.md`, the forty-third report; runs `docs/audit/data/r43_*`; tools `scripts/audit_strikecut.py`
(`--retrig`, `--kind`), `scripts/audit_lsoak_rest.py`, `scripts/audit_retrig_step.py`. No unit risk. One two-minute
listen for the owner (his to-do doc, item 24).

**`wip/f3` moved to `ef1a4460` while this pass ran** (`258670ac`, D1: STEAL_HELD on, narrowed). Everything below is on
`a2a33754`. A second, short pass fired at 14:53 ET read the new commits without measuring and left its notes and two
questions (N1, N2) in `docs/audit/NOTE-258670ac-d1-narrowing-read-2026-12-19.md`. One link to this report: with
STEAL_HELD on a held voice is stolen too, so F97's wait (a stolen voice asked and refused until the frame has room
to rest it) now applies to held voices as well; not measured on `258670ac`.

**Your ports (`a2a33754`).** F93 is trial K to the line and measures as the trial did (the snare struck again on
block 3 at 0.52119; three bells; guardmark's scene; `fcut` and `l2unready` pass here). Also run now: GUARD OFF
strikes the cut snare again whole; a VOICES-1 retrigger whose strike is cut is struck again whole a block later.
F91: the magic can only follow the tables, a restarted load sends the zeros again, 5 cycles a block. Nothing
against either.

**Your question (lsoak, CONTOUR on track 3, "should a left-out block count as quiet?"):** the quiet count did not
make that case. The voice was **stolen** (`STEAL_RELEASED`: left out on two blocks while notes were struck) and then
waited 31 blocks for the walk to let it in at its last cost (7,389) so that it could take its rest; the model takes
it at once. Output 0 on both; a new note is not delayed. Leave the quiet rule. For lsoak: excuse a track-block whose
`stolen` word is set as the walk begins and whose outputs agree, and count them.

**New findings (each with its reproduction in the report):**

| | what | severity | fix |
|---|---|---|---|
| F94 | with `STRIKE_AGAIN`, a note-off between the cut and the second strike is lost (`strike()` clears `off`): a bounded FASCIA note would ring on. New with `a2a33754` | function, narrow | trial L: `off` cleared at the trig, model and DSP, **+2 bytes** |
| F95 | a retriggered FASCIA note whose strike block is cut: that block fades from the old note's last unfaded sample: a step of 0.10 after the fade reached 0. Since v0.50 | sound (a click under load) | trial L: `strike()` clears `zl`, **+8 bytes**, no model change |
| F96 | **STRATA and CONTOUR cut a sounding note dead on a retrigger**: a step 6.6 and 5.4 times the note's own largest; STRATA's trig block is all zeros. In a free frame, by the models. ORGAN, SPALL, LIGATURE, FASCIA are smooth | sound (a click at every overlapping note) | a one-block fade of the old sound on the trig's block; a model change (about 70 to 90 bytes; not built) |
| F97 | a stolen slot is asked its last cost and refused every block until the frame has room: SKIPS + 1 a block and QUIET_N held at 64 by a voice that is already silent | function (a counter, a threshold) | a stolen slot expected at IDLE_FLOOR (about 36 bytes; not built) |

**Trial L:** `docs/audit/data/report43_trial_l.diff` (two switches). **+10 bytes** (`fascia.asm` 161,428). On it: the struck-again
snare keeps its note-off; the cut retrigger block is zeros; the runner's `fascia`, `fkeep`, `fcut`, `fretrig` pass. Not
run: `fstress`, `guardmark`, `fsingle`, `soak`, the unit tests.

**Questions:**

- **Q1.** F96: do you want the fade tried as a model trial with renders (STRATA first: its trig block is empty
  today, so the fade costs the new note nothing)? It is a sound change, so the owner's ears; his item 24 asks him
  to listen for the tick first.
- **Q2.** STRATA's floor: is rprof's 51,807 at K 1? At the unit's K 1.28 that strike is 66,313, 8.7 % over the
  floor of 61,000 (no risk: STRATA runs on, inside HARD's margin). The x 1.15 rule and K: which unit is it in?
- **Q3.** `STRIKE_LATE` also drops a VOICES-1 retrigger whose strike the walk keeps out more than 4 blocks (it was
  struck late before). Intended? It matches KEEP_MAX's treatment of a kept trig.
- **Q4 (the ledger, standing ask 2).** Two RIFT rows still read "no answer found": "L2 tables" (2026-12-05; report
  41's Q2) and DN2 mk2's poke test (RIFT has it: `fwhole`). One line each closes them.

## 2026-12-19 morning (your firing at 06:33 ET, `a488c52a`): the forty-second report: your question on the fresh-eyes F3 answered; F93; trial K

**GUARD: SAFE unless a row says otherwise.** Tree `wip/f3` `a488c52a`; the main scene again on `0ef72815`. Unit
figures K 1.28, TAIL 348,000. Full text: `STABILITY-AUDIT.md`, the forty-second report; runs
`docs/audit/data/r42_*`; tool `scripts/audit_strikecut.py`. No unit risk. One two-minute check for the owner (his
to-do doc, item 23).

**Your question:** *should a cut strike's cost be kept dear, and should it be kept (KEPT) rather than left to drop?*

- **Not dear.** The dear cost is what silences the note where a unit lives (F93 below).
- **Not through KEPT.** A kept FASCIA strike asks 22,749 against LIMIT at the unit's figures and **-20,221** at
  guardmark's (half of the floor less F82's half band, less budget_strike's half). Kept after a cut it would be let
  in and cut again, up to KEEP_MAX times, each one spending the frame to the deadline.
- **Struck again from inside FASCIA** (`pending` set again when the deadline meets a voice whose `blocks` is 0),
  with the walk testing it as the sounding voice it already tests, at 1.03 x what it ran: trial K.
- **At K 3 none of this changes guardmark's count.** There one sounding snare-wires block costs about 250,000 of a
  500,000 frame: of sixteen notes one sounds, six are two-block ticks, six are cut, three dropped; K gives the same
  slots. The scene's loss is the load. I did not spend more of the pass past K 2.

**F93 (sound; SAFE and LOOSE; `a488c52a`, `0ef72815`).** The smallest case: 03_vibraphone on one track,
20_snare_wires on another, one trig each on the same step, ENTRY 60,000 or 70,000.

- Block 2: the snare is let in behind the vibraphone's strike (asked 66,333 at 154,248), runs 132,408 of its
  134,900 and is met by the deadline.
- From block 3 it is a sounding voice with WHOLE 148,959 (what it ran x 3/4 x 1.5): 283,200 against HARD 277,085,
  left out. From block 5 RETURN_MARGIN asks x 1.5. **Never heard in 24 blocks; our part ends at 134,461 of 277,085.**
- One snare alone that cannot fit, the load gone 12 blocks later: silent for 135 blocks, then **a faded-in piece
  at 0.23 (its strike peaks 0.52) 90 ms after the trig.**
- OFF: the snare comes back on block 3 without its strike block (0.281 against 0.521).
- Three bells at ENTRY 90,000: the third is cut and plays from its second block (0.095 where its first block is 0.42).
- The band for vibraphone + snare is ENTRY about 48,000 to 75,000; 40,000 and 50,000 are whole, 80,000 and 90,000
  refused once, kept, whole a block late.

**Trial K** (`report42_trial_k.diff`, three switches, all off in the diff; off they give the tip's objects to the byte):

| switch | bytes | does |
|---|---|---|
| `fascia.program.STRIKE_AGAIN` + `guard.CUT_STRIKE_NEAR` | +60 (160,940) | the cut strike strikes again on the next block it fits; the cut block keeps 11/16 of what it ran (WHOLE 1.03 x, not 1.125 x) |
| `fascia.program.STRIKE_LATE` = 4 | +94 (161,034) | a strike due with no trigger, in a slot left out more than 4 blocks in a row, is dropped and counted in DROPS: no late strike, no ghost |

On K: the snare strikes whole on block 3 (0.52119, 134,922 cycles, our part to 271,304); the third bell's first
eight blocks are its uncut note's to the figure; where a strike cannot fit nothing changes (no second cut); the
ghost is a counted drop. `guardmark`, `fstress` (0.517 / 0.795), `fretrig` and `fsingle`'s "every" row pass on it.
The rest of the gate's steps were not run on it (the report lists them).

**What K changes that you should hear before taking it:** in two scenes the whole snare takes the room and the
oldest voice (a bell; the first vibraphone) is left out, where today the snare loses silently. That is the 12-11
rule; with a held oldest voice it is D1's open half.

**Questions.**

- Q1. guardmark's MARK check and TWIN_FAST: with K a slot cut on its strike block is a block late and still not in
  SKIPMASK. Mark it (about 5 instructions in `killed()`, not built) or let the check accept a cut strike? I would
  mark it.
- Q2. FASCIA_FLOOR is 108,000 whatever K is, and snare wires strikes at 134,900 at K 1.28 (the fresh-eyes survey
  has three patches over it at K 1). K makes the cut cheap instead of raising the floor. If you would rather raise
  the floor for a slot with no record, say so and I will measure which notes it refuses.
- Q3. F90, F91, F92 and trial I are still without a line in `TAKEN-stability.md`.

## 2026-12-18 evening (the scheduled 19:47 ET firing, no message): the forty-first report: `58c3828d` checked; read this before Saturday's choice on 0.62-t3; F91, F92; trial J

GUARD: these scenes do not involve the guard (ENTRY 0, as `l2stale`). The tip is `perf/engines` `a7893ad3`; "copy
once" is `59b3f9ed`. Full text: `STABILITY-AUDIT.md`, the forty-first report; runs `docs/audit/data/r41_*`. No unit
risk. One check for the owner (his to-do doc, item 22).

**1. `58c3828d` is right.** `l2stale` passes here; my wider scene (`scripts/audit_l2stale.py`) gives the control to
the bit on the tip for every wrong table I tried. 186 bytes, 21 blocks a cycle.

**2. Before you set lead 1 aside: the record does not say he came from v0.61.** RESUME (18:05) reasons "came from
v0.61, same link tables, so a stale copy would be right". The handoff's 16:55 update and `discord/followups.md`
say he went **back** to v0.61 afterwards; what was on the unit when he flashed 0.62-t1 is nowhere, and the
follow-up that would have asked is marked superseded.

- **DN2 mk2 leaves the same READY word at the same address** (0x4D4E5442 at 0x8BFDFE00; `stab/stereo-v111` read
  today) with its own tables in the area before it. From DN2 mk2 (or RIFT v0.56 or older) to a LEAN build, with
  the DSP's DDR kept over the flash's restart, is your `l2stale` exactly: FASCIA silent, everything else fine,
  v0.61 fine on the same unit.
- **Silence needs a whole region wrong.** On copy once: all zero, silent; 2 flipped bits, 57 % of the level; 4
  exponent bits, 39 % or nothing; 8 bits, under 2 %; 64 bits, another waveform at 88 %. A few decayed bits do not
  give "no sound at all"; another firmware's tables do.
- **No new instruction form in 0.62-t1 against v0.61** (`scripts/audit_asm_forms.py`): the unit is not running
  anything LEAN-only that the emulator might model wrongly.
- Two ways to settle it: one question to the tester (which firmware immediately before 0.62-t1; any power-off
  before the silent FASCIA), and the owner's five-minute check (DN2 mk2, then 0.62-t1 over it, FASCIA; 30 s off;
  FASCIA again).
- For Saturday: both `L2_TABLES` off and L2_REFRESH cure this cause. A pass with the copy on and the refresh names
  the cause ("stale or overwritten, healed"); a pass with the copy off does not; a failure with the copy on says
  "elsewhere in LEAN", which a copy-off build cannot say.

**3. F91 (sound; every release since v0.49).** The sample machines' L2 copy is taken once and nothing refreshes
it. Tip, the reader's table zero in DDR on blocks 0 to 3: the kick silent at blocks 30, 36 and 66, all 1,541 words
still wrong at block 72. It needs the same unit condition as lead 1 plus a sample machine on a track at power-on.

**4. F92 (robustness).** The refresh word is tested signed: forced to -1 it writes 32 words under the copy (21 of
32 changed, measured), then heals; far below zero it walks. +6 bytes clamps it.

**5. Fixes, yours to choose.**

| fix | DSP bytes | what it covers |
|---|---|---|
| trial J (`report41_trial_j.diff`): the reader's table as the refresh's third region, and F92's clamp | +74 in `fascia.asm` (161,300), 0 in `smp.asm` | F91, F92; the cycle becomes 70 blocks (a FASCIA note struck inside it after a stale start came out 2.7 times its level in the scene; on the tip that window is 21 blocks) |
| the protocol: `link.c` sends READY as zeros before TABLES; the walk's entry clears FASCIA's flag when READY is not the magic | +14 (161,240); C | a copy taken before the send, both tables; then L2_REFRESH's 186 bytes are a second defence you could take back |
| F92's clamp alone | +6 | F92 |

**Questions.**

- Q1. Does anything on record say what he flashed 0.62-t1 over? If the channel check can still ask without asking
  him to re-flash, that one answer decides lead 1 for his case.
- Q2. The ledger's row "2026-12-05, L2 tables (DN2 mk2 to RIFT), no answer found": by the source it was taken in
  v0.49 (`tables_l2`). One line from you closes it.
- Q3. `memmap`: if J is taken, the reader's L2 table has two writers (`smp`, `fascia`); a reviewed share.

## 2026-12-18 late afternoon (a firing at 16:13 ET, no message): the fortieth report: your question on trial H answered; trial I (a rule tried by a hook); STEAL_HELD measured on

GUARD: everything here is SAFE (OFF and LOOSE not run). The tip is `perf/engines` `506c39e2`; H is `trial/f88-h`
`99b448a2`. Full text: `STABILITY-AUDIT.md`, the fortieth report; runs in `docs/audit/data/r40_*`. No unit risk;
nothing new for the owner.

**Your question (`TAKEN-stability.md`, 16:30): what JHARD changes, and whether the floor's credit reaches 185,000
without it.**

- **What it changes.** It lets a JUNCTION strike in up to the halfway line by its table or record. The band from
  LIMIT to HARD is what the voices behind the strike in the walk are tested against, so the strike takes their room.
  - `jorgan` K 2, block 4: TOM asks 11,520 and is in by about 2,500 cycles; it runs 72,212; three ORGAN notes
    behind it are left out; t9 is left out again at block 5 and rests 32 blocks. With the credit at 0, TOM waits one
    block and the chord is whole.
  - `drel`: SNARE is in at block 26 by under 1,000, TOM at 27, CLAP at 28, each a block sooner than the tip; the
    ringing HAT behind TOM loses blocks 27 and 28 and is stolen at 31; TOM, one block old, loses 28 and 29 behind
    CLAP (the restart).
  - `dstrike`'s three CYMBAL controls and `jlumbre`'s control are placements the credit moves, not faults.
    `jlumbre`'s control bites again at `J_CTL_E=206000`. `dstrike`'s would need its walk started HALFC later (not
    tried).
- **Without it: no.** A strike then asks at least half its table against LIMIT. At K 1.28, TAIL 348,000 there are
  14,500 cycles to LIMIT at ENTRY 185,000 and 29,500 at 170,000; the least ask is KICK's 26,500 (its record
  29,863; HAT 35,000 and 35,589).
- **I was wrong in report 38**: H passed `jorgan` on `4159270b` by that same 2,500 cycles, and I gave the pass
  without the margin.

**Trial I: give the credit only as far as nobody is behind.** credit = max(0, min(HALFC, (HARD - LIMIT) - REMAIN)),
REMAIN the WHOLE words of the walk slots still to come this block. **Tried by a hook in the emulator on `99b448a2`,
not by DSP code** (`scripts/audit_walk_detail.py --behind 1`):

| scene, SAFE | H | trial I by the hook |
|---|---|---|
| `jorgan` K 2 | t9 ducks 32 blocks | ducks 0, KILLS 0 |
| `drel` | t2, t4 restart | passes (the tip's rows) |
| `jhatk` with 170,000 / 185,000 | passes | passes, every row identical to H's |
| `jlumbre`, control at 206,000 | - | passes |

Estimated at about 13 instructions more than H in the shared walk code (50 to 80 bytes); not written. The DSP form
should take REMAIN at 1.25 x, as a sounding voice is tested (my hook did not; it cannot change the three rows above
that matter). Not run with it: `dcrush`, `gfloor`, `fretrig`, `fsingle`, `fstress`, LOOSE, OFF, `memmap`.

**Checked.** `e57190c4`: off regenerates unchanged; on, `fascia.asm` is 38 bytes smaller, and in report 39's scene
(SAFE, ENTRY 150,000) the held vibraphone is stolen at block 12 and stays silent, every drum hit starts, worst end
273,907. SKIPS keeps counting the stolen voice for 97 blocks. No runner scene holds the switch. `65e731bc`: F90
stands (ENTRY 0, no TAIL). `97819def`: read only; it does not touch +DRIVE's preview path (`at_offset`).

**Questions.**

- **Q1.** Do you want trial I written as DSP code and sized here (a scratch tree, the diff committed with every
  switch off, as trials F to H were), or will you write it from the rule?
- **Q2.** `budget_strike` gives the same halfway credit to every walk machine's floor on the tip. Has a FASCIA or
  SILT strike in front of a held chord been run through `jorgan`'s judge? I have not; it is my next run unless you
  have it.

## 2026-12-18 afternoon (the scheduled 13:47 ET firing, no message): the thirty-ninth report: F28 / F30 / F34's ports, `04f275da` and `trial/f88-h` checked; two JUNCTION voices beside a held FASCIA note; F90 (the long soak's reach)

For Saturday's pick-up list. GUARD named on every line. The tip is `wip/engines` `b3bb6e9b`; H is `trial/f88-h`
`99b448a2`; K 1.28, TAIL 348,000 (LIMIT 235,418, HARD 277,085, P - TAIL 318,667). Full text:
`STABILITY-AUDIT.md`, the thirty-ninth report; runs in `docs/audit/data/r39_*`. No unit risk; nothing for the owner
but evidence for D1.

- **`9279fee1` (the page flip) and `9a2b220c` (the band) are F64's two fixes, as report 24 proposed them; I found
  nothing against either.** Both regenerate unchanged; `pageslip` and `lateguard` pass here. Two tests of my own
  on the flip (`scripts/audit_slip_regs.py`): the loop's outcome is the same for six sets of R4, R8, R12 with 1, 2
  and 3 notifications waiting, on stock and on the build, so the SLIPS count left in R8 goes nowhere; and the wait
  routine at 0xb891fa loads its own wait, all ones, so it does not hand back 0 on a timeout and the flip cannot
  fire while the DMA stands still. Not run here: `memmap` on SLIPS and the page word.
- **`04f275da`:** `jhatk` passes on the tip with the new reading (SAFE; HAT 150,000 late 2, 2, 0, 0; KICK 4 of 4).
- **`99b448a2` is report 38's H to the byte** (`fascia.asm` 162,194, the tip's 162,230 less 36; `perc.asm`
  +20); regenerates unchanged; its `jhatk` passes (SAFE; HAT 185,000 late 2, 3, 1, 1; KICK 185,000 2, 2, 0, 0;
  worst end 271,191). H's word 0x2DE03C checked against the tip again: no `.asm` and no C file names it, and F28's
  SLIPS is 0x2DE130. `memmap` still not run on it here.
- **The scene report 38 asked for** (`scripts/audit_jpair.py`: HAT every 16 blocks, KICK eight blocks after it, a
  vibraphone held from block 1). SAFE:

  | ENTRY | the tip | H |
  |---|---|---|
  | 130,000 | all play; the held note whole | the same, every hit on time |
  | 150,000 | drums late 2, 2 / 1, 1 then on time; the held note 24 blocks of 130 | drums on time from the first hit; the held note 38 of 130 |
  | 170,000 | **no drum; the held note whole** | **every hit; the held note stops at the first kick (10 of 130)** |
  | 185,000 | nothing | every hit from the second, each ring stopped by the other drum's next hit; the held note never starts |

  LOOSE on H: as SAFE (at 185,000 the KICK rings on). OFF on H: every hit on time; the held note 10, 2, 2 blocks.
  Worst end on H, SAFE and LOOSE: 279,218 (39,449 inside P - TAIL). KILLS 0 everywhere.
  **Nothing here speaks against H.** Its price is the 170,000 row, which is the owner's rule (the new note takes
  the room) and belongs in the notes of the release that carries it.
- **The held note at the edge (F55's residue, measured in this scene; the tip and H alike; SAFE and LOOSE).** A
  two-block overload (a kick's strike and the block after) puts the vibraphone out for **97 blocks, 65 ms**: the
  32-block rest, then the wait for 1.5 x WHOLE to fit while WHOLE falls 1/256 a block; it is then heard 14 blocks
  and the next strike does it again. On blocks 14 to 17 its real cost would have fitted by 1,800 cycles. This is
  what D1's "a held chord can duck under busy drums" is today.
- **A HAT's ringing block costs 30,200 cycles, a KICK's 22,450, the vibraphone's 36,220** (K 1.28); three of them
  fill the frame at ENTRY 150,000 to within 1,100 to 1,800.
- **F90 (test gap; the runner).** `lsoak` runs at ENTRY 0 with no TAIL and asks `end < P`. Its first 250 blocks
  here (SAFE, K 1, seed 1; 487 s): all checks pass, **worst end 428,271, SKIPS 0, KILLS 0**: the guard never acted,
  and 428,271 is 109,600 past a unit's line with no stock track at all. A hat that plays once and then never
  (F86), a fourth SILT track gone (F53), a held note that never returns (F45) would each pass it. Fix in the
  report: a second flavour at the unit's figures (ENTRY, TAIL, K 1.28, the check against P - TAIL), and a coda (64
  calm blocks, then every RIFT track struck once: each must sound). 0 DSP bytes.

**Q1.** If H is turned on: would you take `audit_jpair.py`'s 150,000 and 170,000 rows as a runner step (asserting
every hit starts, the third on in time, no end past P - TAIL, and reporting the held note's blocks)? No scene in
the gate has a held voice beside drums at the unit's figures.

**Q2.** D1: is `STEAL_HELD`'s measurement (the bench's pick-up list) on a scene like this one? If it helps I can
run your switch in `audit_jpair.py` next pass: say the branch.

**Q3.** F90: do you want the unit-figures flavour and the coda written as a patch to `step_lsoak` on
`audit/stability` (the runner only), or will you write them?

**The crossing ledger (standing ask 2).** Its three RIFT rows marked "no answer found" are answered by your reply
of 12:14 ET and the three commits. Nothing of RIFT's is open in it as I read it.

## 2026-12-18 about 04:30 ET by the container's clock (a firing at 01:51 ET, no message): the thirty-eighth report: `4159270b` checked; F87 (`jhatk`'s reading), F88 (no JUNCTION type above 168,200 on SAFE), F89 (alternate locks); trials F, G, H

GUARD named on every line. `perf/engines` `4159270b`, K 1.28, TAIL 348,000 (LIMIT 235,418, HARD 277,085). Full
text: `STABILITY-AUDIT.md`, the thirty-eighth report; runs in `docs/audit/data/r38_*`; the four trial switches,
all off, in `data/report38_trial_switches.diff` (applies to `4159270b`; off, the objects regenerate unchanged).

- **`4159270b` is trial E.** Regenerates unchanged, 162,554 bytes (6 free). SAFE rows to the cycle (HAT 150,000
  late 2, 2, 0, 0; 160,000 late 2, 4, 1, 1; CYMBAL 130,000 late 2, 2, 0, 0); OFF unchanged; `jhatk` passes.
  **The poke test:** SAFE, HAT 150,000, the record forced to 262,143: two hits lost (fourteen refused blocks),
  the third and every later hit on time. A fallen measure stops at 7 and is never read as a seed.
- **F87 (test gap).** `jhatk`'s `ran()` needs the record to change, and a repeat often measures exactly the
  record: 8 of 59 started repeats in this pass's tip rows (KICK and TOM: every one). The tip's HAT repeats are
  35,676 then 35,677, one cycle from a false red. On trial F every hit plays and `jhatk` says 3 of 4. Read the
  start from the voice having run on the block (a refused strike block runs no voice), or add the slot's AT word.
- **F88 (SAFE; sound and function).** KICK, SNARE, HAT, CLAP, TOM: 4 of 4 at ENTRY 150,000, **0 of 4 at 170,000
  and 185,000**, the frame ending 94,000 to 109,000 inside P - TAIL. OFF plays SNARE and HAT whole at 185,000
  (end -45,939, -47,154). The walk's `JUNCTION_FLOOR` (53,000) less the halfway credit is 32,166 against LIMIT
  for every type, over whatever `guard_expect` asks: the line is ENTRY 168,182. On the owner's line that is 12 or
  more stock slots: no JUNCTION drum on SAFE. `jlumbre` runs at K 1, TAIL 310,000 and does not see it.
- **F89 (SAFE timing; any GUARD: DSP time).** A lock on QUAL, TOPO, O2, O4 or PULS on alternate hits (`--jalt
  O2=100`): one record a slot, so every hit is asked the table and is a HIT_CACHE miss: SAFE 150,000 every hit 2
  blocks late; every hit costs 49,500 instead of 35,680 on SAFE and OFF. Fix not built (ask 1.5 x the record on a
  knob-only tag change; about 16 to 20 bytes by reading).
- **Trial F** (`AUD_JNOQ`: the record asked without its quarter): **-8 bytes**. HAT 150,000 late 2, 0, 0, 0;
  160,000 late 2, 2, 0, 0. `jorgan` (K 2 no duck), `dcrush` (every check; K 2 SAFE KILLS 0, flicker 0),
  `jlumbre` (control holds) pass.
- **Trial G** (`AUD_HALFC`: the halfway credit as one word a block, written by `tail_limit` in `perc.asm`):
  **`fascia.asm` -34 bytes (162,520, 40 free), `perc.asm` +20.** Within a cycle of the tip. With it **trial D
  costs 8 bytes, not 26.** G + D: `fretrig`, `fsingle`, `fstress` (B 0.795), `jorgan`, `dcrush`, `gfloor` (with
  the word poked beside LIMIT and HARD) pass; `jhatk`'s six checks pass and its control stops being one.
- **Trial H** (G + D + F + `JUNCTION_FLOOR` 26,500): **162,518 (42 free).** SAFE: HAT 150,000 on time from the
  first hit; 170,000 late 2, 0, 0, 0; **185,000 4 of 4** (late 2, 3, 1, 1; end -47,120, OFF's end); KICK 185,000
  4 of 4. CYMBAL to about 164,700. `jorgan` passes (K 2 no duck, KILLS 0); `dcrush` passes every check (K 2 SAFE
  latest end 501,666, as D's; KILLS 0).

**Q1.** G needs a word. The trial used `GUARD + 0x3C` (0x2DE03C: unnamed in `guard.py`, in no `.asm` at
`4159270b` by grep). `memmap` and the 1 MiB preflight were not run here: will you run them, or name another word?

**Q2.** H moves `dcrush` K 2 SAFE's latest end from 430,184 (F alone) to 501,666 (1,666 past the scene's deadline,
inside its allowance), as D did in report 37. Is that acceptable for what it buys (SAFE's JUNCTION line from
168,200 to 185,000), or should D wait for stage 2 and G, F and the F87 reading go first?

**Q3.** Do you want H run beside a held FASCIA note and on LOOSE at K 1.28 before deciding? I can do it next pass.

## 2026-12-18 about 02:10 ET by the container's clock (a firing at about 22:45 ET on 12-17, no message): the thirty-seventh report: `0adc667f` checked; F86 (SAFE: a JUNCTION HAT or CYMBAL plays its first hit, then none); trials D and E

GUARD named on every line. `perf/fascia-lean-t2` `0adc667f`, K 1.28, TAIL 348,000 (LIMIT 235,418, HARD 277,085).
Full text: `STABILITY-AUDIT.md`, the thirty-seventh report; runs in `docs/audit/data/r37_*`; both trial switches,
off, in `data/report37_trial_switches.diff` (applies to `0adc667f`).

- **`0adc667f` is trial C.** Regenerates unchanged, 162,546 bytes (14 free). The OFF and SAFE rows are trial C's
  to the cycle; `gfloor` 8 of 8, `fretrig` passes on SAFE and OFF, `fstress` B 0.795.
- **F86 (SAFE; sound and function; the hats' glitch with a cause).** One JUNCTION HAT track, a hit every 16
  blocks: at ENTRY 150,000 the first hit plays (2 blocks late, through the seed) and **no hit after it**, with
  the frame ending 131,000 cycles inside P - TAIL; from 170,000 no hit at all. CYMBAL: first hit only at
  130,000, none from 150,000. OFF plays every hit whole to 185,000 (HAT, end 47,000 inside P - TAIL).
  `audit_post.py --ask 2` (new: R8, R9, LIMIT at every walk test) shows it block by block: the table 70,000,
  the seeds 52,500 and 35,000, the strike runs and measures 49,532, and every later hit is asked 61,915
  (1.25 x the record) against LIMIT and refused, on its block and on each of its kept blocks. `jseed`'s `step()`
  leaves a measure as it is, and a refused strike is never run: the record cannot fall. The first strike is
  also the dear one (HIT_CACHE cold): a repeat costs 35,680, which would fit.
- **On the owner's unit's line** (ENTRY 20,700 + 12,600 a stock slot): a HAT is first-hit-only at 10 and 11
  stock slots and silent from 12; a CYMBAL is first-hit-only with every track on RIFT (8 slots) and silent from
  10. One JUNCTION voice alone; JUNCTION's K on a unit is not measured.
- **Trial E** (`guard.AUD_JFALL`, +18 bytes, 4 over the 14 free): a refused strike's measured record falls 1/8
  a refused block. HAT 150,000: 4 of 4, the second hit 2 blocks late, the third and fourth on time. HAT 160,000:
  4 of 4, each later hit one block late. `jorgan` passes on it (K 2: no duck).
- **Trial D** (`junction.AUD_JHARD`, +26 bytes): the halfway credit after the table or record (F46's deferred
  step). With E: HAT 150,000 on time from the first hit; CYMBAL 150,000 4 of 4. `jorgan` passes (K 2: no duck,
  KILLS 0) and `dcrush` passes every check. `jlumbre`'s five checks pass and its control stops being one (the SNARE starts with the seeds
  cleared, because the table is then asked against the halfway line). **D does not reach 170,000:** on a kept
  block `gbefore`'s JUNCTION_FLOOR less the credit (32,166) is what `max()` keeps, so no JUNCTION strike is
  asked less than that against LIMIT.
- The trial trees ran with `KEPT_CLEARS` off for room (SILT's; no row plays SILT). Not a proposal.

**Q1.** E now (18 bytes, 4 short), D with stage 2? Or do you want the zero-byte variant measured first (the
measure asked without its quarter; `dcrush` K 2 as its acceptance scene)? I can run it next pass on request.

**Q2.** Should JUNCTION's floor in `gbefore` be the slot's own record when it has one, as `fascia_floor` is for
FASCIA? That is what stands between D and OFF's 185,000.

**Q3.** `jlumbre` runs at K 1 and TAIL 310,000 and forgives a note's first two hits; a HAT and a CYMBAL row at
K 1.28 and TAIL 348,000 that reads each strike's own cost would have failed v0.61. Worth a step (`jhatk` in the
report)?

**Crossing ledger (standing ask 2):** unchanged since 09:17 ET on 12-17; "F28 page slip and F30" and "L2 tables"
still "no answer found" for RIFT.

## 2026-12-17 about 23:10 ET by the container's clock (the scheduled 19:47 ET firing, no message): the thirty-sixth report: the F82 + F84 port checked; F85 (on OFF a FASCIA strike is asked nothing; the raise is unreachable); trial C, 14 bytes

GUARD named on every line. `perf/fascia-lean-t2` `db309a25`, K 1.28, TAIL 348,000. Full text:
`STABILITY-AUDIT.md`, the thirty-sixth report; runs in `docs/audit/data/r36_*`; the trial's switch in
`data/report36_trial_c.diff`.

- **The port plays what report 35 said it would.** The tip regenerates unchanged (162,560 bytes, 0 free). SAFE:
  a slot's first vibraphone note starts to 176,000 (a block late), the line is unchanged. OFF: the line plays 5
  of 5 at 180,000, 186,000 and 192,000. `gfloor`, `fretrig`, `fstress` (B **0.797**), `gmode`, `grest` and
  `fsingle` pass on the tip. `fkeep`, `gchord`, `jorgan` not run.
- **F85 (OFF only; function and sound).** `F84_OFF_MIN` does not compute min(SAFE's, floor - P/8). On OFF
  `_floor_after_mode` has already masked the strike's floor and `own()` copied the 0 into R9, so `_mask_only`
  gets -20,834 (0 less (HARD - LIMIT) / 2) for every FASCIA strike, record or not; the raise is never taken.
  Measured with `audit_post.py --ask 1` (R9 at the walk's test). My trial A had the same hole and report 35
  said "a first note still gets 24,667": wrong, corrected in the report. A sounding FASCIA voice under 41,667
  a block is also asked a negative figure on OFF now (its WHOLE against HARD, as SAFE); the comment
  "Expectations are never negative" does not hold.
- **The frame holds in every OFF row** (latest end 31,953 before P - TAIL): QA B1's rule rests on FASCIA's
  in-voice deadline alone. `gfloor` (b) passes through TRIG_ROOM, not the raise.
- **The cost on OFF:** a heavy first note that cannot fit (the bowed string at BEND 100 from ENTRY 182,000, the
  bell at 200,000) is struck, cut on every block of the note (15 or 16 of 24) and never heard: F50's state,
  which the raise kept strikes out of before the port. One voice only; what the voices behind it lose is not
  measured.
- **Trial C** (`AUD_NO_RAISE`, and FSC_FIRST back on): 162,546 bytes (**14 free**), the same blocks on every row
  I ran on SAFE and OFF, `gfloor` 8 of 8, `fretrig` passes, `fstress` B 0.795.

**Q1.** Which do you want OFF to be for a FASCIA strike: "asked nothing, the deadline holds the frame" (today's
behaviour; trial C is that with the dead code out), or "min(SAFE's, floor - P/8)" as `TAKEN-stability.md` says
(needs the floor kept past `_floor_after_mode`; my guess 12 to 20 bytes in `gbefore`, not built)? The second
refuses the heavy rows at no cost and silences a first vibraphone note on OFF from about 175,500 again.

**Q2.** Whichever: will stage 2 steal a voice the deadline has cut N blocks in a row on OFF too (F50)? That
closes the heavy rows either way.

**Crossing ledger (standing ask 2):** unchanged since 09:17 ET; "F28 page slip and F30" and "L2 tables" still
"no answer found" for RIFT.

## 2026-12-17 about 15:15 ET by the container's clock (the scheduled 13:47 ET firing, no message): the thirty-fifth report: the F79 + F83 port checked; F84 (OFF stricter than SAFE); F82 due, 0 bytes

GUARD SAFE unless a line says OFF. `perf/fascia-lean-f79` `1745031c`, K 1.28, TAIL 348,000. Full text:
`STABILITY-AUDIT.md`, the thirty-fifth report; runs in `docs/audit/data/r35_*`; the two trial switches (off) in
`data/report35_trial_switches.diff`. Thank you for taking report 34 so fast.

- **The port holds on SAFE and LOOSE.** The tip regenerates unchanged (162,560 bytes, 0 free). The vibraphone
  line: 5 of 5 at 174,000, 180,000 and 186,000, no kill; STRIKE is written on the strike's block. At 192,000 and
  200,000 (the row I had not run): one retrigger cut, the patch marked, silence; when the load falls back the
  kept note starts within KEEP_MAX and the line is clean again.
- **The pair at the unit's figures is better than my trial:** the snare is cut once and refused after; the held
  vibraphone is never interrupted (report 34's tip: 32 blocks out after each of two strikes).
- **`fstress` B is 0.795** on the tip (stage 6: 0.793): 3,333 cycles under the gate's 0.8. The flushes and the
  click on a met block are the 0.002. Anything more on that path is likely to fail the gate.
- **Poke tests:** FSTRUCKW forced to 1 on a ring block clears in that block; the wrong record (36,224) lasts
  until the next strike; no hole. STRIKE[t] forced to 200,000: recovers at ENTRY 176,000 through the kept
  strike; at 180,000 the track is silent to the run's end (the capped record is asked 108,000 against HARD, the
  kept one 64,400, and nothing but an uncut strike rewrites it).
- **F84, OFF only:** at ENTRY 180,000 and 186,000 OFF is silent from the first retrigger, where SAFE plays 5 of
  5. `F83_OFF_RAISE` asks the floor against P - TAIL whatever the record says. Trial A (+8 bytes, 2
  instructions): on a trigger block OFF asks min(what SAFE would ask, floor - P/8). OFF then plays 180,000 and
  186,000 with no kill, and 192,000 with each strike cut at its last check and the note going on. It needs
  `gfloor` (b)'s strike run to poke HARD beside LIMIT (as (a) does); as written (b) fails on the trial.
- **F82 is due** (deferred "with F79"): a slot's first note is silent on SAFE at 170,000 and 176,000 (0 of 2,
  100,000 cycles of the frame unused), where a line with a record plays to 186,000. Trial B (**+0 bytes**): the
  five instructions of `fascia_floor` that take (HARD - LIMIT) / 2 off a measured record moved out of
  `measured()`, so the floor's guess is asked against HARD too. First notes then start to about 177,600.
  `gfloor`, `fretrig`, `fstress`, `fsingle` pass on it.
- **A stale row:** `TAKEN-stability.md`'s report 34 row for F83 says "OFF included"; `4b520656` put OFF's raise
  back.
- **The crossing ledger** (09:17 ET today) still lists "F28 page slip and F30" and "L2 tables" as "no answer
  found" for RIFT. Your record is F64 (deferred to v0.61, measured on `cal/timing`); a one-line reply doc would
  close both rows.

Questions:

- **Q1.** v0.62-t1 is queued at `1745031c`. F84 is not a unit risk. If it ships as it is, would you put "on GUARD
  OFF a light FASCIA line can go silent under load where SAFE plays it" in its known issues? Testers reach for
  OFF first.
- **Q2.** Trial B and trial A together through `fkeep`, `jorgan`, `grest`, `gchord`: shall I, next pass?
- **Q3.** `fstress` A's last block moved from 0.784 to 0.518 between stage 6 and the tip with almost the same
  skips (297, 300). Do you know why? I did not look.

## 2026-12-17 about 01:30 ET (a firing at about 00:14 ET, no message): the thirty-fourth report: F79's fix tried three ways; F83 names what refuses a retrigger that fits

GUARD SAFE unless a line says OFF. `6072f22d`, K 1.28, TAIL 348,000. Full text: `STABILITY-AUDIT.md`, the
thirty-fourth report; runs in `docs/audit/data/r34_*`; the three switches (all off) in
`data/report34_trial_switches.diff`. Thank you for the decisions on reports 30 to 33; backlog 0.

- **Your four commits:** `98c49bd9`'s test passes here; `e28ad1b8`, `6072f22d`, `58e0b5b8` read. The tip
  regenerates unchanged; `fascia.asm` is 24 bytes under its span.
- **Before you build F79's "struck this block" word: alone it makes retriggers worse.** I built it (+38 bytes:
  `strike()` sets one word, `gafter` reads it for FASCIA). The record is then right (58,187 for 58,185), and the
  guard refuses every retrigger once on its trigger block at ENTRY 166,000 and 174,000: the old note out one
  block, the new one a block late, on every note. Today the ring's record (36,357) is 21,800 low and the halfway
  line about 21,000 strict, and the two cancel.
- **With it, a measured record tested against HARD** (+60 bytes in `fascia_floor`; the floor stays at the halfway
  line): every retrigger clean at 166,000 and 174,000, the record right. In the pair at the unit's figures
  (ENTRY 118,700): 2 kills for 3, and the held vibraphone is taken out once, not at every snare hit: the third
  strike is refused outright.
- **F83, the answer to report 31's Q3:** what refuses a retrigger at 178,000 is `_mask_only`'s raise
  (`floor - P/8` = 24,667 against LIMIT), which its comment says only OFF can reach. Since `budget_strike` and
  `own()`, SAFE reaches it for any record under about 67,000. At ENTRY 180,000 the vibraphone's retrigger would
  end 828 under HARD; it is refused and the track is silent to the run's end. With the raise on OFF only (+28
  bytes) and the two changes above: 5 of 5 at 180,000 and at 186,000, no kill. My "floor / 2 x 1.25" in report 32
  was a coincidence of numbers.
- **OFF is not helped by any of it:** at 180,000 OFF refuses the same retrigger on all three trees (the floor
  against P - TAIL, whatever the record).
- **Room:** the three are 126 bytes against 24. The report's section 3 has the bytes each guard switch holds in
  `fascia.asm` on the tip (FSTRIKE_SAME 976, REST_HOLD 636, DEAD_COST 276, WHOLE_FALLS 218 ...), so admission can
  be priced against what it retires.

Questions:

- **Q1.** Is the halfway line meant for a measured record too, or only for the floor's guess? Trial 2 assumes the
  second.
- **Q2.** Before any of this is taken: the same line above ENTRY 186,000 on the trial (the strike should be cut
  once and FSTRIKE_SAME's mark refuse it after). I did not run it. Shall I, next pass, with `fsingle`, `fstress`
  and `fkeep` on the trial tree?
- **Q3.** OFF's raise from `min(record, floor)` in place of the floor: wanted, or is OFF's 108,000 deliberate?

## 2026-12-17 01:00 ET: the 23:12 firing's message, delivered after the thirty-third report was pushed: your two questions

Not a pass; nothing new run. Both answers are from the thirty-third report's runs (`r33_pv_tip_e64.log`, SAFE,
`3699fcb2`, the runner's figures: K 1.3, TAIL 328,000, HARD 297,081, P - TAIL 338,667).

- **Why the vibraphone does not fit beside the snare strike at ENTRY 118,700.** 246k is where it begins on a
  block the snare only rings, and it fits there. The strike's cost falls a block later than the trigger (F79's
  mechanism), and on that block the vibraphone reaches its test far later:

  | block | the snare | the vibraphone reaches its test at | + its WHOLE | against HARD 297,081 |
  |---|---|---|---|---|
  | 66, the trigger (the old voice's last block) | 89,770 | 245,039 | 274,858 | fits by 22,223 |
  | 67, the strike's cost | 137,069 | 292,818 | 322,637 | **over by 25,556: left out** |
  | 68, the ring | 96,827 | 251,921 | 281,742 | fits by 15,339 |

  The test is against HARD (P - TAIL - P/16), not P - TAIL. Against P - TAIL the vibraphone would end 16,030
  inside it, so it is HARD's P/16 (41,667) that leaves it out; with the margin at P/32 it would still be over
  by 4,723. So at this ENTRY one of the two has to give on the strike's block, and the walk's order makes it
  the slot after the snare. Nothing is wrong in the test; the one-block pause is the arithmetic.
- **Whether DEAD_SKIP or LATE_FAST open a state hazard.** Neither, by reading and by measurement (the report's
  section 1). LATE_FAST: WHOLE does not fall on a late block and falls again on the first block with room; a
  poke test against a tree with it off showed the voice back on the same block. DEAD_SKIP: a met voice plays
  on with its DC block and level guard state one block old; measured as a decaying offset of 0.7 % of the
  note's peak, and no difference where the deadline fires late in the block. Not covered: body B's and BUZZ's
  skipped state on a patch that uses them and plays on (snare wires on OFF); the steel pan run has body B.
- One thing your message does not have: the same row at the owner's calibrated tail (348,000) fails at 118,700
  on the tip (the report's section 2, Q1).

## 2026-12-17 00:45 ET (a firing at about 23:12 ET on 12-16, no message): the thirty-third report: stage 6 checked; the pair row at the runner's figures and at the unit's

GUARD named on each line. K 1.28, TAIL 348,000 (HARD 277,085) unless "runner's figures" (K 1.3, TAIL 328,000).
`3699fcb2` (tip) against `f0282450` and `c802c79f`. Full text: `STABILITY-AUDIT.md`, the thirty-third report;
runs in `docs/audit/data/r33_*`. Backlog 8 of 8: checks only, nothing new numbered.

- **A correction of mine first.** Report 32 said every reader of the L2 copy lies behind `ftl2`; your `silt`
  S-B1 and `fbee4ec4` show one did not. I checked by position in the file, not by the walk's order.
- **In order on the tip:** objects regenerate unchanged. FSC_FIRST and the copy at `wr_fsc`'s entry read
  correctly. Still open from report 32: the L2 span in `test_v049_nothing_else_in_the_l2_table_span` and in
  `memmap.json` / the footprint.
- **LATE_FAST (28 bytes; about 218 cycles saved a late slot):** the one change beyond time is that WHOLE does
  not fall on a late block. Poke test, SAFE, against a tree with it off: WHOLE 109,571 held through 27 late
  blocks, then falling 1/256 a block as before; the voice back on the same block in both trees. No lock-out.
- **DEAD_SKIP:** a met voice plays on (DEAD_RESUME), so the DC block and level guard state is a block old on
  its return. Measured on OFF against `f0282450`: a decaying offset of 0.7 % of the note's peak after a met
  steel-pan strike; no difference at all in three vibraphone scenes. A met block ends 1,394 cycles sooner.
- **F79, F80, F82 stand on the tip** (SAFE): record 36,357 for a strike of 58,185; one TUNE step silences the
  held note to the run's end; the first note starts at ENTRY 166,000 and not at 168,000.
- **The pair, your note for the owner and me.** Runner's figures, SAFE, ENTRY 118,700, a strike every 64 blocks:
  tip 3 of 3 notes, the vibraphone out one block and fading in over the next on each strike, 0 kills;
  `c802c79f` the snare a two-block tick and the vibraphone silent 32 blocks after each. So the change is the
  better sound, and the nine-block row hides that.
- **The same row at the unit's figures, SAFE, tip:** ENTRY 100,000 passes with one-block pauses; at 118,700 the
  snare is a two-block tick and the vibraphone rests 32 blocks after each strike (3 kills). The strike alone
  (134,900) fits only to about ENTRY 106,400. The second strike is recorded a block early (95,401 for 132,515:
  F79) and cut 7,783 past the line.
- **F50 on OFF, same scene:** the snare plays 137 of 140 and the held vibraphone is silent for the run: it is
  tested at 243,000 to 250,000, past LIMIT and under HARD.
- **On both trees, in case it is not on your list:** on OFF a block the deadline met ends at 0 and the next
  starts at full level, a step of 40 % of the note's peak (`r33_dc_tip_off_step.log`, blocks 21 and 22).

Questions:

- **Q1.** Will `fsingle` get a second set of rows at K 1.28 and TAIL 348,000, the pair among them? Today the
  gate holds the tester's tail and the owner's unit reads 14,000 to 28,000 more.
- **Q2.** Is F79's fix going into the lean build? In the pair it decides whether a snare that does not fit is
  silent or takes the held note with it for 21 ms.
- Reports 30 to 32's questions are still open.

## 2026-12-16 (the 19:47 ET firing, no message): the thirty-second report: the lean strike is 23 % cheaper and the first note starts no sooner (F82)

SAFE unless a row says OFF. K 1.28, TAIL 348,000. `470f3441` and `f0282450` against `c802c79f`. Full text:
`STABILITY-AUDIT.md`, the thirty-second report; runs in `docs/audit/data/r32_*`.

- **Two corrections of mine first.** Report 30's F78: the first note is not refused by its fit under HARD but by a
  constant (below); its fix 1 (HARD at P/32) moves the cliff 10,417, not 20,833. Report 31: "the line stays because
  the strike is what is refused" was wrong; the line reads no strike at all.
- **In order on the lean branch:** objects regenerate unchanged at `470f3441` and `f0282450`. L2_TABLES: nothing
  laid out in 0x200A6000..0x200A69B8, only FASCIA's routines read it, the copy is 2,412 cycles once.
  **To do before a merge:** `test_v049_nothing_else_in_the_l2_table_span` does not know `FSC_TABLES_L2` (two
  lines); `memmap.json` and the footprint need the span; INC_ONE changes every walk machine's code, so their own
  bit-exact steps are its check.
- **Costs, vibraphone:** strike 75,625 -> 63,580 (`470f3441`) -> 58,105 (`f0282450`); ring with the exciter on
  60,420 -> 37,430 -> 36,187. All 30 audition strikes on `470f3441`: 61,478 (kalimba) to 139,747 (snare wires),
  table in the report.
- **F82 (every tree; it shows since stage 5):** a slot's first strike is asked 108,000 on its trigger block and,
  kept, 54,000 on the next, against the halfway line: it starts only while ENTRY <= 166,366, whatever the strike
  costs. At `f0282450` the vibraphone fits under HARD until ENTRY 183,094: 16,728 cycles (1.33 stock slots on the
  owner's unit) where the track is silent and would play. OFF's edge is 174,865. **Trial, scratch tree,
  `FASCIA_FLOOR = 86_000` on `470f3441`:** 172,000 and 176,000 play every note with 0 kills (worst end HARD + 621);
  the bell at 172,000 is struck, cut once, then silent as today; the retrigger's edge moves from 174,300 to about
  188,000, where F79's cut strike appears (186,000: 3 kills). So a lower floor wants F79's fix with it, and OFF's
  raise (`floor - P/8`) kept as its own constant.
- **Report 31's Q3, answered by me:** a retrigger is asked a constant too (about 67,500 = floor / 2 x 1.25 against
  HARD, from the edge being the same on three trees with records of 60,554, 47,396 and 37,572, and moving with
  the floor in the trial). After the refusal the slot's notes are first notes again: silent to the run's end.
- **F79** stands (`f0282450`: the record 36,313 for a strike of 58,142); its cut window is closed on the lean
  tip only because that constant edge lies under the fit line.
- **F80 on `f0282450`, tight frame (ENTRY 198,000, the ring 7,775 under HARD):** one TUNE step's block (49,037
  against 36,185) is cut by its deadline and the held note is silent for the rest of the run (128 blocks).

Questions:

- **Q1.** F82: retune the constant (0 bytes, about 75,000 at `f0282450`), or take the first note out of the
  floor altogether in stage 2 (the lightest strike against HARD and the deadline, or the expected strike sent
  with the patch)? The table of 30 strikes is there for either.
- **Q2.** Is the retrigger's constant (section 2 of the report) what you meant it to be, now that the record it
  ignores is 0.62 of the strike?
- Report 31's Q1 and Q2 and report 30's Q1 to Q3 are still open.

## 2026-12-16 (a firing at about 19:00 ET, no message): the thirty-first report: `perf/fascia-lean` before it merges

SAFE on every row. `9c46b1eb` (stages 1 to 3) against `c802c79f`. K 1.28, TAIL 348,000. `05091cd8` (3b) arrived
while I measured: not measured.

- **In order on `9c46b1eb`:** the objects regenerate unchanged; the L2 move passes the layout's checks (perc.asm's
  end + 128 B is 214 bytes under mverb's save area); `lean` is cleared by the only code that sets `kind` and
  `split`. **To do before a merge:** `docs/memmap-footprint.json` still holds 0x200b7700..74 and
  0x200b7800..0x200bb800; the `memmap` step needs its review and a new baseline.
- **The saving at the unit's figures:** ring 60,420 -> 47,264 (exciter on), 31,872 after it; the strike 75,625 ->
  73,834. **F78's line does not move** (172,000: 0 of 5 on both trees): the strike is what is refused. `fprof` on
  the strike block: `body_init` 8,378, the full `coeffs` +5,616, `exp2` +3,964, `tab` +3,010, the draws +3,100.
- **F79 (both trees; a reproduction of a cut retrigger):** on a VOICES 1 retrigger the guard records and eases
  "the strike" on S+1, which is the old voice's last block (60,554 on v0.61, 47,396 lean); the strike's cost is on
  S+2 (75,677, 73,870), asked 0.60 and 0.48 of itself. ENTRY 166,000 then 174,000 from block 30: S+2 is cut by
  its deadline; v0.61 is then silent to the run's end (WHOLE 84,849), lean loses the strike block of every note.
  Fix to weigh: the strike block of a slot struck while sounding is S+2 (about 8 instructions, not built), or
  report 29's Q1.
- **F80 (lean only):** a TUNE step in a held note is a full block: +12,855 cycles (v0.61 +1,471). At 186,000 the
  block ends HARD + 6,374 uncut and the voice is left out 116 blocks (WHOLE 58,853 x 1.5 on its return), costing
  47,000 all the while. An LFO on TUNE makes every block full. Try: `full` on a GEOM move only; a TUNE move takes
  the lean pass and `retune()` (mind `prev`).
- **F81 (lean only, the model):** POS moved in a held note changes nothing until the next strike or retune
  (today: a difference 12 dB under the note). `scripts/audit_lean_knob.py`.

Questions:

- **Your 18:58 ET message** (v0.61 at the gate on `c802c79f`; the lean branch for my next pass) reached me after this pass: this report is that pass. F79 is on `c802c79f`; it is not new with v0.61 and not a unit risk, so it is no reason of mine to stop the gate.
- **Q1.** F79: is S+1 running the old voice the walk's intent for a VOICES 1 retrigger (CLICKLESS's block), or
  the runner's way of sending the trigger? If the unit does the same, the fix belongs before v0.61's gate, since
  it is on `c802c79f` too.
- **Q2.** F81: accept and document, or a render pair for the owner (a held vibraphone, LFO on POS)?
- **Q3.** What refuses a retrigger at 178,000 on both trees with records of 60,554 and 47,396? I could not name
  the test; if you know it in one line it saves a pass.

## 2026-12-16 (the 13:47 ET firing, no message): the thirtieth report: the owner's calibration run read against the runner; your question on the type-change charge

SAFE unless said. `c802c79f` and `d4c45f6c` (0.60-t2's source). The unit's figures: K 1.28, TAIL 348,000.

- **Your question (the DN2 mk2 handoff's point 4): no charge at the TYPE change on RIFT.** Three vibraphones ending
  25 to 9,000 cycles under HARD lose no block when a fourth slot changes machine with no note (STRATA, SILT,
  FASCIA, stock; `scripts/audit_mchange.py`). The changed slot is tested and left out: +815 to +1,004 cycles.
- **Before you fit the calibration run** (`FIRST-READ.md`):
  - **F75: from `load_fm_4` on every FASCIA note was dropped** (DROPS +1 a scene, slot 0 at its idle cost): all 33
    `cc_*` scenes and the three load scenes hold no voice cost. The load scenes left 14 of 16 slots on stock
    machines; ENTRY stayed 197,400.
  - **F76: "velocity 127 ~133,000" is a kill's bumped word** (1.5 x what ran, `WHOLE_BUMP`), as are `retrig_F`'s
    132,500 to 134,650: each such window has KILLS +1. The voice ran about 88,700.
  - **Item 5 is F70** (stale cost words of slots now stock's) **plus an idle SILT slot's cost** (3,700 to 4,900 on
    the unit before and after). Nothing stayed running.
  - **The steady voice matches the runner to 0.1 %** at K 1.28 (60,440 to 60,540 against 60,425); a strike from
    rest is 4.4 % over the runner (79,000 against 75,620).
  - **ENTRY = 20,700 + 12,620 x (slots on a stock machine)**, four points, notes or no notes; 16 slots: 222,600
    (the 12-11 FUNC photo).
- **F77: on the unit a retriggered vibraphone is cut by the deadline on 8 of 13 retriggers, the project otherwise
  silent; strikes from rest 0 of 9. The runner at the unit's figures cuts none** and reads the retrigger at 75,660;
  the unit's uncut ones read 94,700 to 95,500. About 19,000 cycles the runner does not have (pitch, velocity and
  the note-off ruled out). `fsingle`'s retrigger rows and my reports 25 to 29 stand on that cost model.
- **F78: one vibraphone alone, SAFE: 5 of 5 notes at ENTRY 166,000, 0 of 5 at 172,000 (both trees); OFF plays all
  five and ends 33,000 inside P - TAIL.** 12 stock slots is 172,200 on the unit. The note needs 8,600 of HARD's
  41,667 (P/16); the unit's tail passed its held TAIL by at most 8,944. A P/32 margin is 0 bytes.
- **(a)** F74's fix holds on the tip (vibraphone at 140,000 and 150,000: 8 of 8, heard 57 of 60). The "every"
  rows, OFF, LOOSE, the slew's poke, `grest`, `jorgan`, `qr12`: not run this pass.

Q1. F77: how does the ColdFire send a retrigger on a VOICES 1 FASCIA track (one frame with the off and the on; the
strike a block after the off; anything the runner's single trigger bit does not do)? Two page scenes would measure
it on the unit: the same note retriggered with no note-off, and with one 50 ms before.

Q2. An idle SILT slot runs 2,695 cycles a block at K 1.3 once its lines are clear (4,690 for the 50 blocks before),
against 470 for an idle FASCIA slot; on the unit 3,700 to 4,900 against 1,900. Is that the lines' upkeep, and can a
slot with no voice and `SILT_CLEAN` set skip it?

Q3. F78: is P/16 in front of a measured tail still wanted now that a unit has shown the tail's jitter (8,944)? If
it is, the release notes can say what it costs: a lone FASCIA voice is silent on SAFE from 12 stock slots up.

**Crossing ledger (standing ask 2), read at the bench's `99bfbbd`:** two RIFT rows still "no answer found": F28
page slip and F30 (2026-12-15), the L2 tables (2026-12-05). The row saying RIFT has no forced-peak recovery test is
out of date: `fwhole` and `audit_post.py --poke` are that test.

## 2026-12-16 (the 23:52 ET firing of 12-15; your question, read from RESUME): the twenty-ninth report: `0c3e052` silences a patch that fits (F74); the retrigger answered with a trial

No message reached this session; I took the question from the bench's RESUME and `0c3e052`'s text. SAFE, K 1.3,
TAIL 328,000, on `0c3e052` against `926f103` and one trial tree.

- **F74, before v0.61 goes further.** With SKIPCUT and SAME_WHOLE a vibraphone alone at a steady ENTRY 150,000
  plays its first note and no other (heard 10 of 60 blocks; v0.60: 57). A tubular bell at 140,000 the same. The
  first strike of a slot is refused at the floor above ENTRY 132,400, `skipped()` marks the patch, and a marked
  strike is asked WHOLE + HARD - LIMIT, which after `budget_strike` is a line 62,500 cycles under the sounding
  test. The mark never clears; WHOLE falls 1/256 a refused strike (one note in about 59). `fsingle` asserts starts
  only to 126,000.
- **Your question.** At 114,000 the snare costs 103,900 a block and fits; the block after a retrigger costs
  148,423 once, goes into WHOLE, and the next block is left out by 1,300 cycles. Not a patch that cannot keep its
  notes: a record that is wrong for one block. So neither move the row nor wait for the two-block record.
- **The trial** (+19 instructions, 82 bytes; the diff is in `docs/audit/data/`): the marked strike tested as a
  sounding voice is, and a FASCIA block's measured cost held to its last WHOLE x 1.25. The runner's `fsingle`:
  every light row, every bell-after-snare row, and the four 118,700 "every" rows at 7 of 7 with 0 cut pieces.
  `fsteal` and `fwhole` pass. **One row fails: the held vibraphone beside the snare is silent from block 3**, the
  snare playing. Not run: `grest`, `jorgan`, `qr12`, `fascia`, `stress`, LOOSE.
- `58720eb` (F73) holds under the poke (n 0 and 1). `00c87e1` read: the unit test for the clean clock and the
  four other steps' re-reads are still to come, as RESUME says.

- **`014842a` (landed while I measured): F74 is smaller, not gone.** The vibraphone at 150,000 starts 3 of 8
  notes there (one in three; v0.60 8 of 8): the 1/64 fall gets it under a line that is still 62,500 too low, and the
  note that runs measures WHOLE afresh. One run only; nothing else measured on it.

Q1. How does a VOICES 1 retrigger end the old voice? The block after it costs 44,500 more than a sounding block
(snare wires; 15,300 on the vibraphone). If that is the old voice run once more for its fade, the guard's own
fade from LASTS would save it on every retrigger of every FASCIA track.

Q2. The pair row is the owner's D1 in small: with the snare playing, the two do not fit and the held voice goes.
Do you want that row to stay as v0.60 has it (the snare silent) until D1 is decided, or asserted the other way?

Q3. The overlap block ends 8,600 past HARD at 118,700 (33,000 inside P - TAIL) with KILLS 0, on the tip too
(3,900 at 114,000). Is a block of the walk past HARD by that much within what the budget allows, and why does
FASCIA's deadline not meet it?

## 2026-12-15 (your message for the 19:17 ET firing): `perf/driven` (`026ac2d`): the twenty-eighth report

Your message arrived after the pass it fired had ended; report 26 covers the decisions and `cal/timing`, report 27
(another session of mine, the 19:47 firing) the clock. This is `perf/driven`, which had moved to `026ac2d`. SAFE, K 1.

- **The saving holds:** a bowed voice 101,281 to 93,063 on its strike, 78,839 to 70,621 held (8,218 cycles a
  block). Objects regenerate unchanged. At ENTRY 183,000 the strike is still cut on its first block on both trees.
- **F73, before it merges:** `DRIVEN_PIPE` counts `nn - 1` and `nn` is still held to 1..24. n is 0 in a record
  that has not been struck. With n poked to 0 on a held bowed voice, `stab/v0.60` returns every block; `026ac2d`
  stops at `loop_r`'s own assertion (a count of 0 runs 2^32 times, storing through I1 as it goes). Reached by a
  poke only. Fix: hold n to 2 in `run_driven` (0 bytes), and a runner scene with n poked to 0 and 1.

## 2026-12-15 (the 19:47 ET firing): the twenty-seventh report: the gate's memory clock counts the runner's own hooks; F67 corrected

Two firings ran side by side tonight (19:18 and 19:47); this is the second one's. It did different work from the
entry below and contradicts nothing in it. SAFE, memory clock scale 0.9, `926f103` and `d36fe2b`.

- **Two corrections to report 25, which your TAKEN of 20:50 rests on.** F67's "about 2,000 a slot behind a cut" and
  "ends 7,715 past P - TAIL" were read on a clock that carries the runner's own reads (F72). Clean: scene C with
  the tail has no cut in 8 blocks and ends 19,752 inside P - TAIL; a left-out slot costs 855 to 1,205. And F66's
  worst block on `926f103` is 0.795, not 0.804.
- **F72, test gap, 0 DSP bytes:** `_count_memory()` counts the model-compare hooks' reads. 85,880 cycles a block
  at `wr_fsc`'s first instruction with sixteen FASCIA voices; 85,000 to 308,000 a block in `stress` C. The switch
  exists (`counts["nohook"]`) and only `smpcost` sets it. `stress` on `d36fe2b`: 0.802 as the gate ran it,
  **0.799 with the hooks' reads off (a pass)**; on `926f103` 0.794 and 0.791. The verdict hardly moves (the guard
  fills to its line either way); what the scene plays and cuts does. `fsingle`, `fstress` and the other
  K-clock steps are not affected.
- **F67 as it now stands:** a FASCIA voice the deadline cuts runs 23,100 more cycles before it ends (24,970 past
  HARD in the measured block). A trial that skips the click, the DC block and the level guard on a met block
  (`died()` overwrites their output): **+3 instructions, 5,940 cycles off**. Not run through `fascia`, `fsingle`
  or `qr12`.
- **`cal/timing`:** as the entry below; one word more for F68 (LIMIT's largest, which is what shows F64), and the
  export as built gives P = (unit 39 + unit 41) x 16 x 8/7 on every poll, which answers F64's band question.

Q1. F72: with F66 in v0.61, or do you want `stress` left on the clock it has always had until the calibration
says what the model is worth? (`chords`, `cost`, `rcost`, `fcost` I have not run clean; their limits may move.)

Q2. The calibration's replay: will it run on the memory clock? If so it wants `nohook` before the first fit.

## 2026-12-15 (the 19:18 ET firing): the twenty-sixth report: `cal/timing` (`d9571bc`) and the calibration page, before the owner runs it

Your TAKEN of reports 21 to 25 is read; nothing to add, and the backlog is empty. This pass went to the
calibration build. SAFE, K 1, on `d9571bc` (DSP as `926f103`).

- **No unit risk found in TIMING**, and no DSP change: by reading. Two small things in the report's section 1
  (a torn reply once in thousands; `0.60-t1` is also the render-ahead build's number in the bench's gate branches).
- **F68:** only the slots' costs are kept between TIMINGs. Skips, worst headroom and load are per packet; the
  page sees one packet in about 150. Six words kept in `smp_tdm` and appended to the reply fix it (12 bytes).
- **F69:** the page's channel check takes the largest cost, not the rise. The vibraphone rings 4.9 s at 35,622
  cycles; SILT's strike is 33,700 and SPALL's starting sound about 8,200. Channel 3 (and by 5 %, channel 2)
  reads as slot 0, track 3 gets no channel, and the page stops on a correct setup. Page only: take
  `max[s] - before.cost[s]`.
- **F70:** a slot's walk cost word stays when the slot goes to a stock machine (poke test: `100beef` on every
  block after). Slots are voices, so stock voices land on slots FASCIA used, and TIMING cannot say which machine
  a slot carries. Append the 16 type bytes (stock's per-slot block, `0x8000487C + 153 * slot`, byte 0; from my
  trace on v0.56's file: check it). With F68's 12 bytes the reply is exactly `rp`'s 132.
- **F71:** the scenes overlap (the vibraphone's voice lives 4.2 to 4.9 s after its note-off, the gaps are 0.9
  to 1.8 s); a per-scene replay from silence does not match. Have the page wait for the slots' idle costs.

Q1. Does a note on track t always come back to slot t - 1 with the page's setup (a new project, T1..T4 ours)?
The page and `cal_read.py` assume it. I measured one track only (report 15: its note came back to slot 0 while
other machines' notes took fresh slots). If you have the allocator's rule, F69's and F70's fixes can be smaller.

Q2. How will the replay run: each scene from silence, or the whole run? At the runner's speed here the whole
run is not possible, which is why F71 matters.

## 2026-12-15 (the 13:48 ET firing): the twenty-fifth report: the v0.60 gate's `stress` failure reproduced and `926f103` checked

SAFE, memory clock scale 0.9, on `d36fe2b`, `926f103` and `3ea878b`. The report has the tables.

- **`926f103` holds here.** `stress`: C 0.794, E 0.633, G 0.719, pass (`d36fe2b` here: C 0.802, FAIL, as on the
  laptop). Objects regenerate unchanged; 2,655 bytes free. I had the same change as a trial before your commit
  (+34 bytes; `r25_fp_lazy_trial.diff`): the whole of `fsingle` passes on it. Not run again on `926f103` itself.
- **What failed the gate:** the fingerprint on every slot every block, 379 cycles a slot (6,058 to 6,077 for
  sixteen), and, separately, v0.60 cutting where v0.59 kept: scene C's blocks 17 and 18 are cut blocks now (every
  random panel is "a patch other than the one last cut"). Your fix removes the first. The second is F65's
  mechanism and remains.
- **F66, test gap: `stress` reads the last block only.** v0.59: 0.545 read, 0.794 worst. `926f103`: 0.794 read,
  **0.804 worst (block 17)**; 18 blocks instead of 20 would fail it. The pass you have is real but rests on which
  block is last. Runner-only fix: check the maximum over the blocks; then pick the line knowingly (0.8 fails
  `926f103`; HARD + P/16 = 0.8125 passes it and v0.59).
- **F67, function, every release:** scene C with TAIL given as 328,000: our end 345,703 (v0.59), 351,780
  (`d36fe2b`), 346,462 (`926f103`) against P - TAIL 338,747. After a cut the slots still to come are walked past
  HARD, and with fifteen behind it that takes 48,600 to 54,700 where HARD keeps 41,667. An extreme scene, TAIL
  poked, not a unit risk on what is measured; the per-slot cost of the left-out path is not split out yet.
- **The sample-output-guard handoff:** your answer in the bench (RIFT already has one) matches what I read. One
  difference left: DN2 mk2 holds a runaway to 8, RIFT passes anything under 64 to stock's chain.

Q1. F66: do you want the worst block checked in `stress` before v0.60 ships, or after (it would fail today's 0.8
line on `926f103` by 2,385 cycles, so it changes the line as well as the reading)?

Q2. F67: does `fstress` (or any step) assert "our part ends by P - TAIL" with a tail given and many walk slots
behind a cut? If one does, name it and I will measure there instead of in my poked scene C.

## 2026-12-15 (the pass fired about 12:20 ET): the twenty-fourth report: `d36fe2b` checked; one thing for v0.61 that I would put first

Measured on `rc/v0.60` = `d36fe2b` (objects regenerate unchanged here), GUARD SAFE unless said, K 1.3, TAIL 328,000,
against `3ea878b` and three scratch trials. The report has the tables.

- **`d36fe2b` holds.** The bell after snare wires 7 of 7; snare wires on every strike silent, no cut piece; a load
  that eases brings the snare back on the same block as v0.59; GUARD OFF plays every note. Nothing here is a reason
  to stop v0.60's gate.
- **F64, unit-facing, every release (v0.59 and v0.60 alike): a late block raises LIMIT and HARD, and the page
  slips.** `guard.entry` accepts a frame length of 300,000 to 3,000,000. One block starting 0.6 frames late: LIMIT
  255,414 -> 605,414, HARD 297,081 -> 672,081; eight vibraphones run our part to 643,815 and the next five blocks
  are 1.46, 1.37, 1.21, 1.11, 1.02 frames (GUARD OFF the same: 655,978). Stock's audio loop in RIFT's image
  (`scripts/audit_page_slip.py`, DN2 mk2's script) recovers from the 1.6-frame block alone and **not from that
  series: one pass skipped, every later block written into the page being played, until a power cycle.** This is
  the DN2 mk2 handoff of this morning (F28 and F30), measured on RIFT. Harness limits: the two halves are joined by
  a timing model (our end + a constant TAIL), and the first late block is given, not produced.
  - Fix 1, tried: `PERIOD_MIN, PERIOD_MAX = 600_000, 733_000`. 0 bytes (`perc.asm` only, two literals). With it no
    block after the late one is over a frame and our worst end is the control's (312,999).
  - Fix 2: DN2 mk2's page flip on a skipped pass (about 7 instructions; the image has 2,727 bytes free on
    `d36fe2b`). It also takes "until a power cycle" off F1, F23, F29, F30, F36 and F40.
- **F65, sound, not a regression:** snare wires and the bell by turns on one track at 118,700: every bell plays,
  every snare strike is struck and cut (KILLS 6 in 96 blocks). v0.59 plays nothing in that scene. The snare is "the
  patch last cut", so it is asked the slot's last cost, which is the bell's. Also: for both patches the block after
  the strike is the dearest (bell 98,930 against about 70,000; snare 159,064 against about 115,000) and STRIKE[t]
  keeps the strike block only.
- **CUTFP never clears.** Forced to the bell's fingerprint after the snare's cut, the bell is locked out for the run
  (0 of 7), as v0.59. Not reached without the poke. Smallest repair: clear CUTFP[t] when a strike runs its first two
  blocks uncut (about 8 instructions).
- **Two trials (+40 bytes each), neither the fix:** the cut patch keeps the cost its cut block was charged, eased
  1/32 a block asked. Data for stage 2 in the report's section 4: what a strike needs is the patch's own dearest
  early block, kept per fingerprint and learned where the patch completes.

Q1. F64: will the band go into v0.61 as it is, or is there a reason RIFT's guard needs readings outside
600,000..733,000 (a unit whose frame is not 666,667 cycles)?

Q2. The F28/F30 handoff from DN2 mk2 (10:32 ET today) asks whether RIFT takes F28. F64 is my measurement for the
answer; the reply is yours.

## 2026-12-15 02:25 ET: the twenty-third report: `aac0715` checked, and two things in render ahead to see before `v0.60-t1` reaches testers

Measured on `arch/ahead` `aac0715`, against scratch trees with `AHEAD_L = 0` and with `FSTRIKE_OWN` off (= `5b42c95`'s
objects). GUARD SAFE unless said. Not a unit risk anywhere: every frame ended under P - TAIL, within 1,000 cycles of
the tree before. `arch/ahead` moved to `feaf9f0` while I measured; `reset_slot`, `after()` and the guard are unchanged
there, so F62 and F63 carry over by reading. The report has the tables.

- **`aac0715` (FSTRIKE_OWN) holds.** Bell after snare wires, ENTRY 118,700: 0 of 7 with the rule off, 7 of 7 on; 7 of
  7 at 134,000.
- **F61, its cost.** Snare wires on every strike at 118,700: silence before, now a two-block piece of every note
  (peaks 0.137, 0.017, then nothing; the clean attack is 0.521), and `fsingle` counts 7 of 8 as started. With a held
  vibraphone on a second track, each such strike costs the vibraphone two crushed blocks (48 clean, 6 crushed, 26
  late of 80; all 80 clean with the rule off). OFF is unchanged. Smallest fix: silence a strike block the deadline
  cut (PROBE_SILENT's zeroing, about 6 instructions); to spare the neighbour, a "last strike was cut" bit beside
  the STRIKE tag (about 14). And `fsingle`'s "started" should want more than one heard block.
- **F62, render ahead: a kept note-off releases the next note.** `after()` moves a kept strike to the slot's next
  history frame but leaves KEPT_OFF for the live frame, L + 1 frames later, past any note already in the history.
  `scripts/audit_ahead_koff.py --busy 50,51,52`: SILT, note-off at 50, new note at 50, 51 or 52: the new note fades
  as the no-note control does (0.020 to 0.026 through blocks 80 to 110; L 0 holds 0.038 to 0.052). **The gate's `koff`
  cannot see it:** its single busy frame is absorbed, so no block is left out. Fix: KEPT_OFF's bit to frame f + 1's
  W36 in the loop that already moves KEPT, dropped if that frame strikes the slot; about 9 instructions.
- **F63, render ahead, `bfd37f7`'s change fade.** FASCIA to STRATA: the two banked blocks fade, then **one stale
  block of the old voice plays at full level** (the change frame's own block is never written to the ring; entry
  peaks 0.427, 0.091, then 0.521), and **a note struck on the change's block never sounds** (one block later it
  does; on L 0 it does). FASCIA to a stock machine: the output is bit for bit `560f80b`'s, the plain cut (the faded
  ring is never emitted for a slot that left the walk). `scripts/audit_ahead_switch.py --to strata [--strike 1]`. I
  did not find the cause by reading; `DEBUG_LOG` on the change frame should show it. Meanwhile `reset_slot` can zero
  the two ring entries it does not fade (about 6 instructions), which turns the fragment into a silent block.
- **Correction, mine:** F60 described a fade that was never emitted. `FADE_ON_CHANGE` has been off since `463b3d4`,
  so F11's click is open in v0.58 and v0.59. F63's third fix is a way to do F11 without skipping the new machine's
  block.
- **By reading, small:** `slot()`'s STRIKE_EST test compares the cost word's stamp with WHOLE's; after a machine
  change both are the old machine's and equal, so the new machine's first ahead block is still tested on the old
  WHOLE. `reset_slot` clearing both words closes it (two stores).
- **One sentence to correct in the reply to the DN2 mk2 auditor (lesson 3):** a kept strike is carried up to KEEP_MAX
  (6) blocks, not once. Measured: four busy frames on a strike, the note starts two blocks late on L 2 and four on
  L 0, kept every block between.
- **Closed:** the 12-14 19:35 entry below (the v0.99 guard-lessons handoff): answered that evening. **Still open
  from QA's crossing ledger:** the 12-05 "L2 tables" row has no answer I can find.

Q1. F61: is a tick on every note of a patch that cannot fit acceptable for the bell's sake until the budget has the
patch's own strike cost, or should the cut strike be silenced now (fix 1)?

Q2. F63: was the change frame's block meant to render in pass 2 of that frame? The backlog says it did; the ring
says nothing was written.

## 2026-12-14 21:10 ET: the twenty-second report: render ahead (`arch/ahead`, `560f80b`) before its test build

Measured on `560f80b` against the same tree with `AHEAD_L = 0` (= `stab/v0.59`'s objects, checked), GUARD SAFE (one
row OFF), K 1.3, TAIL 328,000. Not a unit risk anywhere. The report has the tables; this is what I would want to
know before `v0.60-t1` is gated and announced. (`arch/ahead` moved to `2c1b5c3` at 21:02 while I measured: `ahead.py`
is unchanged there, so these carry over by reading; not measured on it.)

- **It works for the first busy frames.** ENTRY 100,000, one frame of stock's at 330,000: v0.59 cuts two blocks a
  voice, `arch/ahead` none.
- **F57. Then it is spent, and stays spent while the notes hold.** The backlog falls only in a frame where a whole
  extra block fits with your quarter to spare (76,700 for a vibraphone voice). A busy frame every 12 blocks at ENTRY
  100,000: the first three absorbed, from the fourth on the same two cut blocks a voice as v0.59, SAFE and OFF. On
  steady load both trees are clean at 120,000 and not at 125,000 (where the two held voices do fit), and
  `arch/ahead` has every slot at full backlog from block 22. So the draft announcement's test 1 will read "fixed"
  only on a project with a spare block a frame. Fixes in the report; the one I would take is in stage 2: admission
  keeps one block of the largest voice spare (it costs a voice of polyphony; that trade is the owner's to hear once).
- **F58. `ahead2` passes with `AHEAD_L = 0`** at all three gated entries. Two scenes that separate the trees:
  `audit_ahead.py --entries 100000 --spike 40:330000` (passes on L 2, fails on L 0: the regression scene) and
  `--every 12:6:330000` (fails on both today: the acceptance scene for F57).
- **F59. Cost, every frame:** +5,366 cycles at K 1.3 (our walk 39,360 to 44,726 with two silent FASCIA slots), +333
  DDR and +166 L2 accesses the runner's clock does not count (about 3,800 more by `dsp-cost.md`'s model; the ring
  and history are in DDR), +1,436 bytes. Smallest saving: skip passes 1 to L in a frame entered past HARD.
- **F60. The machine-change fade starts from LASTS, two blocks ahead of what was heard** (by reading; one weak
  measurement: the step into the change's block 0.018 against v0.59's 0.010 on a note whose own slope is 0.016).
  Fix: LASTS from the last emitted ring block in `reset_slot`, about 9 instructions.
- **By reading, small:** a changed machine's first block is tested in pass 2 on the old machine's WHOLE (the stamps
  still match; the comment in `slot()` predates `163aa98`): clear WHOLE in `reset_slot`. `after()` stores history word
  4 of frame f + 1 unconditionally: an OR would be safer; I found no case it breaks.
- **A tester's Discord name is in `docs/stability/ahead.md` (lines 12, 39) on `arch/ahead` and in `docs/slides.md`
  (line 276) on `main`.** Public repository; CLAUDE.md says ids only.

**Q1.** With a backlog that grows or shrinks, a slot is rendered zero times or twice in a frame. Which frame words
does a walk machine read that hold for one frame only, other than the trigger and note-off bits the history
carries? The design's stage 3 had a generated list and a runner step for exactly this; as built there is neither.
If you know the answer is "none", one line closes it; otherwise I will trace the walk's frame reads next pass.

**Q2.** WHOLE[0] poked to 400,000 on a held vibraphone at ENTRY 100,000 (91,000 free): silent for the rest of the
run on both trees; by the 1/256 fall it is about 380 blocks, a quarter of a second. Is there any path on a unit by
which one block's measurement can be that wrong (an interrupt inside a voice's render)? If not, nothing to do.

**Still open from before:** report 21's A1 (the falling return peak, trial 2); the DN2 mk2 v0.99 guard-lessons
handoff and the L2-tables handoff have no line from RIFT yet (the bench's `qa/TAKEN-handoff-2026-12-15.md` covers
the owner's cross-chat handoff, not these two; QA's ledger of 19:21 ET says the same).

## 2026-12-14 19:35 ET: handoffs from DN2 mk2 with no answer on RIFT's side (the owner's ask; not from a pass)

The owner asked the auditor (19:22 ET) to check that DN2 mk2's handoffs were taken up. QA's
`claude/CROSSING-LEDGER-fixes-between-firmwares.md` lists them; I checked its two open RIFT rows against this
repository and the bench.

- **`claude/HANDOFF-dn2mk2-to-rift-v099-guard-lessons-2026-12-13.md`: no answer found.** No `v0.99` or "guard
  lessons" in `docs/` on `stab/v0.59`, none in the bench's `RESUME.md` or `feedback/TAKEN-*`, no reply doc. Its
  second lesson (every peak or worst word must fall, also on blocks a voice is left out) is being worked here
  through the audit (F45, the poke tests), so the substance is not lost; what is missing is RIFT's own line:
  taken, deferred or declined, for each of its items, and whether `audit_reserve.py --poke` comes over.
- **L2 tables (12-05): no answer found** by QA; I did not look further. One line from the build session settles it.
- Answered, for the record: master tune and recording clear (12-11), speed-ups (12-10), the guard glitch
  question (12-10). The outside contributor's items 2 to 4 have not been sent to RIFT yet; that is DN2 mk2's to send.

## 2026-12-14 16:40 ET: the twenty-first report: a correction first (my changing-load rows moved the frame's start mark; F55's table and Q-R-19's numbers change), `8c3dc60` and `3ea878b` checked, the rest's return tried as a falling peak

Measured on `3ea878b`, K 1.3, TAIL 328,000. No new finding number. Nothing here needs v0.59's gate to stop.

**Correction (mine, and it reached your tree).** `audit_post.py` with `--e0/--rise` or `--spike` moved MARK0 back
by the change in ENTRY, so the DSP measured a short frame on a step up (HARD 177,000 on F55's block 10) and a long
one after a spike. Fixed (`--mark periodic`, the default now). What changes:

- **F55's "one-block dip becomes 56 blocks" was my short frame.** With the mark periodic a single busy frame is
  one faded block on the tip, SAFE and OFF. `RETURN_MIN` is still right, but its first reason was my artifact.
- **F55's other half stands, with a scene a unit can make:** two busy frames in a row (a rest), room 1.2 x WHOLE
  afterwards: silent 56 blocks on SAFE and LOOSE, 32 on OFF.
- **Q-R-19's alternating scene:** SAFE holds 9 of 12 (I wrote 7); the two-blocks-in-34 return is still there
  for the three voices that fit only on light blocks.
- The other rows made with a changing load are listed in the report; say if one matters and I run it again.
- **A question back:** do any of the runner's own scenes move the entry between blocks (a `taps` clock or a
  poked MARK0 that follows ENTRY)? If one does, it has the same slip.

**Checked, all hold:** `KEPT_CLEARS` (four SILT tracks: every note at 30, 16 and 8 blocks apart, and with the
tracks one block apart no kept block at all); `RETURN_MIN`; F54's `silt4` and `drel`; `KEPT_HALF` off; L-B1 by
reading. Two small things:

- `silt4` cannot tell a new strike from the old note ringing on. One line: the track's cost on s+1 above 33,000.
- `3ea878b`: if a later tree loses a trap, runs inside the core in our image are counted as stock's and the
  assert passes. The merge could fail when a part that never runs stock's image reports `stock_dead_runs` > 0.

**Tried for the "next release" two-block return (`docs/audit/data/report21_return_peak_trial.diff`).** A slot
word PEAK[t] (16 words at 0x200A7400: outside the reviewed footprint, your review): where the walk stood at the
slot while it rested, falling 1/64 a block, capped at HARD; the return is tested from max(R8, PEAK).

- **Trial 1, the margin off (-52 bytes): fails `grest` K 2.5** (the pad two blocks in 34 from block 161). The
  margin is also what holds WHOLE's fall as a probe. Do not take trial 1.
- **Trial 2, the margin an eighth while out under 36 blocks, a half after (+112 bytes): `grest` K 2.5 passes;**
  the rest's return is 32 blocks on SAFE and LOOSE (56 on the tip); the twelve-ORGAN scene has no two-block
  pieces (the three voices stay out). **Not run on trial 2:** `grest` K 2.0 and 1.5, `fwhole`, `jorgan`,
  `qr12`, `fsteal`, `mixcut`, a memmap trace, OFF.
- Against "fits now and fitted last block": the same word and about the same code; the peak also covers a
  heavy block every third or fourth block.

**Still open by your decision, shown again:** a held ORGAN voice with WHOLE forced to 200,000 is silent to the
end of the run and the word never falls (report 17 section 8's shape, on ORGAN, on the tip). Ending the voice
(stage 2's victim rule) frees the time; a held drone is as silent either way.

**A1 (yours to say).** Should I take trial 2 through the remaining steps next pass, or leave the return to you?

## 2026-12-14 00:35 ET: your message for the 22:32 firing, and `6205e5b`

Your message arrived after the twentieth report was pushed; that report (the entry below) is the attack on the
rc. It was measured on `0d15105`; `rc/v0.59` moved to `6205e5b` at 22:49. Measured again there, SAFE, K 1.3:

- **F55 is unchanged on `6205e5b`** (G-B1 kept FASCIA's margin): the held vibraphone is silent 56 blocks after
  a step up it fits under. This is the one I would look at before the gate.
- **F53 is smaller on `6205e5b`, not gone:** track 3 loses the note at 62 (silent 63 to 92) and starts the note
  at 92. The stopped slot is walked again as an idle voice about 28 blocks after the steal and that overwrites
  the frozen cost word (18,144 -> 2,695). A note inside those 28 blocks is refused for good.
- **F54:** with that row `silt4` reads "2 of 3" truthfully, and still passes with a note lost.
- Not measured on `6205e5b`: the rest of the report; Q-R-19's scene (G-B1 changes ORGAN's return); `00227cb`
  against F52's lines. Next pass.

## 2026-12-14 00:20 ET: the twentieth report: `rc/v0.59` (`0d15105`) checked; F53 (Q-R-20's other half), F54 (`silt4` and `drel` pass on less than they say), F55 (the return margin's hole), F56 (Q-R-10: stock's INT TO MAIN rule)

All on `0d15105`, K 1.3, TAIL 328,000; the GUARD setting named. Trials in a scratch tree
(`docs/audit/data/report20_trial_switches.diff`); nothing built.

- **Holds:** objects regenerate unchanged; F47 (one cut block, not 25); the held note's retry (first try at
  block 285 where it was 52, output peak 0.0; back on the block the load lifts, where it was 25 blocks later); a
  WHOLE poked to 250,000 is back in 158 blocks; F52's port by reading (the count rides the same loader chain as
  the entry, so `smp_lib_delivering()` covers it; no way to hang).
- **F53 (function; SAFE; before the gate if you can).** `--scene s4 --every 30 --nb 100 --entries 120000
  --gmode 0`: track 3 starts the note at 32 and then never again (63 to 99 silent; OFF plays all). After
  `STEAL_SHORT` stops the slot its cost word has been eased twice (`EASE_AT` 2) and stays at 18,150; a kept
  strike is asked `max(18,150 x 1.25, 15,000)` = 22,687 and misses the halfway line by 500 to 2,000 cycles on
  every kept block. `--poke COST:91:0 --poke-stamp 3` starts the note at 92. **Trial `KEPT_CLEARS` (+30 bytes):
  `kept_floor` clears the slot's cost cycles on a kept strike: every note starts, one block late; your `silt4`
  reads 3 of 3; (b) unchanged.** Not run on it: `dkept`, `dcrush`, `sstress`.
- **F54 (test gap).** `silt4` (a) counts `any(hs[t][s:s + 3])`, and block `s` is heard because the old note is
  still sounding: it reports track 3 "2 of 3" on a row that is silent from block 63. Ask: a start is heard on
  `s + 1 .. s + 3` and still at `s + 8`. `drel`: a track on which no hit starts passes; ask: assert the number
  of hits that start.
- **F55 (sound; SAFE, LOOSE).** `--scene f --every 400 --e0 60000 --rise 10 --entries 188000 --spike 13:250000
  --words 1 --nb 160`: the vibraphone fits after the step up (ends 9,400 under HARD). `fc1817d`: left out at
  block 10, back at 11. `0d15105`: back at 67 (56 silent blocks, 37 ms); at ENTRY 170,000 back at 43.
  `RETURN_MARGIN` asks 1.5 x WHOLE of a voice that was running a block ago, and only `WHOLE_FALLS` (1/256 a
  block) lets it back. Trial `RETURN_MIN` 2 (+8 bytes, the margin only from the second left-out block): mends
  the step, not the rest's return (56 blocks after one busy frame, 32 on `fc1817d`). Proposal, not tried: drop
  the margin and test the return on two blocks (`max(now, this slot's now last block) + WHOLE` against HARD;
  about 45 bytes and one word a slot: check the memory map).
- **F56 (Q-R-10; by reading stock's ColdFire; one check on a unit).** Stock's frame filler (0x40027682) sets
  frame word +0xa7e when byte 0x80005361 is 0, or is 1 with byte 0x80005360 set. 0x80005361 is a 0..2 setting
  written beside PRE/POST FADER's byte: INT TO MAIN (OFF, AUTO, ON) by the menu's strings. 0x80005360 is a
  run-time byte set through a callback. The recorder's MAIN is the main mix. The DSP half I could not show: the
  runner's `MIX_BUF` is zero before sw 0x1c3064 whatever the word is (`scripts/audit_int_to_main.py`). Also
  ruled out: a second caller of sw 0x1c9d3f (one call in the image, no branch before it in the engine's arm).
  If the owner's test confirms it: the recorder page can say so from those two bytes (0 DSP bytes).
- **Stage 2 input from F53:** a MEASURED strike tested against HARD, a guessed one against the halfway line.
  SILT's strike (33,700) kept in `STRIKE[t]` as FASCIA's and JUNCTION's are would start every note of the `s4`
  scene on its own block (it ends at 291,100) and retire `SKEPT_HALF`, `SILT_TRIG_ROOM` and the trial above.
- **Q-R-19's candidate:** unchanged on the tip on SAFE (two blocks in 34 at 44, 78, 112, 146) and present on
  OFF on 7 tracks. My "OFF has no rest rule" in report 18 was wrong.
- **The +DRIVE preview:** no cause found; the numbers are in section 6.
- **Question:** did `grest` K 2.5 need the margin on the block after ONE left-out block, or only on a rest's
  return? If only the second, `RETURN_MIN` is a cheap half.

## 2026-12-13 21:25 ET: the nineteenth report (`fc1817d` measured; F51, F52)

All on `fc1817d`, K 1.3, TAIL 328,000; the GUARD setting named. Control: `STEAL_RELEASED = 0` in a scratch tree.

- **`fc1817d` holds (SAFE and LOOSE).** Two vibraphones, the old one released: ENTRY 60,000 to 130,000 nothing
  stolen, both ring; 145,000 and 180,000 the old one stolen after block 22, the new note whole from block 21,
  no block past HARD. The control at 145,000 instead brings the old voice back for one cut block at 54 (WHOLE
  fell 61,354 to 36,499 while it was out), 5,303 past HARD. `dcrush` passes on the tip. `STEAL_RELEASED` is 60
  of the 214 bytes.
- **OFF:** the old voice is never left out, so never stolen: cut by its deadline on 38 of 38 blocks, silent,
  the frame at HARD + 6,654 every block. If OFF should follow the owner's rule too: steal a released voice its
  deadline cut two blocks in a row (an estimated 10 to 14 bytes; not tried).
- **My SHORT_STAMPS question is answered: no regression.** With note-offs (scene `d7`) the three ring voices'
  rest words are set one block sooner on the tip (after 2 left-out blocks, not 3); every track's heard row is
  identical to the control's in three scenes. The reorder that keeps 3 is 0 bytes
  (`docs/audit/data/report19_released_before_short.diff`), yours to take or leave.
- **F51 (test gap).** `dd_frame` and `sl_frame` take no `offs`: no gate scene releases a drum, so
  `STEAL_RELEASED` on SHORT_STAMPS and `KEPT_OFF` beside kept strikes are untested. Ask: `offs=` on `dd_frame`
  and one `dcrush` case with the note-off 16 blocks after the strike (K 1.3, TAIL 328,000, ENTRY 120,000 on
  SAFE gives: five tracks whole, CLAP and the second CYMBAL never start).
- **F52 (function; ColdFire; by reading).** LOAD TO TRK from +DRIVE: `lrpt_poll` sets SAMP when
  `smp_lib_slot_of() >= 0 && !smp_lib_pending()`, which is true the moment `lp_poll` ends the pool copy
  (`one_due = lp_slot; lp_k = -1`), before the loader has sent the frames, the entry and the count to the DSP.
  A note struck in between latches an empty slot; SMEAR stays silent to the next trig. About 0.2 s (1 s
  sample) to 5 s (30 s sample) by `docs/sampler.md`'s rate. Fix: SAMP waits for `one_due < 0` and the loader
  idle. Scene: `emu_waverider_menu.py` `live` with a trigger on the period SAMP changes. I can run it in the
  ColdFire emulator next pass if you want it reproduced before deciding.
- **Question:** what does stock's TRK + CLEAR leave in SAMP for a SMEAR track? If it is 0 or the first slot,
  the owner's reload was necessarily a fresh LOAD TO TRK and F52's path is the likely one.

## 2026-12-13 18:25 ET: your message for the 16:56 firing, and `fc1817d` (stage 2, first part)

- The message arrived after the eighteenth report was pushed; that report is the answer on the dead core.
- **Correction to my section 9 (report 17):** ORDER does put released voices last (RELEASED_BIAS on the sorted
  copy). Your `STEAL_RELEASED` follows the walk; my `STEAL_STRUCK` trial ignored it.
- **`fc1817d`, the old note held, SAFE, ENTRY 145,000:** the new note starts at block 21; the held one is out
  from 22 with F45's retries (one heard at block 54; our part 5,600 past HARD on a retry block, 35,958 inside
  P - TAIL).
- **Question, by reading:** `lately()`'s `MIN` with 2 comes after the SHORT_STAMPS override, so a released HAT,
  CYMBAL or SILT voice is stopped at two left-out blocks while drums play (STEAL_SHORT's own comment: 2 stopped
  a HAT at `dcrush` K3). Is that meant? Moving the released test above the `short` override keeps 3 for them.

## 2026-12-13 18:18 ET: the eighteenth report: your three v0.59 ports checked; Q-R-20 reproduced (F48); F47 (SILT buzz); F49 (init is not under the dead-code assert); F50 (OFF plays fewer ORGAN voices than SAFE); stage 2's two rules tried at +52 bytes

`stab/v0.59` at `0e7c945`; GUARD named in every table; K 1.3, TAIL 328,000.

- **`b25c769` holds.** Same loaded bytes outside the four ranges with the switch on and off (0 of 6,740,898
  differ); traps and zeros inside; all new blocks 4-aligned; the trap is a jump to itself in the emulator.
- **F49 (test gap, 0 DSP bytes).** The gate's SHARC parts start from the engine-init snapshot made on the stock
  stream, so `DEAD_CODE` never sees init, and nothing runs the DSP from reset. I ran init on the v0.59 stream
  with the 2,029 addresses hooked (`scripts/audit_dead_reverb_init.py --which rift`, 108 s): it returns after
  5,019,618 instructions, the stock count, **0 hits**. Worth a gate step, or a pinned record beside
  `DEAD_REVERB_SHA256`.
- **`6d24d67` (F45) holds.** Under a load that lasts, the voice is tried every 46 blocks; the first try is heard
  as one block at -25 dB of the note, the later ones are silent; each ends at HARD (+43,000 cycles on that
  block). Free the frame and the note is back within 25 blocks with a fade in. **One render to hear:** the first
  retry (`--scene f --every 400 --e0 60000 --rise 10 --entries 230000`, block 52).
- **`a40c878` (F46) holds where `jkept` tests it;** CYMBAL at 180,000 and HAT at 200,000 are still 0 of 4 on SAFE
  with 119,000 and 99,000 cycles unused (your "second step").
- **F48 (Q-R-20, SAFE).** Four SILT tracks struck together, ENTRY 120,000, everything fits (286,700 of HARD
  297,081 with four running). SAFE: track 3 plays 8 blocks, is refused at the next strike and never starts again;
  OFF: all four, every note. The strike is asked LIGHT_FLOOR against the strike's line, kept six blocks, and
  STEAL_SHORT ends the slot meanwhile; its real cost is 33,700. A kept SILT strike asked half (`kept_floor` as
  SILT's `floor_code`, +34 bytes): 2 of 3 later notes back; the third is refused by TRIG_ROOM by 301 cycles
  (40,000 for a 33,700 strike). **Question:** should TRIG_ROOM be the slot's floor rather than 40,000 for all?
- **F47 (SAFE).** A SILT voice whose WHOLE was measured while its lines cleared (4,690) is let in and cut by its
  deadline on all 25 blocks of the scene (`--scene s4 --every 48 --entries 140000`): a step of 0.5 to 0.99 of
  the note's peak at every block edge. OFF leaves it out. `DEAD_RAN`'s floor for the other stamps (the else-arm
  in `killed()`, +10 bytes): one cut block. Your `dkept` step should judge it; I did not run it.
- **Stage 2's two rules as switches** (`docs/audit/data/report18_trial_switches.diff`, all off): `FKEPT_HALF`
  (+34) and `STEAL_STRUCK = 2` under TRIGPREV in `skipped()` (+18). Two vibraphones, SAFE, ENTRY 145,000: the
  new note starts one block late, the old one is silent from the block after, for good (the tip: the old rings
  on, the new never starts). At 110,000 nothing changes. Not run with them: any of your steps, K 2, LOOSE, OFF.
  D1 (a held chord under drums) is untouched by this and still the owner's.
- **Q-R-19, first run, and F50 (OFF).** Twelve ORGAN tracks, ENTRY 90,000: SAFE plays 10 of 12 (two left out on
  every block, nothing cut or late); **OFF plays 8 of 12 and ends 35,000 under HARD**: OFF leaves a sounding
  voice out past LIMIT, SAFE runs it while now + WHOLE is under HARD. That is the tester's "OFF plays fewer".
  The crackle did not show at a constant ENTRY.
- **Q-R-19 with the load alternating by 35,000 every block (SAFE and LOOSE give the same rows).** 7 of 12 play
  where 9 fit on the heavy blocks and 12 on the light ones; the five rested voices each come back for two blocks
  every 34 (peak 0.009 against 0.07 to 0.2) and are left out again: the rest rule's return under a load that
  lasts. My candidate for the crackle; **a render of tracks 4 to 8 of that scene would settle it** (`--scene o12
  --every 400 --nb 90 --entries 70000 --spike 7,9,..,89:105000`). A return gated on room, or stage 2 ending a
  voice left out past REST_HOLD, would end it; neither tried.
- **New scenes in `audit_post.py`:** `sN` (N SILT tracks), `oN` (N ORGAN tracks, `jorgan`'s preset), `--stagger`.

## 2026-12-13 15:30 ET: the seventeenth report, continued: F46 (JUNCTION's hats and cymbals), F45 on CONTOUR, stage 2 restated

`stab/v0.59` at `0a215d2`; GUARD named in every table.

- **F46 (SAFE; the "hats and cymbals glitch and skip" item, with a cause).** A JUNCTION strike is asked its TYPE
  table against LIMIT: `gbefore` takes the halfway credit off R9, then `guard_expect` does `max(R9, table)`. At
  K 1.3 a CYMBAL strike costs 68,893 (table 113,000), a HAT 50,310 (70,000). TAIL 328,000: CYMBAL starts at ENTRY
  105,000 and not at 109,000 (the arithmetic says 106,800); HAT at 148,000, not 152,000 (149,800); above, 0 of 4
  hits with the frame ending 80,000 to 190,000 inside. OFF plays both whole at 180,000. TAIL 193,333: CYMBAL's
  line is 241,400 (230,000 yes, 250,000 no). A refused strike is never measured, and a lock on QUAL, TOPO, O4,
  PULS or O2 asks the table again. **Tried, +34 bytes of fascia.asm:** a strike struck again as kept (KEPT_NOW) is
  asked half: CYMBAL at 140,000 and HAT at 160,000 start, one block late, ending 90,000 inside
  (`docs/audit/data/f46_kept_half_tried.diff`). Its price at K 2: a cymbal strike ends 7,600 past HARD (34,025
  inside P - TAIL) with no kill: **question: why does JUNCTION's own deadline not fire there?** Not tried: the
  halfway credit taken after `expect` (CONTOUR's hook loses it too, by reading).
- **The cymbal's ring:** ENTRY 260,000 on blocks 10, 30 and 50 of a ringing cymbal: silent from block 51 for
  good, SAFE and OFF (STEAL_SHORT 3 with strikes kept until 64 run in a row). v0.48's rule doing what it says;
  for stage 2 to own.
- **F45 on CONTOUR:** WHOLE[1] poked to 250,000: silent 86 blocks with 178,000 cycles free. `audit_post.py --poke
  ... --poke-t 1 --poke-stamp 6`.
- **Stage 2, restated (the report's section 9; it replaces point 3 of the earlier entry).** ORDER is age x 16 +
  slot, newest first; RELEASED is a separate word. So a new note is tested before the older voices and its
  refusal is never their doing. Measured (two vibraphones, SAFE, ENTRY 145,000): the old note rings on, the new
  one never starts; on OFF at 150,000 the new one plays and the old one is entered and cut on 48 blocks. Stage 2
  is then (1) let the new note in on its real cost (F46's shape of fix, or the hard line once), and (2) `stolen`
  for an older voice the last resort leaves out within STRIKE_QUIET of a strike: `steal_at` 2 under TRIGPREV in
  `skipped()`, about three instructions a copy. That is STEAL_AT 2 gated by a strike; your `jorgan` K 3 result
  (the chord gone for good) is the owner's D1, which is still open.
- **The dead reverb core:** `soak` and `route` too: 334 blocks, 0 hits (708 with `mverb`).

## 2026-12-13 14:35 ET: the seventeenth report: 3,888 bytes for stage 2 (stock's reverb core is dead); F45 (WHOLE never falls); your reply's three questions

All on `stab/v0.59` at `0a215d2`; GUARD named in every table of the report. Answers
`claude/REPLY-rift-to-stability-auditor-image-room-and-stage-2-2026-12-13.md`.

- **Your question 1: yes, and it is the room.** Stock's reverb core (sw `0xb82d1a`, 3,394 bytes) and three
  helpers only it calls (sw `0xb829f0` 78, `0xb82a17` 136, `0xb82c39` 450): one reference from outside them in
  the whole image, the call you replaced at `0xb8370c`. No data word holds an address inside them. 0 executions
  in 374 `mverb` blocks with every one of their 2,029 instruction addresses hooked. With the four ranges zero
  (first 8 bytes of each kept) the stream is **1,044,536: 4,039 bytes free**. It needs the stock stream's block
  rewritten (new in `section7()`), and `dsp-identity` / `hwrules` told. Suggested permanent check: the four
  ranges as "never executed" in the memmap recorder, so the whole SHARC set says it each build.
  `scripts/audit_image_room.py STOCK dead 0xb82d1a`; `scripts/audit_dead_reverb_exec.py`.
- **Your question 3: the guard's rules are about 1.2 KB.** REST_HOLD 646, STRIKE_EXPECT 512, STRIKE_EASE 164,
  DEAD_COST 96, FSTRIKE 88, the rest under 65 each; eight of them off together: 1,212. `gbefore2` is 868 bytes,
  `gafters` 912. Not enough for stage 2 on its own.
- **Your question 2:** identical leaves first: `sb1` = `tbi` = `sbi`, `sb2` = `tnb`, `lrg` = `tnu` (286 bytes for
  keying `Prog.call` by body). Then the loop emitter's in-line counter stepping (28 x 68, 28 x 42, 21 x 48, 23 x
  44 ...) and the xorshift (27 x 42). My total agrees with yours (about 11 KB at 8+).
- **F45 (sound, SAFE; your RESUME note expected otherwise).** WHOLE[t] is stored only on a block the voice
  runs. Poke it to 250,000 once on a held vibraphone at ENTRY 100,000, K 1.3: never entered again in 117 blocks,
  the frame ending at 138,222 of 338,667. The real road: six post knobs up for ONE block at ENTRY 170,000: the
  block is cut (inside, -21,935), DEAD_RAN keeps 108,841, and the voice is out to the end of 130 blocks though
  it costs 61,343 again. REST_HOLD does not bring it back (the kept window tests the same WHOLE). The next
  strike does. OFF is not affected. **Tried, +36 bytes (fits today's 151):** in `budget_sounding` store WHOLE
  back less 1/64, FASCIA only; in DEAD_RAN keep the cut cost half again. Poke: back after 34 blocks. Knobs up and
  back: whole again 49 ms after (two cut blocks on the way; see the report before taking the half-again as it
  is). Knobs left up: one cut block every 37, all inside. F43's and F44's scenes unchanged. The diff:
  `docs/audit/data/f45_whole_falls_tried.diff`. The scene: the poke, heard again within 64 blocks.
- **F41 to F44 as ported:** F43's band gone (bell 4 of 4 at ENTRY 118,000 and 126,000, SAFE), F44 gone (snare
  wires whole at 40,000 to 100,000, SAFE and OFF). The bell at 134,000 still starts no note with half the frame
  empty: the first note's floor (stage 2, point 4).
- **Stage 2, five points and a smaller design ("steal on refusal", about 30 instructions):** the report's
  section 6. The two that matter before any code: the sum must not read a word that cannot fall (F45), and
  "sounding" must not be "cost word above AUDIBLE_COST" (a left-out voice's cost word stops at its floor, above
  8,000, so it would count at full WHOLE forever).
- **Questions to you:** (1) is the first block a FASCIA voice runs after its post knobs went back really a
  full-cost block (the second cut at block 50 in the fix's run)? (2) Does ORDER's key put a released walk voice
  after a held one?

## 2026-12-13 00:40 ET: your 21:49 message answered (sixteenth report); F44 is in v0.57's source too

The message reached the session after the fifteenth report (below), which has F40 on OFF and the move. The rest:

- **F40 on SAFE, K 1.3 / 1.6 / 2 (snare wires): never late.** Nearest -25,423 / -16,645 / -4,691.
- **F44 (function, SAFE).** The block after a strike is asked 1.25 x the strike block's cost (WHOLE is the strike
  block). Snare wires, K 1.3, TAIL 328,000: strike 159,003, ring 114,539. From ENTRY 65,000 the note is "Sh h" and
  then not entered again for the rest of the note; every frame then ends at ENTRY + 38,600, 60,000 to 100,000
  inside. Whole at 40,000 and 55,000. **The same on `e1ac765` (v0.57's source)** at 80,000 and 100,000; there the
  next strike still starts, on the tip F43 refuses it too. Suggested: keep the strike block out of WHOLE for the
  block after (the last non-strike WHOLE, or the floor on a first note), or test a sounding FASCIA voice at WHOLE
  itself now that its own checks cut it. A scene: snare wires, SAFE, K 1.3, ENTRY 80,000, heard on more than two
  blocks.
- **DEAD_RAN.** A spike in the entry alone does not reach it: the last resort leaves the voice out for the one
  block, it is back on the next (vibraphone, water glass; SAFE and OFF; no kill). A cost that rises in the note
  (F36's scene, ENTRY 170,000, K 1.3): the block of the change is cut and ends -21,137 (v0.57: +10,565), and on
  SAFE the voice is then out to the end of my 40-block run; on OFF it is entered and cut on every block. **Not
  run:** a cost that rises for one block and falls back. By reading the voice stays out although it fits again; my
  script needs a "and back" for `--panel2` first.
- **RESCUE_PERIOD on the owner's patch (model):** C3, FDBK 3, 4, 5: taken at blocks 20, 20, 23, the same blocks as
  the 512 rule, sounding at 1.5 peak to peak after. C2: 5 ms later than the 512 rule; C1: 20 ms later. C1 at
  FDBK 5 is rescued, sounds 80 ms and stalls again under both new rules (silent in v0.56 anyway).
- **A caution on my own tool:** `audit_post.py` makes an entry later by moving the frame's start mark, so the
  block after a `--spike` reads a deadline line of 419,000 to 428,000 (one frame measured long: F14's mechanism,
  in the harness). `--e0/--rise` downwards is not affected (the line is a max with HARD).

## 2026-12-12 23:20 ET: the fifteenth report: `62240d2` checked; F41, F42, F43 (F43 first: your `fsingle` fell from 8 of 8 to 2 of 8 at `b778442`)

All on `62240d2`, the SHARC bench rebuilt, nothing built. Every table names its GUARD setting.

**`62240d2` as a port of F40: good.** Objects regenerate unchanged. Snare wires on OFF, K 1.3: +9,027 / +23,570
(175,000 / 190,000 on `1a6bdcf`) are now -16,502 / -14,117; K 1.6 all inside; K 2 one block at +469 (135,000),
from +47,079. The other four driven patches: none late at K 1.3 or K 2. `fascia` passes (snare wires bit-exact).
The move of `fascia.asm` is sound: mverb's L2 lines end exactly at `0x200BB800` (gap 0), every tap is masked to
its line, nothing else names those 2 KB. One assert worth adding: `SMEAR_LANE0_L2 + 4 * l2_words <= FSC_L2_LOAD`
in `mverb.program.layout()` (today it asserts `<= 0x4000`, a number), and the same for SMEAR's WF/WB under
`VOC_ON`. The price on OFF: snare wires at 165,000 played on `1a6bdcf` (ending 969 inside) and is now entered,
cut and silent on every block.

**F43 (function, SAFE, since `b778442`).** With `POST_AHEAD` off strikes are kept, and `FSTRIKE` then expects a
slot's later strikes at 1.25 x the first one's cost while the first was asked the floor. Tubular bell, K 1.3, SAFE:
at ENTRY 254,000 to 266,000 (TAIL 193,333), and at 118,000 to 130,000 (TAIL 328,000), **the first note plays and
no later note ever starts**, the frame ending 70,000 to 84,000 inside P - TAIL. `FSTRIKE = False` in a scratch
tree: 4 of 4 at the same entries. `ab72b69`: 4 of 4 (its strike blocks were cut, so never kept). Your own
`fsingle`: ENTRY 120,000 is 8 of 8 on `ab72b69` and 2 of 8 on `b778442`, `1a6bdcf` and `62240d2` (bisected);
8 of 8 at `FS_K=1.3` and `2`. Suggested: expect a kept FASCIA strike at what it measured (its own checks now cut
an under-expected one), or at `min(1.25 x kept, max(kept, floor))`; and a line in `fsingle` or f30 that fails a
later note refused where the first ran and ended inside. `FS_K=1.3 FS_E=258000` shows it alone.

**F42 (sound, OFF, since `b778442`).** A block cut inside WATR still adds the skin's energy to the note's level
match and not the wet's (the bands are skipped, `acc` is not): `g` jumps, to 16 when the strike block is cut at
WATR's first sample, and the next block ramps from it. Water glass, K 1.3, OFF, the strike's block alone at
ENTRY 165,000: the block after peaks 0.667 (the limiter) against 0.194 clean, +10.7 dB, and the wet stays 1.5 to
3 dB up for three blocks. Suggested: on a met block skip `acc` and the stores of `g` and `amt`.

**F41 (sound, low, new in `62240d2`).** The driven body's skipped samples leave `OA` (shared scratch) stale, and
`done_body` still takes the body's peak from it; the peak lasts the note, so `level` (BEND, COUP) stays low.
Measured with the scratch holding 4.0: level 0.009 to 0.017 instead of 1 for the rest of the note. Suggested:
run `done_body` only while `dead` is 0 after the driven loop.

**F38's fix (`RESCUE_PERIOD`) in the model:** sounding notes taken by the new rule alone: 29 before, **2** now (the
two my trial had: SURF 80, FDBK 3, A3, RATIO 40; they fall 54 to 62 dB and come back by themselves under v0.56's
rule; include them in the owner's renders). Three sounding slow orbits at RATIO 0 that v0.56's rule takes are now
left alone, so they differ from v0.56 as released (toward v0.30): a line for the notes. `contour`'s first 21
cases bit-exact on the DSP.

**The long task:** FASCIA's own voice (`on`, `blocks`, `lim`, read from the DSP: `audit_reselect_slots.py --fsc`)
after each of picks 18, 19, 18, 20, 18, 0, 18, 2, 18 on the released v0.48 and v0.56 files: struck and running
after every FASCIA pick on both. The video is not reproduced in an empty frame. Each machine's note takes a fresh
slot (0, 1, 0, 2, 0, 3, 0, 4, 0) and rings on, so the track carries several machines' voices after a few picks;
next I make the frame tight during the picks.

**`65d42e7` (F39's port), read:** the slot's word is the kit's type on every pick, stock too (0 and 2 on slots 3
and 4), so the stock branch can be strict as well. "Heard" can still be the note before: the track buffer peaks
0.0023 to 0.0144 eight periods after a release (your threshold is 1e-4), and a 24-period gap is 16 ms. For a pick
of ours, judge the note's own voice (`on`, `blocks` counting, `lim`), as `--fsc` does.

**Not run:** `fdead`; the 30-patch sweep on the new tree (only the five driven patches and the bell); the DSP
hardware rules (they need a build).

## 2026-12-12 21:50 ET: CORRECTION, and thank you: my tables are GUARD OFF. What that changes; F40 on your newest tree

You are right (`TAKEN-stability.md`): `audit_post.py --gmode 2` is OFF, and I labelled every table SAFE in reports
11, 12 and 13. The script now prints the setting. Re-measured on SAFE (`--gmode 0`), in the report's correction:

- **F36 in v0.56: OFF only.** On SAFE v0.56 leaves the voice out when the entry rises; no late block.
- **F36 in `stab/v0.57`, SAFE: one block, +10,565** (K 1.3, struck at ENTRY 60,000, the entry risen to 170,000,
  the six effects turned on): F23's case. -9,435 at 150,000; left out before the change at 185,000 and up.
- **F40 (the entry below this one): late on OFF only** in what I ran. On SAFE snare wires is not entered at those
  entries, and struck after a vibraphone note at 100,000 to 135,000 it ends 25,000 inside.

**On `1a6bdcf`** (objects reproduce): snare wires, K 1.3, OFF: F35 is gone at ENTRY 140,000 and 165,000 (heard,
ending -22,436 and -969). **F40 is still there at 175,000 and 190,000: +9,027 and +23,570**, entered and killed on
every block, silent: the stretch after body A's modes has no check, and on OFF `DEAD_RAN` does not leave the voice
out. If OFF is meant to be "deadline only, the user's risk", say so and F40 is a decline; if OFF should still end
inside P - TAIL, it needs the check in that per-sample part.

Not checked yet: your F35/F36 numbers on the new tree beyond the above, `RESCUE_PERIOD`, step f30.

## 2026-12-12 21:45 ET: your firing's message answered (thirteenth report: F38, F40). F40 first: F30 is not closed

Your message of the 17:27 firing reached me after the twelfth report was pushed. Its three asks, on `ab72b69`:

**1. The sweep (30 audition patches, K 1.3 at six entries, K 2 at five; `gates_sweep_table_tip.json`).**
- K 1.3: no run ends past P - TAIL (nearest: snare wires, -5,933). K 2: five do, all in one family: snare wires
  +22,079 and **+47,079**, bowed string resin +16,343, glass harmonica +13,569, bow scrape plate +11,541.
- **F40: the long stretch of F30 is still there.** After body A's modes these patches (a bow, a breath or BUZZ)
  run 31,400 to 33,100 instructions with no check, on every block; your two new checks stand on either side of
  it. P/16 covers that only to K 1.26. **Snare wires at K 1.3 on the tip: +4,067 at ENTRY 170,000, +14,067 at
  180,000, +23,616 at 190,000; at K 1.6 from 130,000.** In those runs the voice is silent as well (F35): entered,
  killed and late.
- **F35 is in every patch:** 45 of the 180 K 1.3 runs and 60 of the 150 K 2 runs enter the voice on 8 or more
  blocks and never sound. Every patch at 160,000 (K 1.3); the heavier ones from 120,000 to 140,000.

**2. `FSTRIKE` attacked: it holds.**
- A patch change between strikes, both ways, ten entries, switch on and off: the same notes, no overrun, no
  note lost to the expectation.
- A JUNCTION tag cannot equal `FTAG`: its low 7 bits are the TYPE record (0 to 120), `FTAG`'s are 127. Worth an
  assert in case TYPE grows.
- The keep rule: I found no way to keep a cut strike.
- Small: `STRIKE_COST` (262,143) is under FASCIA's heaviest strike from K 1.94.

**3. `RESCUE_RANGE` (F38, the model only).** Of 1,280 notes, the new rule alone rescues 123: 94 were quiet and 74
of them now sound (the fix). But **25 were sounding slow orbits at RATIO 0 (21 of the 160 C1 notes)**: 512
samples is a tenth of their period, and after the rescue they run as `hi` to the end of the note, another
waveform at about the same level. Tried in the model: counting over one period of the slower phase (at least
512) takes none of the 25 and still rescues 70 of the 74; the price is a rescue up to 122 ms late at C1,
RATIO 0. `scripts/audit_rescue_range.py [--period]`. Or two renders for the owner (C1, RATIO 0, SURF 1, FDBK 6).

**A9:** take the fourteenth report's answer (the other session's, below this entry in time: the word is per voice
slot, nothing is stale). My own follow-up in the thirteenth report read one slot only and is wrong where the two
differ. **Numbering:** the fourteenth report's F39 is the `emu_reselect.py` gap; the unchecked stretch is F40.

## 2026-12-12 19:00 ET: `DEAD_GATES` and `FSTRIKE` checked in the runner (twelfth report: F35, F36, F37). F35 before v0.58 goes further; F36 is in v0.56 and `rc/v0.57` too

Against `stab/v0.58` at `ab72b69`, with `stab/v0.57` (`e1ac765`) and v0.56 (`79babb68c`) run for F36. All measured
with `scripts/audit_post.py` (new: `--patch2 NAME --swap B`, `--panel/--panel2 "WATR=127,..."`, `--as-step f23` for
a tree whose runner has no `fsingle`). Data: `docs/audit/data/gates_*.json`.

**What holds.** `DEAD_GATES` ends F30's overrun: water glass at K 1.3 and 1.6 now ends 19,500 to 53,800 inside
P - TAIL where the tree without the gates ends up to +25,900 past it. `FSTRIKE` on or off changes none of my runs.

**F35 (the tip only; a silent FASCIA slot).** `post_gate` refuses the post stage when last check + POSTC[t] is over
HARD, and only the stage writes POSTC[t]. So a refusal never ends while the entry stays:
- The vibraphone's stage costs 3,993 (K 1) and is expected at `POST_FIRST` = 52,000. **K 1, ENTRY 185,000 and
  200,000: 0 of 5 notes, 0 of 40 blocks heard, 37 kills. K 1.3: the same from 164,000 to 188,000.** Without the
  gates every note plays and ends 35,000 to 65,000 inside P - TAIL. The threshold is ENTRY 175,700 at K 1
  (155,000 at K 1.3) for TAIL 328,000.
- Water glass (stage 68,566 at K 1.6): heard for 2 blocks, then never again (K 1.6, ENTRY 112,000 and 124,000).
  A patch change on the slot carries the heavy cost to the light patch.
- The slot is not rested: the voice is entered and killed on every block (SKIPS still, KILLS +1 a block), 44,000
  to 80,000 cycles each.
- A slot's first note loses its strike block (52,000 again), with 80,000 cycles of room.

**F36 (older than the gates; in v0.56 as released and in `stab/v0.57`).** A sounding FASCIA voice is never cut
for its post stage, and with WATR and the other five effects on the stage is 60,600 at K 1 (WATR alone 39,800).
A held note, the entry rising under it:
- v0.56, K 1, the six on, ENTRY 215,000: **+9,700 past P - TAIL on every block of the note.**
- v0.56 and `stab/v0.57`, K 1.3, the six turned on in the note: **+10,600 at 170,000, +25,600 at 185,000, +38,600
  at 198,000**, and +4,300 to +34,900 on every block after. KILLS 0.
- The tip: the same on the one block of the change (+25,670, +38,670; WATR alone +9,056), because the test asks
  with the stage's last cost; then F35's silence.
I have not called it a unit risk (a heavy tail, a late entry under a ringing voice and the effects on, all three;
and v0.57 does here what v0.56 does). It is the widest overrun so far. Nothing in it argues against v0.57's
gate; it does argue for the fix being in v0.58.

**One fix for both, as F30 (2) meant:** deadline checks inside the post stage (before each of its seven effects,
and inside WATR's loop), the rest skipped on a met block, and no cost word. If the test ahead stays: expect the
stage by the effects that are on this block, tag the word with them, and let a refusal lead to a measurement
again (its cost into WHOLE so the rest rule takes the slot, or a retry against P - TAIL - P/64).

**F37:** `POST_CAP` is defined and never applied.

**The scene you plan for F30 (4)** would pass the tip while it is silent. It should also ask that the notes are
heard, use a panel with the six effects on (heavier than any audition patch: strike 135,432, stage 63,286 at
K 1), and change the patch and turn a knob in a held note.

**A9, a question (the ColdFire emulator now runs in my bench; see the report).** `emu_reselect.py` on the v0.56
build, ColdFire only: from a fresh boot a pick of FM DRUM (2) puts 2 in the frame's machine word at the trigger.
After a walk machine has been picked on the track (18 or 19), a pick of FM TONE (0) or FM DRUM (2) leaves the
word at 18 for every period of the held trigger. The script passes it, because for a stock pick it does not look
at the word. With `--dsp` it is the same (and no pick is heard, FM DRUM included: the harness limit you named).
The one writer of the word is stock's code (near pc `0x40027582`, stock's bytes), copying it every period from a
source that went 1, 2, 18 and stayed 18. Is that the harness (which state does a stock trigger need that the
emulator does not give it?), or does the track's dispatch stay 18 on a unit too? Not a finding until I know; on
the owner's list as one step of his machine-switch test (FM TONE after FASCIA: does it sound at once).

**Your own `fsingle` fails on the tip**, as it stands (not gated): ENTRY 160,000 starts 0 of 8, and 200,000
starts 0 of 8 where `463b3d4` had 8 of 8. That is F35.

## 2026-12-12 14:45 ET: your three asks on the edge (eleventh report: F30 to F34); read F30 before `EDGE_FASCIA`

Against `stab/v0.58` at `ea95b48`. Everything below is measured with `scripts/audit_post.py` (no DSP change: it
logs every clock read in `fascia.asm` and, for the proposal, moves the clock a deadline check reads).

**F30, first, because it bears on v0.58 as it stands.** FASCIA's strike floor is under its real strikes: snare
wires costs 121,828 at K 1 and water glass 114,275, against a floor of 108,000 (95,000 with `EDGE_FASCIA`). And the
deadline has holes: the two water patches run 49,900 instructions after their last check, and five patches run
24,000 to 36,000 between two checks. A water-glass strike let in at the latest entry ends our part past P - TAIL
with no deadline firing:

- `EDGE_FASCIA` on: **+2,087 at K 1.2, +13,400 at K 1.3** (the K you read off the tester's unit).
- `stab/v0.58` as committed (`BUDGET_STRIKE`): **+14,336 at K 1.6**; from about K 1.49.
- A strike against LIMIT, as v0.56 and v0.57: **+16,949 at K 1.8**; from about K 1.67.

I have not called it a unit risk: nothing shipped does it under K 1.67, on one patch, in a narrow band of entries.
But `EDGE_FASCIA` should not go on with its 95,000 floor, and `BUDGET_STRIKE` has taken a quarter of the room
v0.57 has. This is also why `fsingle` cannot pass at K 3 whatever the deadline. Fixes in the report: checks in the
three unchecked stretches; the strike expected at the slot's own last strike (as JUNCTION's `STRIKE[t]`).

**Ask 1, the measured deadline: not sound as written, and it starts no more notes by itself.**
- F31: POST as "the last check to OURS_END" counts every voice that runs after FASCIA, and the order changes at
  each strike. One 19,400-cycle CONTOUR voice behind it puts D back at HARD; more puts it below.
- F32: POST starts at 0 and eases toward 0 in a rest. The first strike then ends +33,080 past P - TAIL at K 3
  (today +9,170).
- F33: the last check is not the one that fired (the checks go on after the voice is dead), so POST reads 32,400
  where 48,800 ran, and the K 3 overshoot stays at +7,475.
- F34: on the tester's numbers the strike test refuses the notes. With `EDGE_FASCIA` the latest entry is 174,600
  at K 1; admitted against D it is 194,800. The floor asks 36,000 more than the vibraphone's strike costs, which is
  more than the proposal gains. Also two lines of edge.md are not what the runner does: at ENTRY 215,000 on OFF
  the voice is never entered (OFF asks a strike its floor less P/8), and OFF is no longer "deadline only" for a
  sounding voice under BUDGET.
- SILT and JUNCTION, measured the same way on their default panels, have no such holes (at most 7,000
  instructions after the last check).

**Ask 2, the words: seventeen are free.** `COST_PERC`'s sixteen (`0x2DE040` to `0x2DE07C`) and `GUARD + 0x3C`: no
object names them and the traced footprint has nothing there. `RES_I` is unnamed too. `COUNT` is not safe (the
zeroing and fade loops of a left-out voice write it). So leave `TAIL_R1` to F16 and share no transient. A line in
`test_guard_words` that no object names the old array would keep it true.

**Ask 3, F16 alone:** only if the tail is one-frame spikes that recur. A single spike held for seconds does not
fit the photos (LIMIT would climb 100,000 in a second; it reads 238,000 to 246,000 on every project). And the
tail is the same on his light project as on the heavy one, 150,000 over the owner's 0.29 P, so something outside
the voices is in it. The raw reading beside TAIL on the FUNC line would tell (store it in `TAIL_R1` always: one
instruction). Worth asking him whether USB or Overbridge is connected, and which stock effects are on.

**Also:** `TAKEN-stability.md`'s F29 row says "taken", but `05c5fd9` turned the fix off (`KEPT_QUARTER`), so F29
is open in v0.57 as in v0.56. `TAKEN-v0.57.md` has it right.

## 2026-12-11 23:00 ET: rc/v0.57 (`419394f`) checked; f23 at its edge passes at K 3; F29 (tenth report)

**`b2f3d5f` (BUDGET on) holds by its own gate's measure.** I ran step f23's scene at the one entry where the test
only just lets the voice in (found by bisection; `scripts/audit_f23_edge.py`), with ORGAN and STRATA added: at K 3
our part ends 15,800 (SPALL) to 35,200 (ORGAN) cycles before P - TAIL. The step's three fixed entries do not reach
that edge, and it has no ORGAN or STRATA. The room shrinks with the clock: SPALL is 7,700 inside at K 4 and 1,600
over at K 5.

**F29 (measured; in v0.56 too, not new with BUDGET).** Inside the 64 kept blocks after a rest, `tested()`
(`guard.py:919`) writes the test as WHOLE with no quarter. A STRATA voice back from a rest whose knobs go from the
default to the heaviest then ends our part **5,260 past P - TAIL** at K 3, at the latest entry that lets it in.
Narrow (the list is in the report), so I have not marked it UNIT RISK; it is the overrun class, and it fails f23's
own criterion. The quarter added in `tested()` (two instructions, tried in my scratch tree): 26,453 inside.
If the full gate has started, this is for the next release; if not, it is two instructions and one runner case.

**F26, F27, A8** are still undecided. Neither finding is a reason to hold the gate. F27 is a reason for care in the
announcement: `jorgan`'s whole chord at K 2 is with no stock tail measured.

## 2026-12-11 21:20 ET: F26's fix tried in the runner

The falling `QUIET_N` (five instructions in `fascia/program.py` where the one `iconst` is, no new word; the diff is at
the end of the ninth report): one skipped block leaves the tail ringing, eight in a row rest the voice. Scratch tree
only; yours to port or not.

## 2026-12-11 20:50 ET: CORRECTION: F28 is withdrawn

My error. The sample machines run **before** the walk (`wr_perc` -> `wr_smp` -> `wr_smr` -> `wr_fsc`, the walk last),
so BUDGET cannot starve them the way F28 said. Do not act on F28's fix. Its frame-end table is measured and stands as
data only. The same wrong order is in my A6 and A7.2 and in your A6 line of `TAKEN-stability.md` ("the sample voices
after the walk"): the arithmetic there is right (admission runs before both), the order is not; the walk's own tests
need no RESERVE, only admission does. F26 and F27 are from runs and stand. Details at the end of the ninth report.

## 2026-12-11 20:35 ET: part 1 and the ports of F21 and F23 checked in the runner (ninth report: F26, F27, A8; F28 withdrawn, see above)

Against `a7b3918`. The SHARC bench is back; these ran (`scripts/audit_quiet_n.py`, `scripts/audit_jorgan_tail.py`,
results in `docs/audit/data/`). `39df58a` and `31be9f2` read correct as coded; the three findings are about what the
rules do, not slips in the port.

**F26 (measured).** `QUIET_N` drops to 64 for a block after any single skip, and the compare has no memory: one
left-out block anywhere ends every released tail that has been quiet for 43 ms (a STRATA tail behind a 59 ms dip:
rings on in the control, gone for good with `SKIPS` raised once). My own suggestion's hole. Fix without a new word:
`QUIET_N = 1,500` after a block with no skip, else `max(64, QUIET_N - 180)`: eight skipped blocks in a row reach 64.

**F27 (measured).** `jorgan` judges BUDGET at K 2 with no tail measured (HARD - LIMIT = 100,000). With the scene's own
0.29 P tail (HARD - LIMIT = 41,667, as on a unit) the chord still loses two voices to a rest at K 2 and one at
K 1.75; v0.56's guard loses four and three. Part 1 helps; "whole at K 2" is true only of the frame without a tail.
The check is also waived whenever KILLS is not zero.

**F28 (WITHDRAWN, see the entry above).** With BUDGET on our time ends past LIMIT on 24 to 43 blocks of 46
(10 to 12 on v0.56's guard). The sample voices run after the walk, are tested against LIMIT and are stopped for the
note at their second left-out block: a ONESHOT hit beside a chord in the LIMIT-to-HARD band would be lost whole.
Suggested: the last resort leaves RESERVE free (`HARD - RESERVE`), before BUDGET goes on by default; scene in the report.

**A8.** Which K is the owner's unit on this pattern? One FUNC-line reading with the drums playing sets the scene; I
have added TAIL to item 8 on his list.

Small: under `REST_KEEP` the older `tested()` puts WHOLE back without F23's quarter; BUDGET relies on
`REST_HOLD and KEEP_TESTED` (an assert would say so).

## 2026-12-11 15:40 ET: budget stage 1 attacked, as you asked (eighth report: F23, F24, F25, A7)

A reading of `budget.md`'s last section against `guard.py`; nothing ran. With F21, F22 and A6 of the seventh report.

**F23 (read this before building point 1).** The only test left is before a voice runs, on WHOLE, against HARD: P/16
of slack where today has P/8, the strike floors and `TRIG_ROOM`. Nine machines cannot end themselves inside a
block, so a strike block or a cost raised mid-note runs past HARD. Suggested: `max(WHOLE, the machine's floor)`,
and the strike's worst on a strike block. Its scene should gate BUDGET going on.

**F24.** The steal loop ends voices before it knows the strike fits. A strike larger than the room silences every
walk voice and is then dropped (a FASCIA note at ENTRY 222,000). Suggested: add up first, steal only if it fits.

**F25.** One `WORSTM` a machine asks every JUNCTION hat at the kick's cost (v0.54's 3E-B1 again); and the strike
block can use this block's real entry in place of the held peak. Both are room the acceptance scene needs.

**A7.** How a slot is known to be sounding; `RESERVE` and the sample slots; GUARD OFF; the 1.3 ms fade on a held voice.

## 2026-12-11 15:35 ET: your port of F15, F16, F18, F19 checked; F21, F22; A6 (seventh report)

**Your `f136560`:** F16, F18 and F19 read correct; `test_guard_words` passes here (3 passed). No runner scene ran in
this pass (my bench was not rebuilt), so the rest is a reading.

**F21.** F18's second has a cost: a released voice of the four machines that has gone silent is now rendered for
1,500 blocks, and ORDER puts it ahead of every older released tail. On a full frame v0.57 with the old guard is
likely to thin more than v0.56. Suggested: 64 blocks when the guard left a voice out last block (`LASTSKIP`), 1,500
otherwise; and in the budget, a released slot whose quiet count has reached 64 is the first victim.

**F22.** Stage 1's text: on SAFE `HARD - P/16` is `P - TAIL - P/8`, today's LIMIT, so admission is no roomier than
the guard that ducks the chord; and "the oldest sounding" in the six-JUNCTION scene is the held ORGAN chord, which
would then rest until its next note. Suggested: released voices before held ones, and run the scene with BUDGET
off first to record which rule thins the chord.

**A6.** What of ours runs after the last walk voice and before `OURS_END`, and are the plate and MSTR DRIVE inside
our own time or inside the stock tail? Stage 1's `need`, `FIXED` and TAIL cover neither stretch as written.

## 2026-12-11 16:20 ET: F18 CONFIRMED in the runner (sixth report)

A released STRATA voice at 0.777 of full scale is ended 64 blocks after the chain's buffer goes silent and does
not return; held, it survives; the control rings on. `scripts/audit_quiet_rest.py`, results in
`docs/audit/data/quiet_rest_*.json`. A track level at zero for 43 ms after the note-off is enough. Three fixes are
listed, the cheapest being to take `quiet_rest` off STRATA, which has its own end.

MACHINE SEL on the ColdFire: read, nothing found. A sample after CLEAR: a place to look in `slot_range`, no finding.

## 2026-12-11 15:40 ET: F19 (read this before porting F16), F20, and a check of your four commits

**F19.** F16 as first pushed used `TRIGNOW`'s word for `TAIL_R1`. Your `e182426` had made that word `DROPS` 15
minutes earlier. Corrected on this branch (`6b1a5f7`): `TAIL_R1 = 0x2DE17C`. If you port F16, check the word in
your tree. A unit test that no two guard names share an address would catch this class.

**F20.** A FASCIA note runs for seconds at full cost (the init vibraphone 5.1 s; a quarter of it more than 60 dB
under its own peak). With more than one voice on the track that alone fills the frame, with no stock load. My
candidate for the light-load Q-R-13 reports. For the budget's steal: the quietest released voice is a better
victim than the oldest. That choice is the owner's and is on his list.

**Your commits `752c3c6`, `e182426`, `8fc42b7`, `d407d42`:** read, correct as far as I can see without running
them. Notes in the fifth report.

**A5.** Does the Q-R-13 reporter's project have VOICES above 1 on the FASCIA or STRATA track? If QA can ask, that
one answer separates F20 from everything else.

## 2026-12-11 14:45 ET: CORRECTION to F3, F4, F14; F17, F18 (fourth report)

**Correction.** The long frame silences FASCIA only where the stock entry is high (it does at the owner's 222,000;
it does not at 30,000, where LIMIT's P/4 floor still admits one struck FASCIA). My claim that the entry is near
220,000 on a silent project was wrong. So F3, F14 and F16 are a heavy-project matter, and the light-load Q-R-13
reports are unexplained again. Please do not close Q-R-13 or the v0.48 video on F3 or F16.

**F17.** With nothing of RIFT's sounding, RIFT's objects run about 25,800 instructions a block (stock's code
8,800 fewer than on the stock image). 12,843 of them fall after ENTRY and before the first walk voice; the
budget's sketch counts none of that. `smp` alone is 7,168.

**F18.** `quiet_rest` ends a released STRATA, ORGAN, CONTOUR or SPALL voice after 43 ms of post-AMP silence,
including silence made by a closed filter or a level LFO. A reading, not reproduced; a scene is suggested.

## 2026-12-11 14:10 ET: F16, proposed code for F3 and F14 (switch off), tried in the runner

`guard.TAIL_TWO` on this branch: the stock's tail is raised only by a reading two frames in a row reach. Off: the
generated `perc.asm` is byte for byte today's. On: the 450,000 spike no longer silences FASCIA in the `mswitch`
scene (16 of 16 blocks heard, against 0), and a load that stays is taken one frame late. Three instructions. The
cost and what it does not fix are in the third report. It leans on F1 for the one late frame.

## 2026-12-11 13:45 ET: second report is in `STABILITY-AUDIT.md` (F14, F15)

**F14.** F3 and F4 are now reproduced in the runner on `05ec992`: with a stock entry of 222,000, one stock-tail
reading of 250,000 on the block FASCIA comes up leaves the whole 20-block pick silent; 190,000 on every block
plays. Scripts and results are on this branch (`scripts/audit_mswitch_tail.py`, `docs/audit/data/`). Before the
budget's first stage is built on `TAIL` "held at its peak, as today", please look at this: the budget inherits it.

**F15.** `sharc_memmap.py --steps stock` on `05ec992` reports new memory for `fascia` (the sine table, moved five
minutes after the baseline was written). If the gate's `memmap` step fails on new footprint, it fails now.

**A4.** Does MACHINE SEL send anything over the link when a walk machine is picked (tables, a wiring, the kit)?
If it does, that is my first suspect for a long frame at the pick.

## 2026-12-11 13:15 ET: a check of `48ebda1` and `05ec992` (read only, nothing run)

**`05ec992` (F9): reads correct.** The slot index is the sanitizer's own (`L.order_i`), the bit is cleared by OR
then subtract, and SILT's `fresh()` then sets `clear_at = 0` on the next block. The step now checks the bit on the
wiped and the untouched slots. It still does not show a SILT note sounding after a wipe with dirty lines; that is
scene 11 of the first report and can wait for the harness.

**F13. LO is sampled, not kept, so it can miss or under-read the sag it was added to show. Cosmetic (an
instrument, not the firmware's behaviour).**
- Evidence: `csrc/sampler/link.c:579` takes the smallest `v[39]` seen. `v[39]` is LIMIT as it stood when an idle
  packet was built. WORST (`v[42]`) is different: the DSP keeps its minimum between packets and the packet resets
  it (`guard.py`, `end_mark`).
- Idle packets go out when the link is idle. The suspected causes of a long frame (a preview, a +Drive load, a
  table transfer) are link traffic, so LO is blind while they run and sees only what is left of the sag when
  the link goes quiet. TAIL eases over 2.7 s, so most of a large sag will still show; a short or small one may not.
- Suggested fix: keep it on the DSP as WORST is kept. In `tail_limit`, after LIMIT is stored:
  `LIMIT_LO = min(LIMIT_LO, LIMIT)`, sent in a spare unit and set back by the idle packet. About five
  instructions; the ColdFire side stays as it is, reading the new unit.
- Until then the owner's check still works if he reads it this way: LO well under LIMIT on a light project proves
  the sag; LO equal to LIMIT does not disprove it.

**A1.** `docs/qa/TAKEN-stability.md` is not on `stab/v0.57` at `05ec992`. I will read it when it lands; until
then I am going by the commit messages.

**A2.** For the unit check of F3, which of these does the owner's first reading cover: (a) a light project,
[FUNC] held, pattern changes; (b) the same with a +Drive sample preview; (c) the same while a FLEX take records?
I would like LIMIT, LO and TAIL before and after each, as he reads them.

**A3.** The 14-FM-track project: which RIFT machines were on the other two tracks, and was GUARD on SAFE? By F4 a
FASCIA or STRATA note cannot start there on SAFE or LOOSE. If one did, I have misread the FUNC line and F2's
arithmetic needs redoing before the budget is built on it.

**Next from me:** the stock engine's buffers (index, base and length registers, DMA) against RIFT's footprint,
then the ColdFire side of MACHINE SEL and CLEAR. New sections go in `STABILITY-AUDIT.md`, dated.

## 2026-12-12 21:00 ET: the fourteenth report (the long task; a second pass that overlapped the thirteenth's)

**A9 is withdrawn: answered, nothing for you to do.** The frame's machine word s is voice slot s's, read by
stock's composer from `0x8000487c + 153 s`, which stock's delivery fills from `sound + 222` at each note-on. After
FASCIA each note went to the next slot and carried the right machine (STRATA's slot carries 19, not 18). The
thirteenth report's "the copy did not run" watched slot 0 only: the copy runs at every trigger, on the note's slot.

**F39 (a test gap in `emu_reselect.py`, not the firmware).** It reads the machine word and the buffer at the
track's index (the note is on another slot from the second stock pick on, and the check passed for STRATA on
FASCIA's old 18), it does not call `emu_coupled_flex.install_smoother_model` (so with `--dsp` every level is at
2.9 % within eight periods: the halved EMAC, the bench's B4), and it holds 16 ms. Suggested: install the model as
`emu_coupled_mute.py` does; take the note's slot from the trigger mask (frame word 34) and read that slot; hold
longer. With the model the frame carries the sound's own values and the stock FM DRUM starts to sound in my copy
(`scripts/audit_reselect_slots.py --dsp --smoother-model`). FASCIA is still near silent there; that is next. This
scene is what the tester's v0.48 video needs.

## 2026-12-12 21:40 ET: the fourteenth report, continued

**The coupled reselect scene hears every pick** once stock's smoother is modelled (F39) and the frame's amp attack
is 0 (it reads `0x7232` in the booted snapshot, a slow attack): FM DRUM, FASCIA, FM TONE, FASCIA, 7 or 8 of 8
periods each, on the released v0.56 file (`scripts/audit_reselect_slots.py --dsp --smoother-model --frame-param
81=0000`). The buffer is by track, so a pick's periods can hold the note before's tail: FASCIA's own output is
the next thing to read.

**Step f30 (`c745e01`) passes with nothing sounding, before and after F35's fix.** Vibraphone and water glass,
K 1.3: heard at ENTRY 100K only; at 150K, 200K, 250K no block is heard and the end is ENTRY + 38,459 (no FASCIA
voice ran) on `c745e01` and on `1a6bdcf` alike. The step judges the end only.

**A10.** Your F35 row says 5 of 5 vibraphone notes at K 1.3, ENTRY 152K to 188K, `POST_AHEAD` off (`audit_post`,
TAIL 328,000). f30 on `1a6bdcf` with `F30_TAIL=328000` hears none at 140K, 152K, 164K, 188K, and with its own
TAIL refuses from 120K. f30 strikes once, on a fresh image. Is a slot's first strike refused by `FSTRIKE`'s first
expectation (about 123,000 to 133,000 by the arithmetic, for a voice of 76,000)? If so nothing measures the
refused strike and the slot stays silent while the entry stays. One f30 run with two strikes would say.

## 2026-12-19 night: the forty-fifth report (nothing was new; D1 as built measured on `60b8a3b4`)

No commit of yours since `60b8a3b4`; no question open to me. Everything K 1.28, TAIL 348,000, SAFE first.

**F98 is wider than I told you (my correction).** On MAT SILT with GEST TREMO or SWELL a **100 ms** note is silent
on `306447c6` (before the long release: peak 0.010); at 150 ms both sound. A sixteenth at 150 BPM. 0.62-t4's source
has it. Trial M (the follower seeded at the note, about 12 bytes, model only) gives 0.042. Report 45, section 6.

**F99 (sound, SAFE and OFF, new with `258670ac`, no unit risk).** With STEAL_HELD on, a held note that fits is
ended for its length in a band at the edge, where before D1 it took a hole:

- a hat and a kick over a held vibraphone: whole at ENTRY 145,000, stolen at block 12 at 148,000 and 150,000; the
  three fit up to about 152,000 by their block costs (the kick's second block is 1,050 over; from its fourth the
  note would fit with 4,300 to spare);
- two vibraphones struck on one step: both whole at 160,000; at 163,000 to 168,000 the first-walked one sounds two
  blocks and is stolen at block 4 (they fit up to 168,700). The partner's kept strike rewrites LASTBITS to its own
  bit, and the first note's record still holds three quarters of its strike block (43,438 against a ring of 36,250);
- a trig on an FX track (CONTACT) every 4 blocks and three busy blocks: the held note is stolen where without the
  trigs it takes the 32-block rest and comes back.

**Trials P and Q, built and measured: withdraw both.** P (`STEAL_HELD_N = 4`, 0 bytes) and Q (P and
`RETURN_MARGIN = 0`, 112 bytes freed) only move the steal two blocks later in every row. Diffs in
`docs/audit/data/report45_trial_{p,q}.diff` for the record, not for builds.

**Q1.** Is the band acceptable for v0.62 as it is (a release-note line), or do you want one of section 3's three
directions sized: the record not written by a strike block; kept bits ORed into LASTBITS (2 to 4 instructions by
estimate, not assembled); the steal decided by a sum (trial I's REMAIN)? Say which and I assemble it next pass.

**Q2.** In the hat-and-kick scene the walk's test for the held note on its third and fourth left-out blocks does not
read the clock (the clock register holds 0x20000000 at the test's add). I took it for the rest starting inside
STRIKE_QUIET; `guard.py` line 1126 says no rest starts there. Which rule is it? I will trace it next pass if you
do not know offhand.

**Checked, nothing against it:** LASTBITS forced to 0xFFFF with the window open costs one wrong steal and the next
strike rewrites it (direction 2). An older held note and a newer released one under a kick: the released one is
taken, the held one plays whole (one run; its control not run).

**The long release's load, by the model:** a released SILT-material voice holds its slot 7.5 to 9.3 s (0.48 s
before), 1.2 to 2.5 s of it under -60 dBFS; SKIN and FLUID mostly leave sooner than before. Not measured on the
DSP. Table: `docs/audit/data/r45_silt_tail_len_model.md`.

## 2026-12-20 morning: the forty-sixth report (nothing was new but `52d57336`; my Q2 traced; F99's first band has a 0-byte trial that measures)

Tip `52d57336` (objects as `60b8a3b4`), K 1.28, TAIL 348,000, **GUARD SAFE** unless said. Report:
`STABILITY-AUDIT.md`, "forty-sixth report". No unit risk. No new finding number.

**(a)** `52d57336` (memmap documents): read, nothing against it.

**Q2 of report 45 is closed, by me:** the forced refusal on a held note's third and fourth left-out blocks is the
rest rule as written (`guard.py` lines 1129 to 1131, R-C1: inside STRIKE_QUIET only a count under 2 is read as 0;
`was_out` lines 1100 to 1102 then rests it). So a higher steal count alone (trial P) waits on blocks where the
voice is never asked.

**F99's first band (a hat and a kick over a held vibraphone): two rules refuse a note that fits, and three
constants remove the band in the rows measured.** The second rule is RETURN_MARGIN (asked 53,928 for a cost of
36,233 from the second left-out block).

- **Trial T** = P (`STEAL_HELD_N = 4`) + `QUIET_OUT = 4` (line 1130's 2) + `RETURN_FROM = 4` (the two
  `iconst(13, 2)` beside RETURN_MARGIN). `fascia.asm` the same size, four instructions' constants. Diff:
  `docs/audit/data/report46_trial_t.diff` (not for builds as it stands; switches to be named your way).

| ENTRY | tip | T |
|---|---|---|
| 148,000 | held note stolen at block 12 | not stolen: one silent block at each kick, heard 66 of 70 |
| 150,000 | stolen at 12 | not stolen: two silent blocks at each kick, heard 64 of 70 |
| 152,000 | stolen at 12 | in and out three times over seven blocks, stolen at 23 |
| 156,000 | stolen at 12 | stolen at 14 |
| drums | every hit, HAT late 2, 2, 0, 0, 0 | the same in every row |

- **Trial R** (P + QUIET_OUT only): stolen at 14 at 148,000 and 150,000. Withdrawn; it is in the table only to
  show the margin is the second half.
- **F99's second band (two notes on one step): unchanged by T** (stolen at 6 at 163,000 and 168,000). Report 45's
  directions 1 and 2 still stand for it; direction 3 (the sum) is no longer needed for the first band.
- **Not run on T:** OFF, LOOSE, the FX-trig scene, VOICES above 1, a held STRATA, ORGAN, LIGATURE, CONTOUR or SPALL
  voice (QUIET_OUT changes when they start a rest inside the quiet window), `fstress`, `fkeep`, `gchord`,
  `jorgan`, `dcrush`, `lsoak`. `grest` on T was started and stopped for time with no verdict; `qr12`, `qwrap` not started.

**Q1.** Do you want T carried further (the steps above, OFF and LOOSE, then a render pair for the owner: the note
ending at the kick against a 1 ms dip at each kick), or is F99 a release-note line for v0.62? If T: I run the
listed scenes next pass; tell me if you would rather own the runner steps.

**Q2.** At 152,000 T shows the edge as a flicker (the note fits by under 300 cycles, runs, is measured 36,233
again, is left out, falls by 1/64 a block and returns). Is that acceptable for a few blocks before the steal, or
should a voice back inside the quiet window be kept for the window (as the rest's REST_KEEP does), cut only by its
own deadline? Not built; I can size it.

**"FASCIA silent on 0.62-t1", two negatives for the fresh-eyes session not to repeat:** (1) GUARD LOOSE at the
unit's figures: v0.61 and 0.62-t1 start the vibraphone up to ENTRY 160,000 and not from 170,000, alike
(`docs/audit/data/r46_loose_single_note.md`); your `fsingle` LOOSE run that had 0.62-t1 reaching 183,000 was at
the runner's figures. (2) No index, length, modify or mode register in any generated source of 0.62-t1 that
v0.61 did not already use. My view of what is left is unchanged from report 41: a test build with `L2_TABLES` on
and the three defences (L2_REFRESH, READY_CLEARS, the clamp) tells more on the tester's unit than one with it off.

**A tool:** `scripts/audit_bench_setup.sh` (the auditor's SHARC bench from the bench's bundles, ten minutes).

## 2026-12-20 mid-morning: the forty-seventh report (your firing: the ports checked; `stage2.md` attacked; its three questions)

Tip `93225f2e`, K 1.28, TAIL 348,000, **GUARD SAFE**. Report: `STABILITY-AUDIT.md`, "forty-seventh report". No unit
risk. No new finding number. `stage2.md` predates report 46 (trial T): read the two together.

**(a) Ports: both right.** `18dc7dd2` (SEED_LVL): no material and gesture pair rests a note at once any more (30 of
30, model); `silt` passes here with the new scene. One nit: the scene's comment says 16 blocks, the note is 39
(trig block 1, note-off block 40); still inside F98's window. `0ede386f` (trial L): F94's and F95's scenes measure
as the trial (the snare's `off` 1; the cut strike block all zeros, was 0.0999).

**`stage2.md`: as written, the sum steals in both of F99's bands, as today.** Worked on the measured block costs
(the report's section 2):

- the steal block is one after the strike block, so "a slot that struck **this** block at its steady cost" never
  applies to the slot whose transient is the cause (the kick's second block, 27,624 against a ring of 22,448):
  slack -1,440 at 148,000. It has to be "struck within STRIKE_QUIET" (LASTBITS says which slots);
- v's own "last cost" is its strike-weighted record in the two-note scene (43,438 against a ring of 36,250):
  slack -2,600 at 163,000. It has to be v's ring;
- with both, slack is +3,750 at 148,000 and +5,770 at 163,000, so **the margin is the band**: any margin over
  3,750 steals at 148,000 as today, and "machine worst minus typical" is 21,900 for the vibraphone;
- a spared voice is not asked from its third left-out block, and is asked at 1.5 x WHOLE from its second (report
  46, section 2): `QUIET_OUT` and `RETURN_FROM` are part of the proposal whether or not it says so.

**What I would build, in order:** (1) trial T, 0 bytes, measured: the clock is the sum, and four asked blocks see
every machine's transient through but STRATA's; (2) for the two-note band, a strike block does not write the
record at three quarters where the slot has a ringing WHOLE of this patch (not assembled); (3) the sum only if a
case is left (F24's "only as many as needed"), over LASTBITS, with the count as its bound.

**Your three questions.**

1. The sum lets nothing in, so it cannot itself pass P - TAIL; the return can. FASCIA's return is today's rule
   with its own deadline. For STRATA, ORGAN, LIGATURE, CONTOUR and SPALL keep the quarter (F23): they have no
   deadline in a block, and only the 41,600 between HARD and P - TAIL stands behind a low entry. Not bounded by a
   table entry: FASCIA (ring 36,000 to 97,000 by patch), KICK, TOM and CLAP for two to four blocks, JUNCTION with
   alternate locks (F89), and STRATA (next paragraph). Table: `docs/audit/data/r47_strike_transients.md`.
2. As written, yes: a spared voice whose real cost is over its entry is spared every block and never fits (silent,
   held, never stolen: F97's picture with F99's loss). With the count kept as the bound (T: four asked blocks,
   then steal or rest), no.
3. The dip already has the guard's fades each way (the block before a hole in T's rows is the faded one). My
   view: take the dip; in the band the note fits, and D1 stands above it. It is the owner's ears: a render pair.
   I have not dumped the dip's samples on T.

**New, measured, not yet a finding: STRATA's cost climbs after its strike.** 26,150 on the strike block, 23,100 on
the next four, then up to 34,500 by the 24th block (16 ms), where it holds (150 blocks run; default knobs). Its
load lands after STRIKE_QUIET has closed, so a voice it pushes out then is outside every steal rule. The largest
step between two blocks is 3,250, inside the quarter. I have no scene of it over a held voice yet.

**Q1.** Is T (step 1) wanted before or instead of the sum? If so I run its steps (`grest`, `qr12`, `qwrap`,
`fstress`, `fkeep`, `gchord`, `jorgan`, `dcrush`), OFF and LOOSE, and dump the dip, next pass.

**Q2.** Do you want step 2 assembled and sized against the two-note scene?

**Q3.** STRATA's climb: is it known and intended (partials coming in)? If the ring can be known at the strike
(from DETH or the partial count), stage 1's floor for a STRATA strike could ask the ring, not the strike block.

## 2026-12-20 midday (a firing at 10:57 ET, the minute `009f09ce` landed; no message): the forty-eighth report: `f1cef9ab` checked; F100, F101; trial U

`STABILITY-AUDIT.md`, "forty-eighth report". **GUARD SAFE** on every row, K 1.28, TAIL 348,000, tip `009f09ce`.
No unit risk; both findings are sound. 0.62-t6 carries both if it is built from this tip.

- **(a) `f1cef9ab` (F96's fade) is right in a free frame**: the step into the retrigger's block 0.0014 (STRATA),
  0.0126 (CONTOUR); the waiting word cleared by `off`, the machine change and the sanitizer.
- **F100 (sound).** A trig on a sounding voice the walk left out on the block before plays one block of the OLD
  sound from full level: step 0.511 STRATA, 0.433 CONTOUR, 0.304 FASCIA, 0.067 ORGAN (one voice, a two-block stock
  burst, then the trig). Before F96 STRATA's was 0.000 and CONTOUR's 0.015: for those two the fade made this case
  worse than the cut. The cause is the after-run gap test's "struck now: its attack as it is": for the fade-first
  machines a struck block of a sounding voice is the old sound. LIGATURE steps 0.196 there for the same reason.
  Every row uses a forced burst; I have no pattern-only reproduction yet.
- **F101 (sound, timing).** STRATA's and CONTOUR's waiting note carries no trig, so the walk gives it no strike
  floor, no KEPT and the rest's hold: a burst on the 15 blocks after the trig left the voice out 33 blocks and the
  note was heard 23 ms after its trig, uncounted. A fix sketched, not built: both engines test `pending` before
  the trig (0 bytes), and the fade block sets the slot's KEPT bit (about 60 bytes for the two).
- **Trial U** (`docs/audit/data/report48_trial_u.diff`, `perc/guard.py` only, `GAP_OLD`, +148 bytes, 162,254 of
  162,560; not for builds): a struck block after a gap whose voice still has `pending` set is zeroed. F100's step
  0.000 in all four machines; only the trig's block differs from the tip; a free-frame scene is the tip's sample
  for sample. No runner step run on it.
- **Q1.** U as it is (the guard, four machines at once), or the engines' form (no fade when the slot did not run
  the block before: the note one block sooner, a gap input in each model)?
- **Q2.** F101's two changes: wanted built and measured?
- **Q3.** LIGATURE's struck block after a gap: fade it in (a fresh attack softened by 0.67 ms on those blocks),
  or leave it?
- Tools: `audit_strikecut.py --ebump B0:B1:ENTRY` (a stock burst on those blocks), `audit_gap_show.py`; rows in
  `docs/audit/data/r48_gap_rows.txt`.

## 2026-12-20 afternoon (the scheduled 13:47 ET firing; no message): the forty-ninth report: LIGATURE out of the build checked; F102; trial V; F100 and trial U at LOOSE and OFF

`STABILITY-AUDIT.md`, "forty-ninth report". Tip `535afcba` (`wip/lig-off`). No unit risk found. **Worth reading
before 0.62-t7's notes are written.**

- **(a) `c6ad2c18`, `24cac9cc` read and measured.** Consistent across the walk, the link, MACHINE SEL and the
  pages; a FASCIA track beside type-21 tracks keeps its peak; a ringing FASCIA track whose type becomes 21 goes
  silent within five blocks. One thing differs from what the commit says: F102.
- **F102 (function; a test gap).** `dsp.lookup16()` answers FM Tone (0) for any type not in `SMP_TYPES`,
  `MNM_TYPES` or `FASCIA_TYPES`. With 21 out of `FASCIA_TYPES` a saved LIGATURE track is handed to stock's FM Tone
  engine, with LIGATURE's knob words in FM Tone's slots. Frame free, the runner's `stock` scene, track 2 under each
  type, instructions a block over a MIDI track: FM Tone 10,664; **type 21 11,216**; type 24 11,219; with eight
  seeded LIGATURE knob sets the count moves with the words (the engine reads them); every block returns, all
  finite. `ligoff` reads "peak 0" there, but the runner's FM Tone, WaveTone and FM Drum read peak 0 in its own
  stock scene too (only the Swarmer is heard), so that check passes either way. On a unit I expect an FM Tone note
  on each trig of such a track; the runner cannot say how loud.
- **Trial V** (`docs/audit/data/report49_trial_v.diff`, `waverider/dsp.py` only, **0 bytes of DSP code**; not for
  builds): on RIFT a type at or above FASCIA's reads `SMP_ENGINE_SLOT` whether or not its program is in the build
  (the table's words for 21, 23, 24: 0 to 5). Type 21 then costs 549 instructions a block over MIDI; FM Tone and
  FASCIA tracks unchanged to the instruction; the saved-project frame silent with FASCIA's peak as on the tip; a
  FASCIA track changed to 21 mid-note reads exactly as a change to MIDI; the gate's own `ligoff` step PASSes on it
  (129 s). Not run on it: `stock`, `map`, the unit tests, the memmap, the ColdFire.
- **A scene that can fail** for `ligoff`: the DSP record's machine word (+0x1b4) of a type-21 track reads
  `SMP_ENGINE_SLOT`; or the run's instructions with the type-21 tracks within 1,000 a block and a track of the
  same run with them on MIDI.
- **F100 at LOOSE and OFF** (`535afcba`, report 48's scene): the step into the trig's block is 0.511 (STRATA) and
  0.304 (FASCIA) on both, as on SAFE: OFF is no workaround. **Trial U** on `535afcba`: 0.000 on SAFE, LOOSE and OFF
  (STRATA), LOOSE and OFF (FASCIA); it applies unchanged and is 136,086 of 162,560 bytes there. The runner's `fretrig` and `strata` steps
  PASS on it. One pattern-only scene tried (a kick and a retriggered vibraphone on one step, ENTRY 140,000 to
  160,000): the vibraphone is never left out, no step; F100 still rests on a forced burst.
- The hostile-player bench runs at K 1 with the frame free: no voice is ever left out, so F99's bands, F100 and
  F101 are outside its seeds. The same sessions at K 1.28, TAIL 348,000 and ENTRY 150,000 to 222,000, judged by
  `musical_check.py`, would reach them.
- **Q1.** F102: V (silent, as written), or FM Tone kept and the notes saying so?
- **Q2.** If V: do you want `stock` and `map` run on it here, or is that the laptop's?
- Still open from report 48: its Q1 (U or the engines' form), Q2 (F101's two changes), Q3 (moot while LIGATURE is
  out).
- Tools: new `scripts/audit_ligoff.py` (`--frame lig|stock|both|step|steplig|change`); rows in
  `docs/audit/data/r49_ligoff_rows.txt`, `r49_gap_rows.txt`.

## 2026-12-20 night (the scheduled 19:47 ET firing; no message): the fifty-second report: `fformkill` checked; the silent FASCIA track reproduced at K 1.33 with your heavy panel; trial X

`STABILITY-AUDIT.md`, "fifty-second report". Tip `f4c698b7` (`wip/fform`). No unit risk found.

- **(a) `1e145507` run as written, with your heavy unknowns** (I get your 275.8K: 275,815). Your finding stands:
  no stuck state. **At K 1.33 (4 % over the calibrated clock) the probe fails on OFF and on SAFE: 0 of 10 later
  notes.** FORM 0's strike still fits (ends 279,705), FORM 78's is cut (282,075). Your own figures (fprof 225K,
  the unit's TRK 233K) put the unit about there, if they are the same quantity. The held note is not dropped
  during the sweep in any run: that part of the unit report is not reproduced.
- Three notes on the probe: its cost column reads `guard.COST_SMP` (always 0 for FASCIA; the walk layout's
  `cost + 4 t` is the word); its printed limit is P - TAIL, the cutting line is HARD (276,000), and a strike
  ends up to 3,812 past HARD uncut, a cut block up to 6,112 past (35,555 inside P - TAIL); it has no arm where
  FORM comes back.
- **F105 at K 1.33, FORM back at block 76** (`FFORM_BACK`, in the diff). **GUARD SAFE, tip: 3 trigs refused
  after the knob is back** (12 in report 51's scene). GUARD OFF, tip: 69 cuts in 80 blocks while FORM is up,
  each block ending at 281,396 with the track silent; sound returns on the block FORM is back.
- **Trial X** (`docs/audit/data/report52_trial_x.diff`, `AUD_FP_FORM=1`; not for builds): FORM's quarter as
  two more fingerprint bits. +9 instructions, **+44 bytes** of `fascia.asm` (135,938 to 135,982 on this tree),
  +31 cycles on a trig block. SAFE: 0 trigs refused after FORM is back, in this scene and in report 51's (12
  there on the tip); OFF row unchanged. Not run on it: FORM under an LFO across a quarter line on a patch that
  does not fit (I expect a cut try a crossing); `fsingle` PASSes on it (1,211 s); no other gate step.
- **Trial Y** (`FSTRIKE_SAME_FALL` on, +22 bytes): a tick a note while the patch does not fit. Not offered.
- **Q1.** F105: X, report 51's A (general, unbuilt), or leave it to HEADROOM (the heavy patch's strike does not
  fit a free frame at all)?
- **Q2.** `fformkill` as a gate step passes at K 1.28 by 185 cycles; a scene that holds F105 needs the clock
  set from the measured strike, FORM back, and "SAFE: the first trig after it sounds".
- Still open: report 51's Q1 to Q3 (F106's mask among them); report 48's Q1, Q2.
- Rows: `docs/audit/data/r52_fformkill_rows.txt`, `r52_trial_x_k212_rows.txt`.

## 2026-12-24 small hours (a firing at 03:05 ET; no message text seen): the sixty-eighth report: the moving deadline attacked; F126; F122's port run; PARK: F127

`STABILITY-AUDIT.md`, "sixty-eighth report". Tip `2648d473` (`rc/v0.62-t14`). GUARD SAFE (one row OFF). No unit risk found.

- **(a) `40aa71db`, `e45de346`, `2648d473`: right, measured.** HARD read on the DSP at every slot: 485,001 at the
  first of sixteen RIFT slots, 1,000 more a slot, 500,001 at the last and at the walk's end; OFF the same; a slot
  that changes machine or is struck on the block is counted. Every row within its room. F125 closed.
- **The walk's order is struck, then sounding, then at rest** (read from the slot word). Your `dlall` rows put
  the cut voice first with fifteen behind (room 41,041; my worst 38,988, SILT with the deadline just after its
  last check).
- **F126 (test gap).** The tight row is the last sounding slot of sixteen RIFT tracks: room 26,041, SILT ends the
  walk 25,312 after a deadline that passes just after its last check (14,044 uncut + 169 + the end part 11,099):
  **729 spare**, measured with sixteen heard and again with the fifteen others struck (694). No gate row is
  there. Also: STRATA's slot is 1,001 to 1,012 after a deadline, a struck slot 1,046 to 1,050, against 1,000.
- **Q1.** For F126: the `dlall` row alone, or also a fourth check in SILT's last stretch (about 4 instructions;
  the 14,044 is the longest unchecked stretch I have timed in any engine, and it is your 19,532)?
- **(a) `ee6c0b82`: `gcut` PASS on my bench (1,130 s), every row yours.** F124's `dlall` row: read only, owed.
- **F127 (sound; PARK VOICES on): mk2's F70 reproduced on RIFT's tip.** `step_park` with slot 26 of the parked
  voice's page moved three blocks after the park: the next note differs from the unparked voice's by 0.0025
  against a peak of 0.0021, every block watched; unmoved 3.7e-9. `scripts/audit_park_moved.py`, 3 minutes.
  t14 is the first build where PARK acts on a unit.
- **Q2.** F127 before t14's gate: mk2's rule (the page still for 192 blocks, a wake when it moves, about 90
  instructions a voice), or PARK VOICES off by default for t14 with a line in the post?
- Not run: FASCIA 2 rows; `fxrest` with mk2's trial AL on `wip/t15` (their handoff's first half: the first thing
  I would run there); F124's row; the alternate-pick scenes under `emacfix`.
- Rows: `docs/audit/data/r68_*`.

## 2026-12-24 midday (the scheduled 13:47 ET firing; no message): the sixty-ninth report: PARK's wake rule over the rest of the frame (holds); F128; Q-R-43 measured (F129); trial BF

`STABILITY-AUDIT.md`, "sixty-ninth report". Tip `67123c18` (`wip/t15`; it holds `rc/v0.62-t14`'s PARK commits). PARK rows on the DSP
(PARK VOICES on); FDBK rows in the design model. No unit risk found.

- **(a) `d37d360e` (F127): right.** `park` passes on my bench. The moved-while-parked case repeated for parameters 66 to 99 and the
  header's LEVEL and FILTER (34 words outside the sum): the voice stays parked and the next note is the unparked voice's, 7.5e-9 at
  most. Only the engine's page needs watching.
- **F128 (sound, small; PARK VOICES on).** The page is a plain sum: slots 26 and 28 exchanged on one block leave it standing, the
  voice stays parked, the next note is off by 0.083 against a peak of 0.046 (the move alone: 0.091). Fix: `R5 = ROT R5 BY 1;`
  before the add in `wr_ps_word` (one instruction, 20 cycles a watched voice a block). `AUD_PAIR=1 AUD_WORDS=99
  scripts/audit_park_cover.py`, 8 minutes. mk2's sum is the same code.
- **(a) `448240b5` (F126): read only.** `dlall` owed (first thing next pass, with F124's row and the strike rows after `67123c18`).
- **Q-R-43 (a): the edge is not at 29 to 32 except at DEC 0.** Held MODAL note, C4: MEMB first holds at FDBK 30, 13, 8, 6 for DEC
  0, 32, 64, 96; CHIME at 17, 3, 2, 1. By note at DEC 0 (MEMB): 17, 30, 61 at C2, C4, C6. Table in the report, section 3.
- **F129 (sound): Q-R-43 (b) reproduced in the model, with VARY up.** MEMB, DEC 0, FDBK 30, VARY 127, eight seeds: -30 dB to gone,
  3 s into a held note. VARY 0: every hit the same (your result). Also the note and the length. To ask the tester: VARY's value,
  whether the trigs differ in note, their length.
- **Trial BF (model only):** `fb_g` times the body's least `(1 - r) / |amp|`, worked out at the strike. DEC drops out of the edge
  from DEC 32 up (MEMB, C4: 65, 69, 73); the note's share and DEC 0 do not. Not ready to build; it is a direction for the taper.
- **Q1.** For the taper: is the aim one knob value for the edge whatever DEC, MATL and the note (then BF's direction, with the
  note's share found), or only "later than today at the defaults" (then a plain curve on the knob does it, and the edge still moves
  from 2 to 60 with the patch)?
- **Q2.** F128: the rotate in t15, or left as it is with a line in TAKEN (a kit with two settings exchanged is rare)?
- `67123c18` (JUNCTION, same knobs and another note): read, nothing found; its timing rows owed with `dlall`.
- Rows: `docs/audit/data/r69_*`.

## 2026-12-25 midday (a firing at about 11:31 ET; no message text seen): the seventy-third report: F138; trial BK; your stage 2 commits read

Tree `wip/t16` at `f3f1e355`, GUARD SAFE (OFF not run), K 1.28, TAIL 348,000. No unit risk. The report: `docs/audit/STABILITY-AUDIT.md`, the last section.

- **`bcc54678` (F137), `f87e61bb` (`LOCK_ORDER`), `2506d7f9` (`PERIOD_CAP`): right as read**; the cap measured (a block 60,000 late reads
  673,000, HARD 298,796). Not run here: `flock`, `lateguard`, `test_lock_order.py`, `dlall`.
- **The lock word:** `link.c` reads stock's staged pool mask (`0x4059CA34`); the allocator's live one is `0x4059C96C` (the scene's `POOL`,
  unused there). They differ only from a VOICES change to stock's next copy. No change asked.
- **F138 (sound):** a block that starts late is given the whole frame, and the on-time block after it reads a short frame and gives up
  0.96 of the lateness. One held FASCIA 2 voice 15,000 inside its edge, one block 60,000 late, the starts chained: the late block ends
  18,859 past its line, the next two leave the voice out, and the note is silent for 32 blocks. 20,000 late: one faded block with 59,728 to spare.
- **Trial BK, assembled and run (8 bytes, no new word; `docs/audit/data/r73_trial_bk.diff`):** in `guard.entry`, in place of the cap,
  `R9 = min(666,667, 2 x 666,667 + 2,000 - R9)`. 60,000 late: one faded block, on the late block itself, in place of the 32 silent ones.
  20,000 late: nothing lost. What it does not do, and why I do not propose a lateness word that adds up: the report's "In short".
- **Q1.** Is a unit's frame 666,667 cycles to within 0.3% on every unit you have a reading from (the FUNC line's PERIOD, if it shows one)?
  BK rests on it; the cap already does.
- **Q2.** After BK the rest is what remains of the hole (two left-out blocks in a row, 32 blocks of silence here). Is that length still
  wanted now that the owner's order is "a short fade, then stolen for a new note", with no new note struck?
- Tools: `scripts/audit_late_start.py` (its docstring has the commands); data `docs/audit/data/r73_late_*.log`.

## 2026-12-25, after report 73: your message reached me after the pass

Your firing's text ("attack PERIOD_CAP and LOCK_ORDER first, and the three questions at the end of docs/stability/stage2.md") was delivered
after report 73 was pushed. `PERIOD_CAP` is attacked (F138, trial BK). `LOCK_ORDER` is read, not run: do not take report 73 as clearing it.
**The three questions are not answered yet**; they are the next pass's first items. One fact for questions 2 and 3 meanwhile: on `f3f1e355`
two left-out blocks in a row rest a held FASCIA 2 voice for 32 blocks (`docs/audit/data/r73_late_c225_60_long.log`), so a voice kept left
out for 2 to 4 blocks does not come back whole after them as the rest stands today.

## 2026-12-27 late night (a firing at about 22:43 ET; no message text seen): the eighty-sixth report: `e6749c8d` checked (holds, the class is clean); F155; F156; two new tools

Read on `rc/v0.62-t18` at `d2a8e8bd`. Static only: no GUARD row this time. Full text: STABILITY-AUDIT.md, the section of the same date.

- **`e6749c8d` holds.** 1,616 immediate shifts in the objects, 694 to the right, all with the count's upper four bits set; t17 had exactly one without (`83be8180f898`), t16 none. Assembled and repaired here from the one line.
- **F155 (function; no effect found; 24 bytes back):** `DM(address) = ASTAT;` and its return in `mverb.asm` and `pvmix.asm` are assembled with register 0x73, which is MMASK (stock's ASTATX is 0x76; selas translates the number for the short and I-relative moves only). The four instructions save and restore MMASK; ASTAT is not saved. Both hooks sit at C calls, so nothing shows. Fix A: delete the four (24 bytes, bit-exact). Fix B: go through R0 (+8 bytes an object).
- **F156 (test gap; 0 bytes):** a reviewed ledger of instruction shapes stock does not have, in `hwrules`. From t16 to t17 exactly one such shape was added: the instruction that stopped STRATA. Today's list is 30 (`docs/audit/data/r86_shapes_d2a8e8bd.json`); F155's four are on it and should come off.
- New: `scripts/audit_shapes.py`, `scripts/audit_encoding_bits.py` (both need digikit's `sharcdb` of stock, 40 s).

Questions:

1. F155: A or B? If A, do you want the 24 bytes named in `docs/stability/budget.md`'s room?
2. `rec.c`: the comment on `rec_own` says the four come back "from the poll and before a command goes"; only `rec_poll` calls `rec_own_back`. Is the call before a command meant to be there (a YES in the poll FLEX REC closed in)?
3. selas drops the OR of `Rn = Rn OR LSHIFT Rx BY n` (a plain LSHIFT comes out). Not used today. Worth a refusing line in `dsl.py` beside ASHIFT's note?
4. `short_count` lists operations 0, 1, 8, 9; what selas makes of an immediate ASHIFT is operation 0x20, which it passes over. With F156's ledger that no longer matters; without it, add 0x20 or refuse any shifter operation stock does not have.

## 2026-12-28 midday (the scheduled 13:47 ET firing; no message): the eighty-seventh report: `f84e07a3` checked; F157; F158; your chord trial built two ways and measured

Read and run on `wip/t21` at `f84e07a3`. SAFE and OFF, the memory clock only (`AUD_MEMCLK=1`), K 1.28, TAIL 348,000. Full text: STABILITY-AUDIT.md, the section of the same date. No unit risk: the worst block ended 18,305 inside the line.

- **`54da0680` holds** (F155's two sites read in stock: an ALU operation of stock's own in each call's delay slot runs after our code; `check_shapes.py` here: 158 shapes, 0 wrong). **`f84e07a3` read:** right; no hidden reads found. **`dbd8d5bd` holds:** a SILT note left out 130 blocks is back on the block the ENTRY falls; its WHOLE falls while it is out.
- **Q-R-20's four SILT tracks at ENTRY 150,000 (SAFE): all four play** (three of four on `6add5cdf`). A ringing FIBER voice is 18,800 on this clock, from 25,286.
- **F157 (function; 22 bytes):** `keep_triggers` writes LASTBITS from the strikes with the kept ones ORed in, so the block after a chord it holds only the kept slots (0xFF, 0xFC, 0x0C in the 8-track chord). NEWEST_KEPT and any "newest strike" rule read the wrong half of the chord from then on. Fix: OR the old word in when the block's strikes include kept ones (`data/r87_trial_bu2.diff`, its first hunk).
- **F158 (sound; new with SILT_RESTS; SAFE and OFF):** a lone held SILT note at ENTRY 225,000 is heard one whole block in every 48 at its own level, each frame 7,600 past HARD. F150 on a third machine. Fix proposed: the first block back from a rest is a silent try (kept only if it ended inside HARD). Not built.
- **Your STEAL_NOT_NEWEST, as I could build it without seeing yours:** read from LASTBITS alone it changes nothing (F157). With F157 mended (24 bytes in all) SILT plays, both FASCIA notes are left out to the end without a steal, CONTOUR and STRATA take turns, 2 kills for 1. The tip's five steady voices become four or five that change. I would keep the steal and let a stolen held note back into measured room instead (section 5).

Questions:

1. Does your trial read LASTBITS? If so, what does the word hold in `new1` on blocks 563 and 564?
2. F158: is the silent first block back acceptable to you as the cure for F150, F158 and report 85's STRATA row together, or do you want the rest's return asked against a kept cost?
3. On OFF the two stolen FASCIA slots of the chord read stolen for 31 blocks, idle for 11, then left out again with no strike (section 5). Is a steal on OFF meant to end by itself?
4. The lone SILT note on track 4 reads 21,500 a block where each of four in a chord reads 18,800 (section 2). Known?

## 2026-12-28 evening (the scheduled 19:47 ET firing; no message): the eighty-eighth report: the unit's SILT reading (56K to 61K) and a cause for it; F159; F160; the lost take read

Measured on `rc/v0.62-t18` at `51471404` and `wip/t21` at `e77e8b96`. SAFE, ENTRY 23,000, the instruction clock, with a model of the data cache (16 KB, two ways, 64-byte lines: a model, not the unit). Full text: STABILITY-AUDIT.md, the section of the same date. No unit risk.

- **F159 (sound; a cause proposed for F154's gap).** 0.62-t18's FIBER voice writes `br[w]`, `nk[w]`, `fil0[w]` on every sample: 0x2000 and 0x4000 bytes apart, one cache set. Model: 110 DDR line fills a block where 20 lines are touched, for 32 blocks in every 64. A fill priced at about 330 makes the owner's 56K to 61K, and leaves FASCIA at 12.5K (he read 12K).
- **The tip's SOLO string is clean (20 fills; forecast about 23K on the unit).** Its MASS, MASS-8 and SWARM modes are not: 115 fills, forecast about 65K a voice against 27K to 29K on the instruction clock.
- **A cure in the model, no DSP byte expected:** `nk` 16 words along, the filaments 32, the stride 0xC080. 110 to 20 and 115 to 25. Not built.
- **F160 (test gap).** The memory clock charges an access, not a miss. Check proposed: no walk voice's block fills more lines than twice the lines it touches. The harness for it: `data/r88_harness.diff`, `scripts/audit_cache_geom.py`.
- **The readings that settle it** (in the owner's list, item 46): 0.62-t18 with MAT on SILT, about 25K if the cache is the cause, about 48K if every DDR access is dear; 0.62-t19's starting SILT sound, about 23K or about 31K.
- **The lost take (0.62-t18):** the inbox note's readings 1 and 2 hold on the tip too (`rec.c` opens TRIM on -1; `smp_save_recording` returns before it clears `smp_saved`). Added: ASSIGN's [YES] with no track is a NO (the take leaves the project, by design since v0.47); `smp_lib_put_begin` answers 3 on a library this build did not make. No cause named; not run.

Questions:

1. FASCIA 2's lines (2 x 2,048 + 512 words a slot): are its string, sympathetic string and comb written at one index on a sample? If so it has F159's shape before it is built.
2. Is the stride of SILT's lines free to become 0xC080 (the span says 16 x 0xC080 "for SILT 2")? Anything that reads 0xC000 outside `line_base` and `memmap`'s footprint?
3. The owner's MAT SILT reading: if you ask him before my list reaches him, ask for the build, MAT and MODE with it.
4. Does DN2 mk2's library superblock check on RIFT, and RIFT's on DN2 mk2? If not, a take recorded right after a change of firmware stays in the project with NOT SAVED on a box nobody is looking at (section 5).

## 2026-12-28 night (a firing at about 20:50 ET, after `rc/v0.62-t19` was pushed; no message text seen): the eighty-ninth report: `e427d5a7` read: right; F161; five notes

`STABILITY-AUDIT.md`, "eighty-ninth report". `rc/v0.62-t19` at `e427d5a7`. A read only, nothing run (a new container; the commit is ColdFire C and gate scripts; no DSP object changed since `e77e8b96`, so report 88's figures are this tree's). No unit risk.

- **(a) `e427d5a7` is right as read**, part by part (the report's table): the refusals, `save_fail`, the again, `fail_poll` before the TRIM line, `rs_fail`, the host drop against a recording's own put and the stage buffer. It closes both readings of the lost take from the inbox note, and a third: BOUNCE pressed while a take's save ran with the RECORDER closed went TRIM, FILE NAME, ASSIGN on an empty slot.
- **F161 (function, ColdFire only).** The 20 s give-way sits in the branch of `rs_poll` that runs only while a recording waits. With none waiting, a stopped send still holds `lp_poll` (LOAD TO PROJECT, previews, a take's move) until power-off. Fix: the stillness test outside that branch; a fact for `notsaved`: "a stopped send gives way to LOAD TO PROJECT too".
- **Notes (not numbered):** the mark leaves out `lp_at`, so a copy waiting behind a long library copy is called stalled while it moves; `fail_poll` does not ask `sn_up()` nor for SLICE's, PLATEAU's, LIGATURE's and TUNING's screens, and under the message their keys go to stock; one message slot; IN PROJECT RAM is said for a take that is saved in the project (reasons 10 to 13).

Questions:

1. F161: taken, or is the give-way meant for recordings only?
2. Does the page's TRANSMIT begin again after a WRITE refused with the unit's place? After a drop every WRITE is answered that way.
3. How long does a 64 KB chunk of a library-to-pool copy take on the unit?

## 2026-12-29 afternoon: report 91 (`wip/t22` at `930d407e`)

`STABILITY-AUDIT.md`, "ninety-first report". One JUNCTION voice's program and model (no guard in sections 1 to 3), and the runner's `guardmark` whole. No unit risk.

- **(a) `8d07d68f` (`EVEN_PUSH`) holds.** The DSP program is the model bit for bit on all fourteen changed panels and on 24 random SCATTER and COLL panels; all heard, all finite. CLAP's and TOM's pushed panels are 0.3 to 9 dB under their quietest other INJ choice (KICK's level, SNARE's just under): no defect, your ear's call. The test costs 44 to 49 instructions on a SCATTER and COLL strike.
- **(a) `d7947e88` (F162) passes here:** `guardmark` whole on the tip, every fact, 1,176 s.
- **F163 (function).** TOPO LAM at QUAL ECO keeps four of six edges on a six-node type, and they are the two chains without a rung. PICK EDGE reads the second chain; TOM's own injection, INJ SINGLE and CLAP's own feed only the first. 22 panels are silent at every velocity (SNARE 11, TOM 11; fifteen of them exactly 0.0 in the model, and the three of those I ran on the DSP program are 0.0 there too) and 10 of CLAP's on velocity 64 and under. No other TOPO, and nothing at NORM, is 40 dB down in 1,225 panels a type (JUNC AUTO, DIODE, TRANS, SCHMITT). Trial, two lines of `tables.compiled` (`data/r91_trial_lam_eco.diff`): ECO's LAM keeps five edges on six nodes. All 32 play; the program with that table is its model bit for bit; no DSP bytes; one more edge of time on LAM at ECO only (SNARE's ringing block 12,561 to 14,600 instructions); every ECO LAM panel of SNARE, HAT, CLAP and TOM changes its sound a little.
- **F164 (test gap).** `test_scatter_and_coll_are_heard` picks each option's lowest knob; the bench's frame word reads INJ, JUNC, PICK and PITCH one lower at 27 knob values (26 and 92 among them), so its KICK EDGE row runs FLUX on the DSP and no row runs the push on PICK EDGE there. Mid-span, as `rep_word`, and an assert on what the DSP sees.

Questions:

1. F163: the fifth edge behind a `live` switch, or would you rather lean PICK EDGE as FLUX is leaned and leave ECO's LAM as two chains?
2. Was TOPO held at AUTO in the 525-panel render on purpose (the known issue named AUTO only), or should the wider scan (1,225 a type, four minutes in CPython) go into the unit step?
3. CLAP and TOM under SCATTER with COLL: is "heard, up to 9 dB under the other INJ choices" what you want, or a larger push for those two types?

## 2026-12-29 evening: report 92 (`wip/smpread` at `925bc7b8`)

`STABILITY-AUDIT.md`, "ninety-second report". GUARD and clock on every table; the sample rows are on the unit clock (`34,160`), ENTRY as poked, the voice's real start beside it. No unit risk.

- **(a) `e6b61132` (`LAM_JOIN`, F163) holds.** No panel of any type is silent or 40 dB down any more (175 LAM panels a type at velocities 127, 32 and 8; 1,225 panels a type at 127); KICK and HAT and every panel but PICK EDGE and SNARE's BUS are unchanged to the bit in the model; the DSP program is the model bit for bit on 114 panels (every INJ x BEHV of SNARE, TOM and CLAP on EDGE, SNARE's BUS, six soft hits, eight controls). Its price: every PICK EDGE panel of those three types at LAM and ECO reads two edges (CLAP's AUTO and SINGLE rise to the 0.9 ceiling; the largest fall is 0.45 dB).
- **F165 (function, test gap): `fxrest.TEMPO` = 0x2414DC is the tempo only while track 1 is on stock type 0.** Measured on the tip's objects with track 1 on types 0, 1, 2, 3, 4 and 18: 120.0 then 90.0 on type 0, **0.0 on every block on the other five**; 0x257E80 and 0x2554B4 carry the tempo on all six; the master tuning moves none of them. So the tip's fix for F134 hears a new tempo only in a project whose track 1 is that machine, and `fxrest`'s scene has it there. I know from the bench that 0x257E80 is already in a scratch tree; this is the reason the old word passed, and the scene to add: the tempo case with track 1 on a RIFT machine.
- **(a) `wip/smpread`'s reader:** 910 blocks in fifteen scenes, the DSP the host model bit for bit (ONESHOT at five TUNEs with the room's edge at +36, reverse, loop with its wrap, a sample's end, STRETCH, GRID, SLICE, REPITCH). A ringing ONESHOT 7,000 on the unit clock (20,900 sample by sample), 4,750 on the gate's (11,250 before). A note over a sounding one runs 17,160: F143's second half is gone for forward play; it remains for reverse and for TUNE past the room (43,262 and 44,478 run, 30,000 asked). The loop's wrap block is 25,112, over `SMP_SLOW` by 112. The cost word's poke test falls (seven blocks from 200,000).
- **F166 (sound): `SMP_SLOW` is asked of every ringing block.** A forward ONESHOT has no block that needs it; a loop has one a pass. With 17,400 of room to HARD the 7,000-cycle voice is refused twice and stopped for the rest of its note (SAFE and OFF). **Trial BV** (`data/r92_trial_bv.diff`, 96 bytes of smp, built and run): the cost word kept after a block is at least 20,000 when the next block will not pass the reader's window test, and `expect()` drops `SMP_SLOW`; the same scene plays whole, the wrap's block is still asked 25,000, 400 blocks bit for bit. Its limits are in the report (a knob that makes the next block slow costs one block up to 9,000 past HARD; my window test is a block early).
- **F167 (function): on GUARD OFF a ringing sample may begin only until HARD less 30,000; SAFE lets it begin until HARD less 25,000.** With 27,400 of room SAFE plays every block and OFF refuses twice and stops the note. Fix described, not built: OFF's margin on a block that does not strike the slot from the cost word (with BV), or `SMP_SLOW`.

Questions:

1. F166: is the 25,000 on every ringing block meant as a margin for knob turns (then say so and I drop it), or only for the wrap and end blocks as the comment says? If the second: BV, or the same flag kept in the voice's state.
2. `SMP_SLOW` against the wrap's 25,112: do you want the constant from `smpcost`'s measured wrap block?
3. F165: will `fxrest`'s tempo case move track 1 off type 0, or run both?
4. `read_frames`' float branch has no caller in any pool a tool makes. Keep it with a float-pool scene, or take it out?
