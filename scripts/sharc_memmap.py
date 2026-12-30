"""Who touches which DSP memory: RIFT's code against the stock engine's (stabilization, step 2).

    python scripts/sharc_memmap.py --image STOCK_1.11 --digikit DIGIKIT_SHARCEMU \
        --steps stock,smp,rec,mainrec,pvmix,fascia,... --out out/memmap.json

Runs `sharc_waverider_m5` (the SHARC runner, its own scenes, unchanged) with a recorder on
every DM read and write (the same wrapping as `sharc_strict_memory`: digikit is untouched,
the run is the same run). Each access is filed by the code that made it: **ours** when the
instruction's address (pc, short-word) lies in one of RIFT's DSP objects
(`dnfw/waverider/sharc_code.json`: each object's `load_sw` and length), **stock** otherwise.
Addresses are kept a word at a time (4 bytes), in byte terms (the loader alias and the
normal-word forms of L1 folded onto the plain byte address).

The finding is the overlap: a word RIFT's code writes that stock code also reads or writes,
or a word stock code writes that RIFT's code reads. Most of those are the interfaces RIFT
means to share (the frame, the track buffers, the mix it adds to): `docs/memmap.md` lists
them as `shared` with a reason, and only an overlap outside them is reported as a clash.
The v0.53..v0.55 LONGHAND bug (MSTR DRIVE's glide words on the recorder's staged block,
0x2df800) is the kind it exists to catch: stock's recorder writes the block, ours read it
as their own state.

A runner's trace is evidence, not proof: code paths the scenes never reach are not in it.
The static half (stock's buffers from its own setup) is `docs/memmap.md`'s other column.
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))

ALIAS = 0x28000000
L1 = [(0x240000, 0x270000), (0x2C0000, 0x2F0000), (0x300000, 0x320000), (0x380000, 0x3A0000)]
NW = [(lo // 4, hi // 4) for lo, hi in L1]
L2 = (0x20000000, 0x20100000)
DDR = (0x80000000, 0xA0000000)
# the harness's own: the runner's stack (down from 0x300000) and m4's UNPACK_LOCAL
EXEMPT = [(0x2F0000, 0x300000), (0x284800, 0x284840)]

OURS: list[tuple[int, int, str]] = []            # (lo_sw, hi_sw, object)
# word (byte address & ~3) -> packed bits: owner k's read at bit 2k, its write at 2k+1 (OWNERS[k]; 0 is stock).
# A plain int per word: the runs touch millions of stock words (DDR delay lines) and a dict per word ran out of memory.
touched: dict[int, int] = {}
OWNERS: list[str] = ["stock"]
_owner_ix: dict[str, int] = {"stock": 0}


def unpack(v: int) -> dict:
    out = {}
    k = 0
    while v:
        if v & 3:
            out[OWNERS[k]] = v & 3
        v >>= 2
        k += 1
    return out


def ix(o: str) -> int:
    k = _owner_ix.get(o)
    if k is None:
        k = _owner_ix[o] = len(OWNERS)
        OWNERS.append(o)
    return k
# word -> a few (owner, kind, pc) examples
where: dict[int, list] = collections.defaultdict(list)
counts = collections.Counter()
EXEC: list = [None]                               # the pc of the instruction executing, None between steps


sys.path.insert(0, str(ROOT / "src"))
from dnfw.glass.coldfire import ON as A2F_ON     # noqa: E402  (ANALOG 2's filters loaded: a2f.asm)


def our_objects() -> list[tuple[int, int, str]]:
    d = json.loads((ROOT / "src/dnfw/waverider/sharc_code.json").read_text())
    out = []
    for name, v in d.items():
        if not isinstance(v, dict) or "load_sw" not in v:
            continue
        if name == "a2f" and not A2F_ON:          # assembled for its record, not loaded (0.62-t20: FELT stands in its room)
            continue
        lo = int(v["load_sw"], 16)
        par = v.get("object_parcels_be") or v.get("parcels_be") or ""
        n = len(par) // 4                         # 16-bit parcels: one short word each
        if n:
            out.append((lo, lo + n, name))
    return sorted(out)


_owner_cache: dict = {}


def owner(pc) -> str:
    o = _owner_cache.get(pc)
    if o is None:
        o = next((n for lo, hi, n in OURS if lo <= pc < hi), "stock")
        _owner_cache[pc] = o
    return o


def norm(a: int) -> int | None:
    """-> the plain byte address of a data access, or None (an MMR, nothing we map)."""
    if ALIAS <= a < ALIAS + 0x400000:
        a -= ALIAS
    for lo, hi in L1:
        if lo <= a < hi:
            return a
    for k, (lo, hi) in enumerate(NW):
        if lo <= a < hi:
            return a * 4
    if L2[0] <= a < L2[1] or DDR[0] <= a < DDR[1]:
        return a
    return None


def note(state, address, width, write: bool) -> None:
    a = getattr(address, "value", address)
    if not isinstance(a, int):
        return
    b = norm(a)
    if b is None:
        return
    if any(lo <= b < hi for lo, hi in EXEMPT):
        return
    pc = EXEC[0]
    if pc is None:                                # the harness's own pokes and reads (between steps)
        counts["harness"] += 1
        return
    o = owner(pc)
    bit = (2 if write else 1) << (2 * ix(o))
    for w in range(b & ~3, b + max(1, width), 4):
        old = touched.get(w, 0)
        if not old & bit:
            touched[w] = old | bit
            if (o != "stock" or old & ~3) and len(where[w]) < 6:
                where[w].append((o, "w" if write else "r", pc))
    counts[("ours" if o != "stock" else "stock", write)] += 1


# v0.59 (the Stability Auditor's seventeenth report): stock's reverb core and its three helpers are dropped from the image
# (dsp.DEAD_REVERB; their entries are traps): no instruction inside them may run in any SHARC part
from dnfw.waverider import dsp as _dsp            # noqa: E402
DEAD_CODE = _dsp.dead_code_sw() if _dsp.DEAD_REVERB else []
DEAD_LO = min((lo for lo, _ in DEAD_CODE), default=0)
DEAD_HI = max((hi for _, hi in DEAD_CODE), default=0)
dead_hits: dict = {}
stock_dead_runs = [0]                             # the control: stock's image runs its core


def install(runner_cls) -> None:
    step = getattr(runner_cls.step, "__wrapped_memmap__", runner_cls.step)

    def traced_step(self):
        EXEC[0] = pc = self.state.pc_sw
        if DEAD_LO <= pc < DEAD_HI:
            lo_ = next((lo for lo, hi in DEAD_CODE if lo <= pc < hi), None)
            if lo_ is not None:
                # (v0.59 gate run 3: the parts also run the STOCK image, beside ours, for the types 0-4 identity, and
                # there stock's reverb core is live. Only an image whose function entry here is our trap counts)
                ours = getattr(self._decode(lo_), "type_name", "") == "8a_rel"   # (the runner's own decode cache)
                if ours:
                    dead_hits[pc] = dead_hits.get(pc, 0) + 1
                else:
                    stock_dead_runs[0] += 1
        try:
            return step(self)
        finally:
            EXEC[0] = None
    traced_step.__wrapped_memmap__ = step
    runner_cls.step = traced_step
    import sharc_core.memory as mem
    orig_r, orig_w = mem._dm_read, mem._dm_write
    orig_r = getattr(orig_r, "__wrapped_memmap__", orig_r)
    orig_w = getattr(orig_w, "__wrapped_memmap__", orig_w)

    def r(state, address, width, *args, **kw):
        note(state, address, width, False)
        return orig_r(state, address, width, *args, **kw)

    def w(state, address, width, value):
        note(state, address, width, True)
        return orig_w(state, address, width, value)
    r.__wrapped_memmap__ = orig_r
    w.__wrapped_memmap__ = orig_w
    for m in list(sys.modules.values()):
        for name, new, old in (("_dm_read", r, orig_r), ("_dm_write", w, orig_w)):
            cur = getattr(m, name, None)
            if cur is old or getattr(cur, "__wrapped_memmap__", None) is old:
                try:
                    setattr(m, name, new)
                except (AttributeError, TypeError):
                    pass


def ranges(words: list[int]) -> list[tuple[int, int]]:
    out = []
    for w in sorted(words):
        if out and w == out[-1][1]:
            out[-1][1] = w + 4
        else:
            out.append([w, w + 4])
    return [tuple(x) for x in out]


def shared_list() -> list[tuple[int, int, str, frozenset]]:
    """docs/memmap.json's `shared`: [lo, hi) words meant to be shared, by the owners named (and only them)"""
    p = ROOT / "docs/memmap.json"
    if not p.exists():
        return []
    return [(int(e["lo"], 16), int(e["hi"], 16), e["name"], frozenset(e["owners"]))
            for e in json.loads(p.read_text())["shared"]]


