"""HYBRID 'PREDICT IT' (D28a, scout idea): 3 physics prediction rounds, 3-2-1 pick window, real computed answer, one-line why.
Usage: PIT=1 python3 predict_it.py OUT.mp4   (video + synth sfx; voice added with voice_mix.py predict_it_<n>.json)
Physics is honest: frictionless point masses on the drawn track, g = 9.81 m/s^2, times integrated along the path
(v = sqrt(v0^2 + 2 g dh), dt = ds / v); the race is shown in slow motion (factor on screen). Own vector graphics (pycairo)."""
import os, sys, math, subprocess, wave
import numpy as np, cairo

W, H, FPS = 1080, 1920, 30
G = 9.81
BG = (0.07, 0.10, 0.20); YEL = (1.0, 0.80, 0.15); WHITE = (0.97, 0.96, 0.92); RED = (0.95, 0.30, 0.32)
TRACK = (0.55, 0.62, 0.78); DIM = (0.78, 0.82, 0.92)
COL = {"A": (0.98, 0.42, 0.38), "B": (1.0, 0.80, 0.15), "C": (0.30, 0.82, 0.92)}
FONT = "Poppins"
PICK, REVEAL = 3.0, 2.3

def path_times(pts, v0=0.0):
    """pts: (N,2) metres, y DOWN. returns cumulative time at each vertex (frictionless bead)."""
    y0 = pts[0, 1]; v = np.sqrt(np.maximum(v0 ** 2 + 2 * G * (pts[:, 1] - y0), 0))
    ds = np.hypot(*np.diff(pts, axis=0).T); vm = (v[:-1] + v[1:]) / 2
    return np.concatenate([[0], np.cumsum(ds / np.maximum(vm, 1e-6))])

def pos_at(pts, ts, t):
    if t >= ts[-1]: return pts[-1], ts[-1]
    i = np.searchsorted(ts, t) - 1; i = max(i, 0); u = (t - ts[i]) / max(ts[i + 1] - ts[i], 1e-9)
    return pts[i] + u * (pts[i + 1] - pts[i]), t

def tangent_at(pts, ts, t):
    i = min(max(np.searchsorted(ts, min(t, ts[-1])) - 1, 0), len(pts) - 2); d = pts[i + 1] - pts[i]
    return d / max(np.hypot(*d), 1e-9)

# ---------------- rounds ----------------
N = 3000
def straight(w, h): s = np.linspace(0, 1, N); return np.stack([w * s, h * s], 1)
def cycloid(w, h):
    lo, hi = 3.2, 6.2
    for _ in range(60):
        th = (lo + hi) / 2; r = (th - math.sin(th)) / (1 - math.cos(th))
        lo, hi = (th, hi) if r < w / h else (lo, th)
    rr = h / (1 - math.cos(th)); a = np.linspace(0, th, N); return np.stack([rr * (a - np.sin(a)), rr * (1 - np.cos(a))], 1)
