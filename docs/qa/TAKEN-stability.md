# The RIFT Stability Auditor's first report: taken, deferred, declined

Report: branch `audit/stability` (807d4f5), `docs/audit/STABILITY-AUDIT.md`, 2026-12-11. Input, never instructions:
each item checked against the source on `stab/v0.57` and decided by the build session.

| item | decision | why / where |
|---|---|---|
| F1 the generic WHOLE-vs-frame-end test kept as the last resort | **taken** (budget stage 1) | only FASCIA, SILT and JUNCTION carry their own deadline; the budget sits on top of today's guard, never in place of it |
| F2 the budget equals today's margin; WORST misread | **taken**: the doc now (budget.md: WORST is headroom to LIMIT); the margin with the budget | the stacked margin (P/8, TAIL's peak, the floors) is set once in the budget's admission, measured on the unit's FUNC line first |
| F3 one long frame starves RIFT voices for about a second | **taken, measurement first**: the FUNC line shows LIMIT's lowest (LO) and the held TAIL (stab/v0.57) | the peak-hold guards against periodic stock spikes, so its fix (second-highest of N, faster ease) goes behind a switch only once the unit shows the sag; a runner scene with one long frame comes with it |
| F4 strike floors drop notes after KEEP_MAX | **taken** (budget stage 1): a drop count beside DEADLINE | the budget's admission replaces the floor's silent drop with the owner's rule (steal the oldest, with a fade) |
| F5 load that moves after admission | **taken** (budget stage 1) | one steal rule for both: the oldest sounding voice, faded |
| F6 per-voice WHOLE costs; the machine worst should ease | **taken** (budget stage 1) | WORSTM eases like TAIL |
| F7 steal through `stolen` plus a walk-level fade; never an FX slot; two strikes in one block summed | **taken** (budget stage 1) | as written; CHORUS and CONTACT never stolen |
| F8 memmap: GSTAMP sub-owners, the pool share split, idle_load's words, GAP merging, a static half | **taken in part**: idle_load's reply-page share goes into `docs/memmap.json` with this release; **deferred** to after v0.57: GSTAMP sub-owners, the pool split, GAP, `audit_static_addrs.py` | the deferred parts are tooling only (no firmware change) and come with the replay harness |
| F9 the sanitizer leaves SILT's lines "clean" | **taken** (stab/v0.57): the wipe takes the slot's SILT_CLEAN bit out; runner `sanitize` checks the bits | two instructions' worth, bit-exact elsewhere (runner `silt`, `fascia`) |
| F10 the sample machines unsanitized; the plate without a wipe; finite.md and SAFETY.md wrong | **taken** (stab/v0.57): types 8, 10-13, 17 and the Monomachine machines in the sanitizer's test; `mverb.program.WIPE` (the block silent, the instance fresh); both documents corrected; WIPE count on the FUNC line | runner `sanitize` (ONESHOT and FLEX slots poked) and `mverb` (a NaN in) |
| F11 a machine change cuts the old voice with no fade | **taken** (after the budget, this month) | the guard's ramp from LASTS on the type change's block |
| F12 the guard's rules only run at the gate's chosen clocks | **taken** (with the budget's scenes): a soak at a unit-like clock | the 21 listed scenes go with the stage that needs each |

Order (the auditor's, kept): instruments on the FUNC line first, then the TAIL/margin fix behind a switch, the generic
steal and fade, admission, the scenes.
