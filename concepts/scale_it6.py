"""N1 'SCALE IT #6' — FINAL EPISODE (D41 finale day): Valles Marineris, the Grand Canyon of Mars, next to Earth's Grand Canyon.
Paper-collage look (D30b), one true-to-scale cross-section + one continuous zoom + live tape, then a length card. Promise from Ep76 kept.
No voice (D37 paused under D41). No new dated promises: the end card closes the series honestly.
Facts (NASA / Wikipedia): Grand Canyon ~1.857 km deep (just over a mile), ~6–29 km wide (drawn 10 km), ~446 km long.
Valles Marineris: more than 4,000 km long, up to ~200 km wide, up to ~7 km deep; NASA: it would stretch from New York to Los Angeles.
7 / 1.857 ≈ 3.8 → '≈ 4 Grand Canyons deep'; 4000 / 446 ≈ 9 → '≈ 9 Grand Canyons end to end'.
The Grand Canyon is PLACED next to it for comparison (label says so); profiles are simplified, depths/widths are to scale.
World unit = metres, y up, plateau = 0. Usage: python3 scale_it6.py OUT.mp4 (SNAP=t1,t2 for stills)."""
import os, sys, math, subprocess, wave
import numpy as np, cairo
import scale_collage as L
from scale_it import text, plaque, ease, W, H, FPS, BG, YEL, WHITE, FONT

TOTAL = 33.6
T_TOP, T_WIDE, T_W, T_END = 12.6, 16.6, 22.4, 29.4
GC_X, GC_D, GC_R = -110000.0, 1857.0, 5000.0
VM_D, VM_R, VM_WALL = 7000.0, 100000.0, 13000.0
MARS = (0.78, 0.42, 0.24); MARS_D = (0.56, 0.27, 0.15); MARS_HI = (0.88, 0.56, 0.33)
EARTH = (0.80, 0.50, 0.30); EARTH_D = (0.55, 0.30, 0.20)
SKY = (0.92, 0.62, 0.38)

def lerp(a, b, u): return a + (b - a) * u

KEYS = [(0.0, 8.0, -110000.0, 780), (4.6, 9.5, -109000.0, 740), (8.6, 16.0, -103000.0, 560), (T_TOP, 28.0, -98000.0, 460),
        (T_WIDE - 1.4, 28.0, -98000.0, 460), (T_WIDE + 2.2, 270.0, -10000.0, 860), (T_W, 280.0, -10000.0, 860)]

def cam(t):
    for i, (k0, k1) in enumerate(zip(KEYS, KEYS[1:])):
        if t <= k1[0]:
            u = max(0.0, min(1.0, (t - k0[0]) / max(1e-6, k1[0] - k0[0])))
            u = 1 - (1 - u) ** 2 if i == 0 else ease(u)
            return (math.exp(lerp(math.log(k0[1]), math.log(k1[1]), u)), lerp(k0[2], k1[2], u), lerp(k0[3], k1[3], u))
    return KEYS[-1][1:]

def gc_depth(x):
    """Grand Canyon: stepped terraces down to an inner gorge (simplified), 10 km rim to rim (real: ~6–29 km)."""
    r = abs(x - GC_X) / GC_R
    if r >= 1: return 0.0
    steps = [(1.0, 0.0), (0.72, 0.28), (0.45, 0.52), (0.22, 0.72), (0.08, 1.0)]
    d = 0.0
    for (r0, f0), (r1, f1) in zip(steps, steps[1:]):
        if r <= r0:
            u = (r0 - r) / (r0 - r1); u = max(0, min(1, u)); cliff = min(1, u / 0.35)
            d = f0 + (f1 - f0) * ease(cliff)
    return -GC_D * d

def vm_depth(x):
    """Valles Marineris: 13 km walls with spurs down to a 7 km floor, landslide humps on the floor."""
    a = abs(x)
    if a >= VM_R: return 0.0
    if a > VM_R - VM_WALL:
        u = (VM_R - a) / VM_WALL
        d = ease(u) + 0.04 * math.sin(u * 19) * (1 - u) * u * 4
    else:
        d = 1.0 - 0.07 * max(0, math.sin(x / 9000.0)) ** 2 - 0.05 * max(0, math.cos(x / 23000.0 + 1)) ** 3
    return -VM_D * min(1.0, max(0.0, d))

