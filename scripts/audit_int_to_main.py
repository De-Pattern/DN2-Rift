"""The Stability Auditor (2026-12-13, report 20): Q-R-10 (SRC MAIN records nothing with a USB host attached).

Stock's ColdFire (OS 1.11, 0x40027682..0x4002769c) writes 1 to the frame word at +0xa7e when the byte at 0x80005361
(a three-way setting, 0..2) is 0, or when it is 1 and the run-time byte 0x80005360 is not 0. This script asks the DSP
what that word does: one stock FM track (type 0) struck at block 1, N blocks of the per-block routine (sw 0x1c2712)
run twice from the same state, the frame's +0xa7e word 0 and then 1 (and +0xa7a 0/1 with --a7a), and compares

  - which instructions of sw 0x1c2712, 0x1c244d, 0x1c1f1e and 0x1c1738 ran (the addresses in --pcs, made with
    digikit's tools/sharc_disasm.py from the stock image), so the branch the word drives is named;
  - MIX_BUF (0x268438, 64 floats) when sw 0x1c1f1e has returned (sw 0x1c3064, where the runner's mainrec pokes its
    known mix) and at the routine's end.

Nothing in the DSP code is changed; nothing is built. Read-only on the tree.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_int_to_main.py --repo . --image ../Digitone_II_OS1.11.syx \
        --pcs PCS.json [--nb 4] [--json OUT.json]
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(nb=int(opt("--nb", "4")), pcs=json.loads(pathlib.Path(opt("--pcs", "pcs.json")).read_text()),
         t0=int(opt("--t0", "0")), pokemix=int(opt("--pokemix", "0")))
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_itm(init, sound, machines):
    import math, struct
    a = AUD
    allpcs = sorted({pc for v in a["pcs"].values() for pc in v})
    res = {}
    def fl(w):
        return V.bits_f32(w or 0)
    def run(a7e, a7a):
        seen, state, rows = {}, init, []
        cur = {"b": 0, "at3064": None, "fw": None}
        def frame(b):
            # (step_stock's frame: tracks 1 to 4 on WaveTone, FM Tone, FM Drum, Swarmer, all struck at block 1, so the mix has sound in it)
            f = bytearray(base_frame(sound, machines, t0=4, others={1: 1, 2: 0, 3: 2, 4: 3}, trigger=b == 1, trigger_others=True).to_bytes())
            f[0xa7e:0xa80] = int(a7e).to_bytes(2, "little")
            f[0xa7a:0xa7c] = int(a7a).to_bytes(2, "little")
            return bytes(f)
        def mk(pc):
            def h(r, pc=pc):
                seen[pc] = seen.get(pc, 0) + 1
                if pc == 0x1C3064 and a.get("pokemix"):      # --pokemix 1: mainrec's known mix, poked where stock leaves it whole
                    for k_ in range(32):
                        m2.poke(r.state, 0x268438 + 4 * k_, struct.unpack("<I", struct.pack("<f", 0.4 * math.sin(k_ / 5.0)))[0])
                        m2.poke(r.state, 0x268438 + 0x80 + 4 * k_, struct.unpack("<I", struct.pack("<f", 0.3 * math.cos(k_ / 7.0)))[0])
                if pc == 0x1C3064:
                    cur["at3064"] = [m2.word(r.state, 0x268438 + 4 * k) or 0 for k in range(64)]
                    cur["fw"] = (frame_word(r.state, 0xa7a), frame_word(r.state, 0xa7c), frame_word(r.state, 0xa7e))
            return h
        hooks = {pc: mk(pc) for pc in allpcs}
        for b in range(a["nb"]):
            cur["b"] = b; cur["at3064"] = None
            rr = run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks=hooks)
            if not rr["ok"]:
                rows.append({"b": b, "halt": str(rr.get("halt"))}); break
            state = rr["state"]
            end = [m2.word(state.state, 0x268438 + 4 * k) or 0 for k in range(64)]
            if a.get("pokemix"):                 # then the driver's master-mix call from its site, as mainrec runs it
                idx = m2.word(state.state, 0x268A38) or 0
                r2 = state.fresh_call(dsp.PVMIX_SITE_SW, regs={"R4": 0x2C0478 + (idx << 8), "R13": 4})
                how = fx.run(r2, 400000, fx.Fixups(), stop_at=[0x1C9D3F])
                if how[0] == "stop":
                    if r2.state.call_stack and r2.state.call_stack[-1] == dsp.PVMIX_SW + (len(dsp.pvmix_object()) - 6) // 2:
                        r2.state.call_stack[-1] = 0x1C9FDB
                    how = fx.run(r2, 400000, fx.Fixups(), stop_at=[0x1C9FDB])
                from dnfw.sampler import machines as _SM
                tapw = [m2.word(r2.state, _SM.MAIN_TAP + 4 * k) or 0 for k in range(64)]
                dacw = [m2.word(r2.state, 0x2C0478 + (idx << 8) + 4 * k) or 0 for k in range(64)]
                fin.setdefault("tap", []).append(tapw); fin.setdefault("dac", []).append(dacw)
                print(f"      the mix call: {how[0]}; MAIN_TAP peak {max(abs(fl(w)) for w in tapw):.4g}; DAC page words not 0: {sum(1 for w in dacw if w)}", flush=True)
                state = r2
            trk = [w_ for t_ in range(1, 5) for w_ in rr["buffer_bits"][0][t_]] if rr.get("buffer_bits") else [0]
            def pk(ws):
                xs = [fl(w) for w in ws]
                return "nan" if any(x != x for x in xs) else max(abs(x) for x in xs)
            rows.append({"b": b, "fw": cur["fw"], "mix_at_3064": cur["at3064"], "mix_end": end,
                         "pk3064": pk(cur["at3064"]) if cur["at3064"] else None, "pk_end": pk(end), "pk_trk": pk(trk)})
            print(f"   a7e {a7e} a7a {a7a} b {b} frame words (a7a, a7c, a7e) {cur['fw']} MIX_BUF peak at 0x1c3064 {rows[-1]['pk3064']} at the end {rows[-1]['pk_end']} tracks 1 to 4's buffers peak {rows[-1]['pk_trk']}", flush=True)
        fin["ov"] = dict(state.state.overlay)
        return seen, rows
    fin = {}
    base_seen, base_rows = run(0, 0)
    base_ov = fin["ov"]
    base_tap, base_dac = fin.pop("tap", None), fin.pop("dac", None)
    for name, (e, s) in (("a7e=1", (1, 0)), ("a7a=1", (0, 1))):
        seen, rows = run(e, s)
        only0 = sorted(pc for pc in base_seen if pc not in seen)
        only1 = sorted(pc for pc in seen if pc not in base_seen)
        cnt = sorted(pc for pc in seen if pc in base_seen and seen[pc] != base_seen[pc])
        same_mix = [r0.get("mix_at_3064") == r1.get("mix_at_3064") and r0.get("mix_end") == r1.get("mix_end") for r0, r1 in zip(base_rows, rows)]
        ov = fin["ov"]
        if base_tap is not None:
            tap_, dac_ = fin.pop("tap"), fin.pop("dac")
            print(f"   MAIN_TAP the same on each block: {[x == y for x, y in zip(base_tap, tap_)]}; the DAC page the same: {[x == y for x, y in zip(base_dac, dac_)]}", flush=True)
            res.setdefault("tapdac", {})[name] = {"tap_same": [x == y for x, y in zip(base_tap, tap_)], "dac_same": [x == y for x, y in zip(base_dac, dac_)]}
        dif = sorted(a_ for a_ in set(ov) | set(base_ov) if ov.get(a_) != base_ov.get(a_))
        # the words that differ at the end of the last block, outside the frame's own copies (whatever the DSP derived from the word)
        print(f"   memory words that differ after the last block: {len(dif)}: " + " ".join(f"{a_:#x}:{base_ov.get(a_)}->{ov.get(a_)}" for a_ in dif[:60]), flush=True)
        res.setdefault("memdiff", {})[name] = [(hex(a_), str(base_ov.get(a_)), str(ov.get(a_))) for a_ in dif[:400]]
        print(f"== {name}: instructions run only with the word 0: {len(only0)} {[hex(x) for x in only0[:40]]}")
        print(f"   only with it 1: {len(only1)} {[hex(x) for x in only1[:40]]}")
        print(f"   run a different number of times: {len(cnt)} {[hex(x) for x in cnt[:20]]}")
        print(f"   MIX_BUF the same on each block: {same_mix}", flush=True)
        res[name] = {"only0": only0, "only1": only1, "count_differs": cnt, "rows": [{k: v for k, v in r.items() if not k.startswith("mix")} for r in rows], "same_mix": same_mix}
    res["base"] = {"rows": [{k: v for k, v in r.items() if not k.startswith("mix")} for r in base_rows], "ran": len(base_seen)}
    AUD_RES.update(res)
    return {"ok": True, "checks": {}, "numbers": {}}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_itm", "exec"), M.__dict__)
setattr(M, "step_fsingle", M.step_aud_itm)
rc = M.main(args + ["--steps", "fsingle", "--no-selmap", "--tag", "audITM"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": {k: v for k, v in A.items() if k != "pcs"}, "results": RES}, indent=1, default=str))
sys.exit(rc)
