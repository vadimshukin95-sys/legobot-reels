"""«Ёлка-карусель» — WeDo 2.0, бесплатный новогодний урок LEGObot (legobot.ru/free), рилс.
Механизм (yolka_model.py — та же геометрия, что в инструкции):
  мотор -> ось 7 -> червяк -> шестерня 24z на оси ёлки: ёлка делает 1 оборот за 24 оборота мотора;
  на переднем конце оси — шкив-кривошип, через тягу 1x7 он качает руку Снегурочки (кривошипно-коромысловый механизм).
Положение каждой детали в каждом кадре берётся из yolka_model.build(угол вала) — кинематика честная.
Фон «Зимний вечер»: снег, ели, размытые огни гирлянды (согласован 30.11.2026).
Units: 1 Blender unit = 1 stud, Z up, камера со стороны -Y (перед модели).
  python scene.py test 1,120,260 540 960 12
  python scene.py shots 360 640 8            -> test/shot_<имя>.png (все ракурсы)
  python scene.py anim 1 480 1080 1920 12
  python scene.py proj                        -> proj.json (экранные точки для подписей)
"""
import bpy, math, sys, json, os, random
from mathutils import Vector, Matrix
import bmesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier'))
sys.path.insert(0, HERE)
import ldr
import numpy as np
import yolka_model as M
from bpy_extras.object_utils import world_to_camera_view

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
TL = json.load(open(os.path.join(HERE, 'timeline.json')))
FPS, FRAMES = TL['fps'], TL['frames']
scn.render.fps = FPS
scn.frame_start, scn.frame_end = 1, FRAMES
ldr._index = None
ldr.find('3001.dat')
COL = ldr.colours()


def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ угол вала по кадрам
DEG_PER_F = TL['rev_per_s'] * 360.0 / FPS
S0 = TL['start']; A0, A1, B0, B1 = TL['slow']; SLOW = TL['slow_speed']


def speed(f):
    if f < S0:
        return 0.0
    v = ease((f - S0) / 10)
    if A0 <= f < A1:
        v *= 1 - (1 - SLOW) * ease((f - A0) / (A1 - A0))
    elif A1 <= f < B0:
        v *= SLOW
    elif B0 <= f < B1:
        v *= SLOW + (1 - SLOW) * ease((f - B0) / (B1 - B0))
    return v


TH = {}
th = 0.0
for f in range(1, FRAMES + 1):
    if f > 1:
        th += DEG_PER_F * speed(f)
    TH[f] = th

# ------------------------------------------------------------------ материалы
OVERRIDE = {15: '#F4F4F0', 71: '#A0A5A9', 72: '#5B5F63', 0: '#232529', 4: '#C91A09', 25: '#F07A12',
            10: '#4CC04A', 27: '#A5CA18', 322: '#3EB7E8', 34: '#3BAA4A', 191: '#F8B71B', 2: '#3BAA4A',
            14: '#F5CD2F', 19: '#D9BB7B', 43: '#AEE9EF', 46: '#F5CD2F', 36: '#E0303A', 79: '#EDEDE6'}
GLOW = (36, 34, 46)          # шары-гирлянды на ёлке
MATS = {}


def plastic(code):
    if code in MATS:
        return MATS[code]
    hexv = OVERRIDE.get(code) or ('#' + COL.get(code, ('x', '888888'))[1])
    m = bpy.data.materials.new(f'ld_{code}')
    b = m.node_tree.nodes['Principled BSDF'] if m.node_tree else None
    if b is None:
        m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexv); b.inputs['Roughness'].default_value = 0.3
    b.inputs['Coat Weight'].default_value = 0.3; b.inputs['Coat Roughness'].default_value = 0.12
    if COL.get(code, ('', ''))[0].startswith('Trans') and code != 79:
        b.inputs['Transmission Weight'].default_value = 0.7; b.inputs['Roughness'].default_value = 0.12
    if code in GLOW:
        b.inputs['Emission Color'].default_value = lin(hexv); b.inputs['Emission Strength'].default_value = 2.0
    if code == 79:           # рассеиватель лампы хаба
        b.inputs['Emission Strength'].default_value = 0.0
    MATS[code] = m
    return m


MESHES = {}


def part_mesh(part, color):
    key = (part, color)
    if key in MESHES:
        return MESHES[key]
    verts, faces, mats, vidx, codes = [], [], [], {}, []
    for c, pts in ldr.part_polys(part, color):
        fc = []
        for p in pts:
            k = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
            if k not in vidx:
                vidx[k] = len(verts); verts.append(k)
            fc.append(vidx[k])
        if len(set(fc)) < 3:
            continue
        if c not in codes:
            codes.append(c)
        faces.append(fc); mats.append(codes.index(c))
    me = bpy.data.meshes.new(f'{part}_{color}'); me.from_pydata(verts, [], faces)
    for c in codes:
        me.materials.append(plastic(c))
    me.polygons.foreach_set('material_index', mats); me.update()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    MESHES[key] = me
    return me


