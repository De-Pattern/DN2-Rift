/* v0.640, ROUTE AUDIO TO (owner, 2026-11-24/25): a track's audio sent through other tracks.
 *
 * SETUP (FUNC + FLTR), TRACK: ROUTE AUDIO TO... opens TRACK LAYERING's own screen (its view class,
 * TrackRelationsMenuView, made by its own menu action) in route mode: this file draws it, takes its
 * [TRIG] keys and lights them. Hold a track's [TRIG] and press the [TRIG]s of the tracks it should
 * feed; pressed again, a route goes. A track feeds at most RL_MAX_OUT others (the owner: "like a
 * real Monomachine, one track can only realistically be routed to 5 other instruments"); a route
 * that would bring a track's audio back to itself is refused (LOOP), and one the screen cannot
 * draw (route_layout.h: FULL). RIFT v0.44: only a target playing an FX machine (CONTACT, CHORUS) does
 * anything: the DSP (dnfw.route.program, docs/routing.md) adds each routed source's block to that FX
 * voice's source (before its GAIN) and zeroes the source's own lanes at stock's routing, once the FX
 * voice has run; a route to any other track is kept and drawn but changes nothing, and the screen says
 * NO FX for a second when one is made (the v0.44 release review's R-B1). The record's order and stop
 * count (words 9..13) are the fork's and unread by RIFT's DSP; ro_busy, ro_stops and the pattern
 * follow's words are the fork's too (its per-pattern routes were not ported).
 *
 * The routes are the project's: kept in its tuning record (tune.c, bytes 256..289) and sent to the
 * DSP as a record of RO_WORDS words at the pool's +0xF40 (link.c smp_tdm: when they change, and
 * every half second): magic | generation, the 16 target masks two to a word, the order (a byte a
 * track, four to a word), the sum. The DSP uses a record only when it checks out.
 *
 * The screen (route_layout.h): v0.642, a title bar as stock's pages have (TRACK ROUTING; a [TRIG] held,
 * ROUTE n TO and its targets); the sixteen boxes as TRACK LAYERING draws them, 9 rows tall (the held
 * track's filled); the routes as buses, dotted, the held track's solid. */
#include "wr_gen.h"

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#define D __attribute__((section(".data")))
#define RL_STATIC static __attribute__((section(".data")))

#define SET_PIXEL ((void (*)(void *, int, int, int))0x40113B90u)
#define RL_PUT(ctx, x, y) SET_PIXEL((ctx), (x), (y), 1)
#include "route_layout.h"

#define NOW (*(volatile u32 *)0x4058E8D4u)              /* the UI's clock (1,500 a second) */

/* stock: TRACK LAYERING's view and its menu item (0x400b9bf0 makes and shows the view) */
#define LAYER_OPEN ((void (*)(void *))0x400B9BF0u)      /* its action: (the item's functor storage) */
#define LAYER_CTOR ((void (*)(void *))0x4010F99Eu)
#define LAYER_KEY ((int (*)(void *, void *))0x401101FCu)
#define LAYER_DRAW ((int (*)(void *, void *))0x4010FB0Au)
#define LAYER_LEDS ((void (*)(void *, u32, u32))0x4011003Au)
#define VIEW_DIRTY ((void (*)(void *))0x4011C7BAu)
#define VIEW_PAGES 368                                  /* the view's page count (2: TRIGGER, CHOKES) */
#define CLEAR ((void (*)(void *, int, int))0x40114D94u)
#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011545Cu)
#define BOX ((void (*)(void *, int, int, int, int, const void *, int, int))0x4010F7BCu)
#define FILL ((void (*)(void *, int, int, int, int, int))0x40114954u)   /* -1 inverts */
#define BOX_FONT 0x44507EE0u
#define MSG_FONT 0x44507EF8u
#define LEDS ((u32 (*)(void))0x4018AABCu)
#define LED ((void (*)(u32, u32, u32, u32))0x4002C318u)  /* (leds, 26 + track, 2, colour) */
#define LED_ACTIVE 17
#define LED_ON 65
#define LED_DIM 42
#define LED_OFF 1
/* the menu: an item is made from four std::function (name, action, its right-hand text, unused) */
/* The firmware returns in d0 only; this GCC reads a pointer result from a0, so its
   routines are declared as returning u32 and the value cast. */
