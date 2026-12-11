# Nothing non-finite stays until a reboot (stabilization, step 4)

A NaN or an infinity that reaches a recursive state (a filter, a delay, a reverb, a smoothing glide) stays there
until power-off, and the unit plays silence or noise until then (the owner, 2026-11-22: a SMEAR burst, then silence
until a reboot). Where RIFT's DSP code meets that risk, as of v0.56 (2026-12-10):

| path | what can carry a NaN in | what stops it |
|---|---|---|
| every RIFT machine's slot (the walk's 12 machines, SMEAR, GLASS, ANALOG 2's filters) | the machine's own state | `fascia.program.sanitize`: a block not finite or past 64 is zeroed and the voice starts afresh (v0.18); runner step `sanitize` |
| the FX machines' routed sources (CHORUS, CONTACT: `route.program.fx_side`) | another track's block | runs inside the walk, before `sanitize` |
| MSTR DRIVE TAPE (`pvmix`) | the main mix | a channel whose state goes non-finite is wiped each block (v0.56; runner `pvmix`'s NaN case) |
| the plate reverb (`mverb`) | the stock send bus | its inputs are stock's voices (finite) and our slots (sanitized); its feedback is below 1. No check of its own yet |
| the recorder and FLEX (`smp`) | the main mix, the inputs | a take is data, not state: a NaN plays back as a NaN sample into a sanitized slot |
| the stock chain after our slots (filters, sends, delay, chorus) | our slots | every slot we write is sanitized before the stock chain reads it |

Open: the plate reverb has no check of its own. Its inputs cannot be non-finite unless a stock machine produces one,
which stock does not. A wipe on its state costs about 60 bytes of image, which the budget's room now allows; it is
taken if the audit (Fable 5.2, 2026-12-12) asks for it.

The count of wipes (`guard.BLOWN_COUNT`) should be visible to testers on RIFT SETTINGS' FUNC line: a report then says
"a voice was wiped" instead of "it went silent". (REVIEW-v0.56's deferral; with the budget's FUNC line work.)
