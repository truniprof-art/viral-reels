"""Viewer-request reel (2026-12-14): a Facebook comment under Ep154 said the survivors 'were also above the others —
switch them every time to see where they stand'. Same Ep154 setup (VEH=4, U=600, seed-1 lineup), 5 runs, every machine
moves one lane per run (river.py ROT=0..4, NOCARD=1 LANENUM=1). This script renders the verdict card and joins the runs.
Tally below is copied from the 5 plain runs (DRY output 2026-12-14), not tuned.
usage: python3 -B river_lanes.py OUT.mp4"""
import os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesmer import *
OUT = os.path.abspath(sys.argv[1]); D = os.path.dirname(OUT) + "/lanes"; EP = os.environ.get("EP", "")
SPEED = 1.5      # run 1 (the hook) at 1.5x
SPEED2 = 2.0     # runs 2-5 at 2x, first TRIM s cut so every run cuts in with the machines already in the water (D52 gate fix 12-14 12:47)
TRIM = 0.5
LANE = [("LANE 1", 5), ("LANE 2", 4), ("LANE 3", 0), ("LANE 4", 0), ("LANE 5", 0)]
MACH = "ROLLER 2 · DUMP TRUCK 2 · BULLDOZER 2 · EXCAVATOR 2 · CRANE 1"
CD = 5.0
syn = Synth(CD + 1); syn.bell(.1, 69, .5); syn.bell(.4, 76, .5); syn.bell(1.6, 81, .4)
syn.write(D + "/card.wav", .25)
vid = Video(D + "/card_v.mp4")
for f in range(int(CD * FPS)):
    t = f / FPS; a = min(1, t / .25); ctx = vid.ctx(); ctx.set_source_rgb(*BG); ctx.paint()
    if EP: text(ctx, f"EPISODE {EP}", 540, 330, 34, (1, 1, 1, .6 * a), False, 8)
    text(ctx, "YOU WERE RIGHT", 540, 450, 96, (.4, 1, .5, a), True, 3)
    text(ctx, "5 runs · every machine moves one lane each run", 540, 530, 36, (1, 1, 1, .85 * a))
    for i, (nm, n) in enumerate(LANE):
        b = min(1, max(0, (t - .3 - i * .15) / .2)); y = 650 + i * 95
        text(ctx, nm, 290, y, 50, (1, 1, 1, b), True, 2)
        for k in range(5):
            ctx.set_source_rgba(*(((.3, .9, .45) if k < n else (.9, .3, .3)) + (b,))); ctx.rectangle(430 + k * 72, y - 42, 58, 52); ctx.fill()
        text(ctx, f"{n}/5 SAFE", 905, y, 40, (1, 1, 1, b), True)
    c = min(1, max(0, (t - 1.4) / .3))
    text(ctx, "SAFE RUNS BY MACHINE:", 540, 1140, 32, (1, 1, 1, .8 * c), True)
    text(ctx, MACH, 540, 1190, 30, (1, 1, 1, .8 * c))
    text(ctx, "THE LANE DECIDED — NOT THE MACHINE", 540, 1280, 54, (1, .76, .2, c), True, 2)
    text(ctx, "thanks to the Facebook comment that asked for this", 540, 1350, 32, (1, 1, 1, .7 * c))
    text(ctx, "FOLLOW @CRUSH.MULTIPLY", 540, 1500, 58, (1, .76, .2, c), True, 3)
    text(ctx, "a new physics experiment every few hours", 540, 1565, 34, (1, 1, 1, .75 * c))
    vid.push()
vid.close(); mux(D + "/card_v.mp4", D + "/card.wav", D + "/card.mp4", CD)
ins = []; fl = []
for i in range(5):
    ins += ["-i", f"{D}/run{i}.mp4"]
    sp, tr = (SPEED, 0) if i == 0 else (SPEED2, TRIM)
    fl.append(f"[{i}:v]trim=start={tr},setpts=(PTS-STARTPTS)/{sp},fps=30[v{i}];[{i}:a]atrim=start={tr},asetpts=PTS-STARTPTS,atempo={sp}[a{i}]")
ins += ["-i", D + "/card.mp4"]; fl.append("[5:v]fps=30[v5];[5:a]anull[a5]")
cat = "".join(f"[v{i}][a{i}]" for i in range(6)) + "concat=n=6:v=1:a=1[v][a]"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *ins, "-filter_complex", ";".join(fl) + ";" + cat, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k", OUT], check=True)
print("ok", OUT)
