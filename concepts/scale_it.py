"""N1 'SCALE IT' niche (D23): voiced 2D scale facts with TRUE numbers. Own vector graphics (pycairo) + synthesised sfx.
Usage: python3 scale_it.py OUT.mp4   (silent video + synth music/sfx; voice is added with voice_mix.py and scale_it_1.json)
#1 'If the Sun were a basketball' — numbers from NASA NSSDCA planetary fact sheets, basketball d = 23.9 cm (NBA, 29.5 in circumference):
 scale = 0.239 m / 1,391,400 km -> Earth 2.2 mm @ 25.7 m, Moon 0.6 mm @ 6.6 cm from Earth, Jupiter 2.4 cm @ 134 m,
 Neptune 8.5 mm @ 772 m, Proxima Centauri (0.154 R_sun, 4.25 ly) 3.7 cm @ ~6,900 km. NBA court 28.65 m. London-New York 5,570 km."""
import os, sys, math, random, subprocess, wave
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
BG = (0.05, 0.07, 0.15); YEL = (1.0, 0.80, 0.15); WHITE = (0.97, 0.96, 0.92); ORANGE = (0.95, 0.47, 0.13)
BLUE = (0.25, 0.62, 0.98); DIM = (0.55, 0.60, 0.75); RED = (0.95, 0.25, 0.28); GREEN = (0.35, 0.85, 0.50)
FONT = "Poppins"
# scene starts (s)
S = [0.0, 3.4, 7.2, 11.6, 16.0, 19.6, 26.4, 34.0, 35.7]; TOTAL = 40.6
rng = random.Random(3)
STARS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 3.2), rng.uniform(0.15, 0.6)) for _ in range(160)]

def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)

def text(c, s, size, y, col=WHITE, x=None, a=1.0, weight=cairo.FONT_WEIGHT_BOLD):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); c.set_font_size(size)
    e = c.text_extents(s); xx = (W - e.width) / 2 - e.x_bearing if x is None else x
    c.set_source_rgba(*col, a); c.move_to(xx, y); c.show_text(s); return e

def plaque(c, s, size, y, bg=YEL, fg=BG, pad=28, a=1.0):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); w = e.width + 2 * pad; h = size * 1.35
    c.set_source_rgba(*bg, a); c.rectangle((W - w) / 2, y - h * 0.78, w, h); c.fill(); text(c, s, size, y, fg, a=a)

def basketball(c, x, y, r, rot=0.0):
    c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgb(*ORANGE); c.fill()
    c.save(); c.translate(x, y); c.rotate(rot); c.set_source_rgb(0.12, 0.06, 0.03); c.set_line_width(max(1.5, r * 0.045))
    c.new_path(); c.arc(0, 0, r, 0, 2 * math.pi); c.stroke()
    c.move_to(-r, 0); c.line_to(r, 0); c.stroke(); c.move_to(0, -r); c.line_to(0, r); c.stroke()
    for sx in (-1, 1):
        c.new_path(); c.arc(sx * r * 1.55, 0, r * 1.15, math.pi - 0.72 if sx > 0 else -0.72, math.pi + 0.72 if sx > 0 else 0.72); c.stroke()
    c.restore()

def dot(c, x, y, r, col):
    c.new_path(); c.arc(x, y, max(r, 0.8), 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()

def earth(c, x, y, r):
    dot(c, x, y, r, BLUE)
    if r > 20:
        c.save(); c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); c.clip(); c.set_source_rgb(*GREEN)
        for (dx, dy, rr) in [(-0.35, -0.25, 0.38), (0.3, 0.1, 0.3), (0.05, 0.55, 0.22), (-0.5, 0.35, 0.18)]:
            c.new_path(); c.arc(x + dx * r, y + dy * r, rr * r, 0, 2 * math.pi); c.fill()
        c.restore()

def ring(c, x, y, r, col=WHITE, lw=6):
    c.new_path(); c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgb(*col); c.set_line_width(lw); c.stroke()