#define NEW(n) ((void *)((u32 (*)(u32))0x40120264u)(n))
#define FN_DTOR ((void (*)(void *))0x40188086u)
#define ITEM_CTOR ((void (*)(void *, void *, void *, void *, void *, u32, u32))0x401170D8u)
#define NAME_MGR 0x400B5E9Au                            /* TRACK LAYERING's: an empty lambda's */
#define OPEN_MGR 0x400B5EECu                            /* its action's: a lambda holding the menu */
#define DOTS_MGR 0x400B5F48u                            /* its "..." */
#define DOTS_FN 0x400B5B0Au
#define SECTION_TRACK 2

typedef struct { void *p, *p2; u32 mgr, fn; } fn_t;
_Static_assert(sizeof(rl_t) % 4 == 0, "rl_t copied a word at a time");  /* libstdc++'s std::function, 16 bytes */

extern void ro_name_fn(void);                          /* route_hooks.S: the item's name */
extern void tn_touch(void);                            /* tune.c: the project's record is to be written */

/* -- the routes ------------------------------------------------------------------------------ */

u16 ro_mask[RL_N] D = {0};
u32 ro_words[2][RO_WORDS] D = {{0}};
volatile u32 ro_cur D = 0;
volatile u32 ro_gen D = 0;                              /* records built (link.c sends the newest) */
u32 ro_refused D = 0, ro_toggles D = 0, ro_solves D = 0;

u32 ro_stops D = 0;                                     /* v0.642: hard stops (STOP twice), in the record */

u32 ro_targets(int t) { return t >= 0 && t < RL_N ? ro_mask[t] : 0; }

static int bits(u32 m) { int n = 0; for (; m; m &= m - 1) n++; return n; }

/* does TO reach FROM's audio... : is there a path FROM -> .. -> TO */
static int reaches(const u16 *m, int from, int to)
{
    u32 seen = 1u << from, front = seen;
    while (front) {
        u32 next = 0;
        for (int t = 0; t < RL_N; t++)
            if (front >> t & 1)
                next |= m[t];
        next &= ~seen;
        if (next >> to & 1)
            return 1;
        seen |= next;
        front = next;
    }
    return 0;
}

/* the record, into the half link.c does not read, then flipped. v0.643: the order as before (the lowest
 * track whose sources are all placed, each time), counted rather than searched (each track's unplaced
 * sources), so it costs about 800 steps: it now also runs in the audio interrupt at a pattern change */
static void build(void)
{
    u8 order[RL_N], need[RL_N];
    u32 done = 0;
    for (int t = 0; t < RL_N; t++)
        need[t] = 0;
    for (int s = 0; s < RL_N; s++)
        for (int t = 0; t < RL_N; t++)
            if (s != t && ro_mask[s] >> t & 1)
                need[t]++;
    for (int n = 0; n < RL_N; n++) {           /* every source before its targets */
        int pick = -1;
        for (int t = 0; t < RL_N && pick < 0; t++)
            if (!(done >> t & 1) && !need[t])
                pick = t;
        for (int t = 0; t < RL_N && pick < 0; t++)   /* (a loop: never, ro_toggle refuses them) */
            if (!(done >> t & 1))
                pick = t;
        order[n] = (u8)pick;
        done |= 1u << pick;
        for (int t = 0; t < RL_N; t++)
            if (t != pick && ro_mask[pick] >> t & 1 && need[t])
                need[t]--;
    }
    u32 *w = ro_words[ro_cur ^ 1u];
    w[0] = (u32)RO_MAGIC << 16 | ((ro_gen + 1u) & 0xFFFFu);
    for (int k = 1; k < RO_WORDS; k++)
        w[k] = 0;
    for (int t = 0; t < RL_N; t++)
        w[1 + t / 2] |= (u32)ro_mask[t] << (16 * (t & 1));
    for (int i = 0; i < RL_N; i++)
        w[9 + i / 4] |= (u32)order[i] << (8 * (i & 3));
    w[RO_STOP] = ro_stops;                     /* v0.642: the DSP forgets every effect when it changes */
    u32 sum = 0;
    for (int k = 0; k < RO_WORDS - 1; k++)
        sum += w[k];
    w[RO_WORDS - 1] = sum;
    ro_cur ^= 1u;
    ro_gen++;
}

