"""Generate one finished reel.  usage: python3 make.py KIND OUT.mp4 [SEED]
KIND: press | crusher | belts.  Random seed + hue picked from SEED; growth curve checked before rendering."""
import os, sys, random, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__))
kind, out = sys.argv[1], os.path.abspath(sys.argv[2])
master = int(sys.argv[3]) if len(sys.argv) > 3 else random.randrange(10**9)
rnd = random.Random(master)
MECHS = json.load(open(os.path.join(HERE, "mechs.json")))          # base.py-engine mechanisms
if kind == "auto":                                                   # weighted pick, never a kind used in the last 2 posts
    W = json.load(open(os.path.join(HERE, "..", "rotation.json")))
    last = []
    pc = os.path.join(HERE, "..", "posts.csv")
    if os.path.exists(pc):
        import csv
        rows = list(csv.DictReader(open(pc)))
        last = [r["kind"] for r in rows[-2:]]
    opts = {k: w for k, w in W.items() if w > 0 and k not in last} or {k: w for k, w in W.items() if w > 0 and k not in last[-1:]} or W
    kind = rnd.choices(list(opts), weights=list(opts.values()))[0]
# ---- per-video style: shape + background never repeat the recent posts ----
import style as _st
recent = []
_pc = os.path.join(HERE, "..", "posts.csv")
if os.path.exists(_pc):
    import csv
    recent = [r.get("style", "").split("|")[0] for r in csv.DictReader(open(_pc))][-6:]
