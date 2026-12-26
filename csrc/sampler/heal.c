/* 2026-12-25 (the owner, 2026-12-23: FM TONE showing ERR on RATIO B on tracks nobody had touched, "existing projects must recover").
 * Until 0.62-t15 a knob turned with [TRK] held on a RIFT page wrote that page's raw slot and range into stock machines' tracks, and the
 * project was saved with it. FM TONE's ALGO and its three RATIOs (slots 25 to 28) are places in lists: a value past the list's end has no
 * meaning (the owner's project: RATIO B at 1530 of 720 on eleven tracks), and a load does not look. So after power-on and after every project
 * load each of the project's 128 kits is read once, and such a value goes back to its record's default.
 * NOTHING ELSE IS TOUCHED. Stock's own factory sounds hold values past their record's range (WAVETONE's "AMBIENTOUS" 512 of 256, SWARMER and
 * FM DRUM alike: seen in a clean stock project, 2026-12-25), and they must sound as stock plays them; no factory sound has one of these four.
 * A few kits a pass of the UI loop. heal_on 0: off (the gate's control)
 * 2026-12-25 (the t16 review's B2): the playing kit's settings also stand in stock's own copy, which the frames are built from; a value put
 * back in the kit alone showed right and went on sounding wrong until the kit was loaded again. So it goes there too, by the call stock's
 * setter (0x40037C3E) makes after its own write (0x4002585A, STOCK_PLAY below). And the playing kit is read again every AGAIN passes: a kit or a sound saved with such a
 * value and loaded later (reload kit, a sound from the +Drive) is put back as well */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define D __attribute__((section(".data")))

#define KIT_LIVE (*(u8 *volatile *)0x800052A0u)
#define SEQ_PATTERN_PTR (*(u8 *volatile *)0x42C5A9A0u)
#define PRJ_PATTERNS 0x1Cu
#define PRJ_PATTERN_BYTES 122478u
#define PRJ_KITS 0xEF371Cu
#define PRJ_KIT_BYTES 23921u
#define SYN_PAGES(ty) ((const u32 *)(0x42432AD4u + 16u * (ty)))     /* {pages, their descriptors: 44 bytes, eight record ids at + 8} */
#define REC(id) ((const int *)(0x401F7F94u + 60u * (id)))           /* page, slot, low, high, default */
#define FM_TONE 0u
#define FIRST 25                                /* ALGO; RATIO C, A, B */
#define LAST 28
#define KITS_A_PASS 4
#define AGAIN 128                               /* passes of the UI loop between two looks at the playing kit */
#define STOCK_PLAY ((void (*)(int value, u32 track, u32 slot))0x4002585Au)    /* a setting of the playing kit into stock's running copy */

extern volatile u32 smp_pj_loads;
extern int smp_booted;

int heal_on D = 1;
u32 heal_fixed D = 0;                           /* values put back since power-on (the gate reads it) */
int heal_next D = 0;                            /* the next kit to read; 128: done */
static u32 heal_loads D = 0;
static u32 heal_pass D = 0;

static void heal_kit(u8 *kit)
{
    for (u32 t = 0; t < 16u; t++) {
        u8 *s = kit + 52u + 1163u * t;
        u32 ty = s[0xDE];
        if (ty != FM_TONE)
            continue;
        const u32 *pg = SYN_PAGES(ty);
        if (pg[0] > 8u)
            continue;                           /* (the table is not built yet) */
        for (u32 n = 0; n < pg[0]; n++) {
            const u32 *id = (const u32 *)(pg[1] + 44u * n + 8u);
            for (u32 k = 0; k < 8u; k++) {
                if (!id[k] || id[k] > 700u)
                    continue;
                const int *r = REC(id[k]);
                if (r[1] < FIRST || r[1] > LAST || r[3] <= r[2])
                    continue;
                volatile u16 *v = (volatile u16 *)(s + 20u + 2u * (u32)r[1]);
                int x = *v;
                if (x < r[2] || (r[3] & 0xFF ? x > r[3] : x >> 8 > r[3] >> 8)) {
                    *v = (u16)r[4];
                    if (kit == KIT_LIVE)
                        STOCK_PLAY(r[4], t, (u32)r[1]);
                    heal_fixed++;
                }
            }
        }
    }
}

/* the UI loop (rec_poll) */
void heal_poll(void)
{
    u8 *pat = SEQ_PATTERN_PTR, *kit = KIT_LIVE;
    if (!heal_on || smp_booted != 2 || !pat || !kit)
        return;
    if (smp_pj_loads != heal_loads) {
        heal_loads = smp_pj_loads;
        heal_next = 0;
    }
    if (heal_next >= 128) {
        if (++heal_pass % AGAIN == 0)
            heal_kit(kit);
        return;
    }
    /* the project, from the playing pattern and the live kit, which must agree on one index (as smp_fb_unused_scan) */
    int d = (int)(PRJ_KITS - PRJ_PATTERNS) - (int)((u32)kit - (u32)pat);
    const int step = (int)PRJ_PATTERN_BYTES - (int)PRJ_KIT_BYTES;
    if (d < 0 || d % step || d / step > 127)
        return;
    u8 *kits = pat - PRJ_PATTERNS - PRJ_PATTERN_BYTES * (u32)(d / step) + PRJ_KITS;
    if (heal_next == 0)
        heal_kit(kit);                          /* the one playing first */
    for (int k = 0; k < KITS_A_PASS && heal_next < 128; k++)
        heal_kit(kits + PRJ_KIT_BYTES * (u32)heal_next++);
}