def clash(d: dict) -> bool:
    """two owners on one word, one of OUR objects writing it: our write reaching stock or another of our
    objects, or stock (or another object) touching a word we keep. Our reads of what stock alone writes
    (the frame, its parameters) are inputs, not clashes."""
    if len(d) < 2:
        return False
    ours_w = [o for o, b in d.items() if o != "stock" and b & 2]
    return any(o != w for w in ours_w for o in d)


CODE_PAD = 64                                     # bytes after an object: the core fetches ahead of what it runs


def code_bytes() -> list[tuple[int, int, str]]:
    """[lo, hi) byte addresses, as the data side sees them, of our objects' code (L1: two bytes a short word; L2 at 0x20000000), with CODE_PAD after"""
    at = lambda sw: 0x20000000 + 2 * (sw - 0xB80000) if sw >= 0xB80000 else 2 * sw       # noqa: E731
    return [(at(lo), at(hi) + CODE_PAD, n) for lo, hi, n in OURS or our_objects()]


def on_code(words) -> list[tuple[int, str]]:
    """the words written on our code, (address, object). 2026-12-27 (DN2 mk2, the auditor's F83): the runner executes its own decoded copy, so a store over
    our code changes nothing there and would crash a unit: no part can see it but by the addresses"""
    c = code_bytes()
    return [(w, n) for w in sorted(words) for lo, hi, n in c if lo <= w < hi]


