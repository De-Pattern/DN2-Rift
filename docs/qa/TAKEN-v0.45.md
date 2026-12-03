# v0.45: the release review's items (qa/v0.45, REVIEW-v0.45.md at 9a8affb6)

| item | decision | what, or why not |
|---|---|---|
| F-B1 the admission's deadline is the fork's 7/8 | taken | `_admit` holds each slot's bound against LIMIT + P/8 (what stock's tail leaves), not 7/8 of the frame; the fuller form (giving voices back) waits for a measured case |
| F-B2 a refused slot plays raw for a block and loses its trig | taken | a refused slot's buffer is zeroed and its bit set in the guard's SKIPMASK (the CPU sign, as a voice left out); the trig sets the envelope's STG before the admission, so a refused block keeps it; the manual and the announcement say a track drops out for that block |
| F-B3 the init sound under the renamed knobs (SUS 0 closes filter 2) | taken | `glass_fset` (ColdFire, at the filter type's setter 0x4004CDE6): changing a sound onto 6..10 from another type opens FRQ2 (0x7f00) and zeroes RES2; `emu_flexcore` checks six cases (onto, between, off, stock) |
| F-B4 both resonances at 127: +17.5 to +18.5 dB before the amp | deferred | the models' character, finite everywhere; the owner hears it on the unit at low volume first (said in the report); a level trim, if wanted, with its renders in v0.46 |
| F-B5 saved types 7 and 8 change meaning | taken | the manual and the announcement: SHFT and GRAN sounds (Multi-Mode since v0.27/v0.28) open on A2 Ladder and A2 OTA; RUBBER's on A2 SVF. The numbers stay (moving them would break v0.45's own saves later for no player now on 7/8) |
| F-B6 the FLTR picture is Multi-Mode's; MODE and MOD2 as numbers | deferred | v0.46: a flat (no) curve for 6..10 and the bands' names, a ColdFire change with its `emu_flexcore` view |
| F-C1 every unit pays 956 steps a block | deferred | with O1 in v0.46 |
| F-C2 the refusal run by nothing | taken | the runner's `a2f` part: the clock fed at the pass's one read on blocks 9 and 10: the slots zeroed and marked, the trig kept, bit for bit before and after; the control is part 1 |
| F-C3 the fork's words left in place | taken | `program.py`'s header for RIFT (6..10, CALLed from FASCIA's tail, RTS), LOAD named unused, `state_bytes`' L1, the fork's cost comment and ADMIT's "0.8" gone. `_pick` (ONE_VOICE False) stays dead code until v0.46's O2 touches `_slot` |
| F-C4 what the runner and tests do not reach | deferred | v0.46: both resonances at 127 in `test_a2f_long`, sixteen slots in the bit-exact part, KEY.T at its top |
| O1 an early RTS when no slot is on 6..10 | deferred | v0.46, with v0.44's wr_rz cache (the same tail, one runner pass for both savings) |
| O2 `_quiet` before `_controls` | deferred | v0.46, its model changed the same way, bit-exact |
| ledger row | taken | as the review wrote it (LEDGER.md) |
