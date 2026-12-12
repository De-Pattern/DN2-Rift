/* DIRECT JUMP (docs/jump.md): a pattern cued with PTN + TRIG while the sequencer plays starts
 * at once, from where the playing pattern was (Elektron's rule), instead of at the end of
 * the playing pattern. Off unless the user turns it on: hold PTN and press YES (on) or NO (off);
 * the screen says DIRECT JUMP ON / OFF. The setting is the instrument's, kept in the mod's
 * own settings sector on the +Drive (SET_SECTOR, in our region), not in a project.
 *
 * Stock 1.11's sequencer tick (the timer ISR 0x400d987a) already does everything a pattern
 * change needs; this only moves WHEN it arms and WHERE the new pattern starts:
 *
 *   the cue (0x400fa3a6, the PTN view's single-pattern cue, jsr 0x400d9554)
 *       -> jmp_cue: stock's cue, then jmp_cued() arms if the setting is on and it plays
 *   the tick's "tick 2 of the step" test (0x400da56a, moveb 0x42c5b91e,%d1)
 *       -> jmp_tick: armed, on tick 2 (stock's) or a tick past it, takes the tick-2 path;
 *          already armed (ours, or stock's own change at the end), the switch is made ours
 *   that path's change-length test (0x400da5be, mvsw 0x42c5bab4,%d1)
 *       -> jmp_arm: armed and the queue's head is another pattern: straight to stock's
 *          arming (0x400da636), skipping the "is this the last step" test
 *   the switch, at the next step boundary (0x400da84a, lea 0x42c5b9c4,%a1)
 *       -> jmp_switch: for our jump, the start step (0x42c5b9c4) from jmp_position(), and
 *          stock's per-track position code reads the new pattern (a5)
 *   that code's end (0x400daa30, pea 0x401f6f35)
 *       -> jmp_tracks: each track goes on from its own step, wrapped by its new length
 *
 * Chains, songs and MIDI program changes cue through other callers of 0x400d9554 and never
 * arm, so they keep stock's behaviour; with the setting off nothing here changes what stock
 * does. Everything here is RAM in .data (the chunk has no BSS) and one 512-byte sector. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef short s16;
typedef unsigned char u8;
typedef signed char s8;

#if !defined(POOL_BYTES)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif

/* -- stock 1.11 ----------------------------------------------------------------------- */
#define PTN_VIEW_KEY ((int (*)(void *, void *))0x400FA88Au)   /* the PTN view's key handler */
#define KEY_HELD ((int (*)(u32))0x4011FAC4u)                  /* (code) -> 1 while held */
#define EV_PRESSED ((int (*)(void *))0x4011639Cu)              /* a fresh press, not a repeat */
#define EV_FUNC ((int (*)(void *))0x4011638Cu)                 /* FUNC held with it */
#define STR_NEW ((void (*)(void *, const char *, void *))0x401CEAB8u)   /* std::string(s, alloc) */
#define STR_FREE ((void (*)(void *))0x401CD008u)
#define SAY ((void (*)(void *, void *))0x4005628Cu)            /* the PTN screen's message line */
#define K_YES 10u
#define K_NO 12u
#define K_FUNC 17u
#define K_PTN 23u

#define SEQ_PLAYING (*(volatile u32 *)0x42C5B918u)             /* 1 while it plays */
#define SEQ_PATTERN (*(volatile u32 *)0x42C5B9A0u)             /* the playing pattern */
#define SEQ_PREVIOUS (*(volatile u32 *)0x42C5B9A8u)            /* the one before the switch */
#define TRACK_NEXT ((volatile u16 *)0x42C5B9EAu)               /* each track's start step at a switch */
#define TRACK_CUR ((volatile u8 *)0x42C5B984u)                 /* each track's step now playing */
#define SEQ_COUNTER (*(volatile u16 *)0x42C5B91Cu)             /* the master counter, advanced at the boundary */
#define PAT_LENGTH 122196                                      /* s16: the pattern's (master) length */
#define PAT_MODE 122201                                        /* u8: 0 per pattern, else per track */
#define TRK_STRIDE 1701                                        /* the pattern's tracks, from +0 */
#define TRK_LENGTH 1164                                        /* s16: a track's length */

/* -- the +Drive -------------------------------------------------------------------------- */
#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)          /* (sector, bytes, buf) -> 0 ok */
#define BLK_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)
/* our region (link.c, lib.c): the stock store ends below 0x458000; the pool's image is
 * 0x600000 .. POOL_STORE_END; the library starts at 0x700000. The sector between them is
 * written by nothing else */
