/* RIFT's side of Multitone's checks on stock 1.12 (csrc/mtdata, the files Wishes and stage 1 share, unchanged here):
 * what boot112.c and slotchk112.c ask of a member build that csrc/wishes (the record carrier, Wishes' files) does not
 * already give.
 *
 *   mt112_self, mt112_uses, mt112_switched   csrc/wishes/bootw.c (Wishes' file): the MTFW descriptor (MT_FW_DESC,
 *                       stampw.c), every live kit's sounds' machine types and every carried record's sections, the
 *                       project switches pools.c counts
 *   mt_me               slotchk.c's name for this build's identity
 *   mt112_dmabuf        the 512 B boot112.c reads and writes the +Drive through (MT112_DMA, cpage.py)
 *
 * Multitone (2026-12-10): spec/data-rule.md 5.2 and 5.3, spec/envelope.md 6. */
#include "../mtdata/boot.h"

typedef unsigned char u8;

u8 mt112_dmabuf[512] __attribute__((section(".data"), aligned(16)));

int mt_me(struct mt_self *s)
{
    return mt112_self(s);
}
