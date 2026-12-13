# The auditor's log: what went in where, and why

Newest first. Everything the auditor commits is on `audit/stability` only. Nothing here changes the firmware:
the build session ports what it accepts by hand. To undo anything of the auditor's, revert the commit named.

## 2026-12-13

| time (ET) | commit | what | why | what it changes |
|---|---|---|---|---|
| 00:25 | `c986975`, `2e32e75`, `b9c4263`, `bd10e78`, `d57bff5`, `1349f87` and this one | **The pass that started 2026-12-12 21:49 ET** (a firing with no message, a minute after `c11096f`). Fifteenth report appended in five pushes (F41, F42, F43; `62240d2` checked; F38's fix checked in the model; the long task on v0.48's and v0.56's released files); `TO-BUILD.md`; `scripts/audit_post.py` gains `--words` (body A's peak and level, WATR's sums and gain, each block's output peak; read-only) and `--oafill`; `scripts/audit_reselect_slots.py` gains `--fsc` (FASCIA's own voice per held period) and `--gap`; `docs/audit/data/f40_driven_off_62240d2.json`, `f41_*`, `f42_*`, `f43_*`, `rescue_range_62240d2*.json`, `reselect_v048_alt_fsc.log`, `reselect_v056_alt_fsc.log`; the owner's to-do doc (item 7, item 10); this log. New since the last row: `62240d2`, `c11096f` on `stab/v0.58` (report 14, the correction and F40 decided: all taken or noted), and `65d42e7` (F39's port, seen at the end: read, not run). The container had restarted: the SHARC bench rebuilt at `62240d2` (10 minutes), then the ColdFire side (5 more, beside it), both released files booted. Scratch worktrees at `62240d2`, `ab72b69`, `b778442`, `1a6bdcf`, `f94aadf`, `79babb6`; one of them regenerated with `guard.FSTRIKE = False` and restored; nothing of them committed, nothing built. **The pass ended here.** Next pass: whatever answers F41 to F43 and the note on `65d42e7`; `emu_reselect.py` as ported, run once; `fdead` and the 30-patch sweep on the tip that then is (`--gmode 2` and `--gmode 0`, the setting named in every table); then the long task: the coupled alternate-pick scene with the frame made tight (the DSP's clock moved through `emu_coupled`'s `taps`, as `fsingle` does it) on v0.48's file, then v0.56's | the new commits checked in the runner; three findings from what they changed; the long task | two scripts' options, results; documents |

## 2026-12-12

| time (ET) | commit | what | why | what it changes |
|---|---|---|---|---|
| 21:50 | this one | **CORRECTION appended to the report and `TO-BUILD.md`:** `audit_post.py`'s default `--gmode 2` is GUARD OFF, not SAFE (the build session's note in `TAKEN-stability.md`); every table of reports 11 to 13 made with it is OFF's. The script now prints the setting. Re-measured on SAFE: F36 in v0.56 is OFF only; in `stab/v0.57` one block (+10,565); F40 late on OFF only. New since the row below: `b778442`, `079983e` (reports 12 and 13 decided: F35, F36, F38 taken, F37 moot), `1a6bdcf` on `stab/v0.58`: objects reproduce; snare wires on OFF: F35 gone, F40 still there. `docs/audit/data/gates_safe_*`, `gates_snare_k13_*_1a6bdcf.json`, `gates_v2snare_k13_safe_1a6bdcf.json`. **The pass ended here.** Next pass: **use `--gmode 0` unless OFF is meant, and name the setting in every table**; the build session's F35/F36 numbers and `RESCUE_PERIOD` on `1a6bdcf` or later (`audit_rescue_range.py` needs a `--tree` look at `live.RESCUE_PERIOD`); step f30; the sweep again on SAFE and OFF; then the long task as the 21:00 row has it | the auditor's own error; the newest commits | the script's label; documents; results |
| 21:40 | this one | **The second session's last row** (the scheduled 19:47 pass). Fourteenth report continued (every pick heard in the coupled scene with the smoother's model and the amp attack at 0; step f30 run on `c745e01` and `1a6bdcf`; A10); `TO-BUILD.md`; `scripts/audit_reselect_slots.py` gains `--frame-param`, `--poke-param`; `docs/audit/data/reselect_v056_dsp_smoother_model_hold40.log`, `..._attack0.log`, `f30_step_c745e01_vib_water_k13.log`, `f30_step_1a6bdcf_vib_water_k13.log`; this log. Read: `TAKEN-stability.md` at `079983e` (F35, F36, F38 taken; F37 moot), `b778442`, `1a6bdcf`. Step f30 run five times (two patches, K 1.3) in scratch worktrees at `c745e01` and `1a6bdcf`, nothing of them committed. **This session stopped here.** Next pass: whatever answers F39, F40, A10; f30 with two strikes if the build session has not run it; then the long task: FASCIA's own output after each pick (the runner's `fsc` tap inside `emu_coupled`, or a silent gap), then picks 18,19,18,20,18,0,18,2,18 on v0.48's file from `builds` and on v0.56. The bench as rebuilt this pass is in the row below and in "The auditor's bench"; each `--dsp` run of 4 picks at hold 8 is 17 minutes | the new commits checked with the build session's own step; the long task | one script's options, results; documents |
| 21:45 | `b2b706b`, `c3fc7b4` and this one | **The first session's row for its second pass** (the twelfth report's session; the row below is the other session's). Thirteenth report appended in two parts (`FSTRIKE` attacked; F38; an A9 follow-up that the fourteenth report corrects; then, after the fourteenth, the sweep and F40); `TO-BUILD.md`; `scripts/audit_rescue_range.py` (the model only); `audit_reselect.py` gains write hooks; `docs/audit/data/gates_sweep_table_tip.json`, `gates_snare_fine_*`, `rescue_range_*.json`, `reselect_v056_source.log`, `reselect_v056_callers.log`; this log. The 17:27 firing's message (the build session: report 11 decided, `3f66b31`; re-run the sweep, attack `FSTRIKE`, look at `RESCUE_RANGE`) reached this session at 19:20, after the twelfth report; this pass is its answer. The sweep: 330 runs, 100 minutes, on `ab72b69`. My push at 21:30 was refused (the fourteenth report was on the branch); I took the branch as it was and put my part after it, renumbering my finding to F40. Nothing forced. `c745e01` (step f30) not checked. **The pass ended here.** Next pass: whatever answers F35 to F40; `c745e01`'s step f30 against F35's table and F40's snare-wires entries; if checks go inside the post stage and after body A's modes, the sweep again (each patch: `audit_post.py --patch NAME --k 1.3 --entries 40000,70000,100000,120000,140000,160000 --nb 14`, then `--k 2 --entries 10000,40000,70000,95000,120000`); the long task as the row below has it. **If two sessions overlap again:** fetch `audit/stability` before each push and before numbering a finding | the firing's message answered in the runner and the model | one new read-only script, one script's hooks, results; documents |
| 21:00 | this one | **A second session, overlapping the thirteenth report's** (the scheduled 19:47 firing started fresh while the twelfth report's session went on with the 17:27 message; that session's own row is still to come). Fourteenth report appended (A9 answered and withdrawn, the thirteenth's reading of it corrected; F39); `TO-BUILD.md`; `scripts/audit_reselect_slots.py` (audit_reselect.py as of `d7005b7` plus every slot's word, the source-byte write hook, `--frames`, `--level`, `--smoother-model`, per-slot peaks; a file of its own so the two sessions do not collide); `docs/audit/data/reselect_v056_slots.log`, `reselect_v056_dsp_level6400.log`, `reselect_v056_dsp_smoother_model.log`, `smoother_halving_v056.json`; this log. No message. New since 19:25, as this session saw it: `c745e01` on `stab/v0.58` (step f30; not checked here, left to the next pass or the other session); `TAKEN-stability.md` unchanged; no reply doc; `gate-status`: v0.57's full gate cleared at 19:46 on `e1ac765`. The container had restarted: the bench rebuilt (ColdFire side 15 minutes, PyPy and the SHARC worktree 10 more beside it; selache not built, not needed), the released v0.56 file under test, nothing built. **The long task went on:** the frame word's source is per voice slot (A9 closed); the coupled scene's silence is stock's smoother under the halving EMAC (`emu_reselect.py` does not install the model `emu_coupled_flex` has); with the model copied into the audit script the frame carries the sound's values and a stock voice starts. **This pass ended here.** Next pass: whatever answers F35 to F39; `c745e01`'s step f30 against F35's table; then the long task: the long hold's result if not appended to the fourteenth report, why FASCIA stays at 1e-5 with the right frame (`tables_in`, the link's delivered count, FASCIA's buffers through the hold; `probe_tables_wait.py` on `stab/v0.58` may already say how long the tables take), then the alternate-pick scene on v0.48's file and on v0.56 | the long task (the LOG's 19:25 row) | one new read-only script, results; documents |
| 19:25 | `54f07b4`, `6dd9f9f`, `44f6cdc` and this one | Twelfth report appended (F35, F36, F37; A9); `TO-BUILD.md`; `scripts/audit_post.py` gains `--patch2/--swap`, `--panel/--panel2`, `--as-step`; `scripts/audit_reselect.py` (a logging copy of `emu_reselect.py`); `docs/audit/data/gates_*.json`, `reselect_v056_*.log`; this log. A firing at 17:28 ET, no message. New since the last row: `e1ac765` on `stab/v0.57`; `2e0ac81`, `32feaa9`, `1decc40`, `3f66b31`, `ab72b69` on `stab/v0.58`; `TAKEN-stability.md` (report 11 decided: F30 to F34 and the asks taken; F29 deferred); no reply doc. The SHARC bench rebuilt at `ab72b69` and used: objects reproduce, `test_guard_words` (4 passed), `audit_post.py` about 40 times on five trees (the tip; `FSTRIKE` off; `DEAD_GATES` and `FSTRIKE` off; `stab/v0.57`; v0.56), each its own scratch worktree under `/home/claude/dn2`, nothing of them committed. **The long task started:** the ColdFire emulator stands (below), `emu_machine_boot.py` passes on the released v0.56 file, `emu_reselect.py` runs with and without the DSP. **The pass ended here.** Next pass: whatever answers F35 to F37 and A9; the scene the build session adds for F30 (4) checked against F35's table; then the long task where it stopped: hook the writes to the frame's machine word (`FRAME_CF + 148 + 2t`) in `emu_coupled` and name the writer of 18 and of 2 (A9), then the same scene on v0.48's file from `builds`; and why no note is heard with `--dsp` (the stock FM DRUM is silent too: start from what `emu_coupled_thres.py` does to hear its tone). Known at the end of the pass (19:25): the word's one writer is stock's composer (near pc `0x40027582`, Unicorn's block pc; a0 `0x80003af0`, a1 `0x80005fcc` at the write), so the next step is a read hook in that block to find its source, then a write hook on the source. The runner's own `fsingle` on the tip: FAIL (ENTRY 160,000: 0 of 8) | the new commits checked in the runner; the long task | two scripts' options, one new read-only script, results; documents |
| 14:50 | `ba6f427` (script, data), `ed73607` (the report) and this one | Eleventh report appended (F30 to F34; the edge handoff's three asks answered); `TO-BUILD.md`; `scripts/audit_post.py`, `scripts/audit_post_sweep_table.py`; `docs/audit/data/post_*.json`; this log. The scheduled 13:47 pass, no message. New since the last row: `2aae4d4`, `05c5fd9`, `c275b15` on `stab/v0.57` (= `rc/v0.57`); `stab/v0.58` up to `ea95b48`; `TAKEN-stability.md` (F26, F27, F29, A8 decided; F29's fix then turned off by `05c5fd9`); the project doc `claude/HANDOFF-rift-to-stability-auditor-edge-2026-12-12.md` (three asks). The SHARC bench rebuilt at `ea95b48` (about 15 minutes) and used: `fsingle`'s number reproduced; the proposal emulated; all 30 audition patches swept; SILT and JUNCTION measured. Three scratch trees regenerated and restored (`EDGE_FASCIA = True`; `BUDGET_STRIKE = False`); nothing of them committed. **The pass ended here.** Next pass: whatever answers F30 to F34; then F30's table at other notes, velocities and VOICES, and SILT's and JUNCTION's heavier panels (`audit_post.py --scene s`, `j:KIND`); then the long task, still not started: the ColdFire emulator and the coupled harness (digikit's patched Unicorn, the bench's boot ladder snapshots, the m68k toolchain; `setup.sh` from its uv section on). To reach it, start it first, beside the SHARC bench | the questions put to the auditor, answered in the runner | two new read-only scripts and results; documents |

## 2026-12-11

| time (ET) | commit | what | why | what it changes |
|---|---|---|---|---|
| 23:05 | this one | This row; the tenth report's times corrected (it was written as 23:50 with a 35-minute bench rebuild; the container's clock says 23:00 and about 15 minutes). The firing's message (the build session, fired 21:58 ET: rc/v0.57 at `419394f`, please check BUDGET part 1 as shipped, a UNIT RISK first) reached the session after the pass it started had ended. That pass is its answer: no UNIT RISK found in part 1 (tenth report); F29 is v0.56's rule. Nothing new on `stab/v0.57` or `rc/v0.57` since; `qa/v0.57` (QA's review, `f27b49e`) is QA's and was not read. **Stopped.** Next pass: as the row below | a second delivery of the same firing: nothing new to check | documents only |
| 23:00 | `acc2cc4` (script, data) and the next (documents) | Tenth report appended; `TO-BUILD.md` (the edge check, F29); `scripts/audit_f23_edge.py`; `docs/audit/data/f23_edge_k3.json`, `f23_edge_spall_k45.json`, `f23_edge_rest_k3.json`, `f23_edge_rest_k3_quarter.json`; this log. A firing at 21:59 ET with no message; new since the last row: `fc38361`, `b2f3d5f`, `419394f` on `stab/v0.57`, and `rc/v0.57` at `419394f`; `TAKEN-stability.md` unchanged (F26, F27, A8 undecided); no reply doc. The SHARC bench rebuilt at `419394f` (22:00 to 22:15) and used: the objects reproduce, `test_guard_words` (4 passed), the edge script five times. F29's fix tried in the scratch tree only, restored. **The pass ended here.** Next pass: whatever answers F26, F27, F29; LIGATURE, SILT and FASCIA in the edge scene if the step has not grown; then the long task, still not started: the ColdFire emulator and the coupled harness (digikit's patched Unicorn, the bench's boot ladder snapshots, the m68k toolchain; `setup.sh` from its uv section on). To reach it, start it first, beside the SHARC bench (about 15 minutes) | the new commits checked in the runner | one new read-only script and results; documents |
| 21:20 | this one | F26's suggested rule tried in the scratch tree (not committed to `src`): the diff and two runs appended to the ninth report; `audit_quiet_n.py` gains `--skips N`; `docs/audit/data/quiet_n_fall_*.json`; `TO-BUILD.md`; the to-do reference corrected (item 8). **The pass ended here.** Next pass: the 20:35 row's list (F28's scene dropped) | to hand the build session a measured fix, as with F16 | the script's new option; documents |
| 20:50 | this one | F28 withdrawn in the ninth report and `TO-BUILD.md`; this row | the auditor's own error: the sample machines run before the walk, not after (found while setting up F28's scene). **Next pass:** as the row below, without F28's scene | documents only |
| 20:35 | this one | Ninth report appended; `TO-BUILD.md` (F26, F27, F28, A8); `scripts/audit_quiet_n.py`, `scripts/audit_jorgan_tail.py`; `docs/audit/data/quiet_n_one_skip.json`, `jorgan_tail_budget_{off,on,on_no_growth}.json`; this log. Read `stab/v0.57` up to `a7b3918` (`39df58a`, `1153211`, `31be9f2`, `3f86e90`, `a7b3918`) and `TAKEN-stability.md` (F1 to F25, A6, A7 decided). The SHARC bench rebuilt (below) and used: both scripts, `test_guard_words` (4 passed), the generators (objects reproduce). **Stopped here; next pass:** check whatever answers F26 to F28; then F28's scene (one ONESHOT track in `jorgan`, BUDGET off and on) if the build session has not run it; then the long task, not started: the ColdFire emulator and the coupled harness (digikit's patched Unicorn, the bench's boot ladder snapshots, the m68k toolchain; `setup.sh` from its "uv" section on) | the scheduled 19:47 pass: the new commits checked in the runner | two new read-only scripts and results; documents |
| 15:40 | `658f802` and the next (the time corrected) | Eighth report appended; `TO-BUILD.md` (F23, F24, F25, A7); this log. Nothing new on `stab/v0.57` since `d28ac6f`; the firing's message asked for budget stage 1 (`budget.md` at `fe74380`) to be attacked before it is built | the question put to the auditor, answered from the text and `guard.py`; nothing ran | documents only |
| 15:35 (the container's clock; the rows below were written an hour ahead) | this one | Seventh report appended; `TO-BUILD.md` (F21, F22, A6); this log. Read `stab/v0.57` up to `d28ac6f` (`f136560`, `68ad714`, `fe74380`, `d28ac6f`) and `TAKEN-stability.md` (F1 to F20 all decided). Ran `test/test_guard_words.py` only; no runner scene, the bench was not rebuilt | the firing's pass: the port of F15, F16, F18, F19 checked; two findings on what changed | documents only |
| 16:25 | this one | This row only | The way the audit runs changed (project doc `claude/HANDOFF-rift-stability-auditor-how-it-runs-2026-12-11.md`, written by the build session at the owner's request, 15:05 ET): one bounded pass per firing of the scheduled task "RIFT stability audit pass", no self-scheduled wake-ups, no new areas while more than 8 findings await a decision. The auditor's own 45-minute follow-up was replaced with that notice; the coupled-emulator pass was not started. Nothing was unpushed. | nothing; the auditor now waits for a firing |
| 16:20 | `c1b2880` | Sixth report appended; F18's heading marked CONFIRMED; `TO-BUILD.md`; this log | F18 reproduced; the ColdFire reading | documents only |
| 16:20 | previous | `scripts/audit_quiet_rest.py`, `docs/audit/data/quiet_rest_*.json` | F18's reproduction and its held-note control | a new script and results |
| 15:40 | `8b7a99d` | Fifth report appended; `TO-BUILD.md`; this log | F19, F20, the check of four build commits | documents only |
| 15:40 | previous | `scripts/audit_fascia_voice_life.py`, `scripts/audit_fascia_tail_cost.py`, their data | F20's measurements | new scripts and results |
| 15:10 | `6b1a5f7` | `guard.py`: `TAIL_R1` moved from `0x2DE170` to `0x2DE17C` | F19: the build session's `e182426` had taken `0x2DE170` for `DROPS` | still nothing while `TAIL_TWO` is off; the earlier commit `70d37d9`'s F16 must not be ported with the old word |
| 14:45 | `0b4bc4a` | Fourth report appended; F3 and F14 headings marked CORRECTED; `TO-BUILD.md`; this log | the auditor's own error on the stock entry at light load; F17, F18 | documents only |
| 14:45 | previous | `scripts/audit_fixed_cost.py`, `scripts/audit_tail_steps.py`, `audit_mswitch_tail.py` results at `--entry 30000`; data | F17; the machine change's effect on the stock side; the correction's evidence | new scripts and results |
| 14:10 | `70d37d9` | Third report appended; `TO-BUILD.md` entry; this log | F16 written up | documents only |
| 14:10 | previous | `scripts/audit_long_frame.py` gains `--frames N` and models `TAIL_TWO`; `docs/audit/data/tail_two_*.json` | to test F16 against a load that stays | the script's check is now "LIMIT stays above the entry"; it fails on today's rule by design |
| 14:10 | before that | `src/dnfw/perc/guard.py`: `TAIL_TWO = False`, `TAIL_R1`, three instructions in `tail_limit` behind the switch | F16: one long frame must not set TAIL | **nothing while the switch is off** (`perc.asm` regenerates byte for byte). To undo: revert that commit |
| 13:45 | `b9a15a4` | Second report appended to `STABILITY-AUDIT.md`; `TO-BUILD.md` entry; this log | F14 (the long frame reproduced in the runner), F15 (stale footprint baseline), the stock footprint trace | documents only |
| 13:45 | previous | `scripts/audit_mswitch_tail.py`, `docs/audit/data/mswitch_tail*.json` | the reproduction behind F14 | a new script and its results; imports the runner, replaces nothing in it on disk |
| 13:45 | before that | `scripts/audit_long_frame.py`, `docs/audit/data/f3_long_frame.json`, `stock_footprint_stock_step.json` | F3's recursion checked against the DSP; stock's traced footprint | a new script and results |
| 13:05 | `0173a13` | `docs/audit/TO-BUILD.md` | check of `48ebda1`, `05ec992`; F13; A1 to A3 | documents only |
| 12:57 | `e8d3ba8` | `scripts/audit_static_addrs.py` | F8's static half | a new read-only script |
| 12:57 | `dc823ee` | `docs/audit/STABILITY-AUDIT.md` | the first report, F1 to F12 | documents only |

## The auditor's bench (not in git)

Set up 2026-12-11 13:15 ET under `/home/claude/dn2` in the auditor's cloud session, by the bench's `setup.sh` pins,
SHARC side only:

- `rift`: a worktree of DN2-Rift at `stab/v0.57` (`05ec992`), read only.
- `digikit` at `21b38b9`, `digikit-wt-sharcemu` at `6f812e9`; PyPy 3.11.15 with the bench's `pypy-freeze.txt`.
- Stock files from the owner's project, sha256 checked against the bench's `manifest.sha256`: Digitone II 1.11,
  Digitakt II 1.17 (its section 7), Machinedrum 1.63 (flash image), Monomachine 1.32B. They stay outside every
  repository.
- The bench's `m2_init` snapshots and goldens copied in.
- selache at the bench's pin (`2b26d3b`), built with cargo, linked at `/root/selache-target/release/selas` where
  the scripts look for it. With it `gen_waverider_sharc.py --assemble` reproduces every object unchanged.
- Not set up: the ColdFire emulator (patched Unicorn, snapshots) and the m68k toolchain. So no ColdFire step, no
  build and no gate can run here, and none is meant to.
- A DSP change is tried in the scratch worktree only (`/home/claude/dn2/rift`, restored with `git checkout .`
  afterwards); what is committed to `audit/stability` has every switch off.

Commands used:

    cd /home/claude/dn2/rift
    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_long_frame.py \
        --repo . --image ../Digitone_II_OS1.11.syx --blocks 24 --json OUT.json            # 43 s
    ... scripts/audit_mswitch_tail.py --repo . --image ../Digitone_II_OS1.11.syx --blocks 80 --json OUT.json   # 3 min
    ... scripts/audit_mswitch_tail.py ... --blocks 40 --spike 300000 --cases spike
    ... scripts/sharc_memmap.py --out OUT.json --image ../Digitone_II_OS1.11.syx --steps stock --no-selmap   # 5 min

**The ColdFire side (added 2026-12-12 17:45 to 18:00 ET; about 10 minutes beside the SHARC bench):**

- `apt-get install gcc-m68k-linux-gnu gcc-13-m68k-linux-gnu cpp-13-m68k-linux-gnu binutils-m68k-linux-gnu cmake
  python3.12 python3.12-venv git-lfs`.
- `cd digikit && uv sync --frozen --python /usr/bin/python3.12`; the bench's `emulator/libunicorn.so.2` copied over
  the venv's (the patched Unicorn is not rebuilt); `python -m emu.unicorn_compat` and the bench's
  `tools/emac_fractional_probe.py` pass.
- `setup.sh`'s `/mnt/d/01_Code/Z_Personal` links (digikit-up, the scripts, the stock .syx); the `emu/` fingerprint
  checked (`0a0bc6ed92e55d85`).
- `digikit/out/snapshots/dn2-1.11/`: the bench's `snapshots/dn2-1.11/*`, `.ladder.json`, and
  `snapshots/candidates/ui800M-v014.snap`.
- The build under test: `git show origin/builds:v0.56-TAPE/RIFT_v0.56_TAPE_OS1.11.syx` into `/home/claude/dn2/rel56/`
  (sha256 checked against its gate record), its section 3 and stock's unpacked with `dnfw.firmware.load` (as
  `ship_gate.py` does) into `rel56/build/` and `rel56/stock_section_3_MAIN_OS.bin`. Never committed.
- A worktree at the build's source (`rift56` at `79babb68c`), `emu_reselect.py` copied in.

Commands:

    cd /home/claude/dn2/rift56
    export DT2_SYX=/home/claude/dn2/Digitone_II_OS1.11.syx DT2_SECTIONS=../sec111 \
           DT2_MAIN_IMG=../sec111/section_3_MAIN_OS.bin DNFW_EMU_FLAGS='{"weakptr": false}'
    ../digikit/.venv/bin/python -u scripts/emu_machine_boot.py --build ../rel56/build \
        --stock ../rel56/stock_section_3_MAIN_OS.bin --snapshot ../digikit/out/snapshots/dn2-1.11/boot400M.snap \
        --types 29,28,...,5 --out ../rel56/machines-boot.snap --json ../rel56/machines-boot.json      # 6 min
    ../digikit/.venv/bin/python -u scripts/audit_reselect.py --build ../rel56/RIFT_v0.56_TAPE_OS1.11.syx \
        --snapshot ../rel56/machines-boot.snap --stock ../Digitone_II_OS1.11.syx --picks 2,18,0,19,2 --hold 6   # 12 min
    ../pypy-venv/bin/python -u scripts/audit_reselect.py ... --dsp --picks 2,18,0,18 --hold 8             # 15 min

Run them in the background (a foreground call is cut at 10 minutes). The PyPy runner holds 2.6 GB; the ColdFire
emulator alone under CPython about 0.2 GB, so the two can run together.

The container restarts now and then and loses this bench; the list above rebuilds it in about forty minutes
(rebuilt 2026-12-11 19:55 to 20:10 ET at `a7b3918`: PyPy's Unicorn wheel alone builds for five minutes; selache's
pinned commit needs `git fetch origin 2b26d3b75c53063575bc5c820fa0d38879335187` after the clone; the stock files
come from the owner's project with the Projects tool; goldens and `m2_init` snapshots from the bench repo).

**Rebuilt again 2026-12-12 21:52 to 22:20 ET, and what was quicker this time.** One script for the SHARC side
(the stock files with the Projects tool, the goldens, `export_sections_for_digikit.py` and `dnfw extract` run from
the RIFT worktree itself, digikit and its SHARC worktree, the PyPy venv, selache): 10 minutes, most of it PyPy's
Unicorn wheel. The ColdFire side beside it: 5 minutes; the bench's archived `emulator/libunicorn.so.2` goes over
BOTH venvs' copies (digikit's CPython one and `pypy-venv/lib/pypy3.11/site-packages/unicorn/lib/`), since the
coupled scene with `--dsp` runs the ColdFire under PyPy. `emu_machine_boot.py` on a released file: 6 minutes
(`--types` is `sorted(coldfire.NEW_TYPES, reverse=True)` of that file's own source tree). One coupled pick with
the DSP (3 + 6 + 8 periods): 2 to 2.5 minutes. A cell of `audit_post.py` (14 blocks): 20 to 25 s; 34 blocks: 45 s.
The runner's `fascia` step: 12 minutes; `fsingle`: 4; `contour`: over 10 (stopped).

    # the alternate-pick scene on a released file, FASCIA's own voice read (this pass)
    cd /home/claude/dn2/rift48        # a worktree at the file's source commit, audit_reselect_slots.py copied in
    ../pypy-venv/bin/python -u scripts/audit_reselect_slots.py --build ../rel48/RIFT_v0.48_METAL_OS1.11.syx \
        --snapshot ../rel48/machines-boot.snap --stock ../Digitone_II_OS1.11.syx --dsp --smoother-model \
        --frame-param 81=0000 --fsc --picks 18,19,18,20,18,0,18,2,18 --hold 6 --gap 8        # 22 min
    # F43's band, F42's burst, F41 (in a worktree at the tip, audit_post.py copied in)
    ... scripts/audit_post.py --patch 01_tubular_bell --k 1.3 --gmode 0 --tail 328000 --nb 34 --entries 110000,122000,134000
    ... scripts/audit_post.py --patch 30_water_glass --k 1.3 --gmode 2 --words 1 --e0 165000 --rise 3 --entries 60000
    ... scripts/audit_post.py --patch 23_bowed_string_resin --panel BEND=100 --k 1.3 --gmode 2 --words 1 --e0 190000 --rise 6 --entries 60000 [--oafill 4]

