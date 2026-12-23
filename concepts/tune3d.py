# exp_tune — NAME THE TUNE (3D): a red marble hops down a staircase of glossy xylophone bars; every bar = the next
# note of a PUBLIC-DOMAIN melody. This is an ANIMATION set to the melody (keyframed parabolic hops, g = 9.8),
# not a physics test — the captions say so. Bar colour = pitch (same note = same colour), bar length = pitch.
# usage: TUNE=jingle python3 tune3d.py OUTDIR   (env RX RY SAMPLES F0 F1 STEP)
import bpy, math, sys, os, json, colorsys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/tune/'
os.makedirs(OUT, exist_ok=True)
RX, RY = int(os.environ.get('RX', 396)), int(os.environ.get('RY', 704))
SAMPLES = int(os.environ.get('SAMPLES', 8)); FPS = 24
Q = float(os.environ.get('Q', 0.3))   # seconds per quarter note
# melodies: (note name, quarters). Jingle Bells chorus — James Lord Pierpont, 1857 (public domain)
TUNES = {
 'jingle': [('E4',1),('E4',1),('E4',2),('E4',1),('E4',1),('E4',2),('E4',1),('G4',1),('C4',1.5),('D4',.5),('E4',4),
            ('F4',1),('F4',1),('F4',1.5),('F4',.5),('F4',1),('E4',1),('E4',1),('E4',.5),('E4',.5),
            ('E4',1),('D4',1),('D4',1),('E4',1),('D4',2),('G4',2)],
 # We Wish You a Merry Christmas — traditional English carol (public domain), first verse line
 'wewish': [('D4',1),('G4',1),('G4',.5),('A4',.5),('G4',.5),('F#4',.5),('E4',1),('E4',1),
            ('E4',1),('A4',1),('A4',.5),('B4',.5),('A4',.5),('G4',.5),('F#4',1),('D4',1),
            ('D4',1),('B4',1),('B4',.5),('C5',.5),('B4',.5),('A4',.5),('G4',1),('E4',1),
            ('D4',.5),('D4',.5),('E4',1),('A4',1),('F#4',1),('G4',2)],
 # Silent Night — Franz Xaver Gruber, 1818 (public domain), first verse (6/8, eighth = 0.5)
 'silent': [('G4',1.5),('A4',.5),('G4',1),('E4',3),('G4',1.5),('A4',.5),('G4',1),('E4',3),
            ('D5',2),('D5',1),('B4',3),('C5',2),('C5',1),('G4',3),
            ('A4',2),('A4',1),('C5',1.5),('B4',.5),('A4',1),('G4',1.5),('A4',.5),('G4',1),('E4',3)],
'deck': [ ('C5',1.5),('A#4',.5),('A4',1),('G4',1),('F4',1),('G4',1),('A4',1),('F4',1),('G4',.5),('A4',.5),('A#4',.5),('G4',.5),('A4',1.5),('G4',.5),('F4',1),('E4',1),('F4',2),
           ('C5',1.5),('A#4',.5),('A4',1),('G4',1),('F4',1),('G4',1),('A4',1),('F4',1),('G4',.5),('A4',.5),('A#4',.5),('G4',.5),('A4',1.5),('G4',.5),('F4',1),('E4',1),('F4',2),],
 # O Christmas Tree (O Tannenbaum) — traditional German folk melody (public domain), opening + middle section
 'tree': [('D4',1),('G4',.75),('G4',.25),('G4',1.5),('A4',.5),('B4',.75),('B4',.25),('B4',1.5),
          ('B4',.5),('A4',.5),('B4',.5),('C5',1),('F#4',1),('A4',1),('G4',2),
          ('D5',.5),('D5',.5),('B4',.5),('E5',1.5),('D5',.5),('D5',.5),('C5',.5),('C5',1.5),
          ('C5',.5),('C5',.5),('A4',.5),('D5',1.5),('C5',.5),('C5',.5),('B4',.5),('B4',1.5)],
 # Twinkle Twinkle Little Star — French melody 'Ah! vous dirai-je, maman' (1761, public domain), four phrases
 'twinkle': [('C4',1),('C4',1),('G4',1),('G4',1),('A4',1),('A4',1),('G4',2),('F4',1),('F4',1),('E4',1),('E4',1),('D4',1),('D4',1),('C4',2),
             ('G4',1),('G4',1),('F4',1),('F4',1),('E4',1),('E4',1),('D4',2),('G4',1),('G4',1),('F4',1),('F4',1),('E4',1),('E4',1),('D4',2)],
 # Joy to the World — music attributed to G. F. Handel, arranged by Lowell Mason, 1839 (public domain), first three lines
 'joy': [('D5',1),('C#5',.75),('B4',.25),('A4',1.5),('G4',.5),('F#4',1),('E4',1),('D4',1.5),
         ('A4',.5),('B4',1.5),('B4',.5),('C#5',1.5),('C#5',.5),('D5',2.5),
         ('D5',.5),('D5',.5),('C#5',.5),('B4',.5),('A4',.5),('A4',.75),('G4',.25),('F#4',1)],
 # Ode to Joy — Ludwig van Beethoven, Symphony No. 9 (1824, public domain), main theme, two phrases (in D)
 # Für Elise — Ludwig van Beethoven, Bagatelle WoO 59 (1810, public domain), opening theme (eighth = .5)
 'elise': [('E5',.5),('D#5',.5),('E5',.5),('D#5',.5),('E5',.5),('B4',.5),('D5',.5),('C5',.5),('A4',1.5),
           ('C4',.5),('E4',.5),('A4',.5),('B4',1.5),('E4',.5),('G#4',.5),('B4',.5),('C5',1.5),
           ('E4',.5),('E5',.5),('D#5',.5),('E5',.5),('D#5',.5),('E5',.5),('B4',.5),('D5',.5),('C5',.5),('A4',1.5),
           ('C4',.5),('E4',.5),('A4',.5),('B4',1.5),('E4',.5),('C5',.5),('B4',.5),('A4',2)],
 # exp_vote #1 (D86): three carols, opening phrase each
 # Hark! The Herald Angels Sing — Felix Mendelssohn, 1840 (adapted by W. H. Cummings, 1855), public domain
 'hark': [('D4',1),('G4',1),('G4',1.5),('F#4',.5),('G4',1),('B4',1),('B4',1),('A4',1),
          ('D5',1),('D5',1),('D5',1.5),('C5',.5),('B4',1),('A4',1),('B4',2)],
 # O Come, All Ye Faithful (Adeste Fideles) — attributed to John Francis Wade, c. 1751, public domain
 'faithful': [('G4',1),('G4',2),('D4',1),('G4',1),('A4',2),('D4',2),('B4',1),('A4',1),('B4',1),('C5',1),('B4',2),('A4',2)],
 # God Rest Ye Merry, Gentlemen — traditional English carol (18th century), public domain
 'godrest': [('E4',1),('E4',1),('B4',1),('B4',1),('A4',1),('G4',1),('F#4',1),('E4',1),('D4',1),('E4',1),('F#4',1),('G4',1),('A4',1),('B4',2)],
 # exp_vote #2: three classical themes (all public domain)
 # In the Hall of the Mountain King — Edvard Grieg, Peer Gynt, 1875 (theme, transposed to A minor)
 'mountain': [('A4',.5),('B4',.5),('C5',.5),('D5',.5),('E5',.5),('C5',.5),('E5',1),('D#5',.5),('B4',.5),('D#5',1),
              ('D5',.5),('A#4',.5),('D5',1),('A4',.5),('B4',.5),('C5',.5),('D5',.5),('E5',.5),('C5',.5),('E5',.5),('A5',.5),('G5',2)],
 # Eine kleine Nachtmusik — W. A. Mozart, K. 525, 1787, opening theme
 'nacht': [('G4',1),('D4',.5),('G4',1),('D4',.5),('G4',.5),('D4',.5),('G4',.5),('B4',.5),('D5',2),
           ('C5',1),('A4',.5),('C5',1),('A4',.5),('C5',.5),('A4',.5),('F#4',.5),('A4',.5),('D4',2)],
 # Galop infernal ('Can-can') — Jacques Offenbach, Orpheus in the Underworld, 1858, opening phrase
 'cancan': [('C4',1),('D4',.5),('F4',.5),('E4',.5),('D4',.5),('G4',1),('G4',1),('G4',.5),('A4',.5),('E4',.5),('F4',.5),
            ('D4',1),('D4',1),('D4',.5),('F4',.5),('E4',.5),('D4',.5),('C4',.5),('C5',.5),('B4',.5),('A4',.5),('G4',.5),('F4',.5),('E4',.5),('D4',.5),('C4',2)],
 # Greensleeves — traditional English tune (16th century, public domain), first two phrases (3/4)
 'green': [('A4',1),('C5',2),('D5',1),('E5',1.5),('F5',.5),('E5',1),('D5',2),('B4',1),('G4',1.5),('A4',.5),('B4',1),('C5',2),('A4',1),
           ('A4',1.5),('G#4',.5),('A4',1),('B4',2),('G#4',1),('E4',2),
           ('A4',1),('C5',2),('D5',1),('E5',1.5),('F5',.5),('E5',1),('D5',2),('B4',1),('G4',1.5),('A4',.5),('B4',1),('C5',1.5),('B4',.5),('A4',1),
           ('G#4',1.5),('F#4',.5),('G#4',1),('A4',3)],
 # exp_vote #3: three more public-domain melodies
 # Spring (La primavera), Allegro opening — Antonio Vivaldi, The Four Seasons, 1725 (in E, low octave)
 'spring': [('E4',.5),('G#4',.5),('G#4',.5),('G#4',.5),('F#4',.25),('E4',.25),('B4',1.5),('B4',.25),('A4',.25),
            ('G#4',.5),('G#4',.5),('G#4',.5),('F#4',.25),('E4',.25),('B4',1.5),('B4',.25),('A4',.25),
            ('G#4',.5),('A4',.5),('B4',.5),('A4',.5),('G#4',1),('F#4',2)],
 # Minuet in G — Christian Petzold (long credited to J. S. Bach), c. 1725, first eight bars (3/4)
 'minuet': [('D5',1),('G4',.5),('A4',.5),('B4',.5),('C5',.5),('D5',1),('G4',1),('G4',1),
            ('E5',1),('C5',.5),('D5',.5),('E5',.5),('F#5',.5),('G5',1),('G4',1),('G4',1),
            ('C5',1),('D5',.5),('C5',.5),('B4',.5),('A4',.5),('B4',1),('C5',.5),('B4',.5),('A4',.5),('G4',.5),
            ('F#4',1),('G4',.5),('A4',.5),('B4',.5),('G4',.5),('A4',3)],
 # Lullaby (Wiegenlied, Op. 49 No. 4) — Johannes Brahms, 1868, first two lines (in C)
 'brahms': [('E4',.5),('E4',.5),('G4',2),('E4',.5),('E4',.5),('G4',2),('E4',.5),('G4',.5),('C5',1),('B4',1.5),('A4',.5),('A4',1),('G4',1),
            ('D4',.5),('E4',.5),('F4',1),('D4',1),('D4',.5),('E4',.5),('F4',2),('D4',.5),('F4',.5),('B4',.5),('A4',.5),('G4',1),('B4',1),('C5',2)],
 'ode': [('F#4',1),('F#4',1),('G4',1),('A4',1),('A4',1),('G4',1),('F#4',1),('E4',1),('D4',1),('D4',1),('E4',1),('F#4',1),('F#4',1.5),('E4',.5),('E4',2),
         ('F#4',1),('F#4',1),('G4',1),('A4',1),('A4',1),('G4',1),('F#4',1),('E4',1),('D4',1),('D4',1),('E4',1),('F#4',1),('E4',1.5),('D4',.5),('D4',2)],
 # exp_vote #4: Christmas Eve trio (all public domain)
 # Good King Wenceslas — melody 'Tempus adest floridum' from Piae Cantiones (1582), words J. M. Neale 1853; first line
 'wenceslas': [('G4',1),('G4',1),('G4',1),('A4',1),('G4',1),('G4',1),('D4',2),('E4',1),('D4',1),('E4',1),('F#4',1),('G4',2),('G4',2)],
 # Silent Night — Gruber 1818, first two lines only
 'silent1': [('G4',1.5),('A4',.5),('G4',1),('E4',3),('G4',1.5),('A4',.5),('G4',1),('E4',3),('D5',2),('D5',1),('B4',3),('C5',2),('C5',1),('G4',3)],
 # Deck the Halls — Welsh traditional melody (16th c.), first line only
 'deck1': [('C5',1.5),('A#4',.5),('A4',1),('G4',1),('F4',1),('G4',1),('A4',1),('F4',1),('G4',.5),('A4',.5),('A#4',.5),('G4',.5),('A4',1.5),('G4',.5),('F4',1),('E4',1),('F4',2)],
}
TUNE = os.environ.get('TUNE', 'jingle'); MEL = TUNES[TUNE]
SEMI = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def midi(n): return 12 * (int(n[-1]) + 1) + SEMI[n[0]] + (1 if '#' in n else 0)
LEAD = 0.35   # marble already falling onto bar 1 at frame 0
times = []; t = LEAD
for n, q in MEL: times.append(t); t += q * Q
END_T = t + 0.5
json.dump(dict(times=times, notes=[midi(n) for n, _ in MEL], names=[n for n, _ in MEL], end=END_T, lead=LEAD),
          open(OUT + 'tune.json', 'w'))
