"""Where the stock firmware's own share of a block goes: instructions per straight range of its code, on RIFT's image, with FASCIA on N tracks (held,
ringing; the FX pages as the default sound has them) and the rest idle. Instructions, not cycles.
    pypy scripts/stock_prof.py [N] [BLOCK]"""
import os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m2, m4
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
N, at = int(sys.argv[1]) if len(sys.argv) > 1 else 12, int(sys.argv[2]) if len(sys.argv) > 2 else 12
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
sound, machines = m4.init_sound(IMG); img = R.Image(dk, dsp.section7(stock)); m4.PARK = False
R.OUT.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp)); state = R.init_on(snap, mach, img)
vib = R.fsc_audition()["03_vibraphone"][0]
i7 = m2.word_reg(state, "I7"); cnt = {}; into = {}; seq = [0]; first = {}; lastat = {}
import sharc_core.memory as mem                      # every store of the block, by its instruction: did it change the word?
ST, on, now = {}, [False], [0]
val = lambda x: getattr(x, "value", x)
for name in [n for n in dir(mem) if n in ("_dm_write", "_pm_write")]:
    def w(stt, addr, width, *v, _o=getattr(mem, name), **kw):
        a = val(addr)
        if on[0] and isinstance(a, int) and a >= 0x240000 and not 0x300000 <= a < 0x310000:
            try: old = m2.word(stt, a & ~3)
            except Exception: old = None
            r = _o(stt, addr, width, *v, **kw)
            try: new = m2.word(stt, a & ~3)
            except Exception: new = None
            e = ST.setdefault(now[0], [0, 0, a, a, 0]); e[0] += 1; e[1] += old == new; e[2] = min(e[2], a); e[3] = max(e[3], a); e[4] += (new or 0) & 0x7fffffff == 0
            return r
        return _o(stt, addr, width, *v, **kw)
    o = getattr(mem, name)
    for md in list(sys.modules.values()):
        try:
            if getattr(md, name, None) is o: setattr(md, name, w)
        except Exception: pass
for b in range(at + 1):
    f = R.fsc_frame(sound, machines, {t: (vib, 50.0 + 2 * t, 1.0) for t in range(N)}, trig=tuple(range(N)) if b == 1 else ())
    r = m4.unpack_call(state, f if isinstance(f, bytes) else f.to_bytes(), i7=i7); fxs = R.fixups()
    if b == at:
        pre0 = fxs.pre; last = [0]
        def pre(q, insn):
            pc = q.state.pc_sw; now[0] = pc; on[0] = True; cnt[pc] = cnt.get(pc, 0) + 1; seq[0] += 1; first.setdefault(pc, seq[0]); lastat[pc] = seq[0]
            if not 0 < pc - last[0] <= 3: into[pc] = into.get(pc, 0) + 1
            last[0] = pc
            return pre0(q, insn)
        fxs.pre = pre
    fx.run(r, 40_000_000, fxs); state = r; on[0] = False
runs, cur = [], None
for pc in sorted(cnt):
    if cur and pc - cur[1] <= 3 and not (cnt[pc] * 8 < cur[4] or cnt[pc] > 8 * cur[4]): cur[1] = pc; cur[2] += cnt[pc]; cur[3] = max(cur[3], cnt[pc]); cur[4] = cnt[pc]
    else: cur = [pc, pc, cnt[pc], cnt[pc], cnt[pc]]; runs.append(cur)
stock_ = [x for x in runs if x[0] < 0xbda400 or 0x1c0000 <= x[0] < 0x1d0000]
ours = [p for p in cnt if 0xbda400 <= p < 0xc00000]; print("ours from", min(first[p] for p in ours), "to", max(lastat[p] for p in ours), "of", seq[0])
print("all", sum(cnt.values()), "stock", sum(x[2] for x in stock_))
for lo, hi, n_, top, _ in sorted(stock_, key=lambda x: -x[2])[:int(sys.argv[3]) if len(sys.argv) > 3 else 60]:
    e = [ST[p] for p in ST if lo <= p <= hi]; k = sum(x[0] for x in e)
    print(f"{lo:#x}-{hi:#x} {n_:6d} most {top:4d} in {into.get(lo, 0):4d} | at {first[lo]:6d}..{lastat[hi]:6d} | stores {k:5d} unchanged {sum(x[1] for x in e):5d} zero {sum(x[4] for x in e):5d}", f"{min(x[2] for x in e):#x}..{max(x[3] for x in e):#x}" if e else "")
