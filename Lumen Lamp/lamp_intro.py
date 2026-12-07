"""
Desk-lamp intro animation for Blender (original homage, not a logo recreation).

A small articulated lamp hops onto the stage, turns toward a dark wordmark,
and sweeps its beam across the letters to light them one by one, then looks
at the camera.

Run:  blender -b -P lamp_intro.py            (renders PNG frames to ./frames)
  or: python lamp_intro.py                   (with `pip install bpy`)
Set RENDER = False to only build the scene and save lamp_intro.blend.
"""
import bpy, math, os
from mathutils import Vector

# ---------------- settings ----------------
WORD      = "LUMEN"
FPS       = 24
END_FRAME = 156
RES       = (960, 540)
SAMPLES   = 32
RENDER    = True
OUT_DIR   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frames")

# ---------------- reset scene ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, END_FRAME

def mat(name, color, rough=0.4, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m

def link(obj, parent=None, loc=(0, 0, 0), material=None):
    if parent:
        obj.parent = parent
    obj.location = loc
    if material:
        obj.data.materials.append(material)
    return obj

def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.15
    scene.collection.objects.link(e)
    return link(e, parent, loc)

def cyl(r, depth, parent, loc, material, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts)
    o = bpy.context.object
    bpy.ops.object.shade_smooth()
    return link(o, parent, loc, material)

def sphere(r, parent, loc, material):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16)
    o = bpy.context.object
    bpy.ops.object.shade_smooth()
    return link(o, parent, loc, material)

# ---------------- materials ----------------
M_BODY  = mat("Body",  (0.85, 0.32, 0.08), rough=0.3)            # burnt orange enamel
M_METAL = mat("Metal", (0.75, 0.75, 0.78), rough=0.25, metal=1.0)
M_DARK  = mat("Dark",  (0.03, 0.03, 0.035), rough=0.5)
M_BULB  = mat("Bulb",  (1, 1, 1), emit=(1.0, 0.85, 0.6), strength=0.0)
M_FLOOR = mat("Floor", (0.55, 0.52, 0.48), rough=0.6)

# ---------------- lamp rig ----------------
# root (floor contact) -> j1 (base hinge) -> lower arm -> j2 (elbow) -> upper arm -> j3 (neck) -> shade
LOW, UP = 0.9, 0.8
root = empty("LampRoot")
base = cyl(0.36, 0.09, root, (0, 0, 0.045), M_BODY, 48)
cyl(0.22, 0.05, root, (0, 0, 0.11), M_DARK, 48)                 # base collar
j1 = empty("J1_Base", root, (0, 0, 0.14))
sphere(0.07, j1, (0, 0, 0), M_METAL)
for y in (-0.05, 0.05):                                         # twin rods
    cyl(0.025, LOW, j1, (0, y, LOW / 2), M_METAL, 16)
cyl(0.012, LOW * 0.7, j1, (-0.07, 0, LOW * 0.45), M_BODY, 12)  # tension rod
j2 = empty("J2_Elbow", j1, (0, 0, LOW))
sphere(0.065, j2, (0, 0, 0), M_BODY)
for y in (-0.05, 0.05):
    cyl(0.025, UP, j2, (0, y, UP / 2), M_METAL, 16)
j3 = empty("J3_Neck", j2, (0, 0, UP))
sphere(0.06, j3, (0, 0, 0), M_METAL)

# shade: open bell along j3's +Z
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.13, radius2=0.36, depth=0.42,
                                end_fill_type='NOTHING')
shade = bpy.context.object
bpy.ops.object.shade_smooth()
sol = shade.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.02
link(shade, j3, (0, 0, 0.30), M_BODY)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, segments=32, ring_count=16)
cap = bpy.context.object; bpy.ops.object.shade_smooth()
cap.scale = (1, 1, 0.7)
link(cap, j3, (0, 0, 0.10), M_BODY)
bulb = sphere(0.11, j3, (0, 0, 0.30), M_BULB)

bpy.ops.object.light_add(type='SPOT')
spot = bpy.context.object
spot.data.spot_size = math.radians(55)
spot.data.spot_blend = 0.5
spot.data.shadow_soft_size = 0.05
spot.data.color = (1.0, 0.82, 0.55)
link(spot, j3, (0, 0, 0.38))
spot.rotation_euler = (math.pi, 0, 0)       # spot shines down -Z; flip to j3 +Z

# ---------------- wordmark ----------------
LETTER_Y, LETTER_SIZE, GAP = 1.0, 1.35, 0.12
letters, widths = [], []
for i, ch in enumerate(WORD):
    bpy.ops.object.text_add()
    t = bpy.context.object
    t.data.body = ch
    t.data.size = LETTER_SIZE
    t.data.extrude = 0.12
    t.data.bevel_depth = 0.015
    t.data.align_x = 'CENTER'
    t.rotation_euler = (math.radians(90), 0, 0)
    m = mat(f"Letter_{i}", (0.06, 0.06, 0.07), rough=0.35,
            emit=(1.0, 0.78, 0.45), strength=0.0)
    t.data.materials.append(m)
    letters.append((t, m))
bpy.context.view_layer.update()
widths = [t.dimensions.x for t, _ in letters]
total = sum(widths) + GAP * (len(WORD) - 1)
x = -total / 2 - 0.6
letter_x = []
for (t, _), w in zip(letters, widths):
    t.location = (x + w / 2, LETTER_Y, 0)
    letter_x.append(x + w / 2)
    x += w + GAP

# ---------------- stage ----------------
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 10, 0))
link(bpy.context.object, None, (0, 10, 0), M_FLOOR)

world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.006, 0.006, 0.009, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

