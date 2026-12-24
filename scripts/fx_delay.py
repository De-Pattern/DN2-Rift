"""Why is stock's delay silent in our runner? Its output loop, instruction by instruction, on the block after a burst at its input (0.62-t15)."""
import inspect, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]
import sharc_waverider_m5 as m5                                          # noqa: E402
src = inspect.getsource(m5.step_fxrest)
i = src.index("    from dnfw.smear import fft as SMF"); 
src = src[:i] + '''    _, settled = play(init, n=SETTLE, hit=())
    echo = m2.word(settled.state, TIME) or 0
    ra, di = m2.word(settled.state, READ_AT), m2.word(settled.state, DIST)
    print("settled: time", V.bits_f32(echo), "READ_AT", ra, "DIST", di, "the scene's burst at", (ra + di - int(V.bits_f32(echo)) + 128) % LINE_N, "..+96 at block", HIT, flush=True)
    LO, HI = 0xB8482C, 0xB84B00
    seen, writes = {}, {}
    import sharc_core.memory as MEM
    real = MEM._dm_write
    live = {"on": False, "pc": 0}

    def w(state, addr, width, val, *a, **k):
        adr = addr
        addr = getattr(addr, "value", addr)
        if live["on"] and isinstance(addr, int):
            d = writes.setdefault((getattr(state, "pc_sw", 0), addr >> 12), [0, 0, addr, 0])
            d[0] += 1; d[3] = addr
            v = getattr(val, "value", None)
            d[1] += 0 if v in (0, 0x80000000) else 1
        return real(state, adr, width, val, *a, **k)
    import sys as _s
    for m in list(_s.modules.values()):
        if m is not None and getattr(m, "_dm_write", None) is real:
            m._dm_write = w

    reads = {}
    realr = MEM._dm_read

    def rd(state, addr, width, *a, **k):
        x = getattr(addr, "value", addr)
        if live["on"] and isinstance(x, int):
            for n_, L0 in enumerate(LINE):
                if L0 <= x < L0 + 4 * LINE_N:
                    d = reads.setdefault((live["b"], n_), [])
                    d.append((x - L0) // 4)
        return realr(state, addr, width, *a, **k)
    for m in list(_s.modules.values()):
        if m is not None and getattr(m, "_dm_read", None) is realr:
            m._dm_read = rd

    def at_block(hooks, b, row):
        old = hooks[E3[1].stock]
        hooks[E3[1].stock] = lambda r: (old(r), live.update(on=True, b=b))
        for q in range(7, 12):
            o2 = hooks[E3[1].site + q]
            hooks[E3[1].site + q] = lambda r, o2=o2: (o2(r), live.update(on=False))
    rows, s2 = play(settled, n=HIT + 5, at_block=at_block, echo=echo)
    for (b, n_), v in sorted(reads.items()):
        print(f"  block {b} line {n_}: {len(v)} reads, {min(v)}..{max(v)}")
    print("input words", [hex(m2.word(s2.state, E3[1].inp + 4 * j) or 0) for j in range(4)])
    for (pc, page), (n, nz, a0, a1) in sorted(writes.items()):
        print(f"  sw {pc:#x} page {page:#x}: {n} stores, {nz} not zero, first {a0:#x} last {a1:#x}")
    print("delay out", [round(rms(outs([x], 1)), 8) for x in rows], flush=True)
    return {"ok": True, "checks": {}, "numbers": {}}
'''
exec(compile(src, "fxd", "exec"), m5.__dict__)
raise SystemExit(m5.main(["--image", "../Digitone_II_OS1.11.syx", "--digikit", "../digikit-wt-sharcemu", "--steps", "fxrest", "--tag", "fxdelay"]))
