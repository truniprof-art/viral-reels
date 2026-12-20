# exp_hero #1 v2 (15:47, judge call 2/2): same physics as hero3d.py, but the truck DRIVES at 40 km/h toward the camera
# (tracking camera, road dashes + roadside posts passing, crates blowing across in the foreground). Driving speed is NOT
# added to the crosswind force (simplification, same fixed numbers as #1; said honestly in log.md).
# exp_hero #1 (D79/D81): TRUCK V1 vs RISING WIND — 3D, Blender bpy, Cycles CPU (house look, skills/blender-3d-look.md).
# ONE hero object, close-up. Wind steps up every 1.5 s. All numbers FIXED BEFORE THE ONE PLAIN RUN:
#   truck V1: empty box truck, 3000 kg, centre of mass 1.9 m high, track (wheel contact) 2.4 m wide, side area 25 m2.
#   wind speeds (km/h) per 1.5 s step: 50,70,90,100,110,120,130,140,150,160.
#   side force on the truck F = 0.5 * 1.225 * v^2 * Cd(1.0) * A(25 m2), integrated in this script (see physics block).
#   suspension roll stiffness 5.38e5 N*m/rad, damping ratio 0.15. Rule: TIPPED = upwind wheels lift and it reaches the road.
#   loose crates upwind (beside the cab, not touching the truck) have masses chosen so each slides at one step (pure action;
#   they get the same field force, so their size is decoration only — said honestly in log.md).
# usage: python3 hero3d.py MODE OUTDIR   MODE = sim | still | render
import bpy, math, sys, os, json
MODE = sys.argv[1] if len(sys.argv) > 1 else 'sim'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/h3d/'
os.makedirs(OUT, exist_ok=True)
RX, RY = int(os.environ.get('RX', 432)), int(os.environ.get('RY', 768))
SAMPLES = int(os.environ.get('SAMPLES', 8))
FPS = 24; STEP = 36
SPEEDS = [50, 70, 90, 100, 110, 120, 130, 140, 150, 160]
SIMF = STEP * len(SPEEDS) + 24
TM, HCM, AREA = 3000.0, 1.9, 25.0
def force(kmh): v = kmh / 3.6; return 0.5 * 1.225 * v * v * 1.0 * AREA

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = -0.6
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, SIMF
sc.render.image_settings.file_format = 'PNG'
sc.cycles.max_bounces = 4
def mat(name, col, rough=.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; return m
red = mat('red', (.75, .06, .04), .35)
white = mat('white', (.92, .92, .9), .45)
glass = mat('glass', (.03, .04, .06), .08, .6)
tyre = mat('tyre', (.02, .02, .02), .8)
rim = mat('rim', (.7, .7, .72), .3, 1)
chrome = mat('chrome', (.8, .8, .82), .15, 1)
yel = mat('yel', (.95, .65, .05), .45)
asph = mat('asph', (.09, .09, .1), .9)
line = mat('line', (.9, .9, .85), .6)
wood = [mat('w%d' % i, c, .75) for i, c in enumerate([(.55, .35, .15), (.45, .28, .12), (.62, .42, .2)])]

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(25); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0])
nt.nodes['Background'].inputs[1].default_value = .35
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(-35)))
bpy.context.object.data.energy = 3.5; bpy.context.object.data.angle = math.radians(3)

DRIVE = 40 / 3.6
def tx(fr): return DRIVE * (fr - 1) / FPS
bpy.ops.mesh.primitive_plane_add(size=1, location=(110, 0, 0)); g = bpy.context.object; g.scale = (320, 120, 1); g.data.materials.append(asph)
grass = mat('grass', (.18, .3, .08), .9)
for yy in (-34.5, 34.5):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(110, yy, .003)); o = bpy.context.object; o.scale = (320, 55, 1); o.data.materials.append(grass)
for i in range(-4, 70):   # dashed lane lines + edge lines + roadside posts along the road (X), visual only
    bpy.ops.mesh.primitive_plane_add(size=1, location=(i * 4.0, -3.0, .005)); l = bpy.context.object
    l.scale = (1.6, .12, 1); l.data.materials.append(line)
    if i % 3 == 0:
        for yy in (-6.8, 6.8):
            bpy.ops.mesh.primitive_cylinder_add(radius=.07, depth=1.2, location=(i * 4.0, yy, .6)); o = bpy.context.object; o.data.materials.append(white)
            bpy.ops.mesh.primitive_cylinder_add(radius=.075, depth=.18, location=(i * 4.0, yy, 1.05)); o = bpy.context.object; o.data.materials.append(red)
for yy in (-6.0, 6.0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(110, yy, .005)); l = bpy.context.object; l.scale = (320, .15, 1); l.data.materials.append(line)

# ---- truck V1 (parts joined into one rigid body, convex hull) ----
parts = []
def box(loc, sc_, m, bevel=.04):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.scale = sc_
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(m)
    if bevel:
        bpy.ops.object.modifier_add(type='BEVEL'); o.modifiers[-1].width = bevel; o.modifiers[-1].segments = 2
        bpy.ops.object.modifier_apply(modifier=o.modifiers[-1].name)
    parts.append(o); return o