#define STOCK_STORE_END 0x458000u
#define POOL_STORE_END (0x600000u + 1u + POOL_BYTES / 512u)
#define LIB_SECTOR 0x700000u
#define SET_SECTOR 0x6FF000u
#define SET_MAGIC 0x444E3253u                                   /* 'DN2S': the mod's settings */
#define SET_VERSION 1u
#define SET_JUMP 1u                                             /* flags bit 0: DIRECT JUMP on */
#define SET_GUARD_SHIFT 1u                                      /* RIFT v0.31: flags bits 1..2, the GUARD */
#define SET_GUARD_SET 8u                                        /* RIFT v0.31: flags bit 3, a GUARD chosen in RIFT SETTINGS */
#define GUARD_DEFAULT 1u                                        /* RIFT v0.31 (owner, 2026-11-28): LOOSE, unless chosen */
#define SET_CLIP 16u                                            /* RIFT v0.51: flags bit 4, MASTER CLIP on (off in any older sector) */
#define SET_REMOTE_OFF 32u                                      /* Multitone (2026-12-10): RSET flags bit 5, REMOTE CONTROL off */
#define BOOT_FLAGS (*(volatile u32 *)0x40287A60u)               /* stock 1.12's boot flags (dn2-wishes jump.c) */
#define BOOT_FACTORY_RESET 2u
_Static_assert(SET_SECTOR >= POOL_STORE_END && SET_SECTOR < LIB_SECTOR && SET_SECTOR >= STOCK_STORE_END,
               "the settings sector lies in our region, between the pool's image and the library");
/* Multitone (stock 1.12 port, 2026-12-10; Multitone's spec/data-rule.md 1.5, one sector one owner): DN2S is
 * upstream's (DIRECT JUMP's bit 0); RIFT reads and writes that bit only and keeps every other bit as it read it.
 * RIFT's own settings (the GUARD, its chosen mark, MSTR DRIVE: the same bit positions as before) live in RSET, the
 * first sector of RIFT's registered top range END-0x7FF..END (registry line 4), computed from the device's size.
 * No move from DN2S: there are no RIFT 1.11 settings to carry (the User, 2026-12-10). */
#define RSET_MAGIC 0x52534554u                                  /* 'RSET': RIFT's settings */
#define RSET_VERSION 1u
#define RSET_FROM_END 0x800u                                    /* RSET = the device's sectors - 0x800 = END - 0x7FF */
#define LIB_TOP_RESERVE 0x200000u                               /* lib.c's ceiling: the top 1 GiB is the registry's */
_Static_assert(RSET_FROM_END <= LIB_TOP_RESERVE, "RSET lies above the library's ceiling");

/* the state, exported for the emulator check (scripts/emu_jump.py) */
u8 jmp_on __attribute__((section(".data"))) = 0;          /* the setting */
/* RIFT v0.31: RIFT SETTINGS' GUARD (rec.c's +DRIVE menu): SAFE 0, LOOSE 1, OFF 2, kept here beside
 * DIRECT JUMP (an older build reads bit 0 only); the DSP has it from link.c's K_SETS */
u8 jmp_guard __attribute__((section(".data"))) = GUARD_DEFAULT;
u8 jmp_clip_unit __attribute__((section(".data"))) = 0;   /* RIFT v0.54: the unit's last MSTR DRIVE: a project's without its own */
u8 jmp_clip __attribute__((section(".data"))) = 0;        /* RIFT v0.51: RIFT SETTINGS' MSTR DRIVE: 0 STOCK, 1 TAPE (v0.53..v0.55: LONGHAND) */
/* Multitone (the User, 2026-12-10: "add a REMOTE CONTROL row to RIFT SETTINGS, so RESTART works when it is on, the same
 * as in Wishes"): REMOTE CONTROL, 1 ON (the default: no RSET, or one written before it, has bit 5 clear), 0 OFF. Wishes'
 * setting and meaning (dn2-wishes csrc/jump/jump.c set_remote: OFF after a FACTORY RESET); Multitone's receiver
 * (csrc/multitone/guestrx.c) answers RESTART only while it is ON */
