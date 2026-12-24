"""Does RIFT's runner hear every voice after stock's voice chain (sw 0x1c8ef1)?  (2026-12-23, report 66; DN2 mk2's
handoff "the runner heard only four voices".)  Read-only: nothing in the DSP code or the runner's files is changed.

Sixteen ORGAN voices (one panel, one note), all struck at block 2. Per track: the walk's own output (before the chain)
and the track buffer at the end of the dispatch (after it), peak over the run; the three per-voice states mk2 names
(the DC blockers: 0x24fa20 stride 0x60, 0x24f320 stride 0x70, 0x250160 stride 0x14) compared with voice 0's in the
init snapshot; the sixteen amp bytes at 0x254ba4.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_chain_voices.py --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--repair init|g14|both] [--json OUT.json] [--machine organ|kick]

--repair init : voice 0's words of those three states copied to the other fifteen (mk2's chain_init_repair)
--repair g14  : Types 3d and 4d get their second SIMD element one byte / short up (mk2's G14), applied here by
                patching sharc_dn2_fixups in memory, not on disk
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
REPAIR, OUT, MACH, NB = opt("--repair", ""), opt("--json", ""), opt("--machine", "organ"), int(opt("--nb", "8"))
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402
fx = M.fx
STATES = ((0x24FA20, 0x60), (0x24F320, 0x70), (0x250160, 0x14))

if REPAIR in ("g14", "both"):
    import inspect, textwrap
    fx.MEM_NO_COMPANION |= {"3d", "4d"}
    src = inspect.getsource(fx.Fixups)
    old = "            uy[idx] = Const((iv.value + 4) & 0xFFFFFFFF)\n"
    assert src.count(old) == 1
    new = ('            step = 4\n'
           '            if insn.type_name in ("3d", "4d"):\n'
           '                w = ACCESS_WIDTHS.get((F(f, "l"), F(f, "x"), F(f, "w"))) or ""\n'
           '                step = 1 if w.startswith("byte") else 2 if w.startswith("short") else 4\n'
           '            uy[idx] = Const((iv.value + step) & 0xFFFFFFFF)\n')
    src = src.replace(old, new)
    old2 = "            comp = fm._cureg_code(code) is not None\n"
    assert src.count(old2) == 1
    src = src.replace(old2, old2 + '            if step < 4 and F(f, "d"):\n                comp = True\n')
    fx._late = []
    _orig_load = None
    ns = fx.__dict__
    exec(compile(src, "Fixups_g14", "exec"), ns)
    print("    G14 patched in memory", flush=True)

SRC = r'''
def step_aud_chain(init, sound, machines):
    from dnfw.junction import bench as DB
    res = {}
    st0 = init.state if hasattr(init, "state") else init
    def w(st, a):
        return m2.word(st, a) or 0
    diff = {}
    for base, stride in AUD_STATES:
        first = [w(st0, base + 4 * i) for i in range(stride // 4)]
        diff[hex(base)] = [v for v in range(1, 16) if [w(st0, base + v * stride + 4 * i) for i in range(stride // 4)] != first]
        if AUD_REPAIR in ("init", "both"):
            for v in range(1, 16):
                for i, x in enumerate(first):
                    m2.poke(st0, base + v * stride + 4 * i, x)
    print(f"    init snapshot: voices whose state differs from voice 0's: {diff}", flush=True)
    if AUD_MACH == "organ":
        fb = lambda tr: og_frame(sound, machines, {t: (dict(STOP=4, R16=127, R8=127, R4=127), 60.0) for t in range(16)}, trig=tr)
    else:
        fb = lambda tr: dd_frame(sound, machines, {t: (DB.panel_knobs("KICK", **{**JN_PANEL, "PICK": 0}), 55.0) for t in range(16)}, trig=tr)
    amp = {}
    def at_end(r):
        amp[len(amp)] = [((m2.word(r.state, (0x254BA4 + v) & ~3) or 0) >> (8 * ((0x254BA4 + v) & 3))) & 0xFF for v in range(16)]
    rr = run_blocks(init, lambda b: fb(tuple(range(16)) if b == 2 else ()), AUD_NB, extra_hooks={dsp.PING_SW: at_end})
    pre = [max((abs(x) for b in range(len(rr["fsc"])) for x in ((rr["fsc"][b] or {}).get(t, {}).get("out") or [0.0])), default=0.0) for t in range(16)]
    post = [max((abs(x) for blk in rr["buffers"] for x in blk[t]), default=0.0) for t in range(16)]
    print(f"    ok {rr['ok']}  machine {AUD_MACH}  repair {AUD_REPAIR or 'none'}", flush=True)
    print("    track  walk's own out   after the chain", flush=True)
    for t in range(16):
        print(f"      {t + 1:2d}   {pre[t]:12.6g}   {post[t]:12.6g}", flush=True)
    print(f"    amp bytes 0x254ba4.. at the last block's end: {amp.get(len(amp) - 1)}", flush=True)
    AUD_RES.update(ok=bool(rr["ok"]), machine=AUD_MACH, repair=AUD_REPAIR, init_differs=diff, pre=pre, post=post,
                   heard_after=[t + 1 for t in range(16) if post[t] > 1e-6], amp_bytes=amp.get(len(amp) - 1))
    return {"ok": True, "checks": {}, "numbers": {}}
'''
RES = {}
M.AUD_RES, M.AUD_REPAIR, M.AUD_MACH, M.AUD_NB, M.AUD_STATES = RES, REPAIR, MACH, NB, STATES
exec(compile(SRC, "step_aud_chain", "exec"), M.__dict__)
M.step_fsingle = M.step_aud_chain
rc = M.main(args + ["--steps", "fsingle", "--no-selmap", "--tag", "audCHAIN"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(RES, indent=1))
sys.exit(0)
