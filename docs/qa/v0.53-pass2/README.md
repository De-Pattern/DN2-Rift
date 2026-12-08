# The second pass's measurements (REVIEW-v0.53)

Run on `rc/v0.53` at `4424cc3d`, model and run mode only (no SHARC runner). `dnfw` needs the Machinedrum image
where `dnfw.md.rom` looks for it.

- `steps.py ROOT`: run-mode steps a block, HAT / CYMBAL / KICK, default, NORM and the runner's heavy panel, HALF off
  and on; checks the run mode against `live.Voice` bit for bit (2E-B1, 2H-C2).
- `like.py ROOT TYPE`: HALF off against on, level and octave bands, 13 panels and pitches, 0.25 s (2H-B1, 2H-B2).
- `wav.py ROOT OUT`: the before / after renders sent to the owner (1.2 s each).
- `more.py`: the renders' levels and bands (expects them in `../renders`), the injection length by PNCH, the charge
  by length, HAT's network alone and METAL alone.
- `rest.py`, `rest2.py`: how long HAT's network runs under METAL and what it costs (2O-1).

- `2H-B2.patch` (against `4424cc3d`) and `even.py ROOT`: the even injection length, its level against v0.52 and
  the run mode against `live.Voice`.

`ROOT` is the tree's root. Outputs are in the report; nothing here is a gate step.
