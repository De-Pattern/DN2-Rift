"""`dlall` with the crowded word set before the walk to "room" (report 70, F130): on `31775e6c` every SILT and FASCIA 2 note in the walk is LIGHT, so
dlall's rows for them are a LIGHT voice's. This runs the gate's own step with one more hook: at SMEAR's entry (before the walk, after the sampler's
end_mark) OURS_END is set so that if_crowded finds AUD_SPARE (default 300,000) left: the note is struck in full, as it will be once LIGHT acts only
when the frame is crowded. Nothing in the tree changes.

    DLALL_ONLY=SILT DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_dlall_full.py --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import os, sys
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
from dnfw.perc import guard as G  # noqa: E402
SPARE = int(os.environ.get("AUD_SPARE", 300_000))
_run = M.run_blocks


def room(r):
    lim, per, m0 = (M.m2.word(r.state, a) or 0 for a in (G.LIMIT, G.PERIOD, G.MARK0))
    M.m2.poke(r.state, G.OURS_END, (m0 - per + lim - SPARE) & 0xFFFFFFFF)


def run_blocks(init, frames, blocks, extra_hooks=None, i7=None):
    hooks = dict(extra_hooks or {})
    assert M.dsp.SMEAR_SW not in hooks, "the step has its own hook there"
    hooks[M.dsp.SMEAR_SW] = room
    return _run(init, frames, blocks, extra_hooks=hooks, i7=i7)


M.run_blocks = run_blocks
M.main(args + ["--steps", "dlall", "--no-selmap", "--tag", "audDLF"])
