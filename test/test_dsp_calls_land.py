"""Every absolute jump of our DSP code, and every jump we patch into stock's, reaches code the built image loads (2027-01-01, from DN2 mk2)."""
import os
import pathlib
import re

import pytest

from dnfw.image import bootstream
from dnfw.glass import coldfire as _glc
from dnfw.waverider import dsp

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHARC = ROOT / "csrc" / "waverider" / "sharc"
# (the review of 0.62-t25, C6: from dsp.objects(), so a new object is checked without a word here; a2f is loaded only with GLASS's filters)
LOADED = [n for n in dsp.objects() if (SHARC / f"{n}.asm").exists() and (n != "a2f" or _glc.ON)]


@pytest.fixture(scope="module")
def image():
    d = pathlib.Path(os.environ.get("DT2_SECTIONS", ROOT.parent / "sec111"))
    found = [p for p in sorted(d.glob("section_7_*")) if p.is_file()]
    if not found:
        pytest.skip("stock 1.11's section 7 is not beside the tree")
    return dsp.section7(found[0].read_bytes())


def test_every_absolute_jump_of_ours_lands_on_loaded_code(image):
    seen, lost = 0, []
    for name in LOADED:
        text = re.sub(r"//.*", "", (SHARC / f"{name}.asm").read_text(encoding="utf-8"))
        for t in sorted(set(re.findall(r"\b(?:CJUMP|JUMP|CALL)\s*\(?\s*(0x[0-9a-fA-F]{6})\b", text))):
            seen += 1
            if not any(dsp.code_at(image, int(t, 16))):
                lost.append(f"{name}.asm jumps to {t}")
    assert not lost, lost[:10]
    assert seen > 100 and {"perc", "smp", "smear", "fascia", "mverb", "route", "pvmix", "park"} <= set(LOADED)


def test_a_missing_object_is_refused(image):
    """the control: the same image with park.asm's first six bytes zeroed where entry_mark's patch leads, and with pvmix.asm's"""
    for jump in ("pvmix_jump", "emark_jump"):
        b = dsp.objects()[jump]
        sw = b[2] << 16 | b[5] << 8 | b[4]
        out = bytearray(image)
        bootstream.write_span(out, dsp.code_load(sw), bytes(6))
        with pytest.raises(dsp.DspError, match=jump):
            dsp._check_calls_land(bytes(out))
    dsp._check_calls_land(image)
