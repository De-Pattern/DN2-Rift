/* RIFT's side of Multitone's checks on stock 1.12 (csrc/mtdata, the files Wishes and stage 1 share, unchanged here):
 * what boot112.c and slotchk112.c ask of a member build.
 *
 *   mt112_self / mt_me  this build's identity, open list and types run: its MTFW descriptor (mtdesc.c, rift_mt_desc)
 *   mt112_uses          what the live project uses: every live kit's sounds' machine types (RIFT carries no record
 *                       section yet, so no section numbers)
 *   mt112_switched      a count that moves when stock's project LOAD or NEW succeeds (pools.c counts both)
 *   mt112_dmabuf        the 512 B boot112.c reads and writes the +Drive through (MT112_DMA, cpage.py)
 *
 * Multitone (2026-12-10): spec/data-rule.md 5.2 and 5.3, spec/envelope.md 6. */
#include "../mtdata/boot.h"

typedef unsigned int u32;
typedef unsigned char u8;

#define D_ __attribute__((section(".data")))

#define KIT0       0x4210D08Cu      /* the live kits, KitActive's array (Wishes' csrc/wishes/stampw.c) */
#define KIT_BYTES  23921u
#define KITS       129u
#define KIT_SOUND0 52u              /* a live kit's 16 sounds, 1,163 B each */
#define SOUND_TYPE 0xDEu            /* a live sound's machine type, signed */

extern const u8 rift_mt_desc[];
extern const u32 rift_mt_desc_bytes;
extern volatile u32 smp_pj_loads, smp_pj_news;

u8 mt112_dmabuf[512] __attribute__((section(".data"), aligned(16)));

int mt112_self(struct mt_self *s)
{
    return mt_desc_self(rift_mt_desc, rift_mt_desc_bytes, s);
}

int mt_me(struct mt_self *s)
{
    return mt112_self(s);
}

void mt112_uses(struct mt_uses *u)
{
    u32 n, t;

    mt_uses_clear(u);
    for (n = 0; n < KITS; n++)
        for (t = 0; t < 16u; t++) {
            u32 ty = *(const volatile u8 *)(KIT0 + KIT_BYTES * n + KIT_SOUND0 + 1163u * t + SOUND_TYPE);
            if (ty < 0x80u)
                mt_uses_type(u, ty);    /* (a negative type is none) */
        }
}

mt_u32 mt112_switched(void)
{
    return smp_pj_loads + smp_pj_news;
}
