"""FASCIA's DSP program (dnfw.fascia.program, machine type 18) against live.py, bit for bit.

The run mode of the DSL program is the model the SHARC runner holds the assembled code to
(scripts/sharc_waverider_m5.py, parts fascia, fchords, fgarbage, fstress, fsilence); here the
run mode is held to `dnfw.fascia.live` word for word: the audition patches (strike and ring),
random panels with p-locks moving mid-note and retriggers (steals), the idle rule, and garbage
state. Plus the layout and the tables.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw.fascia import bench as B          # noqa: E402
from dnfw.fascia import live as LV           # noqa: E402
from dnfw.fascia import machines as FM       # noqa: E402
from dnfw.fascia import model as MD          # noqa: E402
from dnfw.fascia import program as P         # noqa: E402
from dnfw.waverider import dsp               # noqa: E402

import fascia_audition as A                  # noqa: E402


def same(a, b) -> bool:
    return np.array_equal(np.asarray(a, np.float32).view(np.uint32), np.asarray(b, np.float32).view(np.uint32))


def test_the_names_are_the_models():
    assert P.TYPES == MD.TYPES and P.BODIES == MD.BODIES and P.CLICKS == MD.CLICKS and P.XMODS == MD.XMODS
    assert P.MODES == MD.MODES == LV.MODES and P.TWINS == LV.TWINS and P.BLOCK == LV.BLOCK
    assert MD.INTERNAL["VARY"] == 40 and MD.INTERNAL["FDBK"] == 0          # RIFT: both controls (pass 3)
    assert {"Q_VARY", "Q_FDBK", "c_vary", "c_fdbk"} <= set(P.SC_WORDS) and not any(w.startswith("P_") for w in P.SC_WORDS)
    assert P.POST == LV.POST_STAGES


def test_the_tables_are_current(monkeypatch):
    """tables.json (what the build ships, read without numpy) is what live.py computes now"""
    spec = json.loads(P.TABLES_JSON.read_text(encoding="utf-8"))
    vals = P.table_values()
    for name, n in P.TABLE_SPEC:
        want = [f"{v & 0xFFFFFFFF:08x}" if isinstance(v, int) else f"{P.bits(P.f32(v)):08x}" for v in vals[name]]
        assert spec[name] == want, name
    assert len(P.tables_bytes()) == 4 * P.TABLE_WORDS
    # (RIFT v0.49: over the link, not in the image; FASCIA 1's own, whichever the build has)
    from dnfw.fascia import machines as FM
    monkeypatch.setattr(FM, "FASCIA_V1", True)
    data = dsp.link_tables()
    o_ = dsp.FSC_TABLES_DDR - dsp.LINK_TABLES_DDR
    assert data[o_:o_ + len(P.tables_bytes())] == P.tables_bytes()
    assert not any(a == dsp.FSC_TABLES_DDR for _, a, _ in dsp.ddr_spans())


def test_the_layout_fits():
    L = P.layout()
    assert 4 * P.VOICE_WORDS <= P.STRIDE and dsp.FSC_STATE_SPAN == 8 * P.STRIDE
    assert L.state == dsp.FSC_STATE_L2 and L.state2 == dsp.FSC_STATE2_L2
    assert dsp.FSC_STATE_L2 + dsp.FSC_STATE_SPAN <= dsp.MD_STATE_L2           # voices 0..7: below the MD's state
    assert dsp.MAIN_TAP_L2 + dsp.MAIN_TAP_BYTES <= dsp.FSC_STATE2_L2          # 8..15: after the main mix's tap
    # RIFT (SILT): the code in PERC's former room, after RIFT's perc.asm and before smp.asm
    assert dsp.FSC_L2_LOAD > dsp.PERC_L2_LOAD and dsp.FSC_L2_LOAD + dsp.FSC_L2_SPAN == dsp.SMP_L2_LOAD
    assert len(dsp.objects()["perc"]) + 128 <= dsp.FSC_L2_LOAD - dsp.PERC_L2_LOAD
    assert dsp.L2_IMAGE_END + 0x10000 <= dsp.FSC_STATE_L2                     # _check_l2's rule
    assert L.scratch == dsp.FSC_SCRATCH_DM and L.scratch_end <= dsp.REGION[1]  # L1, in the region's padding
    # the bookkeeping, in the Monomachine scratch after PERC's (keys .. strikes end at 0x3180)
    from dnfw.perc import program as PP
    assert PP.STRIKES_OFF + 0x40 <= P.MISC_OFF and P.MISC_OFF + 0x1C0 <= dsp.MNM_SCRATCH_BYTES   # RIFT: + LASTTYPE (16 words)
    assert L.order == PP.ORDER
    for t in range(16):
        base = (L.state if t < 8 else L.state2) + P.STRIDE * (t & 7)
        assert base + 4 * P.VOICE_WORDS <= (dsp.MD_STATE_L2 if t < 8 else dsp.FSC_L2_LOAD)


def test_the_program_emits():
    text = P.program(P.layout(), dsp.PING_SW)
    n = sum(1 for ln in text.splitlines() if ln.startswith("      ") and not ln.strip().startswith("//"))
    assert 1000 < n < 38000              # (RIFT v0.49: HAT's pages: 36,182) RIFT v0.15: LIGATURE's new blocks (v0.7: LIGATURE too) (the room itself: test_waverider_dsp, fascia.asm before smp.asm)
    assert f"JUMP {dsp.PING_SW:#x};" in text
    import re
    for ln in text.splitlines():
        t = ln.split("//", 1)[0].strip()
        m = re.match(r"(I|M|L|B)(\d+) =", t)
        if m:
            assert f"{m.group(1)}{m.group(2)}" in ("I0", "I1", "I2", "I3", "I4", "I5", "I12"), t
        assert not re.search(r"DM\(I[035], M", t), t         # I0, I3, I5 never post-modified
        if t == f"CALL {dsp.A2F_SW:#x};":                  # RIFT v0.45: ANALOG 2's filters, once (RTS back)
            continue
        assert not re.search(r"\b(R1[6-9]|F1[6-9]|USTAT|MODE1|MODE2|LCNTR|CALL|DO )\b", t), t
    from dnfw.glass import coldfire as _GLC
    assert sum(1 for ln in text.splitlines() if ln.split("//", 1)[0].strip() == f"CALL {dsp.A2F_SW:#x};") == (1 if _GLC.ON else 0)


QUICK = ("01_tubular_bell", "06_plasticine", "08_glass_harmonica", "12_gong_morph", "20_snare_wires",
         "22_col_legno_strings", "25_blown_tube", "27_trade_bar_bell", "29_water_droplet_vibe",
         "15_tzfm_clank", "28_swell_attack_vibe")


@pytest.mark.parametrize("name", QUICK)
def test_audition_patch_bit_exact(name):
    p, evs, _secs, _trem = A.PATCHES[name]
    n = 160 if name == "28_swell_attack_vibe" else 40      # RIFT: pass 3's ATK swell takes ~0.1 s to sound
    got, want, first = B.compare_voice(p, [(0.0, evs[0][1], evs[0][2])], n, slot=0)
    assert first is None, (name, first)
    assert np.max(np.abs(want)) > 0.001


@pytest.mark.parametrize("seed", [11, 101, 202, 303])
def test_random_panels_plocks_and_steals_bit_exact(seed):
    """every control random, a few moving every 8..40 blocks (p-locks, slides, LFOs), notes
    retriggering the same voice (steals): every block the same words"""
    rng = random.Random(seed)
    blocks = 140
    base = {c: rng.randrange(128) for c in FM.CONTROLS}
    moves, k = {}, 0
    while k < blocks:
        k += rng.randrange(8, 40)
        moves[k] = {c: rng.randrange(128) for c in rng.sample(FM.CONTROLS, rng.randrange(1, 4))}

    def ctl(b):
        q = dict(base)
        for kk in sorted(moves):
            if kk <= b:
                q.update(moves[kk])
        return q
    evs, t = [(0.0, rng.uniform(30, 90), rng.uniform(0.05, 1.0))], 0.0
    while True:
        t += rng.uniform(0.02, 0.3)
        if t * LV.RATE / LV.BLOCK >= blocks:
            break
        evs.append((t, rng.uniform(30, 90), rng.uniform(0.05, 1.0)))
    _g, _w, first = B.compare_voice(base, evs, blocks, slot=rng.randrange(16), controls=ctl)
    assert first is None, (seed, first)


def test_dust_pulse_and_atk_exciters_bit_exact():
    """the exciters no audition patch uses: DUST and PULSE, under ATK (HARD under 32), a TZFM burst"""
    C = lambda o: int((MD.TYPES.index(o) + 0.5) * 128 / 6)
    for typa, typb, hard in (("DUST", "PULSE", 10), ("PULSE", "DUST", 0), ("STRIKE", "TZFM", 20), ("DUST", "BOW", 31)):
        p = dict(TYPA=C(typa), TYPB=C(typb), HARD=hard, MIX=64, TZFM=60, DUST=90, BEND=80, DEC=60)
        _g, want, first = B.compare_voice(p, [(0.0, 57, 0.8), (0.04, 64, 0.5)], 50, slot=3)
        assert first is None, (typa, typb, hard, first)


def test_the_idle_rule_rests_the_voice():
    p = dict(BODA=0, DAMP=127, MATL=0, HARD=127, MIX=0, DEC=0, LPG=0)
    got, want, first = B.compare_voice(p, [(0.0, 60, 1.0)], 140, slot=0)
    assert first is None
    last = max(k for k in range(len(got)) if got[k] != 0)
    assert last < len(got) - 32 * 10                     # it rested, and stays silent


def test_silent_without_a_note():
    got, want, first = B.compare_voice({}, [], 20, slot=5)
    assert first is None and not np.any(got)


@pytest.mark.parametrize("fill", ["nan", "random"])
def test_garbage_state_stays_finite(fill):
    """power-on memory: the voices' state and the scratch full of NaN or random words; the voice
    struck: every block finite and within the knee (the model's run mode, the DSP's program)"""
    g = random.Random(7)
    L = P.layout()
    spans = [(L.state, 8 * P.STRIDE), (L.state2, 8 * P.STRIDE), (L.scratch, L.scratch_end - L.scratch)]

    def garbage(a):
        if any(lo <= a < lo + n for lo, n in spans):
            return 0xFFFFFFFF if fill == "nan" else g.getrandbits(32)
        return 0
    dsp_ = B.Dsp(fill=garbage)
    pan = A.PATCHES["29_water_droplet_vibe"][0]
    for k in range(10):
        f = B.Frame()
        for t in (0, 9):
            f.slot(t, B.panel_words(pan), 0.9, 60.0, k in (1, 4))
        out = dsp_.block(f, [0, 9])
        for t in (0, 9):
            assert np.all(np.isfinite(out[t])) and np.max(np.abs(out[t])) <= 0.7, (fill, k, t)


@pytest.mark.parametrize("ctl,a,b,at", [("SHIFT", 64, 90, 8), ("CHAR", 0, 100, 8), ("FOLD", 100, 0, 8),
                                        ("LPG", 0, 60, 8), ("LPG", 60, 0, 1), ("FORM", 20, 80, 8),
                                        ("WATR", 100, 20, 1), ("XMOD", 0, 120, 8), ("COUP", 0, 90, 2),
                                        ("RING", 0, 90, 8), ("FDBK", 0, 80, 4), ("FDBK", 80, 0, 4)])   # RIFT: pass 3's
def test_a_post_stage_switched_mid_note_bit_exact(ctl, a, b, at):
    """a stage turned on or off by a p-lock mid-note (on block 1 too): the crossfade, the drop"""
    sel = lambda k: {ctl: a if k < at else b, "BODA": 40, "XMOD": 120 if ctl == "COUP" else 0}
    _g, _w, first = B.compare_voice(sel(0), [(0.0, 60, 0.9)], 20, slot=0, controls=sel)
    assert first is None, (ctl, a, b, at, first)


def test_the_note_is_the_frames_not_the_late_note_cell():
    """the stock unpack writes the note cell (engine +0x1387c + 4t) after FASCIA runs, so on a
    trig with a new note it still holds the note before (the SHARC runner: a steal 60 -> 67, the
    cell 60 on the trig's block). The program takes the frame's header word: the cell, left
    stale or garbage here, changes nothing"""
    pan = A.PATCHES["03_vibraphone"][0]
    for cell in (60.0, float("nan")):
        dsp_ = B.Dsp()
        v = LV.Voice(seed=1)
        for b in range(8):
            f = B.Frame()
            note = 60.0 if b < 4 else 67.0
            f.slot(0, B.panel_words(pan), 0.8, note, b in (1, 4))
            f.w[P.NOTE_CELLS] = P.bits(P.f32(cell))
            got = dsp_.block(f, [0])[0]
            if b in (1, 4):
                v.note_on(B.note_seen(note), B.vel_seen(0.8))
            assert same(got, v.block(B.panel_seen(pan))), (cell, b)


def test_a_runaway_loop_bounded_and_faded_at_its_note_off_bit_exact():
    """RIFT v0.39 (the v0.37 review's F-B1; owner 2026-11-30): BEND and COUP at their ends, FDBK up: the bodies'
    loop runs away; its state is bounded at SAT (no fault, no cut), and the note-off fades it out, bit for bit"""
    p = dict(FM.DEFAULTS)
    p.update(BEND=127, COUP=127, POS=64, FDBK=32)
    v = LV.Voice(seed=1)
    v.note_on(B.note_seen(60), B.vel_seen(1.0))
    sat = next((k for k in range(1000) if (v.block(B.panel_seen(p)) is not None and v.sat)), None)
    assert sat is not None, "the loop never reached SAT: pick a faster patch"
    n = sat + 30 + 640                                   # (the fade: -80 dB, its end, in about 600 blocks)
    got, want, first = B.compare_voice(p, [(0.0, 60, 1.0)], n, slot=0, offs={sat + 30})
    assert first is None, first
    assert not np.any(got[-32 * 20:])                    # faded out and ended
    assert np.max(np.abs(got[32 * (sat - 5):32 * (sat + 30)])) > 0.01   # sounding up to the note-off


def test_a_voice_never_bounded_ignores_its_note_off_bit_exact():
    """RIFT v0.39: the init patch's note-off changes nothing (it rings out as before)"""
    got, want, first = B.compare_voice(dict(FM.DEFAULTS), [(0.0, 60, 1.0)], 80, slot=2, offs={10})
    assert first is None
    g2, _w, _f = B.compare_voice(dict(FM.DEFAULTS), [(0.0, 60, 1.0)], 80, slot=2)
    assert np.array_equal(got.view(np.uint32), g2.view(np.uint32))


@pytest.mark.parametrize("name", ["01_tubular_bell", "12_gong_morph"])
def test_v052_fast_coeffs_off_is_bit_exact_too(name, monkeypatch):
    """v0.52 (the v0.50 review's X-B1: FAST_COEFFS's off position run by nothing): the compiler's pass 1 (the
    switch off) gives the model's words as the register pass does"""
    monkeypatch.setattr(P, "FAST_COEFFS", False)
    monkeypatch.setattr(P, "LEAN", False)        # (LEAN rides on the register pass)
    monkeypatch.setattr(LV, "LEAN", False)
    p, evs, _secs, _trem = A.PATCHES[name]
    got, want, first = B.compare_voice(p, [(0.0, evs[0][1], evs[0][2])], 40, slot=0)
    assert first is None, (name, first)
    assert np.max(np.abs(want)) > 0.001


@pytest.mark.parametrize("name", ["03_vibraphone", "04_marimba", "28_swell_attack_vibe"])
def test_lean_both_ways_bit_exact(name, monkeypatch):
    """2026-12-16 (docs/stability/fascia-lean.md): the vibraphone family (two non-split bodies) with LEAN on and off,
    the DSP's words the model's every block"""
    p, evs, _secs, _trem = A.PATCHES[name]
    for on in (True, False):
        monkeypatch.setattr(P, "LEAN", on)
        monkeypatch.setattr(LV, "LEAN", on)
        n = 160 if name == "28_swell_attack_vibe" else 60
        got, want, first = B.compare_voice(p, [(0.0, evs[0][1], evs[0][2])], n, slot=0)
        assert first is None, (name, on, first)
        assert np.max(np.abs(want)) > 0.001


def test_fresh_eyes_cull_and_skip_over_a_long_note():
    """fresh-eyes (2026-12-18): live.CULL and program.SKIP_ZERO over 500 blocks of a high vibraphone note, where modes
    die and are left out: the DSP program is live.py bit for bit, and modes really were culled (the model with CULL
    off differs, and fewer modes hold a state)"""
    import fascia_audition as FA
    p = FA.PATCHES["03_vibraphone"][0]
    got, want, first = B.compare_voice(p, [(0.0, 84, 1.0)], 500, slot=0)
    assert first is None, first
    assert np.abs(got).max() > 0.01
    # the model alone, CULL off and on: the cull changed something (so the comparison above ran through it)
    from dnfw.fascia import machines as MC

    def model(cull):
        old = LV.CULL
        LV.CULL = cull
        try:
            v = LV.Voice(seed=1)
            v.note_on(84, 1.0, None)
            pan = {**MC.DEFAULTS, **LV.expand(p)}
            out, live = [], 0
            for _ in range(500):
                out.append(v.block(pan))
                live += int(np.count_nonzero((v.a.y != 0) | (v.a.d != 0)))
            return np.concatenate(out), live
        finally:
            LV.CULL = old
    o0, n0 = model(False)
    o1, n1 = model(True)
    assert n1 < n0 and not np.array_equal(o0, o1)
    assert np.abs(o0 - o1).max() < 1e-4 * np.abs(o0).max()


@pytest.mark.parametrize("name,note", [("30_water_glass", 60), ("30_water_glass", 84), ("29_water_droplet_vibe", 48)])
def test_fresh_eyes_water_l1(name, note):
    """fresh-eyes (2026-12-18): program.WATER_L1 (WATR on L1 and registers) is live.Water bit for bit: the audition
    patches that use WATR, a note and a retrigger, and WATR moved mid-note"""
    import fascia_audition as FA
    p = FA.PATCHES[name][0]
    got, want, first = B.compare_voice(p, [(0.0, note, 1.0), (0.03, note + 5, 0.6)], 90, slot=2)
    assert first is None, first
    assert np.abs(got).max() > 0.01
    ctl = lambda k: {**p, "WATR": (40 + 3 * k) % 128}     # noqa: E731
    got, want, first = B.compare_voice(p, [(0.0, note, 0.9)], 40, slot=0, controls=ctl)
    assert first is None, first


@pytest.mark.parametrize("name", ["23_bowed_string_resin", "24_bow_scrape_plate", "20_snare_wires", "08_glass_harmonica"])
def test_fresh_eyes_exc_l1(name):
    """fresh-eyes (2026-12-18): program.EXC_L1 (a driven exciter worked on in T): the driven audition patches, a note,
    a second note and a release, bit for bit live.py"""
    import fascia_audition as FA
    p = FA.PATCHES[name][0]
    got, want, first = B.compare_voice(p, [(0.0, 55, 1.0), (0.04, 62, 0.7)], 110, slot=1)
    assert first is None, first
    assert np.abs(got).max() > 0.001
