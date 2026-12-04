"""ANALOG 2's filters as the DN2's filter machines (docs/a2f.md): which ColdFire filter types exist and
their names (RIFT v0.45, from w0ts's dn2-wishes, where they are types 7..11).

RIFT's filter types 6..10. 6 was RUBBER (v0.24..v0.27; GLASS v0.18..v0.23), pulled in v0.28: a sound
saved on it has loaded as Multi-Mode since, and loads as the SVF machine from v0.45 on (RUBBER's page was
Multi-Mode's records too). Each machine is one model with two filters in series (filter 1: FREQ RES MODE;
filter 2: FRQ2 RES2 MOD2), an attack-decay envelope and key tracking on both cutoffs
(dnfw.glass.pages: the page's names).
"""

from __future__ import annotations

MODELS = ("SVF", "LADR", "OTA", "DIOD", "MS20")         # Optimist's a2_models.h order (SVF: ANALOG 2's own)
FIRST = 6
TYPES = {FIRST + k: m for k, m in enumerate(MODELS)}      # ColdFire filter type -> model
NAMES = {6: ("A2 SVF", "SVF2"), 7: ("A2 Ladder", "LADR"), 8: ("A2 OTA", "OTA"),
         9: ("A2 Diode", "DIOD"), 10: ("A2 MS-20", "MS20")}   # (long, short <= 5), the FLTR list
MODES = ("LP12", "LP24", "BP", "HP", "NTCH")

BUILT_TYPES = tuple(TYPES)
BUILT_MODELS = tuple(TYPES[t] for t in BUILT_TYPES)