box((-0.75, 0, 2.4), (2.75, 1.25, 1.5), white, .06)          # cargo box x -3.5..2.0, z 0.9..3.9
box((-0.2, 0, .75), (3.3, .9, .18), mat('chassis', (.1, .1, .1), .6))
box((2.85, 0, 1.75), (.65, 1.2, 1.15), red, .1)              # cab x 2.2..3.5, z .6..2.9
box((3.47, 0, 2.15), (.05, 1.05, .45), glass, .02)           # windscreen
box((2.85, -1.21, 2.25), (.4, .02, .3), glass, 0)            # side windows
box((2.85, 1.21, 2.25), (.4, .02, .3), glass, 0)
box((3.55, 0, .9), (.08, 1.15, .15), chrome, .03)            # bumper
box((-0.75, -1.26, 3.6), (2.75, .015, .12), red, 0)          # red stripes on the box
box((-0.75, 1.26, 3.6), (2.75, .015, .12), red, 0)
for x in (2.7, -1.6, -2.7):
    for y in (-1.05, 1.05):
        bpy.ops.mesh.primitive_cylinder_add(radius=.5, depth=.3, location=(x, y, .5), rotation=(math.pi / 2, 0, 0), vertices=32)
        o = bpy.context.object; o.data.materials.append(tyre); bpy.ops.object.shade_smooth(); parts.append(o)
        bpy.ops.mesh.primitive_cylinder_add(radius=.28, depth=.32, location=(x, y, .5), rotation=(math.pi / 2, 0, 0), vertices=24)
        o = bpy.context.object; o.data.materials.append(rim); parts.append(o)
# big 'V1' painted on the upwind (camera) side of the box
bpy.ops.object.text_add(location=(-0.75, -1.27, 2.35), rotation=(math.pi / 2, 0, 0))
t = bpy.context.object; t.data.body = os.environ.get('VER', 'V1'); t.data.size = 2.3; t.data.extrude = .01
t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'
try: t.data.font = bpy.data.fonts.load('/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf')
except Exception: pass
t.data.materials.append(red)
bpy.ops.object.convert(target='MESH'); parts.append(t)
bpy.ops.object.select_all(action='DESELECT')
for p in parts: p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join(); truck = bpy.context.object
sc.cursor.location = (0.0, 0.0, HCM)
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
# ---- loose crates beside the cab (not in line with the truck) ----
crates = []
MU = .6 * .95
CX = []
for i, kmh in enumerate(SPEEDS[2:9]):
    m = force(kmh) / (MU * 9.81) * .85
    s = .45 + .05 * i
    x = tx((i + 2) * STEP + 1) + 11.0; y = -4.0 - .3 * (i % 2); CX.append(x)
    bpy.ops.mesh.primitive_cube_add(location=(x, y, s)); c = bpy.context.object; c.scale = (s, s, s)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    c.data.materials.append(wood[i % 3]); bpy.ops.object.modifier_add(type='BEVEL'); c.modifiers[-1].width = .03
    crates.append((c, kmh, round(m)))

