"""Рилс «Мотор по кругу — качает вверх-вниз» (SPIKE Prime 45678, кривошипно-коромысловый механизм).
Blender рендерит прозрачную плашку 1080×1100 с тенью (ловец теней); фон, заголовок, стрелки, стикеры и карточку
дорисовывает overlay.py.
  python scene.py test 15,95,145,225,325 1080 1100 14   # кадры ролика (с 0, 30 к/с)
  python scene.py anim 1 435 1080 1100 14               # кадры плашки 1..N (кадр ролика = f - 1)
  python scene.py map 15 1080 1100 18                   # карта движения (5 групп по цветам)
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier'))
sys.path.insert(0, HERE)
import ldr
import numpy as np
import timeline as TL

MODE = sys.argv[1] if len(sys.argv) > 1 else 'test'
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = TL.FPS
COL = ldr.colours()


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


OVR = {15: '#F4F4F0', 71: '#A0A5A9', 72: '#5B5F63', 0: '#25282D', 4: '#C91A09', 1: '#1E5AA8',
       14: '#F5CD2F', 10: '#2E9E46', 27: '#A5CA18', 191: '#F2A007', 322: '#36AEBF',
       26: '#C8317A', 19: '#E4CD9E'}
MAP_COL = {
    'frame': '#B2B8BF',       # рама — неподвижна (серый)
    'crank': '#F28C28',       # кривошип — 360° (оранжевый)
    'rod':   '#2BB673',       # шатун — плоское движение (зелёный)
    'beam':  '#8E44AD',       # балансир — качается ±19,5° (фиолетовый)
    'rodp':  '#1E88E5',       # штанга — ходит вверх-вниз (синий)
}
MATS = {}


def plastic(code, group=None):
    key = ('map', group) if MODE == 'map' else code
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(f'ld_{key}')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    if MODE == 'map':
        b.inputs['Base Color'].default_value = lin(MAP_COL.get(group, '#999999'))
        b.inputs['Roughness'].default_value = 0.42
        b.inputs['Coat Weight'].default_value = 0.15
    else:
        hexv = OVR.get(code) or ('#' + COL.get(code, ('x', '888888'))[1])
        b.inputs['Base Color'].default_value = lin(hexv)
        b.inputs['Roughness'].default_value = 0.46 if code == 0 else 0.30
        b.inputs['Coat Weight'].default_value = 0.30
        b.inputs['Coat Roughness'].default_value = 0.12
    MATS[key] = m
    return m


C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))     # LDraw (x, y, z) -> Blender (x, z, -y)


def ld2b(p):
    return C @ Vector(tuple(float(v) for v in p)) / 20.0


MESHES = {}


def part_mesh(part, color, group):
    key = (part, color, group if MODE == 'map' else None)
    if key in MESHES:
        return MESHES[key]
    verts, faces, mats, vidx, codes = [], [], [], {}, []
    for c, pts in ldr.part_polys(part, color):
        if MODE == 'map':
            c = 0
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
        print('MISSING or empty part:', part)
    me = bpy.data.meshes.new(part)
    me.from_pydata(verts, [], faces)
    for c in codes:
        me.materials.append(plastic(c, group))
    me.polygons.foreach_set('material_index', mats)
    me.update()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    MESHES[key] = me
    return me


P0, _ = TL.parts_at(0.0)
OBJ = []
for k, p in enumerate(P0):
    o = bpy.data.objects.new(f'p{k:02d}_{p["group"]}', part_mesh(p['part'], p['color'], p['group']))
    scn.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'
    OBJ.append(o)
print('parts', len(OBJ))
PREVQ = [None] * len(OBJ)


def pose(parts):
    for k, (o, p) in enumerate(zip(OBJ, parts)):
        R = C @ Matrix([list(map(float, r)) for r in p['rot']]) @ C.transposed()
        q = R.to_quaternion()
        if PREVQ[k] is not None and q.dot(PREVQ[k]) < 0:
            q.negate()
        PREVQ[k] = q.copy()
        o.location = ld2b(p['pos'])
        o.rotation_quaternion = q


# ---------------- ловец теней, свет
bpy.ops.mesh.primitive_plane_add(size=400, location=ld2b((0, TL.TABLE_Y, 0)))
bpy.context.active_object.is_shadow_catcher = True

w = bpy.data.worlds.new('w')
scn.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#EEF2F6')
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.65
TGL = ld2b(TL.CAM_MAIN['tg'])


def area(name, loc, look, size, power, hexv='#FFFFFF'):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.size = size
    ld.energy = power
    ld.color = lin(hexv)[:3]
    o = bpy.data.objects.new(name, ld)
    scn.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False


area('key', TGL + Vector((-36, -50, 62)), TGL, 34, 72000, '#FFEBD2')
area('fill', TGL + Vector((52, -42, 28)), TGL, 30, 22000, '#DDE8FF')
area('rim', TGL + Vector((10, 54, 52)), TGL, 26, 22000, '#FFF4E0')

# ---------------- камера
cam_d = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cam_d)
scn.collection.objects.link(cam)
scn.camera = cam
cam_d.clip_start = 0.5
cam_d.clip_end = 2000


def cam_at(t):
    c = TL.cam_at(t)
    tg = ld2b(c['tg'])
    d = c['dist'] / 20.0
    lo, la = math.radians(c['lon']), math.radians(c['lat'])
    cam.location = tg + Vector((d * math.cos(la) * math.sin(lo), -d * math.cos(la) * math.cos(lo), d * math.sin(la)))
    cam.rotation_euler = (tg - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = c['lens']


# ---------------- рендер
r = scn.render
r.engine = 'CYCLES'
r.film_transparent = True
cy = scn.cycles
cy.device = 'CPU'
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.06
cy.use_denoising = True
cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 5
cy.diffuse_bounces = 2
cy.glossy_bounces = 1
cy.transmission_bounces = 2
cy.transparent_max_bounces = 4
r.use_persistent_data = True
scn.view_settings.view_transform = 'Standard' if MODE == 'map' else 'AgX'
if MODE != 'map':
    try:
        scn.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)


def key_all(f):
    for o in OBJ:
        o.keyframe_insert('location', frame=f)
        o.keyframe_insert('rotation_quaternion', frame=f)
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_euler', frame=f)
    cam_d.keyframe_insert('lens', frame=f)


bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
r.use_motion_blur = (MODE != 'map' and os.environ.get('NOBLUR') is None)
r.motion_blur_shutter = 0.35

if MODE == 'map':
    i = int(sys.argv[2])
    r.resolution_x, r.resolution_y = int(sys.argv[3]), int(sys.argv[4])
    cy.samples = int(sys.argv[5])
    t = i / TL.FPS
    pose(TL.parts_at(t)[0])
    cam_at(0.0)
    r.filepath = os.path.join(HERE, 'frames', 'map_plate.png')
    bpy.ops.render.render(write_still=True)
elif MODE == 'test':
    r.resolution_x, r.resolution_y = int(sys.argv[3]), int(sys.argv[4])
    cy.samples = int(sys.argv[5])
    for i in map(int, sys.argv[2].split(',')):
        for k in range(len(PREVQ)):
            PREVQ[k] = None
        for f in (i, i + 1, i + 2):
            t = (f - 1) / TL.FPS
            pose(TL.parts_at(t)[0])
            cam_at(t)
            key_all(f)
        scn.frame_set(i + 1)
        r.filepath = os.path.join(HERE, 'frames', f'f{i + 1:04d}.png')
        bpy.ops.render.render(write_still=True)
elif MODE == 'anim':
    s, e = int(sys.argv[2]), int(sys.argv[3])
    r.resolution_x, r.resolution_y = int(sys.argv[4]), int(sys.argv[5])
    cy.samples = int(sys.argv[6])
    for f in range(max(1, s - 1), e + 2):
        t = (f - 1) / TL.FPS
        pose(TL.parts_at(t)[0])
        cam_at(t)
        key_all(f)
    scn.frame_start, scn.frame_end = s, e
    r.filepath = os.path.join(HERE, 'frames', 'f')
    r.use_overwrite = False
    r.use_placeholder = True
    bpy.ops.render.render(animation=True)
