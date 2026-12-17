from pathlib import Path
import bpy as b,sys
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
out=root/'05_render/preview/shot03_gallery_v08'
work=root/'02_processed/shot03_hand_v08'
mode,size,samples,*frames=sys.argv[sys.argv.index('--')+1:]
size=int(size);samples=int(samples);frames=list(map(int,frames))
s=b.context.scene;s.frame_set(674)
s.name='03 | Palm on pommel'
for src,filename in [('portrait_v05.png','portrait_v08.png'),('shade.png','shade08.png'),('sun.png','sun08.png')]:
    old=b.data.images[src]
    im=b.data.images.load(str(work/filename));im.colorspace_settings.name=old.colorspace_settings.name;im.pack()
    old.user_remap(im)
obj=b.data.objects['Gallery | hand registration']
obj.location+=obj.matrix_world.to_3x3() @ Vector((-6,-99,0))
cap=b.data.objects['01 | Gilt silhouette']
for v in cap.data.vertices:
    v.co.y=160+(v.co.y-160)*.12
for o in obj.children:
    if o.name.startswith(('Wind | pendant','Gilt loop','Lavender enamel')):o.location.y-=118
m=b.data.materials['Iris | muted lilac silk']
for n in m.node_tree.nodes:
    if n.type=='MATH' and n.operation=='SUBTRACT':n.inputs[1].default_value=1-167/1774
b.ops.outliner.orphans_purge(do_recursive=True)
if mode=='detail':
    s.render.use_border=True;s.render.use_crop_to_border=True
    s.render.border_min_x=1360/3840;s.render.border_max_x=2160/3840
    s.render.border_min_y=340/2160;s.render.border_max_y=980/2160
s.cycles.use_adaptive_sampling=False
s.cycles.samples=samples
s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
pref=b.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for device in pref.devices: device.use=device.type=='OPTIX'
s.render.use_persistent_data=True
s.render.resolution_percentage=100
s.render.filepath='//../../05_render/preview/shot03_gallery_v08/clip/f'
b.context.preferences.filepaths.save_version=0
if mode=='key':
    b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot03_rest_v08.blend'),compress=True)
s.render.resolution_x=size;s.render.resolution_y=round(size*9/16)
if mode=='clip' and len(frames)==2:frames=range(frames[0],frames[1]+1)
import json
tracking=json.loads((root/'02_processed/shot03_hand_v05/motion.json').read_text())
if mode=='clip':
    outdir=out/'window';outdir.mkdir(exist_ok=True)
    s.render.use_border=True;s.render.use_crop_to_border=False
for f in frames:
    if mode=='clip':
        x,y,z=tracking[str(f)]['back']
        cx=min(1152,int(x));cy=min(604,int(y))
        s.render.border_min_x=(cx-128)/1280;s.render.border_max_x=(cx+128)/1280
        s.render.border_min_y=1-(cy+116)/720;s.render.border_max_y=1-(cy-116)/720
        s.frame_set(f);s.render.filepath=str(outdir/f'f{f:04}.png')
        b.ops.render.render(write_still=True)
        continue
    s.frame_set(f);s.render.filepath=str(out/mode/f'f{f:04}.png')
    b.ops.render.render(write_still=True)
