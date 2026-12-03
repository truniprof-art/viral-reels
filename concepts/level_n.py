"""N2 'LEVEL N' puzzle niche (D23/D24): 3 rounds of 'find the odd one' per level, 6 s timer each, reveal, score card, end card.
Usage: LEVEL=1 SEED=7 python3 level_n.py OUT.mp4   (silent video + synth sfx; voice is added with voice_mix.py)
Own vector graphics (pycairo) + synthesised sfx. Every level must use NEW rounds (never repeat a round set)."""
import os, sys, math, random, subprocess, wave
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
LEVEL = int(os.environ.get("LEVEL", "1")); SEED = int(os.environ.get("SEED", "7"))
BG = (0.07, 0.10, 0.20); YEL = (1.0, 0.80, 0.15); WHITE = (0.97, 0.96, 0.92); RED = (0.95, 0.22, 0.25)
FONT = "Poppins"
BONUS = bool(os.environ.get("BONUS"))  # D35 21:47 'LEVEL n BONUS': ONE round, harder than that day's level, then 'LEVEL n+1 tomorrow'
SEARCH, REVEAL, GAP = (9.0 if BONUS else 6.0), (2.2 if BONUS else 1.6), 0.3
OPEN = bool(os.environ.get("OPEN"))  # D38 open loop: the LAST round is NOT revealed; its answer opens tonight's LEVEL n BONUS
LAST_SEARCH = 8.0 if OPEN else SEARCH
RLEN = SEARCH + REVEAL + GAP
COLS, ROWS, CELL = (12, 13, 84) if BONUS else {1: (6, 8, 140), 3: (10, 12, 92), 4: (11, 12, 88), 5: (12, 13, 80)}.get(int(os.environ.get("LEVEL", "1")), (9, 11, 100))  # Kolya 11-29: MORE, SMALLER, more similar items each level (harder)
GX, GY = (W - COLS * CELL) // 2, 450 if LEVEL < 3 else 470 if LEVEL >= 5 else 455
COORDS = LEVEL >= 5 and not BONUS  # D38: column letters + row numbers so viewers can name a spot ('F7') in comments
SEASON = LEVEL >= 3   # D33: 'LEVEL n OF 10' season (finale LEVEL 10 on 12-09), score card send dare
rng = random.Random(SEED)

# ---- rounds for LEVEL 1 (later levels add their own sets; never reuse) ----
def ring(ctx, x, y, s, gap_dir, col):
    ctx.set_source_rgb(*col); ctx.set_line_width(s * 0.22)
    a = {"R": 0, "L": math.pi, "U": -math.pi / 2, "D": math.pi / 2}.get(gap_dir, gap_dir) if isinstance(gap_dir, str) else gap_dir
    ctx.new_path(); ctx.arc(x, y, s * 0.36, a + 0.55, a - 0.55 + 2 * math.pi); ctx.stroke()

def tile(ctx, x, y, s, col):
    r = s * 0.12; h = s * 0.36
    ctx.set_source_rgb(*col); ctx.new_path()
    ctx.arc(x - h + r, y - h + r, r, math.pi, 1.5 * math.pi); ctx.arc(x + h - r, y - h + r, r, 1.5 * math.pi, 0)
    ctx.arc(x + h - r, y + h - r, r, 0, .5 * math.pi); ctx.arc(x - h + r, y + h - r, r, .5 * math.pi, math.pi); ctx.close_path(); ctx.fill()

def glyph(ctx, x, y, s, ch, col):
    ctx.set_source_rgb(*col); ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(s * 0.78)
    e = ctx.text_extents(ch); ctx.move_to(x - e.x_bearing - e.width / 2, y - e.y_bearing - e.height / 2); ctx.show_text(ch)