_shapes = [x for x in _st.SHAPES if all(not r.startswith(x + ":") for r in recent[-4:])] or _st.SHAPES
_bgs = [x for x in _st.BG_NAMES if all(not r.endswith(":" + x) for r in recent[-2:])] or _st.BG_NAMES
STYLE = {"shape": os.environ.get("SHAPE") or rnd.choice(_shapes), "bg": os.environ.get("BG") or rnd.choice(_bgs)}
# ---- structural variant of the mechanism: never the same build as this kind's recent posts (owner rule 2026-11-24) ----
VARIANTS = {
    "belts":   {"v3cw": {}, "v3ccw": dict(SIGN="-1"), "v2ccw": dict(SIGN="-1", NV="2", PTH="28", ACT="12,0"),
                "v4cw": dict(NV="4", PTH="20", ACT="11,0,14,17")},
    "blender": {"arm4": {}, "arm3": dict(NARM="3", ARM="200"), "arm6": dict(NARM="6"), "prop2": dict(NARM="2", ARM="300", HUBY="1300", BANNER="ONE PROPELLER. ON A STAND."), "mid5": dict(NARM="5", ARM="398", HUBY="1185", BANNER="FIVE BLADES. DEAD CENTRE."), "rev4": dict(REV="6", BANNER="THE BLADE KEEPS REVERSING.")},   # prop2 2026-12-05 19:47: blade mount raised from the jar floor to a tall stand (HUBY 1300), only 2 long blades (300) sweep the whole lower jar like a propeller
    "wheel":   {"pad6": {}, "pad4": dict(NP="4"), "pad8": dict(NP="8"), "small": dict(WR="280", CH0="1.4"), "pad3": dict(NP="3", LY="1120"), "pad5": dict(NP="5"), "pad4hi": dict(NP="4", LY="1040"), "small4": dict(NP="4", WR="280", CH0="1.4", LY="1100"), "big10": dict(NP="10", WR="360", LY="1020", CH0="1.6"), "duo2": dict(NP="2", WR="370", LY="1060", CH0="1.2", W1="3.8"), "pad7lo": dict(NP="7", WR="300", LY="1140", CH0="1.5", W1="3.0"), "nine9": dict(NP="9", WR="340", LY="1070", CH0="1.6", W1="3.0", START_X="310", START_Y="1045", START_VX="20", BANNER="NINE PADDLES. ONE LASER."), "climb4": dict(NP="4", WR="320", W0="1.5", LADDER="1220,1000,4", CH0="1.6", W1="3.0", START_X="300", START_Y="1190", START_VX="20", BANNER="THE LASER CLIMBS."), "drop3": dict(NP="4", WR="320", LADDER="1010,1180,3", CH0="1.6", W1="3.0", START_X="300", START_Y="1100", START_VX="20", BANNER="THE LASER DROPS."), "twin5": dict(NP="5", WR="330", LY="1150", LY2="1000", CH0="2.6", W1="3.0", START_X="300", START_Y="1140", START_VX="20", BANNER="FIVE PADDLES. TWO LASERS."), "big4": dict(NP="4", WR="375", LY="1050", CH0="1.2", W1="3.0", START_X="290", START_Y="1080", START_VX="20", BANNER="FOUR GIANT PADDLES."), "mirror4": dict(MIRROR="1", NP="4", WR="350", LY="1090", CH0="1.3", W1="3.0", START_X="790", START_Y="1060", START_VX="-20", BANNER="THE WHEEL SPINS BACKWARDS."), "mirrorclimb5": dict(MIRROR="1", NP="5", WR="330", W0="1.2", LADDER="1210,1000,4", CH0="1.6", W1="3.0", START_X="790", START_Y="1180", START_VX="-20", BANNER="BACKWARDS WHEEL. CLIMBING LASER."), "mirrortwin3": dict(MIRROR="1", NP="3", WR="360", LY="1150", LY2="1000", CH0="2.4", W1="3.0", MAXN="1000", START_X="790", START_Y="1140", START_VX="-20", BANNER="THREE PADDLES. TWO LASERS.")},   # mirrortwin3 2026-12-09 03:47: first MIRRORED wheel with TWO x2 lasers (1150 + 1000 on the right rising side), only 3 paddles on a 360 wheel -> each big scoop crosses both beams; MAXN 1000 (D50)   # mirrorclimb5 2026-12-08 19:47: first MIRRORED wheel with a LADDER laser -- 5 paddles spin backwards, the x2 laser on the right climbs 1210->1000 in 4 visible steps   # mirror4 2026-12-07 12:47: first MIRRORED wheel (MIRROR env) -- spins the other way, rising side + x2 laser on the RIGHT, 4 paddles, wheel 350, laser 1090   # big4 2026-12-06 23:47: the proven pad4hi layout (4 paddles, high laser) on the LARGEST wheel yet (375) -- each paddle lifts a bigger scoop through the x2 line   # twin5 2026-12-06 01:47: first wheel with TWO x2 lasers (LY2 env, 1150 + 1000) on the rising side of a 5-paddle wheel; slower recharge (2.6) keeps the slow start   # drop3 2026-12-05 12:47: mirror of climb4 -- the x2 laser starts high (1010) and DROPS one step every 10 s (1095, 1180), so splits get easier as the clip runs
    "gates":   {"g3": {}, "g4": dict(GY="850,1020,1190,1360", GACT="0,10,16,21"), "wide": dict(COLW="130"), "g2": dict(GY="960,1260", GACT="0,8", CH0="0.8"), "bucket": dict(PSP="130", V1="1100"), "stack": dict(GY="1060,1180,1300", GACT="0,11,19", COLW="112"), "high": dict(GY="760,880,1000", GACT="0,11,19", COLW="104"), "tight": dict(GY="800,1050,1300", GACT="0,10,18", COLW="84", PSP="72", START_Y="745", START_VX="40", CH0="1.3"), "slide4": dict(GY="800,980,1160,1340", GACT="0,8,14,19", START_Y="745", START_VX="20", CH0="1.2", GSLIDE="190,190,3.0", BANNER="FOUR GATES. ALL MOVING."), "dart3": dict(GY="860,1090,1320", GACT="0,7,13", START_Y="745", START_VX="30", CH0="1.0", GSLIDE="215,165,2.4", BANNER="3 GATES. ALL SLIDING."), "five": dict(GY="820,960,1100,1240,1380", GACT="0,10,16,21,25", CH0="4", CH1="0.03", START_Y="745", START_VX="30", BANNER="FIVE ×2 GATES."), "one3": dict(GNS="3", GY="1060", GACT="0", CH0="4", CH1="0.015", START_Y="745", START_VX="30", BANNER="ONE GATE. EVERY PASS ×3."), "wide2": dict(GY="900,1250", GACT="0,9", COLW="160", CH0="1.0", START_Y="745", START_VX="30", BANNER="TWO GATES. GIANT LIFTS."), "bob2": dict(GY="940,1230", GACT="0,8", GVERT="95,3.4", CH0="1.0", START_Y="745", START_VX="30", BANNER="TWO GATES. BOBBING UP AND DOWN."), "orbit2": dict(GY="960,1230", GACT="0,8", GSLIDE="250,130,3.6", GVERT="70,3.6", GVPH="1.5708", CH0="1.0", MAXN="980", START_Y="745", START_VX="30", BANNER="TWO GATES. FLYING IN CIRCLES.")},   # orbit2 2026-12-08 23:47: short gates slide AND bob on the same period -> each x2 gate flies an oval loop, the two in opposite phase; MAXN 980 (D50 moving answer)
    "tumbler": {"base": {}, "high3": dict(NF="3", FL="190", LOFF="230", BANNER="THE LASER IS ON TOP."), "big8": dict(DR="470", NF="8", FL="85", LOFF="120", BANNER="EIGHT FINS. ONE LASER."), "low2": dict(NF="2", FL="220", LOFF="-110", BANNER="TWO FINS. LASER BELOW."), "mini6": dict(DR="370", NF="6", FL="105", LOFF="0", MAXN="600", BANNER="SMALL DRUM. SIX FINS."), "tiny3": dict(DR="400", NF="3", FL="200", LOFF="-40", TBR="11", MAXN="1000", BANNER="TINY SHAPES. THREE FINS."), "low5": dict(DR="420", NF="5", FL="150", LOFF="-130", TBR="12", MAXN="880", BANNER="FIVE FINS. LASER BELOW."), "deep3": dict(DR="450", NF="3", FL="215", LOFF="-215", TBR="11", MAXN="1180", BANNER="THE LASER IS ON THE FLOOR.")},   # low5 2026-12-08 15:47: 5 medium fins with the x2 laser 130 BELOW centre in a 420 drum (ideas.md LOW LASER + 5 fins)   # mini6 2026-12-07 01:47: smallest drum (370) with 6 short fins and the x2 laser straight through the centre   # low2 2026-12-06 03:47: only 2 long fins (220) and the x2 laser moved BELOW the centre (110 under) -- the pile itself drags shapes across the beam at the bottom of every turn   # big8 2026-12-05 09:47: widest drum (470) with 8 short fins (85) and the laser 120 above centre   # high3 2026-12-04 03:47: 3 long fins (190) carry the pile over a laser moved high (230 above centre) -- shapes split only when lifted to the top and dropped   # deep3 2026-12-09 01:47: biggest-but-one drum (450), 3 very long fins (215), x2 laser LOWEST ever (215 below centre) -- the pile slides through the beam at the bottom of every turn; MAXN 1180 (D50)
    "portal":  {"base": {}, "sparse": dict(PEGDX="190", PEGDY="128", PEGR="20", PW="95", OY="600", PEG0="820", BANNER="BIG PEGS. ONE PORTAL."), "swing": dict(OSW="280,6", BANNER="THE OUT PORTAL SWINGS."), "dual": dict(ODUAL="250", BANNER="ONE IN. TWO OUTS.")},   # dual 2026-12-06 19:47: TWO violet OUT portals (x 290 / 790), each split sends one child out of each, rain on both halves of the pegboard   # swing 2026-12-06 15:47: the violet OUT portal rides a rail and swings 280 px left-right (6 s period), so the x2 rain sweeps the whole pegboard   # sparse 2026-12-05 15:47: few big pegs (r 20, 190x128 grid) instead of the dense small-peg board, wider IN portal (95), OUT portal lower (600)
    "press":   {"c1": "2.2,1.5,0.7", "c2": "2.0,1.4,0.65", "c3": "2.4,1.6,0.75", "funnel": "2.2,1.5,0.7", "wide": "2.2,1.5,0.7", "chunky": "2.2,1.5,0.7", "narrow": "2.2,1.2,0.5", "offset": "2.2,1.5,0.7", "tiny": "2.2,1.5,0.7", "anvil": "0.9,2.0,0.75", "squat": "2.2,1.5,0.7", "tall": "2.2,1.5,0.7", "broad": "2.3,1.5,0.7", "right": "2.2,1.5,0.7", "deep": "2.2,1.5,0.7", "vtall": "0.3,1.6,0.7", "ledge2": "0.3,1.4,0.65", "stairs3": "0.3,1.4,0.65", "roof": "0.3,1.4,0.65", "hopper": "0.3,1.4,0.65", "islands": "0.3,1.4,0.65", "stagger": "0.3,1.4,0.65", "posts2": "0.3,1.4,0.65"},
}
VLOG = os.path.join(HERE, "..", "variants.log")
used = [l.split() for l in open(VLOG)] if os.path.exists(VLOG) else []
variant, VENV = "base", {}
if kind in VARIANTS:
    vs = list(VARIANTS[kind]); mine = [u[2] for u in used if len(u) > 2 and u[1] == kind]
    keep = len(vs) - 1                                   # avoid every variant used in this kind's last len-1 posts
    fresh = [v for v in vs if v not in mine[-keep:]] or vs
    variant = os.environ.get("VARIANT") or rnd.choice(fresh)
    VENV = VARIANTS[kind][variant]
