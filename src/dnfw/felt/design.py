# SPDX-License-Identifier: AGPL-3.0-or-later
"""FELT's design: the owner's listening page (bench, prototypes/felt/page.html), in numpy: what dnfw.felt.program is held near to.
Not used by any build. `x` at the page's scale (a voice peaks at 0.9)."""

from __future__ import annotations

import numpy as np

FS = 48000.0
SOFT, AIR = 55, 60                              # the page's defaults, which the owner heard and chose
_W = np.geomspace(0.02, 12, 100001)


def f0_of(freq: float) -> float:
    return 952.39 * 2.0 ** ((freq - 80) * 0.094625)


def _corner(m, k: float) -> float:
    z = np.ones_like(_W, dtype=complex)
    for a in m:
        z = z * (1 + 1j * _W / a)
    return _W[np.argmax((1 + k) / np.abs(z + k) < 0.70795)]


def constants(reso: float, ks: float | None = None):
    """-> the four corners' factors, k. KS: stock's k in place of RESO's"""
    ks = 3.4442 * (reso / 127.0) ** 2 if ks is None else ks
    r = 1 + AIR * 0.025
    k = ks / 3.4442 * (2.2 + 1.5 * (r - 1))
    m = np.array([r ** e for e in (-1.5, -0.5, 0.5, 1.5)])
    return m * _corner([1, 1, 1, 1], ks * 0.6) / _corner(m, k), k


def felt(x, freq: float, reso: float, linear: bool = False, scale: float = 1.0):
    """SCALE: the signal's scale against the page's (the give moves with it)"""
    m, k = constants(reso)
    T = 0.9 * 1.1 * 2.0 ** (-SOFT / 22) * scale
    g = np.tan(np.minimum(np.pi * f0_of(freq) * m / FS, 1.5))
    G = g / (1 + g)
    d = 1 + k * np.prod(G)
    s, y = [0.0] * 4, np.empty(len(x))
    for n, v in enumerate(x):
        z = 0.0
        for i in range(4):
            z = z * G[i] + s[i] * (1 - G[i])
        u = (v * (1 + k) - k * z) / d
        for i in range(4):
            e = u - s[i]
            if not linear:
                c = min(1.5, max(-1.5, e / T))
                e = T * c * (1 - c * c * 4 / 27)
            w = e * G[i]
            u = s[i] + w
            s[i] = u + w
        y[n] = u
    return y
