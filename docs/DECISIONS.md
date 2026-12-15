# RIFT decision and ownership log

One row per decision, handoff, deferral or shipment, newest at the top of each table. **Check this log, and DN2 mk2's
(De-Pattern/dn2mk2-firmware `docs/DECISIONS.md`), before starting a piece of work.** If the other side owns an item,
build on theirs or say here that you're taking it over. If nobody owns it, put your name on it first.

Owners: **owner** (the firmware's owner), **RIFT chat** (the RIFT build session), **mk2 chat**, **RIFT auditor**,
**mk2 auditor**, **QA**, **unassigned**. Status: decided, done, open, waiting on owner, deferred, declined, parked,
unchecked. Public repository: no names, no Discord content (report ids only). Started 2026-12-14 by the RIFT chat from
its own records. The 134-row cross-chat seed (2026-12-15) is still to be merged; its rows will be checked against
this firmware first.

## Shared (both firmwares)

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-15 | Replay harness (a tester's project replayed in the emulator) | Each firmware builds its own; nobody had built either. RIFT builds RIFT's once a tester's project file is sent (asked for in the next troubleshooting post) | RIFT chat | open | owner's handoff S1; bench qa/TAKEN-handoff-2026-12-15.md |
| 2026-12-15 | Long soak (hours, not 300 blocks) | Runs after render ahead is gated | RIFT chat | open | handoff S1 |
| 2026-12-15 | FLEX half recorded over while a voice still plays it | RIFT's FLEX records where it plays (half 0, since v0.49); read rectrig.c before designing a fix | RIFT chat | open | handoff S2 |
| 2026-12-15 | One short "waiting on the owner" list (yes/no or render pair) | The owner's to-do page gets that section; rows below marked "waiting on owner" | RIFT chat | open | handoff S3 |
| 2026-12-15 | This decision log | Kept here, docs/DECISIONS.md, on main | RIFT chat | done | owner's handoff (decision log) |
| 2026-12-10 | Feature freeze until stable | Fixes and stabilization only; target ~2027-01-03, latest 2027-01-10 | owner | decided | RESUME 2026-12-10 |

## RIFT

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-15 | Fixed voice budget at note-on (admission, steal oldest with a fade; no mid-note rests or steals; HARD a counted last resort) | Next stability release after v0.60-t1; render ahead makes its test an average-load test | RIFT chat | open | review (2026-12-15); docs/stability/budget.md |
| 2026-12-15 | DSP code room (guard wrapper folded into one routine ~13 KB, then FASCIA's repeated code ~11 KB) | First, before the budget: fascia.asm is ~20 bytes from its L2 span after render ahead | RIFT chat | open | handoff R5 |
| 2026-12-15 | GUARDW (per-slot costs read off a unit) in RIFT's dn2diag | After the budget's first part; needs a link handler (command 37) | RIFT chat | open | review; mk2 v0.97 has it |
| 2026-12-15 | GUARD OFF | Not recommended in any release note; guard.mode docstring corrected; OFF's own safety (F50) after the budget | RIFT chat | done (text) / open (F50) | handoff R2 |
| 2026-12-15 | An overload mark that lights only when a voice is left out or refused | yes/no question to the owner; built with the budget if yes | owner | waiting on owner | handoff R3 |
| 2026-12-15 | 500 Hz crushed sound (block-rate in/out) | Render ahead removes it for every block rendered ahead; a v0.59 vs v0.60-t1 render pair goes to the owner | RIFT chat | open | handoff R1; QA guard-cadence 2026-12-09 |
| 2026-12-15 | Slim-down A/B (engines trimmed to a cost target, old engine selectable) | After the budget; starts with a measured list (CHORUS, FASCIA strike, STRATA, JUNCTION cymbal, SMEAR GRN) | RIFT chat | deferred | handoff R4 |
| 2026-12-14 | Render ahead (walk machines heard 2 blocks late; work ahead banked; a block started only if whole) | Built on arch/ahead behind fascia.ahead.AHEAD_L (0 = v0.59 byte for byte); bit-exact machine tests pass; load tests running; test build v0.60-t1 next | RIFT chat | open | docs/stability/ahead.md |
| 2026-12-14 | v0.59 STEAL | Gated (laptop run 4), published, tagged; the revert point for render ahead | RIFT chat | done | FIRMWARE.md |
| 2026-12-14 | Tester's 2-voice onset distortion (v0.58, SAFE/LOOSE; crackle on OFF) | A strike peak at ENTRY 20K: render ahead's acceptance case | RIFT chat | open | bench feedback/2026-12-14 |
| 2026-12-14 | Q-R-10 MAIN records nothing with USB | Likely stock's INT TO MAIN (RIFT auditor F56); a one-minute check on the owner's unit | owner | waiting on owner | to-do page |
| 2026-12-13 | JUNCTION hats/cymbals kept strike at half (F46) | Off: ducked a held ORGAN chord in the owner's pattern (jorgan); comes back another way | RIFT chat | deferred | TAKEN-v0.59 |
| 2026-12-13 | A held note that doesn't fit: pause (v0.59) or end | Paused until there's room; the owner's call | owner | waiting on owner | to-do D1 / v0.59 notes |
| 2026-12-11 | Steal victim | Oldest (owner's choice); the auditor recommends the quietest released | owner | waiting on owner (D1) | budget.md; auditor TODO |
| 2026-12-11 | FASCIA voices end at -80 dB instead of -100 dB | Needs a listen | owner | waiting on owner (D2) | auditor TODO |
| 2026-12-11 | Tail cut for released voices | 1 s, not 43 ms (D3) | RIFT chat | done | F18 |
| 2026-12-11 | MASTER TUNE | Not for RIFT (stays in DN2 mk2) | owner | decided | CLAUDE.md |
| 2026-12-09 | STRATA starts at DETH 127; FASCIA on the vibraphone | As decided | owner | done | CLAUDE.md |
| 2026-12-09 | Q-R-14 master VOLUME before/after the drive | A one-minute check on the owner's unit | owner | waiting on owner | to-do |
| 2026-12-08 | Q-R-13 fades on the 14-FM project (ENTRY 222K) | An average-load case: the budget fixes it; FUNC photos on FASCIA/SILT/SPALL tracks wanted | owner | waiting on owner | to-do |
| 2026-12-04 | Tester's v0.48 video (FASCIA silent on alternate MACHINE SEL picks) | Unreproduced; the owner checks on v0.56+ | owner | waiting on owner | to-do |

## Handoffs between the chats

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-15 | The owner's cross-chat review (S1-S3, R1-R6) | Every item decided in bench qa/TAKEN-handoff-2026-12-15.md | RIFT chat | done | the owner's handoff |
| 2026-12-13 | Tagging Discord users from the troubleshooting replies | Sent to the mk2 chat | RIFT chat | done | project doc HANDOFF-rift-to-dn2mk2-tagging-discord-users |
| 2026-12-13 | Link 12: the +Drive library export | Sent; mk2 replied | RIFT chat | done | HANDOFF-rift-to-dn2mk2-link-12 / REPLY |
| 2026-12-13 | mk2's v0.99 guard lessons | Received; weighed in RIFT's stage 2 | RIFT chat | done | HANDOFF-dn2mk2-to-rift-v099-guard-lessons |

## Process and tooling

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-15 | Test build versions X.Y-tN | modversion accepts -tN; the boot label shows it in capitals | RIFT chat | done (arch/ahead) | CLAUDE.md test builds |
| 2026-12-14 | ahead2 runner step in the gate | Two FASCIA voices in turn; clean at ENTRY 60k/100k/115k | RIFT chat | done (arch/ahead) | gate_sharc GROUPS |
| 2026-12-11 | RIFT auditor runs on triggers, never continuously | As decided | owner | done | HANDOFF-rift-stability-auditor-how-it-runs |

## Parked ideas

| Date | Item | Decision or state | Owner | Status | Source |
|---|---|---|---|---|---|
| 2026-12-14 | Rendering RIFT voices in the RTOS idle task | Declined for now: can't be emulated, register save unverified | RIFT chat | parked | docs/stability/ahead.md |
