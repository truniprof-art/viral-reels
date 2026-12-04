"""D35 ILLUSION CHECK #n (12:47 slot): 3 classic 19th-c. illusions per reel, redrawn in our own 2D vector style,
3.5 s to pick, then the PROOF animates (fins fade + ruler, surround flies off + guides, tiles realign + straight edges).
Public-domain science (Müller-Lyer 1889, Ebbinghaus ~1890s, café wall / Münsterberg 1897); no copied video or art.
Honest: every answer is the real geometry in the frame (a round may be a twist where the sizes truly differ).
Usage: ILL=1 python3 illusion.py OUT.mp4   (video + synth sfx; voice is added with voice_mix.py)
Every episode must use a NEW round set (never repeat a round)."""
import os, sys, math, subprocess, wave
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
ILL = int(os.environ.get("ILL", "1"))
BG = (0.07, 0.10, 0.20); YEL = (1.0, 0.80, 0.15); WHITE = (0.97, 0.96, 0.92); RED = (0.95, 0.22, 0.25)
GREEN = (0.30, 0.85, 0.45); DIM = (0.6, 0.65, 0.8); ORANGE = (1.0, 0.55, 0.15); GREY = (0.55, 0.58, 0.66)
FONT = "Poppins"
SEARCH, PROOF, GAP = 3.5, 4.0, 0.3
RLEN = SEARCH + PROOF + GAP

def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)

def text(c, s, size, y, col=WHITE, x=None):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); xx = (W - e.width) / 2 - e.x_bearing if x is None else x - e.width / 2 - e.x_bearing
    c.set_source_rgb(*col); c.move_to(xx, y); c.show_text(s); return e

def plaque(c, s, size, y, bg=YEL, fg=BG, pad=28, x=None):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); w = e.width + 2 * pad; h = size * 1.35; cx = W / 2 if x is None else x
    c.set_source_rgb(*bg); c.rectangle(cx - w / 2, y - h * 0.78, w, h); c.fill(); text(c, s, size, y, fg, x=cx if x is not None else None)

def ruler(c, x0, x1, y):
    c.set_source_rgb(*YEL); c.rectangle(x0, y, x1 - x0, 26); c.fill(); c.set_source_rgb(*BG); c.set_line_width(3)
    n = 20
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n; c.move_to(x, y); c.line_to(x, y + (18 if k % 5 == 0 else 10)); c.stroke()

# ---------------- round 1: Müller-Lyer ----------------
def r_muller(c, lt, bob, pr):
    x0, x1 = 290, 790; fin = 95; ang = math.radians(32); XA = (270, 810)   # A is 540 px, B 500 px: A truly 8% longer
    fa = 1 - ease((pr - 0.2) / 0.8); fs = 1 + 0.25 * math.sin(math.pi * max(0.0, min(1.0, (lt - 0.05) / 0.5)))   # fins always on (no spoiler frame), punch out 0.05-0.55 s   # fins snap on 0-0.3 s, fade in the proof
    for lab, y, out in (("A", 650, False), ("B", 1040, True)):
        y += bob
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(16)
        ex = XA if lab == "A" else (x0, x1)
        c.set_source_rgb(*WHITE); c.move_to(ex[0], y); c.line_to(ex[1], y); c.stroke()
        c.set_source_rgba(*WHITE, fa)
        for xe, d in ((ex[0], 1), (ex[1], -1)):
            s = -d if out else d                       # out: fins point outward (>--<), looks longer
            for sy in (-1, 1):
                c.move_to(xe, y); c.line_to(xe + s * fin * fs * math.cos(ang), y + sy * fin * fs * math.sin(ang)); c.stroke()
        text(c, lab, 70, y + 25, YEL, x=110)
        if pr > 1.2: ruler(c, ex[0], ex[0] + (ex[1] - ex[0]) * ease((pr - 1.2) / 0.8), y + 50)
    if pr > 1.0:
        a = ease((pr - 1.0) / 0.5); c.set_source_rgba(1.0, 0.35, 0.35, a); c.set_line_width(6); c.set_dash([18, 12])
        for x in (x0, x1): c.move_to(x, 540); c.line_to(x, 1160); c.stroke()
        c.set_dash([])

