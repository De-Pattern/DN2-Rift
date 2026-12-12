| Multitone (2026-12-10): the working project's check at power-on (csrc/mtdata/boot112.c, spec/data-rule.md 5.2).
| Stock 1.12's eMMC-ready point 0x400cf0f2, `move.l %d0,0x4243989c` (the block driver's result; 6 bytes), becomes
| `jsr rift_late` (dnfw.waverider.coldfire MT_LATE_SITE): the instruction is replayed, then mt112_boot runs, before
| stock reads the working project (0x400cf102 -> 0x400f2168), and returns to 0x400cf0f8. Stock reads none of d0, d1,
| a0 or a1 there before writing them (0x400cf0f8 moveq #64,%d0; d1 at 0x400cf13c: Wishes' lzma7late.S, the same
| site); mt112_boot is C and keeps the others.
        .text
        .globl  rift_late
rift_late:
        move.l  %d0, 0x4243989c
        jsr     mt112_boot
        rts