LEVELS = {
    1: [("EASY", lambda c, x, y, s, odd: ring(c, x, y, s, "L" if odd else "R", (0.35, 0.85, 0.95))),
        ("MEDIUM", lambda c, x, y, s, odd: tile(c, x, y, s, (0.97, 0.62, 0.30) if odd else (0.95, 0.52, 0.18))),
        ("HARD", lambda c, x, y, s, odd: glyph(c, x, y, s, "B" if odd else "8", WHITE))],
    # LEVEL 2 (Kolya 11-29 after YouTube: 'fewer and more similar, Level 1 was too easy to find'): 20 items, subtle differences
    2: [("EASY", lambda c, x, y, s, odd: ring(c, x, y, s, -0.30 if odd else 0.0, (0.55, 0.90, 0.45))),
        ("MEDIUM", lambda c, x, y, s, odd: tile(c, x, y, s, (0.66, 0.49, 0.98) if odd else (0.57, 0.40, 0.92))),
        ("HARD", lambda c, x, y, s, odd: glyph(c, x, y, s, "O" if odd else "0", WHITE))],
}
def star(ctx, x, y, s, pts, col, rot=0.0):
    ctx.set_source_rgb(*col); ctx.new_path(); R, r = s * 0.40, s * 0.17
    for k in range(2 * pts):
        a = -math.pi / 2 + rot + k * math.pi / pts; rr = R if k % 2 == 0 else r
        (ctx.move_to if k == 0 else ctx.line_to)(x + rr * math.cos(a), y + rr * math.sin(a))
    ctx.close_path(); ctx.fill()

def clock(ctx, x, y, s, minute, col):
    ctx.set_source_rgb(*col); ctx.set_line_width(s * 0.07); ctx.new_path(); ctx.arc(x, y, s * 0.36, 0, 2 * math.pi); ctx.stroke()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    h = 10 + minute / 60; ah = -math.pi / 2 + h / 12 * 2 * math.pi; am = -math.pi / 2 + minute / 60 * 2 * math.pi
    ctx.set_line_width(s * 0.08); ctx.move_to(x, y); ctx.line_to(x + s * 0.18 * math.cos(ah), y + s * 0.18 * math.sin(ah)); ctx.stroke()
    ctx.set_line_width(s * 0.06); ctx.move_to(x, y); ctx.line_to(x + s * 0.28 * math.cos(am), y + s * 0.28 * math.sin(am)); ctx.stroke()

# LEVEL 3 (12-01): 120 items, NEW round set — 6-point star among 5-point, a clock at 10:15 among 10:10, 'm' among 'rn'
LEVELS[3] = [("", lambda c, x, y, s, odd: star(c, x, y, s, 6 if odd else 5, (1.0, 0.72, 0.25))),
             ("", lambda c, x, y, s, odd: clock(c, x, y, s, 15 if odd else 10, (0.45, 0.85, 0.95))),
             ("", lambda c, x, y, s, odd: glyph(c, x, y, s, "m" if odd else "rn", (0.98, 0.55, 0.70)))]
def arrow(ctx, x, y, s, rot, col):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.set_source_rgb(*col); ctx.new_path()
    ctx.move_to(0, -s * 0.40); ctx.line_to(s * 0.26, -s * 0.08); ctx.line_to(s * 0.09, -s * 0.08); ctx.line_to(s * 0.09, s * 0.38)
    ctx.line_to(-s * 0.09, s * 0.38); ctx.line_to(-s * 0.09, -s * 0.08); ctx.line_to(-s * 0.26, -s * 0.08); ctx.close_path(); ctx.fill(); ctx.restore()

def die(ctx, x, y, s, pips, col):
    tile(ctx, x, y, s, col); ctx.set_source_rgb(*BG); d = s * 0.19
    P = {4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, 0)]}[pips]
    for a, b in P: ctx.new_path(); ctx.arc(x + a * d, y + b * d, s * 0.065, 0, 2 * math.pi); ctx.fill()

# LEVEL 4 (12-02): 132 items, NEW round set — an arrow tilted 14 deg among straight ones, a die with 4 pips among 5, 'p' among 'q'
LEVELS[4] = [("TILTED ARROW", lambda c, x, y, s, odd: arrow(c, x, y, s, math.radians(14) if odd else 0.0, (0.50, 0.92, 0.55))),
             ("DIE WITH 4 DOTS", lambda c, x, y, s, odd: die(c, x, y, s, 4 if odd else 5, (0.97, 0.94, 0.88))),
             ("ONE p AMONG q", lambda c, x, y, s, odd: glyph(c, x, y, s, "p" if odd else "q", (0.62, 0.78, 1.0)))]
