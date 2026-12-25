"""0.62-t16: what the naming screen hands on (csrc/sampler/rec.c name_done, compiled for the host): no space first, no '/' in a folder's name,
and a folder that was not made is said (the t15 review's B11, C11)."""
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
REC = (ROOT / "csrc/sampler/rec.c").read_text(encoding="utf-8")


def func(head):
    a = REC.index(head)
    return REC[a:REC.index("\n}\n", a) + 3]


@pytest.fixture(scope="module")
def done(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        pytest.skip("no host C compiler")
    long_ = int(re.search(r"#define NM_LONG (\d+)", REC).group(1))
    body = func("static void name_done(void)\n{").replace("*(volatile u32 *)0x4058E8D4u", "77u")
    assert "0x4058E8D4" not in body
    d = tmp_path_factory.mktemp("n")
    (d / "n.c").write_text(f'''#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned u32; typedef unsigned char u8;
#define NM_LONG {long_}
enum {{ PH_REC, PH_ASSIGN, PH_NAME }};
static char nm_text[NM_LONG + 1]; static int nm_max = NM_LONG, nm_only, as_done, rec_phase = PH_NAME, as_confirm, rec_overlay = 1, trim_slot = 5;
const char *smp_fb_say = 0; u32 smp_fb_say_at = 0; int smp_fb_store = 1, smp_fb_folder = 3; static int answer;
int smp_lib_folder_make_in(int p, const char *n) {{ printf("folder %d [%s]\\n", p, n); return answer; }}
void smp_lib_refresh(void) {{}}
void smp_name_set(int k, const char *n) {{ printf("name %d [%s]\\n", k, n); }}
const char *smp_long_name(int k) {{ return "OLD"; }}
void smp_rec_store_named(int k, const char *n) {{ printf("store %d [%s]\\n", k, n); }}
''' + body + '''
int main(int c, char **v) { nm_only = atoi(v[1]); answer = atoi(v[2]); strncpy(nm_text, v[3], NM_LONG); name_done();
  printf("say [%s] phase %d\\n", smp_fb_say ? smp_fb_say : "", rec_phase); return 0; }
''')
    subprocess.run([cc, "-w", "-o", str(d / "n"), str(d / "n.c")], check=True)
    return lambda only, ans, text: subprocess.run([str(d / "n"), str(only), str(ans), text], capture_output=True, text=True,
                                                  check=True).stdout.splitlines()


def test_a_folders_name(done):
    assert done(2, 4, "DRUMS") == ["folder 3 [DRUMS]", "say [] phase 0"]
    assert done(2, 4, "A/B ") == ["folder 3 [A-B]", "say [] phase 0"]
    assert done(2, 4, "  KICKS") == ["folder 3 [KICKS]", "say [] phase 0"]
    assert done(2, 4, "   ") == ["say [] phase 0"]


def test_a_folder_not_made_is_said(done):
    assert done(2, -1, "DRUMS") == ["folder 3 [DRUMS]", "say [FOLDER NOT MADE] phase 0"]


def test_a_samples_name(done):
    assert done(1, 0, " KICK 1/2 ") == ["name 5 [KICK 1/2]", "say [] phase 0"]
    assert done(0, 0, "REC007") == ["name 5 [REC007]", "store 5 [REC007]", "say [] phase 1"]
    assert done(0, 0, "") == ["store 5 [OLD]", "say [] phase 1"]
