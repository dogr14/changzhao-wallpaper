from pathlib import Path
import bpy as b,sys,json,hashlib
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
work=root/'02_processed/dojo_face_v04'
out=root/'05_render/preview/two_act_loop_v04'
s=b.context.scene
mode=sys.argv[-1]
s.frame_set(310)
assert s.name=='02 | Moonlit camellia'
actor=b.data.objects['Raised portrait | full sensor']
nt=actor.data.materials[0].node_tree
photo=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image.name=='portrait.png')
assert hashlib.sha256(photo.image.packed_file.data).digest()==hashlib.sha256((root/'02_processed/shot02_test/portrait.png').read_bytes()).digest()
def node(t,label,x,y):
 n=nt.nodes.new('ShaderNode'+t);n.name=n.label=label;n.location=(x,y);return n
def texture(name,x,y):
 n=node('TexImage',name,x,y)
 n.image=b.data.images.load(str(work/name));n.image.colorspace_settings.name='Non-Color';n.image.pack()
 n.extension='EXTEND';return n.outputs[0]
# The scene has a single original portrait. Replace only its lighting under the face matte.
mask=texture('uv_face.png',-150,2610)
gain=texture('face_gain.png',-860,2450)
def calc(op,src,v,x,y):
 n=node('VectorMath','Face | '+op,x,y);n.operation=op
 nt.links.new(src,n.inputs[0])
 if isinstance(v,tuple):n.inputs[1].default_value=v
 else:nt.links.new(v,n.inputs[1])
 return n.outputs[0]
rgb=calc('MULTIPLY',photo.outputs[0],gain,-545,2380)
rgb=calc('MULTIPLY',rgb,(2.,2.,2.),-311,2220)
rgb=calc('ADD',rgb,(.014,.011,.014),-50,2140)
fade=node('Math','Defocus handover',58,2450);fade.operation='MULTIPLY'
nt.links.new(mask,fade.inputs[0])
for f,v in [(241,0.),(256,1.),(442,1.),(454,0.)]:
 fade.inputs[1].default_value=v
 fade.inputs[1].keyframe_insert(data_path='default_value',frame=f)
mask=fade.outputs[0]
mix=node('MixRGB','SAM | source face',240,2150)
em=next(n for n in nt.nodes if n.type=='EMISSION')
for i,v in enumerate([mask,em.inputs[0].links[0].from_socket,rgb]):nt.links.new(v,mix.inputs[i])
nt.links.new(mix.outputs[0],em.inputs[0])
s.name='02 | Original face'
s.render.filepath='//../../05_render/preview/two_act_loop_v04/raw/f'
pref=b.context.preferences.addons['cycles'].preferences;pref.compute_device_type='OPTIX';pref.refresh_devices()
for dev in pref.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU';s.cycles.denoiser='OPTIX'
s.render.use_persistent_data=True
if mode=='batch':
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(root/'04_blender/scenes/shot02_face_v06.blend'),compress=True)
track={}
for f in range(241,481):
 s.frame_set(f)
 g=actor.evaluated_get(b.context.evaluated_depsgraph_get()).data
 points=[]
 for i,j in [(75,157),(65,146),(85,146),(74,170)]:
    p=world_to_camera_view(s,s.camera,actor.matrix_world@g.vertices[149*j+i].co)
    points.append((1280*p.x,720*(1-p.y),p.z))
 track[f]=points
(work/'track.json').write_text(json.dumps(track))
s.render.use_border=True;s.render.use_crop_to_border=True
for f in (range(242,454) if mode=='batch' else [310,356,408,445,453]):
 s.frame_set(f)
 x,y,_=track[f][0]
 l,t=round(x)-119,round(y)-126
 s.render.border_min_x=(l+.05)/1280;s.render.border_max_x=(l+238+.05)/1280
 s.render.border_min_y=1-(t+252-.05)/720;s.render.border_max_y=1-(t-.05)/720
 s.render.filepath=str(out/mode/f'f{f:04}.png')
 b.ops.render.render(write_still=True)

