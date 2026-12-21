#!/usr/bin/env python3
"""A deterministic Cycles shot for LEGObot 9686. No add-ons, textures or network."""
import argparse, time, sys, os, math
from math import sin, cos, radians, pi
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

BASE=Path(__file__).resolve().parent
FPS=24

def clamp(x): return min(1.,max(0.,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
def shot(n):
 t=n/FPS
 if n<60:
  k=ease(n/60);az=-31+14*k;el=16+3*k;s=216+13*k;target=(.19,.15,1.96);x=571;y=971;a=-16+36*t;mode='all'
 elif n<84:
  u=(n-60)/24;az=-17;el=19;s=229;target=(.19,.15,1.96);x=571;y=971;a=74+36*u-42*u*u+21*u**3;mode='all'
 elif n<120:
  k=ease((n-60)/60);az=8+22*k;el=23+16*k;s=577+38*k;target=(.56,-.27,.41);x=535;y=937;a=74+15*(t-2.5);mode='inside'
 elif n<192:
  k=ease((n-120)/72);az=35+9*k;el=55-8*k;s=799+4*k;target=(.245,-.12,.42);x=459+14*k;y=848;a=111.5+5*(t-5);mode='pair'
 elif n>=336:
  u=(n-336)/72;k=ease(u);az=-31.+12*k;el=20.8-4*k;s=222-10*k;target=(.19,.17,1.96);x=570-12*k;y=955-16*k;a=174.5+96*u;mode='all'
 else:
  k=ease((n-300)/36);az=-22.-9*k;el=17.8+3*k;s=218+4*k;target=(.19,.17,1.96);x=570;y=955;a=126.5+90*min(t-8,4)+(0.86*sin((t-8)*2*pi) if t<12 else 0)+32*max(0,t-12.5);mode='all'
 return (az,el,s,target,x,y,a,mode)

def options():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--scene',type=Path,default=BASE/'stage_hq.blend')
 p.add_argument('--start',type=int,default=0)
 p.add_argument('--end',type=int,default=408)
 p.add_argument('--frames',type=lambda s: [int(x) for x in s.split(',')])
 p.add_argument('--shards',type=int,default=1)
 p.add_argument('--shard',type=int,default=0)
 p.add_argument('--samples',type=int,default=6)
 p.add_argument('--width',type=int,default=1080)
 p.add_argument('--threads',type=int,default=0)
 p.add_argument('--out',type=Path,default=BASE/'frames')
 p.add_argument('--bounces',type=int,default=2)
 p.add_argument('--no-floor',action='store_true')
 p.add_argument('--no-skip',action='store_true')
 args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
 assert 0<=args.shard<args.shards and 0<=args.start<args.end<=408
 assert 0<args.samples<=2048 and args.width%9==0 and 81<=args.width<=4320
 args.out=args.out.resolve()
 args.out.mkdir(parents=True,exist_ok=True)
 return args

def set_background(sc):
 # The foreground retains the physical studio floor. Background rays strike
 # a seamless graduated matte. No scene lights are cast by this matte.
 mat=bpy.data.materials['Floor']; nt=mat.node_tree
 links=nt.links; nodes=nt.nodes
 emit=next(n for n in nodes if n.type=='EMISSION')
 emit.inputs[1].default_value=1.
 coords=nodes.new('ShaderNodeTexCoord')
 sep=nodes.new('ShaderNodeSeparateXYZ')
 gradient=nodes.new('ShaderNodeValToRGB')
 colors=gradient.color_ramp.elements
 colors[0].color=(.713,.811,.887,1.)
 colors[1].color=(1.74,2.01,2.23,1.)
 links.new(coords.outputs['Window'],sep.inputs[0])
 links.new(sep.outputs['Y'],gradient.inputs['Fac'])
 links.new(gradient.outputs['Color'],emit.inputs['Color'])
 ramp=next(n for n in nodes if n.type=='MAP_RANGE')
 ramp.inputs[1].default_value=1.95
 ramp.inputs[2].default_value=3.79
 # Preserve the same gradient in rays which cross the horizon in portrait view.
 wall=sc.objects['Floor'].copy()
 wall.name='Cyclorama'
 wall.location=(0,8.,0)
 wall.rotation_euler=(pi/2,0.,0.)
 wall.visible_diffuse=wall.visible_glossy=wall.visible_shadow=False
 sc.collection.objects.link(wall)
 return ramp

def setup(sc,args):
 sc.render.engine='CYCLES'
 r=sc.render;c=sc.cycles
 sc.frame_start=0;sc.frame_end=407
 r.fps=FPS
 r.resolution_x=args.width
 r.resolution_y=args.width//9*16
 r.resolution_percentage=100
 r.pixel_aspect_x=r.pixel_aspect_y=1.
 r.threads_mode='FIXED' if args.threads else 'AUTO'
 if args.threads:r.threads=args.threads
 r.use_persistent_data=True
 r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB'
 r.image_settings.color_depth='8';r.image_settings.compression=56
 r.use_motion_blur=False;r.use_compositing=False
 r.use_border=False
 c.device='CPU';c.samples=args.samples
 c.use_denoising=True
 c.denoiser='OPENIMAGEDENOISE'
 c.denoising_input_passes='RGB_ALBEDO_NORMAL'
 c.denoising_prefilter='FAST'
 if hasattr(c,'denoising_use_gpu'):c.denoising_use_gpu=False
 c.use_animated_seed=False;c.seed=17
 c.use_adaptive_sampling=False
 c.max_bounces=args.bounces;c.diffuse_bounces=1;c.glossy_bounces=min(2,args.bounces)
 c.transmission_bounces=0;c.caustics_reflective=False;c.caustics_refractive=False
 c.sample_clamp_indirect=1.6
 c.use_light_tree=True
 # Limit direct samples from large emitter-only areas of the backdrop.
 bpy.data.materials['Floor'].cycles.emission_sampling='NONE'
 sc.camera.data.sensor_fit='HORIZONTAL'
 sc.camera.data.sensor_width=36.
 sc.camera.data.clip_start=.025;sc.camera.data.clip_end=160.
 assert len([ob for ob in sc.objects if 'idx' in ob])==90
 return set_background(sc)

def pose(sc,ramp,n,args):
 az,el,scale,t,x,y,a,mode=shot(n)
 cam=sc.camera
 target=Vector(t);az=radians(az);el=radians(el)
 d=max(3.2,3.15*1080/scale)
 cam.location=target+Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))*d
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=36*d*scale/1080
 cam.data.shift_x=(540-x)/1080
 cam.data.shift_y=(y-960)/1080
 sc.objects['CROWN'].rotation_euler[2]=radians(-a)
 sc.objects['WORM'].rotation_euler[1]=radians(-24*a)
 sc.objects['DRIVE'].rotation_euler[1]=radians(-24*a*sc['belt_ratio'])
 groups={'all':None,'inside':{'worm','drive','collars','pulley','belt','drivegear'},'pair':{'worm','drivegear','collars'}}[mode]
 for ob in sc.objects:
  if 'group' in ob:
   hide=groups is not None and ob['group'] not in groups
   if ob.hide_render!=hide:ob.hide_render=hide
 flat=(mode!='all' or args.no_floor)
 ramp.inputs[1].default_value=-2. if flat else 1.95
 ramp.inputs[2].default_value=-1. if flat else 3.79
 bpy.context.view_layer.update()
 # Check letterboxing, lens shift and projected labels each time.
 for q in (target,Vector((.4,-.79,.38)),Vector((0.,0.,2.55)),Vector((.28,0,.38))):
  pt=world_to_camera_view(sc,cam,q)
  X,Y,Z=q-target
  s=scale/(1-(X*sin(az)*cos(el)-Y*cos(az)*cos(el)+Z*sin(el))/d)
  xx=x+s*(X*cos(az)+Y*sin(az))
  yy=y+s*(X*sin(az)*sin(el)-Y*cos(az)*sin(el)-Z*cos(el))
  assert abs(pt.x*1080-xx)<.08 and abs((1-pt.y)*1920-yy)<.08,(n,tuple(q),xx,yy,pt.x*1080,(1-pt.y)*1920)
 return mode

def main():
 t=time.perf_counter();args=options()
 frames=args.frames if args.frames is not None else [n for n in range(args.start,args.end) if not 289<=n<=300]
 frames=frames[args.shard::args.shards]
 assert all(0<=n<408 for n in frames)
 bpy.ops.wm.open_mainfile(filepath=str(args.scene.resolve()),load_ui=False,use_scripts=False)
 sc=bpy.context.scene
 ramp=setup(sc,args)
 print('START',bpy.app.version_string,args.shard,len(frames),args.width,args.samples,flush=True)
 for n in frames:
  st=time.perf_counter()
  dest=args.out/f'{n:04d}.png'
  if not args.no_skip and dest.is_file() and dest.stat().st_size>10000:continue
  mode=pose(sc,ramp,n,args)
  sc.render.filepath=str(dest)
  bpy.ops.render.render(write_still=True)
  assert dest.is_file() and dest.stat().st_size>1000
  print(f'RENDER {n} {mode} {time.perf_counter()-st:.3f}s',flush=True)
 print(f'DONE {len(frames)} frames in {time.perf_counter()-t:.3f}s',flush=True)
if __name__=='__main__':main()