def face(ctx, x, y, s, wink, col):
    ctx.set_source_rgb(*col); ctx.new_path(); ctx.arc(x, y, s * 0.38, 0, 2 * math.pi); ctx.fill()
    ctx.set_source_rgb(*BG); ex, ey, er = s * 0.13, s * 0.08, s * 0.055
    ctx.new_path(); ctx.arc(x + ex, y - ey, er, 0, 2 * math.pi); ctx.fill()
    if wink:
        ctx.save(); ctx.translate(x - ex, y - ey); ctx.scale(1.15, 0.45); ctx.new_path(); ctx.arc(0, 0, er, 0, 2 * math.pi); ctx.restore(); ctx.fill()  # half-closed eye
    else: ctx.new_path(); ctx.arc(x - ex, y - ey, er, 0, 2 * math.pi); ctx.fill()
    ctx.set_line_width(s * 0.05); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.new_path(); ctx.arc(x, y + s * 0.02, s * 0.19, 0.2 * math.pi, 0.8 * math.pi); ctx.stroke()

def poly(ctx, x, y, s, n, col):
    ctx.set_source_rgb(*col); ctx.new_path(); R = s * 0.40
    for k in range(n):
        a = -math.pi / 2 + math.pi / n + k * 2 * math.pi / n; (ctx.move_to if k == 0 else ctx.line_to)(x + R * math.cos(a), y + R * math.sin(a))
    ctx.close_path(); ctx.fill()

def battery(ctx, x, y, s, bars, col):
    w, h = s * 0.70, s * 0.40; ctx.set_source_rgb(*col); ctx.set_line_width(s * 0.06)
    ctx.new_path(); ctx.rectangle(x - w / 2 - s * 0.03, y - h / 2, w, h); ctx.stroke()
    ctx.rectangle(x + w / 2 - s * 0.03, y - h * 0.22, s * 0.07, h * 0.44); ctx.fill()
    bw = (w - s * 0.14) / 4
    for b in range(bars): ctx.rectangle(x - w / 2 + s * 0.04 + b * bw, y - h / 2 + s * 0.07, bw - s * 0.04, h - s * 0.14); ctx.fill()

def padlock(ctx, x, y, s, opened, col):
    ctx.set_source_rgb(*col); bw, bh = s * 0.56, s * 0.40; by = y - s * 0.02
    r = s * 0.06; ctx.new_path(); ctx.rectangle(x - bw / 2, by, bw, bh); ctx.fill()
    ctx.set_line_width(s * 0.09); ctx.set_line_cap(cairo.LINE_CAP_BUTT); sr = s * 0.17; lift = s * 0.10 if opened else 0.0
    ctx.new_path(); ctx.move_to(x - sr, by + (0 if not opened else -lift)); ctx.line_to(x - sr, by - s * 0.12 - lift)
    ctx.arc(x, by - s * 0.12 - lift, sr, math.pi, 0); ctx.line_to(x + sr, by - lift); ctx.stroke()
    ctx.set_source_rgb(*BG); ctx.new_path(); ctx.arc(x, by + bh * 0.45, s * 0.05, 0, 2 * math.pi); ctx.fill()

# LEVEL 5 (12-03): 156 items, NEW round set — a hexagon among octagons, a battery with 3 bars among 4, ONE OPEN padlock (round 3 left OPEN, D38)
LEVELS[5] = [("HEXAGON AMONG OCTAGONS", lambda c, x, y, s, odd: poly(c, x, y, s, 6 if odd else 8, (0.98, 0.55, 0.35))),
             ("BATTERY WITH 3 BARS", lambda c, x, y, s, odd: battery(c, x, y, s, 3 if odd else 4, (0.50, 0.92, 0.55))),
             ("ONE LOCK IS OPEN", lambda c, x, y, s, odd: padlock(c, x, y, s, odd, (0.62, 0.78, 1.0)))]

def mug(ctx, x, y, s, mirrored, col):
    ctx.save(); ctx.translate(x, y)
    if mirrored: ctx.scale(-1, 1)
    ctx.set_source_rgb(*col); bw, bh = s * 0.42, s * 0.50
    ctx.new_path(); ctx.rectangle(-bw / 2 - s * 0.06, -bh / 2, bw, bh); ctx.fill()
    ctx.set_line_width(s * 0.07); ctx.new_path(); ctx.arc(bw / 2 - s * 0.06, 0, s * 0.12, -math.pi / 2, math.pi / 2); ctx.stroke()
    ctx.set_source_rgb(*BG); ctx.rectangle(-bw / 2 + s * 0.02, -bh / 2 + s * 0.08, bw * 0.18, bh * 0.55); ctx.fill()  # stripe
    ctx.restore()