C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))


def ld2b(p):
    return C @ Vector([float(x) for x in p]) / 20.0


def ld_matrix(R, pos):
    return Matrix.Translation(ld2b(pos)) @ (C @ Matrix([list(map(float, r)) for r in R]) @ C.transposed()).to_4x4()


# ------------------------------------------------------------------ модель: детали и их движение
P0, P1 = M.build(0.0), M.build(97.0)
OBJS, MOVING = [], []
for i, p in enumerate(P0):
    o = bpy.data.objects.new(f"{i:02d}_{p['group']}_{p['part']}", part_mesh(p['part'], p['color']))
    bpy.context.collection.objects.link(o)
    o.matrix_world = ld_matrix(p['rot'], p['pos'])
    OBJS.append(o)
    if not (np.allclose(p['pos'], P1[i]['pos']) and np.allclose(p['rot'], P1[i]['rot'])):
        MOVING.append(i)
for o in OBJS:
    o.rotation_mode = 'QUATERNION'
CACHE = {}


def pose(f):
    pts = M.build(TH[f])
    for i in MOVING:
        OBJS[i].matrix_world = ld_matrix(pts[i]['rot'], pts[i]['pos'])


def keyall():
    for f in range(1, FRAMES + 1):
        pose(f)
        for i in MOVING:
            OBJS[i].keyframe_insert('location', frame=f); OBJS[i].keyframe_insert('rotation_quaternion', frame=f)


def fcurves(idb):
    from bpy_extras import anim_utils
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb.fcurves) if cb else []


# точки механизма (Blender): датчик, ось кривошипа, плечо
SENSOR_FRONT = ld2b((60, -24, -130))
CRANK_C = ld2b((M.C[0], M.C[1], -90))
SHOULDER = ld2b((M.S[0], M.S[1], -88))
WORM = ld2b((-40, M.HW, 0))
CX = -2.0
Z0 = -0.8

# ------------------------------------------------------------------ лампа хаба и огоньки гирлянды
led = plastic(79).node_tree.nodes['Principled BSDF']
LEDC = lin('#3DE07A')


def kled(f, s):
    led.inputs['Emission Color'].default_value = LEDC; led.inputs['Emission Strength'].default_value = s
    led.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)


kled(1, 0.0); kled(S0 - 1, 0.0); kled(S0, 20.0)
for k, code in enumerate(GLOW):          # огоньки на ёлке мерцают, пока работает мотор
    b = plastic(code).node_tree.nodes['Principled BSDF']
    for f in range(1, FRAMES + 1, 3):
        on = 1.0 if f >= S0 else 0.0
        b.inputs['Emission Strength'].default_value = 1.2 + on * (2.2 + 1.8 * math.sin(f * 0.21 + k * 2.1))
        b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)


# ------------------------------------------------------------------ фон «Зимний вечер»
def mat(name, hexv, rough=0.5, sss=0.0):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexv); b.inputs['Roughness'].default_value = rough
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.6, 0.8, 1.0)
        b.inputs['Subsurface Scale'].default_value = 0.4
    return m


def snow_mat(tint):
    m = mat('snow', tint, 0.55, sss=0.35)
    N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 8
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 26
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.05; ramp.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1)
    L.new(vo.outputs['Distance'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Roughness'])
    return m


def ground(m, size=260, flat_r=16.0, amp=2.2, seed=3):
    me = bpy.data.meshes.new('snow'); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=180, y_segments=180, size=size / 2)
    rnd = random.Random(seed)
    bumps = [(rnd.uniform(-90, 90), rnd.uniform(12, 150), rnd.uniform(6, 22), rnd.uniform(0.4, 1.0)) for _ in range(40)]
    for vt in bm.verts:
        x, y = vt.co.x, vt.co.y
        k = min(1.0, max(0.0, (math.hypot(x - CX, y) - flat_r) / 14.0)); k = k * k * (3 - 2 * k)
        vt.co.z = Z0 + k * amp * sum(a * math.exp(-((x - bx) ** 2 + (y - by) ** 2) / (2 * s * s)) for bx, by, s, a in bumps)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new('snow', me); bpy.context.collection.objects.link(o); me.materials.append(m)


def sphere(loc, r, m, seg=12):
    me = bpy.data.meshes.new('s'); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('bokeh', me); bpy.context.collection.objects.link(o); o.location = loc; me.materials.append(m)


def emis(name, hexv, s):
    m = bpy.data.materials.new(name); N = m.node_tree.nodes; N.remove(N['Principled BSDF'])
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = lin(hexv); e.inputs['Strength'].default_value = s
    m.node_tree.links.new(e.outputs[0], N['Material Output'].inputs['Surface'])
    return m


def fir(x, y, h, m_needle, m_snow, rnd):
    for i in range(7):
        r = h * 0.32 * (1 - i / 7 * 0.8); z = Z0 + h * 0.08 + i * h * 0.12; rz = rnd.uniform(0, 1)
        for (rr, dep, dz, m) in ((r, 0.3, 0.15, m_needle), (r * 0.75, 0.16, 0.24, m_snow)):
            me = bpy.data.meshes.new('fir'); bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=rr, radius2=0.02, depth=h * dep)
            bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new('fir', me); bpy.context.collection.objects.link(o)
            o.location = (x, y, z + h * dz); o.rotation_euler = (0, 0, rz); me.materials.append(m)


