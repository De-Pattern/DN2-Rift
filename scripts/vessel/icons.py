"""VESSEL's pages as the unit draws them: RIFT's LINE glyphs (smp_page.c line_glyph, ported) for the core page, and
new glyphs for STRIKE and COLOUR, each 17 x 12 pixels, drawn from the knob's value 0..127."""
import math
from PIL import Image, ImageDraw, ImageFont

def sin256(x):  # the C table: 256 to a turn, amplitude 127
    return int(round(127 * math.sin(2 * math.pi * (x % 256) / 256)))
def cos256(x): return sin256(x + 64)

class G:
    def __init__(s, w=17, h=13): s.px = set(); s.w, s.h = w, h
    def sp(s, x, r):
        if 0 <= x < s.w and 0 <= r < s.h: s.px.add((x, r))
    def shl(s, x0, x1, r, dot=0):
        for x in range(x0, x1 + 1):
            if not dot or (x - x0) % dot == 0: s.sp(x, r)
    def svl(s, x, r0, r1, dot=0):
        for r in range(r0, r1 + 1):
            if not dot or (r - r0) % dot == 0: s.sp(x, r)
    def sline(s, x0, r0, x1, r1):
        n = max(abs(x1 - x0), abs(r1 - r0), 1)
        for i in range(n + 1):
            s.sp(round(x0 + (x1 - x0) * i / n), round(r0 + (r1 - r0) * i / n))
    def curve(s, ys):
        p = None
        for i, y in enumerate(ys):
            if p: s.sline(p[0], p[1], i, y)
            p = (i, y)

# --- RIFT's existing glyphs (ported as they are) ---
NOISE = [0, 3, -2, 4, -1, 3, -4, 2, 1, -3, 4, -2, 0, 3, -1, -4, 2]
STRC = [[1, 3, 6, 8, 10, 13, 15], [1, 3, 4, 7, 9, 12, 15], [1, 2, 4, 6, 9, 12, 15], [1, 2, 4, 6, 8, 11, 15],
        [1, 2, 4, 6, 8, 11, 15], [1, 2, 4, 6, 8, 11, 15], [1, 2, 4, 6, 9, 11, 15], [1, 2, 4, 6, 9, 12, 15],
        [1, 2, 4, 8, 11, 13, 15]]
