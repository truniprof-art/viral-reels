"""N1 'SCALE IT #4': the tallest known living tree — Hyperion, a coast redwood (California). Paper-collage look (D30b),
one ruler (D25), motion from frame 0 (D29/D34: the camera starts at the trunk base next to YOU and is already tilting up).
Facts: Hyperion ~116 m (115.92 m in 2006, ~116.07 m in 2019), trunk ~4.8 m across; its location is officially undisclosed
and since 2022 entering the closed area can bring a fine of up to $5,000 (Redwood National Park). Blue whale stood on its
tail ~30 m (SCALE IT #3 callback); 10-storey building ~30 m (3 m/floor); Statue of Liberty ground to torch incl. pedestal 93 m.
116 m / 3 m = ~39 floors.
Usage: python3 scale_it4.py OUT.mp4 (SNAP=t1,t2 for stills); voice via voice_mix.py scale_it_4.json."""
import os, sys, math, subprocess, wave, random
import numpy as np, cairo
import scale_collage as L
from scale_look import person, building, sticker, olw
from scale_it import text, plaque, ease, W, H, FPS, BG, YEL, WHITE, FONT
from scale_it3 import draw_whale

TOTAL = 36.6
T_TOP, T_W, T_END = 19.6, 23.2, 32.0
TREE_H = 116.0; TRUNK_R = 2.4
BARK = (0.58, 0.29, 0.18); BARK_D = (0.40, 0.18, 0.11)
LEAF = (0.16, 0.36, 0.22); LEAF_HI = (0.27, 0.50, 0.30)
COPPER = (0.42, 0.66, 0.58); STONE = (0.80, 0.74, 0.62)
WHALE_X = 12.0; BLD_X = 14.5; LIB_X = 36.0

def lerp(a, b, u): return a + (b - a) * u

# camera keyframes: (t, metres per px, world x at screen centre, screen y of the ground line)
KEYS = [(0.0, 0.0065, 3.4, 1480), (4.6, 0.0115, 6.0, 1640), (8.6, 0.024, 12.0, 1720), (12.4, 0.028, 14.0, 1730),
        (14.6, 0.060, 17.0, 1765), (16.8, 0.063, 17.0, 1768), (T_TOP, 0.075, 16.0, 1790), (T_W, 0.077, 16.0, 1795)]

def cam(t):
    for i, (k0, k1) in enumerate(zip(KEYS, KEYS[1:])):
        if t <= k1[0]:
            u = max(0.0, min(1.0, (t - k0[0]) / max(1e-6, k1[0] - k0[0])))
            u = 1 - (1 - u) ** 2 if i == 0 else ease(u)          # D34: fast tilt-up from frame 0
            return (math.exp(lerp(math.log(k0[1]), math.log(k1[1]), u)), lerp(k0[2], k1[2], u), lerp(k0[3], k1[3], u))
    return KEYS[-1][1:]

def half_w(y):
    """trunk half-width (m) at height y."""
    return TRUNK_R * (1 - y / TREE_H) ** 0.8 + 0.25 + (1.3 * math.exp(-y / 1.5))   # root flare at the base

_r = random.Random(116)
CLUMPS = []
y = 26.0
while y < TREE_H - 1.0:
    span = 8.5 * math.sin(math.pi * min(1, (TREE_H - y) / (TREE_H - 26)) ** 0.9) ** 0.8 + 1.5
    for side in (-1, 1):
        if _r.random() < 0.85:
            CLUMPS.append((side * _r.uniform(0.6, 1.0) * span, y + _r.uniform(-0.8, 0.8), _r.uniform(1.8, 3.4) * (0.6 + 0.4 * span / 10),
                           _r.uniform(1.0, 1.8), _r.random()))
    y += _r.uniform(1.8, 2.8)
CLUMPS.append((0.0, TREE_H - 1.6, 1.4, 1.8, 0.5))

