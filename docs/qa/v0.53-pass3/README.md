# The third pass's measurements (REVIEW-v0.53-3)

Run on `rc/v0.53` at `abee7dbd` and on the tag `v0.52`, model and run mode only (no SHARC runner). `dnfw.md` needs
the Machinedrum image where `dnfw.md.rom` looks for it (the run mode only). `ROOT` is a tree's root; each render
script is run once per tree, then compared.

- `like13.py ROOT OUT.npz`: HAT and CYMBAL, the second pass's 13 cases at QUAL NORM (0) and ECO (95).
  `cmp.py RC.npz V052.npz`: bit equality, level, octave bands (Hann window: blind to the first millisecond).
- `knobs62.py ROOT OUT.npz`: HAT, METL x TUNE x PNCH and OPEN / WOSH / DISS at their ends (at each tree's default
  QUAL: rc ECO, v0.52 NORM; the difference is still under 0.13 dB). Compared with `cmp.py`.
- `single.py ROOT OUT.npz`: HAT, each knob alone at 0, 32, 96, 127, notes 60 and 96, NORM. `cmp_single.py`: level,
  energy under 60 Hz, samples at the ceiling. `onset.py`: the first millisecond, 1 to 5 ms, unwindowed.
- `random80.py ROOT OUT.npz`: HAT, 80 random panels, six notes, two velocities (seed 533). `onset.py` on it.
- `strike.py ROOT TYPE N`: run-mode strike steps: the heavy panel, retriggers, three notes, N random NORM panels.
- `eco.py ROOT TYPE N`: strike steps at NORM and ECO, default and heavy, the layer, N random ECO panels (3E-B1).
- `fix.md`: the matched pole, tried on the model.

The second pass's `steps.py` was run again on this tree for section 3. Nothing here is a gate step.
