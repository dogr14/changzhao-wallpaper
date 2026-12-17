"""Blender 5.3 background render. Arguments after -- are pass, width, samples, frame numbers."""
from pathlib import Path
import sys
import bpy as b
s=b.context.scene
folders={'02 | Camellia hall':'shot02_dojo'}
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
if mode=='hall':
    s.camera.data.dof.use_dof=False
    s.render.use_motion_blur=False
    for c in s.collection.children:
        if c.name[:2] in ('02','08','09','10'):c.hide_render=True
if mode=='fire':
    for c in s.collection.children:
        if c.name[:2] not in ('01','10'):c.hide_render=True
    s.render.use_compositing=False
    s.cycles.use_denoising=False
for f in seq:
    s.frame_set(f)
    s.render.filepath=str(out/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