# ---------------- round 2: Ebbinghaus (twist: A really IS bigger, by 8 %) ----------------
RA, RB = 90.0, 90.0 / 1.08    # A is 8 % wider (diameter)
def r_ebb(c, lt, bob, pr):
    out = ease(pr / 0.6); mv = ease((pr - 0.6) / 0.6); ov = ease((pr - 1.9) / 0.6); gr = 1 + 1.0 * mv + 1.0 * ov   # overlay at 3x: rim ~20 px
    YA, YB, YS = 700, 1180, 680
    bx, by = 540 + (300 - 540) * mv + (540 - 300) * ov, YA + (YS - YA) * mv + bob * (1 - mv)     # big-surround circle = 'B' (truly bigger)
    ax, ay = 540 + (780 - 540) * mv + (540 - 780) * ov, YB + (YS - YB) * mv + bob * (1 - mv)
    c.set_source_rgba(*GREY, 1 - out)
    for k in range(6):
        a = k * math.pi / 3 + 0.3 * out; d = 232 + 700 * out
        c.arc(540 + d * math.cos(a), YA + bob + d * math.sin(a), 118, 0, 2 * math.pi); c.fill()
    for k in range(8):
        a = k * math.pi / 4; d = 128 + 700 * out
        c.arc(540 + d * math.cos(a), YB + bob + d * math.sin(a), 30, 0, 2 * math.pi); c.fill()
    c.set_source_rgb(*(RED if ov > 0.95 else ORANGE)); c.arc(bx, by, RA * gr, 0, 2 * math.pi); c.fill()
    c.set_source_rgb(*ORANGE); c.arc(ax, ay, RB * gr, 0, 2 * math.pi); c.fill()
    if ov > 0.95: c.set_source_rgb(*WHITE); c.set_line_width(4); c.arc(ax, ay, RB * gr, 0, 2 * math.pi); c.stroke()
    if pr > 1.2 and ov < 1:
        a = ease((pr - 1.2) / 0.3) * (1 - ov); c.set_source_rgba(*YEL, a); c.set_line_width(5); c.set_dash([16, 10])
        for yy in (YS - RA * gr, YS + RA * gr): c.move_to(60, yy); c.line_to(1020, yy); c.stroke()
        c.set_dash([])
    if ov < 0.05:
        text(c, "B", 60 * gr, by + 22 * gr, BG, x=bx); text(c, "A", 60 * gr, ay + 22 * gr, BG, x=ax)
    elif ov > 0.95:
        text(c, "A", 110, ay + 40, BG, x=ax)
        c.set_source_rgb(*YEL); c.set_line_width(6); c.move_to(760, YS + 330); c.line_to(540 + 0.74 * RA * gr, YS + 0.74 * RA * gr); c.stroke()
        text(c, "RED = B'S EXTRA RIM", 50, YS + 380, YEL, x=700)

# ---------------- round 3: café wall ----------------
def r_cafe(c, lt, bob, pr):
    T, M, X0, Y0, NR = 100, 9, 0, 450, 7
    shift = [0, 1/3, 2/3, 1/3, 0, 1/3, 2/3]
    k = ease((pr - 1.0) / 0.8)
    c.set_source_rgb(0.5, 0.5, 0.5); c.rectangle(X0, Y0 + bob - M, 1080, NR * (T + M) + M); c.fill()
    for r in range(NR):
        y = Y0 + bob + r * (T + M); off = (shift[r] * (1 - k) + (r % 2) * k) * T   # proof: rows slide into a plain checkerboard
        c.save(); c.rectangle(X0, y, 1080, T); c.clip()
        c.set_source_rgb(0.98, 0.97, 0.94); c.rectangle(X0, y, 1080, T); c.fill(); c.set_source_rgb(0.05, 0.05, 0.07)
        for i in range(-2, 12):
            if i % 2 == 0: c.rectangle(X0 + i * T + off, y, T, T); c.fill()
        c.restore()
    if pr > 0.15:
        a = ease((pr - 0.15) / 0.8); c.set_source_rgb(*RED); c.set_line_width(5)
        for r in range(1, NR):
            y = Y0 + bob + r * (T + M) - M / 2; c.move_to(X0, y); c.line_to(X0 + 1080 * a, y); c.stroke()


