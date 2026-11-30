"""N1 'SCALE IT #2': the deepest hole ever dug — ONE true-to-scale cross-section and a continuous zoom-out.
Rule from Kolya's feedback on #1 (11-29): scale must be SEEN, not told — every object on the same ruler, side by side,
familiar references (person, bus, building, Eiffel, Burj, Everest, ocean), one camera move, a live scale bar.
Facts: Kola Superdeep Borehole SG-3 12,262 m deep (1989), ~23 cm wide; Everest 8,849 m; Challenger Deep ~10,935 m;
deepest mine (Mponeng, South Africa) ~4 km; Burj Khalifa 828 m; Eiffel Tower 330 m; bus ~12 m; person 1.8 m.
Earth as an NBA basketball (23.9 cm, callback to #1): 12,262 / 12,742,000 * 239 mm = 0.23 mm.
Usage: python3 scale_it2.py OUT.mp4 (SNAP=t1,t2 for stills); voice via voice_mix.py scale_it_2.json."""
import os, sys, math, subprocess, wave
import numpy as np, cairo
import scale_look
LOOK = os.environ.get('LOOK', 'collage')    # D30b 11-30: 'collage' (default) or 'blueprint'
if LOOK == 'collage':
    import scale_collage as L
else:
    L = scale_look
from scale_look import person, bus, building, eiffel, burj, everest
from scale_it import text, plaque, ease, basketball, dot, ring, dashed, W, H, FPS, BG, YEL, WHITE, BLUE, DIM, RED, GREEN, FONT

Z0, Z1 = 0.4, 22.0               # zoom-out window (s); D29 2026-11-29: zoom moves from frame 0 (was 3.0)
M0, M1 = 0.0045, 16.0            # metres per pixel at start / end
G0, G1 = 1250, 760               # ground line on screen at start / end
T_HOLD, T_BALL, T_END, TOTAL = 22.0, 27.2, 32.6, 37.5
HOLE, EVEREST, OCEAN, MINE = 12262, 8849, 10935, 4000
SKY = (0.06, 0.09, 0.19); SOIL = [(0.36, 0.25, 0.16), (0.30, 0.20, 0.13), (0.24, 0.16, 0.11), (0.19, 0.13, 0.10)]
HX = 210                         # hole x on screen

def cam(t):
    u = ease((t - Z0) / (Z1 - Z0)) if t > Z0 else 0.0
    m = math.exp(math.log(M0) + (math.log(M1) - math.log(M0)) * u)
    return m, G0 + (G1 - G0) * u

def label(c, s, size, x, y, col=WHITE, a=1.0):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); x = min(max(x, 20), W - 20 - e.width)
    c.set_source_rgba(0, 0, 0, 0.45 * a); c.rectangle(x - 10, y - size * 0.95, e.width + 20, size * 1.3); c.fill()
    c.set_source_rgba(*col, a); c.move_to(x, y); c.show_text(s)

def vis(hpx, lo=70, hi=1300):     # label alpha: readable size window
    return max(0.0, min(1.0, (hpx - lo) / 40, (hi - hpx) / 200 + 1))

def nice_bar(m):
    for v in (0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000):
        if v / m >= 160: return v
    return 5000