bpy.ops.object.light_add(type='AREA', location=(-2, -6, 7))
fill = bpy.context.object
fill.data.size = 8; fill.data.energy = 450; fill.data.color = (0.6, 0.7, 1.0)
fill.rotation_euler = (math.radians(40), 0, math.radians(-15))

bpy.ops.object.camera_add(location=(0.3, -8.8, 1.8))
cam = bpy.context.object
cam.data.lens = 40
scene.camera = cam
tgt = empty("CamTarget", None, (0.3, 0.3, 0.75))
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt
tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

# ---------------- animation helpers ----------------
def key(obj, path, frame, value, index=-1):
    if index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
    obj.keyframe_insert(path, index=index, frame=frame)

def pose(frame, a1, a2, a3):
    key(j1, "rotation_euler", frame, a1, 1)
    key(j2, "rotation_euler", frame, a2, 1)
    key(j3, "rotation_euler", frame, a3, 1)

def place(frame, x=None, z=None, yaw=None, y=None):
    if x is not None: key(root, "location", frame, x, 0)
    if y is not None: key(root, "location", frame, y, 1)
    if z is not None: key(root, "location", frame, z, 2)
    if yaw is not None: key(root, "rotation_euler", frame, yaw, 2)

REST   = (-0.35, 1.45, 0.75)
SQUAT  = (-0.65, 2.05, 0.35)
STRETCH = (0.05, 0.85, 1.05)
LOOK_UP = (-0.25, 1.25, 0.35)

LAMP_Y = -0.6
place(1, x=-6.5, z=0, yaw=0, y=LAMP_Y)
pose(1, *REST)

# --- three hops toward stage right ---
hops = [(1, -6.5, -3.4), (21, -3.4, -0.4), (41, -0.4, 2.9)]
for f0, x0, x1 in hops:
    place(f0, x=x0, z=0); pose(f0, *REST)
    place(f0 + 5, x=x0, z=0); pose(f0 + 5, *SQUAT)
    place(f0 + 11, x=(x0 + x1) / 2, z=1.0); pose(f0 + 11, *STRETCH)
    place(f0 + 16, x=x1, z=0); pose(f0 + 16, *SQUAT)
    pose(f0 + 20, *REST)
place(61, x=2.9, z=0)

# --- turn to face the word ---
lamp_pos = Vector((2.9, LAMP_Y))
def yaw_to(px):                  # lamp faces +X at yaw 0
    d = Vector((px, LETTER_Y)) - lamp_pos
    return math.atan2(d.y, d.x)
yaw_first, yaw_last = yaw_to(letter_x[0]), yaw_to(letter_x[-1])
place(64, yaw=0)
place(76, yaw=yaw_first)
pose(70, *LOOK_UP)
AIM = (-0.30, 1.35, 0.60)        # head slightly down, beam hits the letters
pose(78, *AIM)

# --- light: dim while hopping, then a "click" to full power ---
def light_level(frame, bulb_s, spot_w):
    M_BULB.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = bulb_s
    M_BULB.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert(
        "default_value", frame=frame)
    spot.data.energy = spot_w
    spot.data.keyframe_insert("energy", frame=frame)
light_level(1, 3, 60)
light_level(78, 3, 60)
light_level(80, 25, 900)         # click!
light_level(END_FRAME, 25, 900)

# --- sweep beam across the letters, lighting each as it passes ---
SWEEP0, SWEEP1 = 84, 118
place(SWEEP0, yaw=yaw_first)
place(SWEEP1, yaw=yaw_last)
n = len(letters)
for i, (t, m) in enumerate(letters):
    inp = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    f_hit = SWEEP0 + (SWEEP1 - SWEEP0) * i / max(n - 1, 1)
    for f, s in ((1, 0.0), (f_hit - 1, 0.0), (f_hit + 3, 6.0), (f_hit + 10, 2.5),
                 (END_FRAME, 2.5)):
        inp.default_value = s
        inp.keyframe_insert("default_value", frame=f)
    # a little pop as each letter lights
    for f, sc in ((f_hit - 1, 1.0), (f_hit + 3, 1.08), (f_hit + 8, 1.0)):
        t.scale = (sc, sc, sc); t.keyframe_insert("scale", frame=f)

# --- turn to camera, curious head tilt, little nod ---
place(124, yaw=yaw_last)
place(136, yaw=-math.pi / 2 + 0.25)
pose(124, *AIM)
pose(132, *LOOK_UP)
pose(138, -0.30, 1.40, 0.55)
pose(142, -0.30, 1.40, 0.85)     # nod
pose(147, *LOOK_UP)
key(j3, "rotation_euler", 136, 0, 0)
key(j3, "rotation_euler", 141, 0.25, 0)   # head tilt
key(j3, "rotation_euler", 150, 0.15, 0)

# --- slight camera push-in ---
key(cam, "location", 1, (0.3, -8.8, 1.8))
key(cam, "location", END_FRAME, (0.3, -7.9, 1.6))

# snappier landings: make hop arcs ease in/out
for ob in (root, j1, j2, j3):
    if ob.animation_data and ob.animation_data.action:
        try:
            fcurves = ob.animation_data.action.fcurves
        except AttributeError:   # Blender 5 layered actions
            fcurves = [fc for l in ob.animation_data.action.layers
                       for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
        for fc in fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'

# ---------------- render settings ----------------
r = scene.render
r.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
r.resolution_x, r.resolution_y = RES
r.resolution_percentage = 100
r.use_motion_blur = True
r.motion_blur_shutter = 0.4
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
r.image_settings.file_format = 'PNG'
r.filepath = os.path.join(OUT_DIR, "f_")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(OUT_DIR), "lamp_intro.blend"))
if RENDER:
    bpy.ops.render.render(animation=True)