def tree(c, S, m):
    sc = 1 / m; lw = max(1.5, min(6, sc * 0.08))
    # branches first (thin ink lines from trunk to clumps)
    c.set_source_rgb(*BARK_D); c.set_line_width(max(1, sc * 0.25))
    for x, y, rx, ry, _ in CLUMPS:
        c.move_to(*S(0, y - 1.5)); c.line_to(*S(x * 0.85, y)); c.stroke()
    # trunk
    ys = [TREE_H * (i / 80) for i in range(81)]
    c.new_path(); c.move_to(*S(-half_w(0) - 0.6, 0))
    for yy in ys: c.line_to(*S(-half_w(yy), yy))
    for yy in reversed(ys): c.line_to(*S(half_w(yy), yy))
    c.line_to(*S(half_w(0) + 0.6, 0)); c.close_path()
    c.set_source_rgb(*L.INK); c.set_line_width(lw * 2); c.stroke_preserve(); c.set_source_rgb(*BARK); c.fill()
    # fibrous bark grooves (spacing adapts to zoom)
    n = 11; c.set_line_width(max(1, min(5, sc * 0.05)))
    for k in range(1, n):
        fr = -1 + 2 * k / n; c.new_path(); first = True
        for i in range(0, 61):
            yy = TREE_H * 0.97 * i / 60; x = fr * half_w(yy) * 0.92 + 0.08 * math.sin(yy * 1.7 + k)
            (c.move_to if first else c.line_to)(*S(x, yy)); first = False
        c.set_source_rgba(*BARK_D, 0.7); c.stroke()
    c.new_path(); c.set_source_rgba(1, 0.75, 0.55, 0.25)        # lit left edge
    c.move_to(*S(-half_w(0) * 0.7, 0))
    for yy in ys: c.line_to(*S(-half_w(yy) * 0.7, yy))
    for yy in reversed(ys): c.line_to(*S(-half_w(yy) * 0.45, yy))
    c.close_path(); c.fill()
    # foliage clumps (torn blobs, boil with the 8-fps paper jitter)
    for i, (x, y, rx, ry, ph) in enumerate(CLUMPS):
        cx, cy = S(x, y); prx, pry = rx * sc, ry * sc
        if cy + pry < -50 or cy - pry > H + 50: continue
        pts = []
        for a in range(14):
            an = a / 14 * 2 * math.pi; w = 1 + 0.18 * math.sin(an * 3 + ph * 6 + L.boil() * 0.4)
            pts.append((cx + prx * w * math.cos(an), cy + pry * w * math.sin(an)))
        c.new_path(); c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.close_path(); c.set_source_rgb(*L.INK); c.set_line_width(lw * 1.5); c.stroke_preserve(); c.set_source_rgb(*LEAF); c.fill()
        c.new_path(); c.save(); c.translate(cx - prx * 0.25, cy - pry * 0.3); c.scale(max(0.5, prx * 0.5), max(0.5, pry * 0.4))
        c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgb(*LEAF_HI); c.fill()