# ================= ILLUSION CHECK #2 (12-03): Ponzo 1911 (rigged: B truly 6 % longer), Zöllner 1860 (honest), Jastrow 1889 (honest) =================
def r_ponzo(c, lt, bob, pr):
    fade = 1 - ease((pr - 0.1) / 0.7)
    YT, YBOT = 450, 1330
    def rx(y, side):
        u = (YBOT - y) / (YBOT - YT); return (60 + 380 * u) if side < 0 else (1020 - 380 * u)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    # sleepers scroll toward the viewer (motion from frame 0), perspective spacing
    c.set_source_rgba(0.42, 0.36, 0.30, fade); 
    for i in range(14):
        v = ((i + lt * 0.9) % 14) / 14.0; y = YT + (YBOT - YT) * v ** 1.8
        c.set_line_width(6 + 18 * v); x0, x1 = rx(y, -1) - 30 * v, rx(y, 1) + 30 * v
        c.move_to(x0, y); c.line_to(x1, y); c.stroke()
    c.set_source_rgba(*GREY, fade); c.set_line_width(14)
    for sd in (-1, 1): c.move_to(rx(YT, sd), YT); c.line_to(rx(YBOT, sd), YBOT); c.stroke()
    LA, LB = 300.0, 318.0                      # B is truly 6 % longer
    m = ease((pr - 0.6) / 0.7)                 # bars slide together, left-aligned
    ya, yb = 620 + bob * (1 - m), 1120 + bob * (1 - m)
    ya2, yb2 = 840, 960; xl = 240
    for lab, L, y0, y1 in (("A", LA, ya, ya2), ("B", LB, yb, yb2)):
        y = y0 + (y1 - y0) * m; x = (540 - L / 2) + (xl - (540 - L / 2)) * m
        c.set_source_rgb(*ORANGE); c.set_line_width(26); c.set_line_cap(cairo.LINE_CAP_BUTT); c.move_to(x, y); c.line_to(x + L, y); c.stroke()
        text(c, lab, 70, y + 25, YEL, x=x - 70)
    if pr > 1.4:
        a = ease((pr - 1.4) / 0.4); c.set_source_rgba(1.0, 0.35, 0.35, a); c.set_line_width(6); c.set_dash([18, 12])
        for x in (xl, xl + LA): c.move_to(x, 760); c.line_to(x, 1040); c.stroke()
        c.set_dash([])
        c.set_source_rgba(*RED, a); c.rectangle(xl + LA, yb2 - 13, LB - LA, 26); c.fill()
        c.set_line_width(5); c.set_source_rgba(*YEL, a); c.move_to(xl + LA + 9, yb2 + 30); c.line_to(xl + LA + 60, 1120); c.stroke()
        text(c, "B'S EXTRA PIECE", 50, 1170, YEL, x=640)

def r_zollner(c, lt, bob, pr):
    hk = 1 - ease((pr - 0.1) / 0.7); c.set_line_cap(cairo.LINE_CAP_ROUND)
    Y0, Y1 = 480, 1255; xs = [160 + k * 190 for k in range(5)]; tilt = math.radians(38)
    for k, x0 in enumerate(xs):
        c.set_source_rgb(*WHITE); c.set_line_width(12); c.move_to(x0, Y0 + bob); c.line_to(x0, Y1 + bob); c.stroke()
        c.set_source_rgba(*WHITE, hk); c.set_line_width(7); s = 1 if k % 2 == 0 else -1
        hx, hy = 62 * math.sin(tilt) * s, 62 * math.cos(tilt)
        for j in range(1, 14):
            py = Y0 + (Y1 - Y0) * j / 14 + bob; c.move_to(x0 - hx, py - hy); c.line_to(x0 + hx, py + hy); c.stroke()
    if pr > 0.9:   # a yellow ruler-straight copy of line 1 slides across and lands exactly on every line
        v = ease((pr - 0.9) / 1.6) * 4; x0 = xs[0] + 190 * v
        c.set_source_rgba(*YEL, 0.35); c.set_line_width(8)
        for k in range(int(min(v, 4)) + 1): c.move_to(xs[k], Y0 - 25); c.line_to(xs[k], Y1 + 25); c.stroke()
        c.set_source_rgba(*YEL, 0.9); c.set_line_width(20); c.move_to(x0, Y0 - 25); c.line_to(x0, Y1 + 25); c.stroke()