/* M as a track could have made it, into K: each route kept that the screen would have taken */
static void valid(const u16 *m, u16 *k)
{
    for (int s = 0; s < RL_N; s++)
        k[s] = 0;
    for (int s = 0; s < RL_N; s++)
        for (int t = 0; t < RL_N; t++)
            if (m && m[s] >> t & 1 && t != s && bits(k[s]) < RL_MAX_OUT && !reaches(k, t, s))
                k[s] |= (u16)(1u << t);
}

/* v0.643: the UI's writers and the audio interrupt's pattern change (ro_follow) never build at once: the
 * UI holds ro_busy while it changes the routes, and the interrupt waits for the next period */
volatile int ro_busy D = 0;

/* the routes now (tune.c: reset, a project's older record), checked */
void ro_load(const u16 *m)
{
    u16 k[RL_N];
    valid(m, k);
    ro_busy = 1;
    for (int s = 0; s < RL_N; s++)
        ro_mask[s] = k[s];
    build();
    ro_busy = 0;
}

/* (RIFT v0.44: the routes are the project's, one set, as the fork's v0.640..v0.642 had them; its v0.643
 * per-pattern routes and their undo hooks are not ported) */
static int planned D = 0;                       /* the screen's plan is of ro_mask now */

int ro_none(void)
{
    for (int s = 0; s < RL_N; s++)
        if (ro_mask[s])
            return 0;
    return 1;
}

/* -- the screen ------------------------------------------------------------------------------ */

void *ro_view D = 0;                                    /* the TRACK LAYERING view in route mode */
static int pending D = 0;
int ro_held D = -1;                                     /* the [TRIG] held, or -1 */
static rl_t plan D;
static rl_t cand D;
static const char *msg D = 0;
u32 ro_noted D = 0;                             /* RIFT v0.44: routes made to a track with no FX machine (NO FX said) */
static const char *note D = 0;                  /* ... what toggle_ has to say of a route it made */
#define RO_KIT (*(volatile u32 *)0x800052A0u)
static int is_fx(int t)                         /* track T plays an FX machine (CONTACT, CHORUS) */
{
    u32 kit = RO_KIT;
    if (!kit || t < 0 || t >= RL_N)
        return 0;
    signed char m = *(volatile signed char *)(kit + 52u + 1163u * (u32)t + 0xDEu);
    return m == RO_FX_A || m == RO_FX_B;
}
static u32 msg_at D = 0;

static void replan(void)
{
    for (int t = 0; t < RL_N; t++)
        plan.mask[t] = ro_mask[t];
    rl_solve(&plan);
    ro_solves++;
    planned = 1;
}

/* S -> T added or taken away. -> 0, or why not ("MAX 5", "LOOP", "FULL") */
static const char *toggle_(int s, int t)
{
    if (s < 0 || s >= RL_N || t < 0 || t >= RL_N || s == t)
        return 0;
    ro_toggles++;
    if (ro_mask[s] >> t & 1) {
        ro_mask[s] &= (u16)~(1u << t);
    } else {
        if (bits(ro_mask[s]) >= RL_MAX_OUT)
            return "MAX 5";
        if (reaches(ro_mask, t, s))
            return "LOOP";
        for (int u = 0; u < RL_N; u++)
            cand.mask[u] = ro_mask[u];
        cand.mask[s] |= (u16)(1u << t);
        rl_solve(&cand);
        ro_solves++;
        if (!cand.fits)
            return "FULL";
        ro_mask[s] |= (u16)(1u << t);
        {                                       /* plan = cand (no memcpy here) */
            u32 *d = (u32 *)&plan;
            const u32 *q = (const u32 *)&cand;
            for (u32 i = 0; i < sizeof plan / 4u; i++)
                d[i] = q[i];
        }
        planned = 1;
        build();
        tn_touch();
        if (!is_fx(t)) {                        /* RIFT v0.44 (R-B1): kept, but it does nothing: say so */
            note = "NO FX";
            ro_noted++;
        }
        return 0;
    }
    build();
    tn_touch();
    replan();
    return 0;
}

static const char *toggle(int s, int t)
{
    ro_busy = 1;
    const char *why = toggle_(s, t);
    ro_busy = 0;
    return why;
}

/* the item's action (its functor's invoker): TRACK LAYERING's own, the view it makes in route mode */
static void said_seen(void);                    /* (below, with the title) */
void ro_open(void *anydata)
{
    pending = 1;
    ro_held = -1;
    msg = 0;
    said_seen();                                /* v0.643: the bar's message from before is not ours */
    LAYER_OPEN(anydata);
    pending = 0;
}

