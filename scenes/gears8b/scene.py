"""Рилс «Ещё 8 механизмов из вашего набора. Часть 2». Blender рендерит плашку одной ячейки (прозрачный фон, тень на «столе»);
сетку, заголовок, подписи и карточку собирает overlay.py.
python scene.py <ячейка> test 0,60,200 960 530 12      # кадры ролика (с 0, 30 к/с) → frames/c<ячейка>/f####.png
python scene.py <ячейка> anim 1 360 960 530 12         # кадры 1..N (кадр ролика = f − 1)
python scene.py <ячейка> map <кадр> 960 530 16          # карта движения: группы разными цветами, рама серая
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier')); sys.path.insert(0, HERE)
import ldr
import numpy as np
import timeline as TL, g2_model as M

CELL = int(sys.argv[1]); MODE = sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene; scn.render.fps = TL.FPS
COL = ldr.colours()


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


OVR = {15: '#F4F4F0', 71: '#A0A5A9', 72: '#5B5F63', 0: '#26282C', 4: '#C91A09', 1: '#1E5AA8', 14: '#F5CD2F',
       10: '#2E9E46', 27: '#A5CA18', 191: '#F2A007', 322: '#4FB3E0', 43: '#9FDDEB', 47: '#F2F6F8', 19: '#E4CD9E'}
PAL = ['#F5B800', '#1E78D8', '#E0457B', '#2BB673', '#8E44AD', '#FF7A00', '#00A6B4']
GROUP_COL = {}
def gcol(g):
    if g in ('frame', 'base', 'rail', 'bear', 'motor'):
        return '#A3AAB1'
    if g not in GROUP_COL:
        GROUP_COL[g] = PAL[len(GROUP_COL) % len(PAL)]
    return GROUP_COL[g]
MATS = {}


def plastic(code, group=None):
    key = ('g', group) if MODE == 'map' else code
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(f'm_{key}'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    if MODE == 'map':
        b.inputs['Base Color'].default_value = lin(gcol(group)); b.inputs['Roughness'].default_value = 0.45
    else:
        hexv = OVR.get(code) or ('#' + COL.get(code, ('x', '888888'))[1])
        b.inputs['Base Color'].default_value = lin(hexv)
        b.inputs['Roughness'].default_value = 0.5 if code == 0 else 0.3
        b.inputs['Coat Weight'].default_value = 0.3; b.inputs['Coat Roughness'].default_value = 0.12
        if code in (43, 47):
            b.inputs['Transmission Weight'].default_value = 0.85 if code == 47 else 0.7
            b.inputs['Roughness'].default_value = 0.08; b.inputs['IOR'].default_value = 1.49
        if group in ('rope',):
            b.inputs['Roughness'].default_value = 0.7; b.inputs['Coat Weight'].default_value = 0.0
        if code == 14 and group == 'belt':
            b.inputs['Roughness'].default_value = 0.55; b.inputs['Coat Weight'].default_value = 0.0   # резина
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
    if part == 'ROPE':
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1.0, depth=1.0, location=(0, 0, 0))
        tmp = bpy.context.active_object; me = tmp.data; bpy.data.objects.remove(tmp)
        me.transform(Matrix.Translation((0, 0, 0.5)))                 # основание цилиндра — в точке a
        me.materials.append(plastic(color, 'rope')); me.shade_smooth()
        MESHES[key] = me
        return me
    if part == 'BELT':
        P, r = M.belt_path(240)
        verts, faces = [], []
        n, k = len(P), 12
        for i in range(n):
            p0, p1 = P[i], P[(i + 1) % n]
            tng = p1 - P[i - 1]; tng /= np.linalg.norm(tng)
            nz = np.array([0, 0, 1.0]); nn = np.cross(tng, nz)
            for j in range(k):
                a = 2 * np.pi * j / k
                q = p0 + r * (np.cos(a) * nn + np.sin(a) * nz)
                verts.append(tuple(ld2b(q) * 20))
        for i in range(n):
            for j in range(k):
                a, b_ = i * k + j, i * k + (j + 1) % k
                c_, d_ = ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j
                faces.append((a, b_, c_, d_))
        me = bpy.data.meshes.new('belt'); me.from_pydata([tuple(np.array(v) / 20 * 20 / 20) for v in verts], [], faces)
        me.materials.append(plastic(color, 'belt')); me.update(); me.shade_smooth()
        MESHES[key] = me
        return me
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
        me.materials.append(plastic(c, group))
    me.polygons.foreach_set('material_index', mats)
    me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    MESHES[key] = me
    return me


P0 = M.build(CELL, 0.0)
OBJ = []
for k, p in enumerate(P0):
    o = bpy.data.objects.new(f'p{k:02d}_{p["group"]}' + ('_rope' if p['part'] == 'ROPE' else ''), part_mesh(p['part'], p['color'], p['group']))
    scn.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
    OBJ.append(o)
print('parts', len(OBJ))
PREVQ = [None] * len(OBJ)


def pose(parts):
    for k, (o, p) in enumerate(zip(OBJ, parts)):
        if p['part'] == 'BELT':
            o.location = (0, 0, 0); continue
        if p['part'] == 'ROPE':
            a, b_ = ld2b(p['a']), ld2b(p['b']); d = b_ - a; L = max(d.length, 1e-4)
            q = Vector((0, 0, 1)).rotation_difference(d.normalized())
            if PREVQ[k] is not None and q.dot(PREVQ[k]) < 0:
                q.negate()
            PREVQ[k] = q.copy()
            o.location = a; o.rotation_quaternion = q; o.scale = (p['r'] / 20, p['r'] / 20, L)
            continue
        R = C @ Matrix([list(map(float, r)) for r in p['rot']]) @ C.transposed()
        q = R.to_quaternion()
        if PREVQ[k] is not None and q.dot(PREVQ[k]) < 0:
            q.negate()
        PREVQ[k] = q.copy()
        o.location = ld2b(p['pos']); o.rotation_quaternion = q


# ---------------- стол: ловец теней; свет
bpy.ops.mesh.primitive_plane_add(size=400, location=ld2b((0, TL.TABLE_Y, 0)))
floor = bpy.context.active_object
if MODE == 'map':
    fm = bpy.data.materials.new('floor'); fm.use_nodes = True
    fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('#F3F4F6'); floor.data.materials.append(fm)
else:
    floor.is_shadow_catcher = True
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#EEF2F6')
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6 if MODE != 'map' else 0.9
CAM = TL.cams()[CELL]
TG = ld2b(CAM['tg'])
SC = CAM['dist'] / 575.0


def area(name, loc, look, size, power, hexv='#FFFFFF'):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size = size; ld.energy = power; ld.color = lin(hexv)[:3]
    o = bpy.data.objects.new(name, ld); scn.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False


lo = math.radians(CAM['lon'])
def around(dx, dy, dz):     # свет привязан к ракурсу камеры ячейки
    v = Vector((dx, dy, dz)) * SC
    c, s = math.cos(lo), math.sin(lo)
    return TG + Vector((c * v.x - s * v.y, s * v.x + c * v.y, v.z))


area('key', around(-40, -48, 70), TG, 34 * SC, 70000 * SC * SC, '#FFE9CC')
area('fill', around(54, -40, 30), TG, 30 * SC, 19000 * SC * SC, '#DDE8FF')
area('rim', around(10, 54, 54), TG, 26 * SC, 24000 * SC * SC, '#FFF4E0')

# ---------------- камера
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
scn.collection.objects.link(cam); scn.camera = cam
cam_d.clip_start = 0.5; cam_d.clip_end = 2000; cam_d.lens = CAM['lens']; cam_d.sensor_fit = 'HORIZONTAL'; cam_d.sensor_width = 36
d = CAM['dist'] / 20; la = math.radians(CAM['lat'])
cam.location = TG + Vector((d * math.cos(la) * math.sin(lo), -d * math.cos(la) * math.cos(lo), d * math.sin(la)))
cam.rotation_euler = (TG - cam.location).to_track_quat('-Z', 'Y').to_euler()

# ---------------- рендер
r = scn.render; r.engine = 'CYCLES'; r.film_transparent = MODE != 'map'
cy = scn.cycles; cy.device = 'CPU'
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.06
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 8; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 6; cy.transparent_max_bounces = 6
r.use_persistent_data = True
scn.view_settings.view_transform = 'AgX' if MODE != 'map' else 'Standard'
try:
    if MODE != 'map': scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
OUT = os.path.join(HERE, 'frames', f'c{CELL}'); os.makedirs(OUT, exist_ok=True)


def key_all(f):
    for o in OBJ:
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
        if o.name.endswith('_rope'):
            o.keyframe_insert('scale', frame=f)


bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
r.use_motion_blur = MODE != 'map' and os.environ.get('NOBLUR') is None; r.motion_blur_shutter = 0.3
if MODE in ('test', 'map'):
    r.resolution_x, r.resolution_y = int(sys.argv[4]), int(sys.argv[5]); cy.samples = int(sys.argv[6])
    for i in map(int, sys.argv[3].split(',')):
        for k in range(len(PREVQ)):
            PREVQ[k] = None
        for f in (i, i + 1, i + 2):
            pose(M.build(CELL, (f - 1) / TL.FPS)); key_all(f)
        scn.frame_set(i + 1)
        r.filepath = os.path.join(OUT, ('map' if MODE == 'map' else 'f') + f'{i + 1:04d}.png')
        bpy.ops.render.render(write_still=True)
elif MODE == 'anim':
    s, e = int(sys.argv[3]), int(sys.argv[4])
    r.resolution_x, r.resolution_y = int(sys.argv[5]), int(sys.argv[6]); cy.samples = int(sys.argv[7])
    for f in range(max(1, s - 1), e + 2):
        pose(M.build(CELL, (f - 1) / TL.FPS)); key_all(f)
    scn.frame_start, scn.frame_end = s, e
    r.filepath = os.path.join(OUT, 'f')
    r.use_overwrite = False; r.use_placeholder = True
    bpy.ops.render.render(animation=True)
