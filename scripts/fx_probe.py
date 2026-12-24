"""step fxrest's two open questions (0.62-t15): where the never-resting run first leaves stock's, and why the delay is silent here.
    FXP_6B=1: Type 6b_shiftimm on both halves in SIMD, as DN2 mk2's fixups"""
import inspect, os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import sharc_waverider_m5 as m5                                          # noqa: E402
import sharc_dn2_fixups as FXU                                           # noqa: E402
if os.environ.get("FXP_6B") == "1":
    real0 = FXU.Fixups._pre0

    def pre0(self, runner, insn):
        if insn.type_name == "6b_shiftimm" and FXU.simd(runner.state) and FXU.cond_of(insn.fields) == 31:
            return ("replace", lambda r: self.two_pass(r, insn))
        return real0(self, runner, insn)
    FXU.Fixups._pre0 = pre0
src = inspect.getsource(m5.step_fxrest)
i = src.index("    a, _ = play(init_on(")
src = src[:i] + '''    a, _ = play(init_on(snap, m2mach, plain_img, warm=True), n=HIT + 24)
    cold, _ = play(init, n=HIT + 24)
    for b, (x, y) in enumerate(zip(a, cold)):
        for k in range(3):
            if x["out"].get(k) != y["out"].get(k):
                xs, ys = (np.array(z["out"][k], np.uint32).view(np.float32) for z in (x, y))
                print("block", b, E3[k].name, "stock", rms(xs), "ours", rms(ys), "apart", float(np.max(np.abs(xs - ys))), "words", int(np.sum(xs != ys)))
    print("ran", x["ran"], y["ran"], "levels", {E3[k].name: rms(outs(cold[HIT:], k)) for k in range(3)}, flush=True)
    _, st = play(init, n=60, hit=())
    echo = m2.word(st.state, TIME) or 0
    print("delay: time", V.bits_f32(echo), "read", m2.word(st.state, READ_AT), "dist", m2.word(st.state, DIST), flush=True)
    rows, s2 = play(st, n=HIT + 6, echo=echo)
    print("delay out", [round(rms(outs([x], 1)), 8) for x in rows], "in-line words", sum(1 for j in range(0, LINE_N, 1) if (m2.word(s2.state, LINE[0] + 4 * j) or 0)), flush=True)
    print("read", m2.word(s2.state, READ_AT), "dist", m2.word(s2.state, DIST), "line dma", hex(E3[1].inp), hex(E3[1].out), flush=True)
    return {"ok": True, "checks": {}, "numbers": {}}
'''
exec(compile(src, "fxp", "exec"), m5.__dict__)
raise SystemExit(m5.main(["--image", "../Digitone_II_OS1.11.syx", "--digikit", "../digikit-wt-sharcemu", "--steps", "fxrest", "--tag", "fxprobe"]))
