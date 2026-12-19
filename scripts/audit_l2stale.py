"""Audit (2026-12-18, report 41): the L2 table copies against DDR that is wrong on the first blocks READY holds its
magic (58c3828d's l2stale, widened). Nothing in the DSP code is changed. Two copies exist: FASCIA's tables and the
walk's sine (fascia.program.tables_l2_copy, L2_REFRESH since 58c3828d) and the sample machines' reader coefficients
(sampler.program.tables_l2, copied once since v0.49, no refresh).

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_l2stale.py --repo . --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu --what fsc|smp [--flips 8] [--seed 1] [--zero 0] [--heal 4] [--nb 72]
        [--strikes 30,36,66] [--bit 30] [--pokekw BLOCK:VALUE] [--pokeflag BLOCK:VALUE] [--json OUT]

The DSP starts cold (the image's L2 as loaded), READY holding its magic, and the link's copy of the table in DDR
wrong from block 0: --flips N bits flipped at seeded places (--bit B: always bit B of the word; a part that kept most of its content over a short loss
of power or refresh), or --zero 1 the whole table zero. At block --heal the right words are back (the ColdFire's
tables sent again). --what fsc: a vibraphone on track 0 struck at --strikes; --what smp: ONESHOT's kick on track 0,
on the track from block 0, struck at --strikes. The control is the same frames with DDR right from the start.

Printed for each strike: the peak of its first 6 blocks and of the control's, and the largest difference from the
control over those blocks; at the end how many words of the L2 copy differ from the right table, the flag, and
FASCIA's refresh word. --pokekw / --pokeflag force FASCIA's refresh word / the copy's flag before a block (a poke
test); with them the words of L2 below the copy (the 64 before it) that changed are counted too.
The guard is as the snapshot has it (the entry is 0: no guard acts); this scene is about the tables only."""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(what=opt("--what", "fsc"), flips=int(opt("--flips", "8")), seed=int(opt("--seed", "1")), zero=int(opt("--zero", "0")),
         heal=int(opt("--heal", "4")), nb=int(opt("--nb", "72")), strikes=[int(x) for x in opt("--strikes", "30,36,66").split(",")],
         pokekw=opt("--pokekw", ""), pokeflag=opt("--pokeflag", ""), bit=int(opt("--bit", "-1")))
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_l2stale(init, sound, machines, *_):
    import random
    from dnfw.shft import live as SL_
    from dnfw.fascia import program as FPg
    a = AUD
    nb, strikes = a["nb"], tuple(a["strikes"])
    shipped = dsp.link_tables()
    def good_at(addr, n):
        off = addr - dsp.LINK_TABLES_DDR
        return [struct.unpack_from("<I", shipped, off + 4 * k)[0] for k in range(n)]
    flag = FPg.l2_tables_flag() if hasattr(FPg, "l2_tables_flag") else None
    if a["what"] == "fsc":
        _, at = SL_.tables_bytes()
        regions = [(dsp.FSC_TABLES_DDR, dsp.FSC_TABLES_L2, FPg.TABLE_WORDS),
                   (dsp.SHFT_TABLES_DDR + at["sin"], dsp.FSC_TABLES_L2 + 4 * FPg.TABLE_WORDS, FPg.SIN_WORDS)]
    else:
        n_ = len(SP.tables_bytes()) // 4
        regions = [(dsp.SMP_TABLES_DDR, dsp.SMP_TABLES_L2, n_)]
        flag_s = dsp.SMP_TABLES_L2 + 4 * n_
    good = [good_at(src, n) for src, _dst, n in regions]
    rnd = random.Random(a["seed"])
    bad = [list(g) for g in good]
    total = sum(n for _s, _d, n in regions)
    flipped = []
    if a["zero"]:
        bad = [[0] * len(g) for g in good]
    else:
        for _ in range(a["flips"]):
            w = rnd.randrange(total); bit = rnd.randrange(32) if a["bit"] < 0 else a["bit"]
            r_ = 0
            while w >= len(bad[r_]):
                w -= len(bad[r_]); r_ += 1
            bad[r_][w] ^= 1 << bit
            flipped.append((r_, w, bit))
    vib = (fsc_audition()["03_vibraphone"][0], 67.0, 1.0)
    ONE = SM.TYPE_OF["ONESHOT"]
    pk_kw = tuple(int(x, 0) for x in a["pokekw"].split(":")) if a["pokekw"] else None
    pk_fl = tuple(int(x, 0) for x in a["pokeflag"].split(":")) if a["pokeflag"] else None
    below0 = dsp.FSC_TABLES_L2 - 4 * 64

    def run(stale):
        b_now = {"b": 0}
        snap_below = {}

        def at_perc(r):
            b = b_now["b"]
            if b == 0:
                m2.poke(r.state, dsp.LINK_READY_DDR, SM.TABLE_MAGIC)
            if stale and b == 0:
                for (src, _d, n), w_ in zip(regions, bad):
                    for k in range(n):
                        m2.poke(r.state, src + 4 * k, w_[k])
            elif stale and b == a["heal"]:
                for (src, _d, n), w_ in zip(regions, good):
                    for k in range(n):
                        m2.poke(r.state, src + 4 * k, w_[k])
            if pk_kw and b == pk_kw[0] and flag is not None:
                snap_below["w"] = [m2.word(r.state, below0 + 4 * k) for k in range(64)]
                m2.poke(r.state, flag + 4, pk_kw[1] & 0xFFFFFFFF)
            if pk_fl and b == pk_fl[0] and flag is not None:
                m2.poke(r.state, flag, pk_fl[1] & 0xFFFFFFFF)

        def fb(b):
            b_now["b"] = b
            if a["what"] == "fsc":
                return fsc_frame(sound, machines, {0: vib}, trig=(0,) if b in strikes else ())
            f = base_frame(sound, machines, t0=ONE, overrides=smp_words(), note=0x3C00, trigger=b in strikes)
            return f.to_bytes()
        rr = run_blocks(init, fb, nb, extra_hooks={dsp.PERC_SW: at_perc})
        bufs = [list(rr["buffers"][b][0]) for b in range(len(rr["buffers"]))]
        st = rr["state"].state if rr.get("state") is not None else None
        diff = None; fl = None; kw = None; below = None
        if st is not None:
            diff = sum(1 for (_s, dst, n), g in zip(regions, good) for k in range(n) if (m2.word(st, dst + 4 * k) or 0) != g[k])
            fl = m2.word(st, flag if a["what"] == "fsc" else flag_s)
            kw = m2.word(st, flag + 4) if flag is not None else None
            if "w" in snap_below:
                below = sum(1 for k in range(64) if m2.word(st, below0 + 4 * k) != snap_below["w"][k])
        return rr["ok"], bufs, diff, fl, kw, below
    ok_c, c, dc, fc, kc, _ = run(False)
    ok_s, s, ds, fs, ks, below = run(True)
    rows = []
    for s_ in strikes:
        span = range(s_, min(s_ + 6, nb))
        pc = max((abs(x) for b in span if b < len(c) for x in c[b]), default=0.0)
        ps = max((abs(x) for b in span if b < len(s) for x in s[b]), default=0.0)
        dd = max((abs(x - y) for b in span if b < len(c) and b < len(s) for x, y in zip(s[b], c[b])), default=0.0)
        nonf = sum(1 for b in span if b < len(s) for x in s[b] if x != x or abs(x) == float("inf"))
        rows.append({"strike": s_, "peak_control": pc, "peak": ps, "max_diff": dd, "non_finite": nonf})
        print(f"    strike at block {s_}: control peak {pc:.5f}, here {ps:.5f}, largest difference {dd:.5f}" + (f", {nonf} non-finite samples" if nonf else ""), flush=True)
    print(f"    L2 copy at the end: {ds} words differ from the right table (control {dc}); flag {fs} (control {fc}); refresh word {ks} (control {kc})" + (f"; L2 words below the copy changed: {below}" if below is not None else ""), flush=True)
    AUD_RES.update({"rows": rows, "l2_words_wrong": ds, "l2_words_wrong_control": dc, "flag": fs, "kw": ks, "flipped": flipped, "returns": [ok_c, ok_s], "below_changed": below})
    return {"ok": True, "checks": {}, "numbers": AUD_RES}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_l2stale", "exec"), M.__dict__)
if hasattr(M, "step_l2stale"):
    setattr(M, "step_l2stale", M.step_aud_l2stale); step = "l2stale"
else:                                              # a tree before 58c3828d: flexlevel is a step the cold `init` reaches
    setattr(M, "step_flexlevel", M.step_aud_l2stale); step = "flexlevel"
try:
    rc = M.main(args + ["--steps", step, "--no-selmap", "--tag", "audL2"])
except Exception as e:                             # the runner's own summary of the step it thinks it ran
    print("    (after the scene:", type(e).__name__, e, ")"); rc = 0
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
