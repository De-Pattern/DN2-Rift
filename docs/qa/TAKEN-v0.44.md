# v0.44: the release review's items (qa/v0.44, REVIEW-v0.44.md at a1b55420)

| item | decision | what, or why not |
|---|---|---|
| R-B1 routes that do nothing look like routes that work | taken | a route to a track with no FX machine is kept and the screen says NO FX for a second (`route.c`, `ro_noted`; `emu_route_screen` checks the eight it says); `route.c`'s header rewritten for RIFT |
| R-B2 SRC closes a loop the LOOP check cannot see | taken (manual), DSP deferred | the manual's routing section says so and to keep the gains low; it is the same shape v0.42's SRC alone can make. A DSP guard (a routed source whose SRC names this track left out, or a clamped FX sum) goes to v0.46 with its case and control: one block's look at another track's SRC is a new read in the FX voice, not a one-line change in a release's last step |
| R-B3 the routes on the +Drive untested | taken (manual), test deferred | the manual says the routes are written about 2 s after a change, without SAVE PROJECT; the `tunerec` part (made, written, cold boot, a control with `RT` cleared) goes to v0.46 |
| R-C1 the empty record sent three times and never again | taken | `link.c`: the 750-period resend no longer waits for a route |
| R-C2 / O1 wr_rz works out the table every block | deferred | v0.46, with the runner: the cache on words 0 and 14, bit-exact to its model |
| R-C3 the runner's "target stops" case | deferred | v0.46, with R-B2's case |
| R-C4 leftovers | taken | the assert on the record's place (`route/program.py`), D_NAMES' 47 in `dsp.py`, the fork's unread words named in `route.c`'s header |
| R-C5 said nowhere | taken | the manual: dry sends, Overbridge dry and whole, a block a hop |
| ledger row (wr_rz's cost) | deferred | `rcost` with a no-route column in v0.46 |
