# Handoff: the RIFT build session moves to Claude Code on the laptop (2026-12-18)

Written by the claude.ai RIFT build session (session 01C6My…) for the Claude Code session that takes over on the
owner's laptop. Read this whole file first, then CLAUDE.md's rules (they all still apply), then the bench's
`RESUME.md` (De-Pattern/DN2-Rift-bench). Where this file and RESUME.md disagree, the newer dated entry wins.

**One session at a time.** The claude.ai session has stopped working on RIFT. Do not push to a branch another
session is working on; if the owner reopens the claude.ai chat, one of you stops first.

## 1. The owner's standing instructions (his words, condensed; they override defaults)

- "Make this ultra stable, that is your one goal." Think big picture; don't repeat what failed.
- "Keep working without stopping." Never pause to ask. Make the best call, keep going, and put questions for him
  in the bench's `TODO-owner.md` (section 6) so he sees them when he comes back.
- "Back everything up and keep good notes of EVERYTHING in GitHub": what was done, how, what was removed, where the
  backup is. Push every branch at each commit; keep the bench's RESUME.md current; a replaced feature stays behind
  a switch.
- "We absolutely CANNOT risk anything that will harm my unit": no build reaches him without `CLEARED TO FLASH`
  from the full gate on that exact file (CLAUDE.md's shipping rule).
- Feature freeze until RIFT is stable (target about 2027-01-03, latest 2027-01-10). Fixes and the stabilization
  work only. Small player-facing fixes he asks for are fine (he asked for the two in section 3).
- One branch for the engine work, not one per engine: **`perf/engines`** (2026-12-18).
- Nothing public shows his name or email. Discord names and words stay in the bench. Commits are authored
  `De-Pattern <239624238+De-Pattern@users.noreply.github.com>`.

## 2. Where things stand

| what | where | state |
|---|---|---|
| v0.61 SEED | released 2026-12-17 (tag v0.61, source 35898c9c, builds `v0.61-SEED/`) | the current release |
| v0.62-t1 LEAN | TEST build, published 2026-12-17 22:45 ET (source 1745031c, builds `test/v0.62-t1-LEAN/`, patcher TEST) | the owner is to try it |
| **perf/engines** | **the working branch** (afea0e7a = perf/fascia-lean-t2 + the two recorder/pool fixes) | runner green on everything below; not gated |
| perf/fascia-lean, -f79, -t2 | the lean work's history (kept; don't delete) | archive/* copies pushed |
| audit/stability | the Stability Auditor's reports (`docs/audit/STABILITY-AUDIT.md`, `TO-BUILD.md`) | reports 1-36; every finding decided in `docs/qa/TAKEN-stability.md` |

What perf/engines holds since v0.62-t1 (each behind a switch; notes in `docs/stability/fascia-lean.md` and
`docs/qa/TAKEN-stability.md`):

1. F82 `F82_FLOOR_HARD`: a slot's first FASCIA note asked against HARD (starts on busier projects).
2. F84/F85: on GUARD OFF a FASCIA strike is asked nothing; the in-voice deadline holds the frame (`F84_OFF_MIN`,
   the dead raise removed). FSC_FIRST on.
3. Runner: `fretrig` runs SAFE and OFF; `gfloor` (b) pokes HARD with LIMIT.
4. The recorder's default file name counts on (REC006, REC007 ...) past the highest RECnnn in +DRIVE > RECORDED
   (`rec.c` `rec_default_name`).
5. A pool with no long names of its own shows each slot's +DRIVE library name (`link.c` `smp_longname_poll`,
   `lib_long`); the SAMP value shows a long name as `FILE.03` (`fmt.c` `f_samp`).

Runner evidence on t2 (0adc667f): fascia gfloor gmode fretrig fstress (A 0.517, B 0.795) fsingle gchord fkeep jorgan
grest stress all PASS (`/home/claude/lean/l8.sum` in the old container; re-run here). ColdFire steps on afea0e7a's
parent: preflight..overbridge, recorder, recflow, rectext, kbrec, samplist, stockname, pools, keepsamp all PASS.

**Hard limits to know:**

- `fascia.asm` is 162,546 bytes against its span's limit of 162,560 (14 free). Every guard or FASCIA change must
  pay its bytes back. The walk's other engines (SILT, ORGAN, LIGATURE, JUNCTION, CONTOUR, SPALL, STRATA, CHORUS)
  are in the same span, so slimming them frees room.
- `fstress` B (the gate's scene) is at 0.795 against 0.8: any instruction on a deadline-met block's path must be
  paid back there.

## 3. What comes next, in order

1. **Re-run here** the runner steps above on perf/engines and the ColdFire steps (the laptop is the reference).
2. **v0.62** when the owner has tried 0.62-t1 (or by 2026-12-20 if he hasn't said anything against it): perf/engines
   as v0.62 (VERSION 0.62, `gen_waverider_code.py`, the step-by-step runs, `rc/v0.62`, the release review (QA),
   the full gate, publish per CLAUDE.md). Drafts go in the bench's `drafts/`.
3. **The engine work on perf/engines** (the owner, 2026-12-17: "do this same type of work on all of our engines,
   including SMEAR"). The method that worked for FASCIA (`docs/stability/fascia-lean.md`):
   - profile first (the runner's `fprof`, `FPROF_LINES`; write an equivalent for each engine),
   - bit-exact speed-ups first (loop bodies in registers, counts in registers (`loop_r`), constants hoisted, L2
     instead of DDR, inline instead of leaf calls where the room allows), each checked by the engine's own runner
     step bit for bit,
   - model changes only behind a switch, with a measured likeness against today's model (the owner allowed it
     "if it's close enough in sound"),
   - order: **SILT first** (the largest: about 25 KB of the shared span, `_rt_s_render` 6,339 instructions; room is
     the binding limit), then ORGAN, JUNCTION, STRATA, SPALL, LIGATURE, CONTOUR; **SMEAR** (its own `smear.asm` and
     room) for DSP time.
   - After each engine: its runner steps, `fstress`, `stress`, a test build when a set is ready (`0.62-tN` or
     `0.63-tN`, announced as TEST per CLAUDE.md).
4. **The voice budget's stage 2** (the owner's decision: a note that does not fit steals the oldest voice with a
   short fade, as stock does): needs the room the engine work frees. Design notes in `docs/stability/budget.md` and
   the auditor's reports.
5. Open bugs: Q-R-28 (a track mono after FASCIA -> FM Tone, after a resample; the owner was asked whether it
   happens without the resample), Q-R-29 (the recorder's first PLAY take runs past R.LEN), the auditor's direction
   3 list (JUNCTION hats, Q-R-10, F11 click, ...).

## 4. How the work runs on the laptop

- **The gate:** run it locally (`DT2_SECTIONS=../sec111 python3 scripts/ship_gate.py ../Digitone_II_OS1.11.syx
  BUILD.syx`, about 6 hours, in the background) or through the bench as before (a branch `gate/vX.Y` with
  `gate-request.json` = `{"commit": "<sha>", "version": "X.Y"}`; the self-hosted runner picks it up; results on the
  bench's `gate-results/vX.Y`; status on DN2-Rift's `gate-status`). Don't run both at once on the same laptop.
- **The runner:** `<pypy> scripts/sharc_waverider_m5.py --image ../Digitone_II_OS1.11.syx --digikit
  ../digikit-wt-sharcemu --steps STEP`. One heavy SHARC job at a time. Regenerate the objects
  (`for g in fascia smear mverb smp perc ping; do python3 scripts/gen_${g}_asm.py; done; python3
  scripts/gen_waverider_sharc.py --assemble`) before any runner step after a source change.
- **The inputs** (never in git): `../Digitone_II_OS1.11.syx`, `../sec111/`, `../digikit/`, `../digikit-wt-sharcemu/`,
  the selas toolchain, a PyPy. The gate runner on this laptop already has them (its working folder's parent); the
  bench's `setup.sh` rebuilds them anywhere.
- **Publishing** needs push access to De-Pattern/DN2-Rift, De-Pattern/dn2mk2 (the patcher site) and the bench
  (`gh auth status`).

### The laptop's folders (from the gate's logs, 2026-12-17)

- `~/dn2/rift` (in the laptop's WSL Ubuntu) is **the gate runner's own checkout**: every gate run does
  `git checkout -f` and `git clean -fdx` there. **Never work in it.** Work in `~/dn2/rift-work` (a clone of its
  own), so `../` is the same `~/dn2/` with the inputs: `digikit/` (its `.venv/bin/python` runs the ColdFire steps),
  `digikit-wt-sharcemu/`, `pypy-venv/bin/python` (the SHARC runner), the stock file and `sec111/`.
- Setup in the new clone: `ln -s ../rift/00_Resources 00_Resources` (the stock distribution zip that
  `gen_waverider_code.py` reads), and `mkdir -p out/waverider && cp ../rift/out/waverider/m2_init_*.snap
  out/waverider/` (the runner's start snapshots).
- Git identity in the clone: `git config user.name De-Pattern` and `git config user.email
  239624238+De-Pattern@users.noreply.github.com`.
- The bench: clone it beside, as `~/dn2/dn2-rift-bench` (private: `gh auth status` must show access).

## 5. The other roles

- **The Stability Auditor** runs on its own schedule (13:47 and 19:47 New York time) and reads `TAKEN-stability.md`
  and the working branch. Its reports land on `audit/stability`. Read each new one, decide every finding in
  `TAKEN-stability.md`, and push. (The claude.ai session also fired it by hand when a stage landed; if this session
  has no tool for that, its twice-daily runs are enough.)
- **QA** writes the daily Discord assessment to the bench (`feedback/LATEST.md`); decide each item in
  `feedback/TAKEN-<date>.md` (CLAUDE.md's rules).
- The claude.ai project's docs (auditor reports as `claude/AUDIT-*`, DN2 mk2 handoffs `claude/HANDOFF-*`) can't be
  read from here. The auditor's reports are on its branch too; for a DN2 mk2 handoff, ask the owner to paste it.

## 6. Talking to the owner

- The claude.ai to-do page (a Claude Doc) can't be edited from here. Use the bench's **`TODO-owner.md`**: newest at
  the top, dated, plain words, what he needs to do or decide. Tell him in the terminal when something is ready.
- His open items now: try 0.62-t1 (tests in its announcement); the Q-R-28 question (section 3, item 5).