u8 set_remote __attribute__((section(".data"))) = 1;
static u8 set_reset_seen __attribute__((section(".data"))) = 0;
extern void smp_sets_push(void);
u8 jmp_armed __attribute__((section(".data"))) = 0;       /* a cue to take on the next tick */
u8 jmp_pending __attribute__((section(".data"))) = 0;     /* armed by us: the switch is ours */
u8 jmp_fix __attribute__((section(".data"))) = 0;         /* the tracks' steps to wrap */
u8 jmp_forced __attribute__((section(".data"))) = 0;      /* v0.40: the queue's path run past tick 2 */
u32 jmp_from __attribute__((section(".data"))) = 0;       /* the pattern playing when armed */
u32 jmp_to __attribute__((section(".data"))) = 0;         /* the pattern armed */
u32 jmp_count __attribute__((section(".data"))) = 0;      /* jumps made */
u32 jmp_last __attribute__((section(".data"))) = 0;       /* the last one's start step */
int jmp_loaded __attribute__((section(".data"))) = 0;     /* the sector read (or found absent) */
u8 jmp_dirty __attribute__((section(".data"))) = 0;       /* to be written */
u32 jmp_reads __attribute__((section(".data"))) = 0;      /* sectors read / written, for the check */
u32 jmp_writes __attribute__((section(".data"))) = 0;
#ifdef WR_SEC_JUMP                                  /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC, 2026-12-12) */
static u32 *const sector = (u32 *)WR_SEC_JUMP;
#else
static u32 sector[128] __attribute__((section(".data")));
#endif

static u32 dn2s_rest __attribute__((section(".data"))) = 0;   /* DN2S's bits as read, but DIRECT JUMP's: upstream's, kept */
u32 rset_reads __attribute__((section(".data"))) = 0;      /* RSET sectors read / written (the emulator check) */
u32 rset_writes __attribute__((section(".data"))) = 0;

static int set_ok(void)
{
    return BLK_READY && BLK_SECTORS > SET_SECTOR;
}

/* RSET's sector, the first of RIFT's top range; 0 on a device too small for a top range above the library
 * (erase.c erases it with ERASE MOD DATA) */
u32 smp_rset_sector(void)
{
    return BLK_READY && BLK_SECTORS > LIB_SECTOR + LIB_TOP_RESERVE ? BLK_SECTORS - RSET_FROM_END : 0u;
}

static u32 set_check(const u32 *s)
{
    return ~s[0] ^ s[1] ^ s[2];
}

/* from the UI loop (page.c's wr_poll), every pass: the setting read once the device is up,
 * then written whenever it changed */