def analyse() -> dict:
    shared = shared_list()

    def known(w):
        owners = set(unpack(touched[w]))
        return next((n for lo, hi, n, ok in shared if lo <= w < hi and owners <= ok), None)
    clash_w = [w for w, v in touched.items() if v > 3 and clash(unpack(v))]
    per_obj = collections.defaultdict(list)
    for w, v in touched.items():
        if v <= 3:
            continue
        for o in unpack(v):
            if o != "stock":
                per_obj[o].append(w)
    out = {"counts": {(k if isinstance(k, str) else f"{k[0]} {'write' if k[1] else 'read'}"): n
                      for k, n in counts.items()},
           "our_objects": [(f"{lo:#x}", f"{hi:#x}", n) for lo, hi, n in OURS],
           "footprint": {o: [(f"{lo:#x}", f"{hi:#x}") for lo, hi in ranges(ws)] for o, ws in sorted(per_obj.items())},
           "overlaps": []}
    groups = collections.OrderedDict()
    for w in sorted(clash_w):
        key = tuple(sorted(unpack(touched[w]).items()))
        last = next(reversed(groups), None) if groups else None
        if last and last[1] == key and last[0][1] == w:
            (lo, _hi), k = last
            del groups[last]
            groups[((lo, w + 4), key)] = None
        else:
            groups[((w, w + 4), key)] = None
    for (lo, hi), key in groups:
        who = ", ".join(f"{o} {'rw' if b == 3 else 'w' if b == 2 else 'r'}" for o, b in key)
        ex = [(o, k, f"{pc:#x}" if isinstance(pc, int) else pc) for o, k, pc in where[lo][:6]]
        out["overlaps"].append({"lo": f"{lo:#x}", "hi": f"{hi:#x}", "bytes": hi - lo, "who": who,
                                "shared": known(lo), "examples": ex})
    out["clashes"] = [o for o in out["overlaps"] if not o["shared"]]
    # the footprint against the reviewed baseline (docs/memmap-footprint.json): a word an object touches outside every
    # span recorded for it is new memory for that object, to be reviewed (the LONGHAND bug was pvmix reaching words it
    # had never used before)
    base = footprint_baseline()
    new = {}
    if base is not None:
        for o, ws in per_obj.items():
            spans = base.get(o, [])
            outside = [w for w in ws if not any(lo <= w < hi for lo, hi in spans)]
            if outside:
                new[o] = [(f"{lo:#x}", f"{hi:#x}") for lo, hi in ranges(outside)]
    out["new_footprint"] = new
    hit = on_code(w for w, v in touched.items() if any(b & 2 for b in unpack(v).values()))
    out["code_writes"] = [(f"{lo:#x}", f"{hi:#x}", sorted({n for w, n in hit if lo <= w < hi})) for lo, hi in ranges(sorted({w for w, _n in hit}))]
    out["spans"] = {o: [(f"{lo:#x}", f"{hi:#x}") for lo, hi in coalesce(ws)] for o, ws in per_obj.items()}
    return out


GAP = 0x40                                        # words this close are one span (a scene may touch every other word)


def coalesce(words: list[int]) -> list[tuple[int, int]]:
    out = []
    for lo, hi in ranges(words):
        if out and lo - out[-1][1] <= GAP:
            out[-1][1] = hi
        else:
            out.append([lo, hi])
    return [tuple(x) for x in out]


