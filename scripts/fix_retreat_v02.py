"""Rebuild the retreat from the corrected wood-sword scene, without the inherited 408 key."""
import bpy as b, sys, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/two_act_loop_v02'
out.mkdir(exist_ok=True,parents=True)
s=b.context.scene
assert s.name=='02 | Original wood V03'
cam=s.camera
def path():
    result={}
    for f in range(241,481):
        s.frame_set(f)
        result[f]=list(cam.location)
    return result
before=path()
sys.path.insert(0,str(root/'scripts'))
from retreat_curve import remove_old_retreat_key
assert remove_old_retreat_key(cam)==3
after=path()
assert all(after[f][0]>after[f-1][0] for f in range(359,481))
report={'before':before,'after':after}
(out/'camera.json').write_text(json.dumps(report,indent=1))
for f in [358,359,365,369,375,379,382,393,402,406,407,408,409,410,411,420,432,440,445,448,453,457,461,465,469,474,480]:
    print(f,round(1000*before[f][0],4),round(1000*after[f][0],4),round(1000*(after[f][0]-after[f-1][0]),5),round(1000*(after[f][0]-before[f][0]),5),flush=True)
mode=sys.argv[-1]
if mode=='test':sys.exit(0)
pref=b.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for dev in pref.devices:dev.use=dev.type=='OPTIX'
assert any(dev.use for dev in pref.devices)
assert s.cycles.samples==24 and s.render.resolution_x==1280
s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
s.frame_set(408)
s.render.use_persistent_data=True
s.render.filepath='//../../05_render/preview/two_act_loop_v02/raw/f'
s.name='02 | Smooth retreat'
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot02_wood_v04.blend'),compress=True)
first,last=map(int,sys.argv[-2:])
for f in range(first,last+1):
    s.frame_set(f)
    s.render.filepath=str(out/'raw'/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