WORK = f"/tmp/vr_{kind}_{master}"
os.makedirs(WORK, exist_ok=True)
env = dict(os.environ, WORK=WORK, HUE=os.environ.get("HUE") or str(rnd.choice([0, 0, 40, 80, 140, 200, 260, 310])), PYTHONDONTWRITEBYTECODE="1", STYLE=json.dumps(STYLE))
# press geometry variants (presssim2 env): funnel = steep V tank under a narrower slab, smaller shapes (2026-11-25)
PRESS_ENV = {"funnel": dict(PX0="440", PX1="640", SLOPE_Y="1050", PBR="13", PBY0="980", MAXN="900"),
             "wide": dict(PX0="300", PX1="780", SLOPE_Y="1500", MAXN="900"),
             "chunky": dict(PBR="19", MAXN="600"),
             "narrow": dict(PX0="470", PX1="610", PBR="13", MAXN="900"),
             "offset": dict(PX0="220", PX1="500", SLOPE_Y="1250", MAXN="900"),
             "tiny": dict(PBR="10", MAXN="1400"),
             "anvil": dict(START="anvil"),
             "squat": dict(PBY0="1040", PX0="330", PX1="750", SLOPE_Y="1460", PBR="10.5", MAXN="1100"),
             "tall": dict(PBY0="840", PX0="410", PX1="670", SLOPE_Y="1400", PBR="12.5", MAXN="1000"),
             "broad": dict(PBY0="980", PX0="250", PX1="830", SLOPE_Y="1560", PBR="17", MAXN="620"),
             "right": dict(PBY0="940", PX0="580", PX1="860", SLOPE_Y="1250", PBR="16", MAXN="720"),
             "deep": dict(PBY0="880", PX0="290", PX1="790", SLOPE_Y="1480", PBR="14", MAXN="900"),
             "vtall": dict(PBY0="860", PX0="400", PX1="680", SLOPE_Y="1180", PBR="12.5", MAXN="1000", START="anvil"),
             "ledge2": dict(PBY0="880", PBR="13", MAXN="900", START="anvil", LEDGE="150,1150,330,1200;930,1020,730,1075", BANNER="TWO SHELVES. ONE PRESS."),
             "stairs3": dict(PBY0="880", PX0="580", PX1="860", SLOPE_Y="1250", PBR="13", MAXN="900", START="anvil", LEDGE="160,1000,300,1030;290,1140,430,1170;420,1290,540,1320", BANNER="THREE STEPS. ONE PRESS."),
             "roof": dict(PBY0="860", PX0="220", PX1="500", SLOPE_Y="1250", PBR="11.5", MAXN="900", START="anvil", LEDGE="630,1240,760,1150;760,1150,890,1240", BANNER="ONE PRESS. ONE ROOF."),
             "hopper": dict(PBY0="860", PBR="12.5", MAXN="950", START="anvil", LEDGE="170,1040,370,1190;910,1040,710,1190", BANNER="TWO RAMPS. ONE PRESS."),
             "islands": dict(PBY0="870", PBR="12.5", MAXN="950", START="anvil", LEDGE="215,1110,345,1150;865,1110,735,1150", BANNER="TWO FLOATING SHELVES."),
             "stagger": dict(PBY0="860", PBR="11", MAXN="1150", START="anvil", LEDGE="170,970,370,1100;910,1170,720,1300", BANNER="ONE RAMP HIGH. ONE RAMP LOW."),
             "posts2": dict(PBY0="860", PBR="11.5", MAXN="1260", START="anvil", LEDGE="285,1250,285,1470;795,1250,795,1470", BANNER="TWO POSTS. ONE PRESS.")}   # posts2 2026-12-09 09:47: first VERTICAL obstacles -- two steel posts stand on the V slopes either side of the slab; thrown splits ricochet off them back down to the press; MAXN 1260 (D50)   # stagger 2026-12-08 21:47: hopper ramps at DIFFERENT heights (left high 970-1100, right low 1170-1300), small shapes, MAXN 1150 (D50 moving answer)   # islands 2026-12-07 03:47: two short free-floating shelves (gap to both walls) tilted toward the slab -- splits land on them and roll back to the press, or drop behind them down the walls   # hopper 2026-12-05 23:47: two long mirrored ramps from both walls slope DOWN toward the slab (a hopper) -- thrown splits slide straight back under the press until the pile buries the ramps   # roof 2026-12-05 03:47: press on the left, a free-standing A-roof in the right half -- splits thrown right hit the peak and slide off either side, back to the press or down the long right slope   # stairs3 2026-12-04 01:47: press shifted right, a 3-step staircase of short shelves descends from the left wall toward the slab -- splits thrown left bounce down the steps back into the press   # ledge2 2026-12-03 01:47: two steel shelves on the walls (left low, right high) catch the thrown splits and spill them back onto the slab; vtall 2026-12-02 01:47: tallest glass (860) + steep V walls (1180) under a mid slab (280 px), shape starts ON the anvil, first slam 0.3 s -> first x2 at 0.3 s (D36(3)); a steep V + WIDE slab wedges the splits on the walls (tested, dropped)
