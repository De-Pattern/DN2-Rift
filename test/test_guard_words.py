"""stabilization (the Stability Auditor's F19, 2026-12-11): no two of the guard's words share an address.

The guard's words (0x2DE000..0x2DE180: the guard's own, idle_load's and block_count's) are fixed addresses picked by
hand. On 2026-12-11 the same "free" word (TRIGNOW's) was claimed twice in 75 minutes: once for DROPS and once in a
proposal for the tail's last reading. The memory trace cannot see such a clash (both users are listed owners of the
guard's share), so this test does: every named word in the range, in guard.py and in the other modules that name one,
is listed here by address, and two names may share an address only as a declared alias.
"""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dnfw.perc import guard as G  # noqa: E402

LO, HI = 0x2DE000, 0x2DE180
# names that are the same word on purpose
ALIASES = [{"GUARD", "LIMIT"},          # the guard's base is its first word
           {"TRIGNOW", "DROPS"},        # TRIGNOW unused since v0.55; the word is DROPS (F4)
           {"COST_PERC", "POSTC"}]      # RIFT v0.58 (the auditor's Ask 2): no PERC walk in RIFT; FASCIA's post costs
# words other modules name (their own constant for a word another owns)
OTHERS = {"BLOCKS": 0x2DE118, "BLOCKS_DM": 0x2DE118, "IDLE_STATE_DM": 0x2DE100}
SHARED_WITH_OTHERS = {0x2DE118, 0x2DE100}   # block_count's counter and idle_load's state: read by name elsewhere


def guard_words() -> dict[int, set[str]]:
    by: dict[int, set[str]] = {}
    for k, v in vars(G).items():
        if k.isupper() and isinstance(v, int) and not isinstance(v, bool) and LO <= v < HI:
            by.setdefault(v, set()).add(k)
    return by


def test_no_two_guard_names_share_a_word():
    for addr, names in guard_words().items():
        if len(names) > 1:
            assert any(names <= a for a in ALIASES), f"{hex(addr)} has {sorted(names)}: declare an alias or move one"


def test_other_modules_name_only_known_words():
    """a literal in 0x2DE000..0x2DE17F outside guard.py must be one of OTHERS (a new one: add it here, checked)"""
    pat = re.compile(r"\b(0x2DE[01][0-9A-F]{2})\b", re.I)
    for f in (ROOT / "src" / "dnfw").rglob("*.py"):
        if f.name == "guard.py" and f.parent.name == "perc":
            continue
        for m in pat.finditer(f.read_text()):
            a = int(m.group(1), 16)
            if LO <= a < HI:
                assert a in OTHERS.values(), f"{f.relative_to(ROOT)} names {m.group(1)}: not a known guard-range word"


# arrays: a name may start one; no other name may fall inside it (the Stability Auditor's note on F19: arrays are
# not single words)
ARRAYS = {"COST_PERC": 16, "COST_SMP": 16}


def test_no_name_inside_an_array():
    for arr, n in ARRAYS.items():
        lo = getattr(G, arr)
        hi = lo + 4 * n
        for k, v in vars(G).items():
            if k.isupper() and isinstance(v, int) and not isinstance(v, bool) and lo < v < hi and k != arr:
                raise AssertionError(f"{k} ({hex(v)}) lies inside {arr} ({hex(lo)}..{hex(hi)})")


def test_others_do_not_clash_with_guard_names():
    by = guard_words()
    for name, a in OTHERS.items():
        assert a not in by or a in SHARED_WITH_OTHERS, f"{name} at {hex(a)} is also guard's {sorted(by[a])}"