# LEVEL 4 BONUS (12-02 21:47): 156 faces, ONE has a half-closed eye — new round, never used before
# LEVEL 5 BONUS (12-03 21:47): opens on the LEVEL 5 round-3 ANSWER (D38 open loop), then 156 mugs, ONE is mirrored (handle on the left)
BONUS_ROUNDS = {4: [("ONE EYE IS HALF-CLOSED", lambda c, x, y, s, odd: face(c, x, y, s, odd, (1.0, 0.80, 0.20)))],
                5: [("ONE MUG IS MIRRORED", lambda c, x, y, s, odd: mug(c, x, y, s, odd, (0.98, 0.62, 0.42)))]}
ROUNDS = BONUS_ROUNDS[LEVEL] if BONUS else LEVELS[LEVEL]
ODD = []
for _ in ROUNDS:
    while True:
        p = (rng.randrange(COLS), rng.randrange(ROWS))
        if p not in ODD and all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > (3 if COLS > 4 else 2) for q in ODD): ODD.append(p); break
T_SCORE = (len(ROUNDS) - 1) * RLEN + LAST_SEARCH + GAP if OPEN else len(ROUNDS) * RLEN; T_END = T_SCORE + (3.6 if OPEN else 2.8); TOTAL = T_END + 3.6
def spot(p): return "ABCDEFGHIJKL"[p[0]] + str(p[1] + 1)
ANSWER = BONUS and os.environ.get("ANSWER_OF")  # D38: e.g. ANSWER_OF=5 -> replay the LEVEL 5 round-3 grid and ring its answer first
INTRO = 4.8 if ANSWER else 0.0
if ANSWER:  # recompute the open round exactly as the LEVEL n OPEN render did (same seed/grid), so the ringed spot is the real one
    A_COLS, A_ROWS, A_CELL = {5: (12, 13, 80)}[LEVEL]; A_GX, A_GY = (W - A_COLS * A_CELL) // 2, 470
    _r = random.Random(int(os.environ["ANSWER_SEED"])); A_ODD = []
    for _ in LEVELS[LEVEL]:
        while True:
            p = (_r.randrange(A_COLS), _r.randrange(A_ROWS))
            if p not in A_ODD and all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 3 for q in A_ODD): A_ODD.append(p); break
    A_P = A_ODD[-1]; A_DRAW = LEVELS[LEVEL][-1][1]
TOTAL += INTRO

def text(ctx, s, size, y, col=WHITE, x=None):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    e = ctx.text_extents(s); xx = (W - e.width) / 2 - e.x_bearing if x is None else x
    ctx.set_source_rgb(*col); ctx.move_to(xx, y); ctx.show_text(s); return e

def plaque(ctx, s, size, y, bg=YEL, fg=BG, pad=28):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    e = ctx.text_extents(s); w = e.width + 2 * pad; h = size * 1.35
    ctx.set_source_rgb(*bg); ctx.rectangle((W - w) / 2, y - h * 0.78, w, h); ctx.fill(); text(ctx, s, size, y, fg)

def progress(ctx, y, lev):  # D35: visible season progress 'n/10'
    for i in range(10):
        x = 130 + i * 70; ctx.set_source_rgb(*(YEL if i < lev else (0.20, 0.25, 0.38))); ctx.rectangle(x, y, 60, 24); ctx.fill()
    if lev >= 1:
        ctx.set_source_rgb(*WHITE); ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(44)
        ctx.move_to(130 + 10 * 70 + 4, y + 26); ctx.show_text(f" {lev}/10")

