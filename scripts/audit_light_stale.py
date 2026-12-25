"""guard.if_crowded's "this slot's last cost" on a slot that did not sound in the last frame (report 72, 2026-12-24; wip/t15 d3096da2).

The rule (8e91bc22, F130/F131's port): LIGHT when LIMIT - (the last frame's end - the slot's COST word + FULL_NOTE) < LIGHT_SPARE. The COST word is
read masked, without its stamp and without asking whether the slot ran in the last frame. This prints the word block by block through a short
FASCIA 2 note and the silence after it, then strikes again at AUD_GAP blocks, at an ENTRY AUD_D past the edge the gate's scene computes
(room - FULL - LIGHT_SPARE): LIGHT is due there. Control (AUD_ZERO=1): the same with the COST word set to 0 on the second strike's block.
AUD_ENTRY=e: ENTRY e from block AUD_FROM (default two before the second strike) on, every block printed. AUD_PANEL=colours: COUPLED with
every colour up (the gate's dearest FASCIA 2 panel).

One FASCIA 2 track (COUPLED, SPRD 90, DEC AUD_DEC), K 1.28, TAIL 348,000, GUARD SAFE (the step's own; SETS not sent).

    AUD_GAP=90 AUD_D=6000 DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_light_stale.py \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu
"""
import os, sys
args = sys.argv[1:]
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import sharc_waverider_m5 as M  # noqa: E402
GAP, D, DEC = int(os.environ.get("AUD_GAP", 90)), int(os.environ.get("AUD_D", 6000)), int(os.environ.get("AUD_DEC", 10))
ZERO, ENTRY0 = os.environ.get("AUD_ZERO") == "1", os.environ.get("AUD_ENTRY")
HEAVY, FROM = os.environ.get("AUD_PANEL") == "colours", os.environ.get("AUD_FROM")


def step(init, sound, machines):
    from dnfw.perc import guard as G
    from dnfw.fascia2 import bench as B2, machines as F2M, slot as F2S
    from dnfw.fascia import bench as FB
    m2, fx, dsp = M.m2, M.fx, M.dsp
    FR, FSM, FSP = M.FR, M.FSM, M.FSP
    P, K, TAILP = 666_667, 1.28, 348_000
    sites = set(M._after_emuclk("perc")) | set(M._after_emuclk("smp")) | set(M._after_emuclk("fascia"))
    hits = [2, 2 + GAP]
    nb = hits[1] + 6

    def frame(note, trig):
        f = M.base_frame(sound, machines, t0=FSM.TYPE, trigger=False)
        f.header(FR.MACHINE, 0, FSM.TYPE)
        pan = B2.panel(BODY="COUPLED", EXCT="HAMMER", **M.F2_COLOURS) if HEAVY else B2.panel(BODY="COUPLED", SPRD=90, DEC=DEC)
        for c, w in B2.words(pan).items():
            f.param(0, F2M.SLOTS[c][1], w)
        f.header(FR.NOTE, 0, FB.note_word(note))
        f.header(FSP.VEL_OFFSET, 0, 100 << 8)
        if trig:
            f.trigger(0)
        return f.to_bytes()

    def line(entry_of):
        now, seen = {"b": 0}, {}

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(int((now["b"] + 1) * P + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def at_perc(r):
            b = now["b"]
            e = entry_of(b)
            raw = m2.word(r.state, M.FSC_L.cost) or 0
            seen[b] = (((m2.word(r.state, G.OURS_END) or 0) - (m2.word(r.state, G.MARK0) or 0)) & 0xFFFFFFFF, m2.word(r.state, G.LIMIT) or 0, raw)
            if ZERO and b == hits[1]:
                m2.poke(r.state, M.FSC_L.cost, raw & ~G.COST_MASK)
            m2.poke(r.state, G.TAIL, TAILP)
            m2.poke(r.state, G.MARK0, ((b + 1) * P - e) & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, int((b + 1) * P + K * getattr(r, "steps_n", 0)) & 0xFFFFFFFF)

        def frames(b):
            now["b"] = b
            return frame(60 if b < hits[1] else 64, b in hits)
        rr = M.run_blocks(init, frames, nb, extra_hooks={dsp.PERC_SW: at_perc, **{x: clock for x in sites}})
        return rr, seen

    if ENTRY0 is None:
        rr, seen = line(lambda b: 20_000)
        for b in range(nb):
            x = rr["fsc"][b].get(0, {}) if b < len(rr["fsc"]) else {}
            end, lim, raw = seen[b]
            pk = M.V.peak(x["out"]) if "out" in x else None
            if b < 12 or b % 8 == 0 or b >= hits[1] - 3:
                print(f"    block {b}: COST word {raw & G.COST_MASK} (stamp {raw >> G.STAMP_SHIFT}); the frame before ended {end} into it; LIMIT {lim}; "
                      f"on {x.get('on')} light {x.get('light')} peak {pk}", flush=True)
        end, lim, raw = seen[hits[1]]
        own = raw & G.COST_MASK
        # the true edge: nothing of this slot is in the last frame's end unless it ran; the rule's edge: with the word taken out
        print(f"    at the second strike (block {hits[1]}): the last frame's end {end} at ENTRY 20,000, COST word {own}; "
              f"the rule's edge ENTRY {lim - (end - own - 20_000) - F2S.FULL_NOTE - G.LIGHT_SPARE}; with the word 0: "
              f"{lim - (end - 20_000) - F2S.FULL_NOTE - G.LIGHT_SPARE}", flush=True)
        return {"ok": True, "checks": {"measured": True}, "numbers": {}}
    e2 = int(ENTRY0)
    frm = int(FROM) if FROM else hits[1] - 2
    rr, seen = line(lambda b: 20_000 if b < frm else e2)
    for b in range(max(0, frm - 3), nb):
        x = rr["fsc"][b].get(0, {}) if b < len(rr["fsc"]) else {}
        end, lim, raw = seen[b]
        pk = M.V.peak(x["out"]) if "out" in x else None
        print(f"    block {b}: COST word {raw & G.COST_MASK}; the frame before ended {end} into it; LIMIT {lim}; a full note would leave "
              f"{lim - end - F2S.FULL_NOTE} if this slot was not in that frame, {lim - (end - (raw & G.COST_MASK)) - F2S.FULL_NOTE} by the rule; "
              f"on {x.get('on')} light {x.get('light')} peak {pk}", flush=True)
    return {"ok": True, "checks": {"measured": True}, "numbers": {}}


M.step_jhatk = step
M.main(args + ["--steps", "jhatk", "--no-selmap", "--tag", "audLS"])
