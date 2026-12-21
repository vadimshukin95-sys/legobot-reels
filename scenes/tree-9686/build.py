from pathlib import Path
import math,sys,lzma,json,time,os,bpy,bmesh
import numpy as np
from mathutils import Vector,Matrix
from math import sin,cos,pi,radians
HERE=Path(__file__).parent.resolve()
cfg=json.loads(lzma.decompress((HERE/'tree.json.xz').read_bytes()))
cfg['palette']={int(k):v for k,v in cfg['palette'].items()}
cfg['meshes']={k:[np.asarray(x) for x in v] for k,v in cfg['meshes'].items()}
ARGV=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
t0=time.time()
def log(*what):print('STUDIO',*what,'|',round(time.time()-t0,2),flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.device='CPU'
sc.cycles.use_denoising=True
sc.cycles.samples=6
sc.cycles.max_bounces=3
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=2
sc.cycles.transmission_bounces=1
sc.cycles.use_adaptive_sampling=False
sc.cycles.use_light_tree=True
sc.cycles.caustics_reflective=False
sc.cycles.caustics_refractive=False
sc.cycles.sample_clamp_indirect=2.0
sc.cycles.blur_glossy=0.25
sc.render.threads_mode='FIXED'
sc.render.threads=9
sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=8
sc.render.fps=30
sc.render.resolution_percentage=100
sc.render.resolution_x=925;sc.render.resolution_y=1180
sc.view_settings.view_transform='Khronos PBR Neutral'
sc.view_settings.exposure=-.49
world=bpy.data.worlds.new('Studio fill')
sc.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.82,.91,1,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.54
def new(n,m=None,p=(0,0,0)):
 o=bpy.data.objects.new(n,m);sc.collection.objects.link(o);o.location=p
 return o
def empty(n,p):return new(n,None,p)
spin={n:empty(n,p) for n,p in [('FIXED',(0,0,0)),('CROWN',(0,0,0)),('WORM',(.4,-.71,.38)),('DRIVE',(1.2,-.71,.38))]}
sc['belt_ratio']=cfg['ratio']
def col(rgb):
 return tuple(((a/255+.055)/1.055)**2.4 if a>10 else a/3294.6 for a in rgb)+(1,)
def material(n,co,rough=.245,metal=0.,coat=.12):
 m=bpy.data.materials.new(str(n))
 m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=col(co)
 bs.inputs['Roughness'].default_value=rough
 bs.inputs['Metallic'].default_value=metal
 bs.inputs['IOR'].default_value=1.485
 bs.inputs['Coat Weight'].default_value=coat
 bs.inputs['Coat Roughness'].default_value=.19
 m.diffuse_color=col(co)
 return m
clr={0:(24,29,34),1:(0,89,181),71:(176,183,187),25:(253,119,13),72:(104,108,113),14:(249,199,9),4:(213,16,30),15:(243,244,241),19:(228,199,140)}
materials={k:material('ABS %d'%k,clr.get(k,v),.265 if k in (0,15,71,72) else .23, .6 if k in (383,494) else 0) for k,v in cfg['palette'].items()}
belt=material('Belt',(209,31,33),.50,0.,0.)
cable=material('Cable',(29,33,38),.44,0.,0.)
def body(key):
 verts,faces,cols=cfg['meshes'][key]
 ms=bpy.data.meshes.new(key);ms.from_pydata(verts.tolist(),[],faces.tolist())
 ij,ix=np.unique(cols,return_inverse=True)
 for cl in ij:ms.materials.append(belt if key.startswith('band') else cable if key.startswith('cable') else materials[cl])
 ms.polygons.foreach_set('material_index',ix.astype('i'))
 ms.validate();ms.update()
 bm=bmesh.new();bm.from_mesh(ms)
 bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000075)
 bmesh.ops.dissolve_degenerate(bm,edges=bm.edges[:],dist=.000005)
 bm.normal_update()
 for f in bm.faces:f.smooth=True
 isWire=key.startswith(('band','cable'))
 for e in bm.edges:e.smooth=isWire or e.calc_face_angle(2.0)<.58
 if not isWire:
  structural=key.startswith(('32001','3738','3709b','3700','3701','3894','3895','3023','2431','3040b','32064b'))
  hard=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>radians(41) and e.calc_face_angle(0)<radians(140) and e.calc_length()>.0033]
  if hard:
   width=.00315 if structural else .0016
   bmesh.ops.bevel(bm,geom=hard,offset=width,offset_type='OFFSET',segments=3 if structural else 2,profile=.50,affect='EDGES',clamp_overlap=False,harden_normals=False,material=-1)
  bm.normal_update()
  for f in bm.faces:f.smooth=True
  for e in bm.edges:e.smooth=e.calc_face_angle(2.0)<radians(52)
 bm.to_mesh(ms);bm.free();ms.update()
 if not isWire:
  ob=new('Preview',ms)
  mod=ob.modifiers.new('Facet','WEIGHTED_NORMAL');mod.weight=50;mod.keep_sharp=True
  dg=bpy.context.evaluated_depsgraph_get();dg.update()
  out=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
  bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(ms);ms=out
 return ms
