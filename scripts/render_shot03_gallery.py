"""Render a range from the packed scene without rebuilding or relinking source files."""
from pathlib import Path
import bpy as b
import sys
root=Path(__file__).resolve().parents[1]
arg=sys.argv[sys.argv.index('--')+1:]
mode,w,samples,start,end=arg[0],*map(int,arg[1:])
s=b.context.scene
assert s.frame_start==481 and s.frame_end==780 and s.render.fps==30
assert 'Gallery at sunset' in s.name and s.render.resolution_x==3840
assert all(i.packed_file for i in b.data.images if i.source=='FILE')
assert tuple(b.data.images['portrait.png'].size)==(8256,5504)
assert len(s.collection.children)==8
assert 481<=start<=end<=780
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.refresh_devices()
for d in p.devices:d.use=d.type=='OPTIX'
if any(d.use for d in p.devices):s.cycles.device='GPU'
else:
    s.cycles.device='CPU'
    s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.samples=samples
s.render.resolution_x=w
s.render.resolution_y=round(w*9/16)
s.render.resolution_percentage=100
out=root/'05_render/preview/shot03_gallery'/mode
out.mkdir(exist_ok=True,parents=True)
print('Gallery file verified',s.name,[(im.name,tuple(im.size)) for im in b.data.images if im.source=='FILE'])
for f in range(start,end+1):
    s.frame_set(f)
    s.render.filepath=str(out/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
