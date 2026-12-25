"""Fresh Eyes 3: a RIFT machine's choice under a knob, a fast knob and a write that is no knob's (csrc/sampler/fmt.c fsc_quant, compiled for the
host), and what counts as a fresh page (csrc/sampler/smp_page.c)."""
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FMT = (ROOT / "csrc/sampler/fmt.c").read_text(encoding="utf-8")


def func(name):
    a = FMT.index(re.search(rf"\nstatic int {name}\(.*\n\{{", FMT).group(0))
    return FMT[a:FMT.index("\n}\n", a) + 3]


@pytest.fixture(scope="module")
def play(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("q")
    body = "".join(func(n) for n in ("fsc_j", "fsc_kn", "fsc_rep", "fsc_quant"))
    body = body.replace("*(volatile u32 *)0x4058E8D4u", "NOW").replace('__attribute__((section(".data")))', "")
    assert "0x4058E8D4" not in body
    (d / "q.c").write_text('''#include <stdio.h>
#include <stdlib.h>
typedef unsigned u32; typedef unsigned char u8;
typedef struct { int n; int slot[8], lo[8], top[8], choices[8]; } wr_mach_t;
static u32 NOW = 100000; int fq_click = 0, fsc_q_off = 0, smp_knob_d = 0; u32 smp_knob_at = 0;
#define KNOB_FRESH 150u
#define FSC_DETENTS 4
''' + body + '''
/* argv: choices, start choice, then turns: k<delta> a knob's, m<value> a write; prints the choice after each */
int main(int c, char **v) { wr_mach_t M = {1, {3}, {0}, {127}, {atoi(v[1])}}; int val = fsc_rep(&M, 0, atoi(v[2])) << 8;
  for (int i = 3; i < c; i++) { int x = atoi(v[i] + 1), to; NOW += 1000;
    if (v[i][0] == 'k') { smp_knob_d = x; smp_knob_at = NOW; to = (val >> 8) + x; } else to = x;
    if (to < 0) to = 0;
    if (to > 127) to = 127;
    val = fsc_quant(&M, 3, val, to << 8); printf("%d ", (fsc_kn(&M, 0, val >> 8) * M.choices[0]) >> 7); } return 0; }
''')
    subprocess.run([cc, "-w", "-o", str(d / "q"), str(d / "q.c")], check=True)
    return lambda n, o, *t: [int(x) for x in subprocess.run([str(d / "q"), str(n), str(o), *t], capture_output=True, text=True, check=True).stdout.split()]


@pytest.mark.parametrize("n", [2, 3, 4, 5, 6, 7, 8, 10])
def test_four_slow_detents_move_one_choice(play, n):
    assert play(n, 0, *["k1"] * 8) == [0, 0, 0, 1, 1, 1, 1, min(2, n - 1)]
    assert play(n, n - 1, *["k-1"] * 4) == [n - 1] * 3 + [n - 2]


@pytest.mark.parametrize("n", [2, 3, 4, 5, 6])
def test_a_fast_turn_always_moves(play, n):
    """before: from the middle of a choice 32 wide a turn of 9 to 15 landed in the same choice and nothing moved"""
    for d in range(9, 40):
        assert play(n, 0, f"k{d}")[0] >= 1, d
        assert play(n, n - 1, f"k-{d}")[0] <= n - 2, d


def test_a_write_that_is_no_knobs_is_taken(play):
    """before: MIDI from 57 to 65 on ten choices was counted one detent and thrown away"""
    for n in (2, 3, 4, 5, 6, 7, 8, 10):
        for a in range(n):
            for v in range(128):
                assert play_fast(play, n, a, v), (n, a, v)
            break                                       # one start for every value (the starts are alike)


def play_fast(play, n, a, v):
    return play(n, a, f"m{v}")[0] == (v * n) >> 7


def test_another_track_is_a_fresh_page():
    t = (ROOT / "csrc/sampler/smp_page.c").read_text(encoding="utf-8")
    line = next(x for x in t.split("\n") if "int fresh = " in x)
    assert "UI_TRACK" in line and "ln_draw_n" in line
    assert t.index("#define UI_TRACK ") < t.index(line)


# the sample machines' choices (PLAY, MODE, BARS, GRID, SEG): smp_quant's loop, its table in place of smp_q

@pytest.fixture(scope="module")
def smp(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        pytest.skip("no host C compiler")
    a = FMT.index("\nint smp_quant(u8 *s, int slot, int value, u32 id)")
    a = FMT.index("    int old = *(volatile u16 *)(s + SOUND_VALUES + 2 * slot);\n    int oc = old >> 8, nc = (value >> 8) & 0xFF, d = nc - oc;\n", a)
    b = FMT.index("        return q->rep[z] << 8;\n    }\n", FMT.index("        if (d >= -8 && d <= 8) {                /* a detent", a))
    loop = FMT[a:b] + "        return q->rep[z] << 8;\n    }\n"
    loop = loop.replace("int old = *(volatile u16 *)(s + SOUND_VALUES + 2 * slot);", "int old = val;", 1)
    loop = loop.replace("*(volatile u32 *)0x4058E8D4u", "NOW").replace('__attribute__((section(".data")))', "")
    assert "0x4058E8D4" not in loop
    d = tmp_path_factory.mktemp("s")
    (d / "s.c").write_text('''#include <stdio.h>
#include <stdlib.h>
typedef unsigned u32;
struct smp_q { int slot, types, n; int th[8], rep[8]; };
static struct smp_q smp_q[1];
static u32 NOW = 100000, smp_knob_at; static int fq_click, smp_knob_d;
enum { SMP_NQ = 1, KNOB_FRESH = 150, SMP_SEG_SLOT = 99, SEG_DETENTS = 3, SMP_PLAY_REC = 98, PLAY_DETENTS = 2, CHOICE_DETENTS = 4 };
''' + func("zone_of") + '''
static int quant(int val, int slot, int value, u32 id) { int type = 0;
''' + loop + '''    return value; }
int main(int c, char **v) { int n = atoi(v[1]); struct smp_q *q = smp_q; q->slot = 3; q->types = 1; q->n = n;
  for (int i = 0; i < n; i++) { q->th[i] = (i + 1) * 128 / n; q->rep[i] = (2 * i + 1) * 64 / n; }
  int val = q->rep[atoi(v[2])] << 8;
  for (int i = 3; i < c; i++) { int x = atoi(v[i] + 1), to; NOW += 1000;
    if (v[i][0] == 'k') { smp_knob_d = x; smp_knob_at = NOW; to = (val >> 8) + x; } else to = x;
    if (to < 0) to = 0;
    if (to > 127) to = 127;
    val = quant(val, 3, to << 8, 0); printf("%d ", zone_of(q, val >> 8)); } return 0; }
''')
    subprocess.run([cc, "-w", "-o", str(d / "s"), str(d / "s.c")], check=True)
    return lambda n, o, *t: [int(x) for x in subprocess.run([str(d / "s"), str(n), str(o), *t], capture_output=True, text=True, check=True).stdout.split()]


@pytest.mark.parametrize("n", [2, 3, 4, 6])
def test_sample_machines_choices(smp, n):
    assert smp(n, 0, *["k1"] * 4) == [0, 0, 0, 1]                       # four slow detents, as before
    assert smp(n, n - 1, *["k-1"] * 4) == [n - 1] * 3 + [n - 2]
    for d in range(9, 40):                                              # a fast turn moves one at least
        assert smp(n, 0, f"k{d}")[0] >= 1 and smp(n, n - 1, f"k-{d}")[0] <= n - 2, d
    for v in range(0, 128, 3):                                          # MIDI's or randomize's value is the choice it names
        z = next(i for i in range(n) if v < (i + 1) * 128 // n)
        assert smp(n, 0, f"m{v}")[0] == z, v
