"""Project the original photo along a straight line in the portrait mesh. Keep its UVs, fingers and cloth animation."""
from pathlib import Path
import bpy as b, math, sys, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
s=b.context.scene
assert s.name=='02 | Camellia light'
a=sys.argv[sys.argv.index('--')+1:]
mode=a[0]; seq=list(map(int,a[2:]))
out=root/'05_render/preview/shot03_gallery_v03'
folder=out/mode
folder.mkdir(parents=True,exist_ok=True)
o=b.data.objects['Raised portrait | full sensor']
me=o.data
basis=me.shape_keys.key_blocks[0]
# A removable photographic correction on the original full-resolution portrait grid.
correct=o.shape_key_add(name='V03 | Straighten photo silhouette',from_mix=False)
K=(36*9792/8256)/35
unit=6*K/9792
def soft(u):
    u=max(0,min(1,u))
    return u*u*(3-2*u)
trace=[(-200,467),(0,498),(45,505),(112,520),(160,532),(180,538),(200,541),(220,544),(245,548),(270,553),(295,559),(330,567),(360,574),(380,584),(410,591.5),(450,601),(495,610.5),(550,622),(600,632),(660,645),(710,657),(775,672),(820,681),(870,693),(920,704)]
def axis(y):
    for (j,c),(k,d) in zip(trace,trace[1:]):
        if j<=y<=k:return c+(y-j)/(k-j)*(d-c)
    return trace[-1][1]
def projected(x,y,d):return Vector(((x-688)*unit*d,(5504/12-y)*unit*d,-d))
def depth(y):return 1/((1-y/920)/1.294+(y/920)/1.398)
def target(y):return 496.25+.226*y
assert len(me.vertices)==149*267
for i,v in enumerate(basis.data):
    x=398+612*(i%149)/148;y=-200+(5504/6+200)*(i//149)/266
    old=axis(y); sep=abs(x-old)
    w=soft((78-sep)/41) if y<370 else soft((62-sep)/34)
    if x>old and y>382:w*=soft((644-x)/19+soft((y-469)/82)*4)
    # keep the eye region anchored
    if y>519:w=soft((65-sep)/35)
    dist=-v.co.z
    cy=5504/12-v.co.y/(dist*unit)
    delta=(target(y)-old)*w
    correct.data[i].co=projected(x+delta,cy,dist+(depth(y)-dist)*w)
correct.value=1
s.name='02 | Original wood V03'
s.frame_set(310)
s.render.filepath='//../../05_render/preview/shot03_gallery_v03/dojo/f'
s.render.use_persistent_data=True
s.cycles.samples=int(a[1]);s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=True
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
pref=b.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.refresh_devices()
for d in pref.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
b.context.preferences.filepaths.save_version=0
if mode=='dojo':
    b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot02_wood_v03.blend'),compress=True)
    if len(seq)==2:seq=range(seq[0],seq[1]+1)
for f in seq:
    s.frame_set(f);s.render.filepath=str(folder/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