msd={k:body(k) for k in cfg['meshes']}
log('meshes',sum(len(m.polygons) for m in msd.values()))
parts=[]
for q in cfg['insts']:
 obj=new('P%02d_%s_%s'%(q['i'],q['grp'],q['key'].split('.')[0]),msd[q['key']])
 obj.parent=spin[q['spin']]
 obj.location=Vector(q['p'])-obj.parent.location
 obj.rotation_euler=Matrix(q['matrix']).to_euler()
 obj['idx']=q['i'];obj['group']=q['grp']
 parts.append(obj)
def point(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def lum(name,p,power,col,size,size_y,target):
 l=bpy.data.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=size;l.size_y=size_y;l.energy=power;l.color=col
 o=new(name,l,p);point(o,target);return o
lum('Key',(-4.3,-4.2,6.6),555,(1,.965,.91),4.6,3.8,(.25,0,1.35))
lum('Kicker',(2.4,3.2,5.75),430,(.88,.93,1),2.6,3.1,(0,0,1.75))
lum('SideStrip',(4.2,-2.4,2.1),215,(1,.98,.95),.8,4.6,(.1,.15,1.55))
lum('Soft edge',(-2.,3.2,3.4),165,(1,.94,.85),1.1,3.3,(0,0,1.4))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.08));fl=bpy.context.object;fl.name='Floor'
base=material('Floor',(202,214,220),.84,0,0)
fl.data.materials.append(base)
nt=base.node_tree
blend=nt.nodes.new('ShaderNodeMixShader')
emit=nt.nodes.new('ShaderNodeEmission')
emit.inputs[0].default_value=(1,1.14,1.25,1)
emit.inputs[1].default_value=1.3
dist=nt.nodes.new('ShaderNodeVectorMath');dist.operation='DISTANCE'
dist.inputs[1].default_value=(0,.6,-.08)
nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'],dist.inputs[0])
ramp=nt.nodes.new('ShaderNodeMapRange');ramp.interpolation_type='SMOOTHSTEP'
ramp.inputs[1].default_value=2.1
ramp.inputs[2].default_value=6.75
nt.links.new(dist.outputs['Value'],ramp.inputs[0])
nt.links.new(ramp.outputs[0],blend.inputs[0])
nt.links.new(nt.nodes['Principled BSDF'].outputs[0],blend.inputs[1])
nt.links.new(emit.outputs[0],blend.inputs[2])
nt.links.new(blend.outputs[0],nt.nodes['Material Output'].inputs[0])
fl.visible_diffuse=False
fl.visible_glossy=False
fl.visible_shadow=True
co=bpy.data.cameras.new('Camera');cam=new('Camera',co);sc.camera=cam
co.type='PERSP';co.lens=107;co.sensor_width=36;co.clip_start=.025;co.clip_end=160
def view(az,el,d,tr):
  az=radians(az);el=radians(el);target=Vector(tr)
  cam.location=target+Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))*d
  point(cam,target)
view(-24.,17.8,15.8,(.08,.32,1.86))
bpy.context.view_layer.update()
log('ready',len(parts))
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'stage_hq.blend'),compress=True)