def surf(x): return gc_depth(x) + vm_depth(x)

def terrain(c, S, m):
    X0 = S.inv(-40); X1 = S.inv(W + 40); n = 900
    pts = [S(X0 + (X1 - X0) * i / n, surf(X0 + (X1 - X0) * i / n)) for i in range(n + 1)]
    def p(c):
        c.new_path(); c.move_to(-40, H + 40)
        for q in pts: c.line_to(*q)
        c.line_to(W + 40, H + 40); c.close_path()
    p(c); c.set_source_rgb(*MARS_D); c.fill()
    L.halftone_in(c, p, (0, 0, 0), 0.12)
    c.save(); p(c); c.clip()
    for k in range(1, 9):                                          # rock layers parallel to the plateau
        y = S(0, -k * 1000.0)[1]
        if y < H: c.set_source_rgba(*MARS, 0.25); c.rectangle(-10, y, W + 20, max(2, 380 / m)); c.fill()
    # the Grand Canyon's rock (Earth) tinted differently
    gx0 = S(GC_X - GC_R, 0)[0]; gx1 = S(GC_X + GC_R, 0)[0]
    c.set_source_rgba(*EARTH, 0.55); c.rectangle(gx0, S(0, 0)[1] - 2, gx1 - gx0, GC_D / m + 30 / max(1, m / 8)); c.fill()
    c.restore()
    c.new_path(); c.move_to(*pts[0])
    for q in pts[1:]: c.line_to(*q)
    c.set_source_rgb(*L.INK); c.set_line_width(5); c.stroke()

def dtape(c, x, g, m, depth_m, a=1.0, w=44, left=False):
    """yellow tape hanging DOWN from the rim, ticks every km."""
    if a <= 0: return
    y_bot = g + depth_m / m
    c.save(); c.translate(6, 7); c.set_source_rgba(0, 0, 0, 0.25 * a); c.rectangle(x, g, w, y_bot - g); c.fill(); c.restore()
    c.set_source_rgba(*L.YEL, a); c.rectangle(x, g, w, y_bot - g); c.fill()
    sp = 1000.0 / m
    if sp < 14: return
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(26); k = 1
    while k * 1000.0 <= depth_m + 1:
        yy = g + k * sp
        c.set_source_rgba(*L.INK, a); c.set_line_width(4); c.move_to(x, yy); c.line_to(x + w * 0.6, yy); c.stroke()
        if sp > 34 or k % 2 == 0:
            s = f"{k} km"; e = c.text_extents(s)
            lx = x - e.width - 26 if left else x + w + 8
            c.set_source_rgba(*L.PAPER, a); L.torn_rect(c, lx, yy - 20, e.width + 18, 32, k * 7 + L.boil(), 2.5); c.fill()
            c.set_source_rgba(*L.INK, a); c.move_to(lx + 9, yy + 6); c.show_text(s)
        k += 1

def hbar(c, x0, x1, y, a, ticks=4):
    if a <= 0: return
    c.set_source_rgba(*L.YEL, a); c.rectangle(x0, y - 16, x1 - x0, 32); c.fill()
    c.set_source_rgba(*L.INK, a); c.set_line_width(4)
    for k in range(ticks + 1):
        xx = x0 + (x1 - x0) * k / ticks; c.move_to(xx, y - 16); c.line_to(xx, y + 2); c.stroke()
    c.move_to(x0, y - 50); c.line_to(x0, y + 16); c.move_to(x1, y - 50); c.line_to(x1, y + 16); c.stroke()

class _S:
    def __init__(s, m, cx, gy): s.m, s.cx, s.gy = m, cx, gy
    def __call__(s, X, Y): return (W / 2 + (X - s.cx) / s.m, s.gy - Y / s.m)
    def inv(s, px): return s.cx + (px - W / 2) * s.m

