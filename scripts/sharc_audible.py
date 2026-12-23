"""The runner on which stock's FM TONE sounds to the end of its chain: three corrections from DN2 mk2's stability audit, on top
of sharc_dn2_fixups (which already has the audit's two AH rules everywhere). Imported by scripts/park_proof.py and installed
by install(); no other step loads it, so the gate's runner and its start-up snapshot (named by that file's hash) stand.

- F57, trial AD: the loop at sw 0x1c9abd..0x1c9acf copies each track's pending trigger cell (one byte a track) with I0
  stepping two bytes, eight times: its Type 3d/4d accesses, which digikit reads as one byte, move two.
- F53 (c), trial AC: the per-block routine's first stack argument is a buffer its tail writes 2,716 bytes into; the harness
  passed 0 and they went to low memory FM TONE's oscillator reads. A scratch of the harness's own (UNPACK_ARG0).
- NOT_UNSCALED (off unless asked): four sites where G12's rule is not applied; with them SWARMER sounds (mk2, 2026-12-23).
"""
from __future__ import annotations

import pathlib

import sharc_dn2_fixups as fx

SHORT_SITES = ((0x1C9ABD, 0x1C9ACF),)
NOT_UNSCALED = (0x1C63A7, 0x1C63DC, 0x1C9069, 0x1C90A2)
UNPACK_ARG0 = 0x284840
F, UREG_CODES = fx.F, fx.UREG_CODES


class Audible(fx.Fixups):
    leave_scaled = ()

    def pre(self, runner, insn):
        act = super().pre(runner, insn)
        if insn.type_name in ("3d", "4d") and any(lo <= runner.state.pc_sw <= hi for lo, hi in SHORT_SITES):
            fix = self.short(runner, insn, insn.type_name)
            if fix is None:
                return act
            if act is None:
                return fix
            if callable(act):
                return lambda r: (act(r), fix(r))
            kind, fn = act
            return (kind, lambda r: (fn(r), fix(r)))
        return act

    def raw_modify(self, runner, insn):
        return None if runner.state.pc_sw in self.leave_scaled else super().raw_modify(runner, insn)

    def short(self, runner, insn, t):
        """a one-byte Type 3d/4d access at SHORT_SITES also moves the next byte (mk2's trial AD)"""
        import sharc_core.memory as mem
        f, s = insn.fields, runner.state
        bank = 8 if F(f, "g") else 0
        iv = s.uregs[16 + F(f, "i") + bank]
        if not isinstance(iv, fx.Const):
            return None
        if t == "3d":
            mv = s.uregs[32 + F(f, "m") + bank]
            if not isinstance(mv, fx.Const):
                return None
            a, reg = iv.value if F(f, "u") else (iv.value + mv.value) & 0xFFFFFFFF, F(f, "ureg")
        else:
            d6 = F(f, "data[5:5]") << 5 | F(f, "data[4:0]")
            a, reg = (iv.value + (d6 - 64 if d6 & 32 else d6)) & 0xFFFFFFFF, F(f, "dreg")
        pc = s.pc_sw
        if F(f, "d"):
            v = s.uregs.get(reg)
            if not isinstance(v, fx.Const):
                return None
            hi = (v.value >> 8) & 0xFF

            def post(r):
                mem._dm_write(r.state, a + 1, 1, fx.Const(hi))
                self.note("3d/4d store as 16 bits (AD)", pc)
            return post

        def post_load(r):
            lo, hb = r.state.uregs.get(reg), mem._dm_read(r.state, a + 1, 1)
            if isinstance(lo, fx.Const) and isinstance(hb, fx.Const):
                r.state.uregs[reg] = fx.Const((lo.value & 0xFF) | (hb.value & 0xFF) << 8)
                self.note("3d/4d load as 16 bits (AD)", pc)
        return post_load


def install(m4, leave_scaled=False) -> None:
    """m4's block runs use Audible from here on, and the routine gets its buffer"""
    class A(Audible):
        pass
    A.leave_scaled = NOT_UNSCALED if leave_scaled else ()
    base, call, poke = m4.fixups, m4.unpack_call, m4.m2.poke

    def fixups(hooks=None):
        f, g = base(hooks), A()
        g.hooks, g.simd_17a = f.hooks, f.simd_17a
        return g

    def unpack_call(state_runner, frame, i7=None):
        i7 = m4.m2.word_reg(state_runner, "I7") if i7 is None else i7
        r = call(state_runner, frame, i7=i7)
        poke(r.state, i7 + 4, UNPACK_ARG0)
        return r
    m4.fixups, m4.unpack_call = fixups, unpack_call


def snapshot(out) -> "pathlib.Path":
    """the engine-init snapshot under these corrections with the four sites left scaled (init sets FM TONE's voices up through
    them): its name carries the hash of this file and of sharc_dn2_fixups"""
    import hashlib
    h = hashlib.sha256(pathlib.Path(__file__).read_bytes() + pathlib.Path(fx.__file__).read_bytes()).hexdigest()[:12]
    return pathlib.Path(out) / f"audible_init_{h}.snap"


def build(image, digikit) -> None:
    """about 18 minutes on an idle machine:  pypy scripts/sharc_audible.py IMAGE DIGIKIT"""
    import tempfile
    import sharc_waverider_voice as m2
    m1, V = m2.m1, m2.V                                          # noqa: F841
    m2.OUT.mkdir(parents=True, exist_ok=True)
    dk = m1.Digikit(pathlib.Path(digikit))
    fx.bind(str(pathlib.Path(digikit) / "tools"))
    stream = m1.dn2_section7(pathlib.Path(image))
    with tempfile.TemporaryDirectory(dir=m2.OUT) as tmp:
        code, _, _ = m1.reader_code(False, pathlib.Path(tmp))
    mach = m2.Machine(dk, stream, code, m2.testtable.table())

    class A(Audible):
        leave_scaled = NOT_UNSCALED

    def fixups(accelerate):
        f = A()
        if accelerate:
            f.hooks[fx.SIN] = fx.native_sin
            for pc in fx.ADDITIVE:
                f.hooks[pc] = fx.native_additive
        return f
    mach.fixups = fixups
    to = snapshot(m2.OUT)
    r = m2.run_init(mach, to, True, 3)
    print({k: v for k, v in r.items() if k != "runner"}, to, flush=True)


if __name__ == "__main__":
    import sys
    build(sys.argv[1], sys.argv[2])
