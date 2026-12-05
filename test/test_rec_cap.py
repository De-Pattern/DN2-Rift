"""RIFT v0.47 (the v0.46 review's P-B1): the RECORDER's S FREE and CUT are held to the DSP's longest take, so the
page's 66 s is the program's REC_FRAMES"""
import pathlib
import re

from dnfw.sampler import machines as SM

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_the_pages_cap_is_the_dsps_longest_take():
    src = (ROOT / "csrc/sampler/smp_page.c").read_text(encoding="utf-8")
    m = re.search(r"u32 cap = rec_room / 2u < (\d+)u \* (\d+)u \? rec_room / 2u : (\d+)u \* (\d+)u;", src)
    assert m, "the cap's line"
    a, b, c, d = (int(x) for x in m.groups())
    assert a * b == c * d == SM.REC_FRAMES
