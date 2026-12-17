"""Shot 3. Drive the existing material in linear RGB. No edits to object geometry or camera."""
import bpy as b,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
data=root/'02_processed/shot03_light_v06'
out=root/'05_render/preview/shot03_gallery_v06'
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0];size=int(args[1]);samples=int(args[2]);frames=list(map(int,args[3:]))
s=b.context.scene
actor=b.data.objects['03 | Silver ponytail and silk']
m=actor.data.materials[0]
nt=m.node_tree
s.frame_set(674)
assert s.name=='03 | Perspective and dusk'
s.name='03 | Late sun in the gallery'
emit=next(n for n in nt.nodes if n.type=='EMISSION')
diff=next(n for n in nt.nodes if n.type=='BSDF_DIFFUSE')
base=emit.inputs[0].links[0].from_socket
assert diff.inputs[0].links[0].from_socket==base
uv=next(n for n in nt.nodes if n.type=='TEX_COORD').outputs['UV']
def new(kind,label,x,y):
    n=nt.nodes.new('ShaderNode'+kind)
    n.label=n.name=label
    n.location=(x,y); n.width=196
    return n
def vec(name,op,a,bval,x,y):
    n=new('VectorMath',name,x,y);n.operation=op
    nt.links.new(a,n.inputs[0])
    if isinstance(bval,tuple):n.inputs[1].default_value=bval
    else:nt.links.new(bval,n.inputs[1])
    return n.outputs[0]
def tex(name,x,y):
    n=new('TexImage','V06 | '+name,x,y);im=b.data.images.load(str(data/(name+'.png')))
    im.colorspace_settings.name='Non-Color';im.pack()
    n.image=im;n.extension='EXTEND'
    nt.links.new(uv,n.inputs[0])
    return vec('Decode '+name,'MULTIPLY',n.outputs[0],n.outputs[0],x+245,y)
def weight(title,x,y,keys):
    n=new('Value',title,x,y)
    v=n.outputs[0]
    for f,a in keys:
        v.default_value=a;v.keyframe_insert(data_path='default_value',frame=f)
    return v
g=tex('shade',-700,2700)
warm=tex('sun',-700,2150)
g=vec('Recover linear factor','MULTIPLY',g,(4.,4.,4.),-200,2700)
ind=vec('Skylight and red cedar','MULTIPLY',base,g,40,2700)
sun=weight('V06 | Sunset strength',-190,1860,[(551,.7),(588,1.02),(612,1.10),(639,.79),(672,1.0),(695,.94),(712,.70),(732,.31),(740,.12)])
direct=vec('Left rim and soft spill','MULTIPLY',warm,sun,65,2090)
total=vec('Portrait in the arcade','ADD',ind,direct,320,2360)
blend=new('MixRGB','V06 | Lighting mix',589,2200)
blend.inputs[0].default_value=1.
nt.links.new(base,blend.inputs[1]);nt.links.new(total,blend.inputs[2])
for node in (emit,diff):nt.links.new(blend.outputs[0],node.inputs[0])
s.frame_set(674)
s.cycles.use_adaptive_sampling=False
s.cycles.samples=samples
s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
pref=b.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX';pref.refresh_devices()
for device in pref.devices: device.use=device.type=='OPTIX'
s.render.use_persistent_data=True
s.render.resolution_percentage=100
s.render.filepath='//../../05_render/preview/shot03_gallery_v06/clip/f'
b.context.preferences.filepaths.save_version=0
if mode=='key':
    b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot03_light_v06.blend'),compress=True)
s.render.resolution_x=size;s.render.resolution_y=round(size*9/16)
if mode=='clip' and len(frames)==2:frames=range(frames[0],frames[1]+1)
for f in frames:
    s.frame_set(f);s.render.filepath=str(out/mode/f'f{f:04}.png')
    b.ops.render.render(write_still=True)

