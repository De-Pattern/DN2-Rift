# ORGAN's tables in L2 (`organ.machines.PIPES_L2`, on from 0.62-t24: `DNFW_ORGAN_L2=0` builds the code without it)

2026-12-31, for the owner's goal of 8 RIFT and 8 sample machines. ORGAN's pipes read two table words a sample a rank from the link's copy in DDR. This copies the tables (15.6 KB) to L2.

- **Not FASCIA's way.** FASCIA's L2 copy (2026-12-16) was trusted as soon as a flag said so, and left a unit silent after a warm restart. Here the pipes read DDR until every chunk has been copied
  since the link's READY word last came, and again whenever READY is missing. The control words lie in L2 the image zeroes at every start; the copy itself does not, so it is never trusted by its content.
- **What that rests on** (the auditor's F176): the chunk word alone. If a stray write gave it its last value, an unfinished copy would count as whole and ORGAN would play wrong until the copy came round, 163 ms at most. An out-of-range word is brought to 0 first, so nothing outside the tables' room is read or written. No such write is known.
- The copy goes on, 16 words a block, for good: a wrong word in it lasts 163 ms at most.
- Room: 0x200ddf00 to 0x200e1c00, between fascia.asm's end (0x200dd02a at 0.62-t24, with 256 bytes of NOPs: **3,542 bytes left for every engine's code**; about 19,380 without the tables (built and measured 2027-01-01; 24,646 stood here and was wrong)) and park.asm; the build stops if fascia.asm grows into it.

**Measured** (runner, memory at 34 / 160 cycles, pattern 8x8, 1,000 blocks): ORGAN's cost a block 25,642 -> 15,776 on average; the whole walk ends 9,178 cycles earlier; 0 notes lost either way.
The copy itself costs every project about 690 cycles a block, ORGAN in it or not (the two figures' difference; a thousandth of the frame).
Scene `organ` with it on: rc 0, bit for bit the model.

**The way back:** built with `DNFW_ORGAN_L2=0` every object is 0.62-t23's, byte for byte (2027-01-01, before STRATA's LEV line came into the same file); the source before it is `archive/before-organ-l2`.

**Checked (emulator, 2027-01-01; the owner's yes of 2026-12-31 asks for no silence):** scene `orgl2`: a warm restart with READY's magic there from the start over the firmware before's tables
(garbage, or another firmware's layout), long enough for a whole stale copy; then the link as it sends. A note held from before the restart and notes struck after it are the cold start's, sample
for sample; so is a note struck just after READY went away and came back, while the copy is all NaN. Control: garbage in a whole copy is heard, and is gone 247 blocks later. `warmflash`, `l2stale`,
`l2unready`, `organ`, `jorgan`, `fwhole` pass; its memory map holds the copy and three control words, nothing else new. When READY goes away every RIFT machine rests until its next strike, with this or without.

**Every DSP part passes with it on, memory map clean (2027-01-01).** The gain rests on the memory prices the emulator assumes: the owner's test photo of SILT and a sample (27K and 7K expected) tells whether they hold on a unit.
