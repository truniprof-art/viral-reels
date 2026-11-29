"""Series 'ONE' (D21, 2026-11-29): the character layer on top of the proven press hit look.
ONE = the original ball (smug narrator, big eyes, mouth flaps on speech); every crush makes a Copy with its own eye shape.
Identity follows the lineage: the first child of a crushed ball keeps its parent's identity, the second child of a
labelled ball becomes a new Copy (up to 4 copies), all other balls stay plain.
Voice: ElevenLabs premade library voices only (key ONLY from env ELEVENLABS_API_KEY); espeak-ng fallback.

usage (engine dir on PYTHONPATH, WORK = folder with press2.npz from presssim2.py rec):
  python3 one_series.py tts LINES.json        -> WORK/vo/*.wav + WORK/vo/env.npz (mouth envelopes)
  python3 one_series.py snap LINES.json 0.5 3 ...
  python3 one_series.py render LINES.json PART NPART
  python3 one_series.py audio LINES.json      -> WORK/one_audio.wav (press sfx ducked under voices)
LINES.json = {"next": "THE WHEEL", "title": "THE PRESS", "lines": [{"t": 0.1, "who": "ONE", "text": "[smug] I'm totally unique."}, ...]}
who = ONE | A | B | C | D | chorus (chorus = every copy at once)."""
import os, sys, json, math, subprocess, urllib.request, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "engine"))
WORK = os.environ.get("WORK", "/tmp/vr")
VOICES = {"ONE": ("JBFqnCBsd6RMkjVDRZzb", 1.0),          # 'George' premade — ONE, fixed for the whole series
          "A": ("bIHbv24MWmeRgasZH58o", 1.22),           # 'Will' premade, pitched up
          "B": ("cgSgspJ2msm6clMCkdW9", 1.18),           # 'Jessica' premade, pitched up
          "C": ("iP95p4xoKVk53GoZ742B", 1.25),           # 'Chris' premade, pitched up
          "D": ("FGY2WhTYpPnrIDTdsKH5", 1.2)}            # 'Laura' premade, pitched up
SR = 44100

def sh(*a): return subprocess.run(a, check=True, capture_output=True, text=True).stdout
def dur(p): return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p))

def tts(text, vid, out):
    try:
        key = os.environ["ELEVENLABS_API_KEY"]
        body = json.dumps({"text": text, "model_id": os.environ.get("VOICE_MODEL", "eleven_v3"),
                           "voice_settings": {"stability": 0.0, "similarity_boost": 0.8}}).encode()
        rq = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128", data=body,
                                    headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
        with urllib.request.urlopen(rq, timeout=120) as r: open(out, "wb").write(r.read())
        return "elevenlabs"
    except Exception as e:
        clean = re.sub(r"\[[^\]]*\]", "", text).strip()
        sh("espeak-ng", "-v", "en-us", "-s", "175", "-w", out + ".wav", clean); sh("ffmpeg", "-y", "-loglevel", "error", "-i", out + ".wav", out)
        return "espeak-ng (fallback: %s)" % type(e).__name__

def load_wav(p):
    import wave
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

