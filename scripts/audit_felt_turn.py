"""The Stability Auditor (2026-12-30, report 93): FELT (0.62-t20's filter, the DSP's number 7) when a sounding track's filter type is changed.

FELT keeps its four states in Lowpass 4's record (S[9..12]) divided by T (about 52 times a stock state's size) and its last coefficients in
S[5..8], S[17], S[18]. The runner's scene `felt` changes Lowpass 4 and FELT by turns and asks only "finite, peak under 4" (a full-scale voice
is about 0.1 there). This plays one stock FM track (the scene's own frame) and prints, block by block, the peak of the track's buffer and
the record's words at FELT's entry, for: FELT alone, Lowpass 4 alone, Lowpass 4 -> FELT, FELT -> Lowpass 4, at two FREQs and RESO 0 and 127.

Nothing in the DSP code is changed; nothing is built. Read-only on the tree.

    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_felt_turn.py --image ../Digitone_II_OS1.11.syx \
        --digikit ../digikit-wt-sharcemu [--json OUT.json]
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
NB = int(opt("--nb", "16"))
CASES = [tuple(int(v) for v in c.split(":")) for c in opt("--cases", "100:127,100:0,60:127,60:0,30:127").split(",")]
ONLY = opt("--only", "")
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_felt(sound, machines, snap, m2mach, dk):
    built = dsp.section7(m1.dn2_section7(m4.IMAGE))
    init = init_on(snap, m2mach, Image(dk, built))
    NB, res = AUD["nb"], {}
    LP4, FE = 1, dsp.FELT_TYPE
    def play(name, types, freq, reso):
        rec = []
        def frame(b):
            return FR.init_frame(sound, 1, cf_filter=types(b), trigger=b == 0,
                                 track0={**machines.get(1, {}), 67: freq * 256, 68: reso * 256, 69: 0x5000, 79: 0}).to_bytes()
        def enter(r):
            st = r.state
            s = (m2.word(st, m2.word_reg(r, "I6") - 20) + m2.word_reg(r, "I11")) & 0xFFFFFFFF
            rec.append([V.bits_f32(m2.word(st, s + 4 * k) or 0) for k in (5, 9, 10, 11, 12, 17, 18)])
        kept = []
        def leave(r):
            if len(kept) < len(rec):
                st = r.state
                kept.append([m2.word(st, rec_at[-1] + 4 * k) or 0 for k in range(5, 19)])
        rec_at, at_in, xin = [], [], []
        def enter2(r):
            enter(r)
            st = r.state
            s = (m2.word(st, m2.word_reg(r, "I6") - 20) + m2.word_reg(r, "I11")) & 0xFFFFFFFF
            rec_at.append(s)
            xin.append({"G": V.bits_f32(m2.word(st, s + 4) or 0), "k": V.bits_f32(m2.word(st, s + 56) or 0),
                        "x": m2.floats(st, m2.word_reg(r, "I5"), 32)})
            at_in.append([m2.word(st, s + 4 * k) or 0 for k in range(5, 19)])
        r = run_blocks(init, frame, NB, extra_hooks={dsp.FELT_SW: enter2, dsp.FILTER_LOOP[0]: leave})
        moved = []
        for b in range(1, min(len(kept), len(at_in))):
            d = [5 + k for k in range(14) if kept[b - 1][k] != at_in[b][k]]
            if d:
                moved.append((b, d, [V.bits_f32(kept[b - 1][k - 5]) for k in d], [V.bits_f32(at_in[b][k - 5]) for k in d]))
        print(f"   {name}: FELT blocks {len(at_in)}; the record's words 5..18 that differ between FELT's exit and its next entry: "
              + (str(len(moved)) + " blocks; first " + str(moved[:2]) if moved else "none"), flush=True)
        if not r["ok"]:
            print("  ", name, "HALT", r.get("halt")); res[name] = {"halt": str(r.get("halt"))}; return
        pk = [max(abs(x) for x in b[0]) for b in r["buffers"]]
        step = [max(abs(b[0][i] - b[0][i - 1]) for i in range(1, 32)) for b in r["buffers"]]
        res[f"{name} {freq}:{reso}"] = {"types": [types(b) for b in range(NB)], "peak": pk, "step": step, "felt_entries": rec, "moved_between_blocks": moved, "felt_in": xin,
                     "out": [list(b[0]) for b in r["buffers"]]}
        print(f"   {name:34s} FREQ {freq} RESO {reso}: peak a block " + " ".join(f"{x:.4f}" for x in pk), flush=True)
        print(f"   {'':34s} largest step between samples " + " ".join(f"{x:.4f}" for x in step), flush=True)
        for k, w in enumerate(rec[:3]):
            print(f"      FELT's entry {k}: S[5] {w[0]:.4g} states S[9..12] {w[1]:.4g} {w[2]:.4g} {w[3]:.4g} {w[4]:.4g} S[17] {w[5]:.4g} S[18] {w[6]:.4g}", flush=True)
    h = NB // 2
    for freq, reso in AUD["cases"]:
        play("FELT alone", lambda b: FE, freq, reso)
        if AUD["only"]:
            play("Lowpass 4 alone", lambda b: LP4, freq, reso)
            continue
        play("Lowpass 4 alone", lambda b: LP4, freq, reso)
        play("Lowpass 4 -> FELT at block %d" % h, lambda b: LP4 if b < h else FE, freq, reso)
        play("FELT -> Lowpass 4 at block %d" % h, lambda b: FE if b < h else LP4, freq, reso)
    AUD_RES.update(res_all := res)
    return {"ok": True, "checks": {}, "numbers": {}}
'''
RES = {}
M.AUD, M.AUD_RES = {"nb": NB, "cases": CASES, "only": ONLY}, RES
exec(compile(SRC, "step_aud_felt", "exec"), M.__dict__)
setattr(M, "step_felt", M.step_aud_felt)
rc = M.main(args + ["--steps", "felt", "--no-selmap", "--tag", "audFELT"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(RES, indent=1, default=str))
sys.exit(rc)
