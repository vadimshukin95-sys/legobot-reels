"""Рилс «Скорость падает — сила растёт» (лебёдка WeDo 2.0, своя модель LEGObot).
Blender рендерит модель на деревянном подиуме, шнур и стальную гирю — прозрачная плашка 1080×1560 с тенью на столе
(ловец теней). Фон, заголовок, числа у осей и подписи дорисовывает overlay.py. Сценарий — timeline.py, модель — lebedka_model.py.
python scene.py test 10,120,250 1080 1560 16     # номера кадров ролика (с 0, 30 к/с)
python scene.py anim 1 432 1080 1560 12           # кадры плашки 1..N (кадр ролика = f - 1)
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier'))
sys.path.insert(0, HERE)
import ldr
import numpy as np
import lebedka_model as LM
import timeline as TL

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = TL.FPS
NPL = TL.PLATE_LAST - TL.PLATE_FIRST + 1
scn.frame_start, scn.frame_end = 1, NPL
ldr._index = None
ldr.find('3001.dat')
COL = ldr.colours()


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


OVERRIDE = {15: '#F4F4F0', 71: '#A0A5A9', 72: '#5B5F63', 0: '#232529', 4: '#C91A09', 1: '#1E5AA8',
            14: '#F5CD2F', 25: '#F07A12', 322: '#36AEBF', 27: '#A5CA18', 191: '#F2A93B', 10: '#4B9F4A'}
MATS = {}


def plastic(code):
    if code in MATS:
        return MATS[code]
    hexv = OVERRIDE.get(code) or ('#' + COL.get(code, ('x', '888888'))[1])
    m = bpy.data.materials.new(f'ld_{code}'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexv)
    b.inputs['Roughness'].default_value = 0.3
    b.inputs['Coat Weight'].default_value = 0.3
    b.inputs['Coat Roughness'].default_value = 0.12
    if code == 0:
        b.inputs['Roughness'].default_value = 0.5
    MATS[code] = m
    return m


C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))     # LDraw (x, y, z) -> Blender (x, z, -y)


def ld2b(p):
    return C @ Vector(tuple(float(v) for v in p)) / 20.0


def to_b(pos, rot):
    M3 = Matrix([list(map(float, r)) for r in rot])
    R = C @ M3 @ C.transposed()
    return Matrix.Translation(ld2b(pos)) @ R.to_4x4()


MESHES = {}


def part_mesh(part, color):
    key = (part, color)
    if key in MESHES:
        return MESHES[key]
    verts, faces, mats, vidx, codes = [], [], [], {}, []
    for c, pts in ldr.part_polys(part, color):
        f = []
        for p in pts:
            q = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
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
    me = bpy.data.meshes.new(part.replace('.dat', '') + f'_{color}')
    me.from_pydata(verts, [], faces)
    for c in codes:
        me.materials.append(plastic(c))
    me.polygons.foreach_set('material_index', mats)
    me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    MESHES[key] = me
    return me


P0, _ = TL.parts_at(TL.T2_STOP1 + 0.1)              # полный список деталей (состав одинаков во всех кадрах)
OBJ = []
for k, p in enumerate(P0):
    o = bpy.data.objects.new(f'p{k:02d}_{p["note"]}', part_mesh(p['part'], p['color']))
    bpy.context.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
    OBJ.append(o)
print('parts', len(OBJ))


def pose_parts(parts):
    for o, p in zip(OBJ, parts):
        pos = np.array(p['pos'], float)
        hidden = bool(pos[1] < -5000)                 # деталь ещё не появилась: стоит в начале падения, но не рендерится
        if hidden:                                # (без скачка из -10000 — иначе размытие движения даст полосу)
            pos[1] += 1e4 - TL.DROP_H
        loc, q, _ = to_b(pos, p['rot']).decompose()
        o.location = loc; o.rotation_quaternion = q
        o.hide_render = hidden


# ------------------------------------------------------------------ подиум (дуб), стол — ловец теней
def wood_mat():
    m = bpy.data.materials.new('oak'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, 0.35, 5.0)
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 1.4; wv.inputs['Distortion'].default_value = 4.0
    wv.inputs['Detail'].default_value = 3.0; wv.inputs['Detail Scale'].default_value = 1.6
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = lin('#D9AE78'); ramp.color_ramp.elements[1].color = lin('#A9784A')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    b.inputs['Coat Weight'].default_value = 0.15
    return m


pd = LM.PODIUM
bpy.ops.mesh.primitive_cube_add(size=1, location=ld2b(((pd['x0'] + pd['x1']) / 2, pd['top'] + pd['h'] / 2, (pd['z0'] + pd['z1']) / 2)))
pod = bpy.context.active_object
pod.scale = ((pd['x1'] - pd['x0']) / 20, (pd['z1'] - pd['z0']) / 20, pd['h'] / 20)
bpy.ops.object.transform_apply(scale=True)
bv = pod.modifiers.new('bevel', 'BEVEL'); bv.width = 0.12; bv.segments = 3
pod.data.materials.append(wood_mat())
bpy.ops.mesh.primitive_plane_add(size=300, location=ld2b((0, LM.DESK_Y, 0)))
bpy.context.active_object.is_shadow_catcher = True

# ------------------------------------------------------------------ гиря (сталь), шнур, намотка на барабане
steel = bpy.data.materials.new('steel'); steel.use_nodes = True
sb = steel.node_tree.nodes['Principled BSDF']
sb.inputs['Base Color'].default_value = lin('#5E646B'); sb.inputs['Metallic'].default_value = 1.0
sb.inputs['Roughness'].default_value = 0.32
rope_m = bpy.data.materials.new('rope'); rope_m.use_nodes = True
rope_m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = lin('#1C1D20')
rope_m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8

W = LM.WEIGHT
weight = bpy.data.objects.new('weight', None); bpy.context.collection.objects.link(weight)


def child(obj):
    obj.parent = weight
    obj.data.materials.append(steel)
    for pgn in obj.data.polygons:
        pgn.use_smooth = True


s20 = 1 / 20
bpy.ops.mesh.primitive_cylinder_add(radius=W['r'] * s20, depth=W['h'] * s20, vertices=96, location=(0, 0, W['h'] / 2 * s20))
body = bpy.context.active_object; child(body)
b2 = body.modifiers.new('bevel', 'BEVEL'); b2.width = 0.18; b2.segments = 4; b2.limit_method = 'ANGLE'
bpy.ops.mesh.primitive_cylinder_add(radius=W['knob_r'] * s20, depth=W['knob_h'] * s20, vertices=48,
                                    location=(0, 0, (W['h'] + W['knob_h'] / 2) * s20))
child(bpy.context.active_object)
bpy.ops.mesh.primitive_torus_add(major_radius=W['eye_r'] * s20, minor_radius=2.6 * s20, major_segments=48, minor_segments=12,
                                 location=(0, 0, (W['h'] + W['knob_h'] + W['eye_r'] - 2) * s20), rotation=(0, math.radians(90), 0))
child(bpy.context.active_object)

bpy.ops.mesh.primitive_cylinder_add(radius=1.6 * s20, depth=1.0, vertices=16)
rope = bpy.context.active_object; rope.data.materials.append(rope_m)
bpy.ops.mesh.primitive_cylinder_add(radius=(LM.R_ROPE + 0.4) * s20, depth=1.0, vertices=48, rotation=(math.radians(90), 0, 0))
coil = bpy.context.active_object; coil.data.materials.append(rope_m)
bpy.ops.object.transform_apply(rotation=True)


def pose_rope(lift, drop_drum=0.0):
    top, bot, base = LM.rope_and_weight(lift)
    weight.location = ld2b(base)
    L = abs(bot[1] - top[1])
    rope.location = ld2b((top + bot) / 2); rope.scale = (1, 1, L * s20)
    turns = 1.2 + lift / (2 * math.pi * LM.R_ROPE)          # намотка растёт при подъёме (шнур ~3 LDU)
    coil.location = ld2b((LM.X['D'], LM.HW, LM.DRUM_Z)); coil.scale = (1, max(0.1, turns * 3.2) * s20, 1)


def pose(t):
    parts, s = TL.parts_at(t)
    pose_parts(parts)
    pose_rope(s['lift'])


# ------------------------------------------------------------------ свет, мир
world = bpy.data.worlds.new('w'); scn.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#EEF2F6')
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
AZ0 = math.radians(TL.WIDE['lon'])


def rot_az(v):
    c, s = math.cos(AZ0), math.sin(AZ0)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2])


def area(name, loc, look, size, power, hexv='#FFFFFF'):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size = size; ld.energy = power; ld.color = lin(hexv)[:3]
    o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False


S = float(os.environ.get('LIGHT_SCALE', '1.0'))
area('key', rot_az((-50, -60, 80)), (0, 0, 0), 40, 110000 * S, '#FFE9CC')
area('fill', rot_az((64, -50, 30)), (0, 0, -6), 36, 30000 * S, '#DDE8FF')
area('rim', rot_az((10, 64, 64)), (0, 0, 2), 30, 36000 * S, '#FFF4E0')

# ------------------------------------------------------------------ камера: та же, что у overlay.py (timeline.VP_at)
tgt = bpy.data.objects.new('cam_target', None); bpy.context.collection.objects.link(tgt)
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
bpy.context.collection.objects.link(cam); scn.camera = cam
cc = cam.constraints.new('TRACK_TO'); cc.target = tgt; cc.track_axis = 'TRACK_NEGATIVE_Z'; cc.up_axis = 'UP_Y'
cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 24.0
cam_d.clip_start = 0.5; cam_d.clip_end = 3000


def cam_at(t):
    eye, tg = TL.eye_target(t)
    cam.location = ld2b(eye); tgt.location = ld2b(tg)
    cam_d.lens = 12.0 / math.tan(math.radians(TL.cam(t)['fov']) / 2)


# ------------------------------------------------------------------ рендер
r = scn.render; r.engine = 'CYCLES'; r.film_transparent = True
cy_ = scn.cycles; cy_.device = 'CPU'
cy_.use_adaptive_sampling = True; cy_.adaptive_threshold = 0.06
cy_.use_denoising = True; cy_.denoiser = 'OPENIMAGEDENOISE'
cy_.max_bounces = 4; cy_.diffuse_bounces = 2; cy_.glossy_bounces = 2; cy_.transmission_bounces = 2; cy_.transparent_max_bounces = 6
r.use_persistent_data = True
scn.view_settings.view_transform = 'AgX'
try:
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)

mode = sys.argv[1] if len(sys.argv) > 1 else 'test'
if mode == 'test':
    r.resolution_x, r.resolution_y = int(sys.argv[3]), int(sys.argv[4]); cy_.samples = int(sys.argv[5])
    for i in map(int, sys.argv[2].split(',')):
        t = i / TL.FPS
        pose(t); cam_at(t)
        r.filepath = os.path.join(HERE, 'frames', f'f{i + 1:04d}.png')
        bpy.ops.render.render(write_still=True)
elif mode == 'anim':
    r.use_motion_blur = True; r.motion_blur_shutter = 0.5      # вал мотора ~19°/кадр
    s, e = int(sys.argv[2]), int(sys.argv[3])
    r.resolution_x, r.resolution_y = int(sys.argv[4]), int(sys.argv[5]); cy_.samples = int(sys.argv[6])
    for f in range(max(1, s - 1), e + 2):                       # +1 кадр с краёв — для размытия движения
        t = (f - 1) / TL.FPS
        pose(t); cam_at(t)
        for o in OBJ:
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
            o.keyframe_insert('hide_render', frame=f)
        for o in (weight, rope, coil):
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
        cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)
        cam_d.keyframe_insert('lens', frame=f)
    scn.frame_start, scn.frame_end = s, e
    r.filepath = os.path.join(HERE, 'frames', 'f')
    r.use_overwrite = False; r.use_placeholder = True
    bpy.ops.render.render(animation=True)