def drop_flat(w, h, R=0.09):
    a = np.linspace(0, math.pi / 2, N // 3)                       # vertical drop h-R, quarter arc R, then flat
    p1 = np.stack([np.zeros(N // 3), np.linspace(0, h - R, N // 3)], 1)
    p2 = np.stack([R - R * np.cos(a), h - R + R * np.sin(a)], 1)
    p3 = np.stack([np.linspace(R, w, N // 3), np.full(N // 3, h)], 1)
    return np.concatenate([p1, p2[1:], p3[1:]])
def dip(w, d): x = np.linspace(0, w, N); return np.stack([x, d * (1 - np.cos(2 * np.pi * x / w)) / 2], 1)

PIT = int(os.environ.get("PIT", "1"))
SC = 900.0  # px per metre
R1 = dict(q="WHICH BALL WINS?", sub="same start, same finish", kind="lanes", slow=4.0, v0=0.0,
          lanes=[("A", straight(0.9, 0.3), "STRAIGHT"), ("B", cycloid(0.9, 0.3), "CURVE"), ("C", drop_flat(0.9, 0.3), "DROP")],
          oy=[545, 935, 1325], ox=135, why=["THE CURVE WINS.", "it drops steep first, so it's fast", "for longer — the fastest path isn't straight"])
R2 = dict(q="WHICH HITS THE FLOOR FIRST?", sub="A is dropped · B is thrown sideways", kind="throw", slow=6.0, chips=["A · DROPPED", "B · THROWN", "C · TIE"], h=0.95, vx=1.45,
          why=["IT'S A TIE.", "sideways speed doesn't change", "how fast you fall"])
R3 = dict(q="WHICH ONE ARRIVES FIRST?", sub="same push, same start, same finish", kind="lanes", slow=3.0, v0=1.0,
          lanes=[("A", np.stack([np.linspace(0, 1.0, N), np.zeros(N)], 1), "FLAT"), ("B", dip(1.0, 0.28), "DIP")],
          oy=[780, 1230], ox=90, chips=["A · FLAT", "B · DIP", "C · TIE"], why=["THE DIP WINS.", "it speeds up going down and keeps", "that speed for most of the way"])
ROUNDS = [R1, R2, R3]
if PIT == 2:   # harder, non-textbook rounds (judge 11-30: avoid the familiar brachistochrone)
    def chord(R_, phi):   # straight chord from the TOP of a circle of radius R_ to the point at angle phi from the vertical diameter
        L = 2 * R_ * math.cos(phi); s_ = np.linspace(0, 1, N); return np.stack([L * math.sin(phi) * s_, L * math.cos(phi) * s_], 1)
    def dipn(w, d): x = np.linspace(0, w, N); return np.stack([x, d * (1 - np.cos(2 * np.pi * x / w)) / 2], 1)
    CR = 0.26
    R1 = dict(q="WHICH BALL WINS?", sub="both start still at the top of a circle", kind="chords", slow=8.0, v0=0.0, cr=CR,
              lanes=[("A", chord(CR, 0.0), "LONG · STEEP"), ("B", chord(CR, math.radians(62)), "SHORT · SHALLOW")],
              cx=[285, 795], cy=930, chips=["A · STEEP", "B · SHALLOW", "C · TIE"],
              why=["IT'S A TIE. EVERY TIME.", "any straight slide from the top of a circle", "to its edge takes the same time (Galileo)"])
    R2 = dict(q="WHICH DIP IS FASTEST?", sub="same push, same start, same finish", kind="lanes", slow=4.0, v0=1.0, sc=700.0,
              lanes=[("A", dipn(1.0, 0.12), "SHALLOW"), ("B", dipn(1.0, 0.30), "MEDIUM"), ("C", dipn(1.0, 0.55), "DEEP")],
              oy=[660, 905, 1190], ox=170, chips=["A · SHALLOW", "B · MEDIUM", "C · DEEP"],
              why=["THE MEDIUM DIP WINS.", "too deep and the extra climb + distance", "eat the speed you gained"])
    R3 = dict(q="WHICH LANDS FARTHEST?", sub="same speed, thrown off a cliff, no air", kind="cliff", slow=2.5, v0=4.0, h=2.0, sc=270.0,
              angles=[("A", 30), ("B", 45), ("C", 60)], chips=["A · 30°", "B · 45°", "C · 60°"],
              why=["30° WINS — NOT 45°.", "45° is best only on flat ground;", "from a height a lower throw goes farther"])
    ROUNDS = [R1, R2, R3]
if PIT == 3:   # 2026-12-01 21:47: counter-intuitive rounds — winner climbs back up; order of dip/hump doesn't matter; impact speed
    def under(w, h): return cycloid(w, h)                       # w/h > pi/2 -> the fastest curve dips BELOW the finish and climbs back
    def dh(w, D, Hh, rev=False):                                 # dip (depth D) on the first half, hump (height Hh) on the second
        x = np.linspace(0, w, N); u = np.where(x < w / 2, x, x - w / 2) / (w / 2)
        y = np.where(x < w / 2, D * (1 - np.cos(2 * np.pi * u)) / 2, -Hh * (1 - np.cos(2 * np.pi * u)) / 2)
        return np.stack([x, y[::-1] if rev else y], 1)
    R1 = dict(q="WHICH BALL WINS?", sub="both start still · finish is LOWER than start", kind="lanes", slow=3.0, v0=0.0, sc=760.0,
              lanes=[("A", straight(1.0, 0.12), "STRAIGHT"), ("B", under(1.0, 0.12), "GOES BELOW + CLIMBS BACK")],
              oy=[800, 1180], ox=150, chips=["A · STRAIGHT", "B · BELOW", "C · TIE"],
              why=["B WINS — EVEN UPHILL.", "dropping deep early buys so much speed", "that the climb at the end can't undo it"])
    R2 = dict(q="WHICH BALL WINS?", sub="same push · same dip · same hump · just swapped", kind="lanes", slow=3.0, v0=1.2, sc=760.0,
              lanes=[("A", dh(1.0, 0.20, 0.055), "DIP FIRST"), ("B", dh(1.0, 0.20, 0.055, rev=True), "HUMP FIRST")],
              oy=[830, 1250], ox=150, chips=["A · DIP 1ST", "B · HUMP 1ST", "C · TIE"],
              why=["IT'S A TIE.", "speed depends only on height, and both", "balls pass the same heights — order doesn't matter"])
    R3 = dict(q="WHICH HITS THE GROUND FASTER?", sub="same throw speed · one up, one down · no air", kind="cliff", metric="speed", slow=2.5, v0=4.0, h=2.0, sc=250.0,
              angles=[("A", 55), ("B", -30)], chips=["A · UP", "B · DOWN", "C · SAME"],
              why=["SAME SPEED: 7.4 m/s.", "the up-ball gives back on the way down", "every bit of speed it lost going up"])
    ROUNDS = [R1, R2, R3]

if PIT == 4:   # 2026-12-02 19:47: rounds from real comments — cliff height flips 45° (@zacha_rydeckerjcl), the push as the trick (@notu17835)
    def bump(w, D, Hh):                                          # optional dip (depth D) on the first half, hump (height Hh) on the second
        x = np.linspace(0, w, N); u = np.where(x < w / 2, x, x - w / 2) / (w / 2)
        y = np.where(x < w / 2, D * (1 - np.cos(2 * np.pi * u)) / 2, -Hh * (1 - np.cos(2 * np.pi * u)) / 2)
        return np.stack([x, y], 1)
    R1 = dict(q="WHICH LANDS FARTHEST?", sub="same speed · FLAT ground this time · no air", kind="cliff", slow=2.5, v0=4.0, h=0.0, sc=500.0,
              angles=[("A", 30), ("B", 45), ("C", 60)], chips=["A · 30°", "B · 45°", "C · 60°"], credit="asked by @zacha_rydeckerjcl",
              why=["45° WINS ON FLAT GROUND.", "and 30° and 60° land on the SAME spot", "(in #2, from a 2 m cliff, 30° won)"])
    R2 = dict(q="WHICH ONE GETS OVER THE HUMP?", sub="same push 1.2 m/s · same 10 cm hump", kind="roll", slow=1.6, v0=1.2, sc=760.0,
              lanes=[("A", bump(1.0, 0.0, 0.10), "HUMP ONLY"), ("B", bump(1.0, 0.22, 0.10), "DIP FIRST, THEN HUMP")],
              oy=[860, 1250], ox=150, chips=["A · HUMP ONLY", "B · DIP 1ST", "C · NEITHER"], credit="idea from @notu17835",
              why=["NEITHER. BOTH ROLL BACK.", "the dip's speed is all spent climbing out;", "a 10 cm hump needs 1.4 m/s on ANY track"])
    R3 = dict(q="AND FROM AN 8 M CLIFF?", sub="same 4 m/s throw · 4× higher than #2 · no air", kind="cliff", slow=2.0, v0=4.0, h=8.0, sc=100.0,
              angles=[("A", 15), ("B", 30), ("C", 45)], chips=["A · 15°", "B · 30°", "C · 45°"], credit="asked by @zacha_rydeckerjcl",
              why=["15° WINS — THE LOWEST.", "the higher the cliff, the flatter", "the best throw gets"])
    ROUNDS = [R1, R2, R3]

if PIT == 5:   # 2026-12-03 19:47: NEW physics = pendulums (no viewer bets came in on #4). D39(2): opens in motion, question only for 1 s, no bottom plaque
    R1 = dict(q="WHICH SWING IS BACK FIRST?", sub="same 1 m string · A small swing · B big swing", kind="pend", slow=1.5, sc=420.0,
              lanes=[("A", 1.0, 12, None), ("B", 1.0, 72, None)], piv=[(540, 640), (540, 1150)], br=[38, 38],
              chips=["A · SMALL", "B · BIG", "C · TIE"],
              why=["THE SMALL SWING WINS.", "'every swing takes the same time' is only", "true for SMALL swings — big ones are slower"])
    R2 = dict(q="WHICH IS BACK FIRST?", sub="same string · same swing · A is 10× heavier", kind="pend", slow=1.2, sc=420.0,
              lanes=[("A", 1.0, 40, "5 kg"), ("B", 1.0, 40, "0.5 kg")], piv=[(540, 640), (540, 1150)], br=[52, 30],
              chips=["A · HEAVY", "B · LIGHT", "C · TIE"],
              why=["IT'S A TIE.", "gravity pulls the heavy one 10× harder,", "but it's 10× harder to move — it cancels"])
    R3 = dict(q="WHILE B SWINGS ONCE…", sub="B's string is 4× longer · how many swings does A do?", kind="pend", slow=1.0, sc=400.0,
              lanes=[("A", 0.5, 20, None), ("B", 2.0, 20, None)], piv=[(270, 640), (690, 640)], br=[38, 38], count=True,
              chips=["A · 2×", "B · 4×", "C · 16×"],
              why=["TWO. NOT FOUR.", "swing time grows with the square ROOT", "of length: 4× longer = only 2× slower"])
    ROUNDS = [R1, R2, R3]

if PIT == 6:   # 2026-12-04 19:47: FINAL episode (D41) — keeps '#6 this week'; no new dated promises
    def hump(w, Hh): x = np.linspace(0, w, N); return np.stack([x, -Hh * (1 - np.cos(2 * np.pi * x / w)) / 2], 1)
    def flat(w): return np.stack([np.linspace(0, w, N), np.zeros(N)], 1)
    R1 = dict(q="WHICH LANDS FARTHEST?", sub="same 4 m/s throw off a 2 m cliff · no air", kind="cliff", slow=2.5, v0=4.0, h=2.0, sc=250.0,
              angles=[("A", 30), ("B", 0), ("C", -30)], chips=["A · 30° UP", "B · FLAT", "C · 30° DOWN"],
              why=["30° UP WINS.", "the extra time in the air beats", "a head start toward the ground"])
    R2 = dict(q="WHICH BALL WINS?", sub="same push · same start · same finish", kind="lanes", slow=3.0, v0=1.5, sc=760.0,
              lanes=[("A", flat(1.0), "FLAT"), ("B", dip(1.0, 0.15), "DIP"), ("C", hump(1.0, 0.08), "HUMP")],
              oy=[760, 1110, 1480], ox=150, chips=["A · FLAT", "B · DIP", "C · HUMP"],
              why=["THE DIP WINS. HUMP IS LAST.", "going down buys speed, going up spends it —", "same heights, very different times"])
    R3 = dict(q="WHICH ONE GETS OVER?", sub="same 10 cm hump · A pushed 1.35 m/s · B 1.45 m/s", kind="roll", slow=1.6, v0=None, sc=760.0,
              lanes=[("A", None, "PUSH 1.35 m/s"), ("B", None, "PUSH 1.45 m/s")],
              oy=[860, 1250], ox=150, chips=["A · 1.35", "B · 1.45", "C · BOTH"],
              why=["ONLY B. A ROLLS BACK.", "a 10 cm hump needs 1.40 m/s —", "A was 0.05 m/s short"])
    ROUNDS = [R1, R2, R3]

def pend_period(L, th0):
    k = math.sin(math.radians(th0) / 2); a, b = 1.0, math.sqrt(1 - k * k)
    for _ in range(30): a, b = (a + b) / 2, math.sqrt(a * b)
    return 4 * math.sqrt(L / G) * math.pi / (2 * a)

def pend_sim(L, th0, tend, dt=1e-3):
    th, om = math.radians(th0), 0.0; out = [th]
    f = lambda th_, om_: (om_, -G / L * math.sin(th_))
    for _ in range(int(tend / dt) + 2):
        k1 = f(th, om); k2 = f(th + dt / 2 * k1[0], om + dt / 2 * k1[1]); k3 = f(th + dt / 2 * k2[0], om + dt / 2 * k2[1]); k4 = f(th + dt * k3[0], om + dt * k3[1])
        th += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]); om += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]); out.append(th)
    return np.array(out), dt

def roll_sim(pts, v0, dt=2e-4):
    """frictionless bead on the track (y DOWN): returns (t array, s array, finished?)."""
    ds = np.hypot(*np.diff(pts, axis=0).T); S = np.concatenate([[0], np.cumsum(ds)]); L = S[-1]
    dyds = np.gradient(pts[:, 1], S)
    t, s, v = 0.0, 0.0, v0; T, SS = [0.0], [0.0]
    while True:
        a = G * np.interp(s, S, dyds); v += a * dt; s += v * dt; t += dt; T.append(t); SS.append(min(max(s, 0), L))
        if s >= L: return np.array(T), np.array(SS), True, S
        if s <= 0 and v < 0: return np.array(T), np.array(SS), False, S
        if t > 20: raise RuntimeError("roll sim stuck")

def cliff_xy(R, ang, t):
    a = math.radians(ang); return R["v0"] * math.cos(a) * t, R["v0"] * math.sin(a) * t - 0.5 * G * t * t   # metres, y UP
def cliff_T(R, ang):
    a = math.radians(ang); vy = R["v0"] * math.sin(a); return (vy + math.sqrt(vy * vy + 2 * G * R["h"])) / G
for R in ROUNDS:
    if R["kind"] == "cliff":
        R["T"] = [cliff_T(R, a) for _, a in R["angles"]]; R["X"] = [cliff_xy(R, a, T)[0] for (_, a), T in zip(R["angles"], R["T"])]
    elif R["kind"] == "roll":
        if PIT == 6:
            hp = np.stack([np.linspace(0, 1.0, N), -0.10 * (1 - np.cos(2 * np.pi * np.linspace(0, 1.0, N))) / 2], 1)
            R["lanes"] = [(l, hp, nm) for l, _, nm in R["lanes"]]; R["sim"] = [roll_sim(hp, v) for v in (1.35, 1.45)]
        else:
            R["sim"] = [roll_sim(p, R["v0"]) for _, p, _ in R["lanes"]]
        R["T"] = [sm[0][-1] for sm in R["sim"]]; R["ok"] = [sm[2] for sm in R["sim"]]
    elif R["kind"] == "pend":
        R["P"] = [pend_period(L, a) for _, L, a, _ in R["lanes"]]
        R["T"] = [R["P"][1]] * 2 if R.get("count") else R["P"]
        R["sim"] = [pend_sim(L, a, max(R["T"]) + 1) for _, L, a, _ in R["lanes"]]
    elif R["kind"] in ("lanes", "chords"):
        R["ts"] = [path_times(p, R["v0"]) for _, p, _ in R["lanes"]]; R["T"] = [ts[-1] for ts in R["ts"]]
    else:
        tf = math.sqrt(2 * R["h"] / G); R["T"] = [tf, tf]
    R["race"] = max(R["T"]) * R["slow"] + 0.7
    R["len"] = PICK + R["race"] + REVEAL
    R["win"] = {"lanes": None}.get(R["kind"])
if PIT == 1:
    R1["answer"] = "ABC"[int(np.argmin(R1["T"]))]; R3["answer"] = "AB"[int(np.argmin(R3["T"]))]; R2["answer"] = "TIE"
elif PIT == 3:
    R1["answer"] = "TIE" if abs(R1["T"][0] - R1["T"][1]) < 1e-3 else "AB"[int(np.argmin(R1["T"]))]
    R2["answer"] = "TIE" if abs(R2["T"][0] - R2["T"][1]) < 1e-3 else "AB"[int(np.argmin(R2["T"]))]
    R3["V"] = [math.hypot(R3["v0"] * math.cos(math.radians(a)), R3["v0"] * math.sin(math.radians(a)) - G * T) for (_, a), T in zip(R3["angles"], R3["T"])]
    R3["answer"] = "TIE" if abs(R3["V"][0] - R3["V"][1]) < 1e-3 else "AB"[int(np.argmax(R3["V"]))]
elif PIT == 5:
    R1["answer"] = "TIE" if abs(R1["P"][0] - R1["P"][1]) < 1e-3 else "AB"[int(np.argmin(R1["P"]))]
    R2["answer"] = "TIE" if abs(R2["P"][0] - R2["P"][1]) < 1e-3 else "AB"[int(np.argmin(R2["P"]))]
    R3["swings"] = R3["P"][1] / R3["P"][0]; R3["answer"] = {2: "A", 4: "B", 16: "C"}[int(round(R3["swings"]))]
elif PIT == 6:
    R1["answer"] = "ABC"[int(np.argmax(R1["X"]))]; R2["answer"] = "ABC"[int(np.argmin(R2["T"]))]
    R3["answer"] = "C" if all(R3["ok"]) else ("AB"[R3["ok"].index(True)] if any(R3["ok"]) else "TIE")
elif PIT == 4:
    R1["answer"] = "ABC"[int(np.argmax(R1["X"]))]; R3["answer"] = "ABC"[int(np.argmax(R3["X"]))]
    R2["answer"] = "TIE" if not any(R2["ok"]) else ("AB"[R2["ok"].index(True)] if sum(R2["ok"]) == 1 else "BOTH")
else:
    R1["answer"] = "TIE" if abs(R1["T"][0] - R1["T"][1]) < 1e-3 else "AB"[int(np.argmin(R1["T"]))]
    R2["answer"] = "ABC"[int(np.argmin(R2["T"]))]; R3["answer"] = "ABC"[int(np.argmax(R3["X"]))]
ANS = " · ".join("C" if R["answer"] == "TIE" else R["answer"] for R in ROUNDS)
t = 0.0
for R in ROUNDS: R["t0"] = t; t += R["len"]
T_SCORE = t; T_END = T_SCORE; TOTAL = T_SCORE + 3.6

def text(c, s, size, y, col=WHITE, x=None, center=True):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); xx = ((W - e.width) / 2 - e.x_bearing) if x is None else (x - (e.width / 2 + e.x_bearing if center else 0))
    c.set_source_rgb(*col); c.move_to(xx, y); c.show_text(s); return e

def plaque(c, s, size, y, bg=YEL, fg=BG, pad=28):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); w = e.width + 2 * pad; h = size * 1.35
    c.set_source_rgb(*bg); rr(c, (W - w) / 2, y - h * 0.78, w, h, 14); c.fill(); text(c, s, size, y, fg)

def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)

