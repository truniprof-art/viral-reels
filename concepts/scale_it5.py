"""N1 'SCALE IT #5': the biggest volcano in the solar system — Olympus Mons (Mars). Paper-collage look (D30b), one true-to-scale
scene + one continuous zoom + live tape (D25), motion from frame 0 (D34). Promise from Ep68 (#4) kept.
Facts (NASA / Wikipedia): Olympus Mons ~21.9 km above the Mars datum (≈22 km), ~600 km across, area ~300,000 km² (Italy ≈301,000 km²),
summit caldera ~3 km deep, basal escarpment cliffs up to several km; flanks very gentle — too big and too shallow to be seen whole
from the surface (the planet's curvature hides it). Everest 8,849 m. Jets cruise ~10–12 km. Everest stands in front only for scale (label says so).
World unit = metres. Usage: python3 scale_it5.py OUT.mp4 (SNAP=t1,t2 for stills); voice via voice_mix.py scale_it_5.json (Bill, D37)."""
import os, sys, math, subprocess, wave
import numpy as np, cairo
import scale_collage as L
from scale_look import everest, olw, sticker
from scale_it import text, plaque, ease, W, H, FPS, BG, YEL, WHITE, FONT

TOTAL = 33.6
T_TOP, T_WIDE, T_W, T_END = 12.6, 16.6, 22.4, 29.4
OM_H = 21900.0; OM_R = 300000.0; CLIFF = 5000.0
EV_X, EV_H = -16000.0, 8849.0
JET_H = 11000.0
MARS = (0.78, 0.42, 0.24); MARS_D = (0.56, 0.27, 0.15); MARS_HI = (0.88, 0.56, 0.33)

def lerp(a, b, u): return a + (b - a) * u

# (t, metres per px, world x at centre, screen y of ground)
KEYS = [(0.0, 6.4, -13500.0, 1640), (4.6, 7.6, -11500.0, 1700), (8.6, 9.4, -9000.0, 1720), (T_TOP, 14.5, -9500.0, 1760),
        (T_WIDE - 1.4, 14.5, -9500.0, 1760), (T_WIDE + 2.2, 620.0, 0.0, 1180), (T_W, 640.0, 0.0, 1180)]

def cam(t):
    for i, (k0, k1) in enumerate(zip(KEYS, KEYS[1:])):
        if t <= k1[0]:
            u = max(0.0, min(1.0, (t - k0[0]) / max(1e-6, k1[0] - k0[0])))
            u = 1 - (1 - u) ** 2 if i == 0 else ease(u)
            return (math.exp(lerp(math.log(k0[1]), math.log(k1[1]), u)), lerp(k0[2], k1[2], u), lerp(k0[3], k1[3], u))
    return KEYS[-1][1:]

def om_h(x):
    """Olympus Mons height (m) at horizontal offset x from the summit: cliff ring, gentle shield, summit caldera."""
    r = abs(x) / OM_R
    if r >= 1: return 0.0
    edge = min(1.0, (1 - r) / 0.012)                               # the basal escarpment
    h = CLIFF * edge + (OM_H - CLIFF) * (1 - r ** 1.15) * edge
    if abs(x) < 40000:                                             # caldera ~3 km deep
        h -= 3000 * (0.5 + 0.5 * math.cos(math.pi * abs(x) / 40000)) ** 2
    return h

def volcano(c, S, m):
    sc = 1 / m; lw = max(2, min(7, 3))
    xs = [-OM_R * 1.001] + [OM_R * (i / 400 * 2 - 1) for i in range(401)] + [OM_R * 1.001]
    def p(c):
        c.new_path(); c.move_to(*S(xs[0], 0))
        for x in xs: c.line_to(*S(x, om_h(x)))
        c.line_to(*S(xs[-1], 0)); c.close_path()
    p(c); c.set_source_rgb(*MARS); c.fill_preserve(); c.set_source_rgb(*L.INK); c.set_line_width(lw * 1.6); c.stroke()
    c.save(); p(c); c.clip()
    for k in range(1, 7):                                          # lava terraces (gentle stripes following the slope)
        f = k / 7; c.new_path(); first = True
        for x in xs[1:-1]:
            (c.move_to if first else c.line_to)(*S(x, om_h(x) * f)); first = False
        c.set_source_rgba(*MARS_D, 0.35); c.set_line_width(max(1.5, min(5, sc * 120))); c.stroke()
    c.new_path(); c.move_to(*S(-OM_R, 0))                          # lit left flank
    for x in xs[1:200]: c.line_to(*S(x, om_h(x)))
    for x in reversed(xs[1:200]): c.line_to(*S(x, om_h(x) * 0.82))
    c.close_path(); c.set_source_rgba(*MARS_HI, 0.45); c.fill()
    c.restore()