def area(name, loc, look, size, power, hexv='#FFFFFF'):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size = size; ld.energy = power; ld.color = lin(hexv)[:3]
    o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False


def world_grad(top, bottom, pos=0.45):
    w = bpy.data.worlds.new('w'); scn.world = w
    N, L = w.node_tree.nodes, w.node_tree.links
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = lin(bottom)
    ramp.color_ramp.elements[1].position = pos; ramp.color_ramp.elements[1].color = lin(top)
    L.new(tc.outputs['Generated'], sep.inputs[0]); L.new(sep.outputs['Z'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], N['Background'].inputs['Color'])


rnd = random.Random(7)
ground(snow_mat('#EAF1FF'))
world_grad('#0E1838', '#2B3F78')
cols = ['#FFC861', '#FFB347', '#FF6B5A', '#FFE29A', '#7FE3A0']
for (x0, x1, y, zt, n) in ((-60, -10, 70, 24, 9), (-12, 40, 80, 28, 9), (38, 80, 72, 22, 8), (-40, 20, 110, 34, 9), (15, 70, 115, 36, 8)):
    for i in range(n):
        u = i / (n - 1); x = x0 + (x1 - x0) * u; z = Z0 + zt - 36 * u * (1 - u)
        sphere((x, y + rnd.uniform(-3, 3), z), 0.55, emis(f'b{x0}{i}', rnd.choice(cols), rnd.uniform(6, 10)))
m_needle, m_capsnow = mat('needle', '#163A33', 0.8), snow_mat('#DDE7FA')
for k in range(14):
    fir(rnd.uniform(-90, 80), rnd.uniform(70, 140), rnd.uniform(26, 44), m_needle, m_capsnow, rnd)
area('key', (-26, -30, 34), (CX, 0, 6), 18, 11000, '#FFE4C4')
area('moon', (0, -10, 70), (CX, -10, 0), 60, 14000, '#C9D8FF')
area('fill', (30, -26, 14), (CX, 0, 6), 18, 3500, '#9FB8FF')
area('rim', (8, 34, 26), (CX, 0, 9), 14, 9000, '#BFD3FF')

# ------------------------------------------------------------------ камера: ракурсы и плавные переходы
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
bpy.context.collection.objects.link(cam); scn.camera = cam
tgt = bpy.data.objects.new('cam_target', None); bpy.context.collection.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
cam_d.sensor_width = 36
cam_d.dof.use_dof = True; cam_d.dof.focus_object = tgt
SHOT = {   # камера, точка взгляда, объектив, диафрагма (масштаб сцены: 1 ед. = 1 шип, поэтому f-число крошечное)
    'hero':  ((CX - 9, -54, 12), (CX, 0, 6.0), 50, 0.05),
    'worm':  ((-13.0, 1.5, 12.0), (-0.8, 0.4, 3.0), 62, 0.12),
    'crank': ((-6.4, -37.0, 6.6), (-5.6, -4.2, 4.8), 66, 0.09),
    'wide':  ((CX + 6, -58, 15), (CX, 0, 6.5), 46, 0.05),
    'end':   ((CX - 4, -66, 17), (CX, 0, 8.5), 44, 0.05),
}
for k, v in TL.get('shot_override', {}).items():
    SHOT[k] = tuple(tuple(x) if isinstance(x, list) else x for x in v)
SEQ, BLEND = TL['shots'], TL['blend']


def shot_at(f):
    cur = prev = SEQ[0][1]; w = 1.0
    for i, sh in enumerate(SEQ):
        fs, nm = sh[0], sh[1]; bl = sh[2] if len(sh) > 2 else BLEND
        if f >= fs:
            prev = SEQ[i - 1][1] if i else nm; cur = nm
            w = ease((f - fs + 1) / bl) if i else 1.0
    a, b = SHOT[prev], SHOT[cur]
    lerp = lambda p, q: Vector(p).lerp(Vector(q), w)
    return lerp(a[0], b[0]), lerp(a[1], b[1]), a[2] + (b[2] - a[2]) * w, a[3] + (b[3] - a[3]) * w


