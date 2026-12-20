"""Audit (report 49, 2026-12-20): what a project's LIGATURE track (type 21) plays while LIGATURE is out of the
build (ligature.machines.ON_DSP False, `c6ad2c18`). Nothing in the DSP code is changed.

The runner's own ligoff scene sets one of a note's four trigger words (34, the one RIFT's walk reads). Here the
type-21 tracks are also struck as the frame builder strikes any track: all four words (frame.TRIG_MASKS). Tracks 0
and 1 carry --type (21; 0 FM Tone as the control; 18 FASCIA as the silent-slot control), LIGATURE's knob words in
their slots (--knobs panel, or N seeded random sets), track 2 a FASCIA pad. Printed: each track's peak, finite or not.

    PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_ligoff.py --repo . --image ../Digitone_II_OS1.11.syx \
        [--types 21,0] [--masks one,four] [--seeds 0,1,2] [--nb 40] [--frame lig|stock|both] [--json OUT.json]

--frame: lig, the runner's own type-21 frame (LIGATURE's knob words, its note and velocity words); stock, the two
tracks hold FM Tone's default sound and nothing of LIGATURE's (the control: is FM Tone heard at all here);
both, FM Tone's defaults with LIGATURE's words over them (what a saved LIGATURE track's frame is nearest to);
step, the runner's stock scene (step_stock) with track 2's FM Tone sound under each type, instructions counted;
steplig, the same with LIGATURE's words on track 2; change, track 0 a ringing FASCIA pad whose type becomes TY at
block 8 (a pattern change onto a saved LIGATURE track), each block's peak and steps printed.
"""
import json, sys, pathlib
args = sys.argv[1:]
def opt(name, default):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
A = dict(types=[int(x) for x in opt("--types", "21,0").split(",")], masks=opt("--masks", "one,four").split(","),
         seeds=[int(x) for x in opt("--seeds", "0").split(",")], nb=int(opt("--nb", "40")), frame=opt("--frame", "lig"))
OUT, REPO = opt("--json", ""), pathlib.Path(opt("--repo", "."))
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import sharc_waverider_m5 as M  # noqa: E402

