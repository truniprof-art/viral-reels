"""N3 MICRO-CARTOONS #1 'Who wins?' (D23/D24): Circle (rolls, grip lane) vs Square (slides, ice lane) race down a slope.
TRUE physics: a solid ball rolling without slipping accelerates at 5/7 g sin(theta); a block sliding on (near) frictionless ice at g sin(theta)
-> the block wins, the ball spends part of its energy on spinning. Kinematics below use exactly that ratio.
Usage: python3 micro_cartoon1.py OUT.mp4   (video + synth sfx; voices added with voice_mix.py micro_cartoon1.json)
Own vector graphics (pycairo) + synthesised sfx. Cast: CIRCLE (smug), SQUARE (shy, polite), TRIANGLE (cameo, promise: #2 'Can a triangle roll?')."""
import os, sys, math, json, subprocess, wave
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
FONT = "Poppins"
BG = (0.99, 0.93, 0.80); INK = (0.13, 0.12, 0.20); YEL = (1.0, 0.80, 0.15); WHITE = (1, 1, 1)
ORANGE = (0.97, 0.45, 0.22); TEAL = (0.16, 0.70, 0.66); TRI = (0.98, 0.76, 0.12); RED = (0.92, 0.25, 0.28)
RUBBER = (0.30, 0.28, 0.33); ICE = (0.70, 0.92, 0.99)
TOTAL = 25.6
LINES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "micro_cartoon1.json")))
SPK = {"CIRCLE": ORANGE, "SQUARE": TEAL, "TRIANGLE": (0.85, 0.62, 0.0)}

# ---- track geometry ----
X0, XF, XE = 110, 740, 1040            # ramp start, ramp bottom (finish line), right edge
DROP = 430
TH = math.atan2(DROP, XF - X0); L = math.hypot(XF - X0, DROP)
LANES = {"C": 590, "S": 960}           # y of ramp start per lane
R = 84; S = 160                          # circle radius, square side
GO = 6.0; T_BLOCK = 3.6
A_BLOCK = 2 * L / T_BLOCK ** 2; A_BALL = A_BLOCK * 5 / 7
T_BALL = math.sqrt(2 * L / A_BALL)
def motion(t, a, stop_dist):
    """distance along path (ramp then flat), velocity. Flat: uniform braking to stop after stop_dist."""
    if t <= GO: return 0.0, 0.0
    u = t - GO; tr = math.sqrt(2 * L / a)
    if u <= tr: return 0.5 * a * u * u, a * u
    v0 = a * tr; dec = v0 * v0 / (2 * stop_dist); u2 = u - tr; ts = v0 / dec
    if u2 >= ts: return L + stop_dist, 0.0
    return L + v0 * u2 - 0.5 * dec * u2 * u2, v0 - dec * u2
def place(lane, d, half):
    y0 = LANES[lane]
    if d <= L:
        px, py = X0 + d * math.cos(TH), y0 + d * math.sin(TH)
        return px + half * math.sin(TH), py - half * math.cos(TH), TH
    px, py = XF + (d - L), y0 + DROP
    k = min(1, (d - L) / 40.0)
    return px + half * math.sin(TH) * (1 - k), py - half * (math.cos(TH) * (1 - k) + k), TH * (1 - k)

def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)

def text(c, s, size, y, col=INK, x=None, outline=None, weight=cairo.FONT_WEIGHT_BOLD):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); c.set_font_size(size)
    e = c.text_extents(s); xx = (W - e.width) / 2 - e.x_bearing if x is None else x
    c.new_path(); c.move_to(xx, y); c.text_path(s)
    if outline: c.set_source_rgb(*outline); c.set_line_width(size * 0.09); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgb(*col); c.fill(); return e

def plaque(c, s, size, y, bg=YEL, fg=INK, pad=30):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); w = e.width + 2 * pad; h = size * 1.4
    rr(c, (W - w) / 2, y - h * 0.76, w, h, 18); c.set_source_rgb(*bg); c.fill(); text(c, s, size, y, fg)

def rr(c, x, y, w, h, r):
    c.new_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def speaking(who, t):
    for i, Ln in enumerate(LINES):
        end = Ln["t"] + Ln.get("d", 2.0)
        if Ln["who"] == who and Ln["t"] <= t < end: return True
    return False