def g_tune(g, v, x=0, r=0):
    off = (((v - 64) * 48 // 128) % 4 + 4) % 4
    g.shl(0, 16, 10)
    for k in range(-1, 6):
        tx = 1 + 4 * k - off
        if 0 <= tx <= 16: g.svl(tx, 7 if k & 1 else 5, 9)
    g.sp(8, 1); g.shl(7, 9, 2); g.sp(8, 3)
def g_lev(g, v):
    n = (v * 5 + 63) // 127
    for k in range(5):
        bx, top = 1 + 3 * k, 10 - 2 * k - 2
        if k < n: g.svl(bx, top, 10); g.svl(bx + 1, top, 10)
        else: g.svl(bx, top, 10, 2)
def g_decay(g, v):
    tau16 = 16 + v * 224 // 127; a = 8 << 8; f = 256 - 4096 // tau16; ys = []
    for i in range(17):
        ys.append(10 - ((a + 128) >> 8)); a = a * f >> 8
    g.curve(ys); g.shl(0, 16, 11, 2)
def g_damp(g, v): g_decay(g, 127 - v)
def g_pos(g, v):
    g.svl(0, 4, 9); g.svl(16, 4, 9); g.shl(0, 16, 7)
    p = 1 + v * 14 // 127; g.sp(p, 3); g.shl(p - 1, p + 1, 2); g.shl(p - 2, p + 2, 1)
def g_rays(g, v):
    cx, cr, n, L = 8, 5, 3 + v * 5 // 127, 1 + v * 2 // 127
    for d in ((-1, 0), (1, 0), (0, -1), (0, 1)): g.sp(cx + d[0], cr + d[1])
    for k in range(n):
        a = k * 256 // n - 64
        g.sline(cx + 3 * cos256(a) // 127, cr + 3 * sin256(a) // 127, cx + (3 + L) * cos256(a) // 127, cr + (3 + L) * sin256(a) // 127)
def g_noise(g, v): g.curve([5 + NOISE[i] * (1 + v * 4 // 127) // 4 for i in range(17)])
def g_strc(g, v):
    t = STRC[(v * 8 + 63) // 127]; g.shl(0, 16, 11, 2)
    for k in range(7): g.svl(t[k], 2 + k, 10)

# --- new for VESSEL (to port to smp_page.c as LG_HAMR .. LG_SATR) ---
def g_hamr(g, v):            # a string, a hammer over it: higher and heavier with HAMR, sparks on contact
    g.shl(0, 16, 10)
    if v == 0: return
    lift = 1 + v * 5 // 127; hx = 8; hr = 9 - lift
    g.svl(hx, hr - 4 if hr - 4 > 0 else 0, hr)              # the shank
    w = 1 + v * 2 // 127
    g.shl(hx - w, hx + w, hr); g.shl(hx - w, hx + w, hr + 1 if lift > 1 else hr)   # the head
    if v > 90: g.sp(hx - 4, 9); g.sp(hx + 4, 9); g.sp(hx - 5, 8); g.sp(hx + 5, 8)
def g_felt(g, v):            # a hammer head wrapped in felt: fuzz around it grows with FELT
    g.shl(4, 12, 4); g.shl(4, 12, 8); g.svl(4, 4, 8); g.svl(12, 4, 8); g.svl(8, 0, 3)
    fz = [(3, 3), (13, 5), (2, 7), (14, 9), (5, 9), (11, 3), (3, 9), (13, 3), (7, 10), (10, 9), (1, 5), (15, 7),
          (6, 10), (2, 4), (14, 4), (9, 10)]
    for k in range(v * 16 // 127): g.sp(*fz[k])
    g.shl(0, 16, 12, 2)
def g_atck(g, v):            # the sampled piano attack: a dense burst, then the ring; taller with ATCK
    a = v * 9 // 127
    for i in range(17):
        env = a * math.exp(-i / 3.0) + 1.5 * math.exp(-i / 14)
        h = round(env * (1 if i % 2 == 0 else -1) * (0.6 + 0.4 * ((i * 7) % 5) / 4))
        g.svl(i, 6 - max(h, 0), 6 - min(h, 0))
def g_stif(g, v):            # partials: evenly spaced at 0, stretched apart (wider up high) with STIF
    B = v / 127 * 0.06
    for n in range(1, 9):
        xx = 1 + 2 * n * math.sqrt(1 + B * n * n) / math.sqrt(1 + B)
        if xx > 16: break
        g.svl(round(xx), 2 + n, 10)
    g.shl(0, 16, 11, 2)
def g_unis(g, v):            # two strings: one wave at 0, two drifting apart, beating, with UNIS
    d = v / 127 * 0.5
    for i in range(17):
        g.sp(i, 5 + round(3 * math.sin(i / 16 * 2 * math.pi * 2)))
        if v: g.sp(i, 6 + round(3 * math.sin(i / 16 * 2 * math.pi * (2 + d))))
def g_snap(g, v):            # the amplitude envelope: a long ring at 0, a sharp snap at 127
    tau = 30 * (1 - v / 127) + 0.8
    g.curve([10 - round(9 * math.exp(-i / tau)) for i in range(17)]); g.svl(0, 1, 10); g.shl(0, 16, 11, 2)
def g_drop(g, v):            # the pitch drop: a flat line falling further with DROP
    depth = v * 9 / 127
    g.curve([1 + round(depth * (1 - math.exp(-i / 3.5))) for i in range(17)]); g.svl(16, 11, 11)
    g.sp(15, 10); g.sp(16, 10); g.sp(14, 11)
def g_dtim(g, v):            # the drop's time: the same fall, slower with DTIM
    tau = 0.8 + v / 127 * 9
    g.curve([1 + round(8 * (1 - math.exp(-i / tau))) for i in range(17)]); g.shl(0, 16, 11, 2)
def g_pd(g, v):              # phase distortion: a cosine bent into CZ's saw as PD goes up
    d = 0.5 - 0.47 * v / 127
    ys = []
    for i in range(17):
        ph = (i / 16 * 1.5) % 1.0
        w = 0.5 * ph / d if ph < d else 0.5 + 0.5 * (ph - d) / (1 - d)
        ys.append(5 + round(4 * math.cos(2 * math.pi * w)))
    g.curve(ys)
def g_shpe(g, v):            # the warp's shape: CZ saw at 0, CZ resonant (a fast wave under a falling ramp) at 127
    m = v / 127; ys = []
    for i in range(17):
        ph = (i / 16 * 1.5) % 1.0
        saw = math.cos(2 * math.pi * (0.5 * ph / 0.15 if ph < 0.15 else 0.5 + 0.5 * (ph - 0.15) / 0.85))
        reso = (1 - ph) * math.cos(2 * math.pi * ph * 4)
        ys.append(5 - round(4 * ((1 - m) * saw + m * reso)))
    g.curve(ys)
def g_pddc(g, v):            # the warp's fade: a sharp, bent wave for as long as PDDC says, then a pure sine
    L = 2 + v * 13 // 127; ys = []
    for i in range(17):
        ph = (i / 6) % 1.0
        if i < L:
            d = 0.08; w = 0.5 * ph / d if ph < d else 0.5 + 0.5 * (ph - d) / (1 - d)
        else:
            w = ph
        ys.append(5 - round(4 * math.cos(2 * math.pi * w)))
    g.curve(ys)
    g.svl(L, 11, 12)
def g_satr(g, v):            # the transfer curve: a straight line, bowing one way only (even harmonics) with SATR
    k = 1.6 * v / 127; ys = []
    for i in range(17):
        x = (i - 8) / 8
        ys.append(6 - round(5 * (x + k * x * x / (1 + 0.5 * k * abs(x))) / (1 + 0.6 * k)) + round(2 * k * 0.4))
    g.curve(ys)
    g.shl(0, 16, 12, 4)


HAND = ["...#.#.#.#.......",
        "...#.#.#.#.......",
        "...#.#.#.#.......",
        "...#.#.#.#..#....",
        "...#######.#.....",
        "...#.....##......",
        "...#.....#.......",
        "....#...#........",
        ".....###........."]
def g_hand(g, v):            # DAMP (owner 2026-12-02: "a wet hand that dries"): at 0 the hand drips (a long, wet
    for r, row in enumerate(HAND):   # ring); turned up it dries, the drops gone (a dry hand on the string: a short ring)
        for x, ch in enumerate(row):
            if ch == "#": g.sp(x, r)
    drops = [(4, 10), (8, 11), (6, 12), (2, 9), (10, 10), (12, 12), (1, 12), (13, 9), (9, 12)]
    n = (127 - v) * len(drops) // 127
    for k in range(n): g.sp(*drops[k])
def g_hit(g, v):             # HIT (owner 2026-12-02: a new one, HAMR has the hammer): a strike on a surface, the
    g.shl(0, 16, 9)                  # impact: ripples spreading wider and a splash leaping higher as HIT goes up
    g.sp(8, 8)
    n = v * 3 // 127
    for k in range(1, n + 1):
        w = 2 + 2 * k
        g.sp(8 - w, 10); g.sp(8 + w, 10); g.sp(8 - w + 1, 11); g.sp(8 + w - 1, 11)
    h = v * 7 // 127
    for k in range(1, h + 1, 2):
        g.sp(8, 8 - k)
        if k > 2: g.sp(8 - k // 2, 8 - k + 1); g.sp(8 + k // 2, 8 - k + 1)

PAGES = [
    ("RESONATOR", [("TUNE", g_tune), ("STRC", g_strc), ("BRIT", g_rays), ("DAMP", g_hand),
                   ("POS", g_pos), ("EXCT", g_noise), ("HIT", g_hit), ("LEV", g_lev)]),
    ("STRIKE", [("HAMR", g_hamr), ("FELT", g_felt), ("ATCK", g_atck), ("STIF", g_stif),
                ("UNIS", g_unis), ("SNAP", g_snap), ("DROP", g_drop), ("DTIM", g_dtim)]),
    ("COLOUR", [("PD", g_pd), ("SHPE", g_shpe), ("PDDC", g_pddc), ("SATR", g_satr),
                ("-", None), ("-", None), ("-", None), ("-", None)]),
]
FONT = ImageFont.load_default()

def page_img(title, ctrls, v, S=6):
    W, H = 128, 64
    im = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(im)
    def px(x, y):
        d.rectangle([x * S, y * S, x * S + S - 1, y * S + S - 1], fill=255)
    for k, (name, fn) in enumerate(ctrls):
        cx, cy = 4 + 32 * (k % 4), 10 + 27 * (k // 4)
        if fn:
            g = G(); fn(g, v)
            for (x, r) in g.px:          # drawn at the stock size: 1.5 x up (as the unit scales LINE glyphs)
                for dx in range(2):
                    for dy in range(2):
                        X, Y = cx + round(x * 1.4) + dx * (1 if x * 1.4 % 1 > 0.3 else 0), cy + round(r * 1.4) + dy * (1 if r * 1.4 % 1 > 0.3 else 0)
                        px(X, Y)
        d.text((cx * S + 10, (cy + 19) * S), name, fill=255, font=ImageFont.truetype("DejaVuSansMono-Bold.ttf", 4 * S) if True else FONT)
    d.rectangle([0, 0, W * S, 8 * S], fill=255)
    d.text((2 * S, 0), f"A01 VESSEL  {title}   ({v})", fill=0, font=ImageFont.truetype("DejaVuSansMono-Bold.ttf", 6 * S))
    return im

import sys
rows = []
for title, ctrls in PAGES:
    row = [page_img(title, ctrls, v) for v in (0, 64, 127)]
    rows.append(row)
w, h = rows[0][0].size; gap = 12
sheet = Image.new("L", (3 * w + 2 * gap, 3 * h + 2 * gap), 80)
for j, row in enumerate(rows):
    for i, im in enumerate(row):
        sheet.paste(im, (i * (w + gap), j * (h + gap)))
sheet = sheet.resize((sheet.width // 2, sheet.height // 2), Image.NEAREST)
sheet.save(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/out-silt/vessel_pages_icons.png")
print("ok", sheet.size)