NF = int(END_T * FPS) + 1

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.view_settings.view_transform = 'Standard'
sc.view_settings.exposure = 0.1
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, NF
sc.render.image_settings.file_format = 'PNG'

def mat(name, col, rough=.5, metal=0.0, coat=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    try: b.inputs['Coat Weight'].default_value = coat
    except Exception: pass
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = .35
    return m

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
grad = nt.nodes.new('ShaderNodeTexGradient'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
ramp = nt.nodes.new('ShaderNodeValToRGB')
BG0 = tuple(float(v) for v in os.environ.get('BG0', '.05,.03,.14').split(',')); BG1 = tuple(float(v) for v in os.environ.get('BG1', '.30,.10,.45').split(','))
ramp.color_ramp.elements[0].color = (*BG0, 1); ramp.color_ramp.elements[1].color = (*BG1, 1)
mp.inputs['Rotation'].default_value = (0, math.radians(90), 0)
nt.links.new(tc.outputs['Window'], mp.inputs[0]); nt.links.new(mp.outputs[0], grad.inputs[0])
nt.links.new(grad.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(-25)))
bpy.context.object.data.energy = 3.0; bpy.context.object.data.angle = math.radians(4)
bpy.ops.object.light_add(type='AREA', location=(0, -4, 6)); al = bpy.context.object; al.data.energy = 400; al.data.size = 6

notes = [midi(n) for n, _ in MEL]; lo, hi = min(notes), max(notes)
pm = {}
for k in sorted(set(notes)):
    hue = (k - lo) / max(1, hi - lo) * .78
    pm[k] = colorsys.hsv_to_rgb(hue, .85, .95)
wood = mat('wood', (.30, .15, .06), .5); red = mat('marble', (.9, .03, .02), .06, 0, 1)
floor = mat('floor', (.05, .04, .08), .35)

# bar positions: staircase along +x going down; spacing grows with the hop time
G = 9.8; MR = .17; BT = .09; BW = .32
xs, zs = [0.0], [0.0]
for i in range(1, len(MEL)):
    T = MEL[i - 1][1] * Q
    xs.append(xs[-1] + .45 + .55 * T); zs.append(zs[-1] - .22)
bars = []
for i, (n, q) in enumerate(MEL):
    k = notes[i]; L = .95 - (k - lo) / max(1, hi - lo) * .35
    m = mat('b%d' % i, pm[k], .18, .6, .6, emit=True)
    bpy.ops.mesh.primitive_cube_add(location=(xs[i], 0, zs[i]))
    o = bpy.context.object; o.scale = (BW / 2, L / 2, BT / 2)
    bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = .025; o.modifiers[-1].segments = 3
    o.data.materials.append(m)
    # two little wooden rails under each bar
    for yy in (-L * .32, L * .32):
        bpy.ops.mesh.primitive_cube_add(location=(xs[i], yy, zs[i] - BT / 2 - .05), scale=(BW * .55, .035, .05))
        bpy.context.object.data.materials.append(wood)
    bars.append((o, m))
# floor far below

# marble path: hop i lands on bar i at times[i]; before bar 0 it falls in from above-left
def pos_at(tt):
    if tt <= times[0]:
        T = times[0]; dt = times[0] - tt
        return (xs[0] - .5 * dt / T * 1.0, zs[0] + BT / 2 + MR + .5 * G * dt * dt + .2 * dt)
    for i in range(len(MEL)):
        t0 = times[i]; t1 = times[i + 1] if i + 1 < len(MEL) else None
        if t1 is None or tt < t1:
            if t1 is None:   # last note: hop off forward and drop out of shot
                dt = tt - t0; return (xs[i] + 1.2 * dt, zs[i] + BT / 2 + MR + 3.2 * dt - .5 * G * dt * dt)
            T = t1 - t0; dt = tt - t0
            dz = zs[i + 1] - zs[i]; vz = (dz + .5 * G * T * T) / T
            return (xs[i] + (xs[i + 1] - xs[i]) * dt / T, zs[i] + BT / 2 + MR + vz * dt - .5 * G * dt * dt)
bpy.ops.mesh.primitive_uv_sphere_add(radius=MR, segments=48, ring_count=24); mb = bpy.context.object
bpy.ops.object.shade_smooth(); mb.data.materials.append(red)
for f in range(1, NF + 1):
    tt = (f - 1) / FPS; x, z = pos_at(tt)
    mb.location = (x, 0, z); mb.keyframe_insert('location', frame=f)
    mb.rotation_euler = (0, tt * 9, 0); mb.keyframe_insert('rotation_euler', frame=f)
    # squash on contact frames
    near = min(abs(tt - ti) for ti in times)
    s = 1 - .22 * max(0, 1 - near * FPS / 1.5)
    mb.scale = (1 + (1 - s) * .6, 1 + (1 - s) * .6, s); mb.keyframe_insert('scale', frame=f)
# bar hit: dip + glow
for i, (o, m) in enumerate(bars):
    fh = times[i] * FPS + 1; em = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for df, dz, e in ((-1, 0, .35), (0, -.07, 7), (2, .02, 3.5), (5, 0, 1.2), (12, 0, .35)):
        f = int(round(fh + df))
        o.location.z = zs[i] + dz; o.keyframe_insert('location', index=2, frame=f)
        em.default_value = e; em.keyframe_insert('default_value', frame=f)

# camera: follows the smoothed marble from front-left, slight downward look
bpy.ops.object.empty_add(); tgt = bpy.context.object
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 30
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
P = [pos_at((f - 1) / FPS) for f in range(1, NF + 1)]
for f in range(1, NF + 1):
    a = [P[j] for j in range(max(0, f - 1 - 10), min(NF, f - 1 + 11))]
    mx = sum(p[0] for p in a) / len(a); mz = sum(min(p[1], zs[min(len(zs) - 1, i0)] + 1.2) for i0, p in enumerate(a)) / len(a)
    bz = sum(p[1] for p in a) / len(a)
    tgt.location = (mx + .3, 0, bz - .2); tgt.keyframe_insert('location', frame=f)
    cam.location = (mx - .5, -2.5, bz + 1.25); cam.keyframe_insert('location', frame=f)

# LOOK=pro: a real place instead of floating bars on a flat purple background — plaster wall, wooden brackets,
# warm fairy lights out of focus, soft studio lights that follow the shot, depth of field, motion blur, AgX tone.
if os.environ.get('LOOK') == 'pro':
    import random as _r; R = _r.Random(5)
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure = .25
    sc.cycles.max_bounces = 6; sc.cycles.use_adaptive_sampling = True
    sc.cycles.sample_clamp_indirect = 4
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .4
    for l in list(nt.links): nt.links.remove(l)
    bg.inputs[0].default_value = (.10, .13, .22, 1); bg.inputs[1].default_value = .5
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o)
    def area(loc, e, size, col):
        bpy.ops.object.light_add(type='AREA', location=loc); a = bpy.context.object
        a.data.energy = e; a.data.size = size; a.data.color = col; a.parent = tgt
        c2 = a.constraints.new('TRACK_TO'); c2.target = tgt; c2.track_axis = 'TRACK_NEGATIVE_Z'; c2.up_axis = 'UP_Y'
    area((-2.2, -1.6, 2.6), 130, 1.2, (1, .86, .68)); area((2.6, -1.2, 1.2), 45, 1.6, (.62, .78, 1))
    WY = 1.15
    wall = mat('wall', tuple(float(v) for v in os.environ.get('WALL', '.045,.10,.115').split(',')), .8); wn = wall.node_tree
    nz = wn.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; nz.inputs['Detail'].default_value = 8
    bp = wn.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .05
    tcw = wn.nodes.new('ShaderNodeTexCoord'); wn.links.new(tcw.outputs['Object'], nz.inputs['Vector'])
    wn.links.new(nz.outputs[0], bp.inputs['Height']); wn.links.new(bp.outputs[0], wn.nodes['Principled BSDF'].inputs['Normal'])
    bpy.ops.mesh.primitive_cube_add(location=(xs[-1] / 2, WY + .1, zs[-1] / 2)); o = bpy.context.object
    o.scale = (xs[-1], .1, 12); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(wall)
    # wood grain
    wd = wood.node_tree; wv = wd.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 6; wv.inputs['Detail'].default_value = 6
    mpw = wd.nodes.new('ShaderNodeMapping'); mpw.inputs['Scale'].default_value = (9, .8, 9); tcx = wd.nodes.new('ShaderNodeTexCoord')
    rw = wd.nodes.new('ShaderNodeValToRGB'); rw.color_ramp.elements[0].position = .35; rw.color_ramp.elements[1].position = .65
    rw.color_ramp.elements[0].color = (.16, .065, .02, 1); rw.color_ramp.elements[1].color = (.42, .21, .08, 1)
    wd.links.new(tcx.outputs['Object'], mpw.inputs[0]); wd.links.new(mpw.outputs[0], wv.inputs['Vector'])
    wd.links.new(wv.outputs[0], rw.inputs[0]); wd.links.new(rw.outputs[0], wd.nodes['Principled BSDF'].inputs['Base Color'])
    for i in range(len(xs)):   # every bar sits on a wooden bracket fixed to the wall
        bpy.ops.mesh.primitive_cube_add(location=(xs[i], (WY - .42) / 2, zs[i] - .20)); o = bpy.context.object
        o.scale = (.05, (WY + .42) / 2, .055); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = .012; o.modifiers[-1].segments = 3
        o.data.materials.append(wood)
    for _, m in bars:   # painted-metal bars, no constant self-glow (glow only when hit)
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .24; b.inputs['Metallic'].default_value = .35
        ac = m.node_tree.animation_data.action
        fcs = [fc for la in ac.layers for st in la.strips for cb in st.channelbags for fc in cb.fcurves] if hasattr(ac, 'layers') else ac.fcurves
        for fc in fcs:
            for kp in fc.keyframe_points: kp.co[1] = max(0, (kp.co[1] - .35) * .22)
            fc.update()
    lm = []
    for cc in ((1, .62, .22), (1, .30, .16), (1, .80, .45)):
        q_ = mat('fl', cc); b = q_.node_tree.nodes['Principled BSDF']
        b.inputs['Emission Color'].default_value = (*cc, 1); b.inputs['Emission Strength'].default_value = 22; lm.append(q_)
    slope = zs[-1] / xs[-1]
    for row in ((1.5, .55, -1.0, -2.0) if os.environ.get('FAIRY', '1') == '1' else ()):   # fairy-light strings following the staircase on the wall
        x = -3.0
        while x < xs[-1] + 4:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.028, segments=12, ring_count=8,
                location=(x, WY - .06, slope * x + row + .16 * math.sin(x * 2.1 + row * 3)))
            bpy.context.object.data.materials.append(lm[R.randrange(3)]); x += .34
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = mb; cam.data.dof.aperture_fstop = .9
    red.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*(float(v) for v in os.environ.get('MCOL', '.75,.012,.012').split(',')), 1)
    if os.environ.get('MMETAL'): red.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = float(os.environ['MMETAL'])

F0 = int(os.environ.get('F0', 1)); F1 = int(os.environ.get('F1', NF)); STEP = int(os.environ.get('STEP', 1))
for f in range(F0, F1 + 1, STEP):
    sc.frame_set(f); sc.render.filepath = OUT + 'f%04d.png' % f
    bpy.ops.render.render(write_still=True)
print('rendered NF', NF)