if kind == "press": env.update(PRESS_ENV.get(variant, {}))
PY = [sys.executable, "-B"]

def sh(args, **kw):
    subprocess.run(args, check=True, cwd=HERE, env={**env, **kw.get("extra", {})})

def capture(code, extra=None):
    r = subprocess.run(PY + ["-c", code], cwd=HERE, env={**env, **(extra or {})}, check=True, capture_output=True, text=True)
    return r.stdout

def mux(parts, wav):
    lst = os.path.join(WORK, "l.txt")
    with open(lst, "w") as f:
        for p in parts: f.write(f"file '{p}'\n")
    tmp = out[:-4] + "_tmp.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-filter_complex",
                    # D34 audio master (sound adviser 11-30): quiet own pulse bed so no gap >0.5 s, loudnorm -14 LUFS / TP -1 dB
                    "sine=f=110:d=60,volume=0.14,tremolo=f=2:d=0.3[b];[1:a][b]amix=inputs=2:duration=first:normalize=0,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-2:LRA=7,aresample=176400,alimiter=limit=0.55:level=false:attack=1:release=50,lowpass=f=15000,aresample=44100[a]",
                    "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out)

def pick(test, seeds):
    for s in seeds:
        if test(s): return s
    return seeds[0]

seeds = [rnd.randrange(1, 100000) for _ in range(12)]
if os.environ.get("SIMSEED"): seeds = [int(os.environ["SIMSEED"])]   # matched-pair controls (D21)
info = dict(kind=kind, master=master, hue=env["HUE"], style=f"{STYLE['shape']}:{STYLE['bg']}", variant=variant)

