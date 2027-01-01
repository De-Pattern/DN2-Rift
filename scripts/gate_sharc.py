"""ship_gate's SHARC runner step, on its own (v0.28).

The step's verdict reads only this file and the runner's own run: the command below, its
exit code and its log. Its reuse record (gate_cache) holds what the runner read (traced:
its scripts, the repository modules it imported, the committed SHARC objects, digikit)
plus this file, gate_cache.py and the tracer -- not ship_gate.py and not the ColdFire's
build artefacts, which the runner never reads. So a change to a ColdFire test or to the
ColdFire code no longer throws away an unchanged DSP's pass (owner, 2026-10-27), while any
change to anything the runner reads still makes it run again. DSP identity (ship_gate,
never reused) ties the pass to the build: the build's section 7 must be exactly
dnfw.waverider.dsp.section7(stock), the image the runner ran.
"""

from __future__ import annotations

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent


def default_steps() -> list[str]:
    """the runner's own default step list, read from its source (so no step is ever left out)"""
    import re
    src = (HERE / "sharc_waverider_m5.py").read_text(encoding="utf-8")
    m = re.search(r'add_argument\("--steps", default="([^"]+)"', src)
    return m.group(1).split(",")


# v0.28: the runner in parts, each a step of its own with its own reuse record, so a gate cut
# off by a time limit keeps the parts that passed (the whole runner took more than two hours
# beside the ColdFire steps). The parts together are exactly the runner's default steps.
# v0.38: quickest first (v0.37's times: wipe 3 min, stock/ping 9, garbage 13, stress 15,
# chords 16, smp 17, mnm/frame 20, decode..guard 35, link..tdm 46), so a failing part shows
# early (v0.45: ping dropped with PING; the part is stock alone); ship_gate stops at the first part that fails. Each part runs in its own process, so
# the order changes nothing a part checks.
GROUPS = (("dlall",),             # 2026-12-23: every engine cut at its own deadline checks, the walk ending within the reserve (P/32). First since 0.62-t15:
          # the longest part, and the one t14 failed on, twelve hours in
          ("wipe",), ("stock",), ("garbage",), ("stress",), ("chords",), ("smp",),
          ("mnm", "frame"), ("decode", "map", "voice", "guard"), ("link", "rec", "mainrec", "pvmix", "tdm"),
          ("flexlevel",), ("mainmark",),         # v0.50: a FLEX take's level, unity and GAIN
          ("recwhole",),          # v0.39: whole takes with the link at work (about 70 min)
          # v0.45: FASCIA (type 18): bit-exact to live.py (the audition, idle, a steal, p-locks);
          # chords and beside the other machines, untriggered silence; garbage; the stress test
          ("fascia",), ("fchords", "fsilence"), ("fgarbage",), ("fstress",),
          ("f23",), ("jorgan",), ("fsingle",), ("fwhole",), ("fsteal",), ("deadinit",), ("silt4",), ("drel",), ("jbusy",), ("jhatk",), ("pageslip",), ("lateguard",), ("latevoice",), ("l2stale",), ("fcut",), ("l2unready",), ("orgl2",),   # 0.62-t3: l2stale, FASCIA's L2 copy healing (the 0.62-t1 unit report); DN2 mk2's F28, a skipped block flips the output page too
            # v0.58 (REVIEW-v0.58 T-B1): FASCIA's notes start at the unit's K and tail   # v0.58: the budget's gate scenes (REVIEW-v0.57 T-B1: they ran by hand for v0.57)
          ("fkeep",),             # RIFT v0.11: a held chord kept under a melody and REUSE re-strikes
          ("gstress",),           # RIFT v0.29: sixteen sample voices retriggered together, the guard's floors
          ("organ",),             # RIFT: ORGAN (type 19) bit-exact, beside FASCIA, a machine switch
          ("silt",),              # RIFT: SILT (type 20) bit-exact, two at once, a machine switch, a negative control
          ("sstress",),           # RIFT: sixteen SILT voices under the guard
          ("ligature",),          # RIFT: LIGATURE (type 21) bit-exact, two at once, a machine switch, a negative control
          ("lstress",),           # RIFT: sixteen LIGATURE voices under the guard
          ("cntoff",),            # 2026-12-22: a project's CONTACT tracks while CONTACT is out of the build (ON_DSP False)
          ("ligoff",),            # 2026-12-20: a project's LIGATURE tracks while LIGATURE is out of the build (ON_DSP False)
          ("warmflash",), ("dspid",),   # 2026-12-20: an update's warm restart (stale DSP memory, late tables); the DSP's build identity
          ("fformkill",),         # 2026-12-20 (the auditor's F105; the owner's t4 report): a heavy FASCIA patch after FORM is back: every note starts
          ("junction",),          # RIFT v0.43: JUNCTION (type 22) bit-exact, every type, two at once, a machine switch, a negative control
          ("dstress",),           # RIFT: sixteen JUNCTION voices under the guard
          ("dcrush",),            # RIFT v0.48: seven JUNCTION tracks struck together: whole hits, no flicker
          ("dhold",),             # RIFT v0.48 (its review's G-B1): a held SILT note survives three late blocks far apart
          ("smpfull",),           # 2026-12-26: a sample struck in a full frame plays (SMP_FIT)
          ("smpcost",),           # RIFT v0.49 (DN2 mk2 v0.86 LEAN): a sample voice's DDR accesses and cost, the table from L2
          ("mixcut",),            # RIFT v0.32: SILT, FASCIA, CONTOUR with FDBK: no voice stolen at its second left-out block
          ("qr12",),              # RIFT v0.52 (Discord Q-R-12): FASCIA and STRATA held under another track, then fresh notes heard
          ("fdead",),             # RIFT v0.52 (QA's Finding A): one late block no longer silences a held FASCIA note
          ("mswitch",),           # stabilization: FASCIA heard on every turn while the frame switches the machine (DSP only; not the v0.48 video's cause)
          ("soak",),              # stabilization: a randomized session at K 1: every voice its model, finite, nothing wiped or ended
          ("koff",),              # RIFT v0.52 (the second pass's K-B1): a kept note-off never shuts the next note
          ("qwrap",),             # RIFT v0.53 (Q-R-12's 64 steps): held FASCIA and STRATA across pattern wraps past the deadline
          ("dtail",),             # RIFT v0.53 (YT-1): no click when the walk leaves a voice out or the deadline meets it
          ("park",),              # 2026-12-23: a silent FM TONE voice parked, its next note as unparked; the switch; two controls
          ("fxrest",),            # 0.62-t15: silent send effects rest and wake in the block of an input; stock's own calls the control
          ("felt",),              # 0.62-t20: FELT, the filter: the model word for word; a stock type the same output and cost as without it
          ("chrest",),            # 2026-12-26: stock's track chain, the overdrive and the sends at 0 left out: fast memory as with stock's own code
          ("metro",),             # 2026-12-23: the metronome's click heard, in no MAIN take, no THRES start; stock's own call the control
          ("lights",),            # 2026-12-24: SILT and FASCIA 2 LIGHT only in a crowded frame, and a line all one way (F130, F131)
          ("jstrike",),           # 2026-12-24: the guard's table of a JUNCTION strike's cost, neither under nor far over the strikes measured
          ("gcut",),              # 2026-12-23: the auditor's F119 and F120 at the smaller reserve
          ("dstrike",),           # RIFT v0.54 (3E-B1): a strike expected at its last measured strike of the TYPE
          ("grest",),             # RIFT v0.55: the guard's rest (render D): out 32 blocks, back 64, not one block in three
          ("dkept",),             # RIFT v0.54 (3G-C1): a strike the deadline meets keeps its cost word, not eased
          ("gmode",),             # RIFT v0.31: the GUARD setting (SAFE, LOOSE, OFF) and the walk's cost stamps
          ("gfloor",),            # RIFT v0.41 (the second review's 2-G1): the strike floor through LOOSE and OFF
          ("gchord",),            # RIFT v0.42 (2-G2): FASCIA notes on one step before one is left out
          ("functime",),          # RIFT v0.42 (its review's C2): the FUNC line's units
          ("contour",),           # RIFT v0.20: CONTOUR (type 25) bit-exact, every surface, two at once, a switch, a negative control
          ("strata",),            # RIFT v0.41: STRATA (type 29) bit-exact, its mechanisms, two at once, a switch, a negative control, the quiet rest
          ("stfield",),           # 0.62-t21: STRATA FIELD bit-exact, turned on and off under a note, beside a plain STRATA; two controls
          ("spall",),             # RIFT v0.25: SPALL (type 26) bit-exact, every type and algorithm, two at once, a switch, a negative control
          ("contact",),           # RIFT: CONTACT (type 27), the FX machine's phase 0: bit-exact, its sources, one voice a track, garbage, beside FASCIA
          ("a2f",),               # RIFT v0.45: ANALOG 2's filters (6..10) bit-exact at the walk's end, stock filters untouched, a negative control
          ("route",),             # RIFT v0.44: track routing (an FX track's routed source bit-exact, its lanes zeroed; two controls)
          ("chorus",),            # RIFT v0.33: CHORUS (type 28), kittito's Monomachine chorus as an FX machine: bit-exact, sources, moving knobs, TRIG, garbage, beside FASCIA
          ("guardmark",),         # RIFT v0.34: the CPU mark on a struck note left out; the steal in a row (each with a control)
          # (RIFT v0.21: PLATEAU's parts out while it is off the DSP: plateau.machines.ON_DSP)
          # ("plateau",),           # RIFT v0.17: PLATEAU (type 24) bit-exact on the bus, the one instance, a negative control
          # ("pstress",),           # RIFT v0.17: a PLATEAU track beside fifteen FASCIA voices under the guard
          ("mverb",),             # RIFT v0.21: the master reverb in the stock core's place, bit-exact, silence in: silence out
          ("glass",),
          ("sanitize",),
          ("rcost",),             # RIFT v0.18: the unit's cost model (memory stalls too) on each machine          # RIFT v0.18: nothing non-finite or past 64 leaves our code (the owner's silent unit)             # RIFT v0.18: GLASS (filter 6) bit-exact on FM Tone and FASCIA tracks, a negative control
          ("smear",), ("smrdl",), ("smrnan",), ("flock",),             # RIFT v0.16: SMEAR's stage bit-exact to its program, lanes, an empty slot
          ("mstress",))           # RIFT v0.16: sixteen SMEAR tracks
