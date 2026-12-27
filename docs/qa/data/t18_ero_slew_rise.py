"""REVIEW-v0.62-t18, B5: a sketch of strata.live's rule, not the model. One partial of level 1, a linear rise over ATK
(live.py: atk = 0.002 + 3 * BRTH^2 s), a block 32 samples at 48 kHz. With ERO_SLEW and EROD above 0 a level more than
0.002 from its target goes a quarter of the way a block. Prints the blocks to 90 % of the level, with and without."""
BLK = 32 / 48000
for atk in (0.002, 0.01, 0.05):
    for slew in (False, True):
        amp = t = 0.0
        n, hit = 0, None
        while n < 400:
            n += 1
            t += BLK
            d = min(1.0, t / atk) - amp
            if slew and abs(d) > 0.002:
                d *= 0.25
            amp += d
            if hit is None and amp >= 0.9:
                hit = n
        print(f"attack {atk * 1000:.0f} ms, slew {slew}: 90 % after {hit} blocks, {hit * BLK * 1000:.1f} ms")