def sector(c, cx, cy, r1, r2, a0, a1):
    c.new_path(); c.arc(cx, cy, r2, a0, a1); c.arc_negative(cx, cy, r1, a1, a0); c.close_path()

def r_jastrow(c, lt, bob, pr):
    R1, R2 = 400.0, 600.0; a0, a1 = math.radians(-90 - 38), math.radians(-90 + 38)
    CA, CB = 1130, 1470
    m = ease((pr - 0.1) / 0.9); sw = ease((pr - 2.0) / 0.8)     # B rises onto A, then they swap places
    ya = CA + bob + (CB - CA) * sw; yb = CB + bob * (1 - m) + (CA - CB) * m
    if sw > 0: yb = CA + (CA - CA) * sw; ya = CA + (CB - CA) * sw   # after the overlay: A drops below B
    sector(c, 540, ya, R1, R2, a0, a1); c.set_source_rgb(*ORANGE); c.fill()
    sector(c, 540, yb, R1, R2, a0, a1); c.set_source_rgba(0.25, 0.75, 0.95, 0.75 if m > 0.02 else 1.0); c.fill()
    if m > 0.95 and sw < 0.02:
        sector(c, 540, yb, R1, R2, a0, a1); c.set_source_rgb(*WHITE); c.set_line_width(4); c.stroke()
    if not (m > 0.3 and sw < 0.3): text(c, "A", 80, ya - R2 + 140, BG)
    text(c, "B", 80, yb - R2 + 140, BG)


# ================= ILLUSION CHECK #3 (12-04, LAST ONE): Poggendorff 1860 (honest), Fick 1851 (rigged: ACROSS truly 9 % longer), Sander 1926 (honest) =================
def r_pogg(c, lt, bob, pr):
    a = math.radians(35); tn = math.tan(a); XL, XR = 440, 640
    def y_at(x, y0=1060): return y0 - (x - XL) * tn
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(14)
    c.set_source_rgb(*WHITE); c.move_to(100, y_at(100) + bob); c.line_to(XL, y_at(XL) + bob); c.stroke()
    for lab, dy, in (("A", -80), ("B", 0)):   # B is the true continuation, A sits 80 px higher
        c.set_source_rgb(*WHITE); c.move_to(XR, y_at(XR) + dy + bob); c.line_to(940, y_at(940) + dy + bob); c.stroke()
        text(c, lab, 64, y_at(940) + dy + bob + (5 if lab == "A" else 45), YEL, x=1010)
    fade = 1 - 0.75 * ease((pr - 0.1) / 0.6)
    c.set_source_rgba(0.42, 0.47, 0.62, fade); c.rectangle(XL, 450 + bob, XR - XL, 850); c.fill()
    if pr > 0.8:   # a yellow straight-edge extends the left line through the bar
        u = ease((pr - 0.8) / 1.0); x1 = XL + (960 - XL) * u
        c.set_source_rgba(*YEL, 0.9); c.set_line_width(6); c.set_dash([20, 12])
        c.move_to(60, y_at(60) + bob); c.line_to(x1, y_at(x1) + bob); c.stroke(); c.set_dash([])
        if u > 0.98:
            c.set_source_rgb(*GREEN); c.set_line_width(16); c.move_to(XR, y_at(XR) + bob); c.line_to(940, y_at(940) + bob); c.stroke()