def drift(f):          # медленный «дыхательный» сдвиг камеры, чтобы кадр жил
    return Vector((0.6 * math.sin(f / 70.0), 0.0, 0.35 * math.sin(f / 53.0)))


def setcam(f, key=True):
    co, to, lens, fst = shot_at(f)
    cam.location = co + drift(f); tgt.location = to
    cam_d.lens = lens; cam_d.dof.aperture_fstop = fst
    if key:
        cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)
        cam_d.keyframe_insert('lens', frame=f); cam_d.dof.keyframe_insert('aperture_fstop', frame=f)


# ------------------------------------------------------------------ рендер
r = scn.render; r.engine = 'CYCLES'; cy = scn.cycles; cy.device = 'CPU'
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 1; cy.transmission_bounces = 3; cy.transparent_max_bounces = 3
r.use_persistent_data = True
scn.view_settings.view_transform = 'AgX'
try:
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
r.image_settings.file_format = 'PNG'

mode = sys.argv[1] if len(sys.argv) > 1 else 'test'
if mode in ('test', 'anim'):
    keyall()
    for f in range(1, FRAMES + 1):
        setcam(f)
    for idb in [cam, tgt, cam_d] + OBJS:
        for fc in fcurves(idb):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
if mode == 'test':
    r.resolution_x, r.resolution_y = int(sys.argv[3]), int(sys.argv[4]); cy.samples = int(sys.argv[5])
    for f in map(int, sys.argv[2].split(',')):
        scn.frame_set(f); r.filepath = os.path.join(HERE, 'test', f'f{f:04d}.png')
        bpy.ops.render.render(write_still=True)
elif mode == 'shots':
    r.resolution_x, r.resolution_y = int(sys.argv[2]), int(sys.argv[3]); cy.samples = int(sys.argv[4])
    names = sys.argv[5].split(',') if len(sys.argv) > 5 else list(SHOT)
    pose(S0 + 20)
    for nm in names:
        co, to, lens, fst = SHOT[nm]
        cam.location = co; tgt.location = to; cam_d.lens = lens; cam_d.dof.aperture_fstop = fst
        r.filepath = os.path.join(HERE, 'test', f'shot_{nm}.png'); bpy.ops.render.render(write_still=True)
elif mode == 'anim':
    s, e = int(sys.argv[2]), int(sys.argv[3])
    r.resolution_x, r.resolution_y = int(sys.argv[4]), int(sys.argv[5]); cy.samples = int(sys.argv[6])
    scn.frame_start, scn.frame_end = s, e
    r.filepath = os.path.join(HERE, 'frames', 'f')
    r.use_overwrite = False; r.use_placeholder = True
    bpy.ops.render.render(animation=True)
elif mode == 'proj':
    r.resolution_x, r.resolution_y = 1080, 1920
    res = {}
    for f in range(1, FRAMES + 1):
        setcam(f, key=False); pose(f); bpy.context.view_layer.update()
        pr = lambda v: [round(x, 4) for x in list(world_to_camera_view(scn, cam, v))[:2]]
        P, A, arm, psi = M.kin(TH[f])
        d = {'sensor': pr(SENSOR_FRONT), 'crank': pr(CRANK_C), 'pin': pr(ld2b((P[0], P[1], -90))),
             'shoulder': pr(SHOULDER), 'joint': pr(ld2b((A[0], A[1], -88))), 'worm': pr(WORM),
             'th': round(TH[f], 2), 'arm': round(arm, 2)}
        if TL['trace'][0] <= f <= TL['trace'][1]:
            d['circle'] = [pr(ld2b((M.C[0] + M.RC * -math.sin(a), M.C[1] + M.RC * math.cos(a), -90)))
                           for a in np.linspace(0, 2 * math.pi, 33)]
            arc = []
            for a in np.linspace(0, 2 * math.pi, 33):
                _, Aa, _, _ = M.kin(math.degrees(a)); arc.append(pr(ld2b((Aa[0], Aa[1], -88))))
            d['arc'] = arc
        res[f] = d
    json.dump(res, open(os.path.join(HERE, 'proj.json'), 'w'))
elif mode == 'info':
    print('moving parts:', len(MOVING), [P0[i]['part'] for i in MOVING])
    print('th end:', TH[FRAMES], 'tree deg:', TH[FRAMES] / 24, 'waves:', TH[FRAMES] / 360)
