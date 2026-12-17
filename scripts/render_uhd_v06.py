from pathlib import Path
import bpy as b,sys
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v06/uhd/raw'
out.mkdir(exist_ok=True,parents=True)
s=b.context.scene
s.render.resolution_x=3840
s.render.resolution_y=2160
s.render.resolution_percentage=100
s.render.use_persistent_data=True
s.render.use_border=False
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU'
s.cycles.samples=12
s.cycles.adaptive_min_samples=5
s.cycles.adaptive_threshold=.067
s.cycles.denoiser='OPTIX'
s.render.image_settings.compression=10
if s.frame_start==241:
 img=b.data.images['Lantern | opening exposure']
 img.user_remap(b.data.images.load(str(out/'f0001.png'),check_existing=False))
for f in range(s.frame_start,s.frame_end+1):
 p=out/f'f{f:04}.png'
 if p.exists() and p.read_bytes()[-8:-4]==b'IEND':continue
 s.frame_set(f)
 s.render.filepath=str(p)
 b.ops.render.render(write_still=True)

