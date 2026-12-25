"""Fresh Eyes 3: where an engine's scratch words go.

I5 points into the scratch all through a voice. A compute can carry a load or a store beside it (one instruction, one cycle)
only when the word is within -32..31 words of the pointer, and FASCIA 1's words, which no longer ship, filled that window:
every live engine's words sat after it. HOT_FIRST puts the pool's constants, the slot and each engine's most used words
(hot.json, counted by scripts/fe3_hot_layout.py) in the window. Every engine's scratch is its own for one voice's block,
so the engines share the places. The same operations on the same values. False: the layout as before."""
from __future__ import annotations

import json
import pathlib

HOT_FIRST = True
NEAR = 32                                      # words each side of I5 a packed transfer reaches
SHARED = ("t", "tanh_x", "tanh_n")             # words more than one machine's code (or the walk's) uses
LISTS = pathlib.Path(__file__).with_name("hot.json")


def order(words, pool, win: int) -> list[str]:
    """FASCIA 1's words and the pool, so that SHARED and POOL are the first within NEAR of I5 (scratch + WIN words)"""
    keep = [*SHARED, *pool]
    rest = [w for w in words if w not in keep]
    return rest[:win - NEAR] + keep + rest[win - NEAR:]


# words an engine reaches by a pointer too (rows of them): they stay with the arrays, so that nothing but DM(k, I5) reaches the window
# (perc.asmopt counts on it; scripts/fe3_window_check.py)
APART = {"strata": ("bc0", "bc1", "bc2", "bc3")}
PLACED: dict = {}                              # {engine: its last C}, for the scripts


def free(fascia) -> tuple[list[int], list[int]]:
    """the window's places an engine may use (FASCIA 1's transient words): (within NEAR of I5, the others)"""
    used = {fascia.C[w] for w in SHARED} | set(fascia.pool)
    lo = fascia.base5 - 4 * NEAR
    all_ = [a for a in range(fascia.scratch, fascia.arrays, 4) if a not in used]
    return [a for a in all_ if lo <= a < lo + 8 * NEAR], [a for a in all_ if not lo <= a < lo + 8 * NEAR]


def place(engine: str, fascia, names, at: int, only: bool = False) -> tuple[dict[str, int], int]:
    """({word: address}, the address after the words) for ENGINE's NAMES: its most used in the window, the rest from AT.
    ONLY: just the words the window takes"""
    names = list(names)
    C = {}
    if HOT_FIRST:
        apart = APART.get(engine, ())
        hot = [n for n in json.loads(LISTS.read_text(encoding="utf-8")).get(engine, []) if n in names and n not in apart]
        if not only:
            hot += [n for n in names if n not in hot and n not in apart]
        near, far = free(fascia)
        C = dict(zip(hot, near + far))
    for n in names:
        if n not in C and not only:
            C[n] = at
            at += 4
    PLACED[engine] = C
    return C, at
