"""The two section 3 images scripts/emu_export_soak.py runs: the link as it is (`new`) and, compiled from the same
sources with SMP_EX_TASK 0, as it was before v0.62 (`old`). For the emulator only; nothing here is a build to flash.

    python3 scripts/build_export_soak.py ../Digitone_II_OS1.11.syx OUT_DIR        # OUT_DIR/{new,old}/ and {new,old}.json
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dnfw.cli.files import read_image                      # noqa: E402
from dnfw.firmware.load import load                        # noqa: E402
from dnfw.mods import waverider as W                       # noqa: E402
from dnfw.patch.assemble import assemble                   # noqa: E402
from dnfw.waverider import coldfire as CF                  # noqa: E402
from dnfw.waverider import cpage                           # noqa: E402


def main() -> int:
    stock_syx, out = read_image(pathlib.Path(sys.argv[1])), pathlib.Path(sys.argv[2])
    stock = load(stock_syx).container.find(3).unpack()
    for name in ("new", "old"):
        os.environ.pop("DNFW_SMP_EX_TASK", None)
        if name == "old":
            os.environ["DNFW_SMP_EX_TASK"] = "0"
            built = CF.compose(stock, assemble, cpage.compile_page)
            W.SPEC.update(edits=sorted((e.to_json() for e in built["edits"]), key=lambda e: e["va"]), layout=built["layout"],
                          **{k: {"load": built[k]["load"], "code": built[k]["code"].hex()}
                             for k in ("chunk", "c_chunk", "machines_chunk")})
        section = W.apply(load(stock_syx)).payloads[W.MAIN_OS]
        (out / name).mkdir(parents=True, exist_ok=True)
        (out / name / "section_3_MAIN_OS.bin").write_bytes(section)
        (out / f"{name}.json").write_text(json.dumps(W.SPEC["layout"]))
        print(f"{name}: {len(section):,} B, the C chunk {len(W.SPEC['c_chunk']['code']) // 2:,} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