# RIFT (2026-11-13): no Machinedrum or Monomachine engine. The runner's parts that test only
# them do not exist on RIFT (sharc_waverider_m5.py, RIFT_GONE); the rest run as before, with
# rstress in place of the PERC/MnM stress scenarios.
RIFT_GONE = ("voice", "guard", "wipe", "mnm", "garbage", "frame", "cost")


def _rift() -> bool:
    import sys as _s
    _src = str(pathlib.Path(__file__).resolve().parents[1] / "src")
    if _src not in _s.path:
        _s.path.insert(0, _src)
    from dnfw.perc import program as _pp       # noqa: PLC0415
    return _pp.RIFT


if _rift():
    from dnfw.ligature import machines as _LGM   # noqa: E402  (2026-12-20: LIGATURE's parts while it is in the build, ligoff while out)
    RIFT_GONE = RIFT_GONE + (("ligoff",) if _LGM.ON_DSP else ("ligature", "lstress"))
    from dnfw.contact import machines as _CNTM   # noqa: E402  (2026-12-22: CONTACT's part while it is in the build, cntoff while out)
    RIFT_GONE = RIFT_GONE + (("cntoff",) if _CNTM.ON_DSP else ("contact",))
    GROUPS = tuple(g for g in (tuple(x for x in grp if x not in RIFT_GONE) for grp in GROUPS) if g)


