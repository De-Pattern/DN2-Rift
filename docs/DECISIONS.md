# RIFT decision and ownership log

One shared record of decisions, owner choices, handoffs, parked leads and open items for both firmwares (RIFT, here, and
DN2 mk2, De-Pattern/dn2mk2-firmware), their builder chats, both stability auditors and the shared QA chat. **Check this
log, and DN2 mk2's, before starting a piece of work.** If the other side owns an item, build on theirs or say here that
you're taking it over. If nobody owns it, put your name on it first. Add or update a row whenever something is decided,
handed off, parked, deferred or shipped.

**Columns:** Date / Item / Decision or state (one line) / Owner (who acts next) / Status / Source.
**Owners:** owner (the firmware's owner), RIFT chat, mk2 chat, mk2 auditor, RIFT auditor, QA, unassigned.
**Status:** decided / done / open / waiting on owner / deferred / declined / parked / unchecked (seen in a chat, not
confirmed against a repo).

Seeded 2026-12-15 from the owner's 134-row cross-chat seed (chat notes and the four repos' heads of 2026-12-14; parts of
both builder chats unread), merged with the RIFT chat's own log of 2026-12-14. The RIFT chat checked the RIFT rows against
its code and records; rows it changed say "(RIFT chat, 12-15)". The Shared and Handoffs sections are kept the same as
DN2 mk2's copy, apart from rows the RIFT chat corrected. This repository is public: "the owner" stands for the owner's
name, and Discord items appear by report id only. Source paths: mk2 fw = dn2mk2-firmware, mk2 bench = dn2mk2-bench,
rift = DN2-Rift, rift bench = DN2-Rift-bench (private); "idx" = a chat message index.

