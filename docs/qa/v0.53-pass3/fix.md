# The matched pole (3D-B1), tried on the model only

In a copy of `rc/v0.53`'s `src/dnfw/junction/live.py`:

    DC_R2 = F(DC_R * DC_R)          # the DC blocker's pole at the half rate: the same 25 Hz
    ...
    hp = F(F(o - self.dcx) + F((DC_R2 if h.hlf else DC_R) * self.dcy))

Not a finished change: `program.py` 1637 was not changed, so the run mode was not held to it, and it is not
proposed as it stands (it lowers the offset and makes SLEW's first 5 ms louder). The numbers are in the report.
