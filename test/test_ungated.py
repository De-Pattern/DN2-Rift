"""Every test file is in the ship gate's unit step, or here with the reason it is not (2026-12-21: 62 were in neither, and five of their
tests had gone stale unseen)."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
NOT_IN_THE_GATE = {
    "needs scipy or numba, which the gate's Python has not":
        "a2f_program fascia_golden fascia_live fascia_model organ_live organ_ref silt_live smear_ddr",
    "minutes long":
        "a2f_long a2f_slots md",
    "needs Windows":
        "telemetry",
    "open: names instruction words and text in RIFT's own code as addresses":
        "mods_ramcheck",
    "the DN2 mk2 mod's, or tools no build uses":
        "agreement arpmodes_mod arpplocks_mod compare dn2live dn2samples_export dn2sharc_load encode87 extract_names fxmod_mod gate_f js_arpmodes js_codec js_firmware js_fxmod js_lfo4 js_mod js_platform lfo4_ext lfo4_mod lfo4_sites params paramtable patch ping_live rebuild recovery_shape roundtrip sharc_object songguard_mod symbolmap trace transplant usbprobe waverider waverider_slicer",
}


def test_every_test_file_is_in_the_gate_or_named_here():
    gate = set(re.findall(r'"test/test_(\w+)\.py"', (ROOT / "scripts/ship_gate.py").read_text(encoding="utf-8")))
    here = {n for v in NOT_IN_THE_GATE.values() for n in v.split()}
    files = {p.stem[5:] for p in (ROOT / "test").glob("test_*.py")}
    assert files == gate & files | here, (files - gate - here, here - files)
    assert not gate & here, gate & here