def liberty(c, S, m):
    """Statue of Liberty incl. pedestal, ground to torch 93 m, centred at LIB_X (public monument, own simple drawing)."""
    sc = 1 / m; lw = max(1.5, min(6, sc * 0.1)); X = LIB_X
    def poly(pts, fill, hi=None):
        def p(c):
            c.new_path(); c.move_to(*S(*pts[0]))
            for q in pts[1:]: c.line_to(*S(*q))
            c.close_path()
        sticker(c, p, fill, lw)
    poly([(X - 9, 0), (X + 9, 0), (X + 8, 5), (X - 8, 5)], STONE)                      # base terrace
    poly([(X - 6.5, 5), (X + 6.5, 5), (X + 5.5, 40), (X - 5.5, 40)], STONE)           # pedestal
    poly([(X - 6.5, 40), (X + 6.5, 40), (X + 6.5, 43), (X - 6.5, 43)], (0.72, 0.66, 0.55))
    poly([(X - 5, 43), (X + 5, 43), (X + 4.5, 47), (X - 4.5, 47)], STONE)
    poly([(X - 4.2, 47), (X + 4.2, 47), (X + 3.2, 74), (X + 1.5, 79), (X - 2.0, 79), (X - 3.4, 74)], COPPER)   # robe
    poly([(X + 1.6, 73), (X + 4.4, 72), (X + 4.6, 78.5), (X + 2.0, 79)], (0.36, 0.58, 0.51))                 # tablet
    poly([(X - 2.0, 77.5), (X - 3.2, 78), (X - 5.0, 88.5), (X - 3.8, 88.8)], COPPER)                        # raised arm
    poly([(X - 5.6, 88.4), (X - 3.4, 88.9), (X - 3.8, 90.2), (X - 5.4, 90.0)], (0.72, 0.62, 0.30))          # torch cup
    poly([(X - 5.6, 90.0), (X - 3.6, 90.2), (X - 4.4, 93.0)], (0.98, 0.72, 0.18))                           # flame
    hx, hy = S(X - 0.2, 81.0)
    for k in range(7):                                                                  # crown rays
        an = math.pi * (0.12 + 0.76 * k / 6); x1, y1 = S(X - 0.2 + 3.4 * math.cos(an), 81.4 + 3.4 * math.sin(an))
        c.move_to(*S(X - 0.2 + 1.4 * math.cos(an), 81.4 + 1.4 * math.sin(an))); c.line_to(x1, y1)
    c.set_source_rgb(*L.INK); c.set_line_width(max(1.5, sc * 0.45)); c.stroke()
    c.new_path(); c.arc(hx, hy, 1.7 * sc, 0, 2 * math.pi); c.set_source_rgb(*L.INK); c.set_line_width(lw); c.stroke_preserve()
    c.set_source_rgb(*COPPER); c.fill()

def vtape(c, x, g, m, top_m, a=1.0, w=44):
    """vertical yellow tape from the ground line up to top_m metres; labels to the LEFT, counting up from 0."""
    if a <= 0: return
    y_top = max(-10, g - top_m / m)
    c.save(); c.translate(6, 7); c.set_source_rgba(0, 0, 0, 0.25 * a); c.rectangle(x, y_top, w, g - y_top); c.fill(); c.restore()
    c.set_source_rgba(*L.YEL, a); c.rectangle(x, y_top, w, g - y_top); c.fill()
    step = L.nice_step(m); sp = step / m
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(28); k = 0
    while g - k * sp >= y_top - 0.5:
        yy = g - k * sp
        c.set_source_rgba(*L.INK, a); c.set_line_width(4); c.move_to(x + w, yy); c.line_to(x + w * 0.4, yy); c.stroke()
        c.set_line_width(2)
        for j in range(1, 5):
            y2 = yy - j * sp / 5
            if y2 > y_top: c.move_to(x + w, y2); c.line_to(x + w * 0.72, y2)
        c.stroke()
        if k > 0 and 140 < yy < H - 60:
            s = L.fmt_m(k * step); e = c.text_extents(s)
            c.set_source_rgba(*L.PAPER, a); L.torn_rect(c, x - e.width - 26, yy - 22, e.width + 18, 34, k * 7 + L.boil(), 2.5); c.fill()
            c.set_source_rgba(*L.INK, a); c.move_to(x - e.width - 17, yy + 6); c.show_text(s)
        k += 1

