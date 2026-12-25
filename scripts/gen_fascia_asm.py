"""Write FASCIA's SHARC source, csrc/waverider/sharc/fascia.asm (docs/fascia.md), and its DDR
tables, src/dnfw/fascia/tables.json.

    python scripts/gen_fascia_asm.py [--no-resolve]

The program is `dnfw.fascia.program.program`: the same calls that, run in Python, are the model
the SHARC runner holds the assembled code to (scripts/sharc_waverider_m5.py, step fascia), and
that test_fascia_program holds to dnfw.fascia.live bit for bit. This writes its assembly text,
then fills in every branch target with selas's own layout at its L2 load address
(scripts/sharc_resolve_jumps.py), unless --no-resolve. Assemble it with
`scripts/gen_waverider_sharc.py --assemble`.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw.fascia import program as P     # noqa: E402
from dnfw.waverider import dsp           # noqa: E402

OUT = ROOT / "csrc" / "waverider" / "sharc" / "fascia.asm"


def build() -> str:
    return P.program(P.layout(), dsp.PING_SW)     # entered from smp.asm's tail; on to the shared tail


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-resolve", action="store_true")
    a = ap.parse_args(argv)
    P.write_tables_json()
    from dnfw.fascia2 import slot as V2S    # noqa: PLC0415
    V2S.write_tables_json()                 # 2026-12-21: FASCIA 2's (fascia.machines.FASCIA_V1 False)
    from dnfw.organ import program as OP   # noqa: PLC0415
    OP.write_ddr_json()                     # RIFT: ORGAN (type 19) runs in the same program
    from dnfw.silt import program as SP    # noqa: PLC0415
    SP.write_ddr_json()                     # RIFT: and SILT (type 20)
    from dnfw.silt2 import slot as S2S      # noqa: PLC0415
    S2S.write_tables_json()                 # 2026-12-22: SILT 2's (silt.machines.SILT_V1 False)
    from dnfw.ligature import program as LP    # noqa: PLC0415
    LP.write_ddr_json()                     # RIFT: and LIGATURE (type 21)
    from dnfw.junction import program as DP    # noqa: PLC0415
    DP.write_ddr_json()                     # RIFT v0.43: and JUNCTION (type 22, DIGIDRUM's slot)
    from dnfw.plateau import program as XP    # noqa: PLC0415
    XP.write_ddr_json()                     # RIFT v0.17: and PLATEAU (type 24)
    from dnfw.contour import program as CP    # noqa: PLC0415
    CP.write_ddr_json()                     # RIFT v0.20: and CONTOUR (type 25)
    from dnfw.spall import program as SPP    # noqa: PLC0415
    SPP.write_ddr_json()                    # RIFT v0.25: and SPALL (type 26)
    from dnfw.contact import program as CNP    # noqa: PLC0415
    CNP.write_ddr_json()                    # RIFT: and CONTACT (type 27, the FX machine)
    from dnfw.chorus import program as CHP    # noqa: PLC0415
    CHP.write_ddr_json()                    # RIFT v0.33: and CHORUS (type 28, kittito's Monomachine chorus)
    from dnfw.strata import program as STP    # noqa: PLC0415
    STP.write_ddr_json()                    # RIFT v0.41: and STRATA (type 29)
    text = build()
    from dnfw.perc import asmopt     # noqa: PLC0415
    if asmopt.ON:                    # Fresh Eyes 3: the same results in fewer instructions, every stretch checked (perc.asmopt)
        (ROOT / "out").mkdir(exist_ok=True)
        mark = asmopt.stamp(text)
        text = asmopt.optimize(text, log=print, cache_file=ROOT / "out" / "asmopt_cache.json", pairs_file=ROOT / "out" / "asmopt_pairs.json")
        text = mark + "\n" + text
    if not a.no_resolve:
        import sharc_resolve_jumps as R  # noqa: PLC0415  (selas)
        with tempfile.TemporaryDirectory() as tmp:
            text, be, offs = R.resolve(text, dsp.FSC_SW, pathlib.Path(tmp))
        print(f"resolved at sw {dsp.FSC_SW:#x}: {len(offs)} instructions, {len(be)} bytes")
    OUT.write_text(text, encoding="utf-8", newline="\n")
    n = sum(1 for ln in text.splitlines() if ln.startswith("      ") and not ln.strip().startswith("//"))
    print(f"wrote {OUT.relative_to(ROOT)}: {n} instructions; {P.TABLES_JSON.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