def r_fick(c, lt, bob, pr):
    HL, VL, Y = 500.0, 460.0, 1180      # ACROSS is truly 9 % longer than UP
    c.set_line_cap(cairo.LINE_CAP_BUTT); c.set_line_width(22); c.set_source_rgb(*WHITE)
    c.move_to(540 - HL / 2, Y + bob); c.line_to(540 + HL / 2, Y + bob); c.stroke()
    c.move_to(540, Y + bob); c.line_to(540, Y - VL + bob); c.stroke()
    text(c, "UP", 52, Y - VL + bob - 30, YEL, x=540); text(c, "ACROSS", 52, Y + bob + 80, YEL, x=540)
    if pr > 0.3:   # a yellow copy of UP tips over and lies down on ACROSS
        r = ease((pr - 0.3) / 1.0); m = ease((pr - 1.3) / 0.7)
        th = -math.pi / 2 * (1 - r); px = 540 + (540 - HL / 2 - 540) * m; py = Y - 40 * r * (1 - m) - 40 * m
        c.set_source_rgba(*YEL, 0.95); c.set_line_width(18)
        c.move_to(px, py); c.line_to(px + VL * math.cos(th), py + VL * math.sin(th)); c.stroke()
        if m > 0.98:
            c.set_source_rgb(*RED); c.rectangle(540 - HL / 2 + VL, Y - 11, HL - VL, 22); c.fill()
            c.set_source_rgba(1.0, 0.35, 0.35, 1); c.set_line_width(6); c.set_dash([18, 12])
            for x in (540 - HL / 2, 540 - HL / 2 + VL): c.move_to(x, Y - 120); c.line_to(x, Y + 40); c.stroke()
            c.set_dash([]); text(c, "EXTRA", 48, Y - 40, RED, x=880)

def r_sander(c, lt, bob, pr):
    T0, T1, T2 = (80, 760), (650, 760), (860, 760); D = 180; YB = 1140
    B0, B1, B2 = (T0[0] + D, YB), (T1[0] + D, YB), (T2[0] + D, YB)
    P = lambda q: (q[0], q[1] + bob)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(8); c.set_source_rgb(*GREY)
    for poly in ((T0, T1, B1, B0), (T1, T2, B2, B1)):
        c.move_to(*P(poly[0]))
        for q in poly[1:]: c.line_to(*P(q))
        c.close_path(); c.stroke()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(16)
    c.set_source_rgb(*ORANGE); c.move_to(*P(T1)); c.line_to(*P(B0)); c.stroke()
    LB = math.hypot(B2[0] - T1[0], B2[1] - T1[1])
    aB = math.atan2(B2[1] - T1[1], B2[0] - T1[0]); aA = math.atan2(B0[1] - T1[1], B0[0] - T1[0])
    r = ease((pr - 0.4) / 1.3); ang = aB + (aA - aB) * r
    c.set_source_rgb(*(YEL if r > 0 else (0.25, 0.75, 0.95)))
    if r > 0:
        c.set_source_rgb(0.25, 0.75, 0.95); c.move_to(*P(T1)); c.line_to(*P(B2)); c.stroke()
        c.set_source_rgba(*YEL, 0.9); c.set_line_width(10)
    c.move_to(*P(T1)); c.line_to(T1[0] + LB * math.cos(ang), T1[1] + bob + LB * math.sin(ang)); c.stroke()
    text(c, "A", 70, (T1[1] + B0[1]) / 2 + bob + 10, YEL, x=(T1[0] + B0[0]) / 2 - 50)
    text(c, "B", 70, (T1[1] + B2[1]) / 2 + bob + 10, YEL, x=(T1[0] + B2[0]) / 2 + 55)
    if r > 0.98: text(c, "B FITS A EXACTLY", 48, 1250 + bob, YEL)