def dashed(c, x0, y0, x1, y1, col=WHITE, lw=5, u=1.0):
    c.set_source_rgb(*col); c.set_line_width(lw); c.set_dash([18, 14]); c.move_to(x0, y0); c.line_to(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u); c.stroke(); c.set_dash([])

def scene(t):
    for k in range(len(S) - 1, -1, -1):
        if t >= S[k]: return k, t - S[k]

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf)
    c.set_source_rgb(*BG); c.paint()
    for (x, y, r, a) in STARS:
        c.new_path(); c.arc(x, (y + t * 6) % H, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, a * (0.7 + 0.3 * math.sin(t * 2 + x))); c.fill()
    k, lt = scene(t)
    if k == 0:   # hook — visible from frame 1
        text(c, "IF THE SUN", 120, 330, WHITE); text(c, "WERE A BASKETBALL…", 84, 450, YEL)
        r = 300 + 12 * math.sin(lt * 3); basketball(c, W / 2, 1060, r, lt * 0.4)
        plaque(c, "SCALE IT #1", 50, 1600, WHITE, BG)
        text(c, "real NASA numbers", 40, 1690, DIM)
    elif k == 1:  # Earth = 2 mm
        u = ease(lt / 0.5)
        basketball(c, W / 2 - 120 * u, 760, 300 - 60 * u, lt * 0.3)
        ex, ey = 880, 1200; dot(c, ex, ey, 2.7, BLUE)          # true-ish size relative to a 480 px ball (2.2 mm vs 239 mm)
        if lt > 0.6:
            a = ease((lt - 0.6) / 0.4); ring(c, ex, ey, 26 + 10 * (1 - a), YEL, 5)
            c.set_source_rgba(*YEL, a); c.set_line_width(4); c.move_to(ex - 20, ey + 22); c.line_to(640, 1380); c.stroke()
            c.new_path(); c.arc(540, 1460, 120, 0, 2 * math.pi); c.set_source_rgba(0.1, 0.13, 0.25, a); c.fill(); ring(c, 540, 1460, 120, YEL, 5)
            earth(c, 540, 1460, 80 * a)
        text(c, "EARTH =", 96, 300, WHITE); text(c, "2 mm", 150, 450, BLUE)
        if lt > 1.4: text(c, "smaller than a peppercorn", 50, 1700, DIM, a=ease((lt - 1.4) / 0.4))
    elif k == 2:  # guess
        text(c, "HOW FAR AWAY", 104, 330, WHITE); text(c, "IS EARTH?", 104, 460, YEL)
        basketball(c, 200, 900, 120, lt * 0.3); dot(c, 880, 900, 3, BLUE); ring(c, 880, 900, 24, YEL, 4)
        dashed(c, 340, 900, 850, 900, DIM, 4, ease(lt / 0.8))
        opts = ["1 m", "8 m", "26 m"]; rev = lt > 3.2
        for n, o in enumerate(opts):
            a = ease((lt - 0.4 - 0.25 * n) / 0.3)
            if a <= 0: continue
            x = 105 + n * 300; good = (n == 2)
            col = (GREEN if good else (0.3, 0.33, 0.45)) if rev else WHITE
            c.set_source_rgba(*col, a); c.rectangle(x, 1150, 270, 150); c.fill()
            text(c, "ABC"[n] + ")", 40, 1195, BG, x=x + 16, a=a); text(c, o, 76, 1265, BG, x=x + 60 - (12 if len(o) > 3 else 0), a=a)
        if not rev:
            left = 3.2 - lt; text(c, str(max(1, math.ceil(left))), 120, 1520, RED if left < 1.2 else WHITE)
            text(c, "guess before it reveals", 46, 1640, DIM)
        else:
            plaque(c, "26 METRES", 90, 1530, GREEN, BG)
    elif k == 3:  # court
        text(c, "26 m AWAY", 120, 300, GREEN); text(c, "almost a full NBA court (28.7 m)", 46, 400, WHITE)
        cx0, cx1, cy0, cy1 = 200, 880, 520, 1720      # court drawn vertically, 28.65 m long
        c.set_source_rgb(0.55, 0.33, 0.16); c.rectangle(cx0, cy0, cx1 - cx0, cy1 - cy0); c.fill()
        c.set_source_rgb(*WHITE); c.set_line_width(5); c.rectangle(cx0, cy0, cx1 - cx0, cy1 - cy0); c.stroke()
        c.move_to(cx0, (cy0 + cy1) / 2); c.line_to(cx1, (cy0 + cy1) / 2); c.stroke()
        c.new_path(); c.arc(W / 2, (cy0 + cy1) / 2, 75, 0, 2 * math.pi); c.stroke()
        for yy, sgn in ((cy0, 1), (cy1, -1)):
            c.rectangle(W / 2 - 100, yy if sgn > 0 else yy - 240, 200, 240); c.stroke()
            c.new_path(); c.arc(W / 2, yy + sgn * 70, 20, 0, 2 * math.pi); c.stroke()
        pm = (cy1 - cy0) / 28.65; sy = cy0 + 70 + 4; ey = sy + 25.7 * pm
        basketball(c, W / 2, sy, 12)
        u = ease((lt - 0.3) / 1.6); dashed(c, W / 2 + 40, sy, W / 2 + 40, ey, YEL, 5, u)
        if u > 0.05: text(c, f"{25.7 * u:4.1f} m", 52, sy + (ey - sy) * u * 0.5, YEL, x=W / 2 + 60)
        if u >= 1: dot(c, W / 2, ey, 3, BLUE); ring(c, W / 2, ey, 22 + 4 * math.sin(lt * 8), YEL, 4); text(c, "EARTH", 40, ey + 70, WHITE)
        text(c, "SUN", 40, sy - 26, WHITE, x=W / 2 - 150)
    elif k == 4:  # moon
        text(c, "THE MOON =", 96, 300, WHITE); text(c, "a grain of sand", 84, 420, YEL)
        u = ease(lt / 0.5); earth(c, 360, 1000, 150 * u)
        mr = 150 * 0.6 / 2.2; mx = 360 + 150 + (6.6 / 0.22) * 150 * 0.0 + 380
        dot(c, mx, 1000, mr * u, (0.8, 0.8, 0.78))
        dashed(c, 360 + 160, 1000, mx - mr - 8, 1000, DIM, 4, ease((lt - 0.4) / 0.8))
        text(c, "0.6 mm · 6.6 cm away", 58, 1320, WHITE); text(c, "(not to scale here)", 38, 1400, DIM)
    elif k == 5:  # outer planets ruler
        text(c, "KEEP WALKING…", 100, 300, WHITE)
        rows = [("EARTH", "2 mm", "26 m", BLUE, 4), ("JUPITER", "a grape · 2.4 cm", "134 m", (0.85, 0.65, 0.45), 26), ("NEPTUNE", "a pea · 8.5 mm", "772 m", (0.35, 0.5, 0.95), 11)]
        for n, (nm, sz, dist, col, r) in enumerate(rows):
            a = ease((lt - (0.1, 0.4, 3.6)[n]) / 0.35)
            if a <= 0: continue
            y = 560 + n * 380
            c.set_source_rgba(1, 1, 1, 0.08 * a); c.rectangle(70, y - 140, 940, 300); c.fill()
            c.new_path(); c.arc(190, y, r * a, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()
            text(c, nm, 62, y - 40, WHITE, x=300, a=a); text(c, sz, 44, y + 30, DIM, x=300, a=a)
            text(c, dist, 92, y + 125, YEL, x=300, a=a)
        if lt > 4.6: text(c, "from a basketball-sized Sun", 44, 1720, DIM, a=ease((lt - 4.6) / 0.3))
    elif k == 6:  # nearest star
        text(c, "THE NEAREST STAR?", 92, 300, WHITE)
        # stylised ocean crossing
        c.set_source_rgb(0.08, 0.16, 0.32); c.rectangle(0, 700, W, 520); c.fill()
        x0, x1, yb = 150, 930, 1080
        for xx, nm in ((x0, "LONDON"), (x1, "NEW YORK")):
            c.set_source_rgb(0.18, 0.42, 0.28); c.rectangle(xx - 90, yb - 10, 180, 60); c.fill()
            dot(c, xx, yb, 10, WHITE); text(c, nm, 38, yb + 110, WHITE, x=xx - (60 if nm == "LONDON" else 95))
        u = ease((lt - 0.3) / 1.4); c.set_source_rgb(*YEL); c.set_line_width(6); c.set_dash([18, 12]); c.new_path()
        N = 40
        for i in range(int(N * u) + 1):
            s = i / N; xx = x0 + (x1 - x0) * s; yy = yb - 330 * math.sin(math.pi * s)
            (c.move_to if i == 0 else c.line_to)(xx, yy)
        c.stroke(); c.set_dash([])
        text(c, "London to New York = 5,570 km", 44, 640, DIM)
        if lt > 3.3:
            a = ease((lt - 3.3) / 0.4)
            text(c, "~6,900 km", 140, 1440, YEL, a=a); text(c, "a ping-pong-ball-sized star that far", 50, 1540, WHITE, a=a)
            dot(c, W / 2, 1680, 40 * a, (0.95, 0.35, 0.25)); text(c, "Proxima Centauri · 3.7 cm", 38, 1790, DIM, a=a)
    elif k == 7:
        text(c, "SPACE IS", 140, 820, WHITE); text(c, "ALMOST ALL", 140, 980, WHITE); text(c, "EMPTY.", 160, 1160, YEL)
    else:  # end card
        u = ease(lt / 0.35)
        text(c, "SCALE IT #2", 110, 560, YEL); text(c, "NEXT:", 80, 690, WHITE)
        text(c, "HOW DEEP IS THE", 80, 830, WHITE); text(c, "DEEPEST HOLE?", 80, 930, WHITE)
        c.save(); c.translate(W / 2, 1170); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1170)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1190, YEL, BG); c.restore()
        text(c, "a new mind-bending scale every day", 46, 1340, WHITE)
        text(c, "source: NASA planetary fact sheets", 34, 1830, DIM)
    if k < 8: text(c, "@CRUSH.MULTIPLY", 34, 1890, (0.42, 0.47, 0.62))
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def audio(path):
    sr = 44100; n = int(TOTAL * sr); tt = np.arange(n) / sr; a = np.zeros(n)
    # soft space pad: A minor drones, slow swell
    for f, v in ((110, .05), (164.8, .035), (220, .03), (261.6, .02), (329.6, .015)):
        a += v * np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 0.11 * tt)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * tt + f))
    def add(t0, sig):
        i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=10):
        x = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * x) * np.exp(-decay * x)
    def whoosh(d=.5, v=.18):
        m = int(d * sr); x = np.random.RandomState(1).randn(m); env = np.sin(np.linspace(0, math.pi, m)) ** 2
        y = np.convolve(x, np.ones(30) / 30, "same"); return v * y * env
    for s0 in S[1:]: add(s0 - 0.15, whoosh())
    for sec in range(3): add(S[2] + 0.4 + sec, tone(1000 + 300 * (sec == 2), .08, .2, 50))
    add(S[2] + 3.2, tone(880, .9, .3, 4) + tone(1320, .9, .18, 4))
    add(S[6] + 3.3, tone(523, 1.2, .25, 3) + tone(784, 1.2, .15, 3)); add(S[8], tone(659, .8, .25, 4) + tone(988, .8, .15, 4))
    a = np.clip(a, -1, 1); w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 30000).astype(np.int16).tobytes()); w.close()

if __name__ == "__main__":
    out = sys.argv[1]
    if os.environ.get("SNAP"):
        import PIL.Image as I
        for ts in os.environ["SNAP"].split(","):
            I.fromarray(np.ascontiguousarray(frame(float(ts)))).save(f"{out}_{ts}.png")
        sys.exit()
    wav = out + ".bg.wav"; audio(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                         stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)): p.stdin.write(np.ascontiguousarray(frame(f / FPS)).tobytes())
    p.stdin.close(); p.wait(); print("total", TOTAL, "scenes", S)