void jmp_poll(void)
{
    /* v0.40: stopped, nothing armed is kept for the next PLAY (the tick runs only while it
     * plays; a cue arms only while it plays; this and the cue are both the UI's) */
    if (SEQ_PLAYING != 1)
        jmp_armed = jmp_pending = 0;
    if ((BOOT_FLAGS & BOOT_FACTORY_RESET) && !set_reset_seen) {
        set_reset_seen = 1;                     /* Multitone: REMOTE CONTROL OFF after a FACTORY RESET, as Wishes' */
        set_remote = 0;
        jmp_dirty |= 8u;
    }
    if (!set_ok())
        return;
    if (!jmp_loaded) {
        /* RIFT v0.53 (REVIEW-v0.53 S-B1): read whatever jmp_dirty says. A setting changed before the +Drive was up
         * (its value no longer the power-on default) keeps the player's value; the others come from the sector.
         * Before, a change in the first moments skipped the read and wrote the defaults over the other two */
        u8 touched = jmp_dirty;
        u8 on0 = jmp_on, g0 = jmp_guard, c0 = jmp_clip, r0 = set_remote;
        jmp_loaded = 1;
        if (BLK_READ(SET_SECTOR, 512u, sector) == 0) {
            jmp_reads++;
            if (sector[0] == SET_MAGIC && sector[1] == SET_VERSION && sector[3] == set_check(sector)) {
                jmp_on = (sector[2] & SET_JUMP) != 0;
                dn2s_rest = sector[2] & ~SET_JUMP;      /* upstream's other bits: kept as read */
            }
        }
        if (smp_rset_sector() && BLK_READ(smp_rset_sector(), 512u, sector) == 0) {
            jmp_reads++;
            rset_reads++;
            if (sector[0] == RSET_MAGIC && sector[1] == RSET_VERSION && sector[3] == set_check(sector))
            {
                /* RIFT v0.31 (owner, 2026-11-28: SAFE has been leaving out far too many notes): a GUARD
                 * chosen in RIFT SETTINGS from this build on (bit 3) is kept; any other sector (none, an
                 * older build's DIRECT JUMP, v0.30's, which wrote SAFE whenever DIRECT JUMP changed)
                 * gives LOOSE */
                u32 g = (sector[2] >> SET_GUARD_SHIFT) & 3u;
                jmp_guard = (sector[2] & SET_GUARD_SET) && g <= 2u ? (u8)g : (u8)GUARD_DEFAULT;
                extern u8 tn_drive_own;
                {                               /* RIFT v0.54: the unit's last MSTR DRIVE; a project's own (tune.c) wins */
                    jmp_clip_unit = (sector[2] & SET_CLIP) ? 1u : 0u;
                    if (!tn_drive_own)
                        jmp_clip = jmp_clip_unit;
                }
                set_remote = (sector[2] & SET_REMOTE_OFF) == 0;   /* Multitone: REMOTE CONTROL */
            }
        }
        {                                       /* RIFT v0.54 (2S-C1): a setting changed since power-on (its bit in
                                                 * jmp_dirty: 1 DIRECT JUMP, 2 GUARD, 4 MSTR DRIVE) keeps the player's
                                                 * value, even one back at its default (now after both sectors) */
            extern u8 tn_drive_own;
            if (touched & 1u)
                jmp_on = on0;
            if (touched & 2u)
                jmp_guard = g0;
            if (touched & 8u)                   /* Multitone: REMOTE CONTROL changed (or a FACTORY RESET) first */
                set_remote = r0;
            if (touched & 4u) {                 /* (REVIEW-v0.54 D-C4: the unit's last choice is the player's,
                                                 * even in a project with its own) */
                jmp_clip_unit = c0;
                if (!tn_drive_own)
                    jmp_clip = c0;
            }
        }
        smp_sets_push();                        /* RIFT v0.31: the GUARD to the DSP, read or not */
    }
    extern int smp_er_lock;                     /* v0.39: ERASE MOD DATA (erase.c): nothing written */
    if (jmp_dirty && !smp_er_lock) {
        u8 dirty = jmp_dirty;
        jmp_dirty = 0;
        if ((dirty & 14u) && smp_rset_sector()) {   /* RIFT's own: RSET (Multitone: 8, REMOTE CONTROL) */
            for (int k = 0; k < 128; k++)
                sector[k] = 0;
            sector[0] = RSET_MAGIC;
            sector[1] = RSET_VERSION;
            sector[2] = ((u32)(jmp_guard <= 2u ? jmp_guard : GUARD_DEFAULT) << SET_GUARD_SHIFT)
                        | SET_GUARD_SET | (jmp_clip_unit ? SET_CLIP : 0u)    /* RIFT v0.54: the unit's last MSTR DRIVE */
                        | (set_remote ? 0u : SET_REMOTE_OFF);                 /* Multitone: REMOTE CONTROL */
            sector[3] = set_check(sector);
            if (BLK_WRITE(smp_rset_sector(), 512u, sector) == 0) {
                jmp_writes++;
                rset_writes++;
            }
        }
        if (dirty & 1u) {                       /* DIRECT JUMP: upstream's DN2S, its other bits as read */
            for (int k = 0; k < 128; k++)
                sector[k] = 0;
            sector[0] = SET_MAGIC;
            sector[1] = SET_VERSION;
            sector[2] = (dn2s_rest & ~SET_JUMP) | (jmp_on ? SET_JUMP : 0);
            sector[3] = set_check(sector);
            if (BLK_WRITE(SET_SECTOR, 512u, sector) == 0)
                jmp_writes++;
        }
    }
}

static void say(void *view, const char *text)
{
    static u32 s[4] __attribute__((section(".data")));     /* the string object (no memset here) */
    static u32 alloc __attribute__((section(".data")));
    s[0] = s[1] = s[2] = s[3] = 0;
    STR_NEW(s, text, &alloc);
    SAY(*(void **)((u8 *)view + 120), s);
    STR_FREE(s);
}

/* v0.64 KEYBOARD HOLD (rec.c smp_ui_pop catches PTN + KEYBOARD: stock takes KEYBOARD before
 * any view): its message on the PTN view's line, that view found in the screen's list by its
 * class (0x40200cd4, measured: put at the list's end when PTN goes down; rec.c smp_view_of) */