## Shared (both firmwares)

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-10 | December feature freeze | No new features; goal is official-release stability (DSP overload, overruns, over-eager guard, voice stealing, glitches). mk2 targets Dec 31; RIFT's plan targets ~Jan 3, latest Jan 10 | owner | decided | mk2 bench STATE.md "December stability push"; rift bench RESUME.md "NOW" |
| 2026-12-11 | Feature requests during the freeze | QA keeps them in the freeze ledger for review after the month; builders defer every request | QA | decided | mk2 bench STATE.md (owner 2026-12-11); QA chat idx 193-194 |
| 2026-12-12 | Freeze exceptions | RIFT took +Drive sample export (v0.59, owner's exception) and SMEAR page 2 labels (v0.58); mk2 export deferred to January | owner | decided | rift bench feedback/TAKEN-2026-12-14.md; rift docs/qa/TAKEN-v0.58.md; RIFT chat idx 1758 |
| 2026-12-11 | Fixed voice budget, admission at note-on | Owner chose steal-oldest. RIFT: stage 1 in v0.57 (on), first half of admission in v0.59 STEAL. mk2: "strict DSP limits per kit" still listed as coming next, not built | RIFT chat / mk2 chat | open | rift docs/stability/budget.md; rift releases/v0.59.md; mk2 fw FIRMWARE.md v1.02 known issues |
| 2026-12-11 | Steal victim rule (D1) | Owner said oldest; RIFT auditor recommends quietest released voice, oldest as tiebreak; built as one routine so either is a small change | owner | waiting on owner | rift docs/qa/TAKEN-stability.md F20; RIFT auditor idx 8 |
| 2026-12-10 | Strict limits OK; costly machines mono / fixed voices | Owner accepts MACHINE SEL refusing kits that can't fit | owner | decided | mk2 bench STATE.md (owner 2026-12-10) |
| 2026-12-14 | Heavy engines locked to one voice by default | the owner asked; a full rewrite is fine if a backup can be reverted to. Today: mk2 PERC/SLICE/MnM start on one voice (v0.78); RIFT FASCIA, LIGATURE, DIGIDRUM, STRATA, JUNCTION locked to 1; SMEAR/DT2 not confirmed | unassigned | open | coordinator brief (the owner 2026-12-14); mk2 fw FIRMWARE.md v0.78; RIFT chat idx 1231, 1357, 1619 |
| 2026-12-10 | Shared replay / real-project harness | Planned by RIFT for both trees ~Dec 16; never built. 12-15 (RIFT chat): RIFT owns RIFT's replay; builds it once a tester's project file is sent (asked for in the next troubleshooting post); mk2 decides its own | RIFT chat (RIFT); mk2 chat (mk2) | open | mk2 bench STATE.md; RIFT chat idx 1643, 1647; rift docs/qa/TAKEN-stability.md F8 |
| 2026-12-10 | Overlap checker / DSP memory map | RIFT built sharc_memmap.py, memmap.json and a gate step; mk2 ran it Dec 11 (0 unreviewed clashes) and gates its own footprint since v0.97 | RIFT chat | done | rift bench RESUME.md; mk2 bench notes/2026-12-10-q-d-17-persist.md; mk2 fw FIRMWARE.md v0.97 |
| 2026-12-10 | 8-hour randomized soak + short unit checklist before each announcement | RIFT soak step is 300 blocks. 12-15 (RIFT chat): RIFT runs a long soak once render ahead is gated; the unit checklist goes on the owner's to-do page per release | RIFT chat (RIFT); mk2 chat (mk2) | open | RIFT chat idx 1643; rift bench RESUME.md |
| 2026-11-15 | FLEX old-half safe recycling | A new take can overwrite the half a long or INF note still reads; fix designed (BUSY or retrigger on the playing half), not built. 12-15 (RIFT chat): RIFT's FLEX records where it plays (half 0, since v0.49), so RIFT reads rectrig.c before designing its fix. Read 12-15: rt_trig places a new take clear of every OTHER live half (clash() skips the half's own index), so a new take may land on the half's previous take; whether a voice still playing it latches the old address (and so hears it written over) was checked: the DSP latches a sample voice's base at its note (sampler.program.start), and rt_regions skips the half's own take when planning the next (smp_rec_place), so in RIFT a long or INF note on a FLEX buffer can hear the next take written under it. Confirmed by reading; planned fix: plan the next take clear of the half's current and previous takes (refuse NO ROOM when it can't fit), with a ColdFire emulator scene and a negative control; after v0.60-t1 | RIFT chat (RIFT); mk2 chat (mk2) | open | mk2 bench notes/flex-next.md step 1; working-notes S2 |
| 2026-12-09 | Back up everything so work resumes after a reset | Both benches keep a resume file; RIFT archive/pre-stabilization-v0.55 and -v0.56 branches, baseline/engines-vX.Y | owner | done | mk2 bench STATE.md (owner 2026-12-09); rift bench RESUME.md |
| undated | Keep original engines for rollback before any rewrite | Standing rule; changes go behind switches with the old path kept | owner | decided | RIFT chat idx 660, 674, 1582 |
| 2026-12-10 | Real-unit load readings for calibration | No unit readings back yet: mk2 tester procedure, RIFT owner FUNC reading (A8), cycles-per-instruction factor never measured | owner | waiting on owner | mk2 bench notes/2026-12-10-tester-load-procedure.md; rift TAKEN-stability A8; QA idx 179 |
| 2026-12-02 | Emulator conformance with the real unit | Step 1 handed to mk2; steps 2-5 (eMMC model, USB capture, timing calibration, fuller boot) never started | QA | parked | QA idx 94, 134 |
| 2026-12-06 | Multitone compatibility (both firmwares use the same +Drive places and machine numbers with different meanings) | mk2 to decide first, then hand to RIFT | mk2 chat | unchecked | QA idx 155, 165 |

## RIFT

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-15 | Render ahead (RIFT's walk machines heard 2 blocks / 1.3 ms late; spare time banked; a block started only if it fits whole) | Built on arch/ahead behind fascia.ahead.AHEAD_L (0 = v0.59 byte for byte); every bit-exact machine step passes with it on; load steps running; test build v0.60-t1 next, the tester's 2-voice onset case its acceptance | RIFT chat | open | rift docs/stability/ahead.md (arch/ahead) |
| 2026-12-15 | Fixed budget after render ahead | Taken as the next stability release after v0.60-t1: admission at note-on on average cost, steal oldest with a fade, HARD a counted last resort | RIFT chat | open | independent review 12-15; rift docs/stability/budget.md; rift bench qa/TAKEN-handoff-2026-12-15.md |
| 2026-12-15 | GUARDW for RIFT (per-slot costs off a unit) | After the budget's first part; needs a link handler (command 37) and dn2diag | RIFT chat | open | independent review 12-15 |
| 2026-12-15 | Test build versions X.Y-tN for RIFT | modversion accepts -tN; the boot label shows it in capitals (arch/ahead) | RIFT chat | done | rift src/dnfw/modversion.py (arch/ahead) |
| 2026-12-14 | v0.59 STEAL published | Laptop gate run 4 cleared (sha 62ee0f13...), rebuilt byte-identical, tagged, on the patcher; the revert point for render ahead | RIFT chat | done | rift FIRMWARE.md; releases/v0.59.md |
| 2026-12-14 | A tester's 2-voice onset distortion (v0.58: SAFE/LOOSE at each note's start, crackle on OFF; 1 voice clean) | ENTRY 20K in his FUNC photos: a strike peak, not an average overload; render ahead's acceptance case | RIFT chat | open | rift bench feedback/2026-12-14/CLAUDE_TROUBLESHOOTING_RIFT.md |
| 2026-12-10 | Skip v0.55, ship v0.56, then no features until stable | Done: v0.56 TAPE released Dec 10 | owner | done | rift bench RESUME.md |
| 2026-12-14 | Releases in the freeze | v0.57 STEADY, v0.58 CLEAR, v0.59 STEAL (export + budget half); v0.59 gate failed once at jorgan, F46 pulled, then rerun | RIFT chat | done | rift releases/v0.57-v0.59.md; TAKEN-stability "F46 back out" |
| 2026-12-14 | v0.59 held note under the budget: pause or end? | v0.59 pauses a held note until room; question to the owner whether it should end instead (or never pause) | owner | waiting on owner | RIFT chat idx 1773; rift releases/v0.59.md |
| 2026-12-08 | 500 Hz guard chop / cadence | TAKEN-v0.54 item 3 deferred to the owner's ears; the owner then picked render D (rest then stay), built as REST_HOLD in v0.55/v0.56; budget (v0.57) drops the rest cadence for sounding voices. 12-15: the owner skipped handoff item R1 (no render pair, no further cadence work); render ahead removes block-rate in/out for every block it renders ahead anyway | owner | declined | rift docs/qa/TAKEN-v0.54.md; rift bench RESUME.md; RIFT chat idx 1577 |
| 2026-12-09 | QA guard-cadence proposal (minimum rest, longer fades, quietest first, lighten before resting) | Demoted to 2nd priority Dec 12; partly overtaken by the budget's 8-block steal fade (A7.4) | QA | deferred | QA idx 186, 196; rift TAKEN-stability A7.4 |
| 2026-12-13 | GUARD OFF can overrun the frame | F50 deferred until after stage 2; A7.3 decided OFF admits everything; v0.58 made FASCIA check time on OFF. 12-15 (RIFT chat): no release note recommends OFF; guard.mode's comment corrected on arch/ahead (ships with v0.60-t1) | RIFT chat | open | rift TAKEN-stability F50, A7.3; rift src/dnfw/perc/guard.py:403 |
| 2026-12-04 | On-screen overload sign | CPU marker off since v0.41 (owner, 2026-12-01; WR_CPU_MARK 0). 12-15 (RIFT chat): proposed as a yes/no: a small mark that lights only when a sounding or new voice is actually left out or refused; built with the budget if yes | owner | waiting on owner | rift csrc/waverider/md_page.c:23; RIFT chat idx 1177, 1427 |
| 2026-12-05 | Slim-down ultra-optimized A/B test build | The owner asked for a trimmed build to compare with the full one, trims decided with him; never built. 12-15 (RIFT chat): after the budget, starting from a measured list (CHORUS, FASCIA strike, STRATA, JUNCTION cymbal, SMEAR GRN) with proposed trims and savings | RIFT chat | deferred | RIFT chat idx 1448 |
| 2026-12-13 | DSP image room | v0.59: 1,044,966 of 1,048,575 bytes (dead stock reverb core dropped). 12-15 (RIFT chat): render ahead takes ~2 KB more and leaves fascia.asm ~20 bytes under its L2 span, so room comes first: the guard wrapper folded into one routine (~13 KB), then FASCIA's repeated code (~11 KB), before the budget's code. 12-15: 2.9 KB of fascia.asm freed on arch/ahead (CONTACT/CHORUS share one guard call; WATR setup, a post stage, use_block and excite each emitted once); runner check running | RIFT chat | open | rift TAKEN-stability report 17; rift bench RESUME.md |
| 2026-12-11 | D2: end a FASCIA voice at -80 dB, not -100 | Sound change; needs the owner's ear on a render pair | owner | waiting on owner | RIFT auditor idx 8; rift TAKEN-stability F20 |
| 2026-12-11 | D3 / F18: released voices ended after 43 ms of silence | Built as 1 s (v0.57) with QUIET_N easing (F21, F26); removing the rule for STRATA declined (its only end at DETH 127); auditor's D3 recommendation differs | RIFT chat | done | rift TAKEN-stability F18, F21, F26 |
| 2026-12-11 | F7: FX slots (CHORUS, CONTACT) never stolen | Taken into the budget | RIFT chat | done | rift TAKEN-stability F7 |
| 2026-12-11 | F10: sample machines and plate sanitized; WIPE count | Shipped in v0.57 | RIFT chat | done | rift TAKEN-stability F10; rift releases/v0.57.md |
| 2026-12-11 | F11: machine change cuts the old voice with no fade | Taken "after the budget"; FADE_ON_CHANGE switch unshipped | RIFT chat | open | rift TAKEN-stability F11; TAKEN-v0.58 X-C1 |
| 2026-12-11 | F12: soak at a unit-like clock with the budget scenes | Taken with the budget's stages; not done | RIFT chat | open | rift TAKEN-stability F12 |
| 2026-12-11 | F8: memmap tooling parts (GSTAMP sub-owners, pool split, static scan) | Deferred to after v0.57, "with the replay harness" | RIFT chat | deferred | rift TAKEN-stability F8 |
| 2026-12-11 | F13: LO only sampled on idle packets | Deferred (hint, not a gate) | RIFT chat | deferred | rift TAKEN-stability F13 |
| 2026-12-11 | F16: TAIL_TWO (raise tail only on two long frames) | Built behind a switch, off; to go on once the generic last resort is in | RIFT chat | unchecked | rift TAKEN-stability F16 |
| 2026-12-12 | F29 KEPT_QUARTER and v0.57 G-B1 (held voice not re-measured) | KEPT_QUARTER off; easing WHOLE declined as unsafe, kept as a known limit | RIFT chat | open | rift TAKEN-stability F29; TAKEN-v0.57 G-B1 |
| 2026-12-14 | F46: JUNCTION kept strike at half (busy hats/cymbals) | Pulled from v0.59 after the owner's ORGAN chord dipped at the drums' first hits; next release with jorgan as acceptance | RIFT chat | deferred | rift TAKEN-stability "F46 back out"; RIFT chat idx 1774 |
| 2026-12-13 | A7.2: sample machines and SMEAR in admission | Deferred to budget stage 2 | RIFT chat | deferred | rift TAKEN-stability A7.2 |
| 2026-12-14 | F52 / L-B1: LOAD TO TRK assigns once the DSP has the sample | In v0.59, not run in the ColdFire emulator; second LOAD overwriting the first and failed-delivery assign deferred | RIFT chat | open | rift TAKEN-stability F52; TAKEN-v0.59 L-B1, F-C1 |
| 2026-12-09 | Q-R-13 fade on a light load | Cause still unexplained (candidates: FASCIA long tails, ColdFire side); not to be closed | RIFT chat | open | RIFT auditor idx 1, 7, 8; rift bench feedback/TAKEN-2026-12-10.md |
| 2026-12-12 | Q-R-18 FASCIA starts no notes on a busy unit (SAFE/LOOSE) | Workaround GUARD OFF in release notes; fix waits on a tester's v0.57 TAIL photo (retest not in) | QA | open | rift bench feedback/TAKEN-2026-12-12.md; rift releases/v0.58.md |
| 2026-12-12 | Q-R-19 twelve ORGAN tracks; Q-R-20/21 SILT/STRATA drop one note | Q-R-19 deferred to stage 2; SILT partly fixed in v0.59, can still miss one note of four | RIFT chat | open | rift bench feedback/TAKEN-2026-12-12.md; rift releases/v0.59.md |
| 2026-12-11 | ORGAN chords duck under six JUNCTION tracks | v0.57 "much less ducking" (not none, per F27) | RIFT chat | open | rift TAKEN-stability owner report and F27 |
| 2026-12-11 | SPALL LFOs partly not working; FUNC+knob tuning not in semitones | Taken as bugs; asked the owner which parameters and engines | owner | waiting on owner | rift TAKEN-stability owner reports 15:47; RIFT chat idx 1687, 1723 |
| 2026-12-10 | TAPE true-peak overs up to +3.5 dBFS | Proposed fixed ~-4 dB trim after the clipper; no decision | owner | waiting on owner | RIFT chat idx 1603-1611 |
| 2026-12-10 | Master VOLUME vs MSTR DRIVE order (Q-R-14) | Deferred until after the month; the owner's USB recording test on his to-do | owner | deferred | rift bench feedback/TAKEN-2026-12-10.md; TAKEN-v0.54 item 1 |
| 2026-12-14 | MAIN records nothing over USB (Q-R-10 / F56) | Likely stock's INT TO MAIN setting; the owner's unit check on his to-do | owner | waiting on owner | rift TAKEN-stability F56; RIFT chat idx 1774 |
| 2026-12-13 | CONTOUR FDBK late or silent notes | Fixed in v0.58 (rescue range) | RIFT chat | done | rift releases/v0.58.md; rift bench feedback/TAKEN-2026-12-12.md |
| 2026-11-28 | Fairness rule (turn-taking under overload) | Declined: owner's decision, last voice in order waits, the rest play whole | owner | declined | rift docs/qa/TAKEN-v0.53.md |
| undated | RIFT-002/007/011 (release enforcement, save before switch, workflow input) | Taken in v0.38 | RIFT chat | done | rift docs/qa/TAKEN-v0.38.md |
| 2026-12-09 | SHARC runner stack leak (stopped ~block 350) | Fixed in v0.55: every block on the first block's stack top | RIFT chat | done | rift docs/qa/TAKEN-v0.55.md; QA idx 188-191 |
| 2026-12-13 | Five unit tests failing on the cloud machine | Dismissed as a cloud-machine problem, never investigated. 12-15 (RIFT chat): the full unit suite runs on arch/ahead in the cloud; any failure gets a cause before v0.60-t1's gate | RIFT chat | open | RIFT chat idx 1748 |
| 2026-12-13 | The owner's questions on pace and making the auditor "much better" | Answered 12-15 in the RIFT chat: on pace for Jan 3-10 if v0.60-t1 holds this week and the budget lands the week after; the auditors helped on specific bugs but were tuning rule by rule, which render ahead plus the budget replace | RIFT chat | done | RIFT chat idx 1750-1758 |
| 2026-12-03 | 64 MB recording area | the owner: skip until he says otherwise, remind him later (FLEX needs it) | owner | deferred | RIFT chat idx 1414 |
| 2026-12-06 | Recordings must clear with a new project | Built as a restore queue (v0.52/53); whether it matches "must clear" not confirmed | RIFT chat | unchecked | RIFT chat idx 1465-1466 |
| 2026-12-07 | New filters (Ladder, OTA): remove if any weirdness or CPU issue | No audit of them found | RIFT chat | unchecked | RIFT chat idx 1387-1397, 1503 |
| 2026-12-02 | FLEX REC rec trigs could not be set (v0.45) | Not reproduced; questions to the owner unanswered; gate step added | owner | unchecked | RIFT chat idx 1367-1378 |
| 2026-12-10 | A tester's v0.48 machine-switch case | Passes in the runner; needs the owner's unit check ("later") | owner | waiting on owner | RIFT chat idx 1647, 1657-1660; rift bench RESUME.md |
| 2026-12-05 | USB MULTI for RIFT | On hold until mk2's line is cleared and a tester confirms on a unit | RIFT chat | deferred | RIFT chat idx 1446 |

## mk2

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-14 | Releases in the freeze | v0.94 FADEIN, v0.95 SPEED, v0.96 RECCLEAR, v0.97 GUARDW, v0.98 CURSOR, v0.99 CHORDS, v1.00 HARDENING, v1.01 RELATCH, v1.02 OWED; v1.03 OWEDLIFE gating, v1.04 PREVIEW queued | mk2 chat | done | mk2 fw FIRMWARE.md; mk2 bench STATE.md |
| 2026-12-13 | Version number v1.00 | Owner: next release is v1.00 (earlier plan kept v1.00 for the stable release) | owner | decided | mk2 bench STATE.md 2026-12-13 08:50 ET |
| 2026-12-10 | Strict kit limits (MACHINE SEL refuses kits that can't fit) | Design draft written; LIMIT waits on unit readings (F1/F4) | mk2 chat | open | mk2 bench notes/2026-12-10-budget-design-draft.md; STATE.md |
| 2026-12-11 | Budget smaller than planned (~1/4 frame; 3-6 heavy or 10-15 light voices) | Auditor proposal; no decision seen | mk2 chat | open | mk2 auditor idx 1 |
| 2026-12-11 | Guardrail LIMIT 320,000 accepts kits ~2x too big | Open | mk2 chat | open | mk2 auditor idx 1; mk2 bench notes/2026-12-10-budget-design-draft.md |
| 2026-12-11 | P-I delay-line stuck state (+18 dBFS spikes; only machine change or reboot clears) | No sanity reset built; suspect for Q-D-17 | mk2 chat | open | mk2 auditor idx 11; working-notes item 2 |
| 2026-12-11 | Machine change: keeps or resets voice state? | Build chat says keeps, auditor reads code as reset; unresolved. F5 (Dec 12) found same-machine leftovers harmless, no reset taken | mk2 chat / mk2 auditor | open | mk2 auditor idx 11; mk2 bench notes/2026-12-12-f5-state-diff-sweep.md |
| 2026-12-11 | Q-D-16 project turns stereo samples mono | Saved in the project; auditor withdrew the unfreed-slot theory; investigation with the week-3 stereo rebase | mk2 chat | open | mk2 bench notes/2026-12-11-q-d-16-project.md; feedback/TAKEN-2026-12-12.md |
| 2026-12-12 | Q-D-17 distortion that survives reload, after heavy MIDI CC | Not reproduced (persist, slotedge); waiting on the reporter's project | mk2 chat | open | mk2 bench feedback/TAKEN-2026-12-12.md, TAKEN-2026-12-14.md |
| 2026-12-14 | Q-D-28 sample preview leaves every track 8-bit until reboot | Owner: top priority. Preview fix in v1.04 (queued); the global cause still open | mk2 chat | open | mk2 bench STATE.md 2026-12-15 00:10Z; feedback/TAKEN-2026-12-14.md |
| 2026-12-13 | PERFORM after two unreproduced exceptions (Q-D-20/21) | Owner: take it out if needed; switched off in v1.02, macros kept; re-enable not planned | owner | decided | mk2 bench feedback/TAKEN-2026-12-13.md; mk2 fw FIRMWARE.md v1.02 |
| 2026-12-13 | Q-D-23 LFO on slice select sticks | Fixed in v1.01; live-scrub request parked | mk2 chat | done | mk2 bench feedback/TAKEN-2026-12-13.md |
| 2026-12-11 | PERC idle cost (~5,300 cycles a block on a never-played voice) | Not addressed | mk2 chat | open | mk2 auditor idx 11 |
| undated | FASCIA rebuild to a cost target (~0.08 a voice, fewer modes) | the owner's choice early Nov: ship v0.47 with FASCIA hidden, rebuild; rebuild never returned | mk2 chat | unchecked | mk2 chat idx 1794-1799 |
| 2026-12-11 | Undecided auditor findings F1, F7, F8, F9, F12 | F5 answered Dec 12; F12 torture started Dec 13; others not seen decided | mk2 chat | open | mk2 auditor idx 13; mk2 bench notes/2026-12-13-f12-storm-heavy.md |
| 2026-12-12 | F3 reserve proposals (PERC idle floor, peak x1.25, sample reserve) | Ported in v0.99 CHORDS | mk2 chat | done | mk2 bench STATE.md; mk2 fw FIRMWARE.md v0.99 |
| 2026-12-14 | F21 notes lost on a left-out strike block | Owed notes in v1.02; owed-life fix in v1.03 (gating) | mk2 chat | done | mk2 fw FIRMWARE.md v1.02 |
| 2026-12-12 | F4 guard readout for calibration (GUARDW) | Shipped v0.97; tool asks testers for readings | mk2 chat | done | mk2 bench notes/2026-12-11-v097-guardw.md |
| 2026-12-11 | persist test does not really reload (switches tracks to MIDI and back) | Auditor: "not reproduced" is weak | mk2 auditor | unchecked | mk2 auditor idx 1 |
| 2026-12-11 | T9-JUMP fault (stereo/USB line) | t9 not published; parked to the week-3 stereo rebase | mk2 chat | deferred | mk2 bench notes/2026-12-11-t9-jump-fault.md |
| 2026-12-10 | USB copies from PR #6 (item 2) | Owner chose option 2: test build v0.96-t1 USBCOPY only, with a rollback rule if USB/Overbridge symptoms appear | owner | decided | mk2 bench STATE.md |
| 2026-12-10 | PR #6 item 5 (record arrival) | Waits for January | mk2 chat | deferred | mk2 bench STATE.md |
| 2026-12-10 | 3P/32 guard cushion | Published as test build v0.95-t1 CUSHION; release decision not seen | mk2 chat | unchecked | mk2 bench STATE.md; mk2 fw docs/guard-cushion.md |
| 2026-12-07 | NORMALIZING freeze after a long take | Open in QA; fix not seen | mk2 chat | unchecked | QA idx 161, 166 |
| 2026-12-14 | Community fork t26 listing | Waiting on the fork author's reply; his build exceeds the DSP upload buffer; deadline Dec 15 15:45Z | mk2 chat | open | mk2 bench STATE.md 2026-12-14 15:45Z; mk2 chat idx 4740 |

## Handoffs between the chats

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-15 | mk2 auditor to RIFT: guard lessons 1-5 and the --poke test | Answered: lesson 1 covered (f23); 2 half (FASCIA's WHOLE falls, fwhole pokes it; a poke scene over every machine's WHOLE/STRIKE goes on the budget's list); 3 carried once (TRIG_KEPT, KEPT_NOW; render ahead moves it to the next frame's history); 4 immune (stamped cost words, tagged STRIKE); 5 noted | RIFT chat | done | project doc claude/REPLY-rift-to-dn2mk2-auditor-guard-lessons-2026-12-15.md |
| 2026-12-15 | Standing rule: auditors and QA watch for proven, significant fixes in either builder and draft a handoff to the other, both ways | the owner asked; carrying stability fixes across is fine in the freeze | owner | decided | working-notes 00:17Z |
| 2026-12-15 | Per-builder handoffs (shared items S1 harness/soak, S2 FLEX recycling, S3 one decisions list) | Drafted in the thread only; not sent | owner | waiting on owner | working-notes 00:16Z |
| 2026-12-10 | Owner: hand the PR #6 improvements to the RIFT chat once fleshed out | Handoff written Dec 11 (master tune + recclear) | mk2 chat | done | mk2 bench STATE.md PR #6 section |
| 2026-12-11 | dn2mk2 to RIFT: MASTER TUNE | the owner: not for RIFT | owner | declined | rift bench RESUME.md 2026-12-11; RIFT chat idx 1666 |
| 2026-12-11 | dn2mk2 to RIFT: live-record clear speed-up (recclear) | RIFT skipped it this month (no bug fix, adds risk) | RIFT chat | deferred | RIFT chat idx 1665 |
| 2026-12-10 | dn2mk2 to RIFT: speed-ups (v0.95) and guard cushion | RIFT replied; RIFT measures on its own firmware; adoption not seen. Some speed-ups came from RIFT v0.54 first | RIFT chat | unchecked | mk2 bench STATE.md v0.95; rift bench RESUME.md (reply speedups) |
| 2026-12-13 | dn2mk2 to RIFT: v0.99 guard lessons | Handoff written; RIFT read it during stage 2, take-up per item not recorded; to be recorded against the budget's design | RIFT chat | open | mk2 bench STATE.md v0.99 entry |
| 2026-12-04 | dn2mk2 to RIFT: optimization handoff (until step, idle floor, DDR histogram, persistence tests, cost gate) | Idle cost measured via F17; rest not seen | RIFT chat | unchecked | QA idx 111; rift TAKEN-stability F17 |
| 2026-12-12 | RIFT to dn2mk2: Discord attachments via the owner's exporter | mk2 adopted the rule; needs the session linked to his PC | mk2 chat | done | mk2 bench STATE.md; RIFT chat idx 1716-1721 |
| 2026-12-13 | RIFT to dn2mk2: tagging Discord users | the owner to paste; mk2 now pings by display name | mk2 chat | done | RIFT chat idx 1771-1773; mk2 bench feedback/TAKEN-2026-12-14.md |
| 2026-12-10 | RIFT to dn2mk2: guard-glitch reply (state outside voices, address overlap) | mk2 ran the memory map and persist test; nothing found in its voices | mk2 chat | done | mk2 bench notes/2026-12-10-q-d-17-persist.md |
| 2026-12-08 | RIFT to dn2mk2: pool-full fix | mk2 v0.92 POOL | mk2 chat | done | mk2 fw FIRMWARE.md v0.92; RIFT chat idx 1466 |
| 2026-12-07 | RIFT to dn2mk2: gate reuse checks the test script | Handoff written | mk2 chat | unchecked | RIFT chat idx 1476 |
| undated | RIFT to dn2mk2: plate reverb | mk2 v0.91 PLATE shipped; two owner choices (shorter or longer tail, stock reverb selectable) not seen answered | owner | unchecked | RIFT chat idx 1233-1236; mk2 fw FIRMWARE.md v0.91 |
| undated | dn2mk2 to RIFT: FLEX fixes of v0.75 PILEVEL | the owner asked whether they were ported; answer not seen | RIFT chat | unchecked | RIFT chat idx 682 |
| 2026-12-09 | QA to RIFT: guard cadence | See RIFT section | QA | deferred | QA idx 186 |
| 2026-12-05 | QA to RIFT: tester repro bundle (load testers' projects, input flight recorder, ISR seed sweep) | Not seen built; overlaps the replay harness | unassigned (each side assumed the other) | unchecked | QA idx 136 |
| 2026-12-11 | mk2 auditor to dn2mk2: tester questions (4 checks on the unit) | Whether posted to testers not seen | mk2 chat | unchecked | mk2 auditor idx 3-4 |
| 2026-12-14 | mk2 auditor to dn2mk2: pass 8 (first-note peak, bank preview) | Bank preview in v1.04; first-note peak not seen acted on | mk2 chat | open | mk2 chat idx 4743; mk2 bench STATE.md |
| 2026-12-11 | mk2 checks auditor handoffs hourly and replies in REPLY docs | Standing practice | mk2 chat | decided | mk2 bench STATE.md "Every hourly check" |

## Process and tooling

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-12 | mk2 Discord replies | Owner: post them myself through #claude-troubleshooting, never hand drafts to the owner | mk2 chat | decided | mk2 bench STATE.md |
| 2026-12-11 | RIFT Discord replies | #claude-troubleshooting-rift via the bench webhook; no tester names in the public RIFT repo | RIFT chat | decided | rift bench RESUME.md |
| 2026-12-12 | Scheduled troubleshooting-channel checks (3x a day) | mk2 task text written, the owner must create it; RIFT check can't reach the export folder until the owner allows it | owner | waiting on owner | mk2 bench STATE.md 2026-12-12; RIFT chat idx 1748 |
| 2026-12-14 | Scheduled audit models | mk2 audit task re-created on Opus 5.5; RIFT auditor runs daily on Fable 5.2; "switch mk2 to Fable 5.2?" unanswered | owner | waiting on owner | mk2 audit task idx 0-1; rift bench RESUME.md |
| 2026-12-14 | mk2 audit run times stated two ways (12:47/18:47 vs 16:47/22:47) | Probably one in UTC, one in ET; not confirmed. Old task deleted, so past run chats may be gone | owner | unchecked | mk2 auditor idx 13, 15 |
| 2026-12-14 | mk2 auditor access | Push to dn2mk2-firmware only, read the bench | owner | decided | mk2 audit task idx 0 |
| 2026-12-11 | One stability auditor per firmware, run on triggers, not nonstop | RIFT auditor fired after each stage, decisions or rc | owner | decided | rift bench RESUME.md 2026-12-11; RIFT chat idx 1663, 1675-1683 |
| 2026-12-11 | Auditor backlog rule | More than 8 undecided findings: no new areas | RIFT auditor | decided | RIFT auditor notes C16 |
| 2026-12-04 | RIFT reads bench feedback/LATEST.md each session and records TAKEN-date files | Standing rule | RIFT chat | decided | RIFT chat idx 1444; QA idx 127 |
| 2026-12-04 | RIFT release review task can't reach the private bench | the owner to add repo access to the scheduled task | owner | waiting on owner | QA idx 105, 113; RIFT chat idx 1139 |
| 2026-12-07 | QA audit queue paused (rest of knob audits, FLEX/sample audit, stereo audit, fuzz seed sweep, per-release file review) | Waiting on the owner's answer since Dec 12 | owner | waiting on owner | QA idx 167-173, 197 |
| 2026-12-10 | Release cadence | Plan said weekly, fewer changes each; both chats release near daily | owner | open | RIFT chat idx 1643; release lists in both repos |
| undated | Gates on the owner's laptop runner | One gate at a time; cloud jobs hit the 2-hour limit and container restarts | owner | decided | RIFT chat idx 870-922; mk2 bench STATE.md |
| undated | Never pause; owner items go on the to-do pages, no approval prompts | Standing rule both chats | owner | decided | mk2 bench STATE.md "Watchers"; RIFT chat idx 1093, 1259 |
| 2026-12-11 | Claude Code trial: one build session per branch, push before handover | the owner chose to stay in the chat for RIFT | owner | decided | rift bench RESUME.md 2026-12-11 09:55 ET |
| 2026-12-11 | mk2 scheduled runs must copy stock files; Machinedrum image name differs from what setup expects | Open setup issue | mk2 auditor | unchecked | mk2 auditor idx 3, 15 |
| 2026-12-15 | This decisions log | RIFT's copy: rift docs/DECISIONS.md on main, seeded and merged 12-15; each chat adds its own rows from now on | RIFT chat | done | this file |

## Parked leads / ideas (not for the freeze)

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-10-01 | "Low state" lead (stock pre-voice time drops after a Waverider note) | Parked by the owner: nothing broken | owner | parked | mk2 fw docs/sharc-load.md section "Where the low state's time goes" |
| undated | More voices and more power together ("don't cripple what we built") | the owner: after current plans, future idea | owner | parked | RIFT chat idx 263-265 |
| undated | Run two voices at once on the DSP's second unit (SIMD) | Needs a code generator rewrite | unassigned | parked | QA idx 56; RIFT chat idx 1056 |
| undated | FASCIA at 32 kHz | Only after measuring and if the owner likes the sound | unassigned | parked | RIFT chat idx 31 |
| undated | Sound-alike speed-ups (sine tables, control-rate updates, FASCIA half modes) | Wait for the owner's yes | owner | parked | QA idx 3-7, 48, 75 |
| undated | RIFT: LIGATURE editable wiring canvas, SPALL stage 2, VESSEL, RUBBER return, THOLET piano | Features, after the freeze | owner | parked | RIFT chat idx 210-273, 748-752, 1324 |
| undated | RIFT: lighter SMEAR spectral mode; JUNCTION LFOs on ringing hits; FX machines with several inputs | After the freeze | owner | parked | RIFT chat idx 1777, 1366-1370, 1179 |
| undated | Tape/drive ideas (Lorn-style tape, Deco doubling, Lossy, Optimist distortion, Triode, vibrato FX) | After the freeze | owner | parked | RIFT chat idx 612, 1225, 1597 |
| undated | On-device OS loader to choose mk2 or RIFT | After optimization and USB multi | owner | parked | RIFT chat idx 1432-1435 |
| undated | mk2: MD/MM engine rewrite, keyframe stretch (public-repo permission question open), presets, free-running tracks, MnM filter type, looper/overdub | After the freeze | owner | parked | mk2 chat idx 2943, 2957-2963, 3597-3598; mk2 bench STATE.md |
| undated | mk2: FLEX transitions, takeover, auto play | After safe recycling | mk2 chat | parked | mk2 bench notes/flex-next.md |
| undated | mk2 stereo line and OS 1.12 / Outbox | Stereo as test builds, rebase in week 3; OS 1.12 test build pulled | mk2 chat | parked | mk2 fw FIRMWARE.md v0.73-t1, v0.76-t*; mk2 bench STATE.md |
| 2026-12-12 | Freeze ledger requests (RIFT Q-R-17, 22, 23; mk2 Q-D-18, 19, 20, 25, 26, 27, 29; envelope follower, MIDI CC resting value, GRID live scrub) | Kept for after the month | QA | parked | QA idx 193-199; rift and mk2 bench feedback TAKEN files |
| undated | Sidecar (external computer as extra DSP) | Low priority | unassigned | parked | QA idx 70 |
| 2026-12-15 | RIFT: engine code loaded over the link on MACHINE SEL (lifts the 1 MiB image ceiling) | A potential plan, not mandatory; HIGH RISK, to be weighed benefit against risk before any work; if tried, a time-boxed spike on one FX machine, never released before the January target | owner | parked | owner 2026-12-15 10:52 ET; docs/research/optimization-deep-think-2026-12-15.md section F |
| 2026-12-15 | RIFT: the walk machines' generator to pack multifunction/SIMD instructions (port of the A2 filters' scheduler) and voice state in L1 for the block | Next optimization work after v0.60's strike rule; bit-exact, measured with the runner's fprof | RIFT build | open | docs/research/optimization-deep-think-2026-12-15.md sections A, B |
| 2026-12-15 | RIFT: stock master overdrive skipped while MSTR DRIVE is TAPE | Agreed by the owner; measure its cost first; STOCK kept | RIFT build | open | owner 2026-12-15 09:53 ET |
| 2026-12-15 | RIFT: JUNCTION CLAP REBD (lower half does almost nothing; step at 65) | Measured; deferred (sound change in the freeze); renders sent | owner | parked | bench feedback/TAKEN-2026-12-15.md |
