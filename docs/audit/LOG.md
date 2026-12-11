# The auditor's log: what went in where, and why

Newest first. Everything the auditor commits is on `audit/stability` only. Nothing here changes the firmware:
the build session ports what it accepts by hand. To undo anything of the auditor's, revert the commit named.

## 2026-12-11

| time (ET) | commit | what | why | what it changes |
|---|---|---|---|---|
| 13:45 | this one | Second report appended to `STABILITY-AUDIT.md`; `TO-BUILD.md` entry; this log | F14 (the long frame reproduced in the runner), F15 (stale footprint baseline), the stock footprint trace | documents only |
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
- Not set up: the ColdFire emulator (patched Unicorn, snapshots), the m68k toolchain, selache. So no ColdFire
  step, no build and no gate can run here, and none is meant to.

Commands used:

    cd /home/claude/dn2/rift
    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_long_frame.py \
        --repo . --image ../Digitone_II_OS1.11.syx --blocks 24 --json OUT.json            # 43 s
    ... scripts/audit_mswitch_tail.py --repo . --image ../Digitone_II_OS1.11.syx --blocks 80 --json OUT.json   # 3 min
    ... scripts/audit_mswitch_tail.py ... --blocks 40 --spike 300000 --cases spike
    ... scripts/sharc_memmap.py --out OUT.json --image ../Digitone_II_OS1.11.syx --steps stock --no-selmap   # 5 min

The container restarts now and then and loses this bench; the list above rebuilds it in about ten minutes.
