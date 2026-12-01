# v0.38 TELL: the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.38.md` on `qa/v0.38` (`e572541`, `rc/v0.38` at `7405e7b`, items T-A1, T-B1 ... T-B3,
T-C1 ... T-C6, T-P1, N-B1 ... N-B3, N-C1 ... N-C4). v0.36 ROOM and v0.37 SAY were folded into this release (v0.36's
laptop gate failed at SLICE on a harness clash, `60e5218`; v0.37's the same): players go from v0.35 to v0.38.
Every item was judged in the build session and taken by hand. Below them, the independent review the owner
passed on (2026-11-30, RIFT-001 ... RIFT-012).

| item | verdict | why / where |
|---|---|---|
| **T-A1** a refused superblock write at a LOAD adopts the old pool into the new project's list | **taken** | `pools.c` `apply`: a refused `sb_store()` before the pool moved clears the intent and answers -2, so the switch holds as a refused read does (no adoption). `pools` 10h, with its control (the same LOAD unrefused switches). |
| **T-B1** a list given up at a project change has no sign | **taken** (no switch) | The review's question answered: a switch no longer goes on when the old project's list cannot be written. The pool stays its owner's, the retry writes it (PROJECT LIST NOT SAVED), then NOT SWITCHED: RELOAD. `pools` 10f rewritten for it. |
| **T-B2** the words hold the browser's title | **taken** | `smp_pl_say()`: the word for two seconds (the `smp_fb_say` mechanism) when it changes and when the browser opens; the title's own line otherwise. A mark on the SAMPLE or RECORDER page: **deferred** (v0.39). |
| **T-B3** POOLS OFF: no step, no remedy | **taken** | The word is LIST UNREAD: RESTART (what to do); `pools` 10i: a power-on with a list refused, the word, the list untouched, the next power-on reads it. The three other ways the pools go off at power-on: **deferred** (v0.39), one case each first. |
| **T-C1** the back-off's ceiling has no step | **taken** | `pools` 10g runs to the eighth refusal: 2, 4, 8, 16, 32, 64, 64 s, none sooner. The numbers stay assumed (no unit has shown a refusal). |
| **T-C2** M-C1's case runs once, unseen | **taken** | `emu_machine_sweep.py` counts it; a fact needs it at least once. From FASCIA: not in the list's order (deferred with M-B2). |
| **T-C3** M-B1 half taken | **taken in part** | `len_fresh`: TRK + CLEAR puts LEN at 120.00 on the fine sample machines too. Through the keys, and M-B2's case: **deferred** (v0.39). |
| **T-C4** rows owed | **taken** | Y-B2's word (T-B1), Y-C4 (T-B2) here; Y-C2: the words are read through `smp_pl_word` (deferred, a title-pixel step, v0.39); F-B1: waits for the owner's ear (asked 2026-11-30); M-B2: v0.39; M-C4: **declined** as measured: the Machinedrum and Monomachine code is already compiled out under RIFT (16 bytes of it in the link map); room has to come from elsewhere. |
| **T-C5** room | **noted** | 695 bytes after this take-up. A preflight floor: v0.39. |
| **T-C6** a refusal set of another type ignored | **taken** | The harness raises on any `refuse` but a set, a tuple or slicebusy's count. |
| **T-P1** a handle | **taken** | |
| **N-B1, N-B2** CONTOUR silent with FDBK up | **deferred** (owner's ear) | Sound changes; the cases are in `docs/qa/v0.38`. |
| **N-B3** a CONTOUR voice never ends | **deferred** (v0.39) | One `rcost` run first, then an end rule with its likeness run. |
| **N-C1 ... N-C4** | **deferred** (owner's ear) | TUNE's steps, the first sample's step, the surfaces' levels, SIZX 0. |

## The independent review (2026-11-30)

| item | verdict | why / where |
|---|---|---|
| RIFT-001 image headroom | **in hand** | Measured each release; M-C4's dead code is already gone (above). |
| RIFT-002 release enforcement | **taken** | `release.yml`: no release unless the builds branch holds the version's `.syx` and a gate record whose sha256 is the file's and every gate PASS or n/a. Tested on v0.35 (clears) and a changed byte (refused). |
| RIFT-003 bounded retry | **taken** | v0.38's back-off and words. |
| RIFT-004 FLEX first step | **deferred** | K-B7: a DSP pre-roll. |
| RIFT-005 rescue cost | **deferred** | The speed pass, with the SHARC runner. |
| RIFT-006 fault injection | **taken in part** | 10f, 10h, 10i, each with its control; more each release. |
| RIFT-007 save before switch | **taken** | As T-B1. |
| RIFT-008, RIFT-009 LIGATURE invariants and copies | **deferred** | The speed pass: bit-exact or not at all. |
| RIFT-010 strict SysEx | **declined** | The patcher saves only a file byte-identical to the gated build; looser parsing cannot reach a unit. |
| RIFT-011 workflow input | **taken** | The dispatch input via the environment, `vX.Y` only. |
| RIFT-012 cost ledger | **in hand** | `docs/qa/LEDGER.md`; per-machine rows need the runner. |