static int addr_ok(u32 a) { return a >= 0x44000000u && a < 0x48000000u && !(a & 1u); }

static int screen_holds(const void *view)        /* v0.643: VIEW is in the screen's list (alive, up) */
{
    extern void *wr_screen_obj;
    u32 s = (u32)wr_screen_obj;
    if (!addr_ok(s) || !view)
        return 0;
    u32 node = *(volatile u32 *)(s + 28);
    for (int n = 0; n < 32 && addr_ok(node) && node != s + 20; n++) {
        if (*(volatile u32 *)(node + 8) == (u32)view)
            return 1;
        node = *(volatile u32 *)node;
    }
    return 0;
}


/* (RIFT v0.44: the fork's FX-page shortcuts and STOP twice are not ported: RIFT has no FX page; its
 * FX machines are tracks) */

/* TRACK LAYERING's constructor (its one call, 0x400b9c36): the view made for us is ours */
void ro_ctor(void *view)
{
    LAYER_CTOR(view);
    if (pending) {
        ro_view = view;
        *(int *)((char *)view + VIEW_PAGES) = 1;        /* one page: no CHOKES */
        planned = 0;
    } else if (ro_view == view) {
        ro_view = 0;                                    /* a plain TRACK LAYERING where ours was */
    }
}

static void box_draw(void *c, int t)
{
    static const char none[1] = {0};
    static const char *const empty = none;     /* a std::string: BOX reads it only for state 0 */
    int x0 = RL_BOX_X(t & 7), y0 = t >= 8 ? RL_ROW1_Y : RL_ROW0_Y;
    TEXT(c, BOX_FONT, x0 + 6, y0 + 2, 2, "%d", t + 1);     /* v0.642: 9 rows tall, the digit centred in it */
    BOX(c, x0, y0, 12, RL_BOX_H, &empty, t == ro_held ? 1 : 4, 1);   /* 1 filled (inverted), 4 its outline */
}

/* v0.642 (owner, 2026-11-25: "an indicator at the top that just says Track Routing. When you hold them,
 * it's like Route to ... it shows them"): the title bar, as stock's own pages draw theirs (TRACK
 * LAYERING's: MSG_FONT at 64, 58, centred, then y 57..63 inverted): TRACK ROUTING; a [TRIG] held,
 * ROUTE n TO and the tracks it feeds, lowest first */
static char *put_num(char *p, int n)
{
    if (n >= 10)
        *p++ = (char)('0' + n / 10);
    *p++ = (char)('0' + n % 10);
    return p;
}

/* v0.643 (owner, 2026-11-26: "holding down ptn brings up A??, no message menus for pattern clear etc"):
 * this screen is drawn whole, over stock's title bar, so a pattern's CLEAR, COPY or PASTE said nothing here.
 * Stock's title bar keeps its message in one object (its pointer at 0x446478c8; 0x4005628c SAY puts the
 * text in its std::string at +72 and a countdown at +76, 120 UI ticks, ticked down by 0x40055b7e; +69 set:
 * no messages). A message said while this screen is up (a new text, or its countdown started again) is
 * this bar's until its countdown ends (two seconds at most), as on stock's pages; one said before it opened
 * (a page's name: MASTER FX) is not. Nothing draws this screen again when stock says something (PTN held,
 * the PTN view has the keys), so the UI loop watches the bar's object and asks (ro_watch) */
#define TITLE_OBJ (*(u8 *volatile *)0x446478C8u)
u32 ro_said D = 0;                              /* titles that were stock's message (the gate's check) */
static char said_text[33] D;                     /* what the bar said when last looked at */
static int said_left D = 0, said_on D = 0;
static u32 said_at D = 0;

static const u8 *title_obj(void)
{
    const u8 *o = TITLE_OBJ;
    return (u32)o < 0x44000000u || (u32)o >= 0x48000000u || ((u32)o & 1u) ? 0 : o;
}

static const char *title_text(const u8 *o)
{
    const char *t = o ? *(const char *const *)(o + 72) : 0;
    return (u32)t < 0x40000000u || (u32)t >= 0x48000000u ? 0 : t;
}

static int said_new(const char *t)             /* T differs from what was last seen (and is kept as it) */
{
    int k = 0, diff = 0;
    for (; k < 32 && t && t[k]; k++) {
        diff |= said_text[k] != t[k];
        said_text[k] = t[k];
    }
    diff |= said_text[k] != 0;
    said_text[k] = 0;
    return diff;
}