def do_tts(cfg):
    vo = f"{WORK}/vo"; os.makedirs(vo, exist_ok=True); eng = set(); tracks = []
    lines = cfg["lines"]
    for i, L in enumerate(lines):
        whos = ["A", "B", "C", "D"] if L["who"] == "chorus" else [L["who"]]
        nxt = lines[i + 1]["t"] if i + 1 < len(lines) else 33.0
        room = max(.4, nxt - L["t"] - .05)
        for w in whos:
            vid, pitch = VOICES[w]; raw = f"{vo}/l{i}_{w}.mp3"
            if not os.path.exists(raw): eng.add(tts(L["text"], vid, raw))
            fx = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
            if pitch != 1.0: fx += f",asetrate={int(SR * pitch)},aresample={SR},atempo={1 / pitch:.4f}"
            tmp = f"{vo}/p{i}_{w}.wav"; sh("ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", fx, "-ar", str(SR), "-ac", "1", tmp)
            d = dur(tmp); tempo = min(1.3, max(1.0, d / room))
            fit = f"{vo}/f{i}_{w}.wav"; sh("ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", f"atempo={tempo:.3f}", "-ar", str(SR), fit)
            d2 = dur(fit); off = 0.0 if L["who"] != "chorus" else 0.04 * "ABCD".index(w)
            tracks.append((L["t"] + off, w, fit, i))
            print(f"{L['t']:5.1f} {w} {d:4.2f}->{d2:4.2f}s room {room:4.2f}{'  OVERLAP' if d2 > room + .05 else ''}  {L['text']}")
    # mouth envelopes at 30 fps per speaker
    nf = int(33.5 * 30); env = {w: np.zeros(nf) for w in VOICES}
    for t0, w, p, _ in tracks:
        y = load_wav(p); hop = SR // 30
        for k in range(len(y) // hop):
            f = int(round(t0 * 30)) + k
            if 0 <= f < nf: env[w][f] = max(env[w][f], float(np.sqrt(np.mean(y[k * hop:(k + 1) * hop] ** 2))))
    for w in env:
        m = env[w].max()
        if m > 0: env[w] = np.clip(env[w] / (m * .6), 0, 1)
    np.savez(f"{vo}/env.npz", **env); json.dump([(t, w, p) for t, w, p, _ in tracks], open(f"{vo}/tracks.json", "w"))
    print("VOICE ENGINE:", ", ".join(sorted(eng)) or "cached")

# ------------------------------------------------------------------ video
def setup(cfg):
    import cairo, style as ST
    import pressrender3 as PR
    D = np.load(f"{WORK}/press2.npz"); PAR = D["PAR"]; BORN = D["BORN"]
    # identities along the lineage
    lab = {0: "ONE"}; free = ["A", "B", "C", "D"]
    for i in range(1, len(PAR)):
        p = int(PAR[i])
        if p < 0 or p not in lab: continue
        first = (i == 1) or int(PAR[i - 1]) != p          # children are created in pairs
        if first: lab[i] = lab[p]
        elif free: lab[i] = free.pop(0)
    ENV = dict(np.load(f"{WORK}/vo/env.npz")) if os.path.exists(f"{WORK}/vo/env.npz") else {}
    EYES = {"ONE": (0.36, 0.30, "round"), "A": (0.30, 0.30, "dot"), "B": (0.33, 0.22, "half"),
            "C": (0.28, 0.34, "uneven"), "D": (0.38, 0.26, "wide")}
    SIZE = {"ONE": 2.6, "A": 1.9, "B": 1.9, "C": 1.9, "D": 1.9}
    cur = {"t": 0.0}

    def mouth(w):
        f = int(round(cur["t"] * 30)); e = ENV.get(w)
        if e is None or not (0 <= f < len(e)): return 0.0
        v = e[f]; return float(v) * (0.55 + 0.45 * abs(math.sin(cur["t"] * 31)))

    def face(ctx, w, x, y, r):
        sp, er, kind = EYES[w]
        hy = float(PR.HEADY[min(len(PR.HEADY) - 1, int(cur["t"] * 30))]) if cur["t"] < PR.T_ZERO else -500
        dx, dy = PR.CXm - x, (hy - 40) - y; L = max(1.0, math.hypot(dx, dy)); px, py = dx / L, dy / L   # pupils track the slab
        for s in (-1, 1):
            ex, ey = x + s * r * sp, y - r * .22
            rr = r * er * (1.25 if (kind == "uneven" and s > 0) else 1.0)
            ctx.save(); ctx.translate(ex, ey)
            if kind == "half": ctx.scale(1, .62)
            if kind == "wide": ctx.scale(1.25, .85)
            ctx.arc(0, 0, rr, 0, 2 * math.pi); ctx.set_source_rgb(1, 1, 1); ctx.fill()
            pr = rr * (.33 if kind == "dot" else .5)
            ctx.arc(px * (rr - pr) * .8, py * (rr - pr) * .8, pr, 0, 2 * math.pi); ctx.set_source_rgb(.06, .06, .08); ctx.fill()
            ctx.restore()
            if w == "ONE":   # smug brows
                ctx.move_to(ex - rr * 1.0, ey - rr * 1.25 - s * 2); ctx.line_to(ex + rr * 1.0, ey - rr * 1.25 + s * 3)
                ctx.set_source_rgb(.06, .06, .08); ctx.set_line_width(max(2, r * .09)); ctx.stroke()
        m = mouth(w) if w == "ONE" else max(mouth(w), 0)
        mw, mh = r * .42, r * (.06 + .38 * m)
        ctx.save(); ctx.translate(x, y + r * .38); ctx.scale(mw, max(1.5, mh)); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(.06, .06, .08); ctx.fill()

    base_put = ST.put
    def put(ctx, c, glow, x, y, i, BR):
        w = lab.get(int(i))
        if w is None: return base_put(ctx, c, glow, x, y, i, BR)
        r = BR * SIZE[w]; yy = y - (r - BR) if cur["t"] < PR.T_ZERO else y
        ctx.arc(x, yy, r, 0, 2 * math.pi); ctx.set_source_rgb(c[0] * .78, c[1] * .78, c[2] * .78); ctx.fill()
        ctx.arc(x, yy, r - 2.6, 0, 2 * math.pi); ctx.set_source_rgb(*c); ctx.fill()
        if glow > 0: ctx.arc(x, yy, r - 2.6, 0, 2 * math.pi); ctx.set_source_rgba(1, 1, 1, .45 * glow); ctx.fill()
        face(ctx, w, x, yy, r)
    ST.put = put

    def subtitle(ctx, t, text):   # who is speaking, readable without sound
        for i, L in enumerate(cfg["lines"]):
            nxt = cfg["lines"][i + 1]["t"] if i + 1 < len(cfg["lines"]) else 33
            end = min(nxt, L["t"] + 1.6)
            if L["t"] <= t < end and t < PR.T_END - 1.5:
                s = re.sub(r"\[[^\]]*\]", "", L["text"]).strip().upper()
                who = "COPIES" if L["who"] == "chorus" else ("ONE" if L["who"] == "ONE" else "COPY")
                a = min(1, (t - L["t"]) / .08, (end - t) / .12)
                y0 = 620 if (11.9 <= t < 14.3) else 1850      # bottom strip; above the tank while the follow cue is up
                ctx.set_source_rgba(0, 0, 0, .55 * a); ctx.rectangle(90, y0 - 62, 900, 104); ctx.fill()
                col = (1, .85, .3, a) if L["who"] == "ONE" else (.6, .9, 1, a)
                text(ctx, who, 540, y0 - 28, 26, (col[0], col[1], col[2], .8 * a), cairo.FONT_WEIGHT_BOLD, 8)
                text(ctx, s, 540, y0 + 22, 50, (1, 1, 1, a), cairo.FONT_WEIGHT_BOLD, 1)

    def endcard(ctx, t, T_END, text, dur=1.6):
        if t < 2.4:   # first frame: <=4 words, no episode title before 3 s
            a = 1.0 if t < 1.9 else max(0, (2.4 - t) / .5)
            ctx.set_source_rgba(*ST.BG, .75 * a); ctx.rectangle(80, 560, 920, 110); ctx.fill()
            text(ctx, "HE MULTIPLIES WHEN CRUSHED", 540, 634, 52, (1, .72, .25, a), cairo.FONT_WEIGHT_BOLD, 2)
        subtitle(ctx, t, text)
        ST.midcue(ctx, t, text)
        t0 = T_END - dur
        if t <= t0: return
        a = min(1.0, (t - t0) / .25)
        ctx.set_source_rgba(*ST.BG, .86 * a); ctx.paint()
        text(ctx, f"ONE · EPISODE {cfg.get('ep', 1)} · {cfg.get('title', '')}", 540, 620, 34, ST.ink(.6 * a), cairo.FONT_WEIGHT_BOLD, 6)
        text(ctx, "FINAL COUNT", 540, 740, 40, ST.ink(.7 * a), cairo.FONT_WEIGHT_NORMAL, 8)
        text(ctx, f"{ST.LAST[0]}", 540, 900, 170, ST.ink(a), cairo.FONT_WEIGHT_BOLD, 2)
        text(ctx, "COPIES OF ONE", 540, 980, 40, ST.ink(.7 * a), cairo.FONT_WEIGHT_NORMAL, 8)
        text(ctx, f"NEXT: ONE vs {cfg['next']}", 540, 1150, 62, (1, 1, 1, a), cairo.FONT_WEIGHT_BOLD, 2)
        text(ctx, "a new episode every day", 540, 1225, 38, ST.ink(.8 * a), cairo.FONT_WEIGHT_NORMAL, 2)
        text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1360, 44, (1, .72, .25, a), cairo.FONT_WEIGHT_BOLD, 6)
        text(ctx, "so you don't miss what happens to ONE", 540, 1420, 32, (1, .72, .25, .9 * a), cairo.FONT_WEIGHT_NORMAL, 1)
    ST.endcard = endcard
    base_draw = PR.draw
    def draw(ctx, fo):
        cur["t"] = float(PR.TMAP[fo]); return base_draw(ctx, fo)
    return PR, draw, lab

