"""D42 flash-forward opener (council 2026-12-03): prepend a real 0.8 s clip of THIS run's own dense end (t≈28.6 s,
before the 0:00 explosion) labelled 'IN 30 SECONDS:' and then cut to the single starting shape. Real footage of the same
simulation — nothing staged. Usage: python3 preview.py in.mp4 out.mp4 [t0=28.6] [dur=0.8]"""
import subprocess, sys
src, out = sys.argv[1], sys.argv[2]
t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 28.6
d = float(sys.argv[4]) if len(sys.argv) > 4 else 0.8
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
lab = (f"drawbox=x=0:y=300:w=iw:h=150:color=black@0.55:t=fill,"
       f"drawtext=fontfile={FONT}:text='IN 30 SECONDS\\:':fontcolor=0xFFB83F:fontsize=92:x=(w-tw)/2:y=322")
fc = (f"[0:v]trim=start={t0}:duration={d},setpts=PTS-STARTPTS,{lab}[pv];"
      f"[0:a]atrim=start={t0}:duration={d},asetpts=PTS-STARTPTS,afade=t=out:st={d-0.12}:d=0.12[pa];"
      f"[0:v]setpts=PTS-STARTPTS[mv];[0:a]asetpts=PTS-STARTPTS[ma];"
      f"[pv][pa][mv][ma]concat=n=2:v=1:a=1[v][a0];[a0]aresample=176400,alimiter=limit=0.76:level=false,aresample=44100[a]")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", out], check=True)