def ball(c, x, y, r, col, label):
    c.set_source_rgb(*col); c.arc(x, y, r, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(1, 1, 1, 0.35); c.arc(x - r * .35, y - r * .35, r * .28, 0, 2 * math.pi); c.fill()
    text(c, label, r * 1.05, y + r * 0.38, BG, x)

def header(c, k, R, tl):
    c.set_source_rgb(*YEL); rr(c, 40, 40, 330, 70, 12); c.fill(); text(c, f"PREDICT IT #{PIT}", 40, 90, BG, 205)
    text(c, f"ROUND {k + 1}/3", 40, 90, WHITE, W - 160)
    pop = 0.85 + 0.15 * ease(tl / 0.25)
    c.save(); c.translate(W / 2, 220); c.scale(pop, pop); c.translate(-W / 2, -220)
    text(c, R["q"], 68 if len(R["q"]) < 20 else 58, 240, WHITE); c.restore()
    text(c, R["sub"], 38, 305, DIM)

def countdown(c, tl):
    if tl >= PICK: return
    n = 3 - int(tl); u = tl - int(tl)
    c.set_source_rgb(*YEL); rr(c, (W - 520) / 2, 340, 520, 70, 35); c.fill()
    text(c, f"PICK NOW  ·  {n}", 44, 392, BG)
    c.set_source_rgb(*RED); c.rectangle((W - 520) / 2 + 30, 420, (520 - 60) * (1 - tl / PICK), 8); c.fill()

def draw_track(c, pts, ox, oy, SC=SC):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(*TRACK); c.set_line_width(12)
    sel = pts[::20]; c.move_to(ox + sel[0, 0] * SC, oy + sel[0, 1] * SC)
    for p in sel[1:]: c.line_to(ox + p[0] * SC, oy + p[1] * SC)
    c.line_to(ox + pts[-1, 0] * SC, oy + pts[-1, 1] * SC); c.stroke()

BR = 30; HOP = 24
def chords_frame(c, R, tl, k):
    race_t = max(0, tl - PICK) / R["slow"]; reveal = tl >= PICK + R["race"]; rpx = R["cr"] * SC
    for i, (lab, pts, name) in enumerate(R["lanes"]):
        cx, cy = R["cx"][i], R["cy"]; ts = R["ts"][i]; top = cy - rpx
        c.set_source_rgba(*DIM, 0.55); c.set_line_width(3); c.set_dash([12, 9], tl * 40); c.new_path(); c.arc(cx, cy, rpx, 0, 2 * math.pi); c.stroke(); c.set_dash([])
        draw_track(c, pts, cx, top)
        end = pts[-1]; ex, ey = cx + end[0] * SC, top + end[1] * SC
        c.set_source_rgb(*WHITE); c.rectangle(ex - 26, ey + 30, 52, 8); c.fill()                       # finish bar
        text(c, f"{lab} · {name}", 32, cy + rpx + 150, COL[lab], cx)
        p, _ = pos_at(pts, ts, race_t); tg = tangent_at(pts, ts, race_t); nrm = np.array([tg[1], -tg[0]]) if i else np.array([-1.0, 0.0])
        bob = -HOP * abs(math.sin(tl * 4.2 + i * 1.3)) if tl < PICK else 0
        bx, by = cx + p[0] * SC + nrm[0] * (BR + 6), top + p[1] * SC + nrm[1] * (BR + 6) + bob
        if race_t >= ts[-1] or reveal: text(c, f"{R['T'][i]:.2f} s", 36, ey + 90, COL[lab], ex + (70 if i == 0 else 0))
        if reveal:
            u = ease((tl - PICK - R["race"]) / 0.3); c.set_source_rgb(*YEL); c.set_line_width(8); c.new_path()
            c.arc(bx, by, BR + 14 + 10 * (1 - u), 0, 2 * math.pi); c.stroke()
        ball(c, bx, by, BR, COL[lab], lab)
    if reveal: text(c, "same time: \u221a(4R/g)", 40, R["cy"] + rpx + 240, WHITE)

def cliff_frame(c, R, tl, k):
    sc = R["sc"]; race_t = max(0, tl - PICK) / R["slow"]; reveal = tl >= PICK + R["race"]
    x0, ground = 110, 1560; y0 = ground - R["h"] * sc
    c.set_source_rgb(*TRACK); c.rectangle(0, y0, x0 + 10, ground - y0); c.fill()                     # cliff
    c.set_source_rgb(*TRACK); c.rectangle(0, ground, W, 14); c.fill()                                # ground
    stp = 0.5 if sc > 300 else 1.0
    for m in np.arange(stp, (W - x0 - 40) / sc, stp):                                                  # metre ticks
        gx = x0 + 10 + m * sc; c.set_source_rgb(*DIM); c.rectangle(gx - 2, ground + 14, 4, 22); c.fill(); text(c, f"{m:g} m", 28, ground + 70, DIM, gx)
    for i, (lab, ang) in enumerate(R["angles"]):
        a = math.radians(ang)
        if tl < PICK:   # aiming arrows sweep in from flat to their angle (motion from frame 0)
            aa = a * ease(0.25 + tl / 1.2); L = 150 + 12 * math.sin(tl * 6 + i)
            c.set_source_rgb(*COL[lab]); c.set_line_width(7); c.move_to(x0 + 10, y0 - BR); c.line_to(x0 + 10 + L * math.cos(aa), y0 - BR - L * math.sin(aa)); c.stroke()
            text(c, (f"{lab} {'UP' if ang > 0 else 'DOWN'} {abs(ang)}°" if R.get("metric") == "speed" else f"{lab} {ang}°"), 30, y0 - BR - (L + 30) * math.sin(aa) + 10, COL[lab], x0 + 10 + (L + 60) * math.cos(aa))
        T = R["T"][i]; t_ = min(race_t, T)
        for j in range(1, int(t_ / 0.04) + 1):
            xj, yj = cliff_xy(R, ang, j * 0.04); c.set_source_rgba(*COL[lab], 0.5); c.arc(x0 + 10 + xj * sc, y0 - BR - yj * sc, 7, 0, 2 * math.pi); c.fill()
        if race_t > 0:
            xx, yy = cliff_xy(R, ang, t_); bx, by = x0 + 10 + xx * sc, y0 - BR - yy * sc
            ball(c, bx, min(by, ground - BR), BR, COL[lab], lab)
            if R.get("metric") == "speed":
                vx_, vy_ = R["v0"] * math.cos(a), R["v0"] * math.sin(a) - G * t_
                text(c, f"{math.hypot(vx_, vy_):.1f} m/s", 40 if race_t >= T else 32, (ground - 80 - 56 * i) if race_t >= T else min(by, ground - BR) - BR - 22, COL[lab], bx)
            elif race_t >= T or reveal:
                text(c, f"{R['X'][i]:.2f} m", 32, ground - 70 - 48 * i, COL[lab], bx)
    if tl < PICK:
        ball(c, x0 + 10, y0 - BR - HOP * abs(math.sin(tl * 4.2)), BR, WHITE, "?")
    text(c, f"height {R['h']:g} m · speed {R['v0']:g} m/s", 32, y0 + 60, DIM, 60, center=False) if False else None
    text(c, (f"cliff {R['h']:g} m · throw speed {R['v0']:g} m/s" if R["h"] > 0 else f"flat ground · throw speed {R['v0']:g} m/s"), 34, 660 if R.get("credit") else 640, DIM)

def lanes_frame(c, R, tl, k):
    race_t = max(0, tl - PICK) / R["slow"]
    reveal = tl >= PICK + R["race"]
    SC_ = R.get("sc", SC)
    for i, ((lab, pts, name), oy) in enumerate(zip(R["lanes"], R["oy"])):
        ox = R["ox"]; ts = R["ts"][i]
        fx, fy = ox + pts[-1, 0] * SC_, oy + pts[-1, 1] * SC_
        # finish flag
        c.set_source_rgb(*WHITE); c.rectangle(fx + 26, fy - 120, 6, 120); c.fill()
        for q in range(3):
            for r_ in range(2):
                c.set_source_rgb(*(WHITE if (q + r_) % 2 == 0 else BG)); c.rectangle(fx + 32 + q * 14, fy - 120 + r_ * 14, 14, 14); c.fill()
        draw_track(c, pts, ox, oy, SC_)
        text(c, f"{lab} · {name}", 34, oy - 52, COL[lab], ox + (80 if PIT >= 3 else 50), center=False)
        p, tt = pos_at(pts, ts, race_t); tg = tangent_at(pts, ts, race_t); nrm = np.array([tg[1], -tg[0]])
        bob = (-HOP * abs(math.sin(tl * 4.2 + i * 1.1)) if PIT >= 2 else 3 * math.sin(tl * 9 + i)) if tl < PICK else 0
        bx, by = ox + p[0] * SC_ + nrm[0] * (BR + 6), oy + p[1] * SC_ + nrm[1] * (BR + 6) + bob
        done = race_t >= ts[-1]
        if done or reveal:
            text(c, f"{R['T'][i]:.2f} s", 36, fy - 140 if PIT == 1 else fy + 55, COL[lab], fx - 70)
        if reveal and lab == R["answer"]:
            u = ease((tl - PICK - R["race"]) / 0.3); c.set_source_rgb(*YEL); c.set_line_width(8); c.new_path()
            c.arc(bx, by, BR + 14 + 10 * (1 - u), 0, 2 * math.pi); c.stroke()
        ball(c, bx, by, BR, COL[lab], lab)

def roll_frame(c, R, tl, k):
    race_t = max(0, tl - PICK) / R["slow"]; reveal = tl >= PICK + R["race"]; SC_ = R.get("sc", SC)
    for i, ((lab, pts, name), oy) in enumerate(zip(R["lanes"], R["oy"])):
        ox = R["ox"]; T_, SS, ok, S = R["sim"][i]
        fx, fy = ox + pts[-1, 0] * SC_, oy + pts[-1, 1] * SC_
        c.set_source_rgb(*WHITE); c.rectangle(fx + 26, fy - 120, 6, 120); c.fill()
        for q in range(3):
            for r_ in range(2):
                c.set_source_rgb(*(WHITE if (q + r_) % 2 == 0 else BG)); c.rectangle(fx + 32 + q * 14, fy - 120 + r_ * 14, 14, 14); c.fill()
        draw_track(c, pts, ox, oy, SC_)
        j = int(np.argmin(pts[:, 1])); hx, hy = ox + pts[j, 0] * SC_, oy + pts[j, 1] * SC_     # hump top marker
        c.set_source_rgba(*DIM, 0.7); c.set_line_width(3); c.set_dash([10, 8]); c.move_to(ox - 40, oy); c.line_to(fx + 20, oy); c.stroke(); c.set_dash([])
        text(c, "10 cm", 28, hy - 18, DIM, hx + 120)
        c.set_source_rgb(*DIM); c.set_line_width(3); c.move_to(hx + 60, oy); c.line_to(hx + 60, hy); c.stroke()
        text(c, f"{lab} · {name}", 34, oy - 150, COL[lab], ox + 80, center=False)
        s_ = float(np.interp(race_t, T_, SS)); px = np.interp(s_, S, pts[:, 0]); py = np.interp(s_, S, pts[:, 1])
        ii = min(int(np.searchsorted(S, s_)), len(pts) - 2); d = pts[ii + 1] - pts[ii]; tg = d / max(np.hypot(*d), 1e-9); nrm = np.array([tg[1], -tg[0]])
        bob = -HOP * abs(math.sin(tl * 4.2 + i * 1.1)) if tl < PICK else 0
        bx, by = ox + px * SC_ + nrm[0] * (BR + 6), oy + py * SC_ + nrm[1] * (BR + 6) + bob
        if race_t >= T_[-1] or reveal:
            text(c, ("FINISHED" if ok else "ROLLED BACK"), 36, oy + 70 + (pts[:, 1].max() * SC_), COL[lab], W / 2)
        ball(c, bx, by, BR, COL[lab], lab)
    if reveal: text(c, "speed needed: √(2gh) = 1.40 m/s", 38, 1585, WHITE)

def pend_frame(c, R, tl, k):
    race_t = max(0, tl - PICK) / R["slow"]; reveal = tl >= PICK + R["race"]; sc = R["sc"]
    for i, ((lab, L, a0, mass), (px, py)) in enumerate(zip(R["lanes"], R["piv"])):
        Lp = L * sc; th_arr, dt = R["sim"][i]; P = R["P"][i]
        c.set_source_rgb(*TRACK); rr(c, px - 70, py - 16, 140, 16, 4); c.fill()                       # ceiling mount
        a0r = math.radians(a0)
        c.set_source_rgba(*DIM, 0.5); c.set_line_width(3); c.set_dash([10, 8])                          # start line + swing arc
        c.move_to(px, py); c.line_to(px - (Lp + 40) * math.sin(a0r), py + (Lp + 40) * math.cos(a0r)); c.stroke()
        c.new_path(); c.arc(px, py, Lp, math.pi / 2 - a0r, math.pi / 2 + a0r); c.stroke(); c.set_dash([])
        if tl < PICK:   # the ball is lifted from rest up to its start angle (motion from frame 0), then held
            th = a0r * ease(0.15 + tl / 1.1) + 0.012 * math.sin(tl * 7 + i)
        else:
            th = float(th_arr[min(int(race_t / dt), len(th_arr) - 1)])
        bx, by = px - Lp * math.sin(th), py + Lp * math.cos(th)
        c.set_source_rgb(*WHITE); c.set_line_width(5); c.move_to(px, py); c.line_to(bx, by); c.stroke()
        c.set_source_rgb(*WHITE); c.arc(px, py, 8, 0, 2 * math.pi); c.fill()
        r_ = R["br"][i]; ball(c, bx, by, r_, COL[lab], lab)
        tag = f"{lab} · {L:g} m" + (f" · {mass}" if mass else f" · {a0}°")
        if R.get("count"): text(c, tag, 32, py + Lp + 90 if L < 1 else py + Lp + 80, COL[lab], px)
        else: text(c, tag, 34, py + 40, COL[lab], px + 250, center=False)
        if R.get("count") and tl >= PICK:
            n = int(min(race_t, R["T"][0]) / P + 1e-6); text(c, f"swings: {n}", 40, py + Lp + (140 if L < 1 else 130), WHITE, px)
        elif race_t >= P or reveal:
            text(c, f"back in {P:.2f} s", 36, py + 90, COL[lab], px + 250, center=False)
        if reveal and lab == R["answer"]:
            u = ease((tl - PICK - R["race"]) / 0.3); c.set_source_rgb(*YEL); c.set_line_width(8); c.new_path()
            c.arc(bx, by, r_ + 14 + 10 * (1 - u), 0, 2 * math.pi); c.stroke()

def throw_frame(c, R, tl, k):
    race_t = max(0, tl - PICK) / R["slow"]; tf = R["T"][0]; t_ = min(race_t, tf)
    top, x0 = 620, 230; floor = top + R["h"] * SC + BR
    c.set_source_rgba(*DIM, 0.6); c.set_line_width(3); c.set_dash([14, 10]); c.move_to(40, top); c.line_to(W - 40, top); c.stroke(); c.set_dash([])
    text(c, "same height", 30, top + 44, DIM, W - 60 - 160, center=False)
    c.set_source_rgb(*TRACK); c.rectangle(0, floor, W, 14); c.fill()                                               # floor
    reveal = tl >= PICK + R["race"]
    # trails every 0.05 s (physical)
    for j in range(1, int(t_ / 0.05) + 1):
        tj = j * 0.05; yj = top + 0.5 * G * tj * tj * SC
        c.set_source_rgba(*COL["A"], 0.45); c.arc(x0, yj, 9, 0, 2 * math.pi); c.fill()
        c.set_source_rgba(*COL["B"], 0.45); c.arc(x0 + 90 + R["vx"] * tj * SC, yj, 9, 0, 2 * math.pi); c.fill()
        if reveal:
            c.set_source_rgba(1, 1, 1, 0.25); c.set_line_width(2); c.move_to(x0, yj); c.line_to(x0 + 90 + R["vx"] * tj * SC, yj); c.stroke()
    y = top + 0.5 * G * t_ * t_ * SC
    bob = 3 * math.sin(tl * 9) if tl < PICK else 0
    ball(c, x0, y + bob, BR, COL["A"], "A"); ball(c, x0 + 90 + R["vx"] * t_ * SC, y + bob, BR, COL["B"], "B")
    if race_t >= tf or reveal:
        text(c, f"both: {tf:.2f} s", 40, floor + 70, WHITE)

def chips(c, R, tl):
    if "chips" not in R: return
    reveal = tl >= PICK + R["race"]; n = len(R["chips"]); w = 300; gap = 30; x0 = (W - n * w - (n - 1) * gap) / 2; y = 470
    for j, ch in enumerate(R["chips"]):
        lab = ch[0]; x = x0 + j * (w + gap); win = reveal and (lab == R["answer"][0] if R["answer"] != "TIE" else lab == "C")
        c.set_source_rgb(*COL[lab]); rr(c, x, y, w, 76, 16)
        if win: c.fill(); text(c, ch, 38, y + 52, BG, x + w / 2)
        else: c.set_line_width(4); c.stroke(); text(c, ch, 38, y + 52, COL[lab], x + w / 2)
        if win:
            u = ease((tl - PICK - R["race"]) / 0.3); c.set_source_rgb(*WHITE); c.set_line_width(6)
            rr(c, x - 10 - 8 * (1 - u), y - 10 - 8 * (1 - u), w + 20 + 16 * (1 - u), 96 + 16 * (1 - u), 22); c.stroke()

def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sf); c.set_source_rgb(*BG); c.paint()
    if t < T_SCORE:
        k = max(i for i, R in enumerate(ROUNDS) if R["t0"] <= t); R = ROUNDS[k]; tl = t - R["t0"]
        quiet = PIT >= 5 and k == 0 and tl < 1.0                                       # D39(2): 0-1 s only the question
        if quiet:
            text(c, R["q"], 68 if len(R["q"]) < 20 else 58, 240, WHITE)
        else:
            header(c, k, R, tl); countdown(c, tl)
        {"lanes": lanes_frame, "throw": throw_frame, "chords": chords_frame, "cliff": cliff_frame, "roll": roll_frame, "pend": pend_frame}[R["kind"]](c, R, tl, k)
        if not quiet: chips(c, R, tl)
        if PIT >= 5 and k == 0 and 1.0 <= tl < 1.3:                                   # fade the rest in
            c.set_source_rgba(*BG, 1 - ease((tl - 1.0) / 0.3)); c.rectangle(0, 30, W, 260 - 30 - 80); c.fill(); c.rectangle(0, 270, W, 300); c.fill()
        if R.get("credit"): text(c, R["credit"], 34, 610, YEL)
        if k == 0 and tl < PICK and PIT < 5:
            c.save(); pz = 1 + 0.04 * math.sin(tl * 6); c.translate(W / 2, 1720); c.scale(pz, pz); c.translate(-W / 2, -1720)
            plaque(c, {1: "BET YOU GET ONE WRONG", 2: "HARDER THAN #1. BET YOU MISS ONE", 4: "YOUR QUESTIONS. BET YOU MISS ONE"}.get(PIT, "3 BETS. BET YOU MISS TWO"), 54, 1740, RED, WHITE); c.restore()
        if PICK <= tl < PICK + R["race"]:
            text(c, f"SLOW MOTION ×{R['slow']:g} · " + ("no air · real gravity" if R["kind"] in ("cliff", "pend") else "no friction · real gravity"), 34, 1860, DIM) if R["slow"] != 1 else text(c, "REAL SPEED · no air · real gravity", 34, 1860, DIM)
        if tl >= PICK + R["race"]:
            u = ease((tl - PICK - R["race"]) / 0.25)
            c.set_source_rgba(*BG, 0.9 * u); c.rectangle(0, 1640, W, 280); c.fill()
            plaque(c, R["why"][0], 56, 1720)
            for j, s in enumerate(R["why"][1:]): text(c, s, 36, 1800 + 46 * j, WHITE)
    else:
        R = ROUNDS[-1]; {"lanes": lanes_frame, "throw": throw_frame, "chords": chords_frame, "cliff": cliff_frame, "roll": roll_frame, "pend": pend_frame}[R["kind"]](c, R, R["len"] - 0.01, 2); chips(c, R, R["len"] - 0.01)
        u = ease((t - T_SCORE) / 0.35); c.set_source_rgba(*BG, 0.96 * u); c.paint()
        if PIT == 6:   # D41 finale card: season closed, no new dated promise
            text(c, "THE ANSWERS", 56, 430, DIM); plaque(c, ANS, 96, 570)
            text(c, "no bets came in on #5 — so these were all new", 36, 680, DIM)
            plaque(c, "PREDICT IT · SEASON OVER", 60, 880, RED, WHITE)
            text(c, "6 episodes · 18 rounds · every answer computed", 38, 960, WHITE)
            text(c, "DAILY SIMULATIONS CONTINUE", 56, 1180, YEL)
            c.save(); c.translate(W / 2, 1400); c.scale(0.85 + 0.15 * u, 0.85 + 0.15 * u); c.translate(-W / 2, -1400)
            plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1420); c.restore()
            text(c, "a new satisfying physics sim every few hours", 40, 1530, WHITE)
            return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]
        if PIT >= 5:   # D38: no score ask; one honest invitation + the dated-ish next episode
            text(c, "THE ANSWERS", 56, 430, DIM); plaque(c, ANS, 96, 570)
            text(c, "no bets came in on #4 — so these were all new", 36, 680, DIM)
            plaque(c, "YOUR BET COULD BE A ROUND", 52, 880, RED, WHITE); text(c, "testable bets in the comments get built + credited", 38, 955, WHITE)
            text(c, f"PREDICT IT #{PIT + 1}", 80, 1150, YEL); text(c, "THIS WEEK — NEW PHYSICS", 46, 1222, WHITE)
            c.save(); c.translate(W / 2, 1400); c.scale(0.85 + 0.15 * u, 0.85 + 0.15 * u); c.translate(-W / 2, -1400)
            plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1420); c.restore()
            text(c, "so you don't miss the next round", 42, 1530, WHITE)
            return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]
        if PIT >= 2:
            text(c, "HOW MANY DID YOU GET?", 64, 470, WHITE)
            plaque(c, "COMMENT  _ / 3", 88, 630)
            text(c, f"answers: {ANS}", 42, 740, DIM)
            if PIT >= 4:
                plaque(c, "YOUR BET COULD BE A ROUND", 52, 900, RED, WHITE); text(c, "2 of today's 3 came from your comments", 40, 975, WHITE)
                text(c, f"PREDICT IT #{PIT + 1}", 80, 1150, YEL); text(c, "TOMORROW — NEW PHYSICS", 46, 1222, WHITE)
            else:
                plaque(c, "SEND THIS TO SOMEONE", 52, 900, RED, WHITE); text(c, "who'll say 45° on round 3" if PIT == 2 else "who'll say 'dip first' on round 2", 42, 975, WHITE)
                text(c, f"PREDICT IT #{PIT + 1}", 80, 1150, YEL); text(c, "THIS WEEK — NEW PHYSICS", 46, 1222, WHITE)
            c.save(); c.translate(W / 2, 1400); c.scale(0.85 + 0.15 * u, 0.85 + 0.15 * u); c.translate(-W / 2, -1400)
            plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1420); c.restore()
            text(c, "so you don't miss the next round", 42, 1530, WHITE)
            return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]
        text(c, "HOW MANY DID YOU GET?", 64, 560, WHITE)
        plaque(c, "COMMENT  _ / 3", 88, 720)
        text(c, "answers: B · C · B", 42, 830, DIM)
        text(c, "PREDICT IT #2", 84, 1060, YEL); text(c, "TOMORROW — HARDER PHYSICS", 46, 1135, WHITE)
        c.save(); c.translate(W / 2, 1320); c.scale(0.85 + 0.15 * u, 0.85 + 0.15 * u); c.translate(-W / 2, -1320)
        plaque(c, "FOLLOW @CRUSH.MULTIPLY", 70, 1340); c.restore()
        text(c, "so you don't miss the next round", 42, 1450, WHITE)
    return np.frombuffer(sf.get_data(), np.uint8).reshape(H, sf.get_stride() // 4, 4)[:, :W, :3][:, :, ::-1]

def sfx(path):
    sr = 44100; n = int(TOTAL * sr); a = np.zeros(n)
    def add(t0, sig):
        i = int(t0 * sr); a[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d, v, decay=18):
        tt = np.arange(int(d * sr)) / sr; return v * np.sin(2 * np.pi * f * tt) * np.exp(-decay * tt)
    for R in ROUNDS:
        s0 = R["t0"]; add(s0, tone(330, .4, .25, 8) + tone(495, .4, .15, 8))
        for sec in range(3): add(s0 + sec, tone(1000 + 200 * sec, .08, .3, 60))
        tt = np.arange(int(PICK * sr)) / sr; f = 110 * 2 ** (tt / PICK)
        add(s0, 0.05 * np.sin(2 * np.pi * np.cumsum(f) / sr) * (0.4 + 0.6 * tt / PICK))
        add(s0 + PICK, tone(1568, .25, .35, 12))                                   # GO
        rd = R["race"]; tt = np.arange(int(rd * sr)) / sr                           # rolling rumble
        add(s0 + PICK, 0.08 * np.sin(2 * np.pi * (80 + 60 * tt / rd) * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt)))
        for T in R["T"]: add(s0 + PICK + T * R["slow"], tone(1046, .3, .3, 10))      # finish ticks at the REAL finish times
        add(s0 + PICK + rd, tone(880, .9, .35, 5) + tone(1320, .9, .2, 5) + tone(1760, .9, .1, 5))
    tt = np.arange(n) / sr
    add(0, 0.045 * (np.sin(2 * np.pi * 220 * tt) + 0.6 * np.sin(2 * np.pi * 277.2 * tt) + 0.5 * np.sin(2 * np.pi * 329.6 * tt)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.5 * tt)))
    add(T_SCORE, tone(659, .7, .25, 5) + tone(988, .7, .15, 5))
    a = np.clip(a, -1, 1); w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 32000).astype(np.int16).tobytes()); w.close()

if __name__ == "__main__":
    print("round times:", [[round(x, 3) for x in R["T"]] for R in ROUNDS], "answers", ANS, [R.get("X") for R in ROUNDS])
    print("round starts:", [round(R["t0"], 2) for R in ROUNDS], "score", round(T_SCORE, 2), "end", round(T_END, 2), "total", round(TOTAL, 2))
    if len(sys.argv) < 2: sys.exit()
    out = sys.argv[1]
    if os.environ.get("SNAP"):
        import PIL.Image
        for s in os.environ["SNAP"].split(","): PIL.Image.fromarray(np.ascontiguousarray(frame(float(s)))).save(f"{out}_{s}.png")
        sys.exit()
    wav = out + ".sfx.wav"; sfx(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                         stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)): p.stdin.write(np.ascontiguousarray(frame(f / FPS)).tobytes())
    p.stdin.close(); p.wait()
