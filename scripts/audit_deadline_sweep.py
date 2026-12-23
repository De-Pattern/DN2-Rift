#!/usr/bin/env python3
"""sweep.py NAME SCENE STAMP GMODE D_LIST [extra args]: one audit_post run, a voice on track 0 struck on a roomy block, then
(from block 5) reached D cycles before HARD with its WHOLE and COST words forced to 3,000 before each block (emulator memory
only: the guard lets it in as it would a voice whose cost rose in the note). report 64.
Run from the scratch worktree with DT2_SECTIONS=../sec111 PYTHONPATH=src; stamps: FASCIA 1, ORGAN 2, SILT 3, JUNCTION 5, CONTOUR 6, SPALL 7, STRATA 10.
scripts/audit_deadline_table.py OUT.json prints the table."""
import subprocess, sys
name, scene, stamp, gmode, dl = sys.argv[1:6]
extra = sys.argv[6:]
HARD, OFF = 317914, int(dict(zip(extra[::2], extra[1::2])).get("--off", 31300))
if "--off" in extra:
    i = extra.index("--off"); del extra[i:i + 2]
ents = ",".join(str(HARD - OFF - int(d)) for d in dl.split(","))
nb = 12
poke = ",".join(f"{w}:{b}:3000" for b in range(5, nb) for w in ("WHOLE", "COST"))
import os, pathlib
out = pathlib.Path(os.environ.get("AUD_OUT", "../out"))
cmd = [os.environ.get("AUD_PY", "../pypy-venv/bin/python"), "-u", "scripts/audit_post.py", "--repo", ".", "--image", "../Digitone_II_OS1.11.syx", "--k", "1.28",
       "--scene", scene, "--gmode", gmode, "--nb", str(nb), "--every", "16", "--e0", "1", "--rise", "5",
       "--entries", ents, "--poke", poke, "--poke-stamp", stamp, "--dump", str(out / f"{name}.dump.json"), "--json", str(out / f"{name}.json")] + extra
sys.exit(subprocess.call(cmd))
