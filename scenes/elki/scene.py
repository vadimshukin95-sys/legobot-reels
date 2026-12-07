"""Рилс «+1 шестерёнка = другая сторона» (WeDo 2.0). Blender рендерит только модель — прозрачная плашка 1080×1350
с тенью; фон, заголовок, подписи, счётчики, карточку дорисовывает overlay.py. Сценарий — timeline.py, модель — elki_model.py.
python scene.py test 0,60,200,330 1080 1350 14     # кадры ролика (с 0, 30 к/с)
python scene.py anim 1 420 1080 1350 14            # кадры плашки 1..N (кадр ролика = f - 1)
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier')); sys.path.insert(0, HERE)
import ldr
import numpy as np
import timeline as TL

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = TL.FPS
COL = ldr.colours()


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


OVR = {15: '#F4F4F0', 71: '#A0A5A9', 72: '#5B5F63', 0: '#232529', 4: '#C91A09', 1: '#1E5AA8', 14: '#F5CD2F',
       10: '#2E9E46', 27: '#A5CA18', 191: '#F2A007', 322: '#4FB3E0', 43: '#AEE9EF'}
GLOW = {36: '#FF1A0E', 34: '#18D838', 46: '#FFC400'}      # огоньки гирлянды
MATS = {}


def plastic(code):
    if code in MATS:
        return MATS[code]
    hexv = OVR.get(code) or ('#' + COL.get(code, ('x', '888888'))[1])
    m = bpy.data.materials.new(f'ld_{code}'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexv); b.inputs['Roughness'].default_value = 0.5 if code == 0 else 0.3
    b.inputs['Coat Weight'].default_value = 0.3; b.inputs['Coat Roughness'].default_value = 0.12
    if COL.get(code, ('', ''))[0].startswith('Trans'):
        b.inputs['Transmission Weight'].default_value = 0.75; b.inputs['Roughness'].default_value = 0.12
    if code in GLOW:
        b.inputs['Transmission Weight'].default_value = 0.25
        b.inputs['Base Color'].default_value = lin(GLOW[code])
        b.inputs['Emission Color'].default_value = lin(GLOW[code]); b.inputs['Emission Strength'].default_value = 2.5
    MATS[code] = m
    return m


C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))     # LDraw (x, y, z) -> Blender (x, z, -y)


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
                vidx[q] = len(verts); verts.append(q)
            f.append(vidx[q])
        if len(set(f)) < 3:
            continue
        if c not in codes:
            codes.append(c)
        faces.append(f); mats.append(codes.index(c))
    if not faces:
        print('MISSING or empty part:', part)
    me = bpy.data.meshes.new(part); me.from_pydata(verts, [], faces)
    for c in codes:
        me.materials.append(plastic(c))
    me.polygons.foreach_set('material_index', mats)
    me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    MESHES[key] = me
    return me


P0, _ = TL.parts_at(0.0)
OBJ = []
for k, p in enumerate(P0):
    o = bpy.data.objects.new(f'p{k:02d}_{p["group"]}', part_mesh(p['part'], p['color']))
    scn.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
    OBJ.append(o)
print('parts', len(OBJ))
PREVQ = [None] * len(OBJ)


def pose(parts):
    for k, (o, p) in enumerate(zip(OBJ, parts)):
        R = C @ Matrix([list(map(float, r)) for r in p['rot']]) @ C.transposed()
        q = R.to_quaternion()
        if PREVQ[k] is not None and q.dot(PREVQ[k]) < 0:      # без перескока через 360° между ключами
            q.negate()
        PREVQ[k] = q.copy()
        o.location = ld2b(p['pos']); o.rotation_quaternion = q


# ---------------- ловец теней, свет
bpy.ops.mesh.primitive_plane_add(size=400, location=ld2b((0, TL.TABLE_Y, 0)))
bpy.context.active_object.is_shadow_catcher = True
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#EEF2F6')
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
TGL = ld2b(TL.CAM_MAIN['tg'])


def area(name, loc, look, size, power, hexv='#FFFFFF'):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size = size; ld.energy = power; ld.color = lin(hexv)[:3]
    o = bpy.data.objects.new(name, ld); scn.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False


area('key', TGL + Vector((-40, -48, 70)), TGL, 34, 70000, '#FFE9CC')
area('fill', TGL + Vector((54, -40, 30)), TGL, 30, 19000, '#DDE8FF')
area('rim', TGL + Vector((10, 54, 54)), TGL, 26, 24000, '#FFF4E0')

# ---------------- камера
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
scn.collection.objects.link(cam); scn.camera = cam
cam_d.clip_start = 0.5; cam_d.clip_end = 2000


def cam_at(t):
    c = TL.cam_at(t)
    tg = ld2b(c['tg']); d = c['dist'] / 20
    lo, la = math.radians(c['lon']), math.radians(c['lat'])
    cam.location = tg + Vector((d * math.cos(la) * math.sin(lo), -d * math.cos(la) * math.cos(lo), d * math.sin(la)))
    cam.rotation_euler = (tg - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = c['lens']


# ---------------- рендер
r = scn.render; r.engine = 'CYCLES'; r.film_transparent = True
cy = scn.cycles; cy.device = 'CPU'
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.06
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 1; cy.transmission_bounces = 4; cy.transparent_max_bounces = 4
r.use_persistent_data = True
scn.view_settings.view_transform = 'AgX'
try:
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)


def key_all(f):
    for o in OBJ:
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    cam_d.keyframe_insert('lens', frame=f)
    for k, code in enumerate(GLOW):                       # гирлянда мерцает
        if code in MATS:
            b = MATS[code].node_tree.nodes['Principled BSDF']
            b.inputs['Emission Strength'].default_value = 0.5 + 1.3 * (0.5 + 0.5 * math.sin(f * 0.23 + k * 2.1))
            b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)


bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'   # ключи на каждом кадре
mode = sys.argv[1] if len(sys.argv) > 1 else 'test'
r.use_motion_blur = os.environ.get("NOBLUR") is None; r.motion_blur_shutter = 0.5          # ёлки 75 об/мин — 15°/кадр
if mode == 'test':
    r.resolution_x, r.resolution_y = int(sys.argv[3]), int(sys.argv[4]); cy.samples = int(sys.argv[5])
    for i in map(int, sys.argv[2].split(',')):
        for k in range(len(PREVQ)):
            PREVQ[k] = None
        for f in (i, i + 1, i + 2):                              # ключи вокруг кадра для размытия
            t = (f - 1) / TL.FPS
            pose(TL.parts_at(t)[0]); cam_at(t); key_all(f)
        scn.frame_set(i + 1)
        r.filepath = os.path.join(HERE, 'frames', f'f{i + 1:04d}.png')
        bpy.ops.render.render(write_still=True)
elif mode == 'anim':
    s, e = int(sys.argv[2]), int(sys.argv[3])
    r.resolution_x, r.resolution_y = int(sys.argv[4]), int(sys.argv[5]); cy.samples = int(sys.argv[6])
    for f in range(max(1, s - 1), e + 2):
        t = (f - 1) / TL.FPS
        pose(TL.parts_at(t)[0]); cam_at(t); key_all(f)
    scn.frame_start, scn.frame_end = s, e
    r.filepath = os.path.join(HERE, 'frames', 'f')
    r.use_overwrite = False; r.use_placeholder = True
    bpy.ops.render.render(animation=True)
