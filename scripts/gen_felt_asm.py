"""Write csrc/waverider/sharc/felt.asm (dnfw.felt.program: FELT, the filter type on Lowpass 4's page) and resolve its jump targets with selas.

    python scripts/gen_felt_asm.py"""
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from dnfw.felt import program as FP  # noqa: E402
from dnfw.waverider import dsp  # noqa: E402

OUT = ROOT / "csrc" / "waverider" / "sharc" / "felt.asm"


def build() -> str:
    return FP.program(dsp.FELT_WORDS_DM, dsp.FILTER_LOOP[0])


def main() -> int:
    import sharc_resolve_jumps as R  # noqa: PLC0415
    with tempfile.TemporaryDirectory() as tmp:
        text, be, offs = R.resolve(build(), dsp.FELT_SW, pathlib.Path(tmp))
    print(f"felt.asm resolved at sw {dsp.FELT_SW:#x}: {len(offs)} instructions, {len(be)} bytes")
    OUT.write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