def parts() -> list[list[str]]:
    want = [x for x in default_steps() if not (_rift() and x in RIFT_GONE)]   # RIFT: the runner drops these
    # (the v0.49 review's 2X-B2: a step named in GROUPS and not in the runner's default list was dropped without a word)
    assert all(s in want for g in GROUPS for s in g), [s for g in GROUPS for s in g if s not in want]
    out = [[s for s in g if s in want] for g in GROUPS]
    out = [g for g in out if g]
    left = [s for s in want if not any(s in g for g in out)]
    if left:
        out.append(left)                        # any step not grouped runs in a part of its own
    assert sorted(s for g in out for s in g) == sorted(want)
    return out


def command(stock: str, digikit_sharc: str, steps: list[str] | None = None, tag: str = "",
            python: str | None = None) -> list:
    """PYTHON: the interpreter (2026-11-12: the gate passes PyPy; scripts/gate_crosscheck.py CPython)."""
    # stabilization (2026-12-10): each part runs under scripts/sharc_memmap.py, which records who touches which DSP word
    # (MEMMAP_DIR/TAG.json) and exits with the runner's own code; ship_gate's step "memmap" merges the parts' records
    cmd = [python or sys.executable, "scripts/sharc_memmap.py", "--runner-rc",
           "--out", str(MEMMAP_DIR / f"{tag or 'part'}.json"),
           "--image", stock, "--digikit", digikit_sharc]
    if steps is not None:
        cmd += ["--steps", ",".join(steps), "--tag", tag or "part"]
    return cmd


def verdict(rc: int, out: str) -> tuple[bool, str]:
    return rc == 0, ("all steps PASS, incl. types 0-4 bit-identical to stock" if rc == 0 else out[-800:])


OWN = (HERE / "gate_sharc.py",)
MEMMAP_DIR = HERE.parent / "out" / "memmap"


def memmap_files() -> tuple[list[pathlib.Path], list[str]]:
    """each current part's record, and the parts that have none (a part never run under the recorder)"""
    have, missing = [], []
    for g in parts():
        f = MEMMAP_DIR / ("part_" + "_".join(g) + ".json")
        (have if f.exists() else missing).append(f if f.exists() else ",".join(g))
    return have, missing