def world(c, t):
    """SCALE IT look (scale_look.py): blueprint sky, sticker landmarks, pebbled strata, yellow tape along the hole."""
    m, g = cam(t); px = lambda metres: metres / m
    L.blueprint(c, 0, g + 2)
    L.strata(c, g, 1 / m)
    # ocean column (deepest ocean on the same ruler)
    ox = 870; oh = px(OCEAN); a = max(0.0, min(1.0, (m - 1.5) / 1.5))
    if a:
        L.ocean(c, ox, g, 150, oh, a, t)
        L.callout(c, "DEEPEST OCEAN", "10,935 m", ox - 330, min(g + oh + 10, H - 250), L.CYAN, a, 34, (ox + 75, min(g + oh, H - 260)))
    # deepest mine marker
    my = g + px(MINE)
    if px(MINE) > 120 and my < H:
        a = min(1, (px(MINE) - 120) / 60); c.set_source_rgba(*YEL, a); c.set_line_width(5); c.set_dash([16, 10])
        c.move_to(HX, my); c.line_to(HX + 470, my); c.stroke(); c.set_dash([])
        L.callout(c, "DEEPEST MINE", "~4 km", HX + 130, my - 22, YEL, a, 34)
    # the hole (true width, min 8 px) with the signature yellow tape beside it
    hw = max(8, px(0.23)); hd = px(HOLE)
    c.set_source_rgb(0.01, 0.01, 0.02); c.rectangle(HX - hw / 2, g, hw, hd); c.fill()
    c.set_source_rgb(*L.INK); c.set_line_width(2); c.rectangle(HX - hw / 2, g, hw, hd); c.stroke()
    if t > 1.2: L.tape(c, HX + hw / 2 + 6, g, hd, m, 40, min(1, (t - 1.2) / 0.5))
    # above ground, true heights
    def land(c):
        everest(c, 640, g, px(EVEREST)); burj(c, 525, g, px(828)); eiffel(c, 430, g, px(330))
        building(c, 335, g, px(18), px(30)); bus(c, 262, g, px(12), px(3.2)); person(c, HX + px(0.9) + 40, g, px(1.8))
    if LOOK == 'collage': L.cutout(c, land, (0, 0, W, g + 4), fringe=7)
    else: land(c)
    for name, val, size, top, x, ax in (("YOU", "1.8 m", px(1.8), px(1.8), HX + px(0.9) + 120, HX + px(0.9) + 40),
                                        ("BUS", "12 m", px(12), px(3.2), 262 + px(6) + 40, 262 + px(6)),
                                        ("10 FLOORS", "30 m", px(30), px(30), 335 + 40, 335 + px(9)),
                                        ("EIFFEL TOWER", "330 m", px(330), px(330), 430 + 40, 430),
                                        ("BURJ KHALIFA", "828 m", px(828), px(828), 525 + 50, 525),
                                        ("EVEREST", "8,849 m", px(EVEREST), px(EVEREST), 700, 640)):
        a = vis(size)
        if a: L.callout(c, name, val, x, g - top - 40, WHITE, a, 36, (ax, g - top))
    if 1.2 < t < 6.5:
        L.callout(c, "THE HOLE", "23 cm wide", HX + 110, g + 150, YEL, min(1, (t - 1.2) / 0.4) * (1 - ease((t - 5.8) / 0.6)), 40, (HX + hw / 2, g + 120))
    if g + hd < H - 40:   # bottom of the hole in view
        a = min(1, (H - 40 - g - hd) / 80); c.set_source_rgba(*RED, a); c.new_path(); c.arc(HX, g + hd, 16, 0, 2 * math.pi); c.fill()
        L.callout(c, "THE HOLE", "12,262 m", HX + 120, g + hd + 20, RED, a, 50, (HX, g + hd))
    return m, g

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf)
    if LOOK == 'collage': L.set_time(t)
    if t < T_BALL:
        world(c, t)
        if t < 2.4:      # D29: one short line, gone by 2.4 s, the zoom is already moving under it
            L.headline(c, "HOW DEEP IS THIS HOLE?", 300, 72, YEL, 1 - ease((t - 1.8) / 0.6))
        elif t < T_HOLD:
            L.callout(c, "EVERYTHING ON", "THE SAME SCALE", 0, 1795, YEL, 1, 40)
        else:
            a = ease((t - T_HOLD) / 0.5)
            L.headline(c, "DEEPER THAN EVEREST IS TALL", 1700, 50, YEL, a)
            if t > T_HOLD + 1.8: L.headline(c, "AND DEEPER THAN THE OCEAN", 1810, 50, L.CYAN, ease((t - T_HOLD - 1.8) / 0.4))
    elif t < T_END:   # callback to #1: Earth as a basketball
        L.endbg(c); lt = t - T_BALL
        text(c, "IF EARTH WERE", 90, 270, WHITE); text(c, "A BASKETBALL…", 90, 380, YEL)
        r = 330; cx, cy = W / 2, 840
        c.new_path(); c.arc(cx, cy, r + 8, 0, 2 * math.pi); c.set_source_rgb(*L.INK); c.fill(); basketball(c, cx, cy, r, 0.2)
        a = ease((lt - 0.8) / 0.5)
        if a:   # magnifier on the surface point
            px_, py_ = cx, cy - r; ring(c, px_, py_, 30, YEL, 6)
            c.set_source_rgba(*YEL, a); c.set_line_width(5); c.move_to(px_ + 25, py_ + 20); c.line_to(760, 1330); c.stroke()
            c.save(); c.new_path(); c.arc(W / 2, 1460, 190, 0, 2 * math.pi); c.clip()
            c.set_source_rgb(0.95, 0.47, 0.13); c.paint(); scale_look.blueprint(c, 1270, 1390)
            c.set_source_rgb(0.01, 0.01, 0.02); c.rectangle(W / 2 - 6, 1390, 12, 70 * a); c.fill()
            c.restore(); ring(c, W / 2, 1460, 190, L.INK, 14); ring(c, W / 2, 1460, 190, YEL, 7)
            L.callout(c, "THE HOLE", "(magnified)", W / 2 + 200, 1450, YEL, a, 34, (W / 2 + 8, 1420))
        if lt > 2.0:
            L.headline(c, "0.23 mm DEEP", 1760, 66, YEL, ease((lt - 2.0) / 0.4))
            if lt > 2.4: text(c, "thinner than 3 sheets of paper", 46, 1860, WHITE, a=ease((lt - 2.4) / 0.4))
    else:
        L.endbg(c); u = ease((t - T_END) / 0.35)
        L.headline(c, "NEXT: SCALE IT #3", 560, 84, YEL)
        text(c, "THE BIGGEST ANIMAL", 76, 760, WHITE); text(c, "THAT EVER LIVED", 76, 860, WHITE)
        c.save(); c.translate(W / 2, 1170); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1170)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1190, YEL, BG); c.restore()
        text(c, "a new true-to-scale comparison every day", 42, 1340, WHITE)
    L.badge(c, int(os.environ.get("SCALE_EP", "2")))
    if t < T_BALL and LOOK == 'collage': text(c, "@CRUSH.MULTIPLY", 34, 1895, (0.15, 0.13, 0.12))
    elif t < T_END: text(c, "@CRUSH.MULTIPLY", 34, 1895, (0.85, 0.85, 0.9))
    if LOOK == 'collage': L.grain_all(c)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def audio(path):
    sr = 44100; n = int(TOTAL * sr); tt = np.arange(n) / sr; a = np.zeros(n)
    for f, v in ((98, .05), (146.8, .035), (196, .03), (233.1, .02)):
        a += v * np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 0.1 * tt))
    rise = np.clip((tt - Z0) / (Z1 - Z0), 0, 1); a += 0.03 * rise * np.sin(2 * np.pi * (300 + 500 * rise) * tt) * (tt < Z1)
    def add(t0, sig):
        i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=4):
        x = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * x) * np.exp(-decay * x)
    for t0 in (Z1, T_BALL, T_END): add(t0, tone(523, 1.0, .25) + tone(784, 1.0, .15))
    a = np.clip(a, -1, 1); w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 30000).astype(np.int16).tobytes()); w.close()

if __name__ == "__main__":
    out = sys.argv[1]
    if os.environ.get("SNAP"):
        import PIL.Image as I
        for ts in os.environ["SNAP"].split(","): I.fromarray(np.ascontiguousarray(frame(float(ts)))).save(f"{out}_{ts}.png")
        sys.exit()
    if os.environ.get("TIMES"):   # when each reference becomes readable (for voice timing)
        for nm, metres in (("person", 1.8), ("bus", 11), ("building", 30), ("eiffel", 330), ("burj", 828), ("mine", 4000), ("everest", EVEREST)):
            for k in range(0, 2200):
                tt = k / 100
                if metres / cam(tt)[0] < 700 and tt > Z0: print(nm, tt); break
        sys.exit()
    wav = out + ".bg.wav"; audio(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                         stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)): p.stdin.write(np.ascontiguousarray(frame(f / FPS)).tobytes())
    p.stdin.close(); p.wait(); print("total", TOTAL)
