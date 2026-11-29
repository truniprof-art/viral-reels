"""N1 'SCALE IT #2': the deepest hole ever dug — ONE true-to-scale cross-section and a continuous zoom-out.
Rule from Kolya's feedback on #1 (11-29): scale must be SEEN, not told — every object on the same ruler, side by side,
familiar references (person, bus, building, Eiffel, Burj, Everest, ocean), one camera move, a live scale bar.
Facts: Kola Superdeep Borehole SG-3 12,262 m deep (1989), ~23 cm wide; Everest 8,849 m; Challenger Deep ~10,935 m;
deepest mine (Mponeng, South Africa) ~4 km; Burj Khalifa 828 m; Eiffel Tower 330 m; bus ~12 m; person 1.8 m.
Earth as an NBA basketball (23.9 cm, callback to #1): 12,262 / 12,742,000 * 239 mm = 0.23 mm.
Usage: python3 scale_it2.py OUT.mp4 (SNAP=t1,t2 for stills); voice via voice_mix.py scale_it_2.json."""
import os, sys, math, subprocess, wave
import numpy as np, cairo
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

def person(c, x, g, h):
    c.set_source_rgb(*WHITE); r = h * 0.11
    c.new_path(); c.arc(x, g - h + r, r, 0, 2 * math.pi); c.fill()
    c.rectangle(x - h * 0.13, g - h + 2.2 * r, h * 0.26, h * 0.45); c.fill()
    c.rectangle(x - h * 0.12, g - h * 0.33, h * 0.09, h * 0.33); c.fill(); c.rectangle(x + h * 0.03, g - h * 0.33, h * 0.09, h * 0.33); c.fill()

def bus(c, x, g, L, h):
    c.set_source_rgb(0.95, 0.75, 0.15); c.rectangle(x, g - h, L, h * 0.85); c.fill()
    c.set_source_rgb(0.15, 0.2, 0.3)
    for i in range(5): c.rectangle(x + L * (0.06 + i * 0.18), g - h * 0.9, L * 0.13, h * 0.3); c.fill()
    for wx in (0.18, 0.8): c.new_path(); c.arc(x + L * wx, g - h * 0.15, h * 0.15, 0, 2 * math.pi); c.fill()

def building(c, x, g, w, h):
    c.set_source_rgb(0.45, 0.5, 0.62); c.rectangle(x, g - h, w, h); c.fill()
    c.set_source_rgb(0.9, 0.85, 0.5)
    if h > 40:
        for fl in range(10):
            for j in range(3): c.rectangle(x + w * (0.12 + j * 0.3), g - h + h * (0.04 + fl * 0.095), w * 0.16, h * 0.05); c.fill()

def eiffel(c, x, g, h):
    b = h * 0.38; c.set_source_rgb(0.72, 0.52, 0.3); c.new_path()
    c.move_to(x - b / 2, g); c.curve_to(x - b * 0.25, g - h * 0.3, x - h * 0.02, g - h * 0.7, x, g - h)
    c.curve_to(x + h * 0.02, g - h * 0.7, x + b * 0.25, g - h * 0.3, x + b / 2, g); c.line_to(x + b * 0.3, g)
    c.curve_to(x + b * 0.15, g - h * 0.1, x - b * 0.15, g - h * 0.1, x - b * 0.3, g); c.close_path(); c.fill()

def burj(c, x, g, h):
    c.set_source_rgb(0.75, 0.82, 0.9); w = h * 0.09
    for i, (fw, fh) in enumerate([(1, .35), (.7, .55), (.45, .72), (.25, .85), (.08, 1.0)]):
        c.rectangle(x - w * fw / 2, g - h * fh, w * fw, h * fh); c.fill()

