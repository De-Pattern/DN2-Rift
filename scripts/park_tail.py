"""REVIEW-v0.62-t14 B6: does parking a silent FM TONE voice shorten stock's part after our voices (the guard's TAIL), or only the part before (ENTRY)?
One block, all sixteen tracks silent FM TONE, none parked against all parked: instructions and weighted memory (x 1.28 at K; L2 4, DDR 10, x 0.95) in
three parts: to PERC's entry, PERC to the walk's end (PING), from there to the engine's return.
    pypy scripts/park_tail.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import sharc_waverider_m5 as m5                                          # noqa: E402
from sharc_waverider_m5 import dsp, fx, m2, m4, FR, SM                    # noqa: E402


def step(init, sound, machines):
    S, i7 = dsp.PARK_STATE_L2, m2.word_reg(init, "I7")
    counts, undo = m5._count_memory()
    counts["on"] = True

    def frame():
        f = m5.base_frame(sound, machines, t0=0, trigger=False)
        for t in range(16):
            f.sound(t, machines.get(0, {}))
            f.param(t, 85, 0)
        f.put(0xA58, 4400)
        for t in range(16):                       # (its machine word: 148 + 2 t)
            f.put(148 + 2 * t, 0)
        return f.to_bytes()

    def block(state):
        at = {}
        mark = lambda k: lambda r: at.setdefault(k, 1.28 * (getattr(r, "steps_n", 0) + 0.95 * (4 * counts["L2"] + 10 * counts["DDR"])))   # noqa: E731
        c0 = 1.28 * 0.95 * (4 * counts["L2"] + 10 * counts["DDR"])
        r = m4.unpack_call(state, frame(), i7=i7)
        res = fx.run(r, 8_000_000, m4.fixups({dsp.PERC_SW: mark("perc"), dsp.PING_SW: mark("ping")}))
        assert res[0] == "halt" and res[1].pc_sw == m4.UNPACK_RETURN, res[0]
        mark("end")(r)
        return r, (round(at["perc"] - c0), round(at["ping"] - at["perc"]), round(at["end"] - at["ping"])), bin(m2.word(r.state, S + 8) or 0).count("1")
    s = init.fresh_call(m4.UNPACK, regs={}, return_address=m4.UNPACK_CALLER)
    sets = dsp.SMP_POOL_DDR + SM.SETS_AREA
    m2.poke(s.state, sets, SM.SETS_MAGIC)
    m2.poke(s.state, sets + 12, 1)
    for b in range(4):
        s, parts, n = block(s)
        print(f"  block {b}: parked {n}; before PERC {parts[0]}, ours {parts[1]}, after {parts[2]}", flush=True)
    s = s.fresh_call(m4.UNPACK, regs={}, return_address=m4.UNPACK_CALLER)
    for t in range(16):
        m2.poke(s.state, S + 0x40 + 4 * t, dsp.PARK_BLOCKS - 2)
        m2.poke(s.state, dsp.PARK_STILL_L2 + 4 * t, 0)            # and its page still for long enough (F70)
    for b in range(4, 10):
        s, parts, n = block(s)
        print(f"  block {b}: parked {n}; before PERC {parts[0]}, ours {parts[1]}, after {parts[2]}", flush=True)
    undo()
    return {"ok": True, "checks": {}, "numbers": {}}


m5.step_park = step
raise SystemExit(m5.main(["--image", "../Digitone_II_OS1.11.syx", "--digikit", "../digikit-wt-sharcemu", "--steps", "park", "--tag", "park_tail"]))