def footprint_baseline():
    p = ROOT / "docs/memmap-footprint.json"
    if not p.exists():
        return None
    return {o: [(int(lo, 16), int(hi, 16)) for lo, hi in spans] for o, spans in json.loads(p.read_text())["spans"].items()}


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=pathlib.Path, default=ROOT / "out/memmap.json")
    p.add_argument("--runner-rc", action="store_true",
                   help="exit with the runner's own code (the gate's parts: the memory verdict is the merge's, later)")
    p.add_argument("--write-baseline", action="store_true",
                   help="with --merge: record the merged footprint as docs/memmap-footprint.json (after review)")
    p.add_argument("--merge", nargs="+", type=pathlib.Path,
                   help="no run: merge the raw traces of earlier runs (their --out files) and report")
    a, rest = p.parse_known_args(argv)
    OURS[:] = our_objects()
    if a.merge:
        for f in a.merge:
            for lo, hi, d in json.loads(f.read_text())["raw"]:
                bits = 0
                for o, b in d.items():
                    bits |= b << (2 * ix(o))
                for w in range(lo, hi, 4):
                    touched[w] = touched.get(w, 0) | bits
            for k, v in json.loads(f.read_text()).get("dead_code_hits", {}).items():
                dead_hits[int(k, 16)] = dead_hits.get(int(k, 16), 0) + v
            for w, ex in json.loads(f.read_text()).get("raw_where", {}).items():
                where[int(w, 16)] = (where[int(w, 16)] + [tuple(e) for e in ex])[:6]
        rc = report(a.out, 0)
        if a.write_baseline:
            res = json.loads(a.out.read_text())
            (ROOT / "docs/memmap-footprint.json").write_text(json.dumps(
                {"note": "each RIFT DSP object's reviewed footprint (word spans, GAP-coalesced), from sharc_memmap.py's "
                         "merged traces; a word outside its object's spans is reported as new memory",
                 "spans": res["spans"]}, indent=1))
        return rc
    import sharc_waverider_m5 as G
    bind = G.fx.bind

    def bound(*args, **kw):
        r = bind(*args, **kw)
        install(G.fx.sr.Runner)
        return r
    G.fx.bind = bound
    rc = 0
    try:
        r = G.main(rest)
        rc = r if isinstance(r, int) else 0
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        if e.code is not None and not isinstance(e.code, int):
            print(f"\nthe runner stopped: {e.code}")    # (2026-12-23: its reason was swallowed, and an empty record looked quiet)
    verdict = report(a.out, rc)
    return rc if a.runner_rc else (rc or verdict)


def report(out: pathlib.Path, rc: int) -> int:
    res = analyse()
    res["runner_rc"] = rc
    runs = []                                     # [lo, hi, {owner: bits}]: every word, run-length coded
    for w in sorted(touched):
        v = touched[w]
        if runs and runs[-1][1] == w and runs[-1][3] == v:
            runs[-1][1] = w + 4
        else:
            runs.append([w, w + 4, None, v])
    res["raw"] = [[lo, hi, unpack(v)] for lo, hi, _n, v in runs]
    res["raw_where"] = {f"{w:#x}": [list(e) for e in ex] for w, ex in where.items() if ex}
    res["dead_code_hits"] = {f"{k:#x}": v for k, v in sorted(dead_hits.items())}
    a_out = out
    a_out.parent.mkdir(parents=True, exist_ok=True)
    a_out.write_text(json.dumps(res))
    print(f"\nmemmap: {res['counts']}")
    print(f"  {len(res['overlaps'])} overlapping ranges, {len(res['clashes'])} not listed as shared:")
    for o in res["clashes"][:60]:
        print(f"   {o['lo']}..{o['hi']} ({o['bytes']} B) {o['who']}  e.g. {o['examples'][:3]}")
    for o, rs in res["new_footprint"].items():
        print(f"  NEW memory for {o}: {rs[:8]}{' ...' if len(rs) > 8 else ''}")
    res_dead = {f"{k:#x}": v for k, v in sorted(dead_hits.items())}
    if DEAD_CODE:
        print(f"  dead code (stock's reverb core, dropped): {sum(dead_hits.values())} instructions run inside it in our image"
              f" ({stock_dead_runs[0]} in the stock image's runs, where it is live)"
              + (f" ** at {list(res_dead)[:8]} **" if dead_hits else ""))
    print(f"  writes on our own code: {res['code_writes'][:8] or 'none'}")
    print(f"  written to {a_out}")
    return 1 if res["clashes"] or res["new_footprint"] or res["code_writes"] or dead_hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
