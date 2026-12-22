"""machine type 18 as this build has it: FASCIA 1's table, or FASCIA 2's (fascia.machines.FASCIA_V1 False)"""
from . import machines as _v1

if _v1.FASCIA_V1:
    machines = _v1
else:
    from ..fascia2 import machines            # noqa: F401