static void said_seen(void)                     /* the screen opens: what the bar says now is old */
{
    const u8 *o = title_obj();
    said_new(title_text(o));
    said_left = o ? *(const int *)(o + 76) : 0;
    said_on = 0;
}

static const char *said(void)
{
    const u8 *o = title_obj();
    if (!o)
        return 0;
    const char *t = title_text(o);
    int left = *(const int *)(o + 76);
    int fresh = said_new(t);                    /* a new text, or the countdown started again */
    if (left > 0 && (fresh || left > said_left)) {
        said_on = 1;
        said_at = NOW;
    }
    said_left = left;
    if (said_on && (left <= 0 || o[69] || NOW - said_at >= 3000u || !t || !t[0]))
        said_on = 0;
    return said_on ? said_text : 0;
}

/* the UI loop (tune.c tn_poll), every pass: TRACK ROUTING up, and the bar's object said something new (or
 * its message ended): the screen drawn again.
 * v0.644 (owner, 2026-11-27: "Track routing visual doesn't update for each pattern ... the visual doesn't seem
 * to update for each one if it is changing"): the playing pattern's routes were taken up (ro_follow, in the
 * audio interrupt) and sent to the DSP, but nothing asked this screen to draw again: left open across a
 * pattern change it went on showing the last pattern's routes, its [TRIG] lights too, until a key was
 * pressed. Now a new pattern (ro_pat_cur) re-plans and redraws it at once, and a new record (ro_gen: a
 * route changed from anywhere) redraws it */
static u32 watch_sig D = 0;
static int watch_left D = 0;
static u32 watch_gen D = 0;
static int watch_pat D = -2;
u32 ro_pat_redraws D = 0;                       /* v0.644: redraws asked for a pattern change (the gate's check) */
void ro_watch(void)
{
    if (!ro_view || !screen_holds(ro_view)) {
        watch_left = 0;
        watch_pat = -2;                         /* (opened again: drawn by its own open, nothing to ask) */
        return;
    }
    int pat = 0;                                /* (RIFT: one set of routes, the project's) */
    u32 gen = ro_gen;
    if (watch_pat == -2) {                      /* just opened: what it shows now is what it drew */
        watch_pat = pat;
        watch_gen = gen;
    } else if (pat != watch_pat || gen != watch_gen) {
        if (pat != watch_pat) {
            planned = 0;                        /* the routes are another pattern's: re-planned at the draw */
            ro_pat_redraws++;
        }
        watch_pat = pat;
        watch_gen = gen;
        VIEW_DIRTY(ro_view);
    }
    const u8 *o = title_obj();
    if (!o)
        return;
    const char *t = title_text(o);
    int left = *(const int *)(o + 76);
    u32 sig = (u32)t ^ (left > 0 ? 0x80000000u : 0u);
    for (int k = 0; t && k < 32 && t[k]; k++)
        sig = sig * 31u + (u8)t[k];
    if (sig != watch_sig || left > watch_left || (said_on && left <= 0))
        VIEW_DIRTY(ro_view);
    watch_sig = sig;
    watch_left = left;
}

static void title(void *c)
{
    static char line[40] D;
    char *p = line;
    const char *m = said();
    if (m) {
        for (int k = 0; k < 32 && m[k]; k++)
            *p++ = m[k] >= 0x20 && m[k] < 0x7F ? m[k] : ' ';
        ro_said++;
    } else if (ro_held < 0 || ro_held >= RL_N) {
        const char *t = "TRACK ROUTING";
        while (*t)
            *p++ = *t++;
    } else {
        const char *t = "ROUTE ";
        while (*t)
            *p++ = *t++;
        p = put_num(p, ro_held + 1);
        *p++ = ' ';
        *p++ = 'T';
        *p++ = 'O';
        for (int u = 0; u < RL_N; u++)
            if (ro_mask[ro_held] >> u & 1) {
                *p++ = ' ';
                p = put_num(p, u + 1);
            }
    }
    *p = 0;
    TEXT(c, MSG_FONT, 64, 58, 2, "%s", line);
    FILL(c, 0, RL_TITLE_Y, 127, 63, -1);
}