def world(c, t):
    m, cx, gy = cam(t)
    S = lambda X, Y: (W / 2 + (X - cx) / m, gy - Y / m)
    L.blueprint(c)                                   # paper sky (gradient, halftone, torn clouds)
    def ground(c): c.new_path(); c.rectangle(-20, gy, W + 40, H - gy + 40)
    c.save(); c.translate(0, -6); L.torn_rect(c, -20, gy, W + 40, H - gy + 40, 21 + L.boil(), 5); c.set_source_rgb(*L.PAPER); c.fill(); c.restore()
    L.torn_rect(c, -20, gy, W + 40, H - gy + 40, 21 + L.boil(), 5); c.set_source_rgb(0.42, 0.33, 0.22); c.fill()
    L.halftone_in(c, ground, (0, 0, 0), 0.10)
    c.set_source_rgb(0.36, 0.62, 0.36); L.torn_rect(c, -10, gy - 8, W + 20, 14, 9 + L.boil(), 3); c.fill()
    sc = 1 / m
    # references (right of the tree): you, last episode's whale on its tail, 10 floors, Statue of Liberty
    lx0 = S(LIB_X - 10, 0)[0]
    if lx0 < W + 20:
        L.cutout(c, lambda c: liberty(c, S, m), (lx0 - 10, S(0, 94)[1] - 10, 20 * sc + 20, 94 * sc + 20), fringe=6)
    bx = S(BLD_X, 0)[0]
    if bx < W + 20:
        L.cutout(c, lambda c: building(c, bx, gy, 10 * sc, 30 * sc), (bx - 10, gy - 30 * sc - 10, 10 * sc + 20, 30 * sc + 20), fringe=6)
    fw = lambda s, v: S(WHALE_X - v, 1.2 + s)
    wx = S(WHALE_X - 7, 0)[0]
    if wx < W + 20:
        L.cutout(c, lambda c: draw_whale(c, fw, sc), (wx - 10, S(0, 32)[1] - 10, 9 * sc + 20, 33 * sc + 20), fringe=6)
    L.cutout(c, lambda c: person(c, S(4.2, 0)[0], gy, 1.8 * sc), (S(3.6, 0)[0] - 10, gy - 1.9 * sc - 10, 1.2 * sc + 20, 1.9 * sc + 20), fringe=6)
    # the tree
    L.cutout(c, lambda c: tree(c, S, m), (0, 0, W, H), fringe=8)
    # live tape: ground -> tree top, right edge of the frame
    vtape(c, W - 74, gy, m, TREE_H, min(1, max(0, (t - 0.8) / 0.4)))
    # labels
    def lab(name, val, X, Y, a, dx=-60, dy=-30, size=36):
        x, y = S(X, Y); L.callout(c, name, val, x + dx, y + dy, WHITE, a, size, (x, y))
    a = min(1, max(0, (t - 0.9) / 0.4)) * (1 - ease((t - 5.6) / 0.5))
    lab("YOU", "1.8 m", 4.2, 1.9, a, -80, -120, 40)
    if t > 5.6:
        a = min(1, (t - 5.6) / 0.4) * (1 - ease((t - 12.6) / 0.5))
        lab("BLUE WHALE (#3)", "30 m", WHALE_X - 2, 31.5, a, 40, -80)
    if t > 9.6:
        a = min(1, (t - 9.6) / 0.4) * (1 - ease((t - 13.2) / 0.5))
        lab("10 FLOORS", "30 m", BLD_X + 6, 30, a, 20, 140)
    if t > 13.8:
        a = min(1, (t - 13.8) / 0.4) * (1 - ease((t - 19.0) / 0.5))
        lab("STATUE OF LIBERTY", "93 m", LIB_X - 4.4, 93, a, -260, -70, 34)
    if t > T_TOP - 0.2:
        a = min(1, (t - T_TOP + 0.2) / 0.4)
        lab("THE TREE", "116 m", 0, TREE_H, a, 80, 40, 40)
    return m

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf); L.set_time(t)
    if t < T_W:
        world(c, t)
        if t < 2.4:
            L.headline(c, "HOW TALL IS THIS TREE?", 420, 70, YEL, 1 - ease((t - 1.8) / 0.6))
        elif t < T_TOP - 0.4:
            L.callout(c, "EVERYTHING ON", "THE SAME SCALE", 0, 1880, YEL, 1, 36)
        else:
            a = ease((t - T_TOP + 0.4) / 0.4)
            L.headline(c, "116 METRES TALL", 960, 66, YEL, a)
            if t > T_TOP + 0.9: L.headline(c, "≈ 39 FLOORS", 1090, 58, L.CYAN, ease((t - T_TOP - 0.9) / 0.4))
    elif t < T_END:
        L.endbg(c); lt = t - T_W
        L.headline(c, "HYPERION", 330, 92, YEL, ease(lt / 0.4))
        text(c, "a coast redwood in California", 46, 470, WHITE, a=ease((lt - 0.3) / 0.4))
        # mini tree with a pulsing '?' pin
        def mini(c):
            tree(c, lambda X, Y: (W / 2 + X * 7.0, 1520 - Y * 7.0), 1 / 7.0)
        L.cutout(c, mini, (W / 2 - 120, 1520 - 116 * 7 - 20, 240, 116 * 7 + 40), fringe=5)
        if lt > 2.6:
            u = ease((lt - 2.6) / 0.4); pr = 34 + 6 * math.sin(lt * 6)
            px, py = W / 2 + 150, 980
            c.new_path(); c.arc(px, py, pr, 0, 2 * math.pi); c.set_source_rgba(*L.RED, u); c.fill()
            text(c, "?", 56, py + 20, WHITE, x=px - 16, a=u)
            L.headline(c, "LOCATION: SECRET", 640, 62, L.RED, u)
        if lt > 4.6:
            a = ease((lt - 4.6) / 0.4)
            text(c, "go looking and you risk a fine", 40, 1640, WHITE, a=a)
            text(c, "of up to $5,000", 52, 1710, YEL, a=a)
    else:
        L.endbg(c); u = ease((t - T_END) / 0.35)
        L.headline(c, "NEXT: SCALE IT #5", 470, 84, YEL)
        text(c, "THE BIGGEST VOLCANO", 70, 670, WHITE); text(c, "IN THE SOLAR SYSTEM", 70, 760, WHITE)
        text(c, "TOMORROW", 56, 860, L.CYAN)
        c.save(); c.translate(W / 2, 1130); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1130)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1150, YEL, BG); c.restore()
        text(c, "a new true-to-scale comparison every day", 42, 1300, WHITE)
        text(c, "what should we measure next?", 44, 1520, YEL); text(c, "comment it below", 44, 1580, YEL)
    L.badge(c, int(os.environ.get("SCALE_EP", "4")))
    if t > T_W: text(c, "@CRUSH.MULTIPLY", 34, 1895, (0.85, 0.85, 0.9))
    L.grain_all(c)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def audio(path):
    sr = 44100; n = int(TOTAL * sr); tt = np.arange(n) / sr; a = np.zeros(n)
    for f, v in ((65.4, .05), (98.0, .035), (130.8, .03), (164.8, .02)):     # warm forest pad
        a += v * np.sin(2 * np.pi * f * tt + 0.4 * np.sin(2 * np.pi * 0.06 * tt))
    a += 0.012 * np.random.default_rng(2).standard_normal(n) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * tt))   # soft wind
    rise = np.clip(tt / T_TOP, 0, 1); a += 0.022 * rise * np.sin(2 * np.pi * (180 + 300 * rise) * tt) * (tt < T_TOP)
    def add(t0, sig):
        i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=4):
        x = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * x) * np.exp(-decay * x)
    for t0 in (5.6, 9.6, 13.8, T_TOP, T_W, T_END): add(t0, tone(523, 1.0, .22) + tone(784, 1.0, .13))
    add(T_W + 2.6, tone(330, 0.6, .2, 6) + tone(311, 0.6, .15, 6))
    a = np.clip(a, -1, 1); w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 30000).astype(np.int16).tobytes()); w.close()

if __name__ == "__main__":
    out = sys.argv[1]
    if os.environ.get("SNAP"):
        import PIL.Image as I
        for ts in os.environ["SNAP"].split(","): I.fromarray(np.ascontiguousarray(frame(float(ts)))).save(f"{out}_{ts}.png")
        sys.exit()
    wav = out + ".bg.wav"; audio(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                         stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)): p.stdin.write(np.ascontiguousarray(frame(f / FPS)).tobytes())
    p.stdin.close(); p.wait(); print("total", TOTAL)
