"""VESSEL's pages at the unit's layout (smp_page.c fsc_page_body): stock's strip on the left (the pattern, SYN n,
the track's number, LEV's bar: lev_strip), the cells from column 20, 26 apart, 22 x 16 icons, labels under."""
import sys
from PIL import Image, ImageDraw, ImageFont
import icons as I
F35 = {}
FONT5 = {  # a 3 x 5 font for the strip and labels (the unit's smp_glyph is 3 x 5 too)
 'A':["###","#.#","###","#.#","#.#"],'B':["##.","#.#","##.","#.#","##."],'C':["###","#..","#..","#..","###"],
 'D':["##.","#.#","#.#","#.#","##."],'E':["###","#..","##.","#..","###"],'F':["###","#..","##.","#..","#.."],
 'G':["###","#..","#.#","#.#","###"],'H':["#.#","#.#","###","#.#","#.#"],'I':["###",".#.",".#.",".#.","###"],
 'K':["#.#","#.#","##.","#.#","#.#"],'L':["#..","#..","#..","#..","###"],'M':["#.#","###","###","#.#","#.#"],
 'N':["##.","#.#","#.#","#.#","#.#"],'O':["###","#.#","#.#","#.#","###"],'P':["###","#.#","###","#..","#.."],
 'R':["##.","#.#","##.","#.#","#.#"],'S':["###","#..","###","..#","###"],'T':["###",".#.",".#.",".#.",".#."],
 'U':["#.#","#.#","#.#","#.#","###"],'V':["#.#","#.#","#.#","#.#",".#."],'X':["#.#","#.#",".#.","#.#","#.#"],
 'Y':["#.#","#.#",".#.",".#.",".#."],'W':["#.#","#.#","###","###","#.#"],'Q':["###","#.#","#.#","###","..#"],
 '0':["###","#.#","#.#","#.#","###"],'1':[".#.","##.",".#.",".#.","###"],'2':["###","..#","###","#..","###"],
 '3':["###","..#","###","..#","###"],'4':["#.#","#.#","###","..#","..#"],'5':["###","#..","###","..#","###"],
 '6':["###","#..","###","#.#","###"],'7':["###","..#","..#","..#","..#"],'8':["###","#.#","###","#.#","###"],
 '9':["###","#.#","###","..#","###"],' ':["...","...","...","...","..."],'/':["..#","..#",".#.","#..","#.."],
 '-':["...","...","###","...","..."]}
def text(px, x, r, t, lit=1):
    for ch in t:
        g = FONT5.get(ch.upper(), FONT5[' '])
        for rr in range(5):
            for b in range(3):
                if g[rr][b] == '#': px[(x + b, r + rr)] = lit
        x += 4
LAB = [".#...####.#..#", ".#...#....#..#", ".#...###..#..#", ".#...#....#.#.", ".###.####..#.."]
def screen(page_i, title, ctrls, v, trk=1, level=100):
    px = {}
    # stock's strip on the left: the pattern, SYN n, the track's number boxed, LEV's bar and ticks
    text(px, 1, 1, "A01"); text(px, 1, 9, "SYN"); text(px, 13, 9, str(page_i + 1))
    for x in range(0, 17):
        for r in range(17, 28): px[(x, r)] = 1
    text(px, 3, 20, f"T{trk:<2d}"[:3], 0)
    for row in range(40, 57, 4):
        for x in (0, 1, 13, 14): px[(x, row)] = 1
    for x in range(5, 10): px[(x, 40)] = 1; px[(x, 56)] = 1
    for row in range(41, 56): px[(4, row)] = 1; px[(10, row)] = 1
    h = min(13, level * 13 // 127)
    for row in range(55 - h, 55):
        for x in range(6, 9): px[(x, row)] = 1
    for k in range(5):
        for x, ch in enumerate(LAB[k]):
            if ch == '#': px[(x, 59 + k)] = 1
    # the page's eight cells from column 20, 26 apart; icons 22 x 16 (rows 12..27, 39..54), the label under
    for k, (name, fn) in enumerate(ctrls):
        cx, top = 22 + 26 * (k % 4), (12 if k < 4 else 39)
        if fn:
            g = I.G(); fn(g, v)
            for (x, r) in g.px:
                for X in range(x * 22 // 17, (x + 1) * 22 // 17):
                    for R in range(r * 16 // 13, (r + 1) * 16 // 13):
                        px[(cx + X, top + R)] = 1
        text(px, cx + 11 - 2 * len(name), top + 18, name)
    # the title row
    text(px, 22, 2, f"VESSEL {title}")
    return px
def draw(px, S=5):
    im = Image.new("RGB", (128 * S, 64 * S), (0, 0, 0)); d = ImageDraw.Draw(im)
    for (x, r), lit in px.items():
        if lit and 0 <= x < 128 and 0 <= r < 64:
            d.rectangle([x * S, r * S, x * S + S - 2, r * S + S - 2], fill=(235, 235, 235))
    return im
rows = []
for pi, (title, ctrls) in enumerate(I.PAGES):
    rows.append([draw(screen(pi, title, ctrls, v, level=100)) for v in (0, 64, 127)])
w, h = rows[0][0].size; gap = 10
out = Image.new("RGB", (3 * w + 2 * gap, 3 * h + 2 * gap + 24), (70, 70, 70))
d = ImageDraw.Draw(out); f = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 16)
for i, v in enumerate((0, 64, 127)): d.text((i * (w + gap) + w // 2 - 60, 3), f"knobs at {v}", fill=(255, 255, 255), font=f)
for j, row in enumerate(rows):
    for i, im in enumerate(row): out.paste(im, (i * (w + gap), 24 + j * (h + gap)))
out.save(sys.argv[1]); print(out.size)