if kind == "press":
    cfg = VENV
    def ok(s):
        o = capture(f"import presssim2 as p\nr=p.run({cfg},{s},record=False)\ncr=r['HIT']\n"
                    "n=lambda t:1+int(cr[cr[:,0]<=t][:,1].sum()) if len(cr) else 1\nprint(r['n'],n(6),n(15))")
        fin, a6, a15 = map(int, o.split())
        print("press", s, fin, a6, a15, flush=True)
        return fin >= 250 and a6 <= 6 and a15 <= 80
    s = pick(ok, seeds); info.update(seed=s, cfg=cfg)
    sh(PY + ["presssim2.py", "rec", cfg, str(s)])
    ps = [subprocess.Popen(PY + ["pressrender3.py", "render", str(i), "2"], cwd=HERE, env=env) for i in range(2)]
    sh(PY + ["pressrender3.py", "audio"])
    assert all(p.wait() == 0 for p in ps)
    mux([f"{WORK}/p3p0.mp4", f"{WORK}/p3p1.mp4"], f"{WORK}/p3_audio.wav")

elif kind == "press_twin":                       # 2026-11-26: two alternating presses over a W floor (press hit variation)
    env.update(ACT2="9", LV="0.55"); cfg = "2.2,1.7,0.7"
    def ok(s):
        o = capture(f"import press_twin_sim as p\nr=p.run({cfg},{s},record=False)\ncr=r['HIT']\n"
                    "n=lambda t:1+int(cr[cr[:,0]<=t][:,1].sum()) if len(cr) else 1\nprint(r['n'],n(5),n(10))")
        fin, a5, a10 = map(int, o.split())
        print("press_twin", s, fin, a5, a10, flush=True)
        return fin >= 500 and a5 <= 3 and a10 <= 12
    s = pick(ok, seeds[:4]); info.update(seed=s, cfg=cfg)
    sh(PY + ["press_twin_sim.py", "rec", cfg, str(s)])
    ps = [subprocess.Popen(PY + ["press_twin_render.py", "render", str(i), "2"], cwd=HERE, env=env) for i in range(2)]
    sh(PY + ["press_twin_render.py", "audio"])
    assert all(p.wait() == 0 for p in ps)
    mux([f"{WORK}/ptp0.mp4", f"{WORK}/ptp1.mp4"], f"{WORK}/pt_audio.wav")

