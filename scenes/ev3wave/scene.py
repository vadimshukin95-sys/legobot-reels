"""EV3 Wave. Render plates with Blender Cycles, one-based inclusive frame range."""

import bpy, math, sys, os
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "courier"))
sys.path.insert(0, HERE)
import ldr
import timeline as TL

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = TL.FPS
COL = ldr.colours()


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(
        ((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c
    ) + (1.0,)


OVR = {
    15: "#F4F4F0",
    71: "#A0A5A9",
    72: "#5B5F63",
    0: "#232529",
    4: "#C91A09",
    1: "#1E5AA8",
    14: "#F5CD2F",
}
MATS = {}


def plastic(code):
    if code in MATS:
        return MATS[code]
    hexv = OVR.get(code) or ("#" + COL.get(code, ("x", "888888"))[1])
    m = bpy.data.materials.new(f"ld_{code}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexv)
    b.inputs["Roughness"].default_value = 0.5 if code == 0 else 0.3
    b.inputs["Coat Weight"].default_value = 0.3
    b.inputs["Coat Roughness"].default_value = 0.12
    MATS[code] = m
    return m


C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))  # LDraw (x, y, z) -> Blender (x, z, -y)


def ld2b(p):
    return C @ Vector(tuple(float(v) for v in p)) / 20.0


MESHES = {}


def part_mesh(part, color):
    key = (part, color)
    if key in MESHES:
        return MESHES[key]
    verts, faces, mats, vidx, codes = [], [], [], {}, []
    for c, pts in ldr.part_polys(part, color):
        f = []
        for p in pts:
            q = tuple(round(v, 4) for v in p)
            if q not in vidx:
                vidx[q] = len(verts)
                verts.append(q)
            f.append(vidx[q])
        if len(set(f)) < 3:
            continue
        if c not in codes:
            codes.append(c)
        faces.append(f)
        mats.append(codes.index(c))
    if not faces:
        raise ValueError("Missing geometry: " + part)
    me = bpy.data.meshes.new(part)
    me.from_pydata(verts, [], faces)
    for c in codes:
        me.materials.append(plastic(c))
    me.polygons.foreach_set("material_index", mats)
    me.update()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    MESHES[key] = me
    return me


OBJ = []
for k, (group, part, code, _, _) in enumerate(TL.parts):
    o = bpy.data.objects.new(f"p{k:02d}_{group}", part_mesh(part, code))
    scn.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"
    OBJ.append(o)
assert len(OBJ) == 78
PREVQ = [None] * len(OBJ)


def pose(t):
    for k, (_, _, _, pos, R) in enumerate(TL.parts_at(t)):
        # ldr.part_polys has already applied C to local vertices.
        q = (Matrix(R.tolist()) @ C.transposed()).to_quaternion()
        if PREVQ[k] is not None and q.dot(PREVQ[k]) < 0:
            q.negate()
        PREVQ[k] = q.copy()
        OBJ[k].location = Vector(pos.tolist())
        OBJ[k].rotation_quaternion = q


bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
bpy.context.active_object.is_shadow_catcher = True
w = bpy.data.worlds.new("w")
scn.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = lin("#EEF2F6")
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
TGL = Vector((0, 0, 12))


def area(name, loc, look, size, power, hexv="#FFFFFF"):
    ld = bpy.data.lights.new(name, "AREA")
    ld.size = size
    ld.energy = power
    ld.color = lin(hexv)[:3]
    o = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False


area("key", TGL + Vector((-40, -48, 70)), TGL, 34, 70000, "#FFE9CC")
area("fill", TGL + Vector((54, -40, 30)), TGL, 30, 19000, "#DDE8FF")
area("rim", TGL + Vector((10, 54, 54)), TGL, 26, 24000, "#FFF4E0")

# ---------------- камера
cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
scn.collection.objects.link(cam)
scn.camera = cam
cam_d.clip_start = 0.5
cam_d.clip_end = 2000


def cam_at(t):
    pos, fw, _, _ = TL.lens(t)
    cam.location = Vector(pos.tolist())
    cam.rotation_euler = Vector(fw.tolist()).to_track_quat("-Z", "Y").to_euler()
    cam_d.sensor_fit = "HORIZONTAL"
    cam_d.sensor_width = 36
    cam_d.lens = 36 * 2.67


r = scn.render
r.engine = "CYCLES"
r.film_transparent = True
cy = scn.cycles
cy.device = "CPU"
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.06
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 4
cy.diffuse_bounces = 2
cy.glossy_bounces = 1
cy.transmission_bounces = 2
r.use_persistent_data = True
scn.view_settings.view_transform = "AgX"
try:
    scn.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"
os.makedirs(os.path.join(HERE, "frames"), exist_ok=True)


def key_all(f):
    for o in OBJ:
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_quaternion", frame=f)
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    cam_d.keyframe_insert("lens", frame=f)


bpy.context.preferences.edit.keyframe_new_interpolation_type = (
    "LINEAR"  # ключи на каждом кадре
)

s, e = map(int, sys.argv[1:3])
assert 1 <= s <= e <= TL.PLATES
r.resolution_x, r.resolution_y = 1080, 1350
r.resolution_percentage = 100
r.use_motion_blur = True
r.motion_blur_shutter = 0.40
cy.samples = 14
for f in range(max(1, s - 1), e + 2):
    t = (f - 1) / TL.FPS
    pose(t)
    cam_at(t)
    key_all(f)
scn.frame_start, scn.frame_end = s, e
r.filepath = os.path.join(HERE, "frames", "f")
bpy.ops.render.render(animation=True)