def jetline(c, S, m, a):
    if a <= 0: return
    y = S(0, JET_H)[1]; c.set_dash([22, 14]); c.set_source_rgba(*L.PAPER, a); c.set_line_width(4)
    c.move_to(0, y); c.line_to(W, y); c.stroke(); c.set_dash([])
    x0 = W * 0.30; s = 3.0                                          # plane icon (marker, not to scale)
    c.save(); c.translate(x0, y - 2); c.scale(s, s)
    c.new_path(); c.move_to(-26, 0); c.line_to(22, -3); c.curve_to(30, -3, 30, 3, 22, 3); c.line_to(-26, 3); c.close_path()
    c.move_to(-4, 0); c.line_to(-12, 14); c.line_to(-6, 14); c.line_to(8, 1); c.close_path()
    c.move_to(-4, 0); c.line_to(-12, -14); c.line_to(-6, -14); c.line_to(8, -1); c.close_path()
    c.move_to(-22, 0); c.line_to(-28, -9); c.line_to(-24, -9); c.line_to(-16, -1); c.close_path()
    c.set_source_rgba(*L.PAPER, a); c.fill_preserve(); c.set_source_rgba(*L.INK, a); c.set_line_width(0.8); c.stroke(); c.restore()

def vtape(c, x, g, m, top_m, a=1.0, w=44):
    if a <= 0: return
    y_top = max(-10, g - top_m / m)
    c.save(); c.translate(6, 7); c.set_source_rgba(0, 0, 0, 0.25 * a); c.rectangle(x, y_top, w, g - y_top); c.fill(); c.restore()
    c.set_source_rgba(*L.YEL, a); c.rectangle(x, y_top, w, g - y_top); c.fill()
    step = 1000.0 if m < 12 else 2000.0 if m < 40 else 5000.0; sp = step / m
    if sp < 18: return
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(28); k = 0
    while g - k * sp >= y_top - 0.5:
        yy = g - k * sp
        c.set_source_rgba(*L.INK, a); c.set_line_width(4); c.move_to(x + w, yy); c.line_to(x + w * 0.4, yy); c.stroke()
        lab_every = 2 if sp < 70 else 1
        if k > 0 and k % lab_every == 0 and 140 < yy < H - 60:
            s = f"{int(k * step / 1000)} km"; e = c.text_extents(s)
            c.set_source_rgba(*L.PAPER, a); L.torn_rect(c, x - e.width - 26, yy - 22, e.width + 18, 34, k * 7 + L.boil(), 2.5); c.fill()
            c.set_source_rgba(*L.INK, a); c.move_to(x - e.width - 17, yy + 6); c.show_text(s)
        k += 1

def hwidth(c, S, m, a):
    """horizontal width bar under the volcano (600 km)."""
    if a <= 0: return
    x0, y0 = S(-OM_R, 0); x1, _ = S(OM_R, 0); y = y0 + 90
    c.set_source_rgba(*L.YEL, a); c.rectangle(x0, y - 18, x1 - x0, 36); c.fill()
    c.set_source_rgba(*L.INK, a); c.set_line_width(4)
    for k in range(0, 7):
        xx = x0 + (x1 - x0) * k / 6; c.move_to(xx, y - 18); c.line_to(xx, y + 4); c.stroke()
    c.set_line_width(4); c.move_to(x0, y - 60); c.line_to(x0, y + 18); c.move_to(x1, y - 60); c.line_to(x1, y + 18); c.stroke()