ROUNDSETS = {1: [("WHICH LINE IS LONGER?", ["A", "B", "SAME"], 0, r_muller, "A IS 8% LONGER!", 1.7),
                 ("ARE THE GREY LINES TILTED?", ["TILTED", "STRAIGHT"], 1, r_cafe, "DEAD STRAIGHT!", 1.9),
                 ("WHICH ORANGE IS BIGGER?", ["A", "B", "SAME"], 1, r_ebb, "B IS 8% WIDER!", 2.6)],
             2: [("WHICH BAR IS LONGER?", ["A", "B", "SAME"], 1, r_ponzo, "B IS 6% LONGER!", 1.6),
                 ("ARE THE LONG LINES PARALLEL?", ["YES", "NO"], 0, r_zollner, "PERFECTLY PARALLEL!", 1.5),
                 ("WHICH SHAPE IS BIGGER?", ["A", "B", "SAME"], 2, r_jastrow, "EXACTLY THE SAME!", 1.1)],
             3: [("WHICH LINE CONTINUES?", ["A", "B"], 1, r_pogg, "B — STRAIGHT THROUGH!", 2.0),
                 ("WHICH LINE IS LONGER?", ["UP", "ACROSS", "SAME"], 1, r_fick, "ACROSS IS 9% LONGER!", 2.2),
                 ("WHICH ORANGE LINE IS LONGER?", ["A", "B", "SAME"], 2, r_sander, "EXACTLY THE SAME!", 2.0)]}
