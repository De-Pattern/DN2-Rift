# Why the unit restarted (RIFT-B-063: a restart while a long RECORDER take was being saved)

2026-12-27. **Read in stock 1.11's code (addresses only), not tried on a unit.** The cause of the reported restart is still not proven.

**A crash does not restart the unit.** The default exception vector (0x40001252) calls the hook set at 0x4011eb32, which draws `EXCEPTION DS...`, the program counter and twelve
words of the stack, and halts the processor (0x4011eb0c). The screen stays until the power is switched. No use of a watchdog was found in the main OS (a search for its
registers' addresses, not a proof).

**A dip of the supply does.** An edge interrupt of level 7 (handler 0x40001a10, vector 66) reads one input pin (0xec09401a, bit 2). What it does with it reads as a supply monitor:
- the pin is low: every output is switched off and the processor waits, as for a power-off;
- the pin is high again: the unit resets itself (0xec090000 = 0x80). With the +Drive running its reset routine is called instead (0x400f15f8, set at 0x400f20d4): it resets at once
  when no +Drive access is under way (0x42c675bc), and otherwise **when that access has ended** (0x400f1cdc to 0x400f1d2c).

So a restart with no EXCEPTION screen, during a long save, is what this path would look like. It would also explain why the emulators, which ran the same 66 s take to the end, never showed it.
Against it: nothing yet says the supply dipped.

**What the next build shows.** RIFT SETTINGS with FUNC held: the title's right corner reads `Rxx` in place of `1/3`: the processor's reset status register (0xec090001), in hex. Stock's start-up
code reads the same byte (its bit 0x20, "the software reset it"). `R20` after an unexpected restart: the unit reset itself, as above. Any other figure: something else, most
likely the power was gone for longer. The other bits are not confirmed. It is a read of a status byte; nothing is written.

**On a unit:** switch off and on, read `Rxx` (the figure for a normal power-on). After an unexpected restart, before switching off: read it again.
