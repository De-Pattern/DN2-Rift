# SLICES trig mode (RIFT-S-1): what stock 1.11 already has

Stock Digitone II 1.11 MAIN OS carries a fifth keyboard trig mode, SLICES (value
0x400), next to TRACKS 0, VELOCITIES 1, RETRIGS 2 and PRESET POOL 3. Its code is all
there; only the TRIG MODE menu never offers it. Addresses below are MAIN OS
addresses (section_3 file offset + 0x40000400).

## What exists

- Name: 0x400734b2 maps the mode to its label; 0x400 gives "SLICES" (0x4021731a).
- Handler dispatch: 0x400732dc picks a handler object per mode and jumps to
  0x401157fc; 0x400 picks 0x4464722c (TRACKS 0x446467a8, VELOCITIES 0x44646bc8,
  RETRIGS 0x446468ac, PRESET POOL 0x44646b40). Each is built by a static initialiser
  with the same arguments (7, 5, two strings), so SLICES is registered like the others.
- Keyboard: 0x400582f8 branches to 0x400583b6 on 0x400, which works out a slice
  number as page*16 + key + 1 (0x400490e6 gives the page) and goes on from there.
- Mode getter 0x40116e54 reads item+4; the setter 0x40116e32 stores without a check.

## Why the menu never shows it

The menu is built at 0x4007395a. It allocates 16 bytes (0x400739e2), copies the
table 0x401e2a08 = {0, 1, 2, 3} into them (0x400739e8..0x40073a00), and loops
`moveq #4,d0` (0x40073a2a) times, adding one item per table value. 0x400 is not in
the table, so SLICES never appears.

## The patch (v0.52)

1. A five-long table {0, 1, 2, 3, 0x400} in the ColdFire chunk.
2. 0x400739e4 `pea $10` -> `$14` (allocation) and 0x400739ea `pea $10` -> `$14` (copy).
3. 0x400739ee: the table address -> the new table.
4. 0x40073a2a `moveq #4,d0` (0x7004) -> `moveq #5,d0` (0x7005).

The draw (0x400735ca) shows up to 7 rows, so five fit. Nothing else changes; the
mode value stored is stock's own.

## Done (v0.52, e164b96ca)

The four edits are in `coldfire.py` (TRIGMODE_*), the table is `slc_trigmodes` in
`csrc/sampler/slice.c`. slicefine's fact 7 runs stock's builder in the emulator on a
cleared view and reads its items' values: 0, 1, 2, 3, 0x400.

Choosing an item calls 0x400732dc (the builder's functor), which hands the mode's
object to 0x401157fc; for 0x400 that is 0x4464722c, as for the others.

The KeyboardView's per-key pass at 0x400582f8 is a draw/LED pass: for SLICES it works
out slice = page*16 + key + 1 (page from 0x400490e6) and marks the key lit (-$71 set)
only for slices 0 and 1 of a held voice (0x400583e8's walk of $a8..$ac); slices above
1 take 0x4005859e (not lit). Its meaning is not yet proven.

Read further: 0x40058228 is the trig-key handler for every mode but TRACKS (called from
0x40058b36 with key - 25). After the per-mode case it walks the held voices' list and,
only while the flag at -$71 is set, calls 0x40057ea0(view, key, track, voice, ..., slice)
to sound it. In SLICES the flag is set only when slice <= 1 (`moveq #1` at 0x400583cc):
stock DN2 sounds slice 1 alone and nothing for keys 2..16. The bound looks like a slice
count fixed at 1 on a machine with no slices (DT2 shares this code).

So the menu entry alone gives a mode that plays one key. **It does not ship until keys
1..16 sound their slices**: either the bound reads the track's slice count (and
0x40057ea0's slice argument reaches RIFT's sampler), or SLICES keys go through
slc_keynotes as KEYBOARD's do. If neither is proven by v0.52's gate, the four menu edits
come out of v0.52.

## Still to check before it ships

- What 0x4005859e does for slice numbers above 1, and that a key in SLICES mode
  sounds the slice on a SLICE/GRID track (UI emulator step, `emu_slicetrig.py`).
- That a saved TRIG MODE of 0x400 loads on stock 1.11 without harm (the value is
  stock's own, so it should; prove it in the emulator).
- RIFT's own additions (trigs 1–16 in order on non-slice tracks) come after stock's
  mode is proven.

## Superseded (owner, 2026-12-06 17:12 ET)

The owner decided: no new mode and no stock menu patched. On a SLICE or GRID track in
KEYBOARD mode with the keyboard FOLDED, scale CHROMATIC and root C, trig k plays slice
k, each page 16 more; every other state unchanged. The menu edits (e164b96ca) are taken
out; the work is in `slc_keynotes`. The reading above stays as the record of stock's
hidden mode.