HOOK = {1: "2 OF THESE 3 ARE RIGGED", 2: "ONLY 1 OF THESE 3 IS RIGGED", 3: "LAST ONE · 1 OF 3 IS RIGGED"}
ROUNDS = ROUNDSETS[ILL]
T_SCORE = len(ROUNDS) * RLEN; T_END = T_SCORE; TOTAL = T_END + 3.2

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf)
    c.set_source_rgb(*BG); c.paint()
    if t < T_SCORE:
        k = int(t // RLEN); lt = t - k * RLEN; q, chips, ans, draw, proof, tban = ROUNDS[k]
        pr = max(0.0, lt - SEARCH)
        text(c, f"ILLUSION CHECK #{ILL}", 92, 210, YEL)
        if k == 0 and lt < SEARCH:
            sh = 14 * math.sin(lt * 60) * max(0, 1 - lt / 0.5)
            plaque(c, HOOK[ILL], 54, 300, RED, WHITE, x=W / 2 + sh)
        plaque(c, q, 58 if len(q) < 24 else 52, 380 if k == 0 and lt < SEARCH else 340, WHITE, BG)
        slide = 0 if k == 0 else 1 - ease(lt / 0.5); bob = 9 * math.sin(2 * math.pi * 0.45 * lt) * (1 if pr == 0 else max(0, 1 - pr))
        c.save(); c.translate(slide * (W if k % 2 else -W), 0); draw(c, lt, bob, pr); c.restore()
        # answer chips
        n = len(chips); cw = 260 if n == 3 else 380; gap = 30; x0 = (W - n * cw - (n - 1) * gap) / 2
        for i, ch in enumerate(chips):
            x = x0 + i * (cw + gap); right = pr > 0.3 and i == ans; wrong = pr > 0.3 and i != ans
            c.set_source_rgb(*(GREEN if right else (0.18, 0.22, 0.34) if wrong else WHITE)); c.rectangle(x, 1420, cw, 110); c.fill()
            text(c, ch, 60, 1497, BG if not wrong else DIM, x=x + cw / 2)
        if pr > tban: plaque(c, proof, 66, 1345, GREEN, BG)
        
        left = max(0.0, SEARCH - lt); u = left / SEARCH
        c.set_source_rgb(0.18, 0.22, 0.34); c.rectangle(90, 1615, 900, 34); c.fill()
        c.set_source_rgb(*(RED if 0 < left < 1.5 else YEL)); c.rectangle(90, 1615, 900 * u, 34); c.fill()
        if left > 0: text(c, f"{min(3, math.ceil(left))}", 110, 1770, RED if left < 1.5 else WHITE)
        else: text(c, "PROOF", 70, 1760, GREEN)
        text(c, f"ROUND {k+1}/{len(ROUNDS)}", 40, 1850, DIM)
    elif t < T_END:
        text(c, f"ILLUSION CHECK #{ILL}", 92, 560, YEL)
        text(c, "HOW MANY", 110, 800); text(c, "DID YOU GET?", 110, 930)
        for n, o in enumerate(["0/3", "1/3", "2/3", "3/3"]):
            a = ease((t - T_SCORE - 0.25 * n) / 0.3)
            if a > 0:
                x = 150 + n * 210; c.set_source_rgb(*WHITE); c.rectangle(x, 1060, 180, 120); c.fill()
                text(c, o, 64, 1143, BG, x=x + 90)
        plaque(c, "COMMENT YOUR SCORE", 62, 1360, YEL, BG)
        text(c, "be honest — the proof was on screen", 46, 1520, WHITE)
    else:
        u = ease((t - T_END) / 0.35)
        text(c, "HOW MANY DID YOU GET?", 74, 560, WHITE)
        for n, o in enumerate(["0/3", "1/3", "2/3", "3/3"]):
            if ease((t - T_END - 0.15 * n) / 0.25) > 0:
                x = 150 + n * 210; c.set_source_rgb(*WHITE); c.rectangle(x, 640, 180, 120); c.fill(); text(c, o, 64, 722, BG, x=x + 90)
        if ILL == 1: plaque(c, "COMMENT YOUR SCORE", 62, 880, YEL, BG)
        else: plaque(c, "WHICH ONE FOOLED YOU?", 62, 880, WHITE, BG)   # D38: open question, no score ask
        if ILL >= 3:   # D41 finale: season closed, no new dated promise
            text(c, "SEASON OVER", 96, 1140, YEL); text(c, "DAILY SIMULATIONS CONTINUE", 58, 1235, DIM)
        else:
            text(c, f"ILLUSION CHECK #{ILL+1}", 96, 1140, YEL); text(c, "TOMORROW · 3 NEW ILLUSIONS", 58, 1235, DIM)
        c.save(); c.translate(W / 2, 1420); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1420)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 74, 1440, YEL, BG); c.restore()
        text(c, "A NEW SIMULATION EVERY FEW HOURS" if ILL >= 3 else "A NEW BRAIN TEST EVERY DAY", 50 if ILL >= 3 else 52, 1600, WHITE)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def sfx(path):
    sr = 44100; n = int(TOTAL * sr); a = np.zeros(n)
    def add(t0, sig):
        i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=18):
        tt = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * tt) * np.exp(-decay * tt)
    for k in range(len(ROUNDS)):
        s0 = k * RLEN
        add(s0, tone(330, .4, .25, 8) + tone(495, .4, .15, 8))
        for sec in range(int(SEARCH) + 1):
            add(s0 + 0.5 + sec, tone(1400 if sec >= 2 else 1000, .08, .3, 60))
        add(s0 + SEARCH, tone(880, .9, .35, 5) + tone(1320, .9, .2, 5) + tone(1760, .9, .1, 5))
        add(s0 + SEARCH + 1.2, tone(660, .3, .2, 12))
    tt = np.arange(n) / sr
    add(0, 0.05 * (np.sin(2 * np.pi * 220 * tt) + 0.6 * np.sin(2 * np.pi * 277.2 * tt) + 0.5 * np.sin(2 * np.pi * 329.6 * tt)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.5 * tt)))
    add(T_END, tone(659, .7, .25, 5) + tone(988, .7, .15, 5))
    a = np.clip(a, -1, 1); w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 32000).astype(np.int16).tobytes()); w.close()

if __name__ == "__main__":
    out = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "snap":
        import PIL.Image as I
        for t in map(float, sys.argv[3:]): I.fromarray(frame(t)).save(f"{out}_{t:04.1f}.png")
        sys.exit()
    wav = out + ".sfx.wav"; sfx(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                         stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)): p.stdin.write(np.ascontiguousarray(frame(f / FPS)).tobytes())
    p.stdin.close(); p.wait()
    print("total", TOTAL, "rounds at", [round(k * RLEN, 1) for k in range(len(ROUNDS))])