#define PTN_VIEW_VT 0x40200CD4u
u32 kh_close __attribute__((section(".data"))) = 0;
void jmp_hold_say(u32 on)
{
    extern u32 smp_view_of(u32 want);
    u32 v = smp_view_of(PTN_VIEW_VT);
    if (v)
        say((void *)v, on ? "KB HOLD ON" : "KB HOLD OFF");
}

/* the PTN view's key handler (its vtable slot 0x40200cdc points here): PTN held, a fresh
 * YES or NO without FUNC sets DIRECT JUMP on or off (stock: either closes the PTN view);
 * everything else is stock's */
int jmp_key(void *view, void *ev)
{
    u32 code = *(u32 *)((u8 *)ev + 12);
    if (kh_close == 2) {                        /* v0.64: rec.c's NO after PTN + KEYBOARD: stock's */
        kh_close = 0;
        return PTN_VIEW_KEY(view, ev);
    }
    if ((code == K_YES || code == K_NO) && EV_PRESSED(ev) && !EV_FUNC(ev)
        && KEY_HELD(K_PTN) && !KEY_HELD(K_FUNC)) {
        jmp_on = code == K_YES;
        jmp_dirty |= 1u;                        /* RIFT v0.54 (REVIEW-v0.53-2 2S-C1): which setting, bit by bit */
        say(view, jmp_on ? "DIRECT JUMP ON" : "DIRECT JUMP OFF");
        return 1;
    }
    return PTN_VIEW_KEY(view, ev);
}

/* after stock's cue (jmp_cue in hooks.S): arm if the setting is on and the sequencer plays */
void jmp_cued(void)
{
    if (jmp_on && SEQ_PLAYING == 1) {
        jmp_armed = 1;
    } else {
        jmp_armed = 0;
        jmp_pending = 0;
    }
}

/* at the switch (jmp_switch): -> the new pattern's start step, or -1 when the switch is not
 * one we made ours (then stock's 0 stands). Ours: armed by jmp_arm, or stock's own change
 * at the pattern's end that a cue came after (jmp_tick); either way from jmp_from, and to
 * whatever the switch installs (v0.40: not only jmp_to -- a second cue before the boundary
 * replaces the first in stock's list, and the switch takes it). Elektron's DIRECT JUMP rule: the new pattern
 * goes on from where the playing one was. The switch is at a step boundary, after this
 * boundary's step of the playing pattern has been taken, so the step that starts is the one
 * after it: per pattern, the playing pattern's step (each track's, 0x42c5b984) + 1; per
 * track, its master counter (0x42c5b91c, already advanced: 0 after a wrap is its length).
 * Wrapped by the new pattern's length (stock: 1 or less is no wrap, INF). Each track's own
 * start comes after (jmp_wrap_tracks). The cue is taken: nothing stays armed */
int jmp_position(void)
{
    u32 p = SEQ_PATTERN;
    if (!p || !jmp_from || p == jmp_from || SEQ_PREVIOUS != jmp_from)
        return -1;
    jmp_armed = 0;
    jmp_to = p;
    const u8 *pat = (const u8 *)p, *old = (const u8 *)jmp_from;
    u32 next;
    if (old[PAT_MODE] == 0) {
        next = (u32)TRACK_CUR[0] + 1u;
    } else {
        next = SEQ_COUNTER;
        s16 olen = *(const s16 *)(old + PAT_LENGTH);
        if (next == 0 && olen > 1)
            next = (u32)olen;
    }
    s16 len = *(const s16 *)(pat + PAT_LENGTH);
    if (len > 1)
        next %= (u32)len;
    jmp_fix = 1;
    jmp_last = next;
    jmp_count++;
    return (int)next;
}

/* after stock's per-track positions (jmp_tracks): each track goes on from its own step in the
 * playing pattern, the step after it, wrapped by its length in the new one (the pattern's,
 * per pattern; the track's, per track) */
void jmp_wrap_tracks(void)
{
    const u8 *pat = (const u8 *)SEQ_PATTERN;
    if (!pat)
        return;
    int per_track = pat[PAT_MODE] != 0;
    for (int t = 0; t < 16; t++) {
        s16 len = per_track ? *(const s16 *)(pat + TRK_STRIDE * t + TRK_LENGTH)
                            : *(const s16 *)(pat + PAT_LENGTH);
        u32 next = (u32)(u8)(TRACK_CUR[t] + 1u);
        if (len >= 1)
            next %= (u32)(u16)len;
        TRACK_NEXT[t] = (u16)next;
    }
}
