# Nothing non-finite stays until a reboot (stabilization, step 4)

A NaN or an infinity that reaches a recursive state (a filter, a delay, a reverb, a smoothing glide) stays there
until power-off, and the unit plays silence or noise until then (the owner, 2026-11-22: a SMEAR burst, then silence
until a reboot). Where RIFT's DSP code meets that risk, as of v0.56 (2026-12-10):

| path | what can carry a NaN in | what stops it |
|---|---|---|
| every RIFT machine's slot (the walk's 12 machines, SMEAR, GLASS, ANALOG 2's filters) | the machine's own state | `fascia.program.sanitize`: a block not finite or past 64 is zeroed and the voice starts afresh (v0.18); runner step `sanitize`. From stab/v0.57 (the audit's F9) the wipe also takes SILT's clean bit out, so SILT clears its lines |
| the sample machines (ONESHOT 8, STRETCH 10, REPITCH 11, GRID 12, SLICE 13, FLEX 17) and the Monomachine machines | a float32 pool entry, their own state | until v0.56: **nothing** (the audit's F10 found the earlier line below wrong). From stab/v0.57: the same sanitizer; runner `sanitize` pokes ONESHOT's and FLEX's slots |
| the FX machines' routed sources (CHORUS, CONTACT: `route.program.fx_side`) | another track's block | runs inside the walk, before `sanitize` |
| MSTR DRIVE TAPE (`pvmix`) | the main mix | a channel whose state goes non-finite is wiped each block (v0.56; runner `pvmix`'s NaN case) |
| the plate reverb (`mverb`) | the stock send bus | until v0.56 no check of its own (a NaN on a stock slot passes the sanitizer untouched and would sit in 270 KB of lines until power-off). From stab/v0.57 (the audit's F10): its block's output not finite or past 64 -> the block silent and the instance fresh (`mverb.program.WIPE`) |
| the recorder and FLEX (`smp`) | the main mix, the inputs | a take is data, not state: played back through FLEX or ONESHOT, sanitized from stab/v0.57 (not before) |
| the stock chain after our slots (filters, sends, delay, chorus) | our slots | every slot we write is sanitized before the stock chain reads it |

The plate's wipe was taken at the audit's F10 (2026-12-11).

The count of wipes (`guard.BLOWN_COUNT`) is on RIFT SETTINGS' FUNC line from stab/v0.57 (WIPE n): a report then says
"a voice was wiped" instead of "it went silent". (REVIEW-v0.56's deferral; with the budget's FUNC line work.)