SRC = r'''
def step_aud_ligoff(init, sound, machines):
    import math, random
    from dnfw.fascia import bench as FB
    from dnfw.ligature import bench as LB
    from dnfw.organ import live as OL
    a = AUD
    pad = fsc_audition()["08_glass_harmonica"][0]
    res = {}
    for seed in a["seeds"]:
        lk = LB.panel_knobs()
        words = list(LB.knobs_words(lk))
        if seed:
            rnd = random.Random(seed)
            words = [rnd.randrange(0, 128) << 8 for _ in words]
        for ty in a["types"]:
            for mk in a["masks"]:
                masks = (34,) if mk == "one" else FR.TRIG_MASKS
                def fr_step(b):          # the runner's stock scene (step_stock), track 2's FM Tone sound under type TY
                    f = base_frame(sound, machines, t0=4, others={1: 1, 2: 0, 3: 2, 4: 3}, trigger=(b in (1, 20)), trigger_others=True)
                    f.header(FR.MACHINE, 2, ty)
                    if a["frame"] == "steplig":
                        for w, ride in zip(words, OL.RIDES):
                            f.param(2, FSM.SLOTS[ride][1], w)
                    return f.to_bytes()

                def fr_change(b):        # track 0 a FASCIA pad struck at block 2; from block 8 on the track's type is TY
                    f = base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
                    for c, word in FB.panel_words(pad).items():
                        f.param(0, FSM.SLOTS[c][1], word)
                    f.header(FR.NOTE, 0, FB.note_word(55.0)); f.header(FSP.VEL_OFFSET, 0, FB.vel_word(0.9))
                    if b >= 8:
                        f.header(FR.MACHINE, 0, ty)
                        for w, ride in zip(words, OL.RIDES):
                            f.param(0, FSM.SLOTS[ride][1], w)
                    if b == 2:
                        f.trigger(0, masks=(34,))
                    if b in (12, 20):
                        f.trigger(0, masks=masks)
                    return f.to_bytes()

                def fr(b):
                    if a["frame"] == "change":
                        return fr_change(b)
                    if a["frame"].startswith("step"):
                        return fr_step(b)
                    stockish = a["frame"] == "stock"
                    f = base_frame(sound, machines, t0=ty, trigger=False)
                    for t, (note, vel) in {0: (48.0, 110), 1: (60.0, 90)}.items():
                        f.header(FR.MACHINE, t, ty)
                        if stockish or a["frame"] == "both":       # the track's other parameters as an FM Tone track holds them
                            f.sound(t, machines.get(0, {}))
                        if not stockish:
                            for w, ride in zip(words, OL.RIDES):
                                f.param(t, FSM.SLOTS[ride][1], w)
                            f.header(FR.NOTE, t, FB.note_word(note))
                            f.header(FSP.VEL_OFFSET, t, (int(vel) & 0xFF) << 8)
                    f.header(FR.MACHINE, 2, FSM.TYPE)
                    for c, word in FB.panel_words(pad).items():
                        f.param(2, FSM.SLOTS[c][1], word)
                    f.header(FR.NOTE, 2, FB.note_word(55.0)); f.header(FSP.VEL_OFFSET, 2, FB.vel_word(0.9))
                    if b in (1, 9, 20):
                        f.trigger(0, masks=masks); f.trigger(1, masks=masks)
                    if b in (2, 22):
                        f.trigger(2, masks=(34,))
                    if b in (6, 30) and not stockish:
                        f.trigger(0, masks=(36,)); f.trigger(1, masks=(36,))
                    return f.to_bytes()
                rr = run_blocks(init, fr, a["nb"])
                pk = [max((abs(x) for blk in rr["buffers"] for x in blk[t]), default=0.0) for t in range(16)] if rr["ok"] else None
                fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
                first = None
                if rr["ok"]:
                    for b, blk in enumerate(rr["buffers"]):
                        if max(abs(x) for x in blk[0]) > 0 or max(abs(x) for x in blk[1]) > 0:
                            first = b; break
                key = f"frame {a['frame']} seed {seed} type {ty} masks {mk}"
                res[key] = {"ok": bool(rr["ok"]), "peaks": pk and pk[:3], "others": pk and max(pk[3:]), "finite": bool(fin), "first_block": first}
                if rr["ok"] and a["frame"] == "change":
                    rows = []
                    for b in range(5, min(a["nb"], 26)):
                        o, pb = rr["buffers"][b][0], rr["buffers"][b - 1][0]
                        rows.append((b, max(abs(x) for x in o), abs(o[0] - pb[-1]), max(abs(o[i] - o[i - 1]) for i in range(1, len(o)))))
                    res[key + " blocks"] = rows
                    for b, pk_, st, ins in rows:
                        print(f"      b{b:3d} peak {pk_:.5f} step in {st:.5f} largest step inside {ins:.5f}", flush=True)
                if rr["ok"] and a["frame"].startswith("step"):
                    nan = [t for t in range(16) if any(x != x for blk in rr["buffers"] for x in blk[t])]
                    fb = {t: next((b for b, blk in enumerate(rr["buffers"]) if any(blk[t])), None) for t in range(5)}
                    res[key + " detail"] = {"peaks 0..4": pk[:5], "first nonzero block": fb, "nan tracks": nan}
                    res[key + " detail"]["instructions"] = rr["instructions"]
                    print(f"    ligoff-audit {key}: instructions over the run {rr['instructions']}", flush=True)
                    print(f"    ligoff-audit {key}: peaks t0..t4 {[round(x, 5) if x == x else 'nan' for x in pk[:5]]} first nonzero {fb} nan {nan}", flush=True)
                print(f"    ligoff-audit {key}: ok {rr['ok']} peaks t0 {pk and pk[0]:.4g} t1 {pk and pk[1]:.4g} FASCIA t2 {pk and pk[2]:.4g} others {pk and max(pk[3:]):.3g} finite {fin} first block heard {first}", flush=True)
    AUD_RES.update(res)
    return {"ok": True, "checks": {}, "numbers": res}
'''
RES = {}
M.AUD, M.AUD_RES = A, RES
exec(compile(SRC, "step_aud_ligoff", "exec"), M.__dict__)
M.step_fsingle = M.step_aud_ligoff
rc = M.main(args + ["--steps", "fsingle", "--no-selmap", "--tag", "audLO"])
if OUT:
    pathlib.Path(OUT).write_text(json.dumps({"args": A, "results": RES}, indent=1, default=str))
sys.exit(rc)