def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf)
    c.set_source_rgb(*BG); c.paint()
    if t < T_SCORE:
        k = min(int(t // RLEN), len(ROUNDS) - 1); lt = t - k * RLEN; name, draw = ROUNDS[k]
        last_open = OPEN and k == len(ROUNDS) - 1; srch = LAST_SEARCH if last_open else SEARCH
        text(c, f"LEVEL {LEVEL}" + (" · BONUS" if BONUS else " OF 10" if SEASON else ""), 132 if not SEASON else 112, 250 if LEVEL < 4 else 232, YEL)
        if LEVEL >= 4: progress(c, 262, LEVEL)
        plaque(c, "FIND THE ODD ONE" if LEVEL == 1 else f"1 OF {COLS*ROWS} IS WRONG", 64, 375, WHITE, BG)
        text(c, (f"BONUS ROUND · {name}" if BONUS else f"ROUND {k+1}/{len(ROUNDS)}" + (f" · {name}" if LEVEL in (1, 4, 5) else "")) + (" · 6 SEC" if k == 0 and LEVEL < 4 else ""), 46, 1830, WHITE)
        # grid
        rev = ease((lt - SEARCH) / 0.4) if lt > SEARCH and not last_open else 0
        if COORDS:
            for i in range(COLS): text(c, "ABCDEFGHIJKL"[i], 28, GY - 10, (0.55, 0.6, 0.75), x=GX + (i + .5) * CELL - 9)
            for j in range(ROWS): text(c, str(j + 1), 26, GY + (j + .5) * CELL + 10, (0.55, 0.6, 0.75), x=8 if j < 9 else 2)
        pop = 1 - ease((lt) / 0.25) if lt < 0.25 else 0
        for i in range(COLS):
            for j in range(ROWS):
                x = GX + (i + .5) * CELL; y = GY + (j + .5) * CELL; odd = (i, j) == ODD[k]
                s = CELL * (1 - 0.3 * pop) * (1 + 0.25 * rev if odd else 1)
                if SEASON:  # D34: rows slide in 0–0.6 s, then a slow sway so no frame is static
                    sl = 1 - ease((lt - j * 0.03) / 0.25); x += sl * (W if j % 2 else -W) * 0.6
                    y += 5 * math.sin(2 * math.pi * (lt * 0.5 + i * 0.07))
                    s = CELL * (1 + 0.25 * rev if odd else 1)
                c.push_group(); draw(c, x, y, s, odd); c.pop_group_to_source()
                c.paint_with_alpha(1.0 if odd else 1 - 0.78 * rev)
        if rev > 0:
            x = GX + (ODD[k][0] + .5) * CELL; y = GY + (ODD[k][1] + .5) * CELL
            c.new_path(); c.set_source_rgb(*RED); c.set_line_width(12); c.arc(x, y, CELL * (0.62 + 0.1 * (1 - rev)), 0, 2 * math.pi); c.stroke()
            plaque(c, "HERE!", 70, min(max(y - CELL * 0.85, GY + 40), GY + ROWS * CELL - 10), RED, WHITE)
        # timer bar
        left = max(0.0, srch - lt); u = left / srch
        if last_open and left <= 0: plaque(c, "TIME'S UP", 80, 1000, RED, WHITE)
        c.set_source_rgb(0.18, 0.22, 0.34); c.rectangle(90, 1615, 900, 34); c.fill()
        c.set_source_rgb(*(RED if left < 2 and left > 0 else YEL)); c.rectangle(90, 1615, 900 * u, 34); c.fill()
        if left > 0: text(c, f"{math.ceil(left)}", 110, 1770, RED if left < 2 else WHITE, x=None)
        text(c, "@CRUSH.MULTIPLY", 34, 1895, (0.45, 0.5, 0.65))
    elif t < T_END:
      if OPEN:
        text(c, f"LEVEL {LEVEL} OF 10", 100, 500, YEL); progress(c, 560, LEVEL)
        text(c, "WHERE IS", 100, 760); text(c, "THE OPEN LOCK?", 100, 880)
        plaque(c, "ROUND 3 ANSWER: TONIGHT", 62, 1080, YEL, BG)
        text(c, "LEVEL 5 BONUS · IN ~6 HOURS", 50, 1190, WHITE)
        text(c, "comment its spot, like F7", 44, 1330, (0.6, 0.65, 0.8))
        text(c, "right answers get named in the bonus", 38, 1420, (0.6, 0.65, 0.8))
      elif BONUS:
        text(c, f"LEVEL {LEVEL} · BONUS", 100, 560, YEL); progress(c, 660, LEVEL)
        text(c, "FOUND IT", 110, 860); text(c, "IN 9 SECONDS?", 100, 990)
        for n, o in enumerate(["YES", "NO"]):
            a = ease((t - T_SCORE - 0.25 * n) / 0.3)
            if a > 0:
                x = 250 + n * 320; c.set_source_rgb(*WHITE); c.rectangle(x, 1080, 260, 120); c.fill()
                text(c, o, 72, 1166, BG, x=x + (55 if o == "YES" else 75))
        plaque(c, "COMMENT YES OR NO", 62, 1380, YEL, BG)
        text(c, "honest answers only", 40, 1520, (0.6, 0.65, 0.8))
      else:
        text(c, f"LEVEL {LEVEL}", 120, 560, YEL)
        text(c, "HOW MANY", 110, 800); text(c, "DID YOU GET?", 110, 930)
        opts = ["0/3", "1/3", "2/3", "3/3"]
        for n, o in enumerate(opts):
            a = ease((t - T_SCORE - 0.25 * n) / 0.3)
            if a > 0:
                x = 150 + n * 210; c.set_source_rgb(*WHITE); c.rectangle(x, 1060, 180, 120); c.fill()
                text(c, o, 64, 1143, BG, x=x + 28)
        plaque(c, "COMMENT YOUR SCORE", 62, 1360, YEL, BG)
        if LEVEL >= 4: progress(c, 660, LEVEL)
        if SEASON and LEVEL < 4:  # D36: send dare removed from LEVEL 4 on (engagement bait)
            plaque(c, "SEND IT TO SOMEONE", 52, 1530, RED, WHITE); plaque(c, "WHO'LL FAIL ROUND 3", 52, 1610, RED, WHITE)
        if SEASON and not os.environ.get("SHARP"):  # no real 3/3 on the previous level -> invite, never invent names
            text(c, "3/3 = YOUR NAME ON THE SHARP EYES BOARD", 38, 1740, (0.6, 0.65, 0.8))
        elif os.environ.get("SHARP") and SEASON:
            lab = os.environ.get("SHARP_LEVEL", str(LEVEL - 1))
            if LEVEL >= 4:
                text(c, "SHARP EYES BOARD", 44, 1530, (0.6, 0.65, 0.8)); text(c, f"LEVEL {lab} · 3/3 · " + os.environ["SHARP"], 50, 1610, YEL)
                text(c, "3/3 TODAY = YOUR NAME HERE TOMORROW", 36, 1720, (0.6, 0.65, 0.8))
            else: text(c, f"LEVEL {lab} PERFECT 3/3: " + os.environ["SHARP"], 40, 1740, YEL)
        if os.environ.get("SHARP") and not SEASON:  # showrunner 'Sharp Eyes': credit REAL perfect scorers of the previous level (real comments only)
            text(c, f"LEVEL {LEVEL-1} PERFECT 3/3:", 46, 1530, (0.6, 0.65, 0.8)); text(c, os.environ["SHARP"], 56, 1610, YEL)
    else:
        u = ease((t - T_END) / 0.35)
        text(c, f"LEVEL {LEVEL+1}", 150, 640, YEL)
        if LEVEL >= 4:
            text(c, "TOMORROW", 110, 790); text(c, "3 NEW ROUNDS · HARDER" if BONUS else "SAME TIME · HARDER", 60, 890, (0.6, 0.65, 0.8)); progress(c, 960, LEVEL)
            if OPEN: plaque(c, "+ ROUND 3 ANSWER TONIGHT", 48, 1460, RED, WHITE)
        else: text(c, "TOMORROW", 110, 790); text(c, "IT'S HARDER", 80, 920, (0.6, 0.65, 0.8))
        c.save(); c.translate(W / 2, 1150); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1150)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1170, YEL, BG); c.restore()
        text(c, "a new level every day" if not SEASON else "a new level every day · LEVEL 10 = FINALE", 52 if not SEASON else 44, 1330, WHITE)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def frame_intro(t):  # D38 answer opener: the real round-3 grid of LEVEL n, red ring on the answer within ~1 s
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf); c.set_source_rgb(*BG); c.paint()
    text(c, f"LEVEL {LEVEL} · ROUND 3", 100, 200, YEL)
    plaque(c, "WHERE WAS THE OPEN LOCK?" if t < 2.6 else "BONUS ROUND NEXT", 58, 330, WHITE if t < 2.6 else YEL, BG)
    for i in range(A_COLS): text(c, "ABCDEFGHIJKL"[i], 28, A_GY - 10, (0.55, 0.6, 0.75), x=A_GX + (i + .5) * A_CELL - 9)
    for j in range(A_ROWS): text(c, str(j + 1), 26, A_GY + (j + .5) * A_CELL + 10, (0.55, 0.6, 0.75), x=8 if j < 9 else 2)
    rev = ease((t - 0.7) / 0.4)
    for i in range(A_COLS):
        for j in range(A_ROWS):
            x = A_GX + (i + .5) * A_CELL; y = A_GY + (j + .5) * A_CELL + 5 * math.sin(2 * math.pi * (t * 0.5 + i * 0.07)); odd = (i, j) == A_P
            c.push_group(); A_DRAW(c, x, y, A_CELL * (1 + 0.3 * rev if odd else 1), odd); c.pop_group_to_source(); c.paint_with_alpha(1.0 if odd else 1 - 0.75 * rev)
    if rev > 0:
        x = A_GX + (A_P[0] + .5) * A_CELL; y = A_GY + (A_P[1] + .5) * A_CELL
        c.new_path(); c.set_source_rgb(*RED); c.set_line_width(12); c.arc(x, y, A_CELL * (0.66 + 0.15 * (1 - rev)), 0, 2 * math.pi); c.stroke()
        plaque(c, f"ANSWER: {spot(A_P)}", 96, 1640, RED, WHITE)
    if t > 2.6:
        a = ease((t - 2.6) / 0.3); c.push_group()
        text(c, os.environ.get("ANSWER_NAMES_1", "NOBODY NAMED IT IN THE COMMENTS YET"), 40, 1760, WHITE)
        text(c, os.environ.get("ANSWER_NAMES_2", "BE THE FIRST ON THE BONUS ROUND"), 40, 1825, YEL)
        c.pop_group_to_source(); c.paint_with_alpha(a)
    text(c, "@CRUSH.MULTIPLY", 34, 1900, (0.45, 0.5, 0.65))
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def sfx(path):
    sr = 44100; n = int(TOTAL * sr); a = np.zeros(n)
    def add(t0, sig, raw=False):
        i = int((t0 if raw else t0 + INTRO) * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=18):
        tt = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * tt) * np.exp(-decay * tt)
    for k in range(len(ROUNDS)):
        s0 = k * RLEN
        add(s0, tone(330, .4, .25, 8) + tone(495, .4, .15, 8))
        sr_k = LAST_SEARCH if OPEN and k == len(ROUNDS) - 1 else SEARCH
        for sec in range(int(sr_k)):
            hi = sec >= sr_k - 3
            add(s0 + sec, tone(1400 if hi else 1000, .08, .35 if hi else .22, 60))
        tt = np.arange(int(sr_k * sr)) / sr; f = 110 * 2 ** (tt / sr_k)          # D29 (sound): rising tension bed, no silent search
        pulse = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (2 + 4 * tt / sr_k) * tt))
        add(s0, 0.06 * np.sin(2 * np.pi * np.cumsum(f) / sr) * pulse * (0.4 + 0.6 * tt / sr_k))
        if OPEN and k == len(ROUNDS) - 1:
            add(s0 + LAST_SEARCH, tone(220, .8, .35, 4) + tone(233, .8, .25, 4)); continue  # unresolved buzz, no reveal chime
        add(s0 + SEARCH, tone(880, .9, .35, 5) + tone(1320, .9, .2, 5) + tone(1760, .9, .1, 5))
    if ANSWER:
        add(0, tone(330, .4, .25, 8), True); add(0.7, tone(880, .9, .35, 5) + tone(1320, .9, .2, 5) + tone(1760, .9, .1, 5), True); add(2.6, tone(523, .4, .2, 6), True)
    tt = np.arange(n) / sr  # D29: soft continuous pad so reveals/score/end card never go silent
    add(0, 0.05 * (np.sin(2 * np.pi * 220 * tt) + 0.6 * np.sin(2 * np.pi * 277.2 * tt) + 0.5 * np.sin(2 * np.pi * 329.6 * tt)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.5 * tt)), True)
    add(T_SCORE, tone(523, .5, .2, 6)); add(T_END, tone(659, .7, .25, 5) + tone(988, .7, .15, 5))
    a = np.clip(a, -1, 1); w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 32000).astype(np.int16).tobytes()); w.close()

if __name__ == "__main__":
    out = sys.argv[1]; wav = out + ".sfx.wav"; sfx(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                         stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)): p.stdin.write(np.ascontiguousarray(frame_intro(f / FPS) if f / FPS < INTRO else frame(f / FPS - INTRO)).tobytes())
    p.stdin.close(); p.wait()
    print("answer:", spot(A_P) if ANSWER else None, "intro", INTRO, "odd cells:", ODD, [spot(p) for p in ODD], "total", TOTAL, "rounds at", [round(k * RLEN, 1) for k in range(len(ROUNDS))])
