# 64-bit state copies (`dsl.LW_COPY`): off (2026-12-23)

The engines copy a voice's state from L2 to L1 and back on every block. PRM type 3b with `(LW)` moves two words an instruction.

What is proven, on stock 1.11:
- **The load** (`Rd = DM(Ii, M4) (LW)`): the L2 routine at sw 0xb82976..0xb829ae loads eight constant pairs and stores both registers of each pair separately, so it only works if both are filled. Stock's recorded power-on run executes exactly these eight.
- **The store** (`DM(Ii, Mm) = Rs (LW)`): stock's own at sw 0x1c150b, eight at power-on.
- The loads read L1 (0x2cddb8, 0x2cddf8, 0x2cde08).

What is not: a 64-bit move whose address is in **L2**, which every one of ours has on one side. The core manual could not be reached to settle it. The emulator treats all memory alike, so it cannot. If L2 took only one word, every voice of JUNCTION, SILT, SPALL, CONTOUR and ORGAN would lose half its state.

So the switch is False. It costs 538 instructions a block on JUNCTION, 230 on SILT, 40 on SPALL; the sound is the same to the bit either way.
To turn it on: the manual's own words on (LW) to L2, or stock code that does it and runs. A search that finds none proves nothing.
