"""Package Waverider's SHARC objects for `dnfw.waverider.dsp` (Milestone 5).

    python scripts/gen_waverider_sharc.py [--assemble]

`dnfw.waverider.dsp` applies committed objects, never an assembler, so the mod runs
anywhere. This writes `src/dnfw/waverider/sharc_code.json` from:

- every object under `csrc/waverider/sharc/` the build ships (PERC, the filters, the
  machines, the stubs) -- each (re)written from its `.asm` with selas when `--assemble`;
- the entry `JUMP 0x180200;`, one selas-assembled instruction (`--assemble`), or
  the previous `sharc_code.json`'s copy.

Each object carries its source's sha256 (LF-normalised), and without `--assemble` a
source that no longer matches its committed object is refused, as the Milestone 3/4
gates do. selache (GPL-3.0) is a tool here; nothing of it is copied.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw.waverider import dsp  # noqa: E402

SHARC = ROOT / "csrc" / "waverider" / "sharc"
TOOLCHAIN = "selache selas -proc ADSP-21569 (js216/selache 2b26d3b, GPL-3.0, WSL)"
ENTRY_LINE = f"JUMP {dsp.COUNT_SW:#x};"           # the block counter, which goes on to PERC
IDLE_LINE = f"JUMP {dsp.IDLE_SW:#x};"
EMARK_LINE = f"JUMP {dsp.EMARK_SW:#x};"
SLIP_LINE = f"IF NOT SZ JUMP {dsp.SLIP_SW:#x};"   # DN2 mk2's F28 (RIFT 0.62-t3): the audio task's skip, via the page flip
LOOKUP_LINE = f"I5 = {dsp.LOOKUP16_DM:#x};"
MVERB_LINE = f"JUMP {dsp.MVERB_SW:#x};"           # RIFT v0.21: the stock reverb core's call, to the master reverb
ROUTE_LINE = f"JUMP {dsp.ROUTE_SW:#x};"           # RIFT v0.44: stock's per-track routing, via the zero routine
PVMIX_LINE = f"JUMP {dsp.PVMIX_SW:#x};"           # v0.25: the driver's call of 0x1c9d3f, via the preview        # the machine lookup's base (v0.13)


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def committed(name: str) -> dict:
    src, obj = SHARC / f"{name}.asm", SHARC / f"{name}.json"
    spec = json.loads(obj.read_text(encoding="utf-8"))
    if spec["source_sha256"] != sha(src):
        raise SystemExit(f"{obj.name} is stale for {src.name}: rerun with --assemble")
    return spec


def assemble(name: str, load_sw: int, work: pathlib.Path) -> dict:
    import sharc_waverider_m3 as m3  # noqa: PLC0415  (needs WSL only when assembling)
    src = SHARC / f"{name}.asm"
    be, offsets = m3._selas(src, work)
    spec = {"source": src.relative_to(ROOT).as_posix(), "source_sha256": sha(src),
            "toolchain": TOOLCHAIN, "section": "seg_pmco", "load_sw": hex(load_sw),
            "object_parcels_be": be.hex(), "instruction_offsets": offsets}
    (SHARC / f"{name}.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8",
                                        newline="\n")
    return spec


def one_jump(line: str, at_sw: int, work: pathlib.Path) -> dict:
    import sharc_waverider_m3 as m3  # noqa: PLC0415
    be, _ = m3._selas_line(line, work)
    return {"source": line, "toolchain": TOOLCHAIN, "at_sw": hex(at_sw), "object_parcels_be": be.hex()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--assemble", action="store_true")
    a = ap.parse_args(argv)
    old = json.loads(dsp.CODE.read_text(encoding="utf-8")) if dsp.CODE.exists() else {}
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        if a.assemble:
            perc = assemble("perc", dsp.PERC_SW, work)
            smp = assemble("smp", dsp.SMP_SW, work)
            idle = assemble("idle_load", dsp.IDLE_SW, work)
            count = assemble("block_count", dsp.COUNT_SW, work)
            emark = assemble("entry_mark", dsp.EMARK_SW, work)
            slip = assemble("page_slip", dsp.SLIP_SW, work)
            sjump = one_jump(SLIP_LINE, dsp.SLIP_SITE_SW, work)
            ping = assemble("ping", dsp.PING_SW, work)
            pvmix = assemble("pvmix", dsp.PVMIX_SW, work)
            fascia = assemble("fascia", dsp.FSC_SW, work)
            smear = assemble("smear", dsp.SMEAR_SW, work)          # RIFT v0.16
            mverb = assemble("mverb", dsp.MVERB_SW, work)          # RIFT v0.21
            mjump = one_jump(MVERB_LINE, dsp.MVERB_SITE_SW, work)
            route = assemble("route", dsp.ROUTE_SW, work)          # RIFT v0.44
            a2f = assemble("a2f", dsp.A2F_SW, work)                # RIFT v0.45
            park = assemble("park", dsp.PARK_SW, work) if dsp.PARK else None   # Fresh Eyes 2
            felt = assemble("felt", dsp.FELT_SW, work) if dsp.FELT else None   # the filter type on Lowpass 4's page
            metro = assemble("metro", dsp.METRO_SW, work) if dsp.METRO else None   # the metronome out of MAIN takes
            fxr, fjumps = None, []
            if dsp.FXREST:                                         # 0.62-t15: silent send effects rest
                from dnfw.waverider import fxrest as FX  # noqa: PLC0415
                import sharc_resolve_jumps as RJ  # noqa: PLC0415
                fxr = assemble("fxrest", dsp.FXR_SW, work)
                lab = RJ.labels((SHARC / "fxrest.asm").read_text(encoding="utf-8"))
                fjumps = [one_jump(f"CJUMP {dsp.FXR_SW + fxr['instruction_offsets'][lab[f'wr_fx_{e.name}']] // 2:#x} (DB);",
                                   e.site, work) for e in FX.EFFECTS]
            chr_, cjumps = None, []
            if dsp.CHREST:                                         # 2026-12-26: stages of stock's track chain that do nothing
                import sharc_resolve_jumps as RJ  # noqa: PLC0415
                chr_ = assemble("chrest", dsp.CHREST_SW, work)
                lab = RJ.labels((SHARC / "chrest.asm").read_text(encoding="utf-8"))
                at = lambda n: dsp.CHREST_SW + chr_["instruction_offsets"][lab[n]] // 2       # noqa: E731
                cjumps = [one_jump(f"CJUMP {at('wr_od'):#x} (DB);", dsp.OD_SITES[0], work), one_jump(f"JUMP {at('wr_sends'):#x};", dsp.SENDS_SITE_SW, work),
                          one_jump(f"JUMP {at('wr_op'):#x};", dsp.OP_SW, work)]
            rjump = one_jump(ROUTE_LINE, dsp.ROUTE_SITE_SW, work)
            from dnfw.route import program as _RP  # noqa: PLC0415
            rstock = one_jump(_RP.ZERO_SITE_STOCK, dsp.ROUTE_SITE_SW, work)
            pjump = one_jump(PVMIX_LINE, dsp.PVMIX_SITE_SW, work)
            ejump = one_jump(EMARK_LINE, dsp.CALL_SITE_SW, work)
            lptr = one_jump(LOOKUP_LINE, dsp.LOOKUP_SITE_SW, work)
            jump = one_jump(ENTRY_LINE, dsp.ENTRY_SW, work)
            ijump = one_jump(IDLE_LINE, dsp.IDLE_SITE_SW, work)
        else:
            perc = committed("perc")
            smp = committed("smp")
            idle = committed("idle_load")
            count = committed("block_count")
            emark = committed("entry_mark")
            slip = committed("page_slip")
            sjump = old["slip_jump"]
            ping = committed("ping")
            pvmix = committed("pvmix")
            fascia = committed("fascia")
            smear = committed("smear")
            mverb = committed("mverb")
            mjump = old["mverb_jump"]
            route = committed("route")
            a2f = committed("a2f")
            park = committed("park") if dsp.PARK else None
            felt = committed("felt") if dsp.FELT else None
            metro = committed("metro") if dsp.METRO else None
            fxr, fjumps = (committed("fxrest"), old["fxrest_jumps"]) if dsp.FXREST else (None, [])
            chr_, cjumps = (committed("chrest"), old["chrest_jumps"]) if dsp.CHREST else (None, [])
            rjump, rstock = old["route_jump"], old["route_site_stock"]
            pjump = old["pvmix_jump"]
            ejump = old["emark_jump"]
            lptr = old["lookup_ptr"]
            if "entry_jump" not in old or "idle_jump" not in old:
                raise SystemExit("no entry or idle JUMP committed yet: run with --assemble")
            jump, ijump = old["entry_jump"], old["idle_jump"]
    spec = {"note": "generated by scripts/gen_waverider_sharc.py; do not edit",
            "perc": {k: v for k, v in perc.items() if k != "instruction_offsets"},
            "smp": {k: v for k, v in smp.items() if k != "instruction_offsets"},
            "entry_jump": jump,
            "idle_load": {k: v for k, v in idle.items() if k != "instruction_offsets"},
            "idle_jump": ijump,
            "block_count": {k: v for k, v in count.items() if k != "instruction_offsets"},
            "entry_mark": {k: v for k, v in emark.items() if k != "instruction_offsets"},
            "emark_jump": ejump,
            "page_slip": {k: v for k, v in slip.items() if k != "instruction_offsets"},
            "slip_jump": sjump,
            "lookup_ptr": lptr,
            "ping": {k: v for k, v in ping.items() if k != "instruction_offsets"},
            "pvmix": {k: v for k, v in pvmix.items() if k != "instruction_offsets"},
            "pvmix_jump": pjump,
            "fascia": {k: v for k, v in fascia.items() if k != "instruction_offsets"},
            "smear": {k: v for k, v in smear.items() if k != "instruction_offsets"},
            "mverb": {k: v for k, v in mverb.items() if k != "instruction_offsets"},
            "mverb_jump": mjump,
            "route": {k: v for k, v in route.items() if k != "instruction_offsets"},
            "route_jump": rjump, "route_site_stock": rstock,
            "a2f": {k: v for k, v in a2f.items() if k != "instruction_offsets"}}
    if felt is not None:
        spec["felt"] = {k: v for k, v in felt.items() if k != "instruction_offsets"}
    if metro is not None:
        spec["metro"] = {k: v for k, v in metro.items() if k != "instruction_offsets"}
    if fxr is not None:
        spec["fxrest"] = {k: v for k, v in fxr.items() if k != "instruction_offsets"}
        spec["fxrest_jumps"] = fjumps
    if chr_ is not None:
        spec["chrest"] = {k: v for k, v in chr_.items() if k != "instruction_offsets"}
        spec["chrest_jumps"] = cjumps
    if park is not None:
        spec["park"] = {k: v for k, v in park.items() if k != "instruction_offsets"}
    dsp.CODE.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {dsp.CODE.relative_to(ROOT)}: perc {len(perc['object_parcels_be']) // 2} B, ping {len(ping['object_parcels_be']) // 2} B, entry {len(jump['object_parcels_be']) // 2} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