def world(c, t):
    m, cx, gy = cam(t)
    S = lambda X, Y: (W / 2 + (X - cx) / m, gy - Y / m)
    L.blueprint(c)
    c.set_source_rgba(0.92, 0.62, 0.38, 0.38); c.rectangle(0, 0, W, H); c.fill()   # butterscotch Mars sky
    # ground
    L.torn_rect(c, -20, gy, W + 40, H - gy + 40, 21 + L.boil(), 5); c.set_source_rgb(*MARS_D); c.fill()
    L.halftone_in(c, lambda c: (c.new_path(), c.rectangle(-20, gy, W + 40, H - gy + 40)), (0, 0, 0), 0.12)
    va = ease(min(1, max(0, (t - 8.2) / 0.9)))                      # the volcano rises in behind ('Behind them...')
    if va > 0:
        c.save(); c.translate(0, (1 - va) * OM_H / m)
        L.cutout(c, lambda c: volcano(c, S, m), (0, 0, W, H), fringe=8); c.restore()
        L.torn_rect(c, -20, gy, W + 40, H - gy + 40, 21 + L.boil(), 5); c.set_source_rgb(*MARS_D); c.fill()
    # Everest in front, for scale
    ea = 1 - ease((t - T_WIDE - 0.6) / 1.0)
    ex = S(EV_X, 0)[0]; eh = EV_H / m
    if ea > 0.02 and -eh < ex < W + eh:
        L.cutout(c, lambda c: everest(c, ex, gy, eh), (ex - eh * 0.7, gy - eh - 10, eh * 1.4, eh + 20), fringe=6, a=ea)
    jetline(c, S, m, min(1, max(0, (t - 4.8) / 0.4)) * (1 - ease((t - T_WIDE + 0.4) / 0.5)))
    vtape(c, W - 74, gy, m, OM_H, min(1, max(0, (t - 0.6) / 0.4)) * (1 - ease((t - T_WIDE) / 0.6)))
    hwidth(c, S, m, ease((t - T_WIDE - 1.6) / 0.6))
    def lab(name, val, X, Y, a, dx=-60, dy=-30, size=36):
        if a <= 0: return
        x, y = S(X, Y); L.callout(c, name, val, x + dx, y + dy, WHITE, a, size, (x, y))
    lab("EVEREST", "8.8 km", EV_X, EV_H, min(1, max(0, (t - 0.7) / 0.4)) * (1 - ease((t - 8.4) / 0.5)), 60, -40, 40)
    if t > 4.8:
        a = min(1, (t - 4.8) / 0.4) * (1 - ease((t - 8.4) / 0.5))
        x, y = S(0, JET_H); L.callout(c, "JET CRUISING", "~11 km", 70, y - 110, WHITE, a, 34)
    if t > 8.6:
        a = min(1, (t - 8.6) / 0.4) * (1 - ease((t - T_TOP + 0.3) / 0.4))
        L.callout(c, "OLYMPUS MONS", "MARS", 260, 760, L.YEL, a, 40)
    if t > T_TOP - 0.2:
        a = min(1, (t - T_TOP + 0.2) / 0.4) * (1 - ease((t - T_WIDE + 0.6) / 0.4))
        x, y = S(-30000, OM_H - 150); L.callout(c, "SUMMIT", "≈ 22 km", 380, y - 150, WHITE, a, 40, (x, y))
    if t > T_WIDE + 1.8:
        a = ease((t - T_WIDE - 1.8) / 0.4)
        L.headline(c, "600 KM WIDE", 1420, 70, YEL, a)
        if t > T_WIDE + 3.0: L.headline(c, "≈ THE AREA OF ITALY", 1530, 52, L.CYAN, ease((t - T_WIDE - 3.0) / 0.4))
    return m

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf); L.set_time(t)
    if t < T_W:
        world(c, t)
        if t < 2.6:
            L.headline(c, "BIGGER THAN EVEREST?", 1790, 70, YEL, 1 - ease((t - 2.0) / 0.6))
        elif t < T_TOP - 0.4:
            L.callout(c, "SAME SCALE · EVEREST PLACED", "ON MARS FOR COMPARISON", 0, 1860, YEL, 1, 30)
        elif t < T_WIDE:
            a = ease((t - T_TOP + 0.4) / 0.4)
            L.headline(c, "22 KM HIGH", 900, 76, YEL, a)
            if t > T_TOP + 0.9: L.headline(c, "≈ 2.5 EVERESTS", 1010, 60, L.CYAN, ease((t - T_TOP - 0.9) / 0.4))
        else:
            a = ease((t - T_WIDE - 1.0) / 0.4)
            L.headline(c, "NOW ZOOM OUT", 330, 66, YEL, min(a, 1 - ease((t - T_WIDE - 3.4) / 0.5)))
            if t > T_WIDE + 3.2: L.headline(c, "STILL TRUE TO SCALE", 330, 58, YEL, ease((t - T_WIDE - 3.2) / 0.4))
    elif t < T_END:
        L.endbg(c); lt = t - T_W
        L.headline(c, "OLYMPUS MONS", 300, 88, YEL, ease(lt / 0.4))
        text(c, "a shield volcano on Mars", 46, 430, WHITE, a=ease((lt - 0.3) / 0.4))
        # tiny profile across the width: the slope is gentle
        def mini(c):
            S = lambda X, Y: (W / 2 + X / 600.0, 1000 - Y / 600.0 * 4)
            volcano(c, S, 600.0)
        L.cutout(c, mini, (W / 2 - 520, 1000 - 160, 1040, 190), fringe=5, a=ease((lt - 0.6) / 0.4))
        text(c, "height stretched 4× here", 32, 1070, (0.85, 0.85, 0.9), a=ease((lt - 0.6) / 0.4))
        if lt > 0.2:
            a = ease((lt - 0.2) / 0.4)
            L.headline(c, "SO GENTLE", 610, 66, L.CYAN, a); text(c, "you'd barely notice you're climbing", 42, 690, WHITE, a=a)
        if lt > 3.4:
            a = ease((lt - 3.4) / 0.4)
            L.headline(c, "TOO BIG TO SEE", 1260, 66, L.RED, a)
            text(c, "from anywhere on the ground,", 42, 1350, WHITE, a=a)
            text(c, "Mars curves part of it out of sight", 42, 1410, WHITE, a=a)
    else:
        L.endbg(c); u = ease((t - T_END) / 0.35)
        L.headline(c, "NEXT: SCALE IT #6", 470, 84, YEL)
        text(c, "THE GRAND CANYON", 70, 670, WHITE); text(c, "OF MARS", 70, 760, WHITE)
        text(c, "TOMORROW", 56, 860, L.CYAN)
        c.save(); c.translate(W / 2, 1130); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1130)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1150, YEL, BG); c.restore()
        text(c, "a new true-to-scale comparison every day", 42, 1300, WHITE)
        text(c, "what should we measure next?", 44, 1520, YEL)
    L.badge(c, int(os.environ.get("SCALE_EP", "5")))
    if t > T_W: text(c, "@CRUSH.MULTIPLY", 34, 1895, (0.85, 0.85, 0.9))
    L.grain_all(c)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def audio(path):
    sr = 44100; n = int(TOTAL * sr); tt = np.arange(n) / sr; a = np.zeros(n)
    for f, v in ((55.0, .06), (82.4, .04), (110.0, .03), (164.8, .018)):         # low, dry Martian pad
        a += v * np.sin(2 * np.pi * f * tt + 0.5 * np.sin(2 * np.pi * 0.05 * tt))
    a += 0.016 * np.random.default_rng(5).standard_normal(n) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.09 * tt))   # thin wind
    rise = np.clip(tt / T_TOP, 0, 1); a += 0.02 * rise * np.sin(2 * np.pi * (150 + 260 * rise) * tt) * (tt < T_TOP)
    wide = np.clip((tt - T_WIDE) / 2.2, 0, 1) * (tt < T_WIDE + 2.2); a += 0.03 * wide * np.sin(2 * np.pi * (420 - 300 * wide) * tt)
    def add(t0, sig):
        i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=4):
        x = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * x) * np.exp(-decay * x)
    for t0 in (4.8, 8.6, T_TOP, T_WIDE + 1.8, T_W, T_END): add(t0, tone(523, 1.0, .22) + tone(784, 1.0, .13))
    add(T_W + 3.4, tone(330, 0.6, .2, 6) + tone(311, 0.6, .15, 6))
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