def eyes(c, x, y, sc, look=(0.0, 0.0), dizzy=0.0, t=0.0, blink=False):
    for dx in (-0.36, 0.36):
        ex, ey = x + dx * sc, y - 0.12 * sc
        c.new_path(); c.arc(ex, ey, 0.25 * sc, 0, 2 * math.pi); c.set_source_rgb(*WHITE); c.fill_preserve()
        c.set_source_rgb(*INK); c.set_line_width(0.04 * sc); c.stroke()
        if blink:
            c.new_path(); c.move_to(ex - 0.2 * sc, ey); c.line_to(ex + 0.2 * sc, ey); c.set_line_width(0.06 * sc); c.stroke(); continue
        if dizzy > 0:
            c.new_path(); c.set_line_width(0.045 * sc); c.set_source_rgb(*INK)
            for k in range(36):
                a = k * 0.5 + t * 9; rad = 0.004 * sc * k * 1.15
                (c.move_to if k == 0 else c.line_to)(ex + rad * math.cos(a), ey + rad * math.sin(a))
            c.stroke(); continue
        c.new_path(); c.arc(ex + look[0] * 0.1 * sc, ey + look[1] * 0.1 * sc, 0.11 * sc, 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()

def mouth(c, x, y, sc, talking, t, mood="smile"):
    c.set_source_rgb(*INK); c.set_line_width(0.06 * sc); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if talking:
        o = 0.06 + 0.10 * abs(math.sin(t * 17))
        c.new_path(); c.save(); c.translate(x, y + 0.28 * sc); c.scale(0.16 * sc, o * sc); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    elif mood == "o":
        c.new_path(); c.arc(x, y + 0.3 * sc, 0.08 * sc, 0, 2 * math.pi); c.fill()
    else:
        c.new_path(); c.arc(x, y + 0.14 * sc, 0.2 * sc, 0.25 * math.pi, 0.75 * math.pi); c.stroke()

def draw_circle(c, x, y, ang, t, look, dizzy):
    c.new_path(); c.arc(x, y + R * 0.12, R * 1.02, 0, 2 * math.pi); c.set_source_rgba(0, 0, 0, 0.0); c.fill()
    c.new_path(); c.arc(x, y, R, 0, 2 * math.pi); c.set_source_rgb(*ORANGE); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    # rolling stripe (shows rotation; the face stays upright)
    c.save(); c.translate(x, y); c.rotate(ang); c.new_path(); c.arc(0, 0, R * 0.78, -0.35, 0.35); c.set_source_rgb(0.80, 0.30, 0.12); c.set_line_width(10); c.stroke()
    c.new_path(); c.arc(0, 0, R * 0.78, math.pi - 0.35, math.pi + 0.35); c.stroke(); c.restore()
    eyes(c, x, y, R, look, dizzy, t); mouth(c, x, y, R, speaking("CIRCLE", t), t, "o" if (GO + 0.4 < t < 10.3 and not speaking("CIRCLE", t)) else "smile")

def draw_square(c, x, y, rot, t, look):
    c.save(); c.translate(x, y); c.rotate(rot)
    rr(c, -S / 2, -S / 2, S, S, 22); c.set_source_rgb(*TEAL); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    for dx in (-0.62, 0.62):   # blush
        c.new_path(); c.save(); c.translate(dx * S * 0.5, S * 0.12); c.scale(S * 0.09, S * 0.05); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgba(1, 0.5, 0.55, 0.7); c.fill()
    blink = (t % 3.7) < 0.12
    eyes(c, 0, 0, S * 0.5, look, 0, t, blink); mouth(c, 0, 0, S * 0.5, speaking("SQUARE", t), t)
    c.restore()

def draw_triangle(c, x, y, t, look):
    s = 150
    c.new_path(); c.move_to(x, y - s * 0.62); c.line_to(x + s * 0.6, y + s * 0.42); c.line_to(x - s * 0.6, y + s * 0.42); c.close_path()
    c.set_source_rgb(*TRI); c.set_line_join(cairo.LINE_JOIN_ROUND); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    eyes(c, x, y + 0.08 * s, s * 0.34, look, 0, t); mouth(c, x, y + 0.08 * s, s * 0.34, speaking("TRIANGLE", t), t)

def track(c):
    for lane, col, lab in (("C", RUBBER, "GRIP"), ("S", ICE, "ICE")):
        y0 = LANES[lane]
        c.new_path(); c.move_to(X0 - 60, y0 - 3); c.line_to(XF, y0 + DROP - 3); c.line_to(XE + 40, y0 + DROP - 3)
        c.line_to(XE + 40, y0 + DROP + 40); c.line_to(XF, y0 + DROP + 40); c.line_to(X0 - 60, y0 + 40); c.close_path()
        c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
        # support under the ramp
        c.new_path(); c.move_to(X0 - 60, y0 + 40); c.line_to(XF, y0 + DROP + 40); c.line_to(X0 - 60, y0 + DROP + 40); c.close_path()
        c.set_source_rgba(*INK, 0.08); c.fill()
        if lane == "S":
            for k in range(6):
                d = 120 + k * 150; px, py = X0 + d * math.cos(TH), y0 + d * math.sin(TH) + 18
                c.new_path(); c.move_to(px, py); c.line_to(px + 40 * math.cos(TH), py + 40 * math.sin(TH)); c.set_source_rgb(1, 1, 1); c.set_line_width(5); c.stroke()
        c.save(); c.translate(X0 + 120 * math.cos(TH) - 20, y0 + 120 * math.sin(TH) + 95); c.rotate(TH)
        c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(36); c.set_source_rgba(*INK, 0.6); c.move_to(0, 0); c.show_text(lab); c.restore()
        # finish line (checkered post)
        fx, fy = XF + 6, y0 + DROP
        for k in range(8):
            c.rectangle(fx, fy - 170 + k * 20, 20, 20); c.set_source_rgb(*(INK if k % 2 == 0 else WHITE)); c.fill()

def subtitle(c, t):
    for i, Ln in enumerate(LINES):
        end = Ln["t"] + Ln.get("d", 2.0)
        if Ln["t"] <= t < end:
            a = ease((t - Ln["t"]) / 0.12)
            words = Ln["sub"].split(); rows = []; cur = ""
            for w_ in words:
                if len(cur + " " + w_) > 24 and cur: rows.append(cur); cur = w_
                else: cur = (cur + " " + w_).strip()
            rows.append(cur)
            y = 1560; hbox = 70 + 86 * len(rows)
            rr(c, 50, y - 50, W - 100, hbox + 20, 30); c.set_source_rgba(*INK, 0.92); c.fill()
            text(c, Ln["who"], 40, y, SPK[Ln["who"]])
            for k, r_ in enumerate(rows):
                text(c, r_, 68 + 6 * a - 6, y + 82 + k * 86, WHITE)
            return

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf)
    c.set_source_rgb(*BG); c.paint()
    if t >= 22.3:
        u = ease((t - 22.3) / 0.35)
        c.set_source_rgb(*INK); c.paint()
        text(c, "MICRO-CARTOON #2", 70, 520, YEL)
        text(c, "NEXT:", 96, 700, WHITE); text(c, "CAN A TRIANGLE", 104, 830, WHITE); text(c, "ROLL?", 150, 1000, TRI)
        draw_triangle(c, W / 2, 1210 + 12 * math.sin(t * 6), t, (0, 0))
        c.save(); c.translate(W / 2, 1450); s = 0.8 + 0.2 * u; c.scale(s, s); c.translate(-W / 2, -1450)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 68, 1470, YEL, INK); c.restore()
        text(c, "so you don't miss #2", 50, 1590, WHITE)
        return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]
    track(c)
    # header
    text(c, "MICRO-CARTOONS #1", 40, 120, (0.55, 0.45, 0.35))
    if t < GO + 0.5:
        a = 1 + 0.06 * math.sin(t * 6)
        c.save(); c.translate(W / 2, 260); c.scale(a, a); c.translate(-W / 2, -260); plaque(c, "WHO WINS?", 120, 290, YEL, INK); c.restore()
        text(c, "ball rolls  vs  box slides", 46, 395, INK)
    # countdown
    for k, (tt, s) in enumerate(((4.5, "3"), (5.0, "2"), (5.5, "1"), (6.0, "GO!"))):
        if tt <= t < tt + 0.5:
            u = (t - tt) / 0.5; text(c, s, 230 * (1.2 - 0.3 * u), 1680, RED if s == "GO!" else INK, outline=WHITE)
    # start gate
    if t < GO:
        for lane in "CS":
            y0 = LANES[lane]; c.new_path(); c.move_to(X0 + 175, y0 + 70); c.line_to(X0 + 175, y0 - 150); c.set_source_rgb(*RED); c.set_line_width(12); c.stroke()
    # fact plaque
    if 12.0 <= t < 19.0:
        u = ease((t - 12.0) / 0.3)
        c.save(); c.translate(0, -40 * (1 - u))
        rr(c, 60, 180, W - 120, 340, 28); c.set_source_rgb(*WHITE); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
        text(c, "TRUE PHYSICS:", 46, 255, RED)
        text(c, "a box sliding on ice beats", 52, 330, INK); text(c, "a ball rolling down a slope", 52, 400, INK)
        text(c, "the ball spends energy on SPINNING", 40, 475, (0.45, 0.4, 0.5)); c.restore()
    # characters
    dB, vB = motion(t, A_BLOCK, 170); dC, vC = motion(t, A_BALL, 150)
    sx, sy, srot = place("S", dB, S / 2)
    cx, cy, _ = place("C", dC, R)
    ang = dC / R
    if dC >= L + 150 - 1e-6:   # stopped: keeps spinning in place, dizzy
        tstop = GO + T_BALL + 2 * 150 / (A_BALL * T_BALL)
        ang += (A_BALL * T_BALL / R) * 0.6 * max(0, (t - tstop)) * math.exp(-max(0, t - tstop) * 0.05)
    dizzy = 1.0 if 13.0 < t < 22.3 else 0.0
    look_tri = 19.6 < t
    lookC = (-1, -0.8) if look_tri else ((0.6, 0.8) if GO < t < 12 else (0.8, 0.3))
    lookS = (-1, -1) if look_tri else ((-0.9, -0.5) if 9.8 < t < 18.5 else (-0.7, 0.2))
    if look_tri: dizzy = 0.0
    # triangle cameo: drops in from the top at 19.0
    if t >= 19.0:
        u = t - 19.0; yb = 1290 - 0 if u > 0.6 else -200 + (1490 * (u / 0.6) ** 2)
        yb = min(yb, 1290) - (abs(math.sin((u - 0.6) * 9)) * 40 * math.exp(-(u - 0.6) * 4) if u > 0.6 else 0)
        tx, ty, _ = place("C", 90, 0); c.save(); c.translate(tx, ty); c.rotate(TH); c.translate(0, -0.42 * 150)
        draw_triangle(c, 0, yb - 1290, t, (1, 0.3)); c.restore()
    draw_circle(c, cx, cy, ang, t, lookC, dizzy)
    draw_square(c, sx, sy, srot, t, lookS)
    # winner flag
    if t >= GO + T_BLOCK:
        u = ease((t - GO - T_BLOCK) / 0.3)
        if t < 12.0: plaque(c, "BOX WINS!", 90 * (0.8 + 0.2 * u), 330, TEAL, WHITE)
    subtitle(c, t)
    text(c, "@CRUSH.MULTIPLY", 32, 1890, (0.6, 0.5, 0.4))
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def sfx(path):
    sr = 44100; n = int(TOTAL * sr); a = np.zeros(n); rng = np.random.default_rng(3)
    def add(t0, sig):
        i = int(t0 * sr); m = max(0, min(len(sig), n - i)); a[i:i + m] += sig[:m]
    def tone(f, d, v, decay=18):
        tt = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * tt) * np.exp(-decay * tt)
    # soft pluck loop (own, pentatonic), quiet bed
    notes = [262, 330, 392, 440, 392, 330, 294, 330]
    t0 = 0.0; k = 0
    while t0 < 22.2:
        add(t0, tone(notes[k % 8], 0.35, 0.07, 10) + tone(notes[k % 8] * 2, 0.35, 0.025, 14)); t0 += 0.27; k += 1
    for tt in (4.5, 5.0, 5.5): add(tt, tone(880, .12, .35, 30))
    add(6.0, tone(1320, .4, .4, 8))
    # ice hiss for the box, rumble for the ball
    seg = np.arange(int(T_BLOCK * sr)) / sr
    hiss = rng.normal(0, 1, len(seg)); hiss = np.convolve(hiss, np.ones(4) / 4, "same") * 0.05 * (seg / T_BLOCK)
    add(GO, hiss)
    seg2 = np.arange(int(T_BALL * sr)) / sr
    add(GO, 0.12 * np.sin(2 * np.pi * (40 + 20 * seg2 / T_BALL) * seg2) * (seg2 / T_BALL))
    add(GO + T_BLOCK, tone(1046, .6, .3, 6) + tone(1568, .6, .2, 6))
    add(GO + T_BALL, tone(392, .3, .2, 10))
    # dizzy wobble
    seg3 = np.arange(int(2.5 * sr)) / sr; add(15.4, 0.06 * np.sin(2 * np.pi * (600 + 200 * np.sin(2 * np.pi * 3 * seg3)) * seg3) * np.exp(-seg3))
    add(19.0, tone(500, .25, .3, 12)); add(19.6, tone(220, .15, .25, 20))   # pop + landing
    add(22.3, tone(659, .7, .25, 5) + tone(988, .7, .15, 5))
    a = np.clip(a, -1, 1); w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 32000).astype(np.int16).tobytes()); w.close()

if __name__ == "__main__":
    out = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "snap":
        from PIL import Image
        for tt in sys.argv[3:]: Image.fromarray(np.ascontiguousarray(frame(float(tt)))).save(f"{out}_{tt}.png")
        sys.exit()
    wav = out + ".sfx.wav"; sfx(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                         stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)): p.stdin.write(np.ascontiguousarray(frame(f / FPS)).tobytes())
    p.stdin.close(); p.wait()
    print(f"block finishes {GO+T_BLOCK:.2f}s, ball {GO+T_BALL:.2f}s (ratio sqrt(7/5)={T_BALL/T_BLOCK:.3f}); ball at block finish = {5/7:.0%} of ramp")