def world(c, t):
    m, cx, gy = cam(t); S = _S(m, cx, gy)
    L.blueprint(c)
    c.set_source_rgba(*SKY, 0.38); c.rectangle(0, 0, W, H); c.fill()
    terrain(c, S, m)
    # depth tapes
    gcx = S(GC_X, 0)[0]
    dtape(c, gcx - 20, gy, m, GC_D, 1.0 * (1 - ease((t - T_WIDE) / 0.6)), w=40)
    vx = min(W - 60, S(-VM_R + VM_WALL + 1500, 0)[0])
    dtape(c, vx, gy, m, VM_D, min(1, max(0, (t - 8.8) / 0.4)) * (1 - ease((t - T_WIDE) / 0.6)), left=True)
    if t < T_W:
        if True:
            a = 1.0 * (1 - ease((t - 8.4) / 0.5))
            x, y = S(GC_X, -GC_D); L.callout(c, "GRAND CANYON", "1.8 km deep", 60, gy - 220, L.YEL, a, 40, (x, y))
        if t > 4.8:
            a = min(1, (t - 4.8) / 0.4) * (1 - ease((t - 8.4) / 0.5))
            L.callout(c, "SAME DEPTH AS", "~5 EMPIRE STATES", 60, gy - 120, L.WHITE, a, 32)
        if t > 8.9:
            a = min(1, (t - 8.9) / 0.4) * (1 - ease((t - T_WIDE + 0.6) / 0.4))
            x, y = S(-VM_R + VM_WALL + 9000, -VM_D)
            L.callout(c, "VALLES MARINERIS", "MARS", 300, gy - 200, L.RED, a, 40, (x, y))
        if t > T_TOP - 0.3:
            a = min(1, (t - T_TOP + 0.3) / 0.4) * (1 - ease((t - T_WIDE + 0.6) / 0.4))
            L.headline(c, "7 KM DEEP", 1290, 76, YEL, a)
            if t > T_TOP + 0.9: L.headline(c, "≈ 4 GRAND CANYONS DEEP", 1410, 60, L.CYAN, min(a, ease((t - T_TOP - 0.9) / 0.4)))
        if t > T_WIDE + 1.6:
            a = ease((t - T_WIDE - 1.6) / 0.6)
            x0 = S(-VM_R, 0)[0]; x1 = S(VM_R, 0)[0]; hbar(c, x0, x1, gy + 140, a)
            L.headline(c, "UP TO 200 KM WIDE", 1160, 64, YEL, a)
            if t > T_WIDE + 2.6:
                a2 = ease((t - T_WIDE - 2.6) / 0.4); x, y = S(GC_X, 0)
                L.callout(c, "GRAND CANYON", "here", 40, gy - 170, L.WHITE, a2, 34, (x, y + 6))
    return m

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf); L.set_time(t)
    if t < T_W:
        world(c, t)
        if t < 2.8:
            L.headline(c, "THE GRAND CANYON IS SMALL?", 1700, 66, YEL, 1 - ease((t - 2.2) / 0.6))
        elif t < T_TOP - 0.4:
            L.callout(c, "SAME SCALE · GRAND CANYON PLACED", "ON MARS FOR COMPARISON", 0, 1860, YEL, 1, 28)
        elif t > T_WIDE - 0.2:
            a = ease((t - T_WIDE + 0.2) / 0.4)
            L.headline(c, "NOW ZOOM OUT", 360, 66, YEL, min(a, 1 - ease((t - T_WIDE - 2.6) / 0.5)))
            if t > T_WIDE + 2.4: L.headline(c, "STILL TRUE TO SCALE", 360, 58, YEL, ease((t - T_WIDE - 2.4) / 0.4))
    elif t < T_END:
        L.endbg(c); lt = t - T_W
        L.headline(c, "AND HOW LONG?", 280, 80, YEL, ease(lt / 0.4))
        x0 = 70; full = W - 140
        c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        # Grand Canyon length bar
        a = ease((lt - 0.4) / 0.4)
        if a > 0:
            text(c, "GRAND CANYON", 40, 520, WHITE, x=x0, a=a)
            gw = full * 446 / 4000; L.torn_rect(c, x0, 550, gw * ease((lt - 0.4) / 0.6), 54, 11 + L.boil(), 3)
            c.set_source_rgba(*EARTH, a); c.fill(); text(c, "446 km", 38, 593, WHITE, x=x0 + gw + 24, a=a)
        if lt > 1.4:
            u = ease((lt - 1.4) / 2.2); a = ease((lt - 1.4) / 0.3)
            text(c, "VALLES MARINERIS (MARS)", 40, 760, WHITE, x=x0, a=a)
            L.torn_rect(c, x0, 790, max(4, full * u), 54, 13 + L.boil(), 3); c.set_source_rgba(*L.RED, a); c.fill()
            # GC-length ticks along the Mars bar: 9 copies
            c.set_source_rgba(*L.INK, a); c.set_line_width(3)
            for k in range(1, 9):
                xx = x0 + full * 446 / 4000 * k
                if xx < x0 + full * u: c.move_to(xx, 790); c.line_to(xx, 844); c.stroke()
            km = int(round(4000 * u / 50) * 50)
            text(c, f"{km:,} km" if u < 0.999 else "> 4,000 km", 56, 940, YEL, a=a)
        if lt > 3.9:
            a = ease((lt - 3.9) / 0.4)
            L.headline(c, "≈ 9 GRAND CANYONS", 1150, 60, L.CYAN, a)
            text(c, "end to end", 42, 1240, WHITE, a=a)
        if lt > 4.9:
            a = ease((lt - 4.9) / 0.4)
            L.headline(c, "NEW YORK → LOS ANGELES", 1440, 54, YEL, a)
            text(c, "that's how far it would stretch on Earth", 38, 1530, WHITE, a=a)
    else:
        L.endbg(c); u = ease((t - T_END) / 0.35)
        L.headline(c, "SCALE IT: FINAL EPISODE", 420, 70, YEL)
        text(c, "6 true-to-scale episodes · season over", 40, 560, WHITE)
        text(c, "thanks for measuring with us", 40, 620, (0.85, 0.85, 0.9))
        c.save(); c.translate(W / 2, 1000); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1000)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1020, YEL, BG); c.restore()
        text(c, "daily satisfying physics simulations", 42, 1180, WHITE)
        text(c, "continue — new one every few hours", 42, 1240, WHITE)
    L.badge(c, int(os.environ.get("SCALE_EP", "6")))
    if t > T_W: text(c, "@CRUSH.MULTIPLY", 34, 1895, (0.85, 0.85, 0.9))
    L.grain_all(c)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def audio(path):
    sr = 44100; n = int(TOTAL * sr); tt = np.arange(n) / sr; a = np.zeros(n)
    for f, v in ((49.0, .06), (73.4, .04), (98.0, .03), (146.8, .018)):          # low, dry pad (different key from #5)
        a += v * np.sin(2 * np.pi * f * tt + 0.5 * np.sin(2 * np.pi * 0.06 * tt))
    a += 0.016 * np.random.default_rng(6).standard_normal(n) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.08 * tt))
    fall = np.clip((tt - 8.6) / 4.0, 0, 1) * (tt < T_TOP); a += 0.025 * fall * np.sin(2 * np.pi * (420 - 300 * fall) * tt)  # the drop
    wide = np.clip((tt - T_WIDE) / 2.2, 0, 1) * (tt < T_WIDE + 2.2); a += 0.03 * wide * np.sin(2 * np.pi * (180 + 260 * wide) * tt)
    grow = np.clip((tt - T_W - 1.4) / 2.2, 0, 1) * (tt < T_W + 3.6) * (tt > T_W + 1.4); a += 0.022 * grow * np.sin(2 * np.pi * (220 + 330 * grow) * tt)
    def add(t0, sig):
        i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=4):
        x = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * x) * np.exp(-decay * x)
    for t0 in (0.6, 8.9, T_TOP, T_WIDE + 1.6, T_W, T_W + 3.9, T_W + 4.9): add(t0, tone(494, 1.0, .22) + tone(740, 1.0, .13))
    add(T_END, tone(392, 1.4, .22, 2.5) + tone(494, 1.4, .16, 2.5) + tone(587, 1.4, .13, 2.5))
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
