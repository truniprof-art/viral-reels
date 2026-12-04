"""D41 LEVELS 6-10: THE FINALE (12-04 15:47) — closes the LEVEL n OF 10 season in ONE reel: 5 rounds (one per level),
items get more/smaller each level, every answer revealed on screen, self-score card (no comment ask, D36/D38),
end card 'SEASON OVER · DAILY SIMULATIONS CONTINUE · FOLLOW'. All 5 rounds are NEW (never used in L1-L5 or bonuses).
Usage: SEED=86 python3 -B level_finale.py OUT.mp4   (own vector graphics + synthesised sfx; no voice per D37 pause)"""
import os, sys, math, random, subprocess, wave
import numpy as np, cairo
os.environ.setdefault("LEVEL", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from level_n import W, H, FPS, BG, YEL, WHITE, RED, text, plaque, progress, ease, glyph

SEED = int(os.environ.get("SEED", "86")); rng = random.Random(SEED)
GREY = (0.6, 0.65, 0.8)

def moon(c, x, y, s, flip, col):
    c.save(); c.translate(x, y)
    if flip: c.scale(-1, 1)
    c.push_group(); c.set_source_rgb(*col); c.new_path(); c.arc(0, 0, s * 0.36, 0, 2 * math.pi); c.fill()
    c.set_operator(cairo.OPERATOR_CLEAR); c.new_path(); c.arc(-s * 0.16, -s * 0.06, s * 0.31, 0, 2 * math.pi); c.fill()
    c.pop_group_to_source(); c.paint(); c.restore()

def fish(c, x, y, s, noeye, col):
    c.set_source_rgb(*col); c.save(); c.translate(x - s * 0.06, y); c.scale(1.0, 0.58); c.new_path(); c.arc(0, 0, s * 0.30, 0, 2 * math.pi); c.restore(); c.fill()
    c.new_path(); c.move_to(x + s * 0.18, y); c.line_to(x + s * 0.42, y - s * 0.17); c.line_to(x + s * 0.42, y + s * 0.17); c.close_path(); c.fill()
    if not noeye: c.set_source_rgb(*BG); c.new_path(); c.arc(x - s * 0.20, y - s * 0.04, s * 0.05, 0, 2 * math.pi); c.fill()

def light(c, x, y, s, swapped, col):
    c.set_source_rgb(0.30, 0.34, 0.46); c.rectangle(x - s * 0.17, y - s * 0.42, s * 0.34, s * 0.84); c.fill()
    cols = [(0.35, 0.90, 0.45), (1.0, 0.80, 0.15), (0.95, 0.25, 0.25)] if swapped else [(0.95, 0.25, 0.25), (1.0, 0.80, 0.15), (0.35, 0.90, 0.45)]
    for k, cc in enumerate(cols):
        c.set_source_rgb(*cc); c.new_path(); c.arc(x, y - s * 0.26 + k * s * 0.26, s * 0.10, 0, 2 * math.pi); c.fill()

def flake(c, x, y, s, arms, col):
    c.set_source_rgb(*col); c.set_line_width(s * 0.07); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(arms):
        a = -math.pi / 2 + k * 2 * math.pi / arms; ca, sa = math.cos(a), math.sin(a); R = s * 0.38
        c.move_to(x, y); c.line_to(x + R * ca, y + R * sa); c.stroke()
        bx, by = x + R * 0.6 * ca, y + R * 0.6 * sa
        for d in (-0.6, 0.6):
            c.move_to(bx, by); c.line_to(bx + s * 0.13 * math.cos(a + d), by + s * 0.13 * math.sin(a + d)); c.stroke()

# level, cols, rows, cell, search s, target label, draw(c,x,y,s,odd)
ROUNDS = [(6, 10, 12, 92, 4.5, "ONE MOON FACES LEFT", lambda c, x, y, s, o: moon(c, x, y, s, o, (1.0, 0.86, 0.35))),
          (7, 11, 12, 88, 4.5, "ONE 6 AMONG THE 9s", lambda c, x, y, s, o: glyph(c, x, y, s, "6" if o else "9", (0.98, 0.55, 0.70))),
          (8, 11, 13, 86, 4.5, "ONE FISH HAS NO EYE", lambda c, x, y, s, o: fish(c, x, y, s, o, (0.45, 0.85, 0.95))),
          (9, 12, 13, 82, 5.0, "ONE LIGHT IS UPSIDE DOWN", lambda c, x, y, s, o: light(c, x, y, s, o, None)),
          (10, 12, 14, 78, 5.5, "ONE SNOWFLAKE HAS 5 ARMS", lambda c, x, y, s, o: flake(c, x, y, s, 5 if o else 6, (0.88, 0.94, 1.0)))]
REVEAL, GAP, GY = 1.3, 0.2, 470
ODD = [(rng.randrange(cl), rng.randrange(1, rw - 1)) for _, cl, rw, *_ in ROUNDS]
STARTS = []; t0 = 0.0
for r in ROUNDS: STARTS.append(t0); t0 += r[4] + REVEAL + GAP
T_SCORE = t0; T_END = T_SCORE + 2.6; TOTAL = T_END + 3.4

def surf():
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf); c.set_source_rgb(*BG); c.paint(); return sf, c