elif kind == "crusher":
    R = dict(ZX="24", ZY="18", S1="50", OPEN="17,17,0,12,12")
    def ok(s):
        o = capture(f"import rollsim as r\nx=r.run({s},record=False)\nC=x['COUNT']\nprint(*[int(C[int(t*r.FPS)]) for t in (5,10,29.9)])", R)
        a5, a10, fin = map(int, o.split())
        print("crusher", s, a5, a10, fin, flush=True)
        return fin >= 800 and a5 <= 3 and a10 <= 40
    s = pick(ok, seeds); info.update(seed=s)
    sh(PY + ["rollsim.py", "rec", str(s)], extra=R)
    ps = [subprocess.Popen(PY + ["rollrender.py", "render", str(i), "2"], cwd=HERE, env=env) for i in range(2)]
    sh(PY + ["rollrender.py", "audio"])
    assert all(p.wait() == 0 for p in ps)
    mux([f"{WORK}/rlp0.mp4", f"{WORK}/rlp1.mp4"], f"{WORK}/rl_audio.wav")

elif kind in MECHS:
    m = MECHS[kind]; env.update(m.get("env", {})); env.update(VENV)
    o = subprocess.run(PY + [m["file"], "search"] + [str(x) for x in seeds[:8]], cwd=HERE, env=env, check=True, capture_output=True, text=True).stdout
    best = seeds[0]
    for line in o.strip().splitlines():
        sd, rest = line.split(" ", 1); c = json.loads(rest)
        print(kind, sd, c, flush=True)
        if c[-1] >= m.get("min_final", 500) and c[0] <= m.get("max5", 3) and c[1] <= m.get("max10", 12): best = int(sd); break
    info.update(seed=best)
    sh(PY + [m["file"], "rec", str(best)])
    sh(PY + [m["file"], "all"])
    os.replace(f"{WORK}/{m['name']}.mp4", out)
    # D36 (sound adviser 12-01): MECHS reels skipped the D34 master (-17.6 LUFS, +1.5 dBTP, 1 s silent tail) -> same chain here
    tmp = out[:-4] + "_m.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", out, "-filter_complex",
                    "sine=f=110:d=60,volume=0.14,tremolo=f=2:d=0.3[b];[0:a][b]amix=inputs=2:duration=first:normalize=0,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-2:LRA=7,aresample=176400,alimiter=limit=0.55:level=false:attack=1:release=50,lowpass=f=15000,aresample=44100[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out)
else:
    sys.exit("unknown kind")

import time
with open(VLOG, "a") as f: f.write(f"{time.strftime('%Y-%m-%dT%H:%M')} {kind} {variant} {info['style']}\n")
print(json.dumps(info))