def everest(c, x, g, h):
    hw = h * 0.55; c.set_source_rgb(0.5, 0.52, 0.58); c.new_path(); c.move_to(x - hw, g); c.line_to(x, g - h); c.line_to(x + hw, g); c.close_path(); c.fill()
    c.set_source_rgb(0.95, 0.96, 1.0); c.new_path(); c.move_to(x, g - h); c.line_to(x - hw * 0.25, g - h * 0.75)
    c.line_to(x - hw * 0.08, g - h * 0.8); c.line_to(x + hw * 0.05, g - h * 0.72); c.line_to(x + hw * 0.25, g - h * 0.75); c.close_path(); c.fill()

def nice_bar(m):
    for v in (0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000):
        if v / m >= 160: return v
    return 5000

def world(c, t):
    m, g = cam(t); px = lambda metres: metres / m
    c.set_source_rgb(*SKY); c.rectangle(0, 0, W, g); c.fill()
    for i, col in enumerate(SOIL):     # strata (fixed depths in metres)
        y0 = g + px(i * 3000); c.set_source_rgb(*col); c.rectangle(0, y0, W, H - y0 if i == 3 else px(3000) + 1); c.fill()
    # ocean column (deepest ocean depth on the same ruler)
    ox = 860; oh = px(OCEAN); a = max(0.0, min(1.0, (m - 1.5) / 1.5))
    c.set_source_rgba(0.15, 0.4, 0.8, a); c.rectangle(ox, g, 150, oh); c.fill()
    if a: label(c, "DEEPEST OCEAN", 34, ox - 40, min(g + oh - 60, H - 120), WHITE, a); label(c, "10,935 m", 44, ox - 40, min(g + oh - 10, H - 70), YEL, a)
    # mine marker
    my = g + px(MINE)
    if px(MINE) > 120 and my < H:
        a = min(1, (px(MINE) - 120) / 60); c.set_source_rgba(*YEL, a); c.set_line_width(4); c.set_dash([14, 10]); c.move_to(HX, my); c.line_to(HX + 330, my); c.stroke(); c.set_dash([])
        label(c, "DEEPEST MINE ~4 km", 36, HX + 40, my - 14, YEL, a)
    # the hole (true width, min 6 px)
    hw = max(6, px(0.23)); hd = px(HOLE); c.set_source_rgb(0.02, 0.02, 0.03); c.rectangle(HX - hw / 2, g, hw, hd); c.fill()
    # above ground, true heights
    everest(c, 640, g, px(EVEREST)); burj(c, 520, g, px(828)); eiffel(c, 420, g, px(330))
    building(c, 330, g, px(18), px(30)); bus(c, 255, g, px(12), px(3.2)); person(c, HX + 0.6 / m + px(0.3), g, px(1.8))
    # labels
    for name, size, top, x in (("YOU · 1.8 m", px(1.8), px(1.8), HX + px(0.5) + 60), ("BUS · 12 m", px(12), px(3.2), 255 + px(6)),
                               ("10 FLOORS · 30 m", px(30), px(30), 330), ("EIFFEL · 330 m", px(330), px(330), 420),
                               ("BURJ KHALIFA · 828 m", px(828), px(828), 520), ("EVEREST · 8,849 m", px(EVEREST), px(EVEREST) - 60, 760)):
        a = vis(size)
        if a: label(c, name, 40, x - 60, g - top - 24, WHITE, a)
    if t >= 6.5: label(c, "< THE HOLE", 36, HX + 16, g + 120, YEL, min(1, (t - 6.5) / 0.5))
    if t < 6.5: label(c, "THE HOLE · 23 cm WIDE", 40, HX + 30, g + 70, YEL, 1 - ease((t - 5.5) / 0.6))
    if g + hd < H - 40:   # bottom of the hole in view
        a = min(1, (H - 40 - g - hd) / 80); c.set_source_rgba(*RED, a); c.new_path(); c.arc(HX, g + hd, 14, 0, 2 * math.pi); c.fill()
        label(c, "HOLE · 12,262 m", 52, HX + 30, g + hd + 18, RED, a)
    # depth readout of what is on screen + scale bar
    v = nice_bar(m); c.set_source_rgb(*WHITE); c.rectangle(40, 1835, v / m, 10); c.fill()
    label(c, (f"{v:g} m" if v < 1000 else f"{v / 1000:g} km"), 34, 40, 1820, WHITE)
    return m, g

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf)
    if t < T_BALL:
        world(c, t)
        if t < 2.4:      # D29: one short line, gone by 2.4 s, the zoom is already moving under it
            a = 1 - ease((t - 1.8) / 0.6)
            c.set_source_rgba(*BG, 0.85 * a); c.rectangle(0, 170, W, 150); c.fill()
            text(c, "HOW DEEP IS THIS HOLE?", 70, 268, YEL, a=a)
        elif t < T_HOLD:
            plaque(c, "EVERYTHING ON THE SAME SCALE", 44, 1790, WHITE, BG)
        else:
            a = ease((t - T_HOLD) / 0.5)
            plaque(c, "DEEPER THAN EVEREST IS TALL", 50, 1715, YEL, BG, a=a)
            if t > T_HOLD + 1.8: plaque(c, "AND DEEPER THAN THE OCEAN", 50, 1805, BLUE, WHITE, a=ease((t - T_HOLD - 1.8) / 0.4))
    elif t < T_END:   # callback to #1: Earth as a basketball
        c.set_source_rgb(*BG); c.paint(); lt = t - T_BALL
        text(c, "IF EARTH WERE", 90, 230, WHITE); text(c, "A BASKETBALL…", 90, 340, YEL)
        r = 330; cx, cy = W / 2, 820; basketball(c, cx, cy, r, 0.2)
        a = ease((lt - 0.8) / 0.5)
        if a:   # magnifier on the surface point
            px_, py_ = cx, cy - r; ring(c, px_, py_, 30, YEL, 5)
            c.set_source_rgba(*YEL, a); c.set_line_width(4); c.move_to(px_ + 25, py_ + 20); c.line_to(760, 1330); c.stroke()
            c.save(); c.new_path(); c.arc(W / 2, 1460, 190, 0, 2 * math.pi); c.clip()
            c.set_source_rgb(0.95, 0.47, 0.13); c.paint(); c.set_source_rgb(*SKY); c.rectangle(0, 1270, W, 120); c.fill()
            c.set_source_rgb(0.02, 0.02, 0.03); c.rectangle(W / 2 - 5, 1390, 10, 70 * a); c.fill(); c.restore(); ring(c, W / 2, 1460, 190, YEL, 6)
            c.set_source_rgba(*WHITE, a); c.set_line_width(4); c.move_to(W / 2 + 14, 1440); c.line_to(W / 2 + 230, 1440); c.stroke()
            label(c, "THE HOLE", 40, W / 2 + 240, 1430, WHITE, a); label(c, "(magnified)", 30, W / 2 + 240, 1475, DIM, a)
        if lt > 2.0: text(c, "the hole would be 0.23 mm deep", 50, 1735, WHITE, a=ease((lt - 2.0) / 0.4)); text(c, "thinner than 3 sheets of paper", 46, 1810, DIM, a=ease((lt - 2.4) / 0.4))
    else:
        c.set_source_rgb(*BG); c.paint(); u = ease((t - T_END) / 0.35)
        text(c, "SCALE IT #3", 110, 560, YEL); text(c, "NEXT:", 80, 690, WHITE)
        text(c, "THE BIGGEST ANIMAL", 76, 830, WHITE); text(c, "THAT EVER LIVED", 76, 930, WHITE)
        c.save(); c.translate(W / 2, 1170); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1170)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1190, YEL, BG); c.restore()
        text(c, "a new mind-bending scale every day", 46, 1340, WHITE)
    if t < T_END: text(c, "@CRUSH.MULTIPLY", 34, 1895, (0.75, 0.75, 0.8))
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
