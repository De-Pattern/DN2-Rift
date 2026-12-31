# ORGAN's tables in L2 (`organ.machines.PIPES_L2`, off by default: `DNFW_ORGAN_L2=1` builds it)

2026-12-31, for the owner's goal of 8 RIFT and 8 sample machines. ORGAN's pipes read two table words a sample a rank from the link's copy in DDR. This copies the tables (15.6 KB) to L2.

- **Not FASCIA's way.** FASCIA's L2 copy (2026-12-16) was trusted as soon as a flag said so, and left a unit silent after a warm restart. Here the pipes read DDR until every chunk has been copied
  since the link's READY word last came, and again whenever READY is missing. The control words lie in L2 the image zeroes at every start; the copy itself does not, so it is never trusted by its content.
- The copy goes on, 16 words a block, for good: a wrong word in it lasts 163 ms at most.
- Room: 0x200ddf00 to 0x200e1c00, between fascia.asm's end (0x200dcc36 with 256 bytes of NOPs) and park.asm; the build stops if fascia.asm grows into it.

**Measured** (runner, memory at 34 / 160 cycles, pattern 8x8, 1,000 blocks): ORGAN's cost a block 25,642 -> 15,776 on average; the whole walk ends 9,178 cycles earlier; 0 notes lost either way.
Scene `organ` with it on: rc 0, bit for bit the model.

**Before it can be on in a build:** the owner's word; its memory map; `warmflash`, `l2stale`, `l2unready` for ORGAN, with a poisoned copy as control; every DSP part. The gain rests on the
memory prices the emulator assumes: the owner's test photo of SILT and a sample (27K and 7K expected) tells whether they hold on a unit.