def main():
    mode, cfg = sys.argv[1], json.load(open(sys.argv[2]))
    if mode == "tts": return do_tts(cfg)
    os.environ["NOBANNER"] = "1"
    PR, draw, lab = setup(cfg)
    import cairo
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, PR.W, PR.H); ctx = cairo.Context(surf)
    if mode == "snap":
        for x in map(float, sys.argv[3:]):
            draw(ctx, int(np.searchsorted(PR.TMAP, x))); surf.write_to_png(f"{WORK}/one_{x}.png")
        print("labels", {k: v for k, v in lab.items() if v != "ONE"}, "ONE ids", [k for k, v in lab.items() if v == "ONE"][:12])
    elif mode == "render":
        part, npart = int(sys.argv[3]), int(sys.argv[4]); a = len(PR.TMAP) * part // npart; b = len(PR.TMAP) * (part + 1) // npart
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{PR.W}x{PR.H}", "-r", str(PR.FPS), "-i", "-",
                              "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p", f"{WORK}/onep{part}.mp4"], stdin=subprocess.PIPE)
        for f in range(a, b): draw(ctx, f); surf.flush(); p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); assert p.wait() == 0
    elif mode == "audio":
        PR.audio(f"{WORK}/sfx.wav"); tr = json.load(open(f"{WORK}/vo/tracks.json"))
        args = ["ffmpeg", "-y", "-loglevel", "error"]
        for _, _, p in tr: args += ["-i", p]
        fl = "".join(f"[{k}]adelay={int(t * 1000)}|{int(t * 1000)},volume={1.7 if w == 'ONE' else 1.1}[v{k}];" for k, (t, w, _) in enumerate(tr))
        fl += "".join(f"[v{k}]" for k in range(len(tr))) + f"amix=inputs={len(tr)}:normalize=0,apad,atrim=0:33[vo]"
        sh(*args, "-filter_complex", fl, "-map", "[vo]", "-ar", str(SR), "-ac", "1", f"{WORK}/voice.wav")
        sh("ffmpeg", "-y", "-loglevel", "error", "-i", f"{WORK}/sfx.wav", "-i", f"{WORK}/voice.wav", "-filter_complex",
           "[1:a]asplit=2[sc][vo];[0:a][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=250[duck];"
           "[duck][vo]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]", "-map", "[a]", "-ar", str(SR), f"{WORK}/one_audio.wav")

if __name__ == "__main__": main()
