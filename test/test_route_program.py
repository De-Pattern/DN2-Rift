"""RIFT v0.44: the route record and the zero routine's run mode against its model (dnfw.route.program)"""
import random

from dnfw.perc.dsl import Mem
from dnfw.route import program as R

DATA, REC = 0x200B4600, 0x84000F40


def _run(masks, sink, prev, tracks, rec=None):
    L = R.Layout(DATA, REC)
    m = Mem()
    w = rec if rec is not None else R.record(masks)
    for k, x in enumerate(w):
        m.put(REC + 4 * k, x)
    m.put(L.D["sink"], sink)
    m.put(L.D["prev"], prev)
    for v in range(16):
        a = R.VOICE_TRACK + 4 * (v // 2)
        old = m.get(a)
        m.put(a, (old & 0xFFFF0000) | (tracks[v] & 0xFFFF) if v % 2 == 0 else (old & 0xFFFF) | (tracks[v] & 0xFFFF) << 16)
        for j in range(64):
            m.put(R.LANES + 256 * v + 4 * j, 0x3F800000 + v)
    p = R.run_zero(L, m)
    z = m.get(L.D["zmask"])
    src = [m.get(L.D[f"src{t}"]) for t in range(16)]
    wiped = [all(m.get(R.LANES + 256 * v + 4 * j) == 0 for j in range(64)) for v in range(16)]
    kept = [all(m.get(R.LANES + 256 * v + 4 * j) == 0x3F800000 + v for j in range(64)) for v in range(16)]
    return z, src, m.get(L.D["valid"]), wiped, kept, m, L, p


def test_record_packs_as_route_c():
    w = R.record([1 << 3] + [0] * 15, gen=5)
    assert w[0] == 0x52540005 and w[1] == 1 << 3 and w[R.WORDS - 1] == sum(w[:-1]) & 0xFFFFFFFF
    assert [w[9 + i // 4] >> (8 * (i & 3)) & 0xFF for i in range(16)][:4] == [0, 1, 2, 3]   # 0 placed first, then its target 3 is free


def test_zero_routine_matches_its_model():
    random.seed(3)
    for case in range(12):
        masks = [0] * 16
        for _ in range(random.randint(0, 6)):
            s, t = random.sample(range(16), 2)
            masks[s] |= 1 << t
        sink, prev = random.getrandbits(16) & random.getrandbits(16), random.getrandbits(16) & random.getrandbits(16)
        tracks = [random.choice([v, v, random.randrange(16), 0xFFFF]) for v in range(16)]
        z, src, valid, wiped, kept, m, L, p = _run(masks, sink, prev, tracks)
        wz, wsrc, wvalid = R.model(masks, sink, prev, tracks)
        assert (z, src, valid) == (wz, wsrc, wvalid), case
        for v in range(16):
            hit = tracks[v] < 16 and wz >> tracks[v] & 1
            assert (wiped[v] if hit else kept[v]), (case, v)
        assert m.get(L.D["prev"]) == sink and m.get(L.D["sink"]) == 0


def test_a_record_that_does_not_check_out_routes_nothing():
    masks = [0xFFFF & ~(1 << s) for s in range(16)]
    w = R.record(masks)
    w[3] ^= 1                                   # the sum fails
    z, src, valid, wiped, kept, *_ = _run(masks, 0xFFFF, 0, list(range(16)), rec=w)
    assert (z, valid, any(src)) == (0, 0, False) and all(kept)
    w = R.record(masks)
    w[0] = (0x1234 << 16) | 1
    w[-1] = sum(w[:-1]) & 0xFFFFFFFF            # the sum right, the magic wrong
    z, src, valid, wiped, kept, *_ = _run(masks, 0xFFFF, 0, list(range(16)), rec=w)
    assert (z, valid) == (0, 0) and all(kept)


def test_nothing_runs_without_a_sink():
    """a source routed only to tracks whose FX did not run (no sink): heard as before"""
    masks = [0] * 16
    masks[2] = 1 << 9
    z, src, valid, wiped, kept, *_ = _run(masks, 0, 0, list(range(16)))
    assert z == 0 and all(kept) and src[9] == 1 << 2 and valid == 1


def test_the_program_emits():
    text = R.program(R.Layout(DATA, REC))
    assert "wr_rz.:" in text and R.ZERO_SITE_STOCK in text


def _fx_case(mod, own=5, slot=2, routed=(3, 9), src_opt=0, gain=96, blocks=4):
    import numpy as np
    from dnfw.contact import live as CLV
    B = mod.bench
    LVm = mod.live
    L = R.layout()
    src = B.sources(np.random.default_rng(11))
    d = B.Dsp()
    mask = 0
    for s in routed:
        mask |= 1 << s
    d.base[L.D[f"src{own}"]] = mask
    knobs = B.panel_knobs(SRC=B.src_knob(src_opt), GAIN=gain, LEV=100)
    k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
    o = CLV.option(k["SRC"], CLV.NSRC)
    lr = src["in"] if o < 3 else src[o - 3]
    rt = [(src[s][0], src[s][1]) for s in sorted(routed)]
    v = LVm.Voice() if hasattr(LVm, "Voice") else None
    for b in range(blocks):
        f = B.Frame()
        (f.ch if hasattr(f, "ch") and mod.__name__.endswith("chorus") else f.cn)(slot, B.knobs_words(knobs), b == 0, track=own)
        got = d.block(f, [slot], src)[slot]
        want = v.block(k, lr[0], lr[1], own, b == 0, routed=rt) if v else LVm.block(k, lr[0], lr[1], own, routed=rt)
        assert np.array_equal(got.view(np.uint32), np.asarray(want, np.float32).view(np.uint32)), (mod.__name__, b)
        assert d.mem.get(L.D["sink"]) >> own & 1
    return got


def test_contact_adds_its_routed_tracks_bit_exact():
    import dnfw.contact as M
    from dnfw.contact import bench, live  # noqa: F401
    import numpy as np
    with_routes = _fx_case(M)
    without = _fx_case(M, routed=())
    assert not np.array_equal(with_routes, without)       # (the control: the routes are heard)


def test_chorus_adds_its_routed_tracks_bit_exact():
    import dnfw.chorus as M
    from dnfw.chorus import bench, live  # noqa: F401
    _fx_case(M)
    _fx_case(M, gain=0)                                    # GAIN OFF: nothing read, as before
