"""Audit (report 50, 2026-12-20): what a RIFT DSP answers to link.c's build-identity question (`a9597f55`:
CMD_VERIFY over 8 words at pool offset OFF), on any tree, new or older. Nothing in the DSP code is changed.

The runner's own `dspid` pokes the tip's identity words and checks the tip's sums. Here the 8 words are poked as
a named case holds them, the command is sent as the ColdFire sends it (sequence 0x4D21), and for every block
after it the reply's tail is read: the block the answer's sequence first appears in, and its sums. So the same
script says what an older DSP (no identity in its image) answers, and how soon.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_dspid.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--off 0xec0] [--cases zeros,id,take14,take15] [--nb 12]

cases: zeros, the page as an image without the identity loads it; id, this tree's dsp.dsp_id_words() (trees that
have them); take15, zeros and then a take armed into buffer half 15 as the recorder writes its entry (address,
frames 0, steps: BUF_DIR + 15 x 12 = 0xec4..0xecf); take14, the same for half 14 (its steps word is 0xec0). id+take15, id+take14: the identity, then the take.
"""
import sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(off=int(opt("--off", "0xec0"), 0), cases=opt("--cases", "zeros,id").split(","), nb=int(opt("--nb", "12")))
REPO = pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_dspid(init, sound, machines):
    a = AUD
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    at = dsp.SMP_POOL_DDR + a["off"]
    have = getattr(dsp, "DSP_ID", False)
    want = dsp.dsp_id_sums() if have else None
    print(f"    aud_dspid: off {a['off']:#x}; this tree's sums {want and tuple(hex(v) for v in want)}", flush=True)

    def sums(ws):
        x = y = 0
        for w in ws:
            x = (x + w) & 0xFFFFFFFF
            y = (y + x) & 0xFFFFFFFF
        return x, y
    for case in a["cases"]:
        if "id" in case.split("+") and not have:
            print("    aud_dspid: id: this tree has no dsp.DSP_ID", flush=True)
            continue
        words = [0] * 8
        if "id" in case.split("+"):
            words = list(dsp.dsp_id_words())
        cur = {"b": 0, "seen": None, "got": None}
        take = next((v for k, v in (("take14", 14), ("take15", 15)) if k in case.split("+")), None)

        def at_dispatch(r):
            b = cur["b"]
            if b == 1:
                for k, w in enumerate(words):
                    m2.poke(r.state, at + 4 * k, w)
                if take is not None:             # the recorder's buf_dest: address, frames 0, steps
                    e = dsp.SMP_POOL_DDR + SM.BUF_DIR + take * SM.BUF_ENTRY
                    for k, w in enumerate((dsp.SMP_POOL_DDR + SM.REC_OFFSET, 0, 16)):
                        m2.poke(r.state, e + 4 * k, w)
                for k, w in enumerate((0x4D21, SM.CMD_VERIFY, a["off"] // 4, 8, 0, 0)):
                    m2.poke(r.state, cmd_at + 4 * k, w)
            if b >= 2 and cur["seen"] is None:   # the reply as the block before left it
                for page in SM.REPLY_PAGES:
                    h = []
                    for k in range(8):
                        w = m2.word(r.state, page + SM.REPLY_TAIL + 4 * k) or 0
                        h += [w & 0xFFFF, w >> 16]
                    if h[14] == 0x4D21:
                        cur["seen"] = b - 1
                        cur["got"] = (h[10] | h[11] << 16, h[12] | h[13] << 16)
            cur["b"] += 1
        rr = run_blocks(init, lambda b: fsc_frame(sound, machines, {}, trig=()), a["nb"], extra_hooks={m3.DISPATCH: at_dispatch})
        mem = [m2.word(rr["state"].state, at + 4 * k) or 0 for k in range(8)] if rr["ok"] else None
        got = cur["got"]
        print(f"    aud_dspid: {case}: ok {rr['ok']}; command in block 1; answered in block {cur['seen']}; "
              f"sums {got and tuple(hex(v) for v in got)}; the words' own sums {mem and tuple(hex(v) for v in sums(mem))}; "
              f"link.c's verdict {'no answer' if got is None else ('2 this build' if got == want else '3 POWER OFF AND ON')}", flush=True)
    return {"ok": True, "checks": {"ran": True}}

_aud_prev = step_fsingle
def step_fsingle(init, sound, machines):
    return step_aud_dspid(init, sound, machines)
'''
M.AUD = A
exec(compile(SRC, "step_aud_dspid", "exec"), M.__dict__)
rc = M.main(args + ["--steps", "fsingle", "--no-selmap", "--tag", "audID"])
sys.exit(rc)