# ---- physics: own fixed-step integrator (Blender force fields do not act on rigid bodies in headless bpy — tested 12-20) ----
# Phase A: body leans on its suspension about a roll centre 0.5 m up: I_a*phi'' = F*h' + m*g*h'*sin(phi) - K*phi - C*phi'
# Lift: upwind wheels leave the road when F*HCM > m*g*(W2 - h'*sin(phi)).
# Phase B: whole truck rotates about the downwind wheel edge: I_p*th'' = F*r*cos(b0-th) - m*g*r*sin(b0-th); lands at 88 deg.
# Wind force per step is constant (simplification: side area not reduced as it leans). All constants fixed before the run.
import mathutils
G = 9.81; W2 = 1.2; HR = 0.5; HP = HCM - HR
K = 5.38e5; IA = TM * (1.79 + HP * HP); C = 2 * 0.15 * math.sqrt(K * IA)
DT = 1 / 2400.0; SUB = 100
def F_at(fr): return force(SPEEDS[min((fr - 1) // STEP, len(SPEEDS) - 1)])
phase, phi, dphi, th, dth, phi0, landed = 'A', 0.0, 0.0, 0.0, 0.0, 0.0, None
events = []; frames = []
for fr in range(1, SIMF + 1):
    Fw = F_at(fr)
    for _ in range(SUB):
        if phase == 'A':
            dd = (Fw * HP + TM * G * HP * math.sin(phi) - K * phi - C * dphi) / IA
            dphi += dd * DT; phi += dphi * DT
            if Fw * HCM > TM * G * (W2 - HP * math.sin(phi)):
                phase = 'B'; phi0 = phi; th = 0.0; dth = max(dphi, 0.0)
                d0 = HP * math.sin(phi0); R = math.hypot(W2 - d0, HCM); B0 = math.atan2(W2 - d0, HCM)
                IP = TM * (1.79 + R * R); events.append(('lift', fr))
        elif phase == 'B':
            dd = (Fw * R * math.cos(B0 - th) - TM * G * R * math.sin(B0 - th)) / IP
            dth += dd * DT; th += dth * DT
            if th < 0:
                phase = 'A'; phi = phi0; dphi = 0.0; th = 0.0; events.append(('drop', fr))
            elif th + phi0 > math.radians(88):
                th = math.radians(88) - phi0; dth = -0.15 * dth; events.append(('land', fr)) if landed is None else None
                landed = landed or fr
                if abs(dth) < .05: phase = 'D'
    frames.append((fr, phase, phi if phase == 'A' else phi0, th if phase != 'A' else 0.0))
# crates: slide when wind force beats friction (mu .57), then a = (F - mu*m*g)/m; spin is decoration
cstate = [[0.0, 0.0, False] for _ in crates]; cy = []
for fr in range(1, SIMF + 1):
    Fw = F_at(fr); row = []
    for i, (c, kmh, m) in enumerate(crates):
        s = cstate[i]
        for _ in range(SUB):
            if s[2] or Fw > MU * m * G:
                if not s[2]: s[2] = True; events.append(('crate%d' % i, fr))
                s[1] += (Fw - MU * m * G) / m * DT; s[0] += s[1] * DT
        row.append(s[0])
    cy.append(row)
def pose_truck(ph, t):
    Cc = mathutils.Vector((0, 0, HR)); P = mathutils.Vector((0, W2, 0)); O = mathutils.Vector((0, 0, HCM))
    def rot(v, c, a):
        d = v - c; ca, sa = math.cos(-a), math.sin(-a)
        return c + mathutils.Vector((d.x, d.y * ca - d.z * sa, d.y * sa + d.z * ca))
    O1 = rot(O, Cc, ph); O2 = rot(O1, P, t); return O2, -(ph + t)
for (fr, ph_, phi_, th_) in frames:
    loc, ang = pose_truck(phi_, th_)
    loc = loc + mathutils.Vector((tx(fr), 0, 0)); truck.location = loc; truck.rotation_euler = (ang, 0, 0)
    truck.keyframe_insert('location', frame=fr); truck.keyframe_insert('rotation_euler', frame=fr)
for k, (fr, row) in enumerate(zip(range(1, SIMF + 1), cy)):
    for i, (c, kmh, m) in enumerate(crates):
        s0 = .45 + .05 * i; y = row[i]
        c.location = (CX[i], -4.0 - .3 * (i % 2) + y, s0 + .25 * abs(math.sin(y / s0)))
        c.rotation_euler = (y / (1.3 * s0), 0, 0)
        c.keyframe_insert('location', frame=fr); c.keyframe_insert('rotation_euler', frame=fr)
json.dump({'frames': [(f, p, round(math.degrees(a + b), 2)) for f, p, a, b in frames], 'events': events,
           'speeds': SPEEDS, 'step': STEP, 'forces': [round(force(k)) for k in SPEEDS], 'crates': [(k, m) for _, k, m in crates],
           'landed': landed}, open(OUT + 'sim.json', 'w'))
# ---- camera: low 3/4 front-left, slow push-in; final frames follow the roll ----
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 28
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt
KEYS = [(1, (10.2, -7.8, 1.15), (-0.6, 0.2, 2.0)), (210, (9.2, -7.0, 1.1), (-0.4, 0.6, 1.9)), (270, (8.8, -6.6, 1.5), (-0.4, 1.8, 1.3)), (SIMF, (8.6, -6.4, 1.6), (-0.4, 2.0, 1.2))]
def lerp_key(fr, j):
    for (f0, *a), (f1, *b) in zip(KEYS, KEYS[1:]):
        if f0 <= fr <= f1:
            u = (fr - f0) / (f1 - f0); u = u * u * (3 - 2 * u)
            return [a[j][q] + (b[j][q] - a[j][q]) * u for q in range(3)]
    return list(KEYS[-1][1 + j])
for fr in range(1, SIMF + 1):
    cl = lerp_key(fr, 0); tl = lerp_key(fr, 1); cl[0] += tx(fr); tl[0] += tx(fr)
    cam.location = cl; cam.keyframe_insert('location', frame=fr)
    tgt.location = tl; tgt.keyframe_insert('location', frame=fr)

if MODE == 'sim':
    print('SIMDONE')
elif MODE == 'still':
    for fr in [int(x) for x in os.environ.get('FRAMES', '30').split(',')]:
        sc.frame_set(fr); sc.render.filepath = OUT + 's%03d.png' % fr
        bpy.ops.render.render(write_still=True)
    print('STILLDONE')
elif MODE == 'render':
    sc.frame_start = int(os.environ.get('START', 1)); sc.frame_end = int(os.environ.get('END', SIMF))
    sc.render.filepath = OUT + 'f'
    bpy.ops.render.render(animation=True)
    print('RENDERDONE')
