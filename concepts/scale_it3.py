"""N1 'SCALE IT #3': the biggest animal known to have lived — the blue whale. Paper-collage look (D30b), one ruler (D25),
motion from frame 0 (D29/D34: the camera starts on the eye and is already pulling out).
Facts: blue whale up to ~30 m long (longest reliably measured ~29.9 m) and up to ~180-190 t (heaviest weighed ~190 t);
heavier than any known dinosaur. City bus 12 m; African bull elephant ~6 m long incl. trunk, ~6 t; person 1.8 m;
10-storey building ~30 m (3 m per floor). 180 t / 6 t = 30 elephants.
Usage: python3 scale_it3.py OUT.mp4 (SNAP=t1,t2 for stills); voice via voice_mix.py scale_it_3.json."""
import os, sys, math, subprocess, wave, random
import numpy as np, cairo
import scale_collage as L
from scale_look import person, bus, building, sticker, olw
from scale_it import text, plaque, ease, ring, W, H, FPS, BG, YEL, WHITE, RED, FONT

TOTAL = 34.6
T_LEN, T_UP0, T_UP1, T_W, T_END = 13.0, 15.0, 19.0, 23.2, 29.6
WL = 30.0; YREF = -4.0                      # whale length (m); reference ground line (m, below the whale lane)
EYE = (23.4, 1.7)
WHALE = (0.36, 0.49, 0.63); BELLY = (0.62, 0.70, 0.78); CREAM = L.CREAM

def lerp(a, b, u): return a + (b - a) * u

# camera keyframes: (t, metres per px, world anchor x, y, screen anchor x, y)
KEYS = [(0.0, 0.0095, 25.8, 0.5, 520, 1000), (0.3, 0.0095, 25.8, 0.5, 520, 1000),
        (T_LEN, 0.036, 15.0, 0.0, 540, 980), (T_UP0, 0.036, 15.0, 0.0, 540, 980),
        (T_UP1, 0.022, 3.0, YREF + 15.5, 540, 820), (T_W, 0.022, 3.0, YREF + 15.5, 540, 820)]

def cam(t):
    for k0, k1 in zip(KEYS, KEYS[1:]):
        if t <= k1[0]:
            u = max(0.0, min(1.0, (t - k0[0]) / max(1e-6, k1[0] - k0[0])))
            u = 1 - (1 - u) ** 2 if k0[0] == 0.3 else ease(u)   # D34: fast pull-out from the first frames
            m = math.exp(lerp(math.log(k0[1]), math.log(k1[1]), u))
            return (m,) + tuple(lerp(a, b, u) for a, b in zip(k0[2:], k1[2:]))
    return KEYS[-1][1:]

def pose(t):
    """whale pivot (tail point) and angle: lying along the lane, then stood up on its tail next to the building."""
    u = ease((t - T_UP0) / (T_UP1 - T_UP0)) if t > T_UP0 else 0.0
    return (lerp(0.0, -0.3, u), lerp(0.0, YREF + 0.6, u)), u * math.pi / 2

def profile(s):
    """belly and back height (m) at s metres from the tail."""
    x = s / WL
    bot = 1.5 * (1 - s / 8) ** 2 if s < 8 else 0.0
    th = 4.3 * (x ** 0.55) * (1 - x) ** 0.28
    if x > 0.965: th *= math.sqrt(max(0.0, (1 - x) / 0.035))
    return bot, bot + th

def whale_path(c, f):
    """f(s, v) -> screen point. Outline: back from tail to snout, belly back, plus flukes."""
    c.new_path(); ss = [WL * (i / 120) ** 1 for i in range(4, 121)]
    p = f(ss[0], profile(ss[0])[1]); c.move_to(*p)
    for s in ss: c.line_to(*f(s, profile(s)[1]))
    for s in reversed(ss): c.line_to(*f(s, profile(s)[0]))
    c.close_path()
    b, tp = profile(1.2); mid = (b + tp) / 2   # flukes (side view, two lobes)
    pts = [(1.6, mid + 0.3), (-0.6, mid + 2.9), (-1.2, mid + 2.6), (0.2, mid), (-1.2, mid - 2.0), (-0.6, mid - 2.4), (1.6, mid - 0.3)]
    c.move_to(*f(*pts[0]))
    for q in pts[1:]: c.line_to(*f(*q))
    c.close_path()