def frame(t):
    sf, c = surf()
    if t < T_SCORE:
        k = max(i for i in range(5) if STARTS[i] <= t); lt = t - STARTS[k]
        lev, COLS, ROWS, CELL, SEARCH, name, draw = ROUNDS[k]; GX = (W - COLS * CELL) // 2
        text(c, f"LEVEL {lev} OF 10", 112, 232, YEL); progress(c, 262, lev)
        plaque(c, "THE FINALE · " + f"1 OF {COLS*ROWS} IS WRONG", 54, 375, WHITE, BG)
        rev = ease((lt - SEARCH) / 0.35) if lt > SEARCH else 0
        for i in range(COLS):
            for j in range(ROWS):
                x = GX + (i + .5) * CELL; y = GY + (j + .5) * CELL; odd = (i, j) == ODD[k]
                sl = 1 - ease((lt - j * 0.025) / 0.22); x += sl * (W if j % 2 else -W) * 0.6
                y += 5 * math.sin(2 * math.pi * (lt * 0.5 + i * 0.07))
                c.push_group(); draw(c, x, y, CELL * (1 + 0.3 * rev if odd else 1), odd); c.pop_group_to_source()
                c.paint_with_alpha(1.0 if odd else 1 - 0.78 * rev)
        if rev > 0:
            x = GX + (ODD[k][0] + .5) * CELL; y = GY + (ODD[k][1] + .5) * CELL
            c.new_path(); c.set_source_rgb(*RED); c.set_line_width(12); c.arc(x, y, CELL * (0.62 + 0.1 * (1 - rev)), 0, 2 * math.pi); c.stroke()
            plaque(c, "HERE!", 70, min(max(y - CELL * 0.85, GY + 40), GY + ROWS * CELL - 10), RED, WHITE)
        left = max(0.0, SEARCH - lt); u = left / SEARCH
        c.set_source_rgb(0.18, 0.22, 0.34); c.rectangle(90, 1615, 900, 34); c.fill()
        c.set_source_rgb(*(RED if 0 < left < 2 else YEL)); c.rectangle(90, 1615, 900 * u, 34); c.fill()
        if left > 0: text(c, f"{math.ceil(left)}", 100, 1760, RED if left < 2 else WHITE)
        text(c, f"ROUND {k+1}/5 · {name}", 44, 1845, WHITE)
        text(c, "@CRUSH.MULTIPLY", 32, 1900, (0.45, 0.5, 0.65))
    elif t < T_END:
        text(c, "SEASON 1 COMPLETE", 84, 520, YEL); progress(c, 580, 10)
        text(c, "HOW MANY", 110, 800); text(c, "OF 5 DID YOU GET?", 90, 920)
        for n in range(6):
            if ease((t - T_SCORE - 0.15 * n) / 0.25) > 0:
                x = 105 + n * 150; c.set_source_rgb(*WHITE); c.rectangle(x, 1020, 130, 110); c.fill(); text(c, f"{n}/5", 50, 1095, BG, x=x + 16)
        text(c, "5/5 = SHARP EYES", 48, 1280, GREY)
    else:
        u = ease((t - T_END) / 0.35)
        text(c, "SEASON OVER", 120, 640, YEL); progress(c, 700, 10)
        text(c, "DAILY SIMULATIONS", 76, 900); text(c, "CONTINUE", 76, 990)
        c.save(); c.translate(W / 2, 1170); c.scale(0.8 + 0.2 * u, 0.8 + 0.2 * u); c.translate(-W / 2, -1170)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1190, YEL, BG); c.restore()
        text(c, "new satisfying physics every few hours", 40, 1340, WHITE)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def sfx(path):
    sr = 44100; n = int(TOTAL * sr); a = np.zeros(n)
    def add(t0, sig): i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=18): tt = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * tt) * np.exp(-decay * tt)
    for k, r in enumerate(ROUNDS):
        s0, S = STARTS[k], r[4]
        add(s0, tone(330 * 2 ** (k / 12 * 2), .4, .25, 8) + tone(495 * 2 ** (k / 12 * 2), .4, .15, 8))
        for sec in range(int(math.ceil(S))): hi = sec >= S - 2.5; add(s0 + sec, tone(1400 if hi else 1000, .08, .35 if hi else .22, 60))
        tt = np.arange(int(S * sr)) / sr; f = 110 * 2 ** (k / 6) * 2 ** (tt / S)
        pulse = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (2 + 5 * tt / S) * tt))
        add(s0, 0.06 * np.sin(2 * np.pi * np.cumsum(f) / sr) * pulse * (0.4 + 0.6 * tt / S))
        add(s0 + S, tone(880, .9, .35, 5) + tone(1320, .9, .2, 5) + tone(1760, .9, .1, 5))
    tt = np.arange(n) / sr
    a += 0.05 * (np.sin(2 * np.pi * 220 * tt) + 0.6 * np.sin(2 * np.pi * 277.2 * tt) + 0.5 * np.sin(2 * np.pi * 329.6 * tt)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.5 * tt))
    add(T_SCORE, tone(523, .5, .2, 6) + tone(659, .5, .15, 6)); add(T_END, tone(659, .9, .25, 4) + tone(988, .9, .15, 4) + tone(1319, .9, .1, 4))
    a = np.clip(a, -1, 1); w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 32000).astype(np.int16).tobytes()); w.close()

if __name__ == "__main__":
    out = sys.argv[1]; wav = out + ".sfx.wav"; sfx(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k",
                          "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "44100", "-ac", "2", "-shortest", out], stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)): p.stdin.write(np.ascontiguousarray(frame(f / FPS)).tobytes())
    p.stdin.close(); p.wait()
    print("odd:", ODD, "starts:", [round(s, 1) for s in STARTS], "total", round(TOTAL, 1))
