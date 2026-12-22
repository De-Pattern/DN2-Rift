# Track routing (RIFT v0.44)

After kittito's MnM FX and Routing fork (AGPL-3.0; THIRD-PARTY.md). The screen and the record are his. The
DSP's part is RIFT's.

## For the player
- **To open it:** SETUP (FUNC + FLTR), TRACK, **ROUTE AUDIO TO...** (the TRACK section's first row).
- **To route:** hold a track's [TRIG], then press the [TRIG] of each track it should feed. Press a target again to take that route away. NO closes the screen.
- **Limits:**
  - a track feeds at most five others (MAX 5);
  - a route that would bring a track's audio back to itself is refused (LOOP);
  - so is one the screen has no lane to draw (FULL).
- **2026-12-22: CONTACT is out of the build** (`contact.machines.ON_DSP` False): CHORUS is the FX machine a route reaches; a leftover CONTACT track plays nothing and a route to it says NO FX.
- **What it does:** a track routed to an **FX machine's** track (CONTACT, CHORUS) is heard through that effect, not on its own. It still feeds the delay, reverb and chorus sends at its own levels.
  - The FX machine adds each routed track's sound to its own source (SRC), before its GAIN.
  - A route to a track that is not playing an FX machine changes nothing: the track is heard as before.
  - The FX track has to have been triggered once (as its own SRC needs).
- **Where they are kept:** the routes are the project's (one set, kept in its tuning record and saved with it). They are not per pattern.

## How it works
- **The record:** `route.c` builds a record of 15 words: magic and generation, the 16 target masks, the order, the stop count and the sum. The sample link sends it to the pool's +0xF40 three times when it changes, and every half second while any route is set (`link.c`).
- **The FX machines:** CONTACT and CHORUS mark their track in SINK and add the blocks of their sources (SRC[mine], made the block before) at (L + R) / 2 x GAIN. `dnfw.route.program.fx_side` is the program and `fx_model` its model. CONTACT's and CHORUS's `live.block` take `routed`.
- **wr_rz:**
  - It runs at the first instruction of stock's per-track routing (sw 0x1c1f1e), after stock's FX sends have read the voices' lanes.
  - It checks the record (magic, sum), then zeroes the lanes of every voice whose track is routed to a track whose FX machine ran this block or the one before (SINK | PREV), and makes SRC for the next block.
  - v0.49: then UP for the next block (`deps`, model `closure`): for every track whose FX ran (SINKS), the tracks routed to it and the one its CHORUS read through SRC (CS, set by CHORUS's render and cleared here), closed transitively. CHORUS or CONTACT on track t reads nothing from SRC s when t is in UP[s] (a loop); a chain is read; both write CS. With no CS set this block (nothing asked for a track through SRC), UP is zeroed and the closure not run.
  - The per-track block the FX reads (SM.TRK_BUF, made by 0x1c244d from the voices' own blocks) is untouched.
  - Its code is in L2 at 0x200b4000 (mverb's room) and its words are at 0x200b46c0 (0x200b4700 until v0.48).
- **Tests:**
  - `test_route_program`: the routine against its model; the record; CONTACT and CHORUS bit-exact with routes.
  - `test_route_layout` (his).
  - The runner part `route`: bit-exact with the source added; the lanes zeroed; no record and a bad sum as controls.
  - The `machines` step's ROUTE AUDIO TO part (`scripts/emu_route_screen.py`).
