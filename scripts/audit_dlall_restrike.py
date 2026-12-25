"""dlall's cut put on a retrigger (report 72, 2026-12-24; wip/t15 d3096da2 = rc/v0.62-t15 516e4d52's DSP).

The gate's `dlall` strikes at block 2 and again at 24 and cuts the note at block 12 (ringing) and at block 2 (a strike from silence). It never cuts
the blocks of the second note's arrival, where FASCIA 2's cut line (fascia2.program.MET_LINE, 7f8c9192) starts from `yl`, the last sample of the
last block the voice ran. This is the step's own source with two more cut blocks: 24 (the retrigger's block: the old note's fade) and 25 (the new
note's strike block), each at the voice's first, middle and last own check; the "no step into the cut block" check is run on both and the step is
printed. Everything else is the step's.

    AUD_EXACT=1: DLALL_ONLY's names whole, not prefixes.

    DLALL_ONLY="F2 BAR" DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_dlall_restrike.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import inspect, os, sys, textwrap
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
src = textwrap.dedent(inspect.getsource(M.step_dlall))


def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (src.count(a), a)
    src = src.replace(a, b)


rep('for what, at in (("ringing", ring), ("strike", 2)):', 'for what, at in (("retrigger block", again), ("retrigger strike block", again + 1)):')
rep("(at == 2)", "(at in (2, again, again + 1))", 2)
rep('if G.CUT_FADES and what == "ringing" and not', 'if G.CUT_FADES and not')
rep('''                print(f"    dlall {tag}: KILLS {kills}, {left} cycles to the walk's end, peaks {[round(x, 3) for x in pk[max(0, at - 1):at + 4]]}", flush=True)''',
    '''                print(f"    dlall {tag}: KILLS {kills}, {left} cycles to the walk's end, peaks {[round(x, 3) for x in pk[max(0, at - 1):at + 4]]}", flush=True)
                if ok:
                    print(f"      AUD the last sample before the cut block {w[at - 1][-1]:.5f}, the cut block's first {w[at][0]:.5f}, last {w[at][-1]:.5f}; "
                          f"uncut: {w0[at - 1][-1]:.5f}, {w0[at][0]:.5f}; the uncut note's largest own step there "
                          f"{max(abs(y - x) for b_ in w0[at - 4:at + 4] for x, y in zip(b_, b_[1:])):.5f}; the block after: first {w[at + 1][0]:.5f}", flush=True)''')
rep("nb, again, ring = (72, 44, 38) if name.startswith(\"SILT\") else (30, 24, 12)", "nb, again, ring = (72, 44, 38) if name.startswith(\"SILT\") else (34, 24, 12)")
if os.environ.get("AUD_EXACT"):                              # DLALL_ONLY's names taken whole, not as prefixes
    rep('if only and not any(name.startswith(x) for x in only.split(",")):', 'if only and name not in only.split(","):')
ns = dict(M.__dict__)
exec(compile(src, "step_dlall_restrike", "exec"), ns)
M.step_dlall = ns["step_dlall"]
M.main(args + ["--steps", "dlall", "--no-selmap", "--tag", "audRS"])
