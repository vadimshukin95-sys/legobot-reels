"""Геро-кадр «Одна ось — 6 скоростей»: python hero.py out.png i phi_deg W H samples lon lat dist [blur]"""
import bpy, math, sys, os
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'courier'))
import ldr, numpy as np
import skorosti_model as M
out, gi, phi = sys.argv[1], int(sys.argv[2]), math.radians(float(sys.argv[3]))
W, H, SPP = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
lon, lat, dist = float(sys.argv[7]), float(sys.argv[8]), float(sys.argv[9])
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
COL = ldr.colours()
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(((x+0.055)/1.055)**2.4 if x > 0.04045 else x/12.92 for x in c) + (1.0,)
OVR = {15: '#F4F4F0', 71: '#A0A5A9', 72: '#5B5F63', 0: '#232529', 4: '#C91A09', 1: '#1E5AA8', 14: '#F5CD2F'}
MATS = {}
def plastic(code):
    if code in MATS: return MATS[code]
    hexv = OVR.get(code) or ('#' + COL.get(code, ('x', '888888'))[1])
    m = bpy.data.materials.new(f'ld_{code}'); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexv); b.inputs['Roughness'].default_value = 0.5 if code == 0 else 0.3
    b.inputs['Coat Weight'].default_value = 0.3; b.inputs['Coat Roughness'].default_value = 0.12
    MATS[code] = m; return m
C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
def ld2b(p): return C @ Vector(tuple(float(v) for v in p)) / 20.0
MESHES = {}
def part_mesh(part, color):
    key = (part, color)
    if key in MESHES: return MESHES[key]
    verts, faces, mats, vidx, codes = [], [], [], {}, []
    for c, pts in ldr.part_polys(part, color):
        f = []
        for p in pts:
            q = tuple(round(v, 4) for v in p)
            if q not in vidx: vidx[q] = len(verts); verts.append(q)
            f.append(vidx[q])
        if len(set(f)) < 3: continue
        if c not in codes: codes.append(c)
        faces.append(f); mats.append(codes.index(c))
    me = bpy.data.meshes.new(part); me.from_pydata(verts, [], faces)
    for c in codes: me.materials.append(plastic(c))
    me.polygons.foreach_set('material_index', mats)
    me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    MESHES[key] = me; return me
z_i = M.ROW[gi][0]
ao, po = M.phase_offsets(gi)
for k, p in enumerate(M.build(gi, phi, a_off=ao, p_off=po)):
    o = bpy.data.objects.new(f'p{k}', part_mesh(p['part'], p['color'])); scn.collection.objects.link(o)
    R = C @ Matrix([list(map(float, r)) for r in p['rot']]) @ C.transposed()
    o.matrix_world = Matrix.Translation(ld2b(p['pos'])) @ R.to_4x4()
bpy.ops.mesh.primitive_plane_add(size=400, location=ld2b((150, M.TABLE_Y, 0)))
bpy.context.active_object.is_shadow_catcher = True
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = lin('#EEF2F6')
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
def area(name, loc, look, size, power, hexv='#FFFFFF'):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size = size; ld.energy = power; ld.color = lin(hexv)[:3]
    o = bpy.data.objects.new(name, ld); scn.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
tgL = tuple(float(v) for v in os.environ.get('TG', '170,10,-20').split(','))
tg = ld2b(tgL)
area('key', tg + Vector((-40, -48, 70)), tg, 34, 70000, '#FFE9CC')
area('fill', tg + Vector((54, -40, 30)), tg, 30, 19000, '#DDE8FF')
area('rim', tg + Vector((10, 54, 54)), tg, 26, 24000, '#FFF4E0')
cam_d = bpy.data.cameras.new('c'); cam_d.lens = float(os.environ.get('LENS', 60))
cam = bpy.data.objects.new('c', cam_d); scn.collection.objects.link(cam); scn.camera = cam
d = dist / 20; lo, la = math.radians(lon), math.radians(lat)
cam.location = tg + Vector((d*math.cos(la)*math.sin(lo), -d*math.cos(la)*math.cos(lo), d*math.sin(la)))
cam.rotation_euler = (tg - cam.location).to_track_quat('-Z', 'Y').to_euler()
r = scn.render; r.engine = 'CYCLES'; r.film_transparent = True
cy = scn.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 1
scn.view_settings.view_transform = 'AgX'
try: scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
r.resolution_x, r.resolution_y = W, H
r.image_settings.color_mode = 'RGBA'; r.filepath = out
bpy.ops.render.render(write_still=True)