def draw_whale(c, f, scale_px):
    lw = max(1.5, min(7, scale_px * 0.012))
    whale_path(c, f); c.set_source_rgb(*L.INK); c.set_line_width(lw * 2); c.stroke_preserve(); c.set_source_rgb(*WHALE); c.fill()
    # pale throat with ventral pleats (front 55% of the belly)
    c.new_path(); s0, s1 = 13.5, 29.4
    c.move_to(*f(s0, 0))
    for i in range(41):
        s = s0 + (s1 - s0) * i / 40; b, tp = profile(s); c.line_to(*f(s, b + (tp - b) * 0.32 * math.sin(math.pi * min(1, (s - s0) / 10)) ** 0.5))
    for i in range(40, -1, -1):
        s = s0 + (s1 - s0) * i / 40; c.line_to(*f(s, profile(s)[0]))
    c.close_path(); c.set_source_rgb(*BELLY); c.fill()
    c.set_source_rgba(*L.INK, 0.55); c.set_line_width(max(1, lw * 0.6))
    for k in range(1, 6):
        c.new_path(); first = True
        for i in range(31):
            s = 16 + 13 * i / 30; b, tp = profile(s); v = b + (tp - b) * 0.05 * k * math.sin(math.pi * min(1, (s - 15) / 8)) ** 0.5
            (c.move_to if first else c.line_to)(*f(s, v)); first = False
        c.stroke()
    # mottled spots on the back
    r = random.Random(5)
    for _ in range(26):
        s = r.uniform(3, 26); b, tp = profile(s); v = r.uniform(b + (tp - b) * 0.55, tp - 0.3)
        x, y = f(s, v); c.new_path(); c.arc(x, y, max(1, r.uniform(0.08, 0.2) * scale_px), 0, 2 * math.pi)
        c.set_source_rgba(0.80, 0.86, 0.92, 0.45); c.fill()
    # mouth line, eye, flipper, tiny dorsal fin
    c.new_path(); c.move_to(*f(29.7, profile(29.7)[0] + 0.9))
    for i in range(21):
        s = 29.7 - 7 * i / 20; c.line_to(*f(s, profile(s)[0] + 0.9 + 0.5 * (i / 20) ** 2))
    c.set_source_rgb(*L.INK); c.set_line_width(lw); c.stroke()
    ex, ey = f(*EYE); er = max(2, 0.14 * scale_px)
    c.new_path(); c.arc(ex, ey, er * 1.6, 0, 2 * math.pi); c.set_source_rgb(*L.PAPER); c.fill()
    c.new_path(); c.arc(ex, ey, er, 0, 2 * math.pi); c.set_source_rgb(*L.INK); c.fill()
    c.new_path(); c.arc(ex + er * 0.35, ey - er * 0.35, er * 0.3, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
    fl = [(20.6, 1.3), (17.2, -0.6), (16.6, -0.5), (19.4, 1.4)]
    c.new_path(); c.move_to(*f(*fl[0]))
    for q in fl[1:]: c.line_to(*f(*q))
    c.close_path(); c.set_source_rgb(*L.INK); c.set_line_width(lw * 2); c.stroke_preserve(); c.set_source_rgb(0.30, 0.42, 0.55); c.fill()
    _, tp = profile(8.5); dr = [(7.8, tp - 0.1), (8.9, tp + 0.55), (9.4, tp - 0.05)]
    c.new_path(); c.move_to(*f(*dr[0]))
    for q in dr[1:]: c.line_to(*f(*q))
    c.close_path(); c.set_source_rgb(*L.INK); c.stroke_preserve(); c.set_source_rgb(*WHALE); c.fill()

def elephant(c, x, g, h):
    """x = rear end on screen, g = ground, h = shoulder height (px); faces right; ~1.8 h long incl trunk."""
    lw = olw(h, 0.035)
    def p(c):
        c.new_path(); c.save(); c.translate(x + h * 0.7, g - h * 0.62); c.scale(h * 0.72, h * 0.42); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        for lx in (0.08, 0.36, 0.98, 1.22): c.rectangle(x + h * lx, g - h * 0.45, h * 0.22, h * 0.45)
        c.save(); c.translate(x + h * 1.45, g - h * 0.78); c.scale(h * 0.32, h * 0.30); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        c.move_to(x + h * 1.62, g - h * 0.80); c.curve_to(x + h * 1.95, g - h * 0.55, x + h * 1.85, g - h * 0.2, x + h * 1.82, g - h * 0.06)
        c.line_to(x + h * 1.70, g - h * 0.06); c.curve_to(x + h * 1.72, g - h * 0.3, x + h * 1.68, g - h * 0.5, x + h * 1.48, g - h * 0.62); c.close_path()
    sticker(c, p, (0.66, 0.64, 0.66), lw)
    c.new_path(); c.save(); c.translate(x + h * 1.28, g - h * 0.74); c.scale(h * 0.20, h * 0.27); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    c.set_source_rgb(0.56, 0.54, 0.57); c.fill_preserve(); c.set_source_rgb(*L.INK); c.set_line_width(lw); c.stroke()
    c.new_path(); c.arc(x + h * 1.55, g - h * 0.86, max(1.5, h * 0.03), 0, 2 * math.pi); c.set_source_rgb(*L.INK); c.fill()

def htape(c, x0, x1, y, m, a=1.0, h=40):
    """horizontal yellow measuring tape from x0 to x1 (screen px), ticks every nice step in metres."""
    if a <= 0 or x1 <= x0: return
    c.save(); c.translate(6, 7); c.set_source_rgba(0, 0, 0, 0.25 * a); c.rectangle(x0, y, x1 - x0, h); c.fill(); c.restore()
    c.set_source_rgba(*L.YEL, a); c.rectangle(x0, y, x1 - x0, h); c.fill()
    step = next((v for v in (0.5, 1, 2, 5, 10) if v / m >= 150), 10); sp = step / m
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(26); k = 0
    while x0 + k * sp <= x1 + 0.5:
        x = x0 + k * sp
        c.set_source_rgba(*L.INK, a); c.set_line_width(4); c.move_to(x, y); c.line_to(x, y + h * 0.6); c.stroke()
        c.set_line_width(2)
        for j in range(1, 5):
            xx = x + j * sp / 5
            if xx < x1: c.move_to(xx, y); c.line_to(xx, y + h * 0.28)
        c.stroke()
        if k > 0 and 40 < x < W - 40:
            s = f"{k * step:g} m"; e = c.text_extents(s); c.move_to(x - e.width / 2, y + h + 28); c.show_text(s)
        k += 1

def world(c, t):
    m, ax, ay, sx, sy = cam(t)
    S = lambda X, Y: (sx + (X - ax) / m, sy - (Y - ay) / m)
    (px0, py0), ang = pose(t); ca, sa = math.cos(ang), math.sin(ang)
    fw = lambda s, v: S(px0 + s * ca - v * sa, py0 + s * sa + v * ca)
    # backdrop: halftone sea band behind the whale lane, sky paper above, torn ground for the reference lane
    c.set_source_rgb(*L.CREAM); c.paint()
    L.halftone_in(c, lambda c: c.rectangle(0, 0, W, H), (0.55, 0.50, 0.42), 0.10)
    up = ease((t - T_UP0) / (T_UP1 - T_UP0)) if t > T_UP0 else 0.0
    gy = S(0, YREF)[1]
    if up < 1:
        _, top = S(0, 6.5); _, bot = S(0, -0.9)
        def sea(c, top=top, bot=bot):
            r = random.Random(3 + L.boil()); c.new_path(); c.move_to(-20, top)
            for x in range(-20, W + 30, 24): c.line_to(x, top + r.uniform(-5, 5) + 6 * math.sin(x / 70 + t * 2))
            c.line_to(W + 20, bot); c.line_to(-20, bot); c.close_path()
        c.save(); c.translate(7, 8); sea(c); c.set_source_rgba(0, 0, 0, 0.18 * (1 - up)); c.fill(); c.restore()
        sea(c); c.set_source_rgba(*L.CYAN, 0.9 * (1 - up)); c.fill(); L.halftone_in(c, sea, (0.05, 0.25, 0.40), 0.22 * (1 - up))
    def ground(c): c.new_path(); c.rectangle(-20, gy, W + 40, H - gy + 40)
    c.save(); c.translate(0, -6); L.torn_rect(c, -20, gy, W + 40, H - gy + 40, 21 + L.boil(), 5); c.set_source_rgb(*L.PAPER); c.fill(); c.restore()
    L.torn_rect(c, -20, gy, W + 40, H - gy + 40, 21 + L.boil(), 5); c.set_source_rgb(0.55, 0.40, 0.26); c.fill()
    L.halftone_in(c, ground, (0, 0, 0), 0.10)
    sc = 1 / m
    # reference lane: bus | bus | elephant under the whale, you at its snout (fade out while it stands up)
    ra = 1 - up
    if ra > 0:
        def refs(c):
            g = gy
            bus(c, S(0.2, 0)[0], g, 11.6 * sc, 3.2 * sc); bus(c, S(12.2, 0)[0], g, 11.6 * sc, 3.2 * sc)
            elephant(c, S(24.3, 0)[0], g, 3.2 * sc)
            person(c, S(30.6, 0)[0], g, 1.8 * sc)
        L.cutout(c, refs, (0, gy - 4 * sc, W, 4 * sc + 10), fringe=6, a=ra)
    if up > 0:
        def bld(c): building(c, S(1.2, 0)[0], gy, 10 * sc, 30 * sc)
        L.cutout(c, bld, (S(1.2, 0)[0] - 10, gy - 30 * sc - 10, 10 * sc + 20, 30 * sc + 20), fringe=6, a=up)
    # the whale as a paper cut-out
    L.cutout(c, lambda c: draw_whale(c, fw, sc), (0, 0, W, H), fringe=8)
    # tape along the whale (horizontal phase) / beside it (standing phase)
    if 2.0 < t < T_UP0:
        x0 = S(0, 0)[0]; x1 = S(WL, 0)[0]; a = min(1, (t - 2.0) / 0.5) * (1 - ease((t - T_UP0 + 0.6) / 0.6))
        htape(c, max(-10, x0), min(W + 10, x1), S(0, 6.9)[1] - 40, m, a)
    # labels
    if t < T_UP0:
        def lab(name, val, X, Yt, size, a, side=0):
            x, y = S(X, Yt); L.callout(c, name, val, x - 60 + side, y - 30, WHITE, a, size, (x, y))
        a_you = min(1, max(0, (t - 1.0) / 0.4)) * (1 - ease((t - 5.4) / 0.5))
        lab("YOU", "1.8 m", 30.6, YREF + 1.9, 38, a_you, -120)
        if t > 5.0: lab("ELEPHANT", "~6 m", 26.5, YREF + 3.3, 36, min(1, (t - 5.0) / 0.4) * (1 - ease((t - 9.0) / 0.5)), -200)
        if t > 7.0:
            a = min(1, (t - 7.0) / 0.4) * (1 - ease((t - 12.4) / 0.6))
            lab("BUS", "12 m", 18.2, YREF + 3.3, 36, a, -40); lab("BUS", "12 m", 6.2, YREF + 3.3, 36, a, -40)
    elif up > 0.6:
        a = (up - 0.6) / 0.4; x, y = S(11.4, YREF + 30)
        L.callout(c, "10 FLOORS", "30 m", x - 40, y + 60, WHITE, a, 38, (x - 10, y + 4))
    return m

def elephant_grid(c, lt):
    n = min(30, int(max(0, lt - 0.6) / 0.07) + (1 if lt > 0.6 else 0))
    for i in range(n):
        r, k = divmod(i, 5); x = 75 + k * 192; y = 790 + r * 150
        elephant(c, x, y, 86)
    return n

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf); L.set_time(t)
    if t < T_W:
        world(c, t)
        if t < 2.4:
            L.headline(c, "HOW BIG IS THIS ANIMAL?", 1560, 70, YEL, 1 - ease((t - 1.8) / 0.6))
        elif t < T_LEN:
            L.callout(c, "EVERYTHING ON", "THE SAME SCALE", 0, 1830, YEL, 1, 40)
        elif t < T_UP0 + 0.3:
            a = ease((t - T_LEN) / 0.4)
            L.headline(c, "30 METRES LONG", 560, 72, YEL, a)
            if t > T_LEN + 0.8: L.headline(c, "2 BUSES + AN ELEPHANT", 1380, 56, L.CYAN, ease((t - T_LEN - 0.8) / 0.4))
        elif t > T_UP1 - 0.6:
            L.headline(c, "STAND IT UP:", 1680, 56, YEL, ease((t - T_UP1 + 0.6) / 0.4))
            L.headline(c, "AS TALL AS 10 FLOORS", 1790, 56, L.CYAN, ease((t - T_UP1 - 0.2) / 0.4))
    elif t < T_END:
        L.endbg(c); lt = t - T_W
        text(c, "AND IT WEIGHS UP TO", 70, 300, WHITE)
        L.headline(c, "~180 TONNES", 470, 90, YEL, ease(lt / 0.4))
        n = elephant_grid(c, lt)
        text(c, f"= {n} ELEPHANTS" if n < 30 else "= 30 ELEPHANTS", 80, 1700, YEL if n >= 30 else WHITE)
        if lt > 3.4: text(c, "heavier than any dinosaur we know", 46, 1800, WHITE, a=ease((lt - 3.4) / 0.4))
    else:
        L.endbg(c); u = ease((t - T_END) / 0.35)
        L.headline(c, "NEXT: SCALE IT #4", 520, 84, YEL)
        text(c, "THE TALLEST TREE", 80, 720, WHITE); text(c, "ON EARTH", 80, 820, WHITE)
        c.save(); c.translate(W / 2, 1130); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1130)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1150, YEL, BG); c.restore()
        text(c, "a new true-to-scale comparison every day", 42, 1300, WHITE)
        text(c, "send this to someone who thinks", 44, 1520, YEL); text(c, "dinosaurs were bigger", 44, 1580, YEL)
    L.badge(c, int(os.environ.get("SCALE_EP", "3")))
    if not (T_UP1 - 0.6 < t < T_W): text(c, "@CRUSH.MULTIPLY", 34, 1895, (0.15, 0.13, 0.12) if t < T_W else (0.85, 0.85, 0.9))
    L.grain_all(c)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def audio(path):
    sr = 44100; n = int(TOTAL * sr); tt = np.arange(n) / sr; a = np.zeros(n)
    for f, v in ((73.4, .05), (110, .035), (146.8, .03), (174.6, .02)):     # deep, slow ocean pad
        a += v * np.sin(2 * np.pi * f * tt + 0.4 * np.sin(2 * np.pi * 0.07 * tt))
    a += 0.02 * np.sin(2 * np.pi * 0.25 * tt) * np.random.default_rng(1).standard_normal(n) * 0.5   # soft surf hiss
    rise = np.clip((tt - 0.3) / (T_LEN - 0.3), 0, 1); a += 0.025 * rise * np.sin(2 * np.pi * (220 + 260 * rise) * tt) * (tt < T_LEN)
    def add(t0, sig):
        i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=4):
        x = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * x) * np.exp(-decay * x)
    for t0 in (T_LEN, T_UP1, T_W, T_END): add(t0, tone(523, 1.0, .25) + tone(784, 1.0, .15))
    for i in range(30): add(T_W + 0.6 + i * 0.07, tone(880 + 20 * i, 0.12, .05, 20))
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
