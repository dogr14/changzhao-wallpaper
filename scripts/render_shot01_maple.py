"""Blender 5.3 background render. Arguments after -- are pass, width, samples, frame numbers."""
from pathlib import Path
import sys
import bpy as b
s=b.context.scene
folders={'01 | Maple descent':'shot01_leaves','01 | Maple to empty bridge':'shot01_bridge'}
folders['01 | After rain']='shot01_detail'
assert s.name in folders and b.app.background
arg=sys.argv[sys.argv.index('--')+1:]
mode,width,samples=arg[:3]
seq=list(map(int,arg[3:]))
out=Path(__file__).resolve().parents[1]/'05_render/preview'/folders[s.name]/mode
out.mkdir(exist_ok=True,parents=True)
assert all(i.packed_file for i in b.data.images if i.source=='FILE')
pref=b.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX'
pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
assert any(d.use for d in pref.devices)
s.cycles.device='GPU'
s.cycles.samples=int(samples)
s.cycles.use_adaptive_sampling=False
s.cycles.denoiser='OPTIX'
s.cycles.use_denoising=True
s.render.resolution_x=int(width)
s.render.resolution_y=round(int(width)*9/16)
s.render.resolution_percentage=100
s.render.use_persistent_data=True
if mode=='isolate':
    for c in s.collection.children:
        if not c.name.startswith(('01 |','09 |')):c.hide_render=True
    s.render.use_compositing=False
    s.cycles.use_denoising=False
if mode=='clip':seq=range(seq[0],seq[1]+1)
if mode in ('clear','stone'):
    s.camera.data.dof.use_dof=False
    s.render.use_motion_blur=False
    for c in s.collection.children:
        if c.name.startswith(('03 |','08','09')):c.hide_render=True
    if mode=='stone':
        s.camera.data.lens=88
        s.camera.animation_data_clear()
        s.camera.location=(.297,.067,0)
        s.render.film_transparent=False
        for c in s.collection.children:
            if c.name.startswith('02'):c.hide_render=True
for f in seq:
    s.frame_set(f)
    s.render.filepath=str(out/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