int ro_draw(void *view, void *c)
{
    if (view != ro_view)
        return LAYER_DRAW(view, c);
    if (!planned)
        replan();
    CLEAR(c, 0, 1);
    title(c);
    for (int t = 0; t < RL_N; t++)
        box_draw(c, t);
    rl_draw(&plan, ro_held, c);
    if (msg && NOW - msg_at < 1500u) {                  /* a refusal, a second: over the middle */
        /* v0.642: between the rows as they are now (19 .. 35: the boxes 9 rows tall) */
        FILL(c, 33, 21, 94, 33, 0);
        for (int x = 34; x <= 93; x++) {
            SET_PIXEL(c, x, 21, 1);
            SET_PIXEL(c, x, 33, 1);
        }
        for (int y = 22; y <= 32; y++) {
            SET_PIXEL(c, 33, y, 1);
            SET_PIXEL(c, 94, y, 1);
        }
        TEXT(c, MSG_FONT, 64, 24, 2, "%s", msg);
    } else if (msg) {
        msg = 0;
    }
    return 1;
}

/* the keys: a [TRIG] pressed while another is held routes the held track to it; UP and DOWN
 * (stock's pages) do nothing; the rest are stock's (NO closes) */
#define EV_CODE(e) (*(const u32 *)((const char *)(e) + 12))
#define EV_FLAGS(e) (*(const u32 *)((const char *)(e) + 16))
int ro_key(void *view, void *ev)
{
    if (view != ro_view)
        return LAYER_KEY(view, ev);
    u32 code = EV_CODE(ev), fl = EV_FLAGS(ev);
    if (code >= 25 && code <= 40) {
        int t = (int)code - 25;
        if ((fl & 1) && !(fl & 8)) {                    /* pressed */
            if (ro_held < 0) {
                ro_held = t;
            } else if (t != ro_held) {
                note = 0;
                const char *why = toggle(ro_held, t);
                if (why) {
                    msg = why;
                    msg_at = NOW;
                    ro_refused++;
                } else if (note) {              /* RIFT v0.44: a route made that changes nothing (NO FX) */
                    msg = note;
                    msg_at = NOW;
                }
            }
        } else if (!(fl & 1) && t == ro_held) {
            ro_held = -1;
        }
        VIEW_DIRTY(view);
        return 1;
    }
    if (code == 11 || code == 14)
        return 1;
    return LAYER_KEY(view, ev);
}

/* the [TRIG] lights: held, its targets; nothing held, the tracks that feed others dim */
void ro_leds(void *view, u32 a, u32 b)
{
    LAYER_LEDS(view, a, b);
    if (view != ro_view)
        return;
    u32 leds = LEDS();
    for (int t = 0; t < RL_N; t++) {
        u32 col = LED_OFF;
        if (ro_held >= 0)
            col = t == ro_held ? LED_ACTIVE : ro_mask[ro_held] >> t & 1 ? LED_ON : LED_OFF;
        else if (ro_mask[t])
            col = LED_DIM;
        LED(leds, 26u + (u32)t, 2, col);
    }
}

void ro_leds_thunk(void *sub, u32 a, u32 b)             /* the +104 interface's entry */
{
    ro_leds((char *)sub - 104, a, b);
}

/* the SETUP menu's builder, before its first TRACK item (route_hooks.S ro_menu_first; v0.640 added it at
 * the end): ROUTE AUDIO TO..., the TRACK section's first item, made as TRACK LAYERING's is (its managers,
 * our name and action) */
void ro_menu_add(void *menu)
{
    fn_t f[4];
    for (int i = 0; i < 4; i++) {
        f[i].p = f[i].p2 = 0;
        f[i].mgr = f[i].fn = 0;
    }
    f[0].p = NEW(1);
    f[0].mgr = NAME_MGR;
    f[0].fn = (u32)ro_name_fn;
    void **cap = (void **)NEW(4);
    *cap = menu;
    f[1].p = cap;
    f[1].mgr = OPEN_MGR;
    f[1].fn = (u32)ro_open;
    f[2].p = NEW(1);
    f[2].mgr = DOTS_MGR;
    f[2].fn = DOTS_FN;
    void *item = NEW(0x54);
    ITEM_CTOR(item, &f[0], &f[1], &f[2], &f[3], SECTION_TRACK, 8);
    ((void (*)(void *, void *))(*(void ***)menu)[2])(menu, item);
    for (int i = 3; i >= 0; i--)
        FN_DTOR(&f[i]);
}
