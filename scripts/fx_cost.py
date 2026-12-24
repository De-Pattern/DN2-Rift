"""What stock's three send effects cost a frame on the runner: instructions, L2 and DDR accesses, one block each (nothing sent; docs/fx-rest.md).
    pypy scripts/fx_cost.py [blocks]"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import sharc_waverider_m5 as m5                                          # noqa: E402
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    real = m5.step_fxrest

    def cost(init, sound, machines, snap, m2mach, dk):
        from dnfw.waverider import dsp, fxrest as FX
        i7 = m5.m2.word_reg(init, "I7")
        at = {}
        marks = [FX.CHORUS.site, FX.DELAY.site, FX.REVERB.site]
        state = init
        for b in range(n):
            f = bytearray(m5.base_frame(sound, machines, t0=4, trigger=False).to_bytes())
            hooks = {}
            for e in FX.EFFECTS:
                hooks[e.stock] = lambda r, e=e: at.setdefault((b, e.name), []).append(getattr(r, "instructions", 0))
                for q in range(7, 12):
                    hooks[e.site + q] = lambda r, e=e: at.setdefault((b, e.name), []).append(getattr(r, "instructions", 0))
            r = m5.m4.unpack_call(state, bytes(f), i7=i7)
            res = m5.fx.run(r, 8_000_000, m5.fixups(hooks))
            state = r
            print(b, {e.name: (at[(b, e.name)][1] - at[(b, e.name)][0]) if len(at.get((b, e.name), [])) > 1 else at.get((b, e.name)) for e in FX.EFFECTS},
                  "whole", r.instructions, res[0], flush=True)
        return {"ok": True, "checks": {}, "numbers": {}}
    m5.step_fxrest = cost
    raise SystemExit(m5.main(["--image", "../Digitone_II_OS1.11.syx", "--digikit", "../digikit-wt-sharcemu", "--steps", "fxrest", "--tag", "fxcost"]))
