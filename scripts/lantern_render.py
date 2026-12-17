"""Render the lantern shot, retaining the packed source images and relative volume references."""
import bpy as b
from pathlib import Path
import sys
def render(mode,width,samples,seq):
    s=b.context.scene
    assert b.app.background and s.name=='02 | Camellia light'
    out=Path(__file__).resolve().parents[1]/'05_render/preview/shot02_lantern'/mode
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
    if mode in ('block','shadow','clip') and len(seq)==2:seq=range(seq[0],seq[1]+1)
    if mode=='screen':
        for o in s.objects:
            if o.type!='CAMERA' and not o.name.startswith('Washi |'):
                o.animation_data_clear()
                o.hide_render=True
        s.render.use_compositing=False
        s.cycles.use_denoising=False
    for f in seq:
        s.frame_set(f)
        s.render.filepath=str(out/f'f{f:04}.png')
        b.ops.render.render(write_still=True)
if __name__=='__main__':
    arg=sys.argv[sys.argv.index('--')+1:]
    render(arg[0],int(arg[1]),int(arg[2]),list(map(int,arg[3:])))
