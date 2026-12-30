"""Which word holds the frame's tempo where fxrest.asm reads it (report 92, 2026-12-29; F134's fix `fxrest.TEMPO`, 8ddbe57d, and DN2 mk2's
handoff of the same day: mk2 measured 0x2414DC at 440.0 and the tempo at 0x257E80).

One run: the frame's tempo 120 BPM, then 90 from block AUD_T (default 10); the frame's master tuning (0xA58) 440.0, then 432.0 from block AUD_A
(default 16). At the instruction after fxrest.asm's own read of its TEMPO word (each of its calls in a block) and at our entry (PERC_SW), the
floats at 0x2414DC, 0x2554B4, 0x257E80 and the word at 0x26C3B8.

AUD_T0   track 0's machine type (default 0, a stock FM machine); AUD_HITS trigger blocks (default 2,12,18); AUD_NB blocks (default 22)

    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_tempo_words.py \\
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import json, os, struct, sys
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
T0 = int(os.environ.get("AUD_T0", 0))
TB, AB = int(os.environ.get("AUD_T", 10)), int(os.environ.get("AUD_A", 16))
HITS = tuple(int(x) for x in os.environ.get("AUD_HITS", "2,12,18").split(","))
NB = int(os.environ.get("AUD_NB", 22))
WORDS = (0x2414DC, 0x2554B4, 0x257E80, 0x26C3B8)


def tempo_sites():
    from dnfw.waverider import fxrest as FX
    spec = json.loads((M.SHARC / "fxrest.json").read_text(encoding="utf-8"))
    src = [ln.split("//", 1)[0].strip() for ln in (M.SHARC / "fxrest.asm").read_text().splitlines()]
    src = [c for c in src if c and not c.startswith(".") and not c.endswith(":")]
    offs = spec["instruction_offsets"]
    assert len(offs) == len(src)
    base = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
    want = f"R1 = DM({FX.TEMPO:#x});"
    got = [base + offs[k + 1] // 2 for k, c in enumerate(src) if c.replace(" ", "").lower() == want.replace(" ", "").lower()]
    assert got, ("fxrest.asm has no", want)
    return got, FX.TEMPO


def step(init, sound, machines):
    m2, dsp = M.m2, M.dsp
    sites, tempo_at = tempo_sites()
    now, rows = {"b": 0}, []

    def fl(w):
        return None if w is None else round(struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0], 4)

    def read(where):
        def h(r):
            ws = [m2.word(r.state, a) for a in WORDS]
            rows.append((now["b"], where, [fl(w) for w in ws[:3]], ws[3]))
        return h

    def fb(b):
        now["b"] = b
        f = M.base_frame(sound, machines, t0=T0, trigger=b in HITS)
        f.put(M.SP.TEMPO_OFFSET, (120 if b < TB else 90) * 120)
        f.put(0xA58, 4400 if b < AB else 4320)
        return f.to_bytes()
    rr = M.run_blocks(init, fb, NB, extra_hooks={dsp.PERC_SW: read("entry"), **{s_: read("fxrest") for s_ in sites}})
    print(f"    audTEMPO track 0 type {T0}; fxrest.asm reads {tempo_at:#x} at {[hex(s_) for s_ in sites]}; tempo 120 -> 90 at block {TB}, tuning 440 -> 432 at block {AB}; ok {rr['ok']}")
    print("    block where: 0x2414DC 0x2554B4 0x257E80 (floats) 0x26C3B8 (word)")
    last = None
    for b, where, f3, w in rows:
        key = (where, tuple(f3), w)
        mark = "" if last is None or last.get(where) == key[1:] else "   <- moved"
        last = last or {}
        last[where] = key[1:]
        print(f"    {b:3d} {where:6s}: {f3[0]} {f3[1]} {f3[2]} {w if w is None else hex(w)}{mark}", flush=True)
    n = {}
    for b, where, f3, w in rows:
        n[(b, where)] = n.get((b, where), 0) + 1
    print("    reads a block:", sorted({(w_, c) for (b_, w_), c in n.items()}))
    return {"ok": True, "checks": {"measured": True}, "numbers": {}}


M.step_jhatk = step
M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audTEMPO"])
